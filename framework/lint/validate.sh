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
  #
  # LIMITE DECLARADO: esta lista é MANTIDA À MÃO, e por isso drifta. Ela não pode ser
  # derivada de .ai/lint/rules.yaml aqui, porque este é exatamente o ramo em que python3
  # NÃO existe — e ler JSON com grep e sed é o parser escrito à mão que este framework
  # proíbe. A lista foi regerada na v0.9.0 a partir do catálogo, e entre regerações ela
  # fica incompleta: regra nova que ninguém acrescentar aqui some desta mensagem sem
  # ninguém acusar.
  #
  # O limite está dito em vez de fingido, e a mensagem continua valendo mesmo incompleta:
  # o que ela afirma é que o motor NÃO RODOU, e isso é verdade para TODAS as regras,
  # listadas ou não.
  aviso "python3 ausente: o motor de lint NÃO foi executado."
  aviso "python3 ausente: as 77 regras abaixo não correram neste repositório —"
  aviso "python3 ausente:   agents-local-filled, agents-managed-block, ai-review-independence-"
  aviso "python3 ausente:   evidence, ai-review-mode-required, ai-review-sections-filled, ai-"
  aviso "python3 ausente:   review-self-reviewed-warning, audit-no-person, audit-record-schema,"
  aviso "python3 ausente:   baseline-before-first-task, breaking-consumers-evidence, checkpoint-"
  aviso "python3 ausente:   decision-quote, checkpoint-decision-ref, checkpoint-quote-paraphrase,"
  aviso "python3 ausente:   checkpoint-required-approved, checkpoint-status-enum, closeout-"
  aviso "python3 ausente:   durable-knowledge, context-debt-alternative, context-pattern-evidence,"
  aviso "python3 ausente:   context-summary-file-forbidden, context-summary-section, contract-"
  aviso "python3 ausente:   breaking-versioning, contract-consumers-evidence, cross-delivery-"
  aviso "python3 ausente:   conflict, delivery-json-shape, delivery-map-parallel-disjoint, dor-"
  aviso "python3 ausente:   checklist-coherent, enum-ai-review, enum-pr-review, escalation-"
  aviso "python3 ausente:   operational, file-encoding-utf8, followup-tracked-ref, gate1-written-"
  aviso "python3 ausente:   by-checkpoint, id-format, l4-planning-artifacts, l4-rollback-when-"
  aviso "python3 ausente:   operational, l5-approval-anchored, l5-risk-review, learning-debt-"
  aviso "python3 ausente:   proposal, metrics-source-required, no-framework-files-in-ai, planning-"
  aviso "python3 ausente:   contract-gate, pr-breaking-declared, pr-not-guarantees-filled, pr-"
  aviso "python3 ausente:   status-enum, regression-against-baseline, report-baseline, report-"
  aviso "python3 ausente:   diff-planned-vs-real, retention-order, risk-review-verdict, rollback-"
  aviso "python3 ausente:   validated-evidence, spec-acceptance-testable, spec-ears-format, spec-"
  aviso "python3 ausente:   lens-before-gate1, spec-line-budget, spec-req-ids, spec-traceability,"
  aviso "python3 ausente:   state-canonical-location, state-closed-followup, state-final-status-"
  aviso "python3 ausente:   coherent, state-final-status-enum, state-form-comprehensible, state-"
  aviso "python3 ausente:   level-valid, state-pr-reference, state-required-fields, state-schema-"
  aviso "python3 ausente:   current, state-status-enum, state-transition-registered, task-card-"
  aviso "python3 ausente:   allowed-files, task-card-exists, task-card-out-of-scope, task-card-"
  aviso "python3 ausente:   verification, task-issue-multidev, task-requirements-link, task-"
  aviso "python3 ausente:   status-enum, tasks-parallel-disjoint, template-no-na, waiting-room-"
  aviso "python3 ausente:   transition"
  aviso "python3 ausente: e as QUATRO camadas de .ai/metrics/verify.sh também NÃO rodaram —"
  aviso "python3 ausente:   cadeia offline, âncora de PR, backlog-ref-verifiable e archive-immutable."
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

# ------------------------------------------- estado da entrega e arquivo morto, em camadas
# A integridade da cadeia é propriedade de .ai/metrics/verify.sh, e ELE É INVOCADO AQUI.
# Na linhagem de origem NADA o invocava no repositório filho: a delegação apontava para um
# script que nenhum gate corria. Delegação sem chamador é o mesmo que regra sem executor.
#
# A partir da v0.9.0 o verify.sh tem QUATRO camadas, e esta chamada aciona três delas:
#   camada 1   cadeia de transições, offline;
#   camada 2b  backlog-ref-verifiable — a âncora da dívida. Com `gh` ela confere que a issue
#              EXISTE; sem `gh` ela se declara NÃO EXECUTADA e o achado cai para aviso;
#   camada 3   archive-immutable — registro de auditoria não reescrito depois do closed_at.
#
# A camada 2 (âncora de PR) NÃO é acionada aqui: ela exige o número do PR no GitHub, que
# este runner não conhece. Quem a aciona é `verify.sh --pr <N>` ou `--merge-gate`, e a
# não-execução dela sai DECLARADA na saída em vez de silenciosa.
VERIFY="$AQUI/../metrics/verify.sh"
if ! command -v python3 >/dev/null 2>&1; then
  : # já avisado acima, com as quatro camadas nomeadas
elif [ ! -f "$VERIFY" ]; then
  erro "verificador da cadeia de transições ausente: .ai/metrics/verify.sh"
else
  echo "  estado e arquivo morto (.ai/metrics/verify.sh, camadas 1, 2, 2b e 3):"
  if bash "$VERIFY" --root "$ROOT"; then
    :
  else
    erro "verify.sh reprovou (ver os achados acima, com a camada de cada um)"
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
