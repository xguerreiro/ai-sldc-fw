#!/usr/bin/env bash
# AI SLDC Framework — mutation testing caseiro sobre o motor de lint.
#
# Uso: checks/mutation.sh [--root <caminho-do-framework>] [--piso <n>]
#
# Mede o FURO DA SUÍTE, não a qualidade do motor. A pergunta respondida aqui é uma só:
# se eu quebrar o motor de propósito, a suíte adversarial percebe?
#
#   mutante MORTO = a suíte falhou com o motor quebrado (bom: a suíte morde)
#   mutante VIVO  = a suíte PASSOU com o motor quebrado (ruim: há furo, e ele tem nome)
#
# Dois mutantes são obrigatórios nesta medição, porque são os que a linhagem anterior
# deixou vivos:
#   1. main() sempre `return 0` — sobrevive a qualquer suíte que afira só por regra e
#      nunca por exit code;
#   2. remoção de uma chamada de achado(...) em cada regra, uma por vez.
#
# O resultado é o exit code: 0 se a taxa de mortos >= piso, 1 caso contrário.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
PISO=85

while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$(cd "$1" && pwd -P)"; shift ;;
    --piso)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --piso exige um número" >&2; exit 1; }
      PISO="$1"; shift ;;
    -h|--help) echo "uso: mutation.sh [--root <caminho>] [--piso <n>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

MOTOR="$ROOT/framework/lint/check-artifacts.py"
SUITE="$ROOT/framework/lint/selftest-artifacts.py"
[ -f "$MOTOR" ] || { echo "erro: motor ausente: $MOTOR" >&2; exit 1; }
[ -f "$SUITE" ] || { echo "erro: suíte ausente: $SUITE" >&2; exit 1; }

TMP="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
cleanup() { [ -n "${TMP:-}" ] && [ -d "$TMP" ] && rm -rf "$TMP"; return 0; }
trap cleanup EXIT

echo "mutation.sh — motor: framework/lint/check-artifacts.py · piso: ${PISO}%"
echo ""

# --------------------------------------------------------------- 1. gerar os mutantes
# As mutações são MECÂNICAS e deterministas. Localização por `ast` onde a estrutura
# importa (chamada de achado, corpo de main, condição de guarda) — nunca por regex sobre
# forma de código, que é como se remove meia chamada e se gera mutante que não compila.
if ! python3 - "$MOTOR" "$TMP/mutantes" > "$TMP/manifesto.tsv" <<'PY'
import ast, io, os, sys

origem, destino = sys.argv[1], sys.argv[2]
os.makedirs(destino, exist_ok=True)
fonte = io.open(origem, encoding="utf-8").read()
linhas = fonte.splitlines(True)
arvore = ast.parse(fonte)

MAX_POR_TIPO = 8
mutacoes = []   # (descricao, texto_mutado)


def substituir_faixa(ini, fim, novo_texto):
    """Troca as linhas [ini, fim] (1-based, inclusive) por novo_texto."""
    return "".join(linhas[:ini - 1]) + novo_texto + "".join(linhas[fim:])


def indent_de(linha):
    return linha[:len(linha) - len(linha.lstrip())]


# ----------------------------------------- remoção de chamada de achado(), uma por vez
alvos_achado = []
for no in ast.walk(arvore):
    if not isinstance(no, ast.Expr) or not isinstance(no.value, ast.Call):
        continue
    f = no.value.func
    nome = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
    if nome == "achado":
        alvos_achado.append((no.lineno, no.end_lineno))
for ini, fim in sorted(set(alvos_achado)):
    ind = indent_de(linhas[ini - 1])
    mutacoes.append(("achado-removido:linha-%d" % ini,
                     substituir_faixa(ini, fim, ind + "pass\n")))

# ----------------------------------------- main() sempre return 0
for no in ast.walk(arvore):
    if isinstance(no, ast.FunctionDef) and no.name == "main":
        primeiro = no.body[0].lineno
        ind = indent_de(linhas[primeiro - 1])
        texto = ("".join(linhas[:primeiro - 1]) + ind + "return 0\n"
                 + "".join(linhas[primeiro - 1:]))
        mutacoes.append(("main-sempre-return-0", texto))
        break

# ----------------------------------------- guarda esvaziada: if <cond>: -> if True:
guardas = []
for no in ast.walk(arvore):
    if isinstance(no, ast.If) and no.test.lineno == no.lineno:
        linha = linhas[no.lineno - 1]
        if linha.rstrip().endswith(":") and linha.lstrip().startswith("if "):
            guardas.append(no.lineno)
for ln in sorted(set(guardas))[:MAX_POR_TIPO]:
    ind = indent_de(linhas[ln - 1])
    mutacoes.append(("guarda-esvaziada:linha-%d" % ln,
                     substituir_faixa(ln, ln, ind + "if True:\n")))

# ----------------------------------------- trocas de token, uma ocorrência por vez
def trocas_de_token(antigo, novo, rotulo):
    feitas = 0
    for i, linha in enumerate(linhas):
        if feitas >= MAX_POR_TIPO:
            break
        s = linha.lstrip()
        if s.startswith("#"):
            continue
        if antigo not in linha:
            continue
        nova = linha.replace(antigo, novo, 1)
        mutacoes.append(("%s:linha-%d" % (rotulo, i + 1),
                         substituir_faixa(i + 1, i + 1, nova)))
        feitas += 1


trocas_de_token(" == ", " != ", "comparacao-invertida-igual")
trocas_de_token(" != ", " == ", "comparacao-invertida-diferente")
trocas_de_token(" and ", " or ", "and-virou-or")
trocas_de_token(" or ", " and ", "or-virou-and")
trocas_de_token("True", "False", "True-virou-False")
trocas_de_token("False", "True", "False-virou-True")
trocas_de_token(" not ", " ", "not-removido")

# ----------------------------------------- grava só o que compila
# Mutante que não compila é morto por construção e não mede nada da suíte: contá-lo
# inflaria a taxa com trabalho que a suíte não fez. Descartado e reportado.
gravados = 0
descartados = 0
for i, (desc, texto) in enumerate(mutacoes):
    try:
        compile(texto, "<mutante>", "exec")
    except SyntaxError:
        descartados += 1
        continue
    if texto == fonte:
        descartados += 1
        continue
    caminho = os.path.join(destino, "m%03d.py" % i)
    io.open(caminho, "w", encoding="utf-8").write(texto)
    sys.stdout.write("%s\t%s\n" % (caminho, desc))
    gravados += 1

sys.stderr.write("  mutantes gerados: %d · descartados por não compilar ou por serem "
                 "idênticos ao original: %d\n" % (gravados, descartados))
PY
then
  echo "erro: geração de mutantes falhou" >&2
  exit 1
fi

TOTAL=0
MORTOS=0
VIVOS_LISTA="$TMP/vivos.txt"
: > "$VIVOS_LISTA"

# --------------------------------------------------------------- 2. rodar a suíte
# --fail-fast: mutante morre na primeira divergência, o que torna a medição viável.
while IFS=$'\t' read -r caminho desc; do
  [ -n "$caminho" ] || continue
  TOTAL=$((TOTAL + 1))
  # --fixtures explícito: os artefatos de estado em disco entram na medição. Mutante que
  # sobrevive a uma suíte menor que a real é furo subestimado.
  if python3 "$SUITE" --engine "$caminho" --fail-fast \
       --fixtures "$ROOT/fixtures/rules/state" >"$TMP/out.log" 2>&1; then
    echo "  VIVO   $desc"
    echo "$desc" >> "$VIVOS_LISTA"
  else
    MORTOS=$((MORTOS + 1))
  fi
done < "$TMP/manifesto.tsv"

echo ""
if [ "$TOTAL" -eq 0 ]; then
  echo "erro: nenhum mutante gerado — a medição não aconteceu (fail-closed)" >&2
  exit 1
fi

TAXA="$(python3 -c "print('%.1f' % (100.0 * $MORTOS / $TOTAL))")"
echo "mutation: $MORTOS/$TOTAL mortos = ${TAXA}% · piso: ${PISO}%"
echo "mutantes vivos:"
if [ -s "$VIVOS_LISTA" ]; then
  sed 's/^/  - /' "$VIVOS_LISTA"
else
  echo "  nenhum"
fi

if python3 -c "import sys; sys.exit(0 if (100.0 * $MORTOS / $TOTAL) >= $PISO else 1)"; then
  echo "mutation.sh: PASS"
  exit 0
fi
echo "mutation.sh: FAIL — taxa abaixo do piso declarado"
exit 1
