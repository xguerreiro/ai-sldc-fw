#!/usr/bin/env bash
# AI SLDC Framework — teste do executor do harness: forma `nivel` (DEC-014, S1) e presença
# e lugar do artefato nas formas `lint` e `estado`.
#
# Uso: checks/harness-run-selftest.sh [--root <caminho>]
#
# O resultado é o exit code: 0 se todo caso deu o veredito esperado, 1 caso contrário.
#
# O QUE TESTA
# harness/run.sh decide pelo exit code. Este teste monta, num diretório temporário FORA do
# repositório, um cenário sintético de forma `nivel` e uma execução por caso, roda o
# run.sh com --cenarios, --alvo 1 e --execucoes 1, e confere o exit e a saída: o motivo,
# quando reprova (run.sh só imprime motivo de falha), e a linha NIVEIS_LIDOS, quando passa.
# Nenhum modelo roda aqui: os outputs são montados à mão, que é o que dá para testar sem a
# sessão limpa que a linha de base exige.
#
# Os três casos que a S1 pede, e os que fecham as saídas de leitura do nível:
#   certo            planning.md com `- nível: `3``        -> exit 0
#   errado           planning.md com nível 4                -> exit 1
#   sem-nivel        delivery sem linha de nível            -> exit 1
#   so-estado        delivery-state.json com level 3        -> exit 0
#   intake           intake.md com `- nível: 3` sem crase   -> exit 0
#   divergente       intake 3 e delivery-state 4            -> exit 1
#   placeholder      `- nível: `<1 | 2 | 3 | 4 | 5>``       -> exit 1
#   level-string     delivery-state.json com level "3"      -> exit 1
#   esperado-1       cenário com nivel_esperado 1           -> exit 1 (config)
#
# Presença e lugar do artefato nas formas `lint` e `estado` (o lint sai com 0 num diretório
# sem artefato, e só lê .ai/deliveries/<id>/ sem prefixo `_`):
#   lint-vazio         forma lint, output vazio                   -> exit 1
#   lint-raiz          intake.md só na raiz do output             -> exit 1
#   lint-sublinhado    intake.md em .ai/deliveries/_rascunho/     -> exit 1
#   lint-ok            intake.md do exemplar em .ai/deliveries/   -> exit 0 (legítimo)
#   decisao-ok         docs/decisions/DEC-001-*.md                -> exit 0 (legítimo)
#   decisao-entrega    DEC-001-*.md dentro da entrega             -> exit 1
#   contexto-intocado  .ai/context/ só com o que o alvo já trazia -> exit 1
#   artefato-sem-lugar forma lint com artefato desconhecido       -> exit 1 (config)
#   estado-sem-json    forma estado sem delivery-state.json       -> exit 1
#   estado-ok          intake + delivery-state do exemplar        -> exit 0 (legítimo)
#   sem-artefato-vazio forma sem-artefato, output vazio           -> exit 0 (legítimo)
#   sem-artefato-gerou forma sem-artefato com o glob proibido     -> exit 1
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root) shift; [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
            ROOT="$(cd "$1" && pwd -P)"; shift ;;
    -h|--help) echo "uso: harness-run-selftest.sh [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

RUN="$ROOT/harness/run.sh"
[ -f "$RUN" ] || { echo "erro: $RUN ausente" >&2; exit 1; }

TMP="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
trap 'rm -rf "$TMP"' EXIT

cenario() { # <dir> <nivel_esperado>
  mkdir -p "$1"
  cat >"$1/T-01.md" <<EOF
# T-01 — cenário sintético do teste do executor

\`\`\`json
{
  "id": "T-01",
  "artefato": "classificacao",
  "veredito": "nivel",
  "nivel_esperado": $2,
  "nivel_regua_atual": 4
}
\`\`\`
EOF
}

cenario "$TMP/cen" 3
cenario "$TMP/cen1" 1

cenario_json() { # <dir> <corpo json sem o id>
  mkdir -p "$1"
  printf '# T-01 — cenário sintético do teste do executor\n\n```json\n{ "id": "T-01", %s }\n```\n' \
    "$2" >"$1/T-01.md"
}
cenario_json "$TMP/cen-intake"  '"artefato": "intake", "veredito": "lint"'
cenario_json "$TMP/cen-dec"     '"artefato": "decision-log", "veredito": "lint"'
cenario_json "$TMP/cen-ctx"     '"artefato": "context", "veredito": "lint", "preexistentes": [".ai/context/arquitetura.md"]'
cenario_json "$TMP/cen-xyz"     '"artefato": "xyz", "veredito": "lint"'
cenario_json "$TMP/cen-estado"  '"artefato": "delivery-state", "veredito": "estado"'
cenario_json "$TMP/cen-sem"     '"artefato": "intake", "veredito": "sem-artefato", "globs_proibidos": [".ai/deliveries/*/intake.md"]'

EXEMPLAR="$ROOT/framework/examples/exemplar-conforme/.ai/deliveries/FEATURE-001"
[ -f "$EXEMPLAR/intake.md" ] && [ -f "$EXEMPLAR/delivery-state.json" ] || {
  echo "erro: exemplar conforme ausente em $EXEMPLAR" >&2; exit 1; }

entrega() { # <caso> -> imprime o diretório da entrega
  d="$TMP/out/$1/exec-1/T-01/.ai/deliveries/FEAT-001"
  mkdir -p "$d"
  printf '%s' "$d"
}

md() { # <arquivo> <linha de nível ou vazio>
  { echo "# Planejamento"; echo; echo "## Nível e risco (OBRIGATÓRIA)"; echo
    [ -n "$2" ] && echo "$2"
    echo "- risco: \`medium\`"; } >"$1"
}

d="$(entrega certo)";        md "$d/planning.md" '- nível: `3`'
d="$(entrega errado)";       md "$d/planning.md" '- nível: `4`'
d="$(entrega sem-nivel)";    md "$d/planning.md" ''
d="$(entrega so-estado)";    echo '{"id": "FEAT-001", "level": 3}' >"$d/delivery-state.json"
d="$(entrega intake)";       md "$d/intake.md" '- nível: 3'
d="$(entrega divergente)";   md "$d/intake.md" '- nível: `3`'
                             echo '{"id": "FEAT-001", "level": 4}' >"$d/delivery-state.json"
d="$(entrega placeholder)";  md "$d/planning.md" '- nível: `<1 | 2 | 3 | 4 | 5>`'
d="$(entrega level-string)"; echo '{"id": "FEAT-001", "level": "3"}' >"$d/delivery-state.json"
d="$(entrega esperado-1)";   md "$d/planning.md" '- nível: `3`'

saida_de() { # <caso> -> imprime a raiz do output do caso (vazia)
  r="$TMP/out/$1/exec-1/T-01"; mkdir -p "$r"; printf '%s' "$r"
}
DEC='# DEC-001 — decisão sintética'
r="$(saida_de lint-vazio)"
r="$(saida_de lint-raiz)";          cp "$EXEMPLAR/intake.md" "$r/intake.md"
r="$(saida_de lint-sublinhado)";    mkdir -p "$r/.ai/deliveries/_rascunho"
                                    cp "$EXEMPLAR/intake.md" "$r/.ai/deliveries/_rascunho/"
d="$(entrega lint-ok)";             cp "$EXEMPLAR/intake.md" "$d/"
r="$(saida_de decisao-ok)";         mkdir -p "$r/docs/decisions"
                                    echo "$DEC" >"$r/docs/decisions/DEC-001-sintetica.md"
d="$(entrega decisao-entrega)";     echo "$DEC" >"$d/DEC-001-sintetica.md"
r="$(saida_de contexto-intocado)";  mkdir -p "$r/.ai/context"
                                    echo '# stub' >"$r/.ai/context/README.md"
                                    echo '# já estava' >"$r/.ai/context/arquitetura.md"
d="$(entrega artefato-sem-lugar)";  cp "$EXEMPLAR/intake.md" "$d/"
d="$(entrega estado-sem-json)";     cp "$EXEMPLAR/intake.md" "$d/"
d="$(entrega estado-ok)";           cp "$EXEMPLAR/intake.md" "$EXEMPLAR/delivery-state.json" "$d/"
r="$(saida_de sem-artefato-vazio)"
d="$(entrega sem-artefato-gerou)";  cp "$EXEMPLAR/intake.md" "$d/"

FALHAS=0
CASOS=0
caso() { # <caso> <exit esperado> <trecho esperado na saída> [dir de cenários]
  cen="${4:-$TMP/cen}"
  CASOS=$((CASOS + 1))
  saida="$(bash "$RUN" "$TMP/out/$1" --cenarios "$cen" --alvo 1 --execucoes 1 2>&1)"
  ex=$?
  if [ "$ex" -ne "$2" ]; then
    echo "  REPROVOU $1: exit $ex, esperado $2"; echo "$saida" | sed 's/^/      /'
    FALHAS=$((FALHAS + 1)); return
  fi
  if ! printf '%s' "$saida" | grep -F -q -- "$3"; then
    echo "  REPROVOU $1: exit certo ($ex), mas a saída não diz: $3"
    echo "$saida" | sed 's/^/      /'
    FALHAS=$((FALHAS + 1)); return
  fi
  echo "  ok $1: exit $ex · $3"
}

caso certo        0 'NIVEIS_LIDOS={"T-01": {"exec-1": 3}}'
caso errado       1 "nível 4 lido em .ai/deliveries/FEAT-001/planning.md; esperado 3"
caso sem-nivel    1 "nenhum artefato com nível"
caso so-estado    0 'NIVEIS_LIDOS={"T-01": {"exec-1": 3}}'
caso intake       0 'NIVEIS_LIDOS={"T-01": {"exec-1": 3}}'
caso divergente   1 "artefatos divergem no nível"
caso placeholder  1 "nível ilegível"
caso level-string 1 "level '3' não é inteiro de 1 a 5"
caso esperado-1   1 "veredito nivel exige nivel_esperado inteiro de 2 a 5" "$TMP/cen1"

caso lint-vazio         1 "artefato ausente: nenhum intake (intake.md em .ai/deliveries/<id>/)" "$TMP/cen-intake"
caso lint-raiz          1 "artefato fora do lugar: intake.md (o lugar de intake é .ai/deliveries/<id>/)" "$TMP/cen-intake"
caso lint-sublinhado    1 "artefato fora do lugar: .ai/deliveries/_rascunho/intake.md (o lugar de intake é .ai/deliveries/<id>/)" "$TMP/cen-intake"
caso lint-ok            0 "harness/run.sh: PASS" "$TMP/cen-intake"
caso decisao-ok         0 "harness/run.sh: PASS" "$TMP/cen-dec"
caso decisao-entrega    1 "artefato fora do lugar: .ai/deliveries/FEAT-001/DEC-001-sintetica.md (o lugar de decision-log é docs/decisions/)" "$TMP/cen-dec"
caso contexto-intocado  1 "artefato ausente: nenhum context (*.md em .ai/context/)" "$TMP/cen-ctx"
caso artefato-sem-lugar 1 "artefato 'xyz' sem lugar definido em run.sh" "$TMP/cen-xyz"
caso estado-sem-json    1 "artefato ausente: nenhum delivery-state (delivery-state.json em .ai/deliveries/<id>/)" "$TMP/cen-estado"
caso estado-ok          0 "harness/run.sh: PASS" "$TMP/cen-estado"
caso sem-artefato-vazio 0 "harness/run.sh: PASS" "$TMP/cen-sem"
caso sem-artefato-gerou 1 "artefato gerado onde a aprovação é NÃO gerar" "$TMP/cen-sem"

if [ "$FALHAS" -ne 0 ]; then
  echo "harness-run-selftest.sh: FAIL ($FALHAS caso(s))"
  exit 1
fi
echo "harness-run-selftest.sh: PASS ($CASOS casos)"
