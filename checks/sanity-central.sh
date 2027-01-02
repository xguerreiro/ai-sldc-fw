#!/usr/bin/env bash
# AI SLDC Framework — o repositório CENTRAL está apto a publicar?
#
# Uso: checks/sanity-central.sh [--root <caminho>]
#
# O resultado é o exit code: 0 apto, 1 com a lista do que reprovou.
#
# POR QUE ISTO É SCRIPT E NÃO CHECKLIST
# Na linhagem de origem os sanity checks eram documentos de 80 linhas em markdown,
# "executados" por leitura. Uma rodada de verificação encontrou o repositório central NÃO
# APTO com 11 reprovações que ninguém tinha visto — porque ler uma checklist e executá-la
# são atividades diferentes, e só uma delas tem exit code.
#
# TODOS os passos correm SEMPRE. Nenhum fica atrás de "if FAIL": um passo que não roda é um
# passo sobre o qual o relatório final mente por omissão.
#
# ESTE SCRIPT NÃO SUBSTITUI OS GATES — ele os INVOCA, e acrescenta o que nenhum deles vê:
# a honestidade do catálogo (nenhuma regra `severity: erro` sem executor), a proveniência da
# versão (LATEST == CHANGELOG == tag anotada) e as três peças da regra de ouro.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
DELEGADOS=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$(cd "$1" && pwd -P)"; shift ;;
    --delegated=*) DELEGADOS="$(printf '%s' "${1#--delegated=}" | tr ',' ' ')"; shift ;;
    --delegated)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --delegated exige uma lista" >&2; exit 1; }
      DELEGADOS="$(printf '%s' "$1" | tr ',' ' ')"; shift ;;
    -h|--help)
      echo "uso: sanity-central.sh [--root <caminho>] [--delegated mutation[,...]]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

# --------------------------------------------------------------------- DELEGAÇÃO
# Um gate DELEGADO não é executado aqui: o veredito dele vem de outro lugar, e esse lugar é
# NOMEADO na saída e no veredito final. Existe por um motivo medido, não por conveniência:
# `checks/mutation.sh` completo leva ~17 min, e na CI ele roda SHARDADO em quatro fatias com
# o veredito do piso num job de agregação. Rodá-lo de novo aqui dobraria o caminho crítico
# para medir o mesmo número duas vezes.
#
# DELEGAÇÃO NÃO É DISPENSA, e a diferença está no veredito: com qualquer gate delegado a
# saída final diz "APTO A PUBLICAR, COM N GATE(S) DELEGADO(S)" e os nomeia. Quem lê sabe o
# que este script mediu e o que ele não mediu. A delegação é SEMPRE explícita no chamador —
# não existe valor padrão, porque ausência de medição não é aprovação.
NOMES_DELEGAVEIS="mutation"
for d in $DELEGADOS; do
  case " $NOMES_DELEGAVEIS " in
    *" $d "*) ;;
    *) echo "erro: --delegated não conhece $d (delegáveis: $NOMES_DELEGAVEIS)" >&2
       exit 1 ;;
  esac
done

delegado() {
  for d in $DELEGADOS; do [ "$d" = "$1" ] && return 0; done
  return 1
}

FAILS=0
LOGDIR="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
cleanup() { [ -n "${LOGDIR:-}" ] && [ -d "$LOGDIR" ] && rm -rf "$LOGDIR"; return 0; }
trap cleanup EXIT

ok()   { echo "    ok: $1"; }
fail() { echo "    REPROVOU: $1"; FAILS=$((FAILS + 1)); }

# Roda um gate pelo EXIT CODE e guarda a saída. Saída só é impressa quando reprova: um
# sanity check que despeja 400 linhas de gate verde deixa de ser lido.
gate() {
  rotulo="$1"; shift
  if "$@" >"$LOGDIR/gate.log" 2>&1; then
    ok "$rotulo"
  else
    fail "$rotulo (exit $?)"
    sed 's/^/      | /' "$LOGDIR/gate.log" | tail -25
  fi
}

echo "sanity-central — repositório central em $ROOT"
echo ""

# ------------------------------------------------------------------- passo 1
echo "passo 1 — os gates do repositório central, por exit code"
# O check 6 do validate-source.sh roda a suíte adversarial do motor, com os fixtures de
# disco obrigatórios. Rodá-la de novo aqui seria a mesma execução duas vezes.
gate "validate-source.sh (os checks de auto-consistência e a suíte do motor)" \
     bash "$ROOT/framework/lint/validate-source.sh" --root "$ROOT"
gate "check-examples.sh (conformidade dos exemplares)" \
     bash "$ROOT/framework/lint/check-examples.sh" --root "$ROOT"
gate "selftest-source.sh (suíte adversarial dos checks de fonte)" \
     bash "$ROOT/checks/selftest-source.sh" --root "$ROOT"
if delegado mutation; then
  echo "    DELEGADO: mutation.sh (furo da suíte, no piso declarado) — o veredito do piso"
  echo "              vem do job de agregação das fatias, NÃO deste script."
else
  gate "mutation.sh (furo da suíte, no piso declarado)" \
       bash "$ROOT/checks/mutation.sh" --root "$ROOT"
fi
gate "mutation.sh --selftest (o agregador morde)" \
     bash "$ROOT/checks/mutation.sh" --selftest
gate "install-fixture.sh (instalação contra cobaia real)" \
     bash "$ROOT/checks/install-fixture.sh" --root "$ROOT"
gate "walking-skeleton.sh (composição da máquina de estados)" \
     bash "$ROOT/checks/walking-skeleton.sh" --check
gate "harness-run-selftest.sh (o veredito do harness morde)" \
     bash "$ROOT/checks/harness-run-selftest.sh" --root "$ROOT"
gate "new-delivery-selftest.sh (o gerador de esqueleto de entrega)" \
     bash "$ROOT/checks/new-delivery-selftest.sh" --root "$ROOT"
echo ""

# ------------------------------------------------------------------- passo 2
# O QUE NENHUM GATE ACIMA VÊ DE FORMA ISOLADA. Cada asserção aqui tem um defeito real da
# linhagem de origem atrás dela, nomeado no comentário.
echo "passo 2 — honestidade do catálogo, da versão e das três peças da regra de ouro"
if python3 - "$ROOT" >"$LOGDIR/p2.log" 2>&1 <<'PY'
import importlib.util
import json
import os
import re
import subprocess
import sys

root = sys.argv[1]
CATALOGO = os.path.join(root, "framework", "lint", "rules.yaml")
MOTOR = os.path.join(root, "framework", "lint", "check-artifacts.py")
SUITE = os.path.join(root, "framework", "lint", "selftest-artifacts.py")
DECISOES = os.path.join(root, "docs", "decisions")
achados = []


def achado(t):
    achados.append(t)


# ---- 2a: NENHUMA regra `severity: erro` sem executor.
# Na v7.0.0 da linhagem de origem havia SETE regras `severity: erro` sem executado_por:
# elas se apresentavam como gate e não corriam. É a regra constitucional deste framework.
# O catálogo é lido pelo leitor ÚNICO (checks/catalog-reader.py), nunca com json.load
# puro — ver a docstring dele. FAIL-CLOSED na ausência do leitor: cair para o leitor fraco
# em silêncio é exatamente a isenção que ele fecha.
catalogo = None
_lp = os.path.join(root, "checks", "catalog-reader.py")
if not os.path.isfile(_lp):
    achado("2a: checks/catalog-reader.py ausente: o catálogo não pode ser lido com a "
           "trava de chave duplicada, e não há fallback (fail-closed)")
else:
    sys.dont_write_bytecode = True
    try:
        _spec = importlib.util.spec_from_file_location("aisldc_catalog_reader", _lp)
        _leitor = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_leitor)
    except Exception as exc:
        achado("2a: checks/catalog-reader.py não pôde ser importado: %s: %s"
               % (exc.__class__.__name__, exc))
    else:
        catalogo, _problemas = _leitor.ler_catalogo(
            CATALOGO, os.path.relpath(CATALOGO, root))
        for _p in _problemas:
            achado("2a: " + _p)

regras = []
if isinstance(catalogo, dict) and isinstance(catalogo.get("regras"), list):
    regras = [r for r in catalogo["regras"] if isinstance(r, dict)]
elif catalogo is not None:
    achado("2a: %s sem a lista 'regras' (fail-closed)" % os.path.relpath(CATALOGO, root))

if not regras and catalogo is not None:
    achado("2a: catálogo sem nenhuma regra: ausência de trava não é catálogo honesto")

sem_executor = [r.get("id") for r in regras
                if r.get("severity") == "erro" and not r.get("executado_por")]
for rid in sem_executor:
    achado("2a: a regra %r tem severity: erro e NÃO tem executado_por. Ela se apresenta "
           "como gate e não roda — é a regra constitucional deste framework" % (rid,))

# ---- 2b: o executor de cada regra EXISTE em disco.
# Regra com executor nomeado cuja camada é código morto é a mesma doença com outro nome:
# na origem, `backlog-ref-verifiable` apontava para um script cuja camada fazia `grep -oE`
# em sintaxe YAML sobre um arquivo JSON — nunca casava, nunca acusava.
for r in regras:
    ex = r.get("executado_por")
    if not isinstance(ex, str) or not ex:
        continue
    alvo = (os.path.join(root, "framework", "lint", ex) if "/" not in ex
            else os.path.join(root, "framework", ex))
    if not os.path.isfile(alvo):
        achado("2b: a regra %r declara executado_por %r e o arquivo NÃO existe: %s"
               % (r.get("id"), ex, os.path.relpath(alvo, root)))

# ---- 2c: as três peças da regra de ouro, por regra do MOTOR.
# A cobertura é afirmada pela própria suíte, e aqui ela é LIDA em vez de presumida: a suíte
# imprime REGRAS_SEM_FALSIFICANTE e REGRAS_SEM_LEGITIMO, e o valor esperado é "nenhuma".
if not os.path.isfile(SUITE):
    achado("2c: %s ausente: as peças 2 e 3 da regra de ouro ficam sem aferição"
           % os.path.relpath(SUITE, root))
else:
    proc = subprocess.run([sys.executable, SUITE], capture_output=True, text=True)
    marcadores = {}
    for linha in proc.stdout.splitlines():
        if "=" in linha and linha.split("=", 1)[0].isupper():
            k, v = linha.split("=", 1)
            marcadores[k] = v
    if proc.returncode != 0:
        achado("2c: a suíte adversarial reprovou (exit %d): as peças da regra de ouro não "
               "podem ser aferidas sobre suíte vermelha" % proc.returncode)
    for chave in ("REGRAS_SEM_FALSIFICANTE", "REGRAS_SEM_LEGITIMO", "REGRAS_ORFAS"):
        valor = marcadores.get(chave)
        if valor is None:
            achado("2c: a suíte não imprimiu %s: sem o marcador, a cobertura é afirmada e "
                   "não medida" % chave)
        elif valor != "nenhuma":
            achado("2c: %s = %s (exigido: nenhuma)" % (chave, valor))

# ---- 2d: toda DEC-NNN citada tem arquivo, e nenhum arquivo de decisão é órfão do índice.
# O check 7b já cobre o primeiro sentido. O que entra aqui é o SEGUNDO: decisão em disco
# que NINGUÉM cita é decisão que não governa nada.
existentes = {}
if not os.path.isdir(DECISOES):
    achado("2d: docs/decisions/ ausente")
else:
    for nome in sorted(os.listdir(DECISOES)):
        m = re.match(r"^(DEC-\d{3,})-.*\.md$", nome)
        if m:
            existentes[m.group(1)] = nome

RE_DEC = re.compile(r"\b(DEC-\d{3,})\b")
citadas = set()
for base, dirs, nomes in os.walk(root):
    dirs[:] = [d for d in dirs if d != ".git"]
    for nome in nomes:
        caminho = os.path.join(base, nome)
        if os.path.islink(caminho):
            continue
        if os.path.dirname(caminho) == DECISOES:
            continue   # o arquivo da decisão cita o próprio id: não conta como citação
        try:
            texto = open(caminho, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        citadas.update(RE_DEC.findall(texto))

for dec in sorted(citadas - set(existentes)):
    achado("2d: %s é citada e NÃO tem arquivo em docs/decisions/" % dec)
for dec in sorted(set(existentes) - citadas):
    achado("2d: docs/decisions/%s existe e NINGUÉM a cita fora dela mesma. Decisão que "
           "nenhum artefato aponta não governa nada: ou ela é citada de onde vale, ou o "
           "status dela é 'substituída' e aponta a substituta" % existentes[dec])

# ---- 2e: proveniência da versão — LATEST == topo do CHANGELOG == TAG ANOTADA.
# O check 4 de validate-source.sh afere exatamente isto, e é repetido aqui por um motivo de
# ORDEM: este script é rodado DEPOIS da tag, e é o único momento em que a proveniência pode
# fechar. Antes da tag, o check 4 reprova corretamente sobre um estado transitório.
latest = None
try:
    latest = open(os.path.join(root, "LATEST"), encoding="utf-8").read().strip()
except OSError as exc:
    achado("2e: LATEST ilegível: %s" % exc.__class__.__name__)

topo = None
try:
    for linha in open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8"):
        m = re.match(r"^##\s+(v\d+\.\d+\.\d+)", linha)
        if m:
            topo = m.group(1)
            break
except OSError as exc:
    achado("2e: CHANGELOG.md ilegível: %s" % exc.__class__.__name__)

if latest and topo and latest != topo:
    achado("2e: LATEST diz %r e o topo do CHANGELOG diz %r" % (latest, topo))
if topo is None:
    achado("2e: não encontrei nenhuma entrada de versão no topo do CHANGELOG.md")

if latest:
    tipo = subprocess.run(["git", "-C", root, "cat-file", "-t", "refs/tags/" + latest],
                          capture_output=True, text=True)
    valor = tipo.stdout.strip()
    if tipo.returncode != 0:
        achado("2e: a tag %s NÃO EXISTE. O repositório central não está apto a publicar "
               "uma versão cuja tag não foi criada — rode este script DEPOIS da tag"
               % latest)
    elif valor != "tag":
        achado("2e: a tag %s existe como %r, e o ritual exige tag ANOTADA ('tag'). Tag "
               "leve não carrega autor nem mensagem, e o check 4 a recusa" % (latest, valor))

for a in achados:
    print("  " + a)
if achados:
    raise SystemExit(1)
print("  2a: regras severity:erro sem executado_por: 0 (regra constitucional)")
print("  2b: %d regras, todas com o arquivo do executor existindo em disco" % len(regras))
print("  2c: as três peças da regra de ouro: nenhuma regra sem falsificante, sem legítimo "
      "ou órfã")
print("  2d: %d decisões em docs/decisions/, todas citadas e todas com arquivo"
      % len(existentes))
print("  2e: LATEST == topo do CHANGELOG == tag ANOTADA: %s" % latest)
PY
then
  sed 's/^/  /' "$LOGDIR/p2.log"
  ok "honestidade do catálogo, da versão e das três peças"
else
  sed 's/^/  /' "$LOGDIR/p2.log"
  fail "honestidade do catálogo, da versão ou das três peças"
fi
echo ""

# ------------------------------------------------------------------- veredito
N_DELEGADOS="$(printf '%s\n' $DELEGADOS | grep -c . || true)"
echo "sanity-central: 2 passos executados · reprovações: $FAILS · delegados: ${N_DELEGADOS:-0}"
if [ "$FAILS" -eq 0 ]; then
  if [ -n "$DELEGADOS" ]; then
    echo "sanity-central: APTO A PUBLICAR, COM GATE(S) DELEGADO(S):$DELEGADOS"
    echo "sanity-central: o veredito desse(s) gate(s) NÃO foi medido aqui. Para a aptidão"
    echo "sanity-central: completa num caminho só, rode sem --delegated."
  else
    echo "sanity-central: APTO A PUBLICAR"
  fi
  exit 0
fi
echo "sanity-central: NÃO APTO"
exit 1
