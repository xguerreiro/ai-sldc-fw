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
# 7 checks. TODOS correm SEMPRE.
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

achados = []

# O PAR confrontado por este check é (constante SCHEMA_VERSION do verificador,
# schema_version do template do estado). O eixo da ausência declarada é a CONSTANTE, não
# o arquivo do verificador: nesta versão o verificador EXISTE (é o motor de lint da F2) e
# não declara SCHEMA_VERSION, porque o estado da entrega — e portanto a versão de schema —
# é de fase posterior. Ancorar a ausência na existência do arquivo faria o check reprovar
# o motor de lint por não antecipar o que a fase proíbe antecipar, e o defeito que ele
# guarda (fonte única virando duas, uma delas vazia) segue inteiro: a constante e o
# template continuam obrigados a aparecer JUNTOS.
v_version = None
if v_exists:
    try:
        src = open(vp, encoding="utf-8").read()
    except Exception as exc:
        achados.append("%s ilegível: %s" % (VERIFIER, exc.__class__.__name__))
    else:
        m = re.search(r'^SCHEMA_VERSION\s*=\s*["\']([^"\']+)["\']', src, re.M)
        if m is not None:
            v_version = m.group(1)

if v_version is None and not t_exists:
    print("  check 1: ausência DECLARADA — %s não declara a constante SCHEMA_VERSION e %s "
          "não existe. Nada a confrontar." % (VERIFIER, TEMPLATE))
    print("  check 1: o check volta a morder no instante em que QUALQUER um dos dois "
          "aparecer; a ausência de só um é FAIL.")
    raise SystemExit(0)

if v_version is None and t_exists:
    achados.append(
        "%s existe e declara schema_version, mas %s não declara a constante "
        "SCHEMA_VERSION: a fonte única virou duas, e uma delas está vazia"
        % (TEMPLATE, VERIFIER)
    )
if v_version is not None and not t_exists:
    achados.append(
        "%s declara SCHEMA_VERSION=%r, mas %s não existe: a constante não tem com o que "
        "ser confrontada" % (VERIFIER, v_version, TEMPLATE)
    )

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

# =============================================================== check 5
# Honestidade do catálogo: framework/lint/rules.yaml x check-artifacts.py --print-rules,
# NOS DOIS SENTIDOS, mais as constantes do motor que duplicam texto de outro arquivo.
#
# A regra constitucional vive aqui: NÃO EXISTE REGRA COM severity: erro E SEM
# executado_por. Na v7.0.0 do framework de origem existem 7 regras nessa combinação —
# apresentam-se como gate e não correm. É a classe de defeito mais longeva da linhagem.
if python3 - "$ROOT" <<'PY'
import importlib.util, json, os, re, subprocess, sys

root = sys.argv[1]
CATALOGO = "framework/lint/rules.yaml"
MOTOR = "framework/lint/check-artifacts.py"
STUB_AGENTS = "stubs/AGENTS.stub.md"
REGISTRY = "framework/agent/registry.md"

CLASSES = ("portada", "portada_aviso", "contrato_novo")
SEVERIDADES = ("erro", "aviso")
OBRIGATORIOS = ("id", "target", "check", "severity", "classe")

achados = []

# ---------------------------------------------------------------- catálogo
cp = os.path.join(root, CATALOGO)
catalogo = None
if not os.path.isfile(cp):
    achados.append("%s ausente" % CATALOGO)
else:
    try:
        with open(cp, encoding="utf-8") as fh:
            catalogo = json.load(fh)
    except Exception as exc:
        achados.append("%s não é legível com json.load: %s: %s"
                       % (CATALOGO, exc.__class__.__name__, exc))

regras = {}
if isinstance(catalogo, dict):
    bruto = catalogo.get("regras")
    if not isinstance(bruto, list):
        achados.append("%s: chave 'regras' ausente ou não é lista" % CATALOGO)
    else:
        for i, r in enumerate(bruto):
            if not isinstance(r, dict):
                achados.append("%s: regra #%d não é objeto" % (CATALOGO, i))
                continue
            rid = r.get("id")
            if not isinstance(rid, str) or not rid:
                achados.append("%s: regra #%d sem id utilizável" % (CATALOGO, i))
                continue
            if rid in regras:
                achados.append("%s: id repetido no catálogo: %s" % (CATALOGO, rid))
                continue
            for campo in OBRIGATORIOS:
                if campo not in r:
                    achados.append("%s: regra %s sem o campo obrigatório %s"
                                   % (CATALOGO, rid, campo))
            regras[rid] = r
elif catalogo is not None:
    achados.append("%s: topo não é objeto JSON" % CATALOGO)

# ---------------------------------------------------------------- tabela RULES do motor
mp = os.path.join(root, MOTOR)
tabela = None
if not os.path.isfile(mp):
    achados.append("%s ausente" % MOTOR)
else:
    proc = subprocess.run([sys.executable, mp, "--print-rules"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        achados.append("%s --print-rules falhou (exit %d): %s"
                       % (MOTOR, proc.returncode, proc.stderr.strip()[:200]))
    else:
        tabela = {}
        for linha in proc.stdout.splitlines():
            if not linha.strip():
                continue
            partes = linha.split("\t")
            if len(partes) != 2:
                achados.append("%s --print-rules emitiu linha fora do formato "
                               "'id<TAB>classe': %r" % (MOTOR, linha))
                tabela = None
                break
            tabela[partes[0].strip()] = partes[1].strip()
        if tabela is not None and not tabela:
            achados.append("%s --print-rules não listou nenhuma regra" % MOTOR)

# ---------------------------------------------------------------- 5a..5h
for rid in sorted(regras):
    r = regras[rid]
    sev = r.get("severity")
    classe = r.get("classe")
    executor = r.get("executado_por")
    vig = r.get("vigencia_erro")

    if sev not in SEVERIDADES:
        achados.append("5: regra %s com severity fora do vocabulário (%r); admitidos: %s"
                       % (rid, sev, ", ".join(SEVERIDADES)))
    if classe not in CLASSES:
        achados.append("5: regra %s com classe fora do vocabulário (%r); admitidas: %s"
                       % (rid, classe, ", ".join(CLASSES)))

    # 5d — REGRA CONSTITUCIONAL
    if sev == "erro" and executor is None:
        achados.append(
            "5d REGRA CONSTITUCIONAL VIOLADA: regra %s tem severity: erro e NÃO tem "
            "executado_por. A regra se apresenta como gate e não corre. Ou declare o "
            "executor, ou baixe a severity." % rid)
    if executor is not None and (not isinstance(executor, str) or not executor.strip()):
        achados.append("5a: regra %s com executado_por não utilizável: %r" % (rid, executor))
    elif isinstance(executor, str):
        # 5a — executor aponta para script que EXISTE
        alvo = os.path.join(root, "framework", "lint", executor.split()[0])
        if not os.path.isfile(alvo):
            achados.append("5a: regra %s declara executado_por %r e o script não existe "
                           "em framework/lint/" % (rid, executor))
        # 5b — executor é o motor e a regra tem de estar na tabela RULES
        if executor.split()[0] == "check-artifacts.py" and tabela is not None:
            if rid not in tabela:
                achados.append("5b: regra %s declara executado_por check-artifacts.py e "
                               "ESTÁ AUSENTE da tabela RULES do motor" % rid)
            elif classe is not None and tabela[rid] != classe:
                achados.append("5e: classe divergente para %s: catálogo diz %r, motor diz %r"
                               % (rid, classe, tabela[rid]))

    # 5f — severity erro junto com vigencia_erro é contradição: já é erro
    if sev == "erro" and vig is not None:
        achados.append("5f: regra %s tem severity: erro E vigencia_erro %r — contradição: "
                       "não se rampeia para onde já se está" % (rid, vig))
    # 5g — portada em aviso exige vigencia_erro
    if classe == "portada" and sev == "aviso" and vig is None:
        achados.append("5g: regra %s é classe portada em aviso e NÃO declara vigencia_erro "
                       "— rampa sem decisão registrada é rampa que nunca sobe" % rid)
    # 5i — portada_aviso não rampeia
    if classe == "portada_aviso" and vig is not None:
        achados.append("5i: regra %s é classe portada_aviso (aviso é o alvo final) e "
                       "declara vigencia_erro %r — contradição" % (rid, vig))
    # 5h — decisão citada tem arquivo
    if vig is not None:
        if not isinstance(vig, str) or not re.match(r"^DEC-\d{3,}$", vig):
            achados.append("5h: regra %s com vigencia_erro fora do esquema DEC-NNN: %r"
                           % (rid, vig))
        else:
            dirdec = os.path.join(root, "docs", "decisions")
            encontrados = []
            if os.path.isdir(dirdec):
                encontrados = [n for n in os.listdir(dirdec)
                               if n.startswith(vig + "-") and n.endswith(".md")]
            if not encontrados:
                achados.append("5h: regra %s cita %s em vigencia_erro e NÃO existe arquivo "
                               "docs/decisions/%s-*.md" % (rid, vig, vig))

# 5c — regra na tabela RULES e ausente do catálogo
if tabela is not None and regras:
    for rid in sorted(tabela):
        if rid not in regras:
            achados.append("5c: regra %s está na tabela RULES do motor e AUSENTE do %s"
                           % (rid, CATALOGO))

# ------------------------------------- 5j/5k — constantes do motor que duplicam texto
spec = None
motor_mod = None
if os.path.isfile(mp):
    # Importar o motor para ler as constantes NÃO pode deixar rastro em disco: sem isto o
    # import grava framework/lint/__pycache__/, que é um diretório binário DENTRO DO PAYLOAD
    # — vai para .ai/lint/__pycache__/ no repositório filho no próximo install.sh, e deixa
    # a árvore do framework suja depois de cada execução do gate. O gate não escreve no
    # repositório que ele verifica.
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("aisldc_motor", mp)
        motor_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(motor_mod)
    except Exception as exc:
        achados.append("5j: %s não pôde ser importado para leitura das constantes: %s: %s"
                       % (MOTOR, exc.__class__.__name__, exc))
        motor_mod = None

if motor_mod is not None:
    sp = os.path.join(root, STUB_AGENTS)
    if not os.path.isfile(sp):
        achados.append("5j: %s ausente: a constante AGENTS_PLACEHOLDERS do motor não tem "
                       "com o que ser confrontada" % STUB_AGENTS)
    else:
        stub = open(sp, encoding="utf-8").read()
        literais = getattr(motor_mod, "AGENTS_PLACEHOLDERS", None)
        if not isinstance(literais, (list, tuple)) or not literais:
            achados.append("5j: %s sem a constante AGENTS_PLACEHOLDERS utilizável" % MOTOR)
        else:
            for lit in literais:
                if not isinstance(lit, str) or lit not in stub:
                    achados.append(
                        "5j: AGENTS_PLACEHOLDERS do motor tem o literal %r, que NÃO "
                        "aparece em %s: a constante driftou do stub e a regra "
                        "agents-local-filled procura texto que o instalador não escreve"
                        % (lit, STUB_AGENTS))

    rp = os.path.join(root, REGISTRY)
    if not os.path.isfile(rp):
        achados.append("5k: %s ausente: o enum context_pattern_status do motor não tem "
                       "proprietário com o que ser confrontado" % REGISTRY)
    else:
        registry = open(rp, encoding="utf-8").read()
        valores = getattr(motor_mod, "CONTEXT_PATTERN_STATUS", None)
        if not isinstance(valores, (list, tuple)) or not valores:
            achados.append("5k: %s sem a constante CONTEXT_PATTERN_STATUS utilizável" % MOTOR)
        else:
            for v in valores:
                if not isinstance(v, str) or v not in registry:
                    achados.append(
                        "5k: CONTEXT_PATTERN_STATUS do motor tem %r, que NÃO aparece em "
                        "%s, que é o proprietário do enum" % (v, REGISTRY))

for a in achados:
    print("  check 5: " + a)
if achados:
    raise SystemExit(1)
decl = sorted(r for r in regras if regras[r].get("executado_por") is None)
print("  check 5: %d regras no catálogo, %d na tabela RULES, sincronia bidirecional"
      % (len(regras), len(tabela or {})))
print("  check 5: regras severity:erro sem executado_por: 0 (regra constitucional)")
print("  check 5: regras declarativas (sem executado_por, nunca citáveis como gate): %s"
      % (", ".join(decl) or "nenhuma"))
print("  check 5: AGENTS_PLACEHOLDERS x stub e CONTEXT_PATTERN_STATUS x registry: sem drift")
PY
then echo "check 5 — PASS"; else echo "check 5 — FAIL"; FAIL=1; fi

# =============================================================== check 6
# Suíte adversarial: exit 0, COBERTURA por regra, e o exemplar conforme passando limpo.
#
# O tripwire NÃO é contagem de linhas impressas. Na origem o check exige ">=80 casos
# executados" contando linhas que a própria suíte emite — uma suíte falsa com 80 print
# passa. Aqui conta-se CASO DECLARADO E CORRELACIONADO A REGRA, da saída estruturada
# (uma linha por caso, com id de regra e veredito), confrontada com a tabela RULES.
if python3 - "$ROOT" <<'PY'
import os, re, subprocess, sys

root = sys.argv[1]
SUITE = "framework/lint/selftest-artifacts.py"
MOTOR = "framework/lint/check-artifacts.py"
EXEMPLAR = "framework/examples/exemplar-conforme"

achados = []

sp = os.path.join(root, SUITE)
mp = os.path.join(root, MOTOR)
if not os.path.isfile(sp):
    achados.append("%s ausente" % SUITE)
if not os.path.isfile(mp):
    achados.append("%s ausente" % MOTOR)

tabela = set()
if os.path.isfile(mp):
    proc = subprocess.run([sys.executable, mp, "--print-rules"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        achados.append("%s --print-rules falhou" % MOTOR)
    else:
        for linha in proc.stdout.splitlines():
            if linha.strip():
                tabela.add(linha.split("\t")[0].strip())

cobertura = {}
casos = 0
if os.path.isfile(sp):
    proc = subprocess.run([sys.executable, sp], capture_output=True, text=True,
                          cwd=root)
    if proc.returncode != 0:
        achados.append("suíte adversarial reprovou (exit %d). Saída:" % proc.returncode)
        for linha in (proc.stdout + proc.stderr).splitlines():
            if "FALHA" in linha or "detalhe:" in linha:
                achados.append("  " + linha.strip())
    RE_CASO = re.compile(
        r"^CASO rule=(?P<rule>\S+) tipo=(?P<tipo>falsificante|legitimo) "
        r"nome=(?P<nome>\S+) veredito=(?P<vd>OK|FALHA)$")
    nomes = set()
    for linha in proc.stdout.splitlines():
        m = RE_CASO.match(linha.strip())
        if m is None:
            continue
        casos += 1
        nome = m.group("nome")
        if nome in nomes:
            achados.append("suíte declarou dois casos com o mesmo nome: %s" % nome)
        nomes.add(nome)
        cobertura.setdefault(m.group("rule"), set()).add(m.group("tipo"))
        if m.group("vd") != "OK":
            achados.append("caso reprovado na suíte: %s (regra %s)" % (nome, m.group("rule")))
    if casos == 0:
        achados.append("a suíte não emitiu NENHUMA linha CASO no formato estruturado: a "
                       "cobertura não pode ser aferida (fail-closed)")
    # O número que a suíte anuncia tem de bater com os casos que ela declarou. Resumo que
    # não fecha com as linhas é resumo que pode mentir.
    anunciado = None
    for linha in proc.stdout.splitlines():
        m = re.match(r"^CASOS_EXECUTADOS=(\d+)$", linha.strip())
        if m:
            anunciado = int(m.group(1))
    if anunciado is None:
        achados.append("a suíte não anunciou CASOS_EXECUTADOS=<n> em formato estável")
    elif anunciado != casos:
        achados.append("a suíte anuncia CASOS_EXECUTADOS=%d e declarou %d linhas CASO"
                       % (anunciado, casos))

for rid in sorted(tabela):
    tipos = cobertura.get(rid, set())
    if "falsificante" not in tipos:
        achados.append("COBERTURA: regra %s não tem caso FALSIFICANTE na suíte — mutante "
                       "vivo por construção" % rid)
    if "legitimo" not in tipos:
        achados.append("COBERTURA: regra %s não tem caso LEGÍTIMO na suíte — nada prova "
                       "ausência de falso-positivo" % rid)
for rid in sorted(set(cobertura) - tabela):
    achados.append("COBERTURA: a suíte tem caso para %r, que não está na tabela RULES do "
                   "motor" % rid)

# Exemplar conforme: o artefato legítimo que fica em disco e que toda regra nova tem de
# continuar deixando passar.
ep = os.path.join(root, EXEMPLAR)
if not os.path.isdir(ep):
    achados.append("%s ausente: a terceira peça da regra de ouro (exemplar conforme) não "
                   "existe" % EXEMPLAR)
elif os.path.isfile(mp):
    proc = subprocess.run([sys.executable, mp, "--root", ep, "--severity", "erro"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        achados.append("o exemplar conforme %s NÃO passa limpo no motor (exit %d):"
                       % (EXEMPLAR, proc.returncode))
        for linha in proc.stdout.splitlines():
            if linha.strip():
                achados.append("  " + linha.strip())

for a in achados:
    print("  check 6: " + a)
if achados:
    raise SystemExit(1)
print("  check 6: suíte adversarial exit 0 · %d casos correlacionados a regra" % casos)
print("  check 6: cobertura completa: %d regras, cada uma com falsificante E legítimo"
      % len(tabela))
print("  check 6: exemplar conforme passa limpo em --severity erro")
PY
then echo "check 6 — PASS"; else echo "check 6 — FAIL"; FAIL=1; fi

# =============================================================== check 7
# Ritual de release com EXECUTOR.
#
# Na origem uma release teve duas seções "### breaking" com bump MENOR e uma decisão
# autodeclarada fundacional, e NENHUM gate acusou porque nenhum dos dois executava. O
# EVOLUTION.md e o sanity check diziam a regra certa; dizer não é executar. A v7.0.0
# cita uma DEC e não tem o arquivo.
if python3 - "$ROOT" <<'PY'
import os, re, sys

root = sys.argv[1]
achados = []

# ----------------------------------------- 7a: breaking exige incremento do MAIOR
cp = os.path.join(root, "CHANGELOG.md")
if not os.path.isfile(cp):
    achados.append("CHANGELOG.md ausente")
else:
    linhas = open(cp, encoding="utf-8").read().splitlines()
    blocos = []
    for n, linha in enumerate(linhas):
        m = re.match(r"^##\s+(v(\d+)\.(\d+)\.(\d+))\b", linha)
        if m:
            blocos.append({"versao": m.group(1),
                           "maior": int(m.group(2)),
                           "menor": int(m.group(3)),
                           "patch": int(m.group(4)),
                           "inicio": n})
    if not blocos:
        achados.append("CHANGELOG.md sem nenhum cabeçalho de versão '## vX.Y.Z'")
    for i, b in enumerate(blocos):
        fim = blocos[i + 1]["inicio"] if i + 1 < len(blocos) else len(linhas)
        corpo = linhas[b["inicio"] + 1:fim]
        classes = set()
        for linha in corpo:
            m = re.match(r"^###\s+(aditiva|compat[íi]vel|breaking)\b", linha.strip(),
                         re.IGNORECASE)
            if m:
                classes.add(m.group(1).lower().replace("í", "i"))
            m = re.match(r"^Classifica[çc][ãa]o:\s*`?(aditiva|compat[íi]vel|breaking)`?",
                         linha.strip(), re.IGNORECASE)
            if m:
                classes.add(m.group(1).lower().replace("í", "i"))
        # Fail-closed: entrada sem classificação nenhuma é achado, não "sem breaking".
        if not classes:
            achados.append(
                "7a: entrada %s do CHANGELOG.md não declara classificação "
                "(aditiva | compatível | breaking). Entrada sem classificação é achado: "
                "ausência não é 'não é breaking'." % b["versao"])
            continue
        if "breaking" not in classes:
            continue
        if i + 1 >= len(blocos):
            # Primeira versão da linhagem marcada breaking: não há anterior com que
            # comparar. Declarado em vez de ignorado.
            achados.append(
                "7a: entrada %s é a mais antiga do CHANGELOG.md e está classificada "
                "breaking: não há versão anterior com que confrontar o incremento do "
                "MAIOR" % b["versao"])
            continue
        ant = blocos[i + 1]
        if b["maior"] <= ant["maior"]:
            achados.append(
                "7a: entrada %s está classificada `breaking` e NÃO incrementa o MAIOR em "
                "relação a %s (%d -> %d). Breaking exige bump MAIOR — verificado aqui, "
                "não prometido no EVOLUTION.md."
                % (b["versao"], ant["versao"], ant["maior"], b["maior"]))

# ----------------------------------------- 7b: toda DEC-NNN citada tem arquivo
dirdec = os.path.join(root, "docs", "decisions")
existentes = set()
if os.path.isdir(dirdec):
    for nome in os.listdir(dirdec):
        m = re.match(r"^(DEC-\d{3,})-.*\.md$", nome)
        if m:
            existentes.add(m.group(1))
else:
    achados.append("7b: docs/decisions/ ausente")

RE_DEC = re.compile(r"\b(DEC-\d{3,})\b")
citacoes = {}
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
            achados.append("7b: %s ilegível: %s" % (rel, exc.__class__.__name__))
            continue
        if b"\x00" in bruto:
            continue
        try:
            texto = bruto.decode("utf-8")
        except UnicodeDecodeError:
            achados.append("7b: %s não é UTF-8 válido" % rel)
            continue
        for n, linha in enumerate(texto.splitlines(), 1):
            for m in RE_DEC.finditer(linha):
                citacoes.setdefault(m.group(1), []).append("%s:%d" % (rel, n))

for dec in sorted(citacoes):
    if dec not in existentes:
        onde = ", ".join(citacoes[dec][:3])
        achados.append(
            "7b: %s é citada e NÃO tem arquivo em docs/decisions/%s-*.md. Citada em: %s"
            % (dec, dec, onde))

for a in achados:
    print("  check 7: " + a)
if achados:
    raise SystemExit(1)
print("  check 7: classificação declarada em toda entrada do CHANGELOG; nenhuma "
      "`breaking` sem bump MAIOR")
print("  check 7: %d decisões citadas, todas com arquivo em docs/decisions/: %s"
      % (len(citacoes), ", ".join(sorted(citacoes))))
PY
then echo "check 7 — PASS"; else echo "check 7 — FAIL"; FAIL=1; fi

# =============================================================== veredito
if [ "$FAIL" -eq 0 ]; then
  echo "validate-source.sh: PASS"
  exit 0
fi
echo "validate-source.sh: FAIL"
exit 1
