#!/usr/bin/env bash
# AI SLDC Framework — o migrador de artefatos faz o que ele anuncia?
#
# Uso: checks/migration.sh [--root <caminho>]
#
# O resultado é o exit code: 0 quando os seis passos passam, 1 com a lista do que reprovou.
#
# POR QUE ESTE CHECK EXISTE
# A v2.0.0 consolidou 19 artefatos de uma entrega Level 5 em 9, e prometeu DUAS coisas:
# entrega antiga não quebra, e existe caminho de migração. A primeira é verificada pela
# suíte adversarial (os casos `legado/*` de selftest-artifacts.py). A SEGUNDA é este script.
#
# Sem ele, `migrate-artifacts.py` seria aparato anunciado e verificado por ninguém — a
# classe de defeito que o passo 7 do ritual de `EVOLUTION.md` existe para não ter. E a
# aposta não é teórica: este check encontrou DOIS defeitos reais no migrador antes de a
# v2.0.0 sair, e os dois estão declarados no `_formato` de fixtures/migration/MANIFEST.json.
#
# TODOS os passos correm SEMPRE sobre uma CÓPIA DESCARTÁVEL da fixture. Nenhum deles toca a
# fixture em disco: migração é irreversível por construção, e um check que a consome não
# roda duas vezes.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$(cd "$1" && pwd -P)"; shift ;;
    -h|--help) echo "uso: migration.sh [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

FIXTURE="$ROOT/fixtures/migration"
MIGRADOR="$ROOT/framework/lint/migrate-artifacts.py"
MOTOR="$ROOT/framework/lint/check-artifacts.py"
FAILS=0

ok()   { echo "    ok: $1"; }
fail() { echo "    REPROVOU: $1"; FAILS=$((FAILS + 1)); }

for p in "$FIXTURE/MANIFEST.json" "$MIGRADOR" "$MOTOR"; do
  [ -f "$p" ] || { echo "erro: ausente (fail-closed): $p" >&2; exit 1; }
done

TMP="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
cleanup() { [ -n "${TMP:-}" ] && [ -d "$TMP" ] && rm -rf "$TMP"; return 0; }
trap cleanup EXIT

echo "migration.sh em $ROOT"

# O migrador IMPORTA check-artifacts.py do seu próprio diretório, porque a tabela do par
# legado -> consolidado mora lá. A cópia leva os dois, e é essa dependência que o passo 5
# falsifica.
prepara() {
  destino="$1"
  rm -rf "$destino"
  cp -R "$FIXTURE/legado" "$destino"
  mkdir -p "$destino/.ai/lint"
  cp "$MOTOR" "$MIGRADOR" "$ROOT/framework/lint/rules.yaml" "$destino/.ai/lint/"
}

# ------------------------------------------------------------------ passo 1
echo "passo 1 — a entrega no formato ANTIGO não produz NENHUM erro, só avisos"
prepara "$TMP/p1"
if python3 "$MOTOR" --root "$TMP/p1" --severity erro >"$TMP/p1.log" 2>&1; then
  fail "a entrega legada passou em --severity erro e deveria produzir os avisos de formato"
else
  erros="$(grep -cE '^  erro' "$TMP/p1.log" || true)"
  # Com --severity erro as portadas sobem, e artifacts-legacy-layout é portada_aviso: ela
  # sobe junto. O que este passo afere é que o ÚNICO motivo da reprovação é o formato.
  outros="$(grep -E '^  erro' "$TMP/p1.log" | grep -vc 'artifacts-legacy-layout' || true)"
  if [ "$outros" -ne 0 ]; then
    fail "a entrega legada produziu $outros achado(s) de erro que NÃO são de formato:"
    grep -E '^  erro' "$TMP/p1.log" | grep -v 'artifacts-legacy-layout' | head -5
  else
    ok "em --severity erro, os $erros achado(s) são todos de artifacts-legacy-layout"
  fi
fi
if python3 "$MOTOR" --root "$TMP/p1" >"$TMP/p1b.log" 2>&1; then
  n="$(grep -cE '^  aviso +artifacts-legacy-layout' "$TMP/p1b.log" || true)"
  if [ "$n" -eq 15 ]; then
    ok "na severidade normal: exit 0 e 15 avisos de formato, um por arquivo legado"
  else
    fail "esperava 15 avisos de artifacts-legacy-layout e achei $n"
  fi
else
  fail "a entrega legada NÃO passa na severidade normal: compatibilidade quebrada"
  grep -E '^  erro' "$TMP/p1b.log" | head -5
fi

# ------------------------------------------------------------------ passo 2
echo "passo 2 — o relatório (sem --apply) não escreve NADA"
prepara "$TMP/p2"
antes="$(find "$TMP/p2/.ai/deliveries/FEATURE-001" -type f | wc -l | tr -d ' ')"
if (cd "$TMP/p2" && python3 .ai/lint/migrate-artifacts.py >"$TMP/p2.log" 2>&1); then
  depois="$(find "$TMP/p2/.ai/deliveries/FEATURE-001" -type f | wc -l | tr -d ' ')"
  if [ "$antes" = "$depois" ]; then
    ok "relatório emitido e nada escrito: $antes arquivo(s) antes e depois"
  else
    fail "o relatório ESCREVEU: $antes antes, $depois depois"
  fi
  grep -q 'NADA foi escrito' "$TMP/p2.log" \
    && ok "a saída diz em voz alta que nada foi escrito" \
    || fail "a saída do relatório não declara que nada foi escrito"
else
  fail "o relatório saiu com exit != 0 sobre uma fixture que ele deve saber migrar"
  cat "$TMP/p2.log"
fi

# ------------------------------------------------------------------ passo 3
echo "passo 3 — a migração: 19 -> 9, nenhuma seção perdida, lint limpo"
prepara "$TMP/p3"
if (cd "$TMP/p3" && python3 .ai/lint/migrate-artifacts.py --apply >"$TMP/p3.log" 2>&1); then
  ok "migração aplicada com exit 0"
else
  fail "a migração saiu com exit != 0"
  cat "$TMP/p3.log"
fi
if python3 - "$ROOT" "$TMP/p3" <<'PYC3'
import json, os, subprocess, sys

root, arvore = sys.argv[1], sys.argv[2]
man = json.load(open(os.path.join(root, "fixtures/migration/MANIFEST.json"),
                    encoding="utf-8"))["esperado"]
entrega = os.path.join(arvore, ".ai/deliveries/FEATURE-001")
fixture = os.path.join(root, "fixtures/migration/legado/.ai/deliveries/FEATURE-001")
achados = []

depois = sorted(os.listdir(entrega))
if len(depois) != man["arquivos_depois"]:
    achados.append("a entrega migrada tem %d arquivo(s) e o esperado é %d: %s"
                   % (len(depois), man["arquivos_depois"], ", ".join(depois)))
for nome in man["consolidados"] + man["preservados"]:
    if nome not in depois:
        achados.append("%s NÃO existe depois da migração" % nome)
for nome in depois:
    # Nenhum nome legado sobrevive: o passo roda SEM --keep.
    if nome in ("intake.md", "planning.md", "safety.md", "approvals.md",
                "closeout.md", "delivery-state.json", "task-card-TASK-001.md",
                "implementation-report-TASK-001.md") \
            or nome.startswith("review-record-"):
        continue
    achados.append("%s sobreviveu à migração e não está entre os consolidados" % nome)

# ---- nenhuma seção perdida, uma a uma, com as DUAS reescritas de título declaradas
renome = man["titulos_reescritos"]
for dest, fontes in man["secoes_por_consolidado"].items():
    antigas = []
    for f in fontes:
        caminho = os.path.join(fixture, f)
        if not os.path.isfile(caminho):
            achados.append("fonte da fixture ausente: %s" % f)
            continue
        antigas += [l for l in open(caminho, encoding="utf-8").read().splitlines()
                    if l.startswith("## ")]
    alvo = os.path.join(entrega, dest)
    if not os.path.isfile(alvo):
        achados.append("%s ausente: não há seção a comparar" % dest)
        continue
    novas = [l for l in open(alvo, encoding="utf-8").read().splitlines()
             if l.startswith("## ")]
    for l in antigas:
        if l not in novas and renome.get(l) not in novas:
            achados.append("%s: a seção %r do formato antigo NÃO sobreviveu" % (dest, l))
    for l in novas:
        if l not in antigas and l not in renome.values():
            achados.append("%s: a seção %r apareceu e não vem de nenhuma fonte"
                           % (dest, l))
    if len(novas) != len(antigas):
        achados.append("%s: %d seção(ões) depois e %d antes"
                       % (dest, len(novas), len(antigas)))

# ---- nenhum título DUPLICADO no arquivo consolidado. `secao_por_titulo` devolve a
# PRIMEIRA que casa, e dois títulos iguais fazem uma regra ler a seção da outra em
# silêncio — foi exatamente o segundo defeito que este check encontrou.
for nome in sorted(os.listdir(entrega)):
    if not nome.endswith(".md"):
        continue
    titulos = [l for l in open(os.path.join(entrega, nome), encoding="utf-8")
               .read().splitlines() if l.startswith("## ")]
    vistos = set()
    for t in titulos:
        if t in vistos:
            achados.append("%s tem o título %r DUAS vezes: seção encontrada por título "
                           "devolve a primeira, e a segunda fica invisível" % (nome, t))
        vistos.add(t)

for a in achados:
    print("    REPROVOU: " + a)
if achados:
    raise SystemExit(1)
print("    ok: 19 -> %d arquivos, %d consolidado(s), nenhuma seção perdida e nenhum "
      "título duplicado" % (len(depois), len(man["consolidados"])))
PYC3
then :; else FAILS=$((FAILS + 1)); fi
if python3 "$MOTOR" --root "$TMP/p3" --severity erro >"$TMP/p3b.log" 2>&1; then
  ok "a entrega migrada passa no lint em --severity erro, com zero achados"
else
  fail "a entrega migrada NÃO passa no lint:"
  grep -E '^  (erro|aviso)' "$TMP/p3b.log" | head -8
fi

# ------------------------------------------------------------------ passo 4
echo "passo 4 — destino que JÁ EXISTE e não é origem de si mesmo: fail-closed"
prepara "$TMP/p4"
printf '# Planejamento — escrito a mao\n\n## Objetivo e problema\n\nnao foi o migrador\n' \
  > "$TMP/p4/.ai/deliveries/FEATURE-001/planning.md"
if (cd "$TMP/p4" && python3 .ai/lint/migrate-artifacts.py --apply >"$TMP/p4.log" 2>&1); then
  fail "o migrador sobrescreveu (ou ignorou) um planning.md que ele não produziu: exit 0"
else
  grep -q 'CONFLITO: planning.md' "$TMP/p4.log" \
    && ok "conflito acusado, nomeando o arquivo" \
    || { fail "exit != 0 mas sem acusar o conflito de planning.md:"; cat "$TMP/p4.log"; }
  if grep -q 'nao foi o migrador' "$TMP/p4/.ai/deliveries/FEATURE-001/planning.md"; then
    ok "o planning.md escrito à mão ficou INTACTO"
  else
    fail "o planning.md escrito à mão foi sobrescrito"
  fi
  if [ -f "$TMP/p4/.ai/deliveries/FEATURE-001/spec.md" ]; then
    ok "nenhum legado foi removido: migração parcial não acontece em silêncio"
  else
    fail "o legado foi removido apesar do conflito: migração parcial em silêncio"
  fi
fi

# ------------------------------------------------------------------ passo 5
echo "passo 5 — sem check-artifacts.py ao lado, o migrador PARA em vez de adivinhar"
prepara "$TMP/p5"
rm -f "$TMP/p5/.ai/lint/check-artifacts.py"
if (cd "$TMP/p5" && python3 .ai/lint/migrate-artifacts.py >"$TMP/p5.log" 2>&1); then
  fail "o migrador rodou sem a tabela do par legado -> consolidado: adivinhou o destino"
else
  grep -q 'tabela do par legado' "$TMP/p5.log" \
    && ok "parou nomeando o que falta, em vez de adivinhar o destino" \
    || { fail "parou sem dizer que a tabela é o que falta:"; cat "$TMP/p5.log"; }
fi

# ------------------------------------------------------------------ passo 6
echo "passo 6 — DOIS PRs produzem DOIS registros de revisão, um por PR"
prepara "$TMP/p6"
D6="$TMP/p6/.ai/deliveries/FEATURE-001"
for a in pr-description ai-review pr-review; do
  sed 's/PR-001/PR-002/g' "$D6/$a-PR-001.md" > "$D6/$a-PR-002.md"
done
if (cd "$TMP/p6" && python3 .ai/lint/migrate-artifacts.py --apply >"$TMP/p6.log" 2>&1); then
  n="$(ls "$D6" | grep -c '^review-record-' || true)"
  if [ "$n" -eq 2 ]; then
    ok "dois registros escritos: $(ls "$D6" | grep '^review-record-' | tr '\n' ' ')"
  else
    fail "esperava 2 registros de revisão e achei $n"
  fi
  # A cardinalidade POR PR é o motivo de o registro não ter sido fundido com os outros
  # consolidados: dois PRs no mesmo arquivo é conflito de merge no artefato de governança.
  if grep -q 'PR-002' "$D6/review-record-PR-002.md" \
     && ! grep -q 'PR-002' "$D6/review-record-PR-001.md"; then
    ok "cada registro traz o SEU PR, e só ele"
  else
    fail "os registros se misturaram: review-record-PR-001.md cita PR-002 ou o inverso"
  fi
  if [ -f "$D6/pr-description-PR-002.md" ]; then
    fail "o legado do segundo PR sobreviveu à migração"
  else
    ok "o legado dos dois PRs foi removido"
  fi
else
  fail "a migração de uma entrega com dois PRs saiu com exit != 0"
  cat "$TMP/p6.log"
fi

echo
if [ "$FAILS" -eq 0 ]; then
  echo "migration.sh: 6 passos executados · falhas: 0"
  echo "migration.sh: PASS"
  exit 0
fi
echo "migration.sh: 6 passos executados · falhas: $FAILS"
echo "migration.sh: FAIL"
exit 1
