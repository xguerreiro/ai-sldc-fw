#!/usr/bin/env bash
# AI SLDC Framework — verificação da cadeia de transições do estado da entrega.
#
# Uso:
#   verify.sh <caminho-do-delivery-state.json> [...]
#   verify.sh --root <diretorio>        descobre os estados sob .ai/deliveries/**
#
# CAMADA 1 — OFFLINE. É a única camada que existe nesta versão, e é a única que este
# arquivo declara.
#
#   camada 1  integridade da cadeia de transições, sobre JSON, com python3. IMPLEMENTADA.
#   camada 2  âncora externa via `gh` (issue/PR/run verificável).   NÃO EXISTE — F8.
#   camada 3  imutabilidade do arquivo morto (_archive/*-audit.json). NÃO EXISTE — F8.
#
# As camadas 2 e 3 estão nomeadas acima como INEXISTENTES de propósito. Na linhagem de
# origem as camadas 2 e 2b deste mesmo script são CÓDIGO MORTO: fazem `grep` em sintaxe
# YAML sobre um arquivo JSON, e a regra que delega nelas é `severity: erro` com executor
# nomeado que não executa. Camada declarada e não implementada é a forma mais barata de
# parecer verificado.
#
# O resultado é o exit code: 0 conforme, 1 com os achados nomeados. Nenhuma verificação
# deste framework é avaliada por inspeção visual de saída.
set -u

AQUI="$(cd "$(dirname "$0")" && pwd -P)"

# Fonte única da versão vigente do schema: a constante SCHEMA_VERSION do motor de lint,
# que vive ao lado deste script tanto no repositório do framework (framework/lint/) quanto
# no repositório filho (.ai/lint/). Este script NÃO redeclara a versão: dois lugares
# declarando a mesma versão e nenhum check confrontando-os é como uma versão vigente se
# torna duas.
MOTOR="$AQUI/../lint/check-artifacts.py"

ROOT=""
ALVOS=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$1"; shift ;;
    -h|--help)
      echo "uso: verify.sh <delivery-state.json> [...] | verify.sh --root <diretorio>"
      exit 0 ;;
    *) ALVOS="$ALVOS
$1"; shift ;;
  esac
done

if [ -n "$ROOT" ] && [ -n "$(printf '%s' "$ALVOS" | tr -d '[:space:]')" ]; then
  echo "erro: --root e caminhos explícitos são mutuamente exclusivos" >&2
  exit 1
fi
if [ -z "$ROOT" ] && [ -z "$(printf '%s' "$ALVOS" | tr -d '[:space:]')" ]; then
  echo "erro: informe ao menos um caminho de estado, ou --root <diretorio>" >&2
  exit 1
fi
if [ -n "$ROOT" ]; then
  [ -d "$ROOT" ] || { echo "erro: --root não é diretório: $ROOT" >&2; exit 1; }
  ROOT="$(cd "$ROOT" && pwd -P)"
fi

printf '%s' "$ALVOS" > /dev/null  # mantém a variável usada quando a lista é vazia

exec python3 - "$MOTOR" "$ROOT" "$ALVOS" <<'PY'
import datetime
import json
import os
import re
import sys

motor, root, alvos_bruto = sys.argv[1], sys.argv[2], sys.argv[3]

ESTADO_NOME = "delivery-state.json"
achados = []


def achado(caminho, texto):
    achados.append("%s: %s" % (caminho, texto))


# ------------------------------------------------- versão vigente, lida do motor de lint
vigente = None
if not os.path.isfile(motor):
    achados.append(
        "%s ausente: a versão vigente do schema não tem de onde ser lida, e este script "
        "NÃO a redeclara (fail-closed)" % motor)
else:
    try:
        fonte = open(motor, encoding="utf-8").read()
    except OSError as exc:
        achados.append("%s ilegível: %s" % (motor, exc.__class__.__name__))
    else:
        m = re.search(r'^SCHEMA_VERSION\s*=\s*["\']([^"\']+)["\']', fonte, re.M)
        if m is None:
            achados.append(
                "%s não declara a constante SCHEMA_VERSION: sem ela a verificação de "
                "cadeia vazia em estado avançado não pode ser aferida (fail-closed)"
                % motor)
        else:
            vigente = m.group(1)


# --------------------------------------------------------------------- alvos
def descobrir(base_root):
    base = os.path.join(base_root, ".ai", "deliveries")
    out = []
    if not os.path.isdir(base):
        return out
    for atual, dirs, nomes in os.walk(base):
        dirs[:] = sorted(d for d in dirs if not d.startswith("_"))
        for nome in sorted(nomes):
            if nome == ESTADO_NOME:
                out.append(os.path.join(atual, nome))
    return out


alvos = [a.strip() for a in alvos_bruto.splitlines() if a.strip()]
if root:
    alvos = descobrir(root)
    if not alvos:
        print("verify.sh: nenhum estado de entrega sob %s/.ai/deliveries/ — nada a "
              "verificar" % root)
        raise SystemExit(0)


def rel_de(caminho):
    if root:
        return os.path.relpath(caminho, root).replace(os.sep, "/")
    return caminho


def instante(valor):
    """ISO 8601 UTC com 'Z'. Forma que este leitor não entende é ACHADO, não 'sem data'."""
    if not isinstance(valor, str):
        return None
    try:
        return datetime.datetime.strptime(valor, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def verificar(caminho):
    rel = rel_de(caminho)
    try:
        with open(caminho, encoding="utf-8") as fh:
            dados = json.load(fh)
    except Exception as exc:
        achado(rel, "estado não pôde ser lido como JSON (%s: %s) — entrada que o "
                    "verificador não compreende é achado, nunca ausência de achado"
                    % (exc.__class__.__name__, exc))
        return
    if not isinstance(dados, dict):
        achado(rel, "topo do estado não é objeto JSON")
        return

    status = dados.get("status")
    cadeia = dados.get("transitions")
    if cadeia is None:
        achado(rel, "campo transitions ausente: cadeia ausente não é cadeia íntegra")
        cadeia = []
    if not isinstance(cadeia, list):
        achado(rel, "campo transitions veio como %s, esperado lista"
                    % type(cadeia).__name__)
        cadeia = []

    # ---------------------------------------- 1. from[N] == to[N-1]
    anterior_to = None
    anterior_at = None
    for i, entrada in enumerate(cadeia):
        if not isinstance(entrada, dict):
            achado(rel, "transitions[%d] veio como %s, esperado objeto {from, to, at}"
                        % (i, type(entrada).__name__))
            anterior_to = None
            anterior_at = None
            continue
        de, para, quando = entrada.get("from"), entrada.get("to"), entrada.get("at")

        if i == 0:
            pass
        elif anterior_to is None:
            achado(rel, "transitions[%d] não pode ser encadeada: a entrada anterior não "
                        "declarou 'to'" % i)
        elif de != anterior_to:
            achado(rel, "transitions[%d] tem from=%r e a entrada anterior terminou em "
                        "to=%r: a cadeia tem buraco" % (i, de, anterior_to))

        # ------------------------------------ 3. from != to
        if de is not None and de == para:
            achado(rel, "transitions[%d] tem from == to == %r: transição que não "
                        "transiciona" % (i, de))

        # ------------------------------------ 2. timestamps estritamente crescentes
        agora = instante(quando)
        if agora is None:
            achado(rel, "transitions[%d] tem at=%r fora de ISO 8601 UTC "
                        "(AAAA-MM-DDThh:mm:ssZ)" % (i, quando))
        elif anterior_at is not None and agora <= anterior_at:
            achado(rel, "transitions[%d] tem at=%r que NÃO é posterior ao da entrada "
                        "anterior: timestamp retrocedendo ou repetido numa cadeia "
                        "append-only" % (i, quando))
        if agora is not None:
            anterior_at = agora
        anterior_to = para

    # ---------------------------------------- 4. último to == status atual
    uteis = [e for e in cadeia if isinstance(e, dict) and "to" in e]
    if uteis:
        if uteis[-1].get("to") != status:
            achado(rel, "última transição aponta para to=%r e o status corrente é %r: a "
                        "cadeia e o status discordam"
                        % (uteis[-1].get("to"), status))
    # ---------------------------------------- 5. cadeia vazia com status avançado
    elif vigente is not None and dados.get("schema_version") == vigente \
            and isinstance(status, str) and status not in ("", "NEW"):
        achado(rel, "status %r com transitions VAZIO e schema_version vigente (%s): "
                    "estado avançado sem nenhuma transição registrada é estado reescrito, "
                    "não estado evoluído" % (status, vigente))

    # ---------------------------------------- 6. usage_log com source
    log = dados.get("usage_log", [])
    if not isinstance(log, list):
        achado(rel, "campo usage_log veio como %s, esperado lista" % type(log).__name__)
        return
    for i, entrada in enumerate(log):
        if not isinstance(entrada, dict):
            achado(rel, "usage_log[%d] veio como %s, esperado objeto"
                        % (i, type(entrada).__name__))
            continue
        fonte_valor = entrada.get("source")
        if not isinstance(fonte_valor, str) or not fonte_valor.strip():
            achado(rel, "usage_log[%d] sem o campo 'source' preenchido: usage_log aceita "
                        "somente números REPORTADOS pelo harness. Token estimado ou "
                        "inferido é fabricação, e sem 'source' não há como distinguir os "
                        "dois" % i)


faltando = [a for a in alvos if not os.path.isfile(a)]
for a in faltando:
    achados.append("%s: caminho de estado inexistente" % rel_de(a))
for a in alvos:
    if os.path.isfile(a):
        verificar(a)

print("verify.sh (camada 1) — estados verificados: %d · versão vigente: %s"
      % (len([a for a in alvos if os.path.isfile(a)]), vigente or "(desconhecida)"))
for a in achados:
    print("  achado: " + a)
if achados:
    print("verify.sh: FAIL — %d achado(s) na camada 1" % len(achados))
    raise SystemExit(1)
print("verify.sh: PASS")
raise SystemExit(0)
PY
