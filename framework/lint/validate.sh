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
#
# DIVISÃO DE TRABALHO COM O MOTOR DE LINT
# Este script verifica o LAYOUT INSTALADO: diretório presente, lock presente, arquivo de
# fundação presente. O conteúdo dos artefatos é verificado por check-artifacts.py, e
# nenhuma regra do motor é reimplementada aqui. Duas cópias da mesma regra em linguagens
# diferentes driftam — foi o que aconteceu num framework anterior com a regra de versão de
# schema, e o resultado é a trava mais perigosa de todas: a que existe em dois lugares e
# concorda em nenhum.
set -u

# --------------------------------------------------------------- SEVERIDADE_PORTADAS
# Severidade das regras de classe `portada` e `portada_aviso` do catálogo
# (framework/lint/rules.yaml). ESTA VARIÁVEL GOVERNA SOMENTE ESSAS DUAS CLASSES.
#
# Regras de classe `contrato_novo` nascem e permanecem em `erro` e NÃO passam por aqui:
# não há legado a rampear num contrato que nasce agora.
#
# A promoção deste valor para `erro` depende de GATILHO DE EVIDÊNCIA — uma lista de
# não-conformidades colhida em entregas reais — e NÃO de versão anunciada. Prometer
# "vira erro na v0.5.0" é data de calendário vestida de critério: chega a data, ninguém
# colheu evidência nenhuma, e a escolha é entre quebrar quem não foi avisado ou adiar e
# ensinar que o prazo não vale. Ver docs/decisions/DEC-002-rampa-de-severidade.md.
SEVERIDADE_PORTADAS="aviso"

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

AQUI="$(cd "$(dirname "$0")" && pwd -P)"
MOTOR="$AQUI/check-artifacts.py"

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
for d in agent commands lint metrics skills templates; do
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

# --------------------------------------- AGENTS.md: EXISTÊNCIA
# Só a existência. Os marcadores do bloco gerenciado e o preenchimento das seções locais
# são regras do motor (agents-managed-block, agents-local-filled).
[ -f "$ROOT/AGENTS.md" ] || erro "ausente: AGENTS.md"

# ------------------------------------------------------------------- motor de lint
# Severidade de classe REPOSITÓRIO entregue AO MOTOR, para que a proporcionalidade por
# classe de propriedade seja decidida em um lugar só.
if [ "$MODE" = "install-check" ]; then
  SEV_REPO="aviso"
else
  SEV_REPO="erro"
fi

if ! command -v python3 >/dev/null 2>&1; then
  # Silêncio aqui seria a pior saída possível: gate que não corre e não avisa é gate que
  # declara conformidade sobre verificação nenhuma. Nomeie as regras que não correram.
  aviso "python3 ausente: o motor de lint NÃO foi executado."
  aviso "python3 ausente: as regras abaixo não correram neste repositório —"
  aviso "python3 ausente:   template-no-na, id-format, task-card-allowed-files,"
  aviso "python3 ausente:   task-card-verification, task-card-out-of-scope,"
  aviso "python3 ausente:   report-baseline, report-diff-planned-vs-real,"
  aviso "python3 ausente:   context-summary-section, context-summary-file-forbidden,"
  aviso "python3 ausente:   context-pattern-evidence, context-debt-alternative,"
  aviso "python3 ausente:   agents-managed-block, agents-local-filled,"
  aviso "python3 ausente:   no-framework-files-in-ai, file-encoding-utf8,"
  aviso "python3 ausente:   delivery-json-shape, state-form-comprehensible,"
  aviso "python3 ausente:   state-required-fields, state-status-enum, state-level-valid,"
  aviso "python3 ausente:   state-final-status-enum, state-final-status-coherent,"
  aviso "python3 ausente:   state-schema-current, state-canonical-location,"
  aviso "python3 ausente:   task-status-enum, state-transition-registered,"
  aviso "python3 ausente:   spec-req-ids, spec-traceability, spec-ears-format,"
  aviso "python3 ausente:   spec-acceptance-testable, spec-line-budget,"
  aviso "python3 ausente:   contract-consumers-evidence, contract-breaking-versioning,"
  aviso "python3 ausente:   task-requirements-link, planning-contract-gate,"
  aviso "python3 ausente:   task-card-exists, tasks-parallel-disjoint"
  aviso "python3 ausente: e a camada 1 de .ai/metrics/verify.sh também NÃO rodou."
  aviso "python3 ausente: instale python3 e rode de novo antes de chamar este gate verde."
elif [ ! -f "$MOTOR" ]; then
  erro "motor de lint ausente ao lado deste script: $MOTOR"
else
  echo "  motor de lint (severidade das portadas: $SEVERIDADE_PORTADAS · classe REPOSITÓRIO: $SEV_REPO):"
  if python3 "$MOTOR" --root "$ROOT" --severity "$SEVERIDADE_PORTADAS" \
       --repo-class-severity "$SEV_REPO"; then
    :
  else
    erro "check-artifacts.py reprovou (ver os achados acima)"
  fi
fi

# ------------------------------------------------------- cadeia de transições do estado
# A integridade da cadeia é propriedade de .ai/metrics/verify.sh, e ELE É INVOCADO AQUI.
# Na linhagem de origem NADA o invocava no repositório filho: a delegação apontava para um
# script que nenhum gate corria. Delegação sem chamador é o mesmo que regra sem executor.
VERIFY="$AQUI/../metrics/verify.sh"
if ! command -v python3 >/dev/null 2>&1; then
  : # já avisado acima, com a camada 1 nomeada
elif [ ! -f "$VERIFY" ]; then
  erro "verificador da cadeia de transições ausente: .ai/metrics/verify.sh"
else
  echo "  cadeia de transições (.ai/metrics/verify.sh, camada 1):"
  if bash "$VERIFY" --root "$ROOT"; then
    :
  else
    erro "verify.sh reprovou a cadeia de transições (ver os achados acima)"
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
