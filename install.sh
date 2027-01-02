#!/usr/bin/env bash
# AI SLDC Framework — instalação e upgrade por-repo.
#
# Uso: install.sh <tag>
#
# Origem do payload: variável de ambiente AISLDC_SOURCE (repositório git, local ou
# remoto). Sem ela, a origem é a raiz do repositório git que contém este script.
#
# O script é o bootstrap; o conteúdo instalado vem SEMPRE do clone da tag pedida —
# nunca da árvore de trabalho onde este arquivo está.
set -u

# ---------------------------------------------------------------- caminhos FRAMEWORK
# Lista confrontada com a lista normativa do MANIFEST.md nos dois sentidos pelo
# check 2 de framework/lint/validate-source.sh. Alterar aqui obriga alterar lá.
# aisldc:framework-paths:start
FRAMEWORK_PATHS="
framework/agent
framework/bin
framework/commands
framework/docs
framework/lint
framework/metrics
framework/skills
framework/templates
"
# aisldc:framework-paths:end

# Caminhos sob framework/ que NÃO são instalados no filho. Exclusão não é caminho:
# o instalador sincroniza o caminho inteiro e depois remove estes do destino.
FRAMEWORK_EXCLUDES="
framework/examples
framework/lint/validate-source.sh
framework/lint/check-examples.sh
"

# Caminhos de classe REPOSITÓRIO que vivem DENTRO de um destino de classe FRAMEWORK.
# .ai/skills/local é "nunca tocado" pelo MANIFEST, mas mora sob .ai/skills, que é
# sincronizado por sobrescrita (rm -rf + cp). Sem preservação explícita o upgrade apagaria
# o conteúdo local e o passo 7 o recriaria vazio — perda silenciosa que nem o git status
# acusaria, porque o .gitkeep volta idêntico. Ver MANIFEST.md, seção "Caminho REPOSITÓRIO
# dentro de destino FRAMEWORK".
FRAMEWORK_PRESERVE="
.ai/skills/local
"

MARKER_START='<!-- aisldc:managed:start -->'
MARKER_END='<!-- aisldc:managed:end -->'
LOCK_REL='.ai/framework.lock'

TMPDIR_SRC=""

cleanup() {
  [ -n "$TMPDIR_SRC" ] && [ -d "$TMPDIR_SRC" ] && rm -rf "$TMPDIR_SRC"
  return 0
}
trap cleanup EXIT

die() {
  echo "erro: $*" >&2
  exit 1
}

usage() {
  cat >&2 <<'USG'
uso: install.sh <tag>

  <tag>  tag do framework a instalar (ex: v0.1.0). Obrigatória.

variáveis de ambiente:
  AISLDC_SOURCE  repositório git de origem do payload. Padrão: a raiz do
                 repositório git que contém este script.

Execute na raiz do repositório git que vai receber o framework.
USG
  exit 1
}

# ------------------------------------------------------------------------ 1. argumento
TAG="${1:-}"
[ -n "$TAG" ] || usage
[ "$#" -le 1 ] || usage

# ------------------------------------------------------------- 2. raiz de repo git
TARGET="$(pwd -P)"
GIT_TOP="$(git -C "$TARGET" rev-parse --show-toplevel 2>/dev/null)" \
  || die "não é um repositório git: $TARGET"
GIT_TOP="$(cd "$GIT_TOP" && pwd -P)"
[ "$GIT_TOP" = "$TARGET" ] \
  || die "execute na raiz do repositório git. raiz: $GIT_TOP · atual: $TARGET"

echo "AI SLDC Framework — instalando $TAG em $TARGET"

# ------------------------------------------------------ 3. guard de entrega ativa
# Entrega com final_status nulo bloqueia o upgrade. Diretório com prefixo '_'
# (ex: _archive) é não-entrega por convenção e nunca bloqueia.
# Fail-closed: estado que o guard não compreende bloqueia e é nomeado.
#
# Estado em FORMATO NÃO-JSON (ex: delivery-state.md) também bloqueia, e bloqueia nos dois
# lados: aqui e na regra state-canonical-location do motor de lint. Na origem isso era
# AVISO no instalador e SILÊNCIO no lint — uma entrega que o lint não lia e sobre a qual
# dizia OK.
guard_out="$(python3 - "$TARGET" <<'PY'
import json, os, sys

target = sys.argv[1]
base = os.path.join(target, ".ai", "deliveries")
ESTADO_NOME = "delivery-state.json"
ESTADO_BASE = "delivery-state"
blockers = []


def avaliar_json(state):
    rel = os.path.relpath(state, target)
    try:
        with open(state, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:
        blockers.append("%s (estado ilegível: %s)" % (rel, exc.__class__.__name__))
        return
    if not isinstance(data, dict):
        blockers.append("%s (estado não é objeto JSON)" % rel)
        return
    if data.get("final_status", None) is None:
        blockers.append(rel)


if os.path.isdir(base):
    for atual, dirs, nomes in os.walk(base):
        dirs[:] = sorted(d for d in dirs if not d.startswith("_"))
        for nome in sorted(nomes):
            raiz, ext = os.path.splitext(nome)
            if raiz != ESTADO_BASE:
                continue
            caminho = os.path.join(atual, nome)
            rel = os.path.relpath(caminho, target)
            if ext != ".json":
                blockers.append(
                    "%s (estado em formato não-JSON: a instância do estado é %s, nunca "
                    "markdown)" % (rel, ESTADO_NOME))
                continue
            avaliar_json(caminho)

for b in blockers:
    print(b)
PY
)" || die "guard de entrega ativa não pôde ser avaliado"

if [ -n "$guard_out" ]; then
  echo "erro: upgrade bloqueado por entrega ativa ou estado malformado." >&2
  echo "$guard_out" | while IFS= read -r line; do
    [ -n "$line" ] && echo "  entrega ativa: $line" >&2
  done
  echo "" >&2
  echo "Conclua a entrega (grave final_status) ou congele-a movendo o diretório" >&2
  echo "para .ai/deliveries/_archive/ — diretório com prefixo '_' não é entrega." >&2
  echo "Estado em formato não-JSON: converta para delivery-state.json." >&2
  exit 1
fi

# ------------------------------------------------------------- 4. clone na tag pedida
SOURCE="${AISLDC_SOURCE:-}"
if [ -z "$SOURCE" ]; then
  SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
  SOURCE="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null)" \
    || die "AISLDC_SOURCE não definida e $SCRIPT_DIR não está em repositório git"
fi

TMPDIR_SRC="$(mktemp -d 2>/dev/null)" || die "não foi possível criar diretório temporário"
SRC="$TMPDIR_SRC/src"

git clone --quiet --branch "$TAG" "$SOURCE" "$SRC" 2>"$TMPDIR_SRC/clone.err" || {
  echo "erro: não foi possível clonar $SOURCE na tag $TAG." >&2
  echo "       a tag existe na origem?" >&2
  sed 's/^/       git: /' "$TMPDIR_SRC/clone.err" >&2
  exit 1
}
echo "  origem: $SOURCE @ $TAG"

# --------------------------------------------------------- 5. versão anterior e migração
PREV_VERSION="none"
if [ -f "$TARGET/$LOCK_REL" ]; then
  PREV_VERSION="$(python3 - "$TARGET/$LOCK_REL" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as fh:
    data = json.load(fh)
if not isinstance(data, dict):
    raise SystemExit("lock não é objeto JSON")
v = data.get("version")
if not isinstance(v, str) or not v:
    raise SystemExit("lock sem campo version")
print(v)
PY
)" || die "$LOCK_REL ilegível. Conserte ou remova o lock antes do upgrade."
fi

MIGRATION="$SRC/migrations/${PREV_VERSION}_to_${TAG}.sh"
if [ -f "$MIGRATION" ] && [ -x "$MIGRATION" ]; then
  echo "  migração: ${PREV_VERSION}_to_${TAG}.sh"
  "$MIGRATION" "$TARGET" || die "migração ${PREV_VERSION}_to_${TAG}.sh falhou"
elif [ -f "$MIGRATION" ]; then
  die "migração ${PREV_VERSION}_to_${TAG}.sh existe mas não é executável"
fi

# ----------------------------------------------- 6. sincroniza caminhos FRAMEWORK
# 6a. guarda os caminhos REPOSITÓRIO que moram dentro de destino FRAMEWORK.
PRESERVE_STASH="$TMPDIR_SRC/preserve"
for p in $FRAMEWORK_PRESERVE; do
  if [ -e "$TARGET/$p" ]; then
    mkdir -p "$PRESERVE_STASH/$(dirname "$p")" \
      || die "não foi possível preparar a preservação de $p"
    cp -R "$TARGET/$p" "$PRESERVE_STASH/$p" || die "não foi possível preservar $p"
  fi
done

for p in $FRAMEWORK_PATHS; do
  src_path="$SRC/$p"
  rel_dst=".ai/${p#framework/}"
  dst_path="$TARGET/$rel_dst"
  [ -d "$src_path" ] || die "caminho FRAMEWORK ausente na origem $TAG: $p"
  rm -rf "$dst_path"
  mkdir -p "$(dirname "$dst_path")" || die "não foi possível criar $(dirname "$rel_dst")"
  cp -R "$src_path" "$dst_path" || die "falha ao copiar $p"
  echo "  framework: $rel_dst"
done

for p in $FRAMEWORK_EXCLUDES; do
  rel_dst=".ai/${p#framework/}"
  if [ -e "$TARGET/$rel_dst" ]; then
    rm -rf "$TARGET/$rel_dst"
    echo "  excluído do filho: $rel_dst"
  fi
done

# 6b. restaura os caminhos REPOSITÓRIO preservados em 6a.
for p in $FRAMEWORK_PRESERVE; do
  if [ -e "$PRESERVE_STASH/$p" ]; then
    rm -rf "$TARGET/$p"
    mkdir -p "$(dirname "$TARGET/$p")" || die "não foi possível criar $(dirname "$p")"
    cp -R "$PRESERVE_STASH/$p" "$TARGET/$p" || die "não foi possível restaurar $p"
    echo "  preservado (repositório): $p"
  fi
done

# ------------------------------------- 7. caminhos REPOSITÓRIO (criados uma única vez)
create_once_file() {
  stub="$1"; rel="$2"
  if [ -e "$TARGET/$rel" ]; then
    echo "  skip (repositório): $rel"
    return 0
  fi
  [ -f "$SRC/$stub" ] || die "stub ausente na origem: $stub"
  mkdir -p "$(dirname "$TARGET/$rel")" || die "não foi possível criar $(dirname "$rel")"
  cp "$SRC/$stub" "$TARGET/$rel" || die "falha ao criar $rel"
  echo "  criado (repositório): $rel"
}

create_once_file "stubs/context-stub.md"    ".ai/context/README.md"
create_once_file "stubs/deliveries-README.md" ".ai/deliveries/README.md"

if [ -d "$TARGET/.ai/skills/local" ]; then
  echo "  skip (repositório): .ai/skills/local"
else
  mkdir -p "$TARGET/.ai/skills/local" || die "não foi possível criar .ai/skills/local"
  : > "$TARGET/.ai/skills/local/.gitkeep"
  echo "  criado (repositório): .ai/skills/local"
fi

# O índice do slot de skills do time. É criado UMA VEZ, como todo caminho REPOSITÓRIO, e
# nunca tocado depois — o `create_once_file` já imprime `skip` na segunda execução.
#
# O arquivo é indivisível do mecanismo: sem ele, a seção "Skills locais do time" de
# .ai/agent/context-loading-policy.md manda verificar um arquivo que nunca existe, e a
# verificação passa a ser sempre negativa sem nada acusar. É por isso que o
# --install-check exige a presença dele.
create_once_file "stubs/skills-local-INDEX.stub.md" ".ai/skills/local/INDEX.md"

# ------------------------------------------------------------- 8. HÍBRIDO: AGENTS.md
REPO_NAME="$(basename "$TARGET")"
AGENTS_RC=0
python3 - "$TARGET/AGENTS.md" "$SRC/stubs/AGENTS.stub.md" "$REPO_NAME" <<'PY' || AGENTS_RC=$?
import os, sys

target, stub_path, repo_name = sys.argv[1], sys.argv[2], sys.argv[3]
START = "<!-- aisldc:managed:start -->"
END = "<!-- aisldc:managed:end -->"

if not os.path.isfile(stub_path):
    print("erro: stub ausente na origem: stubs/AGENTS.stub.md", file=sys.stderr)
    raise SystemExit(1)

with open(stub_path, encoding="utf-8") as fh:
    stub = fh.read()

s_i, e_i = stub.find(START), stub.find(END)
if s_i == -1 or e_i == -1 or e_i < s_i:
    print("erro: stub do AGENTS.md sem bloco aisldc:managed íntegro", file=sys.stderr)
    raise SystemExit(1)
managed = stub[s_i:e_i + len(END)]

if not os.path.exists(target):
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(stub.replace("<nome-do-repositorio>", repo_name))
    print("  criado (híbrido): AGENTS.md")
    raise SystemExit(0)

with open(target, encoding="utf-8") as fh:
    current = fh.read()

t_s, t_e = current.find(START), current.find(END)
if t_s == -1 or t_e == -1 or t_e < t_s:
    faltando = []
    if t_s == -1:
        faltando.append(START)
    if t_e == -1:
        faltando.append(END)
    if not faltando:
        faltando.append("marcadores fora de ordem (end antes de start)")
    print(
        "aviso: AGENTS.md existe mas o bloco gerenciado não foi encontrado: "
        + ", ".join(faltando),
        file=sys.stderr,
    )
    print(
        "aviso: AGENTS.md NÃO foi alterado. Reinsira os dois marcadores do bloco "
        "aisldc:managed no arquivo e rode o instalador de novo.",
        file=sys.stderr,
    )
    raise SystemExit(3)

novo = current[:t_s] + managed + current[t_e + len(END):]
if novo == current:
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

# ---------------------------------------------------------------------- 9. lock
python3 - "$TARGET/$LOCK_REL" "$TAG" "$SOURCE" "$PREV_VERSION" <<'PY' \
  || die "não foi possível gravar $LOCK_REL"
import datetime, json, sys

path, tag, source, prev = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
lock = {
    "version": tag,
    "installed_at": datetime.datetime.now(datetime.timezone.utc)
    .strftime("%Y-%m-%dT%H:%M:%SZ"),
    "source": source,
    "previous_version": prev,
}
with open(path, "w", encoding="utf-8") as fh:
    json.dump(lock, fh, ensure_ascii=False, indent=2, sort_keys=True)
    fh.write("\n")
PY
echo "  lock: $LOCK_REL ($PREV_VERSION -> $TAG)"

# ------------------------------------------------------------- 10. install-check
CHECK="$TARGET/.ai/lint/validate.sh"
[ -f "$CHECK" ] || die "install-check ausente após sincronização: .ai/lint/validate.sh"
echo ""
if bash "$CHECK" --install-check --root "$TARGET"; then
  echo ""
  echo "instalação concluída: $TAG"
  exit 0
else
  echo ""
  echo "erro: install-check reprovou. A instalação não está conforme." >&2
  exit 1
fi
