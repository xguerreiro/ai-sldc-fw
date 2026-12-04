#!/usr/bin/env bash
# AI SLDC Framework — mutation testing caseiro sobre o motor de lint.
#
# Uso:
#   checks/mutation.sh [--root <caminho>] [--piso <n>]              medição COMPLETA
#   checks/mutation.sh --shard <I>/<N> --out <dir> [--piso <n>]     uma fatia
#   checks/mutation.sh --aggregate <dir> [--piso <n>]               VEREDITO do piso
#   checks/mutation.sh --selftest                                   prova que o agregador morde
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
#
# ============================================================================ SHARDING
# POR QUE SHARDAR E NÃO AMOSTRAR. A medição cresce com o catálogo: 109 mutantes x 103
# casos na v0.3.0, 148 x 182 na v0.4.0, 187 x 250 na v0.5.0 — 14 min na máquina local, e a
# CI é mais lenta. A saída óbvia seria amostrar mutantes, e ela é a errada: os DOIS furos
# que a v0.5.0 achou vinham de `guarda-esvaziada` e `comparacao-invertida-igual`, não de
# `achado-removido`. Qualquer amostragem que privilegiasse a família "óbvia" teria perdido
# exatamente os dois defeitos que importavam. Shardar mantém a medição COMPLETA e divide
# só o tempo.
#
# O PISO É GLOBAL, E SÓ O --aggregate O AFERE. Uma fatia que calcula a própria taxa e a
# compara com o piso é um gate DIFERENTE do declarado: com 4 fatias de ~47 mutantes, cinco
# sobreviventes concentrados numa fatia dão 89% nela e 97% no total. Por isso `--shard`
# NUNCA emite veredito de piso — ele escreve a contagem bruta num arquivo JSON e é o
# `--aggregate` que soma e decide.
#
# O --aggregate É FAIL-CLOSED EM TODAS AS PONTAS: fatia ausente, fatia repetida, fatias
# discordando de N, fatias discordando do piso, total zero e arquivo ilegível são FAIL, não
# "medição parcial". Ausência de medição não é aprovação — e o `--selftest` prova cada um
# desses ramos por exit code, porque fail-closed afirmado em comentário é fail-closed não
# verificado.
#
# A FATIA É ROUND-ROBIN, não bloco contíguo. O gerador emite os mutantes agrupados por
# FAMÍLIA (todos os achado-removido, depois main, depois as guardas, depois as trocas de
# token); em blocos contíguos, uma fatia inteira seria de uma família só, e a lista de
# vivos daquela fatia enganaria quem a lê.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
PISO=85
SHARD=""
OUT=""
AGREGAR=""
SELFTEST=""

uso() {
  cat <<'USO'
uso:
  mutation.sh [--root <caminho>] [--piso <n>]
  mutation.sh --shard <I>/<N> --out <dir> [--root <caminho>] [--piso <n>]
  mutation.sh --aggregate <dir> [--piso <n>]
  mutation.sh --selftest
USO
}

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
    --shard)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --shard exige <I>/<N>" >&2; exit 1; }
      SHARD="$1"; shift ;;
    --out)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --out exige um diretório" >&2; exit 1; }
      OUT="$1"; shift ;;
    --aggregate)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --aggregate exige um diretório" >&2; exit 1; }
      AGREGAR="$1"; shift ;;
    --selftest) SELFTEST=1; shift ;;
    -h|--help) uso; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

# --------------------------------------------------------- validação dos modos
# Modos mutuamente exclusivos: combinar --shard com --aggregate pediria um veredito de piso
# sobre uma fatia, que é precisamente o gate errado.
MODOS=0
[ -n "$SHARD" ] && MODOS=$((MODOS + 1))
[ -n "$AGREGAR" ] && MODOS=$((MODOS + 1))
[ -n "$SELFTEST" ] && MODOS=$((MODOS + 1))
if [ "$MODOS" -gt 1 ]; then
  echo "erro: --shard, --aggregate e --selftest são mutuamente exclusivos" >&2
  uso >&2; exit 1
fi

# --out é OBRIGATÓRIO com --shard. Uma fatia que roda sem deixar evidência em disco não
# pode ser somada por ninguém, e o seu exit 0 seria confundido com gate verde.
if [ -n "$SHARD" ] && [ -z "$OUT" ]; then
  echo "erro: --shard exige --out <dir>: a fatia NÃO emite veredito de piso, ela escreve" >&2
  echo "      a contagem bruta para o --aggregate somar. Sem --out não há o que somar." >&2
  exit 1
fi
if [ -n "$OUT" ] && [ -z "$SHARD" ]; then
  echo "erro: --out só tem sentido com --shard" >&2; exit 1
fi

SHARD_I=""
SHARD_N=""
if [ -n "$SHARD" ]; then
  SHARD_I="${SHARD%%/*}"
  SHARD_N="${SHARD##*/}"
  case "$SHARD" in
    */*) : ;;
    *) echo "erro: --shard espera a forma <I>/<N>, recebi: $SHARD" >&2; exit 1 ;;
  esac
  case "$SHARD_I$SHARD_N" in
    ''|*[!0-9]*) echo "erro: --shard espera inteiros em <I>/<N>, recebi: $SHARD" >&2; exit 1 ;;
  esac
  if [ "$SHARD_N" -lt 1 ] || [ "$SHARD_I" -lt 1 ] || [ "$SHARD_I" -gt "$SHARD_N" ]; then
    echo "erro: --shard fora de faixa: $SHARD (exigido 1 <= I <= N e N >= 1)" >&2; exit 1
  fi
fi

# ======================================================================== --selftest
# PROVA QUE O AGREGADOR MORDE. Fail-closed afirmado em comentário é fail-closed não
# verificado: aqui cada ramo de recusa tem um caso falsificante, aferido por EXIT CODE.
# Roda em menos de um segundo e não precisa do motor nem da suíte.
if [ -n "$SELFTEST" ]; then
  python3 - "$0" <<'PYSELF'
import json
import os
import shutil
import subprocess
import sys
import tempfile

script = os.path.abspath(sys.argv[1])
CHAVE = "aisldc-mutation-shard/1"


def fatia(i, n, total, mortos, vivos=None, **extra):
    d = {"schema": CHAVE, "shard": i, "shards": n, "piso": 85,
         "total": total, "mortos": mortos,
         "vivos": vivos if vivos is not None else
                  ["vivo-%d-%d" % (i, k) for k in range(total - mortos)]}
    d.update(extra)
    return d


CASOS = []


def caso(nome, fatias, esperado, piso=None, bruto=None):
    CASOS.append({"nome": nome, "fatias": fatias, "exit": esperado, "piso": piso,
                  "bruto": bruto or {}})


# ------------------------------------------------- aprovação: conjunto completo e acima
caso("completo-todos-mortos",
     [fatia(i, 4, 10, 10) for i in (1, 2, 3, 4)], 0)
caso("completo-com-vivos-acima-do-piso",
     [fatia(1, 4, 10, 9), fatia(2, 4, 10, 10), fatia(3, 4, 10, 10),
      fatia(4, 4, 10, 10)], 0)
# 85 de 100 é exatamente o piso, e o contrato é >= piso
caso("exatamente-no-piso",
     [fatia(1, 2, 50, 42), fatia(2, 2, 50, 43)], 0)
caso("fatia-unica-de-uma",
     [fatia(1, 1, 20, 19)], 0)

# ----------------------------------------------------------------- recusas fail-closed
caso("taxa-abaixo-do-piso",
     [fatia(1, 2, 50, 40), fatia(2, 2, 50, 40)], 1)
caso("fatia-ausente",
     [fatia(1, 4, 10, 10), fatia(2, 4, 10, 10), fatia(4, 4, 10, 10)], 1)
caso("fatia-repetida",
     [fatia(1, 2, 10, 10), fatia(1, 2, 10, 10)], 1)
caso("fatias-discordam-de-N",
     [fatia(1, 2, 10, 10), fatia(2, 3, 10, 10)], 1)
caso("fatias-discordam-do-piso",
     [fatia(1, 2, 10, 10), dict(fatia(2, 2, 10, 10), piso=50)], 1)
caso("piso-da-medicao-diferente-do-pedido",
     [fatia(1, 1, 10, 10)], 1, piso="90")
caso("total-zero",
     [fatia(1, 1, 0, 0)], 1)
caso("nenhuma-fatia",
     [], 1)
caso("schema-desconhecido",
     [dict(fatia(1, 1, 10, 10), schema="outro/9")], 1)
caso("campo-ausente",
     [{"schema": CHAVE, "shard": 1, "shards": 1, "piso": 85, "total": 10}], 1)
caso("mortos-maior-que-total",
     [fatia(1, 1, 10, 11, vivos=[])], 1)
caso("lista-de-vivos-nao-fecha",
     [dict(fatia(1, 1, 10, 8), vivos=["so-um"])], 1)
caso("shard-fora-de-faixa",
     [dict(fatia(1, 2, 10, 10), shard=5)], 1)
caso("tipo-errado-em-total",
     [dict(fatia(1, 1, 10, 10), total="10")], 1)
caso("json-invalido", None, 1, bruto={"fatia-1.json": "{isto nao e json"})
caso("topo-nao-e-objeto", None, 1, bruto={"fatia-1.json": "[1, 2, 3]"})

falhas = 0
for c in CASOS:
    tmp = tempfile.mkdtemp(prefix="aisldc-mut-selftest-")
    try:
        destino = os.path.join(tmp, "fatias")
        if c["nome"] != "nenhuma-fatia":
            os.makedirs(destino, exist_ok=True)
        for nome, texto in sorted(c["bruto"].items()):
            with open(os.path.join(destino, nome), "w", encoding="utf-8") as fh:
                fh.write(texto)
        for d in (c["fatias"] or []):
            nome = "fatia-%s.json" % d.get("shard")
            caminho = os.path.join(destino, nome)
            k = 1
            while os.path.exists(caminho):
                k += 1
                caminho = os.path.join(destino, "fatia-%s-%d.json" % (d.get("shard"), k))
            with open(caminho, "w", encoding="utf-8") as fh:
                json.dump(d, fh, ensure_ascii=False)
        cmd = ["bash", script, "--aggregate", destino]
        if c["piso"]:
            cmd += ["--piso", c["piso"]]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        veredito = "OK" if proc.returncode == c["exit"] else "FALHA"
        sys.stdout.write("CASO nome=%s exit=%d esperado=%d veredito=%s\n"
                         % (c["nome"], proc.returncode, c["exit"], veredito))
        if veredito == "FALHA":
            falhas += 1
            for linha in (proc.stdout + proc.stderr).splitlines():
                if "achado:" in linha or "FAIL" in linha or "PASS" in linha:
                    sys.stdout.write("  detalhe: %s\n" % linha.strip())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

aprovacoes = len([c for c in CASOS if c["exit"] == 0])
sys.stdout.write("\nCASOS=%d · aprovações esperadas=%d · recusas esperadas=%d · falhas=%d\n"
                 % (len(CASOS), aprovacoes, len(CASOS) - aprovacoes, falhas))
if falhas:
    sys.stdout.write("mutation.sh --selftest: FAIL\n")
    raise SystemExit(1)
sys.stdout.write("mutation.sh --selftest: PASS\n")
raise SystemExit(0)
PYSELF
  exit "$?"
fi

# ====================================================================== --aggregate
# O VEREDITO DO PISO MORA SÓ AQUI. Soma as fatias e decide. Fail-closed em todas as
# pontas: fatia ausente, repetida, discordante ou ilegível é FAIL, nunca "medição parcial".
if [ -n "$AGREGAR" ]; then
  python3 - "$AGREGAR" "$PISO" <<'PYAGG'
import json
import os
import sys

diretorio, piso = sys.argv[1], float(sys.argv[2])
CHAVE = "aisldc-mutation-shard/1"
achados = []

if not os.path.isdir(diretorio):
    print("  achado: %s não é diretório: não há fatia nenhuma a somar, e ausência de "
          "medição não é aprovação" % diretorio)
    print("mutation.sh --aggregate: FAIL")
    raise SystemExit(1)

arquivos = sorted(n for n in os.listdir(diretorio) if n.endswith(".json"))
if not arquivos:
    achados.append("%s não tem nenhum arquivo .json de fatia: a medição não aconteceu"
                   % diretorio)

fatias = {}
enes = set()
pisos = set()
for nome in arquivos:
    caminho = os.path.join(diretorio, nome)
    try:
        with open(caminho, encoding="utf-8") as fh:
            dados = json.load(fh)
    except (OSError, ValueError) as exc:
        achados.append("fatia %s ilegível ou não é JSON válido: %s: %s"
                       % (nome, exc.__class__.__name__, exc))
        continue
    if not isinstance(dados, dict):
        achados.append("fatia %s: topo não é objeto JSON" % nome)
        continue
    if dados.get("schema") != CHAVE:
        achados.append("fatia %s declara schema %r, esperado %r"
                       % (nome, dados.get("schema"), CHAVE))
        continue
    forma = {"shard": int, "shards": int, "total": int, "mortos": int}
    ruim = False
    for campo, tipo in sorted(forma.items()):
        valor = dados.get(campo)
        if isinstance(valor, bool) or not isinstance(valor, tipo):
            achados.append("fatia %s: campo %r ausente ou de tipo errado (%r)"
                           % (nome, campo, valor))
            ruim = True
    if not isinstance(dados.get("vivos"), list):
        achados.append("fatia %s: campo 'vivos' ausente ou não é lista" % nome)
        ruim = True
    if not isinstance(dados.get("piso"), (int, float)) or isinstance(dados.get("piso"), bool):
        achados.append("fatia %s: campo 'piso' ausente ou de tipo errado" % nome)
        ruim = True
    if ruim:
        continue
    i, n = dados["shard"], dados["shards"]
    if n < 1 or i < 1 or i > n:
        achados.append("fatia %s declara shard %d de %d, fora de faixa" % (nome, i, n))
        continue
    if dados["mortos"] > dados["total"] or dados["total"] < 0 or dados["mortos"] < 0:
        achados.append("fatia %s declara mortos=%d e total=%d, incoerente"
                       % (nome, dados["mortos"], dados["total"]))
        continue
    if len(dados["vivos"]) != dados["total"] - dados["mortos"]:
        achados.append("fatia %s declara %d vivos e total-mortos = %d: a lista de vivos "
                       "não fecha com a contagem" % (nome, len(dados["vivos"]),
                                                     dados["total"] - dados["mortos"]))
        continue
    if i in fatias:
        achados.append("fatia %d declarada DUAS vezes (%s e %s): somar as duas contaria "
                       "mutante repetido e inflaria a taxa"
                       % (i, fatias[i]["_arquivo"], nome))
        continue
    dados["_arquivo"] = nome
    fatias[i] = dados
    enes.add(n)
    pisos.add(float(dados["piso"]))

if len(enes) > 1:
    achados.append("as fatias discordam sobre quantas são: %s. Não há como saber se o "
                   "conjunto está completo" % ", ".join(str(x) for x in sorted(enes)))
elif enes:
    n = enes.pop()
    faltando = [i for i in range(1, n + 1) if i not in fatias]
    if faltando:
        achados.append("fatia(s) AUSENTE(S): %s de %d. Medição incompleta é dívida, não "
                       "resultado" % (", ".join(str(i) for i in faltando), n))

if len(pisos) > 1:
    achados.append("as fatias foram medidas com pisos diferentes (%s): a soma não tem "
                   "veredito único" % ", ".join("%g" % x for x in sorted(pisos)))
elif pisos:
    p = pisos.pop()
    if p != piso:
        achados.append("as fatias foram medidas com piso %g e este agregador recebeu %g: "
                       "o piso do veredito tem de ser o mesmo da medição" % (p, piso))

total = sum(f["total"] for f in fatias.values())
mortos = sum(f["mortos"] for f in fatias.values())
vivos = []
for i in sorted(fatias):
    vivos += [str(v) for v in fatias[i]["vivos"]]

if not achados and total == 0:
    achados.append("total de mutantes agregado é ZERO: nenhum mutante foi medido "
                   "(fail-closed)")

print("mutation.sh --aggregate — %d fatia(s) somada(s) · piso: %g%%"
      % (len(fatias), piso))
for i in sorted(fatias):
    f = fatias[i]
    print("  fatia %d/%d  %d/%d mortos  (%s)"
          % (i, f["shards"], f["mortos"], f["total"], f["_arquivo"]))
print("")
for a in achados:
    print("  achado: " + a)
if achados:
    print("mutation.sh --aggregate: FAIL")
    raise SystemExit(1)

taxa = 100.0 * mortos / total
print("mutation: %d/%d mortos = %.1f%% · piso: %g%%" % (mortos, total, taxa, piso))
print("mutantes vivos:")
for v in vivos:
    print("  - " + v)
if not vivos:
    print("  nenhum")
if taxa >= piso:
    print("mutation.sh --aggregate: PASS")
    raise SystemExit(0)
print("mutation.sh --aggregate: FAIL — taxa abaixo do piso declarado")
raise SystemExit(1)
PYAGG
  exit "$?"
fi

MOTOR="$ROOT/framework/lint/check-artifacts.py"
SUITE="$ROOT/framework/lint/selftest-artifacts.py"
[ -f "$MOTOR" ] || { echo "erro: motor ausente: $MOTOR" >&2; exit 1; }
[ -f "$SUITE" ] || { echo "erro: suíte ausente: $SUITE" >&2; exit 1; }

TMP="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
cleanup() { [ -n "${TMP:-}" ] && [ -d "$TMP" ] && rm -rf "$TMP"; return 0; }
trap cleanup EXIT

if [ -n "$SHARD" ]; then
  echo "mutation.sh — motor: framework/lint/check-artifacts.py · fatia ${SHARD_I}/${SHARD_N}"
  echo "  esta fatia NÃO emite veredito de piso: o piso é global e só o --aggregate o afere"
else
  echo "mutation.sh — motor: framework/lint/check-artifacts.py · piso: ${PISO}%"
fi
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

# --------------------------------------------------- 1b. a fatia, se houver
# GERADOS é contado ANTES do filtro: zero mutante gerado é fail-closed em qualquer modo,
# porque significa que a medição não aconteceu. Zero mutante NA FATIA é diferente e é
# legítimo (N maior que o número de mutantes), e quem recusa o conjunto vazio é o
# --aggregate, pelo total somado.
GERADOS="$(grep -c . "$TMP/manifesto.tsv" || true)"
if [ "${GERADOS:-0}" -eq 0 ]; then
  echo "erro: nenhum mutante gerado — a medição não aconteceu (fail-closed)" >&2
  exit 1
fi

ALVOS="$TMP/manifesto.tsv"
if [ -n "$SHARD" ]; then
  # Round-robin por índice de linha, NÃO bloco contíguo: o gerador emite os mutantes
  # agrupados por família, e em blocos uma fatia inteira seria de uma família só.
  ALVOS="$TMP/fatia.tsv"
  awk -v i="$SHARD_I" -v n="$SHARD_N" '(NR - 1) % n + 1 == i' \
    "$TMP/manifesto.tsv" > "$ALVOS"
  echo "  mutantes gerados: $GERADOS · nesta fatia: $(grep -c . "$ALVOS" || true)"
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
  # --fixtures explícito e apontando o PAI: TODAS as famílias de artefato em disco entram
  # na medição. Mutante que sobrevive a uma suíte menor que a real é furo subestimado.
  if python3 "$SUITE" --engine "$caminho" --fail-fast \
       --fixtures "$ROOT/fixtures/rules" >"$TMP/out.log" 2>&1; then
    echo "  VIVO   $desc"
    echo "$desc" >> "$VIVOS_LISTA"
  else
    MORTOS=$((MORTOS + 1))
  fi
done < "$ALVOS"

echo ""

# --------------------------------------------------- 3a. modo fatia: escreve e NÃO julga
if [ -n "$SHARD" ]; then
  mkdir -p "$OUT" || { echo "erro: não consegui criar $OUT" >&2; exit 1; }
  RESULTADO="$OUT/shard-${SHARD_I}-de-${SHARD_N}.json"
  if ! python3 - "$RESULTADO" "$SHARD_I" "$SHARD_N" "$PISO" "$TOTAL" "$MORTOS" \
         "$VIVOS_LISTA" <<'PYOUT'
import io, json, sys
caminho, i, n, piso, total, mortos, vivos_txt = sys.argv[1:8]
vivos = [l.strip() for l in io.open(vivos_txt, encoding="utf-8") if l.strip()]
dados = {
    "schema": "aisldc-mutation-shard/1",
    "shard": int(i),
    "shards": int(n),
    "piso": float(piso) if "." in piso else int(piso),
    "total": int(total),
    "mortos": int(mortos),
    "vivos": vivos,
}
# Coerência antes de gravar: evidência incoerente gravada é evidência que o agregador vai
# recusar depois, longe de onde o defeito nasceu.
assert dados["mortos"] <= dados["total"], "mortos > total"
assert len(vivos) == dados["total"] - dados["mortos"], "lista de vivos não fecha"
io.open(caminho, "w", encoding="utf-8").write(
    json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
print("  fatia %s/%s: %s/%s mortos · %d vivo(s) · evidência em %s"
      % (i, n, mortos, total, len(vivos), caminho))
PYOUT
  then
    echo "erro: a fatia não conseguiu gravar a evidência em $RESULTADO" >&2
    exit 1
  fi
  if [ -s "$VIVOS_LISTA" ]; then
    echo "  vivos nesta fatia:"
    sed 's/^/    - /' "$VIVOS_LISTA"
  fi
  echo "mutation.sh --shard ${SHARD_I}/${SHARD_N}: evidência gravada."
  echo "  O VEREDITO DO PISO NÃO SAIU DAQUI. Rode:"
  echo "    bash checks/mutation.sh --aggregate $OUT --piso $PISO"
  exit 0
fi

# --------------------------------------------------- 3b. modo completo: decide o piso
if [ "$TOTAL" -eq 0 ]; then
  echo "erro: nenhum mutante medido — a medição não aconteceu (fail-closed)" >&2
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
