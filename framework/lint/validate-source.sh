#!/usr/bin/env bash
# AI SLDC Framework — auto-consistência do repositório CENTRAL.
#
# Uso: validate-source.sh [--root <caminho>]
#
# Este script NÃO é instalado nos repositórios filhos (ver MANIFEST.md, seção
# "Exclusões dentro do payload"): ele verifica o framework, não o consumidor.
#
# Roda em CI a cada push e pull_request (.github/workflows/ci.yml).
#
# Regra de implementação: TODOS os checks correm SEMPRE. Nenhum check fica atrás de
# "if [ $FAIL -eq 0 ]" — num framework anterior o check 1 falhando impediu o check 2 de
# rodar, e uma tag saiu com dois dos seis checks nunca executados. O exit code agrega.
set -u

ROOT="$(pwd -P)"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$1"; shift ;;
    -h|--help) echo "uso: validate-source.sh [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

[ -d "$ROOT" ] || { echo "erro: --root não é diretório: $ROOT" >&2; exit 1; }
ROOT="$(cd "$ROOT" && pwd -P)"

echo "validate-source.sh em $ROOT"
FAIL=0

# =============================================================== check 1
# Versão do schema: a constante do verificador e o schema_version do template do
# estado da entrega são o mesmo valor.
#
# Nesta versão do framework nenhum dos dois alvos existe. A ausência de AMBOS é
# condição EXPLÍCITA e passa declarando o alvo ausente — não é um grep que falha em
# silêncio. A ausência de apenas um é FAIL: significa que a fonte única virou duas,
# uma delas vazia.
if python3 - "$ROOT" <<'PY'
import json, os, re, sys

root = sys.argv[1]
VERIFIER = "framework/lint/check-artifacts.py"
TEMPLATE = "framework/templates/delivery-state.template.json"

vp = os.path.join(root, VERIFIER)
tp = os.path.join(root, TEMPLATE)
v_exists = os.path.isfile(vp)
t_exists = os.path.isfile(tp)

if not v_exists and not t_exists:
    print("  check 1: alvo ainda não existe (%s e %s). Nada a confrontar." % (VERIFIER, TEMPLATE))
    print("  check 1: este check passa por ausência declarada e volta a valer quando os alvos forem criados.")
    raise SystemExit(0)

achados = []

if not v_exists:
    achados.append("verificador ausente (%s) mas template presente (%s)" % (VERIFIER, TEMPLATE))
if not t_exists:
    achados.append("template ausente (%s) mas verificador presente (%s)" % (TEMPLATE, VERIFIER))

v_version = None
if v_exists:
    try:
        src = open(vp, encoding="utf-8").read()
    except Exception as exc:
        achados.append("%s ilegível: %s" % (VERIFIER, exc.__class__.__name__))
    else:
        m = re.search(r'^SCHEMA_VERSION\s*=\s*["\']([^"\']+)["\']', src, re.M)
        if m is None:
            achados.append("%s sem a constante SCHEMA_VERSION" % VERIFIER)
        else:
            v_version = m.group(1)

t_version = None
if t_exists:
    try:
        with open(tp, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:
        achados.append("%s não é JSON válido: %s" % (TEMPLATE, exc.__class__.__name__))
    else:
        if not isinstance(data, dict):
            achados.append("%s não é objeto JSON" % TEMPLATE)
        elif "schema_version" not in data:
            achados.append("%s sem a chave schema_version" % TEMPLATE)
        elif not isinstance(data["schema_version"], str):
            achados.append("%s: schema_version não é string" % TEMPLATE)
        else:
            t_version = data["schema_version"]

if v_version is not None and t_version is not None and v_version != t_version:
    achados.append(
        "divergência: %s diz %r, %s diz %r" % (VERIFIER, v_version, TEMPLATE, t_version)
    )

for a in achados:
    print("  check 1: " + a)
if achados:
    raise SystemExit(1)
print("  check 1: versão do schema consistente: %r" % v_version)
PY
then echo "check 1 — PASS"; else echo "check 1 — FAIL"; FAIL=1; fi

# =============================================================== check 2
# MANIFEST.md x install.sh: a lista de caminhos FRAMEWORK é idêntica NOS DOIS SENTIDOS.
if python3 - "$ROOT" <<'PY'
import os, sys

root = sys.argv[1]
START = "aisldc:framework-paths:start"
END = "aisldc:framework-paths:end"


def bloco(rel):
    path = os.path.join(root, rel)
    if not os.path.isfile(path):
        return None, ["%s ausente" % rel]
    try:
        linhas = open(path, encoding="utf-8").read().splitlines()
    except Exception as exc:
        return None, ["%s ilegível: %s" % (rel, exc.__class__.__name__)]
    i = [n for n, l in enumerate(linhas) if START in l]
    j = [n for n, l in enumerate(linhas) if END in l]
    if len(i) != 1 or len(j) != 1:
        return None, [
            "%s: esperado exatamente um marcador de abertura e um de fechamento "
            "da lista de caminhos (achei %d e %d)" % (rel, len(i), len(j))
        ]
    if j[0] < i[0]:
        return None, ["%s: marcador de fechamento antes do de abertura" % rel]
    bruto = linhas[i[0] + 1 : j[0]]
    caminhos = []
    for linha in bruto:
        t = linha.strip().strip('"').strip("'")
        # ignora linhas estruturais do shell (atribuição e fecho de variável)
        if not t or t in ('"', "FRAMEWORK_PATHS=\"", "#"):
            continue
        if t.startswith("#"):
            continue
        if "=" in t and not t.startswith("framework/"):
            continue
        if not t.startswith("framework/"):
            return None, ["%s: linha inesperada na lista de caminhos: %r" % (rel, linha)]
        caminhos.append(t)
    if not caminhos:
        return None, ["%s: lista de caminhos FRAMEWORK vazia" % rel]
    return caminhos, []


achados = []
man, e = bloco("MANIFEST.md")
achados += e
ins, e = bloco("install.sh")
achados += e

if man is not None and ins is not None:
    sm, si = set(man), set(ins)
    if len(sm) != len(man):
        achados.append("MANIFEST.md: caminho repetido na lista")
    if len(si) != len(ins):
        achados.append("install.sh: caminho repetido na lista")
    for p in sorted(sm - si):
        achados.append("caminho no MANIFEST.md e ausente do install.sh: %s" % p)
    for p in sorted(si - sm):
        achados.append("caminho no install.sh e ausente do MANIFEST.md: %s" % p)
    for p in sorted(sm | si):
        if not os.path.isdir(os.path.join(root, p)):
            achados.append("caminho FRAMEWORK declarado e inexistente em disco: %s" % p)

for a in achados:
    print("  check 2: " + a)
if achados:
    raise SystemExit(1)
print("  check 2: %d caminhos FRAMEWORK em sincronia bidirecional: %s" % (len(man), ", ".join(sorted(man))))
PY
then echo "check 2 — PASS"; else echo "check 2 — FAIL"; FAIL=1; fi

# =============================================================== check 3
# Marcador único: nenhum arquivo do repositório nomeia um marcador de bloco gerenciado
# diferente de aisldc:managed. Um marcador com dois nomes é a classe de defeito mais
# longeva do framework de origem: a regra de lint nomeava uma variante, o código
# escrevia outra, e nada executava a regra.
if python3 - "$ROOT" <<'PY'
import os, re, sys

root = sys.argv[1]
NOME_CANONICO = "aisldc"

# Montadas por concatenação de propósito: o literal proibido nunca aparece neste
# arquivo, então o próprio verificador não se autodenuncia nem precisa de exceção.
PROIBIDAS = [
    "BEGIN" + " MANAGED",
    "END" + " MANAGED",
    "adf" + ":managed",
]
PADRAO_PREFIXO = re.compile(r"([A-Za-z0-9_.-]+):managed:(?:start|end)")

achados = []
arquivos = 0

for base, dirs, nomes in os.walk(root):
    dirs[:] = [d for d in dirs if d != ".git"]
    for nome in sorted(nomes):
        caminho = os.path.join(base, nome)
        if os.path.islink(caminho):
            continue
        rel = os.path.relpath(caminho, root)
        try:
            with open(caminho, "rb") as fh:
                bruto = fh.read()
        except Exception as exc:
            achados.append("%s ilegível: %s" % (rel, exc.__class__.__name__))
            continue
        if b"\x00" in bruto:
            # binário: não carrega marcador de texto; registrado por transparência
            continue
        try:
            texto = bruto.decode("utf-8")
        except UnicodeDecodeError:
            achados.append("%s não é UTF-8 válido (todo arquivo do framework é UTF-8)" % rel)
            continue
        arquivos += 1
        for n, linha in enumerate(texto.splitlines(), 1):
            for variante in PROIBIDAS:
                if variante in linha:
                    achados.append(
                        "%s:%d nomeia marcador proibido %r (o único nome válido é %s:managed)"
                        % (rel, n, variante, NOME_CANONICO)
                    )
            for m in PADRAO_PREFIXO.finditer(linha):
                if m.group(1) != NOME_CANONICO:
                    achados.append(
                        "%s:%d usa prefixo de marcador %r (o único nome válido é %s:managed)"
                        % (rel, n, m.group(1), NOME_CANONICO)
                    )

for a in achados:
    print("  check 3: " + a)
if achados:
    raise SystemExit(1)
print("  check 3: %d arquivos de texto varridos, marcador com nome único: %s:managed" % (arquivos, NOME_CANONICO))
PY
then echo "check 3 — PASS"; else echo "check 3 — FAIL"; FAIL=1; fi

# =============================================================== check 4
# Proveniência de versão: LATEST == primeira versão do CHANGELOG.md == tag git ANOTADA
# existente. Tag ausente é FAIL. Tag leve (não anotada) é FAIL.
if python3 - "$ROOT" <<'PY'
import os, re, subprocess, sys

root = sys.argv[1]
achados = []

latest = None
p = os.path.join(root, "LATEST")
if not os.path.isfile(p):
    achados.append("LATEST ausente")
else:
    conteudo = open(p, encoding="utf-8").read().strip()
    if not re.match(r"^v\d+\.\d+\.\d+$", conteudo):
        achados.append("LATEST não contém uma única versão no formato vMAIOR.MENOR.PATCH: %r" % conteudo)
    else:
        latest = conteudo

topo = None
p = os.path.join(root, "CHANGELOG.md")
if not os.path.isfile(p):
    achados.append("CHANGELOG.md ausente")
else:
    for linha in open(p, encoding="utf-8").read().splitlines():
        m = re.match(r"^##\s+(v\d+\.\d+\.\d+)\b", linha)
        if m:
            topo = m.group(1)
            break
    if topo is None:
        achados.append("CHANGELOG.md sem nenhum cabeçalho de versão no formato '## vX.Y.Z'")

if latest and topo and latest != topo:
    achados.append("LATEST diz %s e o topo do CHANGELOG.md diz %s" % (latest, topo))

alvo = latest or topo
if alvo is None:
    achados.append("sem versão declarada: não há tag a confrontar")
else:
    # for-each-ref lê o tipo do objeto apontado DIRETO do ref store. `cat-file -t` passa
    # por resolução de revisão e não distingue os dois casos com a mesma clareza.
    try:
        ref = subprocess.run(
            ["git", "-C", root, "for-each-ref", "--format=%(objecttype)",
             "refs/tags/" + alvo],
            capture_output=True, text=True,
        )
    except Exception as exc:
        achados.append("git indisponível: %s" % exc.__class__.__name__)
    else:
        if ref.returncode != 0:
            achados.append(
                "git for-each-ref falhou para a tag %s: %s"
                % (alvo, ref.stderr.strip() or "sem mensagem")
            )
        else:
            t = ref.stdout.strip()
            if not t:
                achados.append("tag git %s não existe neste repositório" % alvo)
            elif t == "commit":
                achados.append(
                    "tag git %s é leve (não anotada); o ritual exige tag anotada. "
                    "Em CI, confirme antes que o checkout trouxe os OBJETOS de tag: "
                    "há ação de checkout que materializa tag anotada como leve, e o "
                    "remédio é um `git fetch --tags --force` explícito antes do gate — "
                    "sem ele este achado acusa o ambiente, não o repositório." % alvo
                )
            elif t != "tag":
                achados.append(
                    "tag git %s tem objeto de tipo %r, esperado 'tag'" % (alvo, t)
                )

for a in achados:
    print("  check 4: " + a)
if achados:
    raise SystemExit(1)
print("  check 4: LATEST == topo do CHANGELOG == tag anotada: %s" % alvo)
PY
then echo "check 4 — PASS"; else echo "check 4 — FAIL"; FAIL=1; fi

# =============================================================== veredito
if [ "$FAIL" -eq 0 ]; then
  echo "validate-source.sh: PASS"
  exit 0
fi
echo "validate-source.sh: FAIL"
exit 1
