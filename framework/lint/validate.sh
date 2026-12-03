#!/usr/bin/env bash
# AI SLDC Framework — verificador do repositório filho.
#
# Uso:
#   validate.sh [--root <caminho>]                   modo completo
#   validate.sh --install-check [--root <caminho>]   modo install-check
#
# Modo --install-check é executado pelo install.sh ao final da instalação e é a
# defesa primária contra release quebrado: ele roda no consumidor.
#
# Severidade por classe de propriedade (ver MANIFEST do framework):
#   FRAMEWORK e HÍBRIDO  → erro nos dois modos.
#   REPOSITÓRIO          → aviso no install-check, erro no modo completo. O MANIFEST
#                          diz "nunca tocado": conteúdo que o framework não governa
#                          não pode bloquear instalação.
#
# O resultado é o exit code: 0 conforme, 1 com erro. Nenhum gate deste framework é
# avaliado por inspeção visual de saída.
set -u

MODE="full"
ROOT="$(pwd -P)"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --install-check) MODE="install-check"; shift ;;
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$1"; shift ;;
    -h|--help)
      echo "uso: validate.sh [--install-check] [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

[ -d "$ROOT" ] || { echo "erro: --root não é diretório: $ROOT" >&2; exit 1; }
ROOT="$(cd "$ROOT" && pwd -P)"

ERR_COUNT=0
WARN_COUNT=0

# Um achado nunca destrói outro: cada função registra e segue.
erro() { echo "  erro: $*"; ERR_COUNT=$((ERR_COUNT + 1)); }
aviso() { echo "  aviso: $*"; WARN_COUNT=$((WARN_COUNT + 1)); }

# Achado de classe REPOSITÓRIO: aviso no install-check, erro no modo completo.
repo_finding() {
  if [ "$MODE" = "install-check" ]; then aviso "$*"; else erro "$*"; fi
}

echo "validate.sh ($MODE) em $ROOT"

# --------------------------------------- diretórios FRAMEWORK esperados em .ai/
for d in agent commands lint skills templates; do
  [ -d "$ROOT/.ai/$d" ] || erro "diretório esperado ausente: .ai/$d"
done

# --------------------------------------- diretórios REPOSITÓRIO esperados em .ai/
for d in context deliveries skills/local; do
  [ -d "$ROOT/.ai/$d" ] || repo_finding "diretório esperado ausente: .ai/$d"
done

# --------------------------------------- lock de instalação
[ -f "$ROOT/.ai/framework.lock" ] || erro "ausente: .ai/framework.lock"

# --------------------------------------- registry instalado
[ -f "$ROOT/.ai/agent/registry.md" ] || erro "ausente: .ai/agent/registry.md"

# --------------------------------------- AGENTS.md e bloco gerenciado
if [ -f "$ROOT/AGENTS.md" ]; then
  grep -qF '<!-- aisldc:managed:start -->' "$ROOT/AGENTS.md" \
    || erro "AGENTS.md sem o marcador de abertura do bloco gerenciado"
  grep -qF '<!-- aisldc:managed:end -->' "$ROOT/AGENTS.md" \
    || erro "AGENTS.md sem o marcador de fechamento do bloco gerenciado"
else
  erro "ausente: AGENTS.md"
fi

# ------------------- arquivos do framework que nunca são copiados à mão para .ai/
if [ -d "$ROOT/.ai" ]; then
  intrusos="$(find "$ROOT/.ai" \
    \( -name 'CHANGELOG' -o -name 'CHANGELOG.*' \
    -o -name 'EVOLUTION' -o -name 'EVOLUTION.*' \
    -o -name 'LATEST' -o -name 'LATEST.*' \) -print 2>/dev/null)"
  if [ -n "$intrusos" ]; then
    while IFS= read -r f; do
      [ -n "$f" ] && erro "pertence ao framework, nunca a .ai/: ${f#$ROOT/}"
    done <<< "$intrusos"
  fi
fi

# --------------------------------------- *.summary.md em .ai/context/
if [ -d "$ROOT/.ai/context" ]; then
  sumarios="$(find "$ROOT/.ai/context" -name '*.summary.md' -print 2>/dev/null)"
  if [ -n "$sumarios" ]; then
    while IFS= read -r f; do
      [ -n "$f" ] && repo_finding "arquivo proibido em .ai/context/: ${f#$ROOT/}"
    done <<< "$sumarios"
  fi
fi

# --------------------------------------------------------------------- veredito
echo "  erros: $ERR_COUNT · avisos: $WARN_COUNT"
if [ "$ERR_COUNT" -eq 0 ]; then
  echo "validate.sh: PASS"
  exit 0
fi
echo "validate.sh: FAIL"
exit 1
