#!/usr/bin/env bash
# AI SLDC Framework — um repositório FILHO está apto a operar?
#
# Uso: checks/sanity-install.sh [--root <caminho-do-filho>] [--mode por-repo|global]
#
#   --root   raiz do repositório filho. Padrão: o diretório atual.
#   --mode   modo de instalação. Padrão: detectado pelo que existe em disco.
#
# O resultado é o exit code: 0 apto, 1 com a lista do que reprovou.
#
# ESTE É O GATE DO ONBOARDING. Ele responde a pergunta que decide a adoção: um repositório
# que NÃO É O DONO do framework, recém-instalado e recém-onboardeado, está conforme SEM
# CONSERTO MANUAL? Se precisar de conserto, o conserto revela o que o prompt de onboarding
# não cobre — e o defeito é presumido no framework, não em quem o rodou.
#
# POR QUE ISTO É SCRIPT E NÃO CHECKLIST: ver o cabeçalho de checks/sanity-central.sh.
#
# TODOS os passos correm SEMPRE. Nenhum fica atrás de "if FAIL".
set -u

TARGET="$(pwd -P)"
MODE=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      TARGET="$(cd "$1" 2>/dev/null && pwd -P)" \
        || { echo "erro: --root não é diretório: $1" >&2; exit 1; }
      shift ;;
    --mode)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --mode exige por-repo ou global" >&2; exit 1; }
      MODE="$1"; shift ;;
    -h|--help)
      echo "uso: sanity-install.sh [--root <caminho>] [--mode por-repo|global]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

FAILS=0
ok()   { echo "    ok: $1"; }
fail() { echo "    REPROVOU: $1"; FAILS=$((FAILS + 1)); }

LOGDIR="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
cleanup() { [ -n "${LOGDIR:-}" ] && [ -d "$LOGDIR" ] && rm -rf "$LOGDIR"; return 0; }
trap cleanup EXIT

# ---------------------------------------------------------------- modo
# Fail-closed nos dois extremos: nenhum sinal é "não instalado"; os DOIS sinais é uso misto.
POR_REPO=0
GLOBAL=0
[ -f "$TARGET/.ai/framework.lock" ] && POR_REPO=1
[ -d "$TARGET/.ai/agent" ] && POR_REPO=1
if [ -n "${HOME:-}" ] && [ -f "$HOME/.ai-sldc-framework/.global-install.lock" ] \
   && [ -f "$TARGET/AGENTS.md" ] \
   && grep -qF ".ai-sldc-framework" "$TARGET/AGENTS.md" 2>/dev/null; then
  GLOBAL=1
fi

# O USO MISTO REPROVA INDEPENDENTEMENTE DE --mode, e isso é deliberado: `--mode` diz qual
# modo VERIFICAR, nunca qual modo o repositório tem. Deixar o guard atrás do ramo de detecção
# faria `--mode global` silenciar a condição exata que ele existe para achar — e um
# repositório com as duas instalações sairia APTO por ter sido perguntado da forma certa.
if [ "$POR_REPO" = "1" ] && [ "$GLOBAL" = "1" ]; then
  echo "sanity-install: NÃO APTO — uso misto dos dois modos em $TARGET" >&2
  echo "  há instalação por-repo (.ai/agent ou .ai/framework.lock) E o AGENTS.md aponta" >&2
  echo "  para a raiz global. Ver .ai/docs/PROBLEMAS.md, seção dos dois modos." >&2
  echo "  Com os dois ativos, qual cópia do framework o agente carrega passa a depender da" >&2
  echo "  ordem de leitura — a resposta muda sem nada mudar em disco." >&2
  exit 1
fi

if [ -z "$MODE" ]; then
  if [ "$POR_REPO" = "1" ]; then MODE="por-repo"
  elif [ "$GLOBAL" = "1" ]; then MODE="global"
  else
    echo "sanity-install: NÃO APTO — não detectei instalação nenhuma em $TARGET" >&2
    echo "  por-repo: rode 'AISLDC_SOURCE=<origem> bash install.sh <tag>' na raiz." >&2
    echo "  global:   rode 'bash install-global.sh <tag>' e então 'init-project.sh'." >&2
    exit 1
  fi
fi

case "$MODE" in
  por-repo|global) ;;
  *) echo "erro: --mode inválido: $MODE (por-repo | global)" >&2; exit 1 ;;
esac

# Raiz do payload: dentro do repositório no modo por-repo, fora dele no global.
if [ "$MODE" = "por-repo" ]; then
  PAYLOAD="$TARGET/.ai"
else
  PAYLOAD="${HOME:-}/.ai-sldc-framework/framework"
fi

echo "sanity-install — filho em $TARGET (modo $MODE · payload em $PAYLOAD)"
echo ""

# ------------------------------------------------------------------- passo 1
echo "passo 1 — install-check"
if [ "$MODE" = "por-repo" ]; then
  if bash "$PAYLOAD/lint/validate.sh" --install-check --root "$TARGET" \
       >"$LOGDIR/ic.log" 2>&1; then
    ok "install-check verde"
  else
    fail "install-check reprovou"
    sed 's/^/      | /' "$LOGDIR/ic.log" | tail -25
  fi
else
  # No modo global o layout de .ai/ é PARCIAL por projeto: os destinos FRAMEWORK moram
  # fora. O validate.sh exigiria .ai/agent/ e reprovaria por projeto — então o que vale
  # aqui é a integridade do PAYLOAD GLOBAL, uma vez, mais o lint de artefato do projeto.
  if [ -d "$PAYLOAD" ]; then
    ok "payload global presente em $PAYLOAD"
  else
    fail "payload global ausente: $PAYLOAD (rode install-global.sh <tag>)"
  fi
  if [ -f "${HOME:-}/.ai-sldc-framework/.global-install.lock" ]; then
    ok "lock global presente"
  else
    fail "lock global ausente: ~/.ai-sldc-framework/.global-install.lock"
  fi
  echo "    nota: no modo global o install-check de layout NÃO se aplica por projeto —"
  echo "          os destinos FRAMEWORK moram fora do repositório, por desenho."
fi
echo ""

# ------------------------------------------------------------------- passo 2
echo "passo 2 — lint completo (severidade erro em classe REPOSITÓRIO)"
MOTOR="$PAYLOAD/lint/check-artifacts.py"
if [ "$MODE" = "por-repo" ]; then
  if bash "$PAYLOAD/lint/validate.sh" --root "$TARGET" >"$LOGDIR/full.log" 2>&1; then
    ok "validate.sh em modo completo verde"
  else
    fail "validate.sh em modo completo reprovou"
    sed 's/^/      | /' "$LOGDIR/full.log" | tail -40
  fi
elif [ -f "$MOTOR" ]; then
  if python3 "$MOTOR" --root "$TARGET" --severity erro --repo-class-severity erro \
       >"$LOGDIR/full.log" 2>&1; then
    ok "motor de lint verde sobre os artefatos do projeto"
  else
    fail "motor de lint reprovou sobre os artefatos do projeto"
    sed 's/^/      | /' "$LOGDIR/full.log" | tail -40
  fi
else
  fail "motor de lint ausente: $MOTOR"
fi
echo ""

# ------------------------------------------------------------------- passo 3
echo "passo 3 — orçamento local do AGENTS.md e marcador de verificação dos comandos"
# DELEGADO AO PASSO 2, e dito aqui em vez de duplicado: "o AGENTS.md não é mais stub" é a
# regra `agents-local-filled` do motor, que correu no passo 2 com severidade `erro`.
# Reimplementá-la aqui criaria duas cópias da mesma verificação em lugares diferentes — a
# trava que existe em dois lugares e concorda em nenhum.
#
# O QUE ESTE PASSO ACRESCENTA, e nenhuma regra do motor cobra:
#   - o ORÇAMENTO de 80 linhas locais, declarado pelo prompt de onboarding. Um AGENTS.md que
#     estourou o teto passa no lint e deixa de ser lido;
#   - o VALOR do marcador de verificação de cada comando: `ok` ou `falhou: <motivo>`.
#     Marcador presente com valor de placeholder (`<ok | falhou: motivo>`) é marcador que
#     não afirma nada, e é exatamente o que um stub tem.
echo "    nota: 'não é mais stub' é delegado ao passo 2 (regra agents-local-filled)."
if python3 - "$TARGET/AGENTS.md" >"$LOGDIR/agents.log" 2>&1 <<'PY'
import os
import sys

caminho = sys.argv[1]
START = "<!-- aisldc:managed:start -->"
END = "<!-- aisldc:managed:end -->"
TETO_LOCAL = 80

if not os.path.isfile(caminho):
    print("AGENTS.md ausente")
    raise SystemExit(1)

texto = open(caminho, encoding="utf-8").read()
i, j = texto.find(START), texto.find(END)
if i == -1 or j == -1 or j < i:
    print("AGENTS.md sem o bloco gerenciado íntegro: o repositório fica sem governança")
    raise SystemExit(1)

fora = texto[:i] + texto[j + len(END):]
locais = [l for l in fora.splitlines() if l.strip()]
if not locais:
    print("AGENTS.md não tem NENHUMA linha local fora do bloco gerenciado: o onboarding "
          "não rodou, e o repositório não disse nada sobre si mesmo")
    raise SystemExit(1)
if len(locais) > TETO_LOCAL:
    print("AGENTS.md tem %d linhas locais e o teto é %d: acima do teto o regimento deixa "
          "de ser lido" % (len(locais), TETO_LOCAL))
    raise SystemExit(1)

# Comando sem marcador de verificação é comando que ninguém executou. O prompt de
# onboarding é explícito: comando não executado NÃO ENTRA.
if "Comandos do repositório" in fora:
    dentro = False
    comandos, sem_marcador = 0, []
    for linha in fora.splitlines():
        if linha.startswith("```"):
            dentro = not dentro
            continue
        if dentro and linha.strip() and not linha.strip().startswith("#"):
            comandos += 1
            if "# verificado:" not in linha:
                sem_marcador.append((linha.strip(), "sem marcador de verificação"))
                continue
            valor = linha.split("# verificado:", 1)[1].strip()
            if not (valor == "ok" or valor.startswith("falhou:")):
                sem_marcador.append(
                    (linha.strip(),
                     "marcador com valor %r, que não é 'ok' nem 'falhou: <motivo>'" % valor))
    if comandos == 0:
        print("a seção 'Comandos do repositório' não tem nenhum comando: é a seção que "
              "define a velocidade do loop do agente")
        raise SystemExit(1)
    for cmd, motivo in sem_marcador:
        print("comando %r: %s — comando não executado não entra" % (cmd, motivo))
    if sem_marcador:
        raise SystemExit(1)
    print("  %d linha(s) local(is) · %d comando(s), todos com marcador de verificação"
          % (len(locais), comandos))
else:
    print("  %d linha(s) local(is) · seção de comandos ausente" % len(locais))
    raise SystemExit(1)
PY
then
  sed 's/^/  /' "$LOGDIR/agents.log"
  ok "AGENTS.md dentro do teto de linhas locais, com todo comando marcado como verificado"
else
  sed 's/^/      | /' "$LOGDIR/agents.log"
  fail "orçamento local do AGENTS.md ou marcador de verificação dos comandos"
fi
echo ""

# ------------------------------------------------------------------- passo 4
echo "passo 4 — .ai/context/ com >= 1 tema conforme"
if python3 - "$TARGET" "$PAYLOAD" >"$LOGDIR/ctx.log" 2>&1 <<'PY'
import os
import re
import sys

target, payload = sys.argv[1], sys.argv[2]
base = os.path.join(target, ".ai", "context")
motor = os.path.join(payload, "lint", "check-artifacts.py")

# O TETO é LIDO da constante do motor, nunca redeclarado: é o mesmo dono de
# context-line-budget. Fail-closed: constante que não se acha é reprovação.
teto = None
try:
    m = re.search(r"^CONTEXT_TETO_LINHAS\s*=\s*(\d+)\s*$",
                  open(motor, encoding="utf-8").read(), re.M)
    teto = int(m.group(1)) if m else None
except OSError:
    pass
if teto is None:
    print("não encontrei CONTEXT_TETO_LINHAS em %s: o teto tem um dono só, e redeclarar o "
          "número aqui seria a trava que existe em dois lugares" % motor)
    raise SystemExit(1)

if not os.path.isdir(base):
    print(".ai/context/ ausente")
    raise SystemExit(1)

temas = [n for n in sorted(os.listdir(base)) if n.endswith(".md") and n != "README.md"]
if not temas:
    print(".ai/context/ tem só o README.md do stub: o onboarding não produziu nenhum tema, "
          "e repositório sem contexto não ensina padrão nenhum ao agente")
    raise SystemExit(1)

RE_PADRAO = re.compile(r"^##\s+Padr[ãa]o:\s*(.+?)\s*$")
problemas = []
conformes = 0
for nome in temas:
    rel = ".ai/context/" + nome
    linhas = open(os.path.join(base, nome), encoding="utf-8").read().splitlines()
    if not any(l.strip().lower().startswith("## resumo") for l in linhas):
        problemas.append("%s sem '## Resumo'" % rel)
        continue
    blocos = [m.group(1) for m in (RE_PADRAO.match(l) for l in linhas) if m]
    if not blocos:
        problemas.append("%s sem nenhum bloco '## Padrão: <nome>'" % rel)
        continue
    if len(linhas) > teto:
        problemas.append("%s tem %d linhas e o teto é %d" % (rel, len(linhas), teto))
        continue
    conformes += 1
    print("  %s: %d linha(s), %d padrão(ões)" % (rel, len(linhas), len(blocos)))

for p in problemas:
    print(p)
if conformes == 0:
    print("nenhum tema conforme em .ai/context/")
    raise SystemExit(1)
if problemas:
    raise SystemExit(1)
print("  %d tema(s) conforme(s), teto %d lido da constante do motor" % (conformes, teto))
PY
then
  sed 's/^/  /' "$LOGDIR/ctx.log"
  ok ".ai/context/ com tema conforme"
else
  sed 's/^/      | /' "$LOGDIR/ctx.log"
  fail ".ai/context/ não está apto"
fi
echo ""

# ------------------------------------------------------------------- passo 5
echo "passo 5 — índice do slot de skills do time presente"
if [ -f "$TARGET/.ai/skills/local/INDEX.md" ]; then
  ok "existe: .ai/skills/local/INDEX.md"
  if grep -qF "nem sobrepõem gate" "$TARGET/.ai/skills/local/INDEX.md"; then
    ok "o índice traz a regra anti-sobreposição"
  else
    fail "o índice NÃO traz a regra anti-sobreposição: skill local que sobrepõe gate é a
          única coisa que o slot não pode fazer, e o lugar onde isso é dito é o índice"
  fi
else
  fail "ausente: .ai/skills/local/INDEX.md — a política de carregamento manda verificá-lo
        em cada etapa, e a verificação fica sempre negativa sem nada acusar"
fi
echo ""

# ------------------------------------------------------------------- veredito
echo "sanity-install: 5 passos executados · reprovações: $FAILS"
if [ "$FAILS" -eq 0 ]; then
  echo "sanity-install: APTO A OPERAR"
  exit 0
fi
echo "sanity-install: NÃO APTO"
exit 1
