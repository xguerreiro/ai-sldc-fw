#!/usr/bin/env bash
# AI SLDC Framework — verificação do estado da entrega e do arquivo morto, em camadas.
#
# Uso:
#   verify.sh <caminho-do-delivery-state.json> [...]
#   verify.sh --root <diretorio>        descobre os estados sob .ai/deliveries/**
#
# Opções:
#   --pr <N>                 número de PR no GitHub a confrontar. Repetível. ACIONA a
#                            camada 2.
#   --merge-gate             EXIGE veredito das camadas 2 e 2b: a não-execução delas passa
#                            a ser ACHADO em vez de não-execução declarada.
#   --severity aviso|erro    severidade das classes portada e portada_aviso do catálogo.
#                            NÃO governa contrato_novo, que nasce e permanece em erro.
#   --gh auto|presente|ausente
#                            detecção de `gh`. Os dois valores explícitos existem para que
#                            a suíte prove os DOIS ramos; o runner canônico nunca os passa.
#   --issue-oracle <cmd>     SUBSTITUI a consulta de existência de issue. O comando recebe
#                            a referência e responde pelo EXIT CODE: 0 existe, != 0 não
#                            existe. Existe para que a camada 2b tenha caso falsificante
#                            sem depender de rede — ver "O oráculo é declarado" abaixo.
#   --pr-oracle <cmd>        SUBSTITUI a consulta do instante de criação do PR. O comando
#                            recebe o número e imprime um ISO 8601 UTC em stdout.
#   --json                   emite camadas e achados em JSON.
#
# ====================================================================== AS CINCO CAMADAS
#   camada 1   integridade da cadeia de transições, OFFLINE, sobre JSON com python3.
#   camada 2   ÂNCORA EXTERNA de PR: o instante declarado na cadeia não pode ser anterior
#              à criação do PR no GitHub.
#   camada 2b  ÂNCORA EXTERNA de dívida: todo `backlog_ref` de follow-up obrigatório
#              aponta para issue EXISTENTE.
#   camada 3   IMUTABILIDADE DO ARQUIVO MORTO: `_archive/*-audit.json` não modificado
#              depois do `closed_at` que ele mesmo declara.
#   camada 4   COMMIT É FATO, NOTA É INTENÇÃO: o `status` de cada task do estado concorda
#              com os commits que a nomeiam (`Delivery:`, `Task:` e `Req:` em linha própria
#              da mensagem), e o `Req:` do commit está na coluna REQ da linha de fatia.
#
# As camadas 2, 2b e 3 nasceram na v0.9.0. Até ela, este arquivo as declarava INEXISTENTES,
# nominalmente, em vez de fingir cobertura — e o motivo está em pé: na linhagem de origem as
# camadas 2 e 2b deste mesmo script são CÓDIGO MORTO. Fazem `grep -oE` em sintaxe YAML sobre
# um arquivo JSON: nunca casam, nunca acusam, e a regra que delega nelas é `severity: erro`
# com executor nomeado que não executa. Aqui elas nascem lendo o estado com `json.load`.
#
# ===================================================================== SILÊNCIO É PROIBIDO
# Camada que não pode rodar NÃO passa: ela se declara NÃO EXECUTADA, nomeia o que deixou de
# verificar, e a regra correspondente cai para `aviso` naquela execução. Sem `gh`, o modo
# arquivo continua utilizável e a ausência de âncora é aviso DECLARADO; com `--merge-gate`,
# a não-execução vira achado. "Camada declarada e não implementada" e "camada que não rodou
# e não disse" são a mesma doença com dois nomes.
#
# ===================================================================== O ORÁCULO É DECLARADO
# `--issue-oracle` e `--pr-oracle` substituem a consulta externa, e existem por uma razão
# só: sem eles a camada 2b seria regra sem caso falsificante — e regra sem caso falsificante
# é mutante vivo por construção. A alternativa (declarar a regra e não testá-la) é
# exatamente o defeito que esta versão existe para corrigir.
#
# O preço está declarado: um oráculo que responde 0 para tudo faz toda referência "existir".
# Por isso a substituição é IMPRESSA no veredito da camada, em toda execução, e o runner
# canônico (.ai/lint/validate.sh) nunca a passa. Oráculo substituído e não dito seria a via
# de evasão; oráculo substituído e dito é um fixture.
#
# O resultado é o exit code: 0 sem achado de severidade `erro`, 1 com eles. Nenhuma
# verificação deste framework é avaliada por inspeção visual de saída.
set -u

AQUI="$(cd "$(dirname "$0")" && pwd -P)"

# Fonte única da versão vigente do schema: a constante SCHEMA_VERSION do motor de lint,
# que vive um diretório ao lado deste script (`../lint/`) nos dois lugares em que este
# script existe — o repositório do framework e o filho. Este script NÃO redeclara a versão:
# dois lugares
# declarando a mesma versão e nenhum check confrontando-os é como uma versão vigente se
# torna duas.
MOTOR="$AQUI/../lint/check-artifacts.py"

ROOT=""
ALVOS=""
PRS=""
MERGE_GATE="0"
SEVERIDADE="aviso"
GH_MODO="auto"
ISSUE_ORACLE=""
PR_ORACLE=""
JSON="0"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$1"; shift ;;
    --pr)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --pr exige um número" >&2; exit 1; }
      PRS="$PRS
$1"; shift ;;
    --merge-gate) MERGE_GATE="1"; shift ;;
    --severity)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --severity exige aviso ou erro" >&2; exit 1; }
      case "$1" in
        aviso|erro) SEVERIDADE="$1" ;;
        *) echo "erro: --severity aceita aviso ou erro" >&2; exit 1 ;;
      esac
      shift ;;
    --gh)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --gh exige auto, presente ou ausente" >&2; exit 1; }
      case "$1" in
        auto|presente|ausente) GH_MODO="$1" ;;
        *) echo "erro: --gh aceita auto, presente ou ausente" >&2; exit 1 ;;
      esac
      shift ;;
    --issue-oracle)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --issue-oracle exige um comando" >&2; exit 1; }
      ISSUE_ORACLE="$1"; shift ;;
    --pr-oracle)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --pr-oracle exige um comando" >&2; exit 1; }
      PR_ORACLE="$1"; shift ;;
    --json) JSON="1"; shift ;;
    -h|--help)
      echo "uso: verify.sh <delivery-state.json> [...] | verify.sh --root <diretorio>"
      echo "     [--pr N]... [--merge-gate] [--severity aviso|erro] [--gh auto|presente|ausente]"
      echo "     [--issue-oracle CMD] [--pr-oracle CMD] [--json]"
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

exec python3 - "$MOTOR" "$ROOT" "$ALVOS" "$PRS" "$MERGE_GATE" "$SEVERIDADE" \
                "$GH_MODO" "$ISSUE_ORACLE" "$PR_ORACLE" "$JSON" <<'PY'
import datetime
import json
import os
import re
import shlex
import shutil
import subprocess
import sys

(motor, root, alvos_bruto, prs_bruto, merge_gate, severidade_portadas,
 gh_modo, issue_oracle, pr_oracle, emitir_json) = sys.argv[1:11]

merge_gate = merge_gate == "1"
emitir_json = emitir_json == "1"

ESTADO_NOME = "delivery-state.json"
ARQUIVO_MORTO_REL = os.path.join(".ai", "deliveries", "_archive")
SUFIXO_AUDIT = "-audit.json"

# Severidade das regras que este script executa, por CLASSE do catálogo
# (.ai/lint/rules.yaml). `contrato_novo` nasce e permanece em erro; `portada_aviso`
# tem o aviso como alvo final e NÃO é promovida por --severity erro.
# Achado de camada que NÃO tem id no catálogo. As camadas 1 e 2 são asserções próprias
# deste script — a integridade da cadeia é propriedade EXCLUSIVA dele (ver
# limite_declarado_sobreposicao_verify em .ai/lint/rules.yaml) e a âncora de PR
# nasceu com ela. Inventar id de catálogo para as duas criaria regra que o catálogo
# declara e que nenhuma outra peça da regra de ouro cobre.
SEM_ID_DE_CATALOGO = "(camada sem id de catálogo)"

CLASSE_DE_REGRA = {
    SEM_ID_DE_CATALOGO: "contrato_novo",
    "backlog-ref-verifiable": "contrato_novo",
    "archive-immutable": "portada_aviso",
    "slice-commit-evidence": "portada_aviso",
}

# As três os três estados cuja data a camada 2 confronta com a criação do PR no GitHub.
STATUS_ANCORADOS = ("REVIEWING_PR", "MERGED_OR_ACCEPTED")

# Os três status de follow-up que o tiram da condição de dívida aberta. Duplicado do motor
# de propósito declarado: este script NÃO importa o motor (ele o lê como texto, para a
# versão do schema), e o vocabulário vem do esqueleto do template, confrontado pelo check 1.
FOLLOWUP_RESOLVIDOS = ("tracked", "done", "cancelled")

achados = []   # (camada, regra, caminho, mensagem, severidade)
camadas = []   # (numero, executada, veredito)


def severidade_de(regra, base=None):
    if base is not None:
        return base
    classe = CLASSE_DE_REGRA.get(regra)
    if classe is None:
        return "erro"   # regra desconhecida é defeito deste script: fail-closed
    if classe == "contrato_novo":
        return "erro"
    if classe == "portada_aviso":
        return "aviso"
    return severidade_portadas


def achado(camada, regra, caminho, mensagem, severidade=None):
    achados.append((camada, regra, caminho, mensagem,
                    severidade_de(regra, severidade)))


def camada(numero, executada, veredito):
    camadas.append((numero, executada, veredito))


# ------------------------------------------------- versão vigente, lida do motor de lint
vigente = None
if not os.path.isfile(motor):
    achado("1", SEM_ID_DE_CATALOGO, motor,
           "ausente: a versão vigente do schema não tem de onde ser lida, e este script "
           "NÃO a redeclara (fail-closed)")
else:
    try:
        fonte = open(motor, encoding="utf-8").read()
    except OSError as exc:
        achado("1", SEM_ID_DE_CATALOGO, motor,
               "ilegível: %s" % exc.__class__.__name__)
    else:
        m = re.search(r'^SCHEMA_VERSION\s*=\s*["\']([^"\']+)["\']', fonte, re.M)
        if m is None:
            achado("1", SEM_ID_DE_CATALOGO, motor,
                   "não declara a constante SCHEMA_VERSION: sem ela a verificação de "
                   "cadeia vazia em estado avançado não pode ser aferida (fail-closed)")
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
prs = [p.strip() for p in prs_bruto.splitlines() if p.strip()]
descoberta_vazia = False
if root:
    alvos = descobrir(root)
    if not alvos:
        descoberta_vazia = True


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


def instante_livre(valor):
    """ISO 8601 com ou sem fuso, normalizado para UTC ingênuo.

    Existe porque o que vem do GitHub (`createdAt`) e do git (`%cI`) traz offset, e o que
    vem do estado traz `Z`. Comparar texto de datas em formatos diferentes é a forma mais
    barata de uma comparação sempre dar o mesmo resultado."""
    if not isinstance(valor, str) or not valor.strip():
        return None
    t = valor.strip()
    if t.endswith("Z"):
        t = t[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(t)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt
    return dt.astimezone(datetime.timezone.utc).replace(tzinfo=None)


# ------------------------------------------------------------------ detecção de `gh`
def gh_disponivel():
    """True quando `gh` existe no PATH e está autenticado.

    O comando é `gh auth token`, que é LOCAL: `gh auth status` valida o token contra a API
    em algumas versões. A saída é descartada sem ser lida, guardada ou impressa — o que
    interessa é o exit code, e o stdout daquele comando é um segredo."""
    if gh_modo == "presente":
        return True
    if gh_modo == "ausente":
        return False
    if shutil.which("gh") is None:
        return False
    try:
        proc = subprocess.run(["gh", "auth", "token"], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=10)
        return proc.returncode == 0
    except Exception:  # noqa: BLE001 — ambiente hostil não é achado de artefato
        return False


GH = gh_disponivel()


# ============================================================================== CAMADA 1
def camada_1(caminho, dados):
    """Integridade da cadeia de transições e `source` em usage_log. OFFLINE."""
    rel = rel_de(caminho)
    status = dados.get("status")
    cadeia = dados.get("transitions")
    if cadeia is None:
        achado("1", SEM_ID_DE_CATALOGO, rel,
               "campo transitions ausente: cadeia ausente não é cadeia íntegra")
        cadeia = []
    if not isinstance(cadeia, list):
        achado("1", SEM_ID_DE_CATALOGO, rel,
               "campo transitions veio como %s, esperado lista" % type(cadeia).__name__)
        cadeia = []

    # ---------------------------------------- 1. from[N] == to[N-1]
    anterior_to = None
    anterior_at = None
    for i, entrada in enumerate(cadeia):
        if not isinstance(entrada, dict):
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "transitions[%d] veio como %s, esperado objeto {from, to, at}"
                   % (i, type(entrada).__name__))
            anterior_to = None
            anterior_at = None
            continue
        de, para, quando = entrada.get("from"), entrada.get("to"), entrada.get("at")

        if i == 0:
            pass
        elif anterior_to is None:
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "transitions[%d] não pode ser encadeada: a entrada anterior não "
                   "declarou 'to'" % i)
        elif de != anterior_to:
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "transitions[%d] tem from=%r e a entrada anterior terminou em to=%r: "
                   "a cadeia tem buraco" % (i, de, anterior_to))

        # ------------------------------------ 3. from != to
        if de is not None and de == para:
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "transitions[%d] tem from == to == %r: transição que não transiciona"
                   % (i, de))

        # ------------------------------------ 2. timestamps estritamente crescentes
        agora = instante(quando)
        if agora is None:
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "transitions[%d] tem at=%r fora de ISO 8601 UTC "
                   "(AAAA-MM-DDThh:mm:ssZ)" % (i, quando))
        elif anterior_at is not None and agora <= anterior_at:
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "transitions[%d] tem at=%r que NÃO é posterior ao da entrada anterior: "
                   "timestamp retrocedendo ou repetido numa cadeia append-only"
                   % (i, quando))
        if agora is not None:
            anterior_at = agora
        anterior_to = para

    # ---------------------------------------- 4. último to == status atual
    uteis = [e for e in cadeia if isinstance(e, dict) and "to" in e]
    if uteis:
        if uteis[-1].get("to") != status:
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "última transição aponta para to=%r e o status corrente é %r: a cadeia "
                   "e o status discordam" % (uteis[-1].get("to"), status))
    # ---------------------------------------- 5. cadeia vazia com status avançado
    elif vigente is not None and dados.get("schema_version") == vigente \
            and isinstance(status, str) and status not in ("", "NEW"):
        achado("1", SEM_ID_DE_CATALOGO, rel,
               "status %r com transitions VAZIO e schema_version vigente (%s): estado "
               "avançado sem nenhuma transição registrada é estado reescrito, não estado "
               "evoluído" % (status, vigente))

    # ---------------------------------------- 6. usage_log com source
    log = dados.get("usage_log", [])
    if not isinstance(log, list):
        achado("1", SEM_ID_DE_CATALOGO, rel,
               "campo usage_log veio como %s, esperado lista" % type(log).__name__)
        return
    for i, entrada in enumerate(log):
        if not isinstance(entrada, dict):
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "usage_log[%d] veio como %s, esperado objeto"
                   % (i, type(entrada).__name__))
            continue
        fonte_valor = entrada.get("source")
        if not isinstance(fonte_valor, str) or not fonte_valor.strip():
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "usage_log[%d] sem o campo 'source' preenchido: usage_log aceita "
                   "somente números REPORTADOS pelo harness. Token estimado ou inferido é "
                   "fabricação, e sem 'source' não há como distinguir os dois" % i)


# ============================================================================== CAMADA 2
def criacao_do_pr(numero):
    """(instante, erro). Oráculo substituível — ver o cabeçalho deste arquivo."""
    if pr_oracle:
        try:
            proc = subprocess.run(shlex.split(pr_oracle) + [numero],
                                  capture_output=True, text=True, timeout=30)
        except Exception as exc:  # noqa: BLE001
            return None, "oráculo de PR falhou: %s" % exc.__class__.__name__
        if proc.returncode != 0:
            return None, "oráculo de PR respondeu exit %d para o PR %s" % (
                proc.returncode, numero)
        return instante_livre(proc.stdout.strip()), None
    try:
        proc = subprocess.run(
            ["gh", "pr", "view", numero, "--json", "createdAt", "-q", ".createdAt"],
            capture_output=True, text=True, timeout=30)
    except Exception as exc:  # noqa: BLE001
        return None, "consulta ao GitHub falhou: %s" % exc.__class__.__name__
    if proc.returncode != 0:
        return None, "PR %s não encontrado no GitHub (gh pr view exit %d)" % (
            numero, proc.returncode)
    return instante_livre(proc.stdout.strip()), None


def camada_2(estados):
    """Âncora externa de PR: o instante declarado na cadeia não pode ser ANTERIOR à
    criação do PR no GitHub.

    O que ela fecha: a cadeia é escrita pelo avaliado, e nada impedia que `REVIEWING_PR`
    carregasse um instante anterior à existência do PR que ela diz estar revisando."""
    pode = bool(pr_oracle) or GH
    if not prs:
        motivo = ("nenhum PR informado (--pr): a camada 2 confronta a cadeia com a criação "
                  "do PR no GitHub, e sem o número não há o que confrontar")
        if merge_gate:
            achado("2", SEM_ID_DE_CATALOGO, ".ai/deliveries",
                   "--merge-gate pedido e " + motivo)
            camada("2", False, "NÃO EXECUTADA sob --merge-gate: " + motivo)
        else:
            camada("2", False, "não executada: " + motivo)
        return
    if not pode:
        motivo = ("`gh` ausente ou não autenticado: a âncora externa de PR não é obtenível "
                  "nesta máquina. A camada NÃO passou — ela não rodou, e estes PRs ficaram "
                  "sem confronto: %s" % ", ".join(prs))
        if merge_gate:
            achado("2", SEM_ID_DE_CATALOGO, ".ai/deliveries",
                   "--merge-gate pedido e " + motivo)
            camada("2", False, "NÃO EXECUTADA sob --merge-gate: " + motivo)
        else:
            camada("2", False, "não executada: " + motivo)
        return

    nota = " [oráculo de PR SUBSTITUÍDO: %s]" % pr_oracle if pr_oracle else ""
    confrontos = 0
    for numero in prs:
        criado, erro = criacao_do_pr(numero)
        if erro is not None:
            achado("2", SEM_ID_DE_CATALOGO, ".ai/deliveries",
                   "PR %s: %s" % (numero, erro))
            continue
        if criado is None:
            achado("2", SEM_ID_DE_CATALOGO, ".ai/deliveries",
                   "PR %s: o instante de criação veio em forma que este leitor não "
                   "entende — forma não compreendida é achado, nunca ausência de achado"
                   % numero)
            continue
        for caminho, dados in estados:
            rel = rel_de(caminho)
            cadeia = dados.get("transitions")
            if not isinstance(cadeia, list):
                continue
            for i, entrada in enumerate(cadeia):
                if not isinstance(entrada, dict):
                    continue
                if entrada.get("to") not in STATUS_ANCORADOS:
                    continue
                declarado = instante(entrada.get("at"))
                if declarado is None:
                    continue   # já acusado pela camada 1
                confrontos += 1
                if declarado < criado:
                    achado("2", SEM_ID_DE_CATALOGO, rel,
                           "transitions[%d] declara to=%s em %s, que é ANTERIOR à criação "
                           "do PR %s no GitHub (%s): a entrega não pode ter revisado nem "
                           "integrado um PR que ainda não existia. A cadeia é escrita pelo "
                           "avaliado; a data de criação do PR não é"
                           % (i, entrada.get("to"), entrada.get("at"), numero,
                              criado.isoformat() + "Z"))
    camada("2", True, "executada: %d confronto(s) entre a cadeia e a criação de %d PR(s)%s"
           % (confrontos, len(prs), nota))


# ============================================================================= CAMADA 2b
RE_NUMERO_DE_ISSUE = re.compile(r"(\d+)")
RE_URL = re.compile(r"^https?://", re.IGNORECASE)


def issue_existe(ref):
    """(existe, erro). Oráculo substituível — ver o cabeçalho deste arquivo."""
    alvo = ref if RE_URL.match(ref) else RE_NUMERO_DE_ISSUE.search(ref).group(1)
    if issue_oracle:
        try:
            proc = subprocess.run(shlex.split(issue_oracle) + [alvo],
                                  capture_output=True, text=True, timeout=30)
        except Exception as exc:  # noqa: BLE001
            return None, "oráculo de issue falhou: %s" % exc.__class__.__name__
        return proc.returncode == 0, None
    try:
        proc = subprocess.run(["gh", "issue", "view", alvo, "--json", "number"],
                              capture_output=True, text=True, timeout=30)
    except Exception as exc:  # noqa: BLE001
        return None, "consulta ao GitHub falhou: %s" % exc.__class__.__name__
    return proc.returncode == 0, None


def followups_obrigatorios(dados):
    """(fid, item) dos follow-ups OBRIGATÓRIOS e não resolvidos como `done`/`cancelled`.

    `required_before_closeout` é booleano com default TRUE: ausência conta como
    obrigatório, e coerção não dispensa. Status fora do enum conta como ABERTO."""
    fs = dados.get("follow_ups")
    if not isinstance(fs, dict):
        return []
    out = []
    for fid in sorted(fs):
        item = fs[fid]
        if not isinstance(item, dict):
            continue
        if item.get("required_before_closeout") is False:
            continue
        if item.get("status") in ("done", "cancelled"):
            continue
        out.append((fid, item))
    return out


def camada_2b(estados):
    """Âncora externa de dívida: todo `backlog_ref` de follow-up obrigatório aponta para
    issue EXISTENTE.

    É a camada que esta versão existe para fazer funcionar. Dívida sem âncora externa é
    dívida DECORATIVA: um follow-up com `backlog_ref: "#42"` apontando para issue
    inexistente é pior que nenhum follow-up — ele consome a sensação de ter tratado o risco
    e não trata nada."""
    pendentes = []
    for caminho, dados in estados:
        for fid, item in followups_obrigatorios(dados):
            pendentes.append((caminho, fid, item))

    # Referência SEM NÚMERO é decidível offline, e é acusada em qualquer execução: âncora
    # que não nomeia uma issue não é âncora, e isso não depende de `gh`.
    com_numero = []
    for caminho, fid, item in pendentes:
        ref = item.get("backlog_ref")
        if item.get("status") not in FOLLOWUP_RESOLVIDOS:
            continue   # dívida ABERTA: o achado é de state-closed-followup, no motor
        if not isinstance(ref, str) or not ref.strip():
            continue   # achado de followup-tracked-ref, no motor (offline)
        if RE_URL.match(ref.strip()):
            com_numero.append((caminho, fid, ref.strip()))
            continue
        if RE_NUMERO_DE_ISSUE.search(ref) is None:
            achado("2b", "backlog-ref-verifiable", rel_de(caminho),
                   "follow-up %s obrigatório com backlog_ref %r, que NÃO nomeia número de "
                   "issue nenhum: âncora sem número não é âncora, e isto é decidível sem "
                   "`gh`" % (fid, ref))
            continue
        com_numero.append((caminho, fid, ref.strip()))

    if not com_numero:
        camada("2b", True,
               "executada: nenhum follow-up obrigatório com backlog_ref a confrontar "
               "(%d follow-up(s) obrigatório(s) no total)" % len(pendentes))
        return

    pode = bool(issue_oracle) or GH
    if not pode:
        alvos_nomeados = ", ".join("%s=%s" % (fid, ref) for _c, fid, ref in com_numero)
        motivo = ("`gh` ausente ou não autenticado: a existência da issue NÃO foi "
                  "verificada. Estas âncoras ficaram sem confronto: %s" % alvos_nomeados)
        if merge_gate:
            achado("2b", "backlog-ref-verifiable", ".ai/deliveries",
                   "--merge-gate pedido e " + motivo)
            camada("2b", False, "NÃO EXECUTADA sob --merge-gate: " + motivo)
        else:
            # Silêncio é proibido: o achado SAI, com severidade `aviso`, declarando a
            # não-verificação. É a mesma construção de checkpoint-decision-ref no motor —
            # o achado existe nos dois ramos, e o que muda é se ele bloqueia.
            achado("2b", "backlog-ref-verifiable", ".ai/deliveries", motivo,
                   severidade="aviso")
            camada("2b", False, "não executada: " + motivo)
        return

    nota = " [oráculo de issue SUBSTITUÍDO: %s]" % issue_oracle if issue_oracle else ""
    for caminho, fid, ref in com_numero:
        existe, erro = issue_existe(ref)
        if erro is not None:
            achado("2b", "backlog-ref-verifiable", rel_de(caminho),
                   "follow-up %s: %s" % (fid, erro))
            continue
        if existe:
            continue
        achado("2b", "backlog-ref-verifiable", rel_de(caminho),
               "follow-up %s obrigatório com backlog_ref %r apontando para issue que NÃO "
               "EXISTE: dívida com âncora que aponta para lugar nenhum é pior que nenhuma "
               "dívida registrada — ela consome a sensação de ter tratado o risco e não "
               "trata nada" % (fid, ref))
    camada("2b", True, "executada: %d âncora(s) de dívida obrigatória confrontada(s)%s"
           % (len(com_numero), nota))


# ============================================================================== CAMADA 3
def registros_de_auditoria(base_root):
    base = os.path.join(base_root, ARQUIVO_MORTO_REL)
    out = []
    if not os.path.isdir(base):
        return out
    for atual, dirs, nomes in os.walk(base):
        dirs[:] = sorted(dirs)
        for nome in sorted(nomes):
            if nome.endswith(SUFIXO_AUDIT):
                out.append(os.path.join(atual, nome))
    return out


def ultimo_commit(base_root, caminho):
    """(instante, motivo_de_nao_execucao). Usa git, nunca `gh`."""
    if shutil.which("git") is None:
        return None, "git ausente no PATH"
    try:
        proc = subprocess.run(
            ["git", "-C", base_root, "log", "-1", "--format=%cI", "--", caminho],
            capture_output=True, text=True, timeout=30)
    except Exception as exc:  # noqa: BLE001
        return None, "git log falhou: %s" % exc.__class__.__name__
    if proc.returncode != 0:
        return None, "git log exit %d (o diretório é um repositório git?)" % proc.returncode
    saida = proc.stdout.strip()
    if not saida:
        return None, "nenhum commit toca o arquivo"
    return instante_livre(saida), None


def camada_3():
    """Imutabilidade do arquivo morto.

    Registro com `closed_at` preenchido NÃO é reescrito: correção de métrica é EVENTO NOVO
    no arquivo, nunca a troca do valor antigo pelo novo. O que faz um arquivo morto valer
    alguma coisa é precisamente ele não mudar.

    LIMITE DECLARADO: arquivo que nenhum commit toca sai como NÃO AFERIDO, nomeado, e não
    como achado. É o caso normal do closeout que acabou de gravar o registro e ainda não
    comitou — tratá-lo como violação reprovaria todo fechamento no instante em que ele
    acontece, que é falso-positivo que ensina o time a desligar a camada."""
    if not root:
        camada("3", False,
               "não executada: a camada 3 precisa de --root (ela varre "
               "<root>/.ai/deliveries/_archive/ e consulta o git daquele repositório)")
        return
    registros = registros_de_auditoria(root)
    if not registros:
        camada("3", True, "executada: nenhum registro em %s/" % ARQUIVO_MORTO_REL)
        return
    aferidos = 0
    nao_aferidos = []
    for caminho in registros:
        rel = rel_de(caminho)
        try:
            with open(caminho, encoding="utf-8") as fh:
                dados = json.load(fh)
        except Exception as exc:
            achado("3", "archive-immutable", rel,
                   "registro não pôde ser lido como JSON (%s: %s) — entrada que o "
                   "verificador não compreende é achado, nunca ausência de achado"
                   % (exc.__class__.__name__, exc))
            continue
        if not isinstance(dados, dict):
            achado("3", "archive-immutable", rel, "topo do registro não é objeto JSON")
            continue
        fechado = instante_livre(dados.get("closed_at"))
        if fechado is None:
            nao_aferidos.append("%s (sem closed_at utilizável)" % rel)
            continue
        commit, motivo = ultimo_commit(root, caminho)
        if commit is None:
            nao_aferidos.append("%s (%s)" % (rel, motivo))
            continue
        aferidos += 1
        if commit > fechado:
            achado("3", "archive-immutable", rel,
                   "o último commit que toca este registro é de %s, POSTERIOR ao closed_at "
                   "declarado dentro dele (%s): arquivo morto é imutável depois de "
                   "fechado, e correção de métrica é evento NOVO no arquivo, nunca a troca "
                   "do valor antigo pelo novo"
                   % (commit.isoformat() + "Z", dados.get("closed_at")))
    veredito = "executada: %d registro(s) aferido(s)" % aferidos
    if nao_aferidos:
        veredito += " · NÃO AFERIDOS (nomeados, nunca calados): %s" % "; ".join(nao_aferidos)
    camada("3", True, veredito)

# ============================================================================== CAMADA 4
# As linhas que o commit da fatia carrega. Linha própria em QUALQUER parágrafo da mensagem,
# e não só no bloco de trailers do fim: o squash do GitHub junta as mensagens das fatias no
# corpo do commit final, e as linhas sobrevivem lá dentro sem serem trailer.
RE_LINHA_ENTREGA = re.compile(r"^[ \t]*Delivery:[ \t]*([A-Z][A-Z0-9]*-[A-Za-z0-9]+)[ \t]*$",
                              re.M)
RE_LINHA_TASK = re.compile(r"^[ \t]*Task:[ \t]*(.+?)[ \t]*$", re.M)
RE_LINHA_REQ = re.compile(r"^[ \t]*Req:[ \t]*(.+?)[ \t]*$", re.M)
RE_TASK = re.compile(r"\bTASK-[A-Za-z0-9]+\b")
RE_REQ = re.compile(r"\bREQ-[A-Za-z0-9]+\b")

# O vocabulário de task dividido pelo que o git sabe. `done` e `reviewing` afirmam que a
# fatia foi implementada: sem commit que a nomeie, é nota sem fato. `pending`, `ready` e
# `blocked` afirmam que ela não começou: com commit que a nomeia, o estado está atrasado.
# `in_progress` e `changes_requested` admitem os dois e ficam fora das duas pernas.
TASK_IMPLEMENTADA = ("done", "reviewing")
TASK_NAO_COMECADA = ("pending", "ready", "blocked")
FATIAS_ARQUIVOS = ("planning.md", "intake.md")


def commits_das_fatias(base_root):
    """({(entrega, task): [(sha7, {REQ})]}, motivo_de_nao_execucao). Usa git, nunca `gh`."""
    if shutil.which("git") is None:
        return None, "git ausente no PATH"
    try:
        proc = subprocess.run(
            ["git", "-C", base_root, "log", "--format=%H%x1f%B%x1e"],
            capture_output=True, text=True, timeout=60)
    except Exception as exc:  # noqa: BLE001
        return None, "git log falhou: %s" % exc.__class__.__name__
    if proc.returncode != 0:
        return None, "git log exit %d (o diretório é um repositório git com commit?)" \
            % proc.returncode
    out = {}
    for bloco in proc.stdout.split("\x1e"):
        if "\x1f" not in bloco:
            continue
        sha, corpo = bloco.split("\x1f", 1)
        entregas = RE_LINHA_ENTREGA.findall(corpo)
        if len(entregas) != 1:
            continue  # sem entrega, ou com duas: o commit não nomeia UMA fatia
        tasks = set()
        for linha in RE_LINHA_TASK.findall(corpo):
            tasks.update(RE_TASK.findall(linha))
        reqs = set()
        for linha in RE_LINHA_REQ.findall(corpo):
            reqs.update(RE_REQ.findall(linha))
        for tid in tasks:
            out.setdefault((entregas[0], tid), []).append((sha.strip()[:7], reqs))
    return out, None


def reqs_da_linha(dir_entrega, tid):
    """{REQ} da coluna REQ da linha de fatia de `tid`, ou None sem a linha.

    LIMITE DECLARADO: leitura POSICIONAL e mínima (terceira célula da linha cuja primeira
    célula traz o id), sem o escape de pipe do motor. A forma da tabela é do motor de lint;
    esta camada só confronta o id."""
    for nome in FATIAS_ARQUIVOS:
        caminho = os.path.join(dir_entrega, nome)
        if not os.path.isfile(caminho):
            continue
        try:
            linhas = open(caminho, encoding="utf-8").read().splitlines()
        except (OSError, UnicodeDecodeError):
            return None
        for linha in linhas:
            celulas = [c.strip() for c in linha.strip().strip("|").split("|")]
            if len(celulas) > 2 and RE_TASK.findall(celulas[0]) == [tid]:
                return set(RE_REQ.findall(celulas[2]))
    return None


def camada_4(estados):
    """Commit é fato, nota é intenção.

    LIMITE DECLARADO: a regra é portada_aviso e --severity erro NÃO a promove. Ela lê o
    histórico git do repositório filho, que o framework não governa: rebase, squash sem as
    linhas e import de histórico apagam a evidência sem ninguém ter mentido no estado."""
    if not root:
        camada("4", False,
               "não executada: a camada 4 precisa de --root (ela consulta o git do "
               "repositório que contém .ai/deliveries/)")
        return
    if not estados:
        camada("4", False, "não executada: sem estado, não há task a confrontar")
        return
    commits, motivo = commits_das_fatias(root)
    if commits is None:
        camada("4", False, "não executada: %s" % motivo)
        return
    confrontos = 0
    for caminho, dados in estados:
        if dados.get("final_status") is not None:
            continue  # entrega encerrada não avança; o closeout é o resumo durável dela
        entrega = dados.get("id")
        tasks = dados.get("tasks")
        if not isinstance(entrega, str) or not isinstance(tasks, dict):
            continue  # forma é achado do motor (state-form-comprehensible)
        rel = rel_de(caminho)
        for tid in sorted(tasks):
            item = tasks[tid]
            status = item.get("status") if isinstance(item, dict) else None
            nomeiam = commits.get((entrega, tid), [])
            confrontos += 1
            if status in TASK_IMPLEMENTADA and not nomeiam:
                achado("4", "slice-commit-evidence", rel,
                       "task %s está em %r e NENHUM commit nomeia `Delivery: %s` e "
                       "`Task: %s`: implementação declarada sem o commit que a prova é "
                       "nota sem fato" % (tid, status, entrega, tid))
            elif status in TASK_NAO_COMECADA and nomeiam:
                achado("4", "slice-commit-evidence", rel,
                       "o commit %s nomeia %s/%s e o estado ainda a declara %r: commit é "
                       "fato, nota é intenção — o estado está atrasado, e é ele que se "
                       "corrige" % (nomeiam[0][0], entrega, tid, status))
            if not nomeiam:
                continue
            da_linha = reqs_da_linha(os.path.dirname(caminho), tid)
            if da_linha is None:
                continue  # linha ausente é achado do motor (slice-row-exists)
            for sha7, reqs in nomeiam:
                fora = sorted(reqs - da_linha)
                if fora:
                    achado("4", "slice-commit-evidence", rel,
                           "o commit %s declara `Req: %s` para %s e a coluna REQ da linha "
                           "de fatia diz %s: o commit fecha requisito que a fatia não "
                           "declarou" % (sha7, ", ".join(fora), tid,
                                         ", ".join(sorted(da_linha)) or "nenhum"))
    camada("4", True, "executada: %d task(s) confrontada(s) com %d par(es) entrega/task "
           "nomeados no git" % (confrontos, len(commits)))


# ================================================================================ execução
if descoberta_vazia:
    camada("1", True, "nenhum estado de entrega sob %s/.ai/deliveries/ — nada a verificar"
           % root)
    camada("2", False, "não executada: sem estado, não há cadeia a ancorar")
    camada("2b", False, "não executada: sem estado, não há dívida a ancorar")
    camada_3()
    camada_4([])
else:
    faltando = [a for a in alvos if not os.path.isfile(a)]
    for a in faltando:
        achado("1", SEM_ID_DE_CATALOGO, rel_de(a),
               "caminho de estado inexistente")

    estados = []
    for a in alvos:
        if not os.path.isfile(a):
            continue
        rel = rel_de(a)
        try:
            with open(a, encoding="utf-8") as fh:
                dados = json.load(fh)
        except Exception as exc:
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "estado não pôde ser lido como JSON (%s: %s) — entrada que o "
                   "verificador não compreende é achado, nunca ausência de achado"
                   % (exc.__class__.__name__, exc))
            continue
        if not isinstance(dados, dict):
            achado("1", SEM_ID_DE_CATALOGO, rel,
                   "topo do estado não é objeto JSON")
            continue
        estados.append((a, dados))

    for caminho, dados in estados:
        camada_1(caminho, dados)
    camada("1", True, "executada: %d estado(s) verificado(s) · versão vigente: %s"
           % (len(estados), vigente or "(desconhecida)"))
    camada_2(estados)
    camada_2b(estados)
    camada_3()
    camada_4(estados)

erros = [a for a in achados if a[4] == "erro"]

if emitir_json:
    sys.stdout.write(json.dumps({
        "gh": GH,
        "severidade_portadas": severidade_portadas,
        "camadas": [{"numero": n, "executada": e, "veredito": v}
                    for n, e, v in camadas],
        "achados": [{"camada": c, "regra": r, "caminho": p, "mensagem": m,
                     "severidade": s} for c, r, p, m, s in achados],
    }, ensure_ascii=False, indent=2) + "\n")
else:
    sys.stdout.write("verify.sh — `gh`: %s · severidade das portadas: %s\n"
                     % ("disponível" if GH else "ausente", severidade_portadas))
    for numero, executada, veredito in camadas:
        sys.stdout.write("  camada %-2s %s %s\n"
                         % (numero, "EXECUTADA     " if executada
                            else "NÃO EXECUTADA ", veredito))
    for c, r, p, m, s in achados:
        sys.stdout.write("  achado [camada %s · %s · %s] %s: %s\n" % (c, r, s, p, m))
    if erros:
        sys.stdout.write("verify.sh: FAIL — %d achado(s) de erro, %d de aviso\n"
                         % (len(erros), len(achados) - len(erros)))
    else:
        sys.stdout.write("verify.sh: PASS — %d achado(s) de aviso\n" % len(achados))

raise SystemExit(1 if erros else 0)
PY
