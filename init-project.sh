#!/usr/bin/env bash
# AI SLDC Framework — inicialização de projeto no modo GLOBAL.
#
# Uso: init-project.sh
#
# Roda na RAIZ do repositório git que vai usar o framework instalado globalmente.
#
# O QUE ELE FAZ: cria AGENTS.md (do stub global), .ai/deliveries/, .ai/context/ e
# .ai/skills/local/ — e NADA MAIS.
#
# O QUE ELE NÃO FAZ: copiar o framework. No modo global o payload mora UMA VEZ em
# ~/.ai-sldc-framework/framework, travado na tag instalada, e este repositório só carrega o
# que é dele: contexto, entregas e skills do time.
#
# Variáveis de ambiente:
#   HOME   raiz do usuário, respeitada em todo caminho — é o que permite à suíte rodar
#          contra um HOME temporário sem tocar a máquina de quem a roda.
set -u

die() { echo "erro: $*" >&2; exit 1; }

MARKER_START='<!-- aisldc:managed:start -->'
MARKER_END='<!-- aisldc:managed:end -->'
GLOBAL_ROOT_TOKEN='<aisldc-global-root>'

case "${1:-}" in
  -h|--help) echo "uso: init-project.sh  (na raiz do repositório git)"; exit 0 ;;
  "") ;;
  *) die "este script não recebe argumentos. Veja --help." ;;
esac

[ -n "${HOME:-}" ] || die "HOME não está definida"
GLOBAL_DIR="$HOME/.ai-sldc-framework"
PAYLOAD_DIR="$GLOBAL_DIR/framework"
GLOBAL_LOCK="$GLOBAL_DIR/.global-install.lock"

# ------------------------------------------------------------- 1. raiz de repo git
TARGET="$(pwd -P)"
GIT_TOP="$(git -C "$TARGET" rev-parse --show-toplevel 2>/dev/null)" \
  || die "não é um repositório git: $TARGET"
GIT_TOP="$(cd "$GIT_TOP" && pwd -P)"
[ "$GIT_TOP" = "$TARGET" ] \
  || die "execute na raiz do repositório git. raiz: $GIT_TOP · atual: $TARGET"

# --------------------------------------------------------- 2. GUARD DE USO MISTO
# Os dois modos ativos no mesmo repositório produzem DUAS cópias do framework em versões
# diferentes — e qual delas o agente carrega passa a depender da ordem de leitura. A
# resposta do agente muda sem nada mudar em disco, que é a classe de defeito mais cara de
# diagnosticar que existe.
#
# O sinal é a instalação por-repo: .ai/agent/ (destino FRAMEWORK) ou .ai/framework.lock.
# Fail-closed: havendo qualquer um dos dois, este script NÃO escreve nada.
MISTO=""
[ -d "$TARGET/.ai/agent" ] && MISTO="$MISTO .ai/agent/"
[ -f "$TARGET/.ai/framework.lock" ] && MISTO="$MISTO .ai/framework.lock"

if [ -n "$MISTO" ]; then
  cat >&2 <<EOF
erro: uso misto dos dois modos de instalação. Nada foi alterado.

Este repositório JÁ TEM instalação por-repo. Encontrei:$MISTO

Os dois modos não convivem. Com os dois ativos existem duas cópias do framework, em
versões possivelmente diferentes, e qual delas o agente carrega passa a depender da ordem
de leitura — a resposta muda sem nada mudar em disco.

Escolha UM:

  POR-REPO  o payload vive em .ai/ dentro deste repositório, versionado com ele.
            Não rode init-project.sh. Continue com:
              AISLDC_SOURCE=<origem> bash install.sh <tag>

  GLOBAL    o payload vive em $PAYLOAD_DIR, travado numa tag,
            compartilhado entre repositórios. Para migrar, remova do repositório os
            destinos de classe FRAMEWORK e o lock por-repo:
              .ai/agent .ai/bin .ai/commands .ai/docs .ai/lint .ai/metrics .ai/templates
              .ai/skills (MENOS .ai/skills/local) .ai/framework.lock
            PRESERVANDO .ai/context/, .ai/deliveries/ e .ai/skills/local/ — que são
            seus nos dois modos — e então rode init-project.sh de novo.

Ver .ai/docs/PROBLEMAS.md, seção "os dois modos de instalação estão no mesmo repositório".
EOF
  exit 1
fi

# -------------------------------------------------- 3. a instalação global tem de existir
[ -f "$GLOBAL_LOCK" ] || die "não encontrei a instalação global ($GLOBAL_LOCK).
       Rode primeiro, uma vez por máquina:
         bash install-global.sh <tag>"
[ -d "$PAYLOAD_DIR" ] || die "o lock global existe mas o payload não ($PAYLOAD_DIR).
       Rode install-global.sh na tag desejada de novo."
[ -f "$GLOBAL_DIR/stubs/AGENTS.global.stub.md" ] \
  || die "stub ausente na instalação global: stubs/AGENTS.global.stub.md"

VERSAO="$(python3 - "$GLOBAL_LOCK" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
if not isinstance(data, dict):
    raise SystemExit("lock global não é objeto JSON")
v, m = data.get("version"), data.get("mode")
if not isinstance(v, str) or not v:
    raise SystemExit("lock global sem campo version")
if m != "global":
    raise SystemExit("lock global com mode=%r, esperado 'global'" % (m,))
print(v)
PY
)" || die "$GLOBAL_LOCK ilegível ou fora do esperado."

echo "AI SLDC Framework — modo global $VERSAO · payload em $PAYLOAD_DIR"
echo "inicializando $TARGET"

# ------------------------------------------- 4. caminhos REPOSITÓRIO, criados uma vez
criar_dir() {
  if [ -d "$TARGET/$1" ]; then
    echo "  skip (repositório): $1/"
  else
    mkdir -p "$TARGET/$1" || die "não foi possível criar $1"
    echo "  criado (repositório): $1/"
  fi
}

criar_do_stub() {
  stub="$1"; rel="$2"
  if [ -e "$TARGET/$rel" ]; then
    echo "  skip (repositório): $rel"
    return 0
  fi
  [ -f "$GLOBAL_DIR/$stub" ] || die "stub ausente na instalação global: $stub"
  mkdir -p "$(dirname "$TARGET/$rel")" || die "não foi possível criar $(dirname "$rel")"
  cp "$GLOBAL_DIR/$stub" "$TARGET/$rel" || die "falha ao criar $rel"
  echo "  criado (repositório): $rel"
}

criar_dir ".ai/context"
criar_dir ".ai/deliveries"
criar_dir ".ai/skills/local"

criar_do_stub "stubs/context-stub.md"            ".ai/context/README.md"
criar_do_stub "stubs/deliveries-README.md"       ".ai/deliveries/README.md"
criar_do_stub "stubs/skills-local-INDEX.stub.md" ".ai/skills/local/INDEX.md"

# ------------------------------------------------------ 5. HÍBRIDO: AGENTS.md do projeto
REPO_NAME="$(basename "$TARGET")"
AGENTS_RC=0
python3 - "$TARGET/AGENTS.md" "$GLOBAL_DIR/stubs/AGENTS.global.stub.md" "$REPO_NAME" \
  "$PAYLOAD_DIR" "$MARKER_START" "$MARKER_END" "$GLOBAL_ROOT_TOKEN" \
  <<'PY' || AGENTS_RC=$?
import os, sys

target, stub_path, repo_name, raiz, START, END, TOKEN = sys.argv[1:8]

with open(stub_path, encoding="utf-8") as fh:
    stub = fh.read().replace(TOKEN, raiz)

s_i, e_i = stub.find(START), stub.find(END)
if s_i == -1 or e_i == -1 or e_i < s_i:
    print("erro: stub global sem bloco aisldc:managed íntegro", file=sys.stderr)
    raise SystemExit(1)
managed = stub[s_i:e_i + len(END)]

if not os.path.exists(target):
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(stub.replace("<nome-do-repositorio>", repo_name))
    print("  criado (híbrido): AGENTS.md")
    raise SystemExit(0)

with open(target, encoding="utf-8") as fh:
    atual = fh.read()

t_s, t_e = atual.find(START), atual.find(END)
if t_s == -1 or t_e == -1 or t_e < t_s:
    faltando = []
    if t_s == -1:
        faltando.append(START)
    if t_e == -1:
        faltando.append(END)
    if not faltando:
        faltando.append("marcadores fora de ordem (end antes de start)")
    print("aviso: AGENTS.md existe mas o bloco gerenciado não foi encontrado: "
          + ", ".join(faltando), file=sys.stderr)
    print("aviso: AGENTS.md NÃO foi alterado. Reinsira os dois marcadores do bloco "
          "aisldc:managed no arquivo e rode o init de novo.", file=sys.stderr)
    raise SystemExit(3)

novo = atual[:t_s] + managed + atual[t_e + len(END):]
if novo == atual:
    print("  bloco gerenciado já atualizado: AGENTS.md")
else:
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(novo)
    print("  bloco gerenciado atualizado: AGENTS.md")
PY

case "$AGENTS_RC" in
  0) ;;
  3) echo "  AGENTS.md preservado sem atualização do bloco gerenciado." ;;
  *) die "falha ao tratar AGENTS.md" ;;
esac

# --------------------------------------------------------------- 6. verificação final
# No modo global o layout de .ai/ é PARCIAL por projeto: os destinos FRAMEWORK não existem
# aqui. Por isso o --install-check de .ai/lint/validate.sh NÃO é o verificador deste modo —
# ele exigiria .ai/agent/, que neste modo mora fora. Quem verifica um projeto no modo global
# é checks/sanity-install.sh, com --mode global.
echo ""
echo "projeto inicializado no modo global ($VERSAO)."
echo ""
echo "Próximos passos:"
echo "  1. rode o onboarding: $GLOBAL_DIR/onboarding/PROMPT.md"
echo "  2. verifique:         bash $GLOBAL_DIR/checks/sanity-install.sh --root $TARGET --mode global"
exit 0
