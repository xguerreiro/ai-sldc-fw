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
# 14 checks. TODOS correm SEMPRE.
#
# Regra de implementação: TODOS os checks correm SEMPRE. Nenhum check fica atrás de
# "if [ $FAIL -eq 0 ]" — num framework anterior o check 1 falhando impediu o check 2 de
# rodar, e uma tag saiu com dois dos seis checks nunca executados. O exit code agrega.
set -u

ROOT="$(pwd -P)"
ONLY=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$1"; shift ;;
    --only)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --only exige uma lista de checks, ex: 5,11" >&2; exit 1; }
      ONLY="$1"; shift ;;
    -h|--help) echo "uso: validate-source.sh [--root <caminho>] [--only <n>[,<n>...]]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

[ -d "$ROOT" ] || { echo "erro: --root não é diretório: $ROOT" >&2; exit 1; }
ROOT="$(cd "$ROOT" && pwd -P)"

# --only roda só os checks pedidos, para uma suíte que testa um check não pagar os outros.
# Número fora de 1..14 é erro: um --only que não casa nada passaria sem rodar check algum.
if [ -n "$ONLY" ]; then
  for n in $(echo "$ONLY" | tr ',' ' '); do
    case "$n" in
      [1-9]|10|11|12|13|14) ;;
      *) echo "erro: --only: check inexistente: $n (válidos: 1 a 14)" >&2; exit 1 ;;
    esac
  done
fi
quer() {
  [ -z "$ONLY" ] && return 0
  case ",$ONLY," in *",$1,"*) return 0 ;; esac
  return 1
}

echo "validate-source.sh em $ROOT${ONLY:+ (só os checks $ONLY)}"
FAIL=0

# =============================================================== check 1
if quer 1; then
# FONTE ÚNICA do schema do estado e dos enums que o motor replica como constante.
#
# Três lugares podem dizer a versão vigente — a constante SCHEMA_VERSION do motor, o
# schema_version do esqueleto do template e a linha "Versão vigente" do registry — e os
# três são confrontados aqui. Na origem este mesmo trio divergia: um arquivo da fundação
# exemplificava "3.1" e falava em "aceita qualquer 3.x" enquanto o registry declarava piso
# "4.0". Três valores para um campo, em dois arquivos da fundação, e nenhum check
# confrontando-os.
#
# O mesmo confronto vale para os enums. O motor NÃO lê o template em tempo de execução
# (roda com --root contra árvores que não são instalações completas), então os valores são
# constantes nele — e constante sem confronto drifta em silêncio.
if python3 - "$ROOT" <<'PYC1'
import importlib.util, json, os, re, sys

root = sys.argv[1]
VERIFIER = "framework/lint/check-artifacts.py"
TEMPLATE = "framework/templates/delivery-state.md"
TEMPLATE_RISCO = "framework/templates/safety.md"
REGISTRY = "framework/agent/registry.md"

achados = []
texto_template = ""
RE_BLOCO = re.compile(r"^```json\s*$(.*?)^```\s*$", re.M | re.S)

# ------------------------------------------------------------------ esqueleto do template
esqueleto = None
tp = os.path.join(root, TEMPLATE)
if not os.path.isfile(tp):
    achados.append("%s ausente: o esqueleto canônico do estado é a fonte única dos enums"
                   % TEMPLATE)
else:
    texto = open(tp, encoding="utf-8").read()
    texto_template = texto
    blocos = RE_BLOCO.findall(texto)
    if len(blocos) != 1:
        achados.append("%s: esperado exatamente um bloco de esqueleto em cerca json "
                       "(achei %d)" % (TEMPLATE, len(blocos)))
    else:
        try:
            esqueleto = json.loads(blocos[0])
        except ValueError as exc:
            achados.append("%s: o esqueleto não é JSON válido: %s" % (TEMPLATE, exc))
        else:
            if not isinstance(esqueleto, dict):
                achados.append("%s: o esqueleto não é objeto JSON" % TEMPLATE)
                esqueleto = None

# ------------------------------------------------------------------------ motor importado
motor_mod = None
vp = os.path.join(root, VERIFIER)
if not os.path.isfile(vp):
    achados.append("%s ausente" % VERIFIER)
else:
    # Sem isto o import grava framework/lint/__pycache__/ DENTRO DO PAYLOAD. O gate não
    # escreve no repositório que ele verifica.
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("aisldc_motor_c1", vp)
        motor_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(motor_mod)
    except Exception as exc:
        achados.append("%s não pôde ser importado: %s: %s"
                       % (VERIFIER, exc.__class__.__name__, exc))

# ------------------------------------------------------------ versão: os três lugares
v_motor = getattr(motor_mod, "SCHEMA_VERSION", None) if motor_mod is not None else None
if motor_mod is not None and not isinstance(v_motor, str):
    achados.append("%s não declara a constante SCHEMA_VERSION como string" % VERIFIER)
    v_motor = None

v_template = None
if esqueleto is not None:
    if "schema_version" not in esqueleto:
        achados.append("%s: esqueleto sem a chave schema_version" % TEMPLATE)
    elif not isinstance(esqueleto["schema_version"], str):
        achados.append("%s: schema_version do esqueleto não é string" % TEMPLATE)
    else:
        v_template = esqueleto["schema_version"]

v_registry = None
rp = os.path.join(root, REGISTRY)
registry_texto = ""
if not os.path.isfile(rp):
    achados.append("%s ausente" % REGISTRY)
else:
    registry_texto = open(rp, encoding="utf-8").read()
    vistas = re.findall(r'Vers[ãa]o vigente:\s*`"([^"]+)"`', registry_texto)
    if len(vistas) != 1:
        achados.append("%s: esperada exatamente uma declaração de versão vigente no "
                       "formato 'Versão vigente: `\"X.Y\"`' (achei %d)"
                       % (REGISTRY, len(vistas)))
    else:
        v_registry = vistas[0]

trio = {VERIFIER: v_motor, TEMPLATE: v_template, REGISTRY: v_registry}
declarados = [k for k in trio if trio[k] is not None]
if not declarados:
    achados.append("nenhum dos três lugares declara a versão vigente do schema: a fonte "
                   "única está vazia (fail-closed)")
vistos = sorted(set(trio[k] for k in declarados))
if len(vistos) > 1:
    achados.append("divergência da versão vigente do schema: "
                   + " · ".join("%s diz %r" % (k, trio[k]) for k in sorted(trio)))

# --------------------------------------------- enums: constante do motor x esqueleto
def enum_do_esqueleto(*caminho):
    no = esqueleto
    for passo in caminho:
        if not isinstance(no, dict) or passo not in no:
            achados.append("%s: esqueleto sem o campo %s"
                           % (TEMPLATE, ".".join(str(c) for c in caminho)))
            return None
        no = no[passo]
    if not isinstance(no, str):
        achados.append("%s: campo %s do esqueleto não é string de enum"
                       % (TEMPLATE, ".".join(str(c) for c in caminho)))
        return None
    return tuple(no.split("|"))


if esqueleto is not None and motor_mod is not None:
    pares = [
        ("STATUS_ENUM", enum_do_esqueleto("status")),
        ("TASK_STATUS_ENUM", enum_do_esqueleto("tasks", "TASK-001", "status")),
        ("RISK_ENUM", enum_do_esqueleto("risk")),
        ("CHECKPOINT_STATUS_ENUM",
         enum_do_esqueleto("human_checkpoints", "CHK-001", "status")),
        ("PR_STATUS_ENUM", enum_do_esqueleto("prs", "PR-001", "status")),
        ("FOLLOWUP_STATUS_ENUM",
         enum_do_esqueleto("follow_ups", "FU-001", "status")),
        ("FOLLOWUP_PRIORITY_ENUM",
         enum_do_esqueleto("follow_ups", "FU-001", "priority")),
        ("RETENTION_STRATEGY_ENUM",
         enum_do_esqueleto("artifact_retention", "strategy")),
    ]
    for nome, do_esqueleto in pares:
        do_motor = getattr(motor_mod, nome, None)
        if not isinstance(do_motor, (list, tuple)) or not do_motor:
            achados.append("%s sem a constante %s utilizável" % (VERIFIER, nome))
            continue
        if do_esqueleto is None:
            continue
        if tuple(do_motor) != do_esqueleto:
            achados.append(
                "%s driftou do esqueleto de %s: motor diz (%s), esqueleto diz (%s) — o "
                "esqueleto é a fonte única, extraída com json.loads e split de barra"
                % (nome, TEMPLATE, ", ".join(do_motor), ", ".join(do_esqueleto)))

    placeholder_motor = getattr(motor_mod, "LEVEL_PLACEHOLDER", None)
    placeholder_esq = esqueleto.get("level")
    if placeholder_motor != placeholder_esq:
        achados.append(
            "LEVEL_PLACEHOLDER do motor é %r e o esqueleto traz %r: a regra "
            "state-level-valid procura um placeholder que o template não escreve"
            % (placeholder_motor, placeholder_esq))

# -------------- vocabulários do estágio de PR: constante do motor x proprietário
# Três enums com proprietário no REGISTRY (não estão no esqueleto, porque o esqueleto
# declara ai_review_mode: null — o valor do PR ainda não revisado) e dois com proprietário
# na linha "Formato de entrada de regressions_detected" do TEMPLATE (o esqueleto declara a
# lista VAZIA, então não há enum a extrair com json.loads).
#
# Nos dois casos o confronto é por PRESENÇA LITERAL do valor no arquivo proprietário, que é
# o mesmo arranjo de AGENTS_PLACEHOLDERS x stub: constante no motor, confronto no gate.
# Constante sem confronto drifta em silêncio, e foi assim que uma versão vigente se tornou
# três na linhagem de origem.
if motor_mod is not None:
    PROPRIETARIOS = (
        ("AI_REVIEW_MODE_ENUM", REGISTRY, registry_texto),
        ("AI_REVIEW_RECOMMENDATION_ENUM", REGISTRY, registry_texto),
        ("PR_REVIEW_DECISION_ENUM", REGISTRY, registry_texto),
        ("REGRESSION_TYPE_ENUM", TEMPLATE, texto_template),
        ("REGRESSION_RESOLUTION_ENUM", TEMPLATE, texto_template),
    )
    for nome, dono, conteudo in PROPRIETARIOS:
        valores = getattr(motor_mod, nome, None)
        if not isinstance(valores, (list, tuple)) or not valores:
            achados.append("%s sem a constante %s utilizável" % (VERIFIER, nome))
            continue
        if not conteudo:
            achados.append("%s ausente ou ilegível: a constante %s do motor não tem "
                           "proprietário com o que ser confrontada" % (dono, nome))
            continue
        for v in valores:
            if not isinstance(v, str) or ("`%s`" % v) not in conteudo:
                achados.append(
                    "%s do motor tem %r, que NÃO aparece como valor em %s, que é o "
                    "proprietário do vocabulário" % (nome, v, dono))

# -------------- veredito da revisão de risco: constante do motor x template proprietário
# RISK_VERDICT_ENUM é vocabulário de PROSA PT-BR, e o proprietário é o próprio template
# (framework/templates/safety.md, seção Veredito), como a classificação de
# compatibilidade do contract-check. O confronto é por presença LITERAL do valor, SEM
# crase: o template escreve os três numa linha de placeholder
# (`<pode seguir | ... | não pode seguir>`), e exigir crase aqui obrigaria a reescrever um
# template que vem verbatim do roteiro.
if motor_mod is not None:
    valores = getattr(motor_mod, "RISK_VERDICT_ENUM", None)
    bloqueante = getattr(motor_mod, "RISK_VERDICT_BLOQUEANTE", None)
    tp_risco = os.path.join(root, TEMPLATE_RISCO)
    conteudo_risco = ""
    if not os.path.isfile(tp_risco):
        achados.append("%s ausente: a constante RISK_VERDICT_ENUM do motor não tem "
                       "proprietário com o que ser confrontada" % TEMPLATE_RISCO)
    else:
        conteudo_risco = open(tp_risco, encoding="utf-8").read()
    if not isinstance(valores, (list, tuple)) or not valores:
        achados.append("%s sem a constante RISK_VERDICT_ENUM utilizável" % VERIFIER)
    elif conteudo_risco:
        for v in valores:
            if not isinstance(v, str) or v not in conteudo_risco:
                achados.append(
                    "RISK_VERDICT_ENUM do motor tem %r, que NÃO aparece em %s, que é o "
                    "proprietário do vocabulário" % (v, TEMPLATE_RISCO))
        if bloqueante not in valores:
            achados.append(
                "RISK_VERDICT_BLOQUEANTE do motor é %r e não está em RISK_VERDICT_ENUM: a "
                "regra risk-review-verdict compara o veredito bloqueante com um valor que "
                "o vocabulário não tem" % (bloqueante,))

# ------------------------------ final_status: constante do motor x enum do registry
if motor_mod is not None and registry_texto:
    valores = getattr(motor_mod, "FINAL_STATUS_ENUM", None)
    if not isinstance(valores, (list, tuple)) or not valores:
        achados.append("%s sem a constante FINAL_STATUS_ENUM utilizável" % VERIFIER)
    else:
        for v in valores:
            if not isinstance(v, str) or ("`%s`" % v) not in registry_texto:
                achados.append(
                    "FINAL_STATUS_ENUM do motor tem %r, que NÃO aparece como valor em %s, "
                    "proprietário do enum delivery_final_status" % (v, REGISTRY))

# -------------------- prompt fixo do revisor: constante do motor x bloco da skill
# O proprietário é o bloco `## Prompt fixo do revisor` de framework/skills/ai-review.md. O
# confronto é por IGUALDADE com o espaço normalizado: a skill quebra as linhas para leitura,
# e a quebra de linha não muda o que o revisor lê. Qualquer palavra a mais ou a menos é drift.
SKILL_REVISAO = "framework/skills/ai-review.md"
if motor_mod is not None:
    prompt = getattr(motor_mod, "PROMPT_FIXO_REVISOR", None)
    sp = os.path.join(root, SKILL_REVISAO)
    if not isinstance(prompt, str) or not prompt.strip():
        achados.append("%s sem a constante PROMPT_FIXO_REVISOR utilizável" % VERIFIER)
    elif not os.path.isfile(sp):
        achados.append("%s ausente: a constante PROMPT_FIXO_REVISOR do motor não tem "
                       "proprietário com o que ser confrontada" % SKILL_REVISAO)
    else:
        texto_skill = open(sp, encoding="utf-8").read()
        m = re.search(r"^## Prompt fixo do revisor\s*$.*?^```text\s*$(.*?)^```\s*$",
                      texto_skill, re.M | re.S)
        if m is None:
            achados.append("%s sem o bloco ```text da seção 'Prompt fixo do revisor'"
                           % SKILL_REVISAO)
        elif " ".join(m.group(1).split()) != " ".join(prompt.split()):
            achados.append("PROMPT_FIXO_REVISOR do motor driftou do bloco 'Prompt fixo do "
                           "revisor' de %s, que é o proprietário do texto: o lint passaria "
                           "a cobrar um prompt que a skill não manda enviar" % SKILL_REVISAO)

for a in achados:
    print("  check 1: " + a)
if achados:
    raise SystemExit(1)
print("  check 1: PROMPT_FIXO_REVISOR do motor x %s: sem drift" % SKILL_REVISAO)
print("  check 1: versão vigente do schema em UM valor nos três lugares: %r" % v_motor)
print("  check 1: STATUS_ENUM, TASK_STATUS_ENUM, RISK_ENUM, CHECKPOINT_STATUS_ENUM, "
      "PR_STATUS_ENUM, FOLLOWUP_STATUS_ENUM, FOLLOWUP_PRIORITY_ENUM, "
      "RETENTION_STRATEGY_ENUM e LEVEL_PLACEHOLDER do motor em sincronia com o esqueleto "
      "do template")
print("  check 1: FINAL_STATUS_ENUM do motor x registry: sem drift")
print("  check 1: AI_REVIEW_MODE_ENUM, AI_REVIEW_RECOMMENDATION_ENUM e "
      "PR_REVIEW_DECISION_ENUM x registry · REGRESSION_TYPE_ENUM e "
      "REGRESSION_RESOLUTION_ENUM x template: sem drift")
print("  check 1: RISK_VERDICT_ENUM e RISK_VERDICT_BLOQUEANTE do motor x %s: sem drift"
      % TEMPLATE_RISCO)
PYC1
then echo "check 1 — PASS"; else echo "check 1 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 2
if quer 2; then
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

fi
# =============================================================== check 3
if quer 3; then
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

fi
# =============================================================== check 4
if quer 4; then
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

fi
# =============================================================== check 5
if quer 5; then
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

# Classe de ISENÇÃO POR ESTADO DA ENTREGA. Ausência no catálogo significa `integridade`:
# default fail-closed, declarado em rules.yaml e replicado como ISENCAO_PADRAO no motor.
CLASSES_ISENCAO = ("progressao", "integridade")
ISENCAO_PADRAO = "integridade"

achados = []


def carregar_leitor_de_catalogo(raiz):
    """Importa o leitor ÚNICO do catálogo (checks/catalog-reader.py).

    FAIL-CLOSED, e isto é o ponto: na ausência do leitor NÃO existe fallback para
    `json.load` puro. Cair em silêncio para o leitor fraco reintroduziria exatamente a
    isenção que o leitor único fecha — chave duplicada virando a `severity` de uma regra
    sem nada acusar."""
    lp = os.path.join(raiz, "checks", "catalog-reader.py")
    if not os.path.isfile(lp):
        return None, ("checks/catalog-reader.py ausente: o catálogo não pode ser lido com "
                      "a trava de chave duplicada, e não há fallback (fail-closed)")
    # Sem isto o import grava checks/__pycache__/ e o gate suja a árvore que verifica.
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("aisldc_catalog_reader", lp)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as exc:
        return None, ("checks/catalog-reader.py não pôde ser importado: %s: %s"
                      % (exc.__class__.__name__, exc))
    return mod, None


# ---------------------------------------------------------------- catálogo
cp = os.path.join(root, CATALOGO)
catalogo = None
leitor, erro_leitor = carregar_leitor_de_catalogo(root)
if leitor is None:
    # Sem prefixo próprio: quem imprime já diz "check 5:", e "check 5: 5: ..." é ruído.
    achados.append(erro_leitor)
else:
    catalogo, problemas = leitor.ler_catalogo(cp, CATALOGO)
    achados.extend(problemas)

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
isencao_motor = {}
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
            if len(partes) != 3:
                achados.append("%s --print-rules emitiu linha fora do formato "
                               "'id<TAB>classe<TAB>classe_de_isencao': %r" % (MOTOR, linha))
                tabela = None
                break
            tabela[partes[0].strip()] = partes[1].strip()
            isencao_motor[partes[0].strip()] = partes[2].strip()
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
        # 5a — executor aponta para script que EXISTE.
        #
        # DUAS formas de resolução, declaradas em rules.yaml (_semantica.executado_por):
        # valor SEM barra resolve sob framework/lint/; valor COM barra resolve sob
        # framework/. A segunda nasceu na v0.9.0 com backlog-ref-verifiable e
        # archive-immutable, cujo executor é framework/metrics/verify.sh — as duas precisam
        # de consulta externa (GitHub e git) que o motor de lint de artefato não tem.
        #
        # Sem as duas formas, uma regra com executor real em metrics/ seria recusada aqui e
        # a saída óbvia seria baixar a severity dela: o gate empurraria a regra para a
        # condição que ele existe para impedir.
        script = executor.split()[0]
        if "/" in script:
            alvo = os.path.join(root, "framework", script)
            onde = "framework/"
        else:
            alvo = os.path.join(root, "framework", "lint", script)
            onde = "framework/lint/"
        if not os.path.isfile(alvo):
            achados.append("5a: regra %s declara executado_por %r e o script não existe "
                           "em %s" % (rid, executor, onde))
        # 5b — executor é o motor e a regra tem de estar na tabela RULES
        if script == "check-artifacts.py" and tabela is not None:
            if rid not in tabela:
                achados.append("5b: regra %s declara executado_por check-artifacts.py e "
                               "ESTÁ AUSENTE da tabela RULES do motor" % rid)
            elif classe is not None and tabela[rid] != classe:
                achados.append("5e: classe divergente para %s: catálogo diz %r, motor diz %r"
                               % (rid, classe, tabela[rid]))
        # 5m — o inverso de 5b: regra com executor que NÃO é o motor não pode estar na
        # tabela RULES. Estar nas duas significaria DOIS executores para a mesma regra, em
        # linguagens diferentes — a classe de defeito que derrubou a regra de versão de
        # schema na linhagem de origem: a trava existia em dois lugares e concordava em
        # nenhum.
        elif script != "check-artifacts.py" and tabela is not None and rid in tabela:
            achados.append(
                "5m: regra %s declara executado_por %r e TAMBÉM está na tabela RULES do "
                "motor: dois executores para a mesma regra driftam, e a trava mais "
                "perigosa é a que existe em dois lugares e concorda em nenhum"
                % (rid, executor))

    # 5l — classe de isenção por estado da entrega, catálogo x motor
    isencao = r.get("classe_isencao", ISENCAO_PADRAO)
    if isencao not in CLASSES_ISENCAO:
        achados.append("5l: regra %s com classe_isencao fora do vocabulário (%r); "
                       "admitidas: %s" % (rid, isencao, ", ".join(CLASSES_ISENCAO)))
    elif rid in isencao_motor and isencao_motor[rid] != isencao:
        achados.append(
            "5l: classe de isenção divergente para %s: catálogo diz %r, motor diz %r — "
            "a classe decide se a regra silencia em entrega fechada, e divergir aqui é "
            "divergir sobre quando a trava para de morder"
            % (rid, isencao, isencao_motor[rid]))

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
prog = sorted(r for r in regras
              if regras[r].get("classe_isencao", ISENCAO_PADRAO) == "progressao")
print("  check 5: classe de isenção em sincronia catálogo x motor · progressão: %d (%s) · "
      "integridade: %d"
      % (len(prog), ", ".join(prog) or "nenhuma", len(regras) - len(prog)))
print("  check 5: AGENTS_PLACEHOLDERS x stub e CONTEXT_PATTERN_STATUS x registry: sem drift")
PY
then echo "check 5 — PASS"; else echo "check 5 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 6
if quer 6; then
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
de_disco = None
if os.path.isfile(sp):
    # --fixtures é passado EXPLICITAMENTE, e aponta o PAI: no repositório central os
    # artefatos em disco são obrigatórios, e a suíte trata a ausência deles como erro em vez
    # de "sem casos". Apontar o pai em vez de enumerar as famílias (state, spec, contract,
    # planning) é deliberado: família nova que ninguém acrescenta ao chamador é família que
    # não roda, e a ausência não apareceria em lugar nenhum. Ausência de medição não é
    # aprovação.
    proc = subprocess.run(
        [sys.executable, sp, "--fixtures", os.path.join(root, "fixtures", "rules")],
        capture_output=True, text=True, cwd=root)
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
    # Os artefatos em disco (fixtures/rules/*/) são obrigatórios aqui. Zero
    # casos de disco significa que o diretório sumiu, ou que o manifesto esvaziou, e os
    # casos adversariais em profundidade deixaram de rodar sem nada acusar.
    for linha in proc.stdout.splitlines():
        m = re.match(r"^CASOS_DE_DISCO=(\d+)$", linha.strip())
        if m:
            de_disco = int(m.group(1))
    if de_disco is None:
        achados.append("a suíte não anunciou CASOS_DE_DISCO=<n>: não há como saber se os "
                       "artefatos de fixtures/rules/*/ foram exercitados")
    elif de_disco == 0:
        achados.append("CASOS_DE_DISCO=0: nenhum subdiretório de fixtures/rules/ "
                       "contribuiu com caso. Ausência de medição não é aprovação")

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
print("  check 6: suíte adversarial exit 0 · %d casos correlacionados a regra "
      "(%d vindos de fixtures/rules/*/)" % (casos, de_disco or 0))
print("  check 6: cobertura completa: %d regras, cada uma com falsificante E legítimo"
      % len(tabela))
print("  check 6: exemplar conforme passa limpo em --severity erro")
PY
then echo "check 6 — PASS"; else echo "check 6 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 7
if quer 7; then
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

fi
# =============================================================== check 8
if quer 8; then
# Vocabulário de estados em UM lugar: a máquina de estados x o esqueleto do template.
#
# O esqueleto JSON de framework/templates/delivery-state.md é a FONTE ÚNICA do enum de
# status (registry.md, tabela de enums delegados). framework/agent/state-machine.md mostra
# os mesmos estados como vista legível, e dois lugares declarando o mesmo vocabulário sem
# check confrontando-os é como um vocabulário se torna dois.
#
# O check também recusa guard sem situação declarada: toda aresta diz [ativo] ou
# [pendente: F<N>]. Guard anunciado como ativo e verificado por ninguém é a classe de
# defeito mais longeva da linhagem de origem — 7 regras `severity: erro` sem executor.
if python3 - "$ROOT" <<'PYC8'
import json, os, re, sys

root = sys.argv[1]
TEMPLATE = "framework/templates/delivery-state.md"
MAQUINA = "framework/agent/state-machine.md"

achados = []
RE_JSON = re.compile(r"^```json\s*$(.*?)^```\s*$", re.M | re.S)
RE_ARESTA = re.compile(
    r"^(?P<de>[A-Z][A-Z_]*)\s*->\s*(?P<para>[^\[]+?)\s*(?:\[(?P<marca>[^\]]+)\])?\s*$")
RE_PENDENTE = re.compile(r"^pendente:\s*F(\d+)$")


def bloco_de_texto(texto, titulo):
    """Primeiro bloco cercado da seção de nível 2 cujo título começa com `titulo`.

    Localizar um bloco por delimitador exato e tokenizar uma lista plana de identificadores
    ASCII não é escrever parser: nenhuma indentação, aspas ou '-' de lista é interpretada.
    """
    linhas = texto.splitlines()
    dentro_secao = False
    dentro_bloco = False
    corpo = []
    for linha in linhas:
        if linha.startswith("## "):
            if dentro_bloco:
                break
            dentro_secao = linha[3:].strip().startswith(titulo)
            continue
        if not dentro_secao:
            continue
        if linha.strip().startswith("```"):
            if dentro_bloco:
                return corpo
            dentro_bloco = True
            continue
        if dentro_bloco:
            corpo.append(linha)
    if dentro_bloco:
        achados.append("%s: cerca de código aberta e nunca fechada na seção %r"
                       % (MAQUINA, titulo))
        return corpo
    return None


# ------------------------------------------------------------ enum de status do esqueleto
do_esqueleto = None
tp = os.path.join(root, TEMPLATE)
if not os.path.isfile(tp):
    achados.append("%s ausente" % TEMPLATE)
else:
    blocos = RE_JSON.findall(open(tp, encoding="utf-8").read())
    if len(blocos) != 1:
        achados.append("%s: esperado exatamente um bloco de esqueleto (achei %d)"
                       % (TEMPLATE, len(blocos)))
    else:
        try:
            esq = json.loads(blocos[0])
        except ValueError as exc:
            achados.append("%s: esqueleto não é JSON válido: %s" % (TEMPLATE, exc))
        else:
            valor = esq.get("status") if isinstance(esq, dict) else None
            if not isinstance(valor, str):
                achados.append("%s: esqueleto sem o campo status como string de enum"
                               % TEMPLATE)
            else:
                do_esqueleto = valor.split("|")

# -------------------------------------------------------- estados da máquina de estados
da_maquina = None
arestas = []
mp = os.path.join(root, MAQUINA)
if not os.path.isfile(mp):
    achados.append("%s ausente" % MAQUINA)
else:
    texto = open(mp, encoding="utf-8").read()
    corpo = bloco_de_texto(texto, "Estados")
    if corpo is None:
        achados.append("%s: seção '## Estados' sem bloco de código com a lista de estados"
                       % MAQUINA)
    else:
        da_maquina = []
        for linha in corpo:
            for token in linha.split():
                if re.match(r"^[A-Z][A-Z_]*$", token):
                    da_maquina.append(token)
        if not da_maquina:
            achados.append("%s: a lista de estados está vazia" % MAQUINA)

    corpo = bloco_de_texto(texto, "Transições e guards")
    if corpo is None:
        achados.append("%s: seção '## Transições e guards' sem bloco de código" % MAQUINA)
    else:
        for n, linha in enumerate(corpo, 1):
            if not linha.strip() or linha.startswith((" ", "\t")):
                continue
            m = RE_ARESTA.match(linha.strip())
            if m is None:
                achados.append("%s: linha %d do bloco de transições não é uma aresta "
                               "legível: %r" % (MAQUINA, n, linha.strip()))
                continue
            destinos = [d.strip() for d in m.group("para").split("|")]
            if any(d.startswith("(") for d in destinos):
                continue  # DONE -> (terminal) e BLOCKED -> (manual: ...)
            marca = (m.group("marca") or "").strip()
            if marca == "ativo":
                situacao = "ativo"
            elif RE_PENDENTE.match(marca):
                situacao = "pendente"
            else:
                achados.append(
                    "%s: aresta %s -> %s sem situação declarada (%r): toda aresta diz "
                    "[ativo] ou [pendente: F<N>]. Guard anunciado como ativo e verificado "
                    "por ninguém é gate de mentira"
                    % (MAQUINA, m.group("de"), " | ".join(destinos), marca))
                continue
            for d in destinos:
                arestas.append((m.group("de"), d, situacao))

# ------------------------------------------------------------------------- confrontos
if do_esqueleto is not None and da_maquina is not None:
    if da_maquina != do_esqueleto:
        faltam = [s for s in do_esqueleto if s not in da_maquina]
        sobram = [s for s in da_maquina if s not in do_esqueleto]
        if faltam:
            achados.append("estado no enum do esqueleto e AUSENTE de %s: %s"
                           % (MAQUINA, ", ".join(faltam)))
        if sobram:
            achados.append("estado em %s e AUSENTE do enum do esqueleto de %s: %s"
                           % (MAQUINA, TEMPLATE, ", ".join(sobram)))
        if not faltam and not sobram:
            achados.append("mesma lista de estados em ordem DIFERENTE: %s declara (%s) e "
                           "o esqueleto declara (%s). A ordem é contrato: o esqueleto é a "
                           "fonte única." % (MAQUINA, ", ".join(da_maquina),
                                             ", ".join(do_esqueleto)))

if da_maquina is not None:
    validos = set(da_maquina)
    for de, para, _situacao in arestas:
        for estado in (de, para):
            if estado not in validos:
                achados.append("%s: aresta %s -> %s nomeia o estado %r, que não está na "
                               "lista de estados" % (MAQUINA, de, para, estado))

for a in achados:
    print("  check 8: " + a)
if achados:
    raise SystemExit(1)
ativos = [a for a in arestas if a[2] == "ativo"]
pendentes = [a for a in arestas if a[2] == "pendente"]
print("  check 8: %d estados, idênticos e na mesma ordem em %s e no esqueleto de %s"
      % (len(da_maquina), MAQUINA, TEMPLATE))
print("  check 8: %d arestas com situação declarada — ativas: %d · pendentes de fase "
      "futura: %d" % (len(arestas), len(ativos), len(pendentes)))
PYC8
then echo "check 8 — PASS"; else echo "check 8 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 9
if quer 9; then
# PARIDADE DE ARTEFATO: todo template tem exemplar em framework/examples/ e é citado por
# ao menos uma skill. Template órfão é FAIL nos dois sentidos.
#
# POR QUE AS DUAS METADES, E NÃO UMA
#   sem exemplar  — a terceira peça da regra de ouro falta, e o template ensina a FORMA sem
#                   ensinar o preenchimento. É a peça que apodrece em silêncio: ninguém a
#                   executa, e um exemplar que nunca existiu não deixa rastro.
#   sem skill     — o template existe e NENHUM procedimento o abre. Ele não é alcançável
#                   por intenção nenhuma: um artefato que o framework sabe validar e não
#                   sabe pedir.
#
# RELAÇÃO COM check-examples.sh: a metade do exemplar ali cobre só os templates de artefato
# de GUARD (alvo específico no catálogo) e faz o confronto INVERSO contra o catálogo. Este
# check cobre TODOS os templates e acrescenta a citação por skill. Os dois derivam a lista
# de disco, nunca à mão.
#
# LIMITE DECLARADO — "derivado, não escrito à mão" NÃO é aferido aqui.
# Este check verifica EXISTÊNCIA de exemplar e CITAÇÃO por skill. Ele NÃO verifica que o
# exemplar foi derivado do template, e em particular NÃO exige paridade de seção entre os
# dois. Medido antes de decidir: exigir que toda seção `(OBRIGATÓRIA)` do template apareça
# no exemplar produz 14 divergências nesta árvore, e a maioria é LEGÍTIMA — seção opcional
# deletada (que o template manda deletar), conteúdo obrigatório promovido a `###` dentro de
# outra seção, condição satisfeita de outra forma. Uma asserção com maioria de
# falso-positivo não é gate: é ruído que ensina a ignorar o gate.
# O limite está aqui em vez de fingido como cobertura.
if python3 - "$ROOT" <<'PYC9'
import fnmatch
import os
import re
import sys

root = sys.argv[1]
TEMPLATES = os.path.join(root, "framework", "templates")
EXEMPLOS = os.path.join(root, "framework", "examples")
SKILLS = os.path.join(root, "framework", "skills")
achados = []


def generaliza(nome):
    """Nome de instância declarado -> GLOB: <...> e NNN viram curinga."""
    t = re.sub(r"<[^>]*>", "*", nome)
    return re.sub(r"NNN+", "*", t)


def padroes(caminho, stem):
    try:
        texto = open(caminho, encoding="utf-8").read()
    except OSError as exc:
        achados.append("9a: %s ilegível: %s" % (stem, exc.__class__.__name__))
        return [stem + ".md"]
    m = re.search(r"Nome do arquivo da inst[âa]ncia:\s*\**`([^`]+)`", texto)
    if m is not None:
        return [generaliza(m.group(1))]
    return [stem + ".md", stem + "-*.md"]


if not os.path.isdir(TEMPLATES):
    achados.append("9a: framework/templates/ ausente (fail-closed)")
    templates = []
else:
    templates = [n for n in sorted(os.listdir(TEMPLATES)) if n.endswith(".md")]
if not templates:
    achados.append("9a: nenhum template em framework/templates/: ausência de artefato não "
                   "é paridade satisfeita")

# ---- exemplares em disco, por nome de arquivo
exemplares = {}
if not os.path.isdir(EXEMPLOS):
    achados.append("9a: framework/examples/ ausente: a terceira peça da regra de ouro não "
                   "existe, e ausência de medição não é aprovação")
else:
    for atual, dirs, nomes in os.walk(EXEMPLOS):
        dirs[:] = sorted(dirs)
        for arq in sorted(nomes):
            exemplares.setdefault(arq, []).append(
                os.path.relpath(os.path.join(atual, arq), root))

# ---- texto de todas as skills, para a citação
skills_texto = {}
if not os.path.isdir(SKILLS):
    achados.append("9b: framework/skills/ ausente (fail-closed)")
else:
    for arq in sorted(os.listdir(SKILLS)):
        if arq.endswith(".md"):
            try:
                skills_texto[arq] = open(os.path.join(SKILLS, arq), encoding="utf-8").read()
            except OSError as exc:
                achados.append("9b: framework/skills/%s ilegível: %s"
                               % (arq, exc.__class__.__name__))

pares = []
for nome in templates:
    stem = nome[: -len(".md")]
    ps = padroes(os.path.join(TEMPLATES, nome), stem)

    # 9a — exemplar correspondente
    encontrados = []
    for p in ps:
        for arq in sorted(exemplares):
            if fnmatch.fnmatch(arq, p):
                encontrados.extend(exemplares[arq])
    if not encontrados:
        achados.append(
            "9a: o template framework/templates/%s NÃO tem exemplar correspondente em "
            "framework/examples/ (procurei por %s). Template órfão ensina a forma sem "
            "ensinar o preenchimento, e a terceira peça da regra de ouro fica faltando"
            % (nome, " ou ".join(ps)))

    # 9b — citado por ao menos uma skill, pelo caminho de RUNTIME
    citado = [s for s, txt in skills_texto.items() if (".ai/templates/" + nome) in txt]
    if not citado and skills_texto:
        achados.append(
            "9b: o template framework/templates/%s NÃO é citado por nenhuma skill de "
            "framework/skills/ (procurei o caminho de runtime '.ai/templates/%s'). "
            "Template que nenhum procedimento abre não é alcançável por intenção nenhuma: "
            "o framework sabe validá-lo e não sabe pedi-lo" % (nome, nome))
    if encontrados and citado:
        pares.append((nome, sorted(set(encontrados))[0], len(citado)))

for a in achados:
    print("  check 9: " + a)
if achados:
    raise SystemExit(1)
print("  check 9: %d templates, cada um com exemplar em framework/examples/ E citado por "
      ">=1 skill" % len(pares))
print("  check 9: derivação do exemplar NÃO é aferida (limite declarado no cabeçalho do "
      "check)")
PYC9
then echo "check 9 — PASS"; else echo "check 9 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 10
if quer 10; then
# NENHUM CAMINHO DE SOURCE EM ARTEFATO DE PAYLOAD.
#
# O conteúdo do payload referencia caminhos de RUNTIME (`.ai/...`), que é a forma instalada
# no filho. Quem lê aquele texto é um agente rodando no repositório filho, onde
# `framework/` NÃO EXISTE — e uma referência para lá é um ponteiro para lugar nenhum,
# exatamente a classe de defeito que o CONVENÇÕES chama de "referência interna para um
# arquivo que nunca existiu".
#
# ESTA É A REGRA CRÍTICA DE CAMINHOS, E ATÉ A v1.0.0 ELA DEPENDIA DE DISCIPLINA.
# Medido no momento em que o check nasceu: 39 ocorrências, em sete arquivos do payload —
# rules.yaml, check-artifacts.py, metrics/verify.sh, metrics/collect.sh, lint/validate.sh e
# duas skills. Disciplina não é executor.
#
# A EXCEÇÃO É DERIVADA, NUNCA ESCRITA À MÃO: referência a um caminho que NÃO é instalado
# (FRAMEWORK_EXCLUDES do install.sh) é legítima — reescrevê-la para `.ai/...` seria uma
# mentira, porque o arquivo não existe no filho. A lista vem do install.sh.
#
# LIMITE DECLARADO: o check é TEXTUAL e casa o prefixo literal `framework/`. Uma referência
# escrita sem o prefixo ("o registry, em agent/registry.md") está fora do alcance dele.
#
# FRONTEIRA ESQUERDA, e ela nasceu de um falso-positivo MEDIDO: sem fronteira, o padrão
# casava `framework/` no MEIO de outro nome, e o caminho da instalação GLOBAL
# (`~/.ai-sldc-framework/init-project.sh`) era acusado de ser caminho de source. Reescrevê-lo
# para `.ai/init-project.sh` seria trocar um comando CORRETO por um comando errado, para
# satisfazer o medidor — a saída que o check 4 da v0.2.1 já ensinou a não tomar: era defeito
# da FORMA DE MEDIR, não do repositório. O padrão agora exige que o prefixo comece em
# fronteira: `./framework/x`, `$ROOT/framework/x` e o literal `framework/` seguem casando;
# `<qualquer-coisa>-framework/x` e `<qualquer-coisa>.framework/x` não. Caso falsificante e
# caso legítimo no passo 4c de checks/selftest-source.sh.
if python3 - "$ROOT" <<'PYC10'
import os
import re
import sys

root = sys.argv[1]
PAYLOAD = os.path.join(root, "framework")
INSTALL = os.path.join(root, "install.sh")
RE_CAMINHO = re.compile(r"(?<![A-Za-z0-9_.-])framework/[A-Za-z0-9_./-]*")
achados = []

# ---- exclusões, DERIVADAS do install.sh
exclusoes = []
try:
    fonte = open(INSTALL, encoding="utf-8").read()
except OSError as exc:
    achados.append("10: install.sh ilegível (%s): a lista de exclusões não tem de onde ser "
                   "derivada, e lista escrita à mão aqui é a próxima a driftar"
                   % exc.__class__.__name__)
else:
    m = re.search(r'^FRAMEWORK_EXCLUDES="\n(.*?)^"\s*$', fonte, re.M | re.S)
    if m is None:
        achados.append("10: não encontrei FRAMEWORK_EXCLUDES em install.sh (fail-closed)")
    else:
        exclusoes = [l.strip() for l in m.group(1).splitlines() if l.strip()]

if not exclusoes and not achados:
    achados.append("10: FRAMEWORK_EXCLUDES vazia: sem exclusão nenhuma, este check não "
                   "sabe distinguir referência legítima de drift")

excluidos_abs = set(os.path.join(root, e) for e in exclusoes)


def eh_excluido(rel):
    """O ARQUIVO que estou lendo não é instalado no filho?"""
    abs_p = os.path.join(root, rel)
    for e in excluidos_abs:
        if abs_p == e or abs_p.startswith(e + os.sep):
            return True
    return False


ocorrencias = 0
arquivos = 0
if not os.path.isdir(PAYLOAD):
    achados.append("10: framework/ ausente (fail-closed)")
for atual, dirs, nomes in os.walk(PAYLOAD):
    dirs[:] = sorted(dirs)
    for nome in sorted(nomes):
        abs_p = os.path.join(atual, nome)
        rel = os.path.relpath(abs_p, root).replace(os.sep, "/")
        if eh_excluido(rel):
            continue
        try:
            texto = open(abs_p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            # Arquivo que não decodifica como UTF-8 é achado do check 7b, que varre o
            # repositório inteiro e reporta "não é UTF-8 válido" por caminho. Aqui ele é
            # pulado sem virar aprovação silenciosa: o contador de arquivos não o conta, e
            # a linha final diz quantos foram efetivamente varridos.
            continue
        arquivos += 1
        for n, linha in enumerate(texto.splitlines(), 1):
            for achado in RE_CAMINHO.findall(linha):
                # Referência a caminho NÃO instalado é legítima.
                if any(achado.startswith(e) for e in exclusoes):
                    continue
                ocorrencias += 1
                achados.append(
                    "10: %s:%d referencia o caminho de SOURCE %r. No repositório filho esse "
                    "caminho não existe: a forma instalada é %r"
                    % (rel, n, achado, ".ai/" + achado[len("framework/"):]))

for a in achados:
    print("  check 10: " + a)
if achados:
    raise SystemExit(1)
print("  check 10: %d arquivos do payload varridos, 0 caminho de source em texto voltado "
      "ao runtime" % arquivos)
print("  check 10: exclusões legítimas derivadas do install.sh: %s"
      % ", ".join(exclusoes))
PYC10
then echo "check 10 — PASS"; else echo "check 10 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 11
if quer 11; then
# HONESTIDADE DE IDIOMA. Todo texto em PT-BR; todo IDENTIFICADOR em inglês, ASCII, sem
# acento (CONVENÇÕES §2).
#
# O defeito que isto existe para não ter: no framework de origem os dois idiomas se
# misturavam nos identificadores, e a mistura produziu pelo menos uma referência interna
# para um arquivo que nunca existiu — sobrevivendo a vários releases porque nada checava
# links. Acento é o caso pior: ele atravessa normalização de Unicode, sistema de arquivos e
# codificação de terminal, e dois identificadores "iguais" deixam de casar.
#
# O QUE É AFERIDO
#   11a  nome de arquivo e de diretório, em TODO o repositório: ASCII puro.
#   11b  id de regra do catálogo: ASCII puro, e sem palavra de uma blocklist de PT.
#   11c  chave do esqueleto JSON do estado da entrega: ASCII puro.
#   11d  valor dos enums declarados NO ESQUELETO JSON do estado: ASCII puro.
#
# LIMITES DECLARADOS, e são dois — medidos, não presumidos:
#
#   (1) AS CHAVES DO PRÓPRIO CATÁLOGO ESTÃO EM PT, e NÃO são aferidas: `regras`,
#       `executado_por`, `classe`, `classe_isencao`, `vigencia_erro`, `_formato`,
#       `_semantica`. O mesmo vale para os nomes internos de função e variável dos
#       executores em Python e bash (`achado`, `caminhar`, `regra_*`, `falha`). Nenhum
#       deles cruza contrato para o repositório filho: são vocabulário interno do catálogo e
#       dos motores, e renomeá-los é quebra para todo leitor do catálogo — com bump MAIOR e
#       decision-log. Está no backlog com gatilho em EVOLUTION.md.
#
#   (2) OS ENUMS DE PROPRIEDADE DE TEMPLATE MARKDOWN SÃO PROSA PT-BR, ACENTUADA, e também
#       não são aferidos: compatibilidade de contrato (`aditiva | compatível | breaking`),
#       veredito da revisão de risco, risco da classificação (`baixo | médio | alto`) e
#       classificação de retenção (`permanente | arquivo morto | transitório`). Eles são
#       escritos À MÃO por humano dentro de um artefato em PT-BR, e o motor já aceita a
#       forma sem acento justamente porque quem preenche escreve das duas maneiras. Tratá-los
#       como identificador os tornaria ilegíveis no artefato que os carrega.
#
# O que o check cobre, então, é a superfície LIDA POR MÁQUINA: nome de arquivo, id de regra
# e o schema do estado. O resto está declarado acima em vez de fingido como cobertura.
if python3 - "$ROOT" <<'PYC11'
import importlib.util
import json
import os
import re
import sys

root = sys.argv[1]
CATALOGO = os.path.join(root, "framework", "lint", "rules.yaml")
TEMPLATE = os.path.join(root, "framework", "templates", "delivery-state.md")
achados = []

# Blocklist FECHADA de palavras de língua portuguesa em identificador. É a mesma técnica
# (e o mesmo limite) da detecção de prosa em comando de verificação: distinguir idioma não é
# decidível, então a lista é declarada e o limite é dito. Falso-negativo é possível;
# falso-positivo não, porque toda palavra da lista é inequivocamente PT.
PT = (
    "achado", "alternativa", "ancora", "aprovacao", "arquivo", "aviso", "cadeia", "camada",
    "caminho", "campo", "citacao", "classe", "comando", "contexto", "contrato", "debito",
    "decisao", "entrega", "erro", "espera", "estado", "evidencia", "fase", "isencao",
    "motivo", "nivel", "padrao", "prazo", "premissa", "regra", "resumo", "revisao", "risco",
    "sala", "tarefa", "teto", "verificacao", "vigencia",
)


def nao_ascii(s):
    return [c for c in s if ord(c) > 127]


# ---------------------------------------------------------------- 11a nomes de arquivo
nomes = 0
for atual, dirs, arquivos in os.walk(root):
    dirs[:] = sorted(d for d in dirs if d != ".git")
    for nome in sorted(dirs) + sorted(arquivos):
        nomes += 1
        ruins = nao_ascii(nome)
        if ruins:
            rel = os.path.relpath(os.path.join(atual, nome), root)
            achados.append("11a: %s tem caractere não-ASCII no nome (%s): nome de arquivo é "
                           "identificador, e acento nele atravessa normalização de Unicode, "
                           "sistema de arquivos e codificação de terminal"
                           % (rel, ", ".join(repr(c) for c in ruins)))

# ---------------------------------------------------------------- 11b ids de regra
# O catálogo é lido pelo leitor ÚNICO (checks/catalog-reader.py), nunca com json.load
# puro: ver a docstring dele para o motivo. FAIL-CLOSED na ausência do leitor — não há
# fallback, porque cair para o leitor fraco em silêncio é a isenção que ele fecha.
ids = []
catalogo = None
_lp = os.path.join(root, "checks", "catalog-reader.py")
if not os.path.isfile(_lp):
    achados.append("11b: checks/catalog-reader.py ausente: o catálogo não pode ser lido "
                   "com a trava de chave duplicada, e não há fallback (fail-closed)")
else:
    sys.dont_write_bytecode = True
    try:
        _spec = importlib.util.spec_from_file_location("aisldc_catalog_reader", _lp)
        _leitor = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_leitor)
    except Exception as exc:
        achados.append("11b: checks/catalog-reader.py não pôde ser importado: %s: %s"
                       % (exc.__class__.__name__, exc))
    else:
        catalogo, _problemas = _leitor.ler_catalogo(
            CATALOGO, os.path.relpath(CATALOGO, root))
        for _p in _problemas:
            achados.append("11b: " + _p)
if isinstance(catalogo, dict) and isinstance(catalogo.get("regras"), list):
    for r in catalogo["regras"]:
        if not isinstance(r, dict):
            continue
        rid = r.get("id")
        if not isinstance(rid, str):
            achados.append("11b: regra com id que não é string: %r" % (rid,))
            continue
        ids.append(rid)
        ruins = nao_ascii(rid)
        if ruins:
            achados.append("11b: o id de regra %r tem caractere não-ASCII (%s)"
                           % (rid, ", ".join(repr(c) for c in ruins)))
        tokens = set(re.split(r"[-_]", rid.lower()))
        for palavra in sorted(tokens & set(PT)):
            achados.append("11b: o id de regra %r contém a palavra em português %r. Id de "
                           "regra é identificador: inglês, ASCII, sem acento"
                           % (rid, palavra))
elif catalogo is not None:
    achados.append("11b: %s sem a lista 'regras' (fail-closed)"
                   % os.path.relpath(CATALOGO, root))
if not ids and catalogo is not None:
    achados.append("11b: nenhum id de regra lido: ausência de identificador não é "
                   "honestidade de idioma satisfeita")

# ------------------------------------------- 11c/11d esqueleto JSON do estado da entrega
def chaves_e_valores(o, chaves, valores):
    if isinstance(o, dict):
        for k, v in o.items():
            chaves.append(k)
            chaves_e_valores(v, chaves, valores)
    elif isinstance(o, list):
        for v in o:
            chaves_e_valores(v, chaves, valores)
    elif isinstance(o, str):
        valores.append(o)


chaves, valores = [], []
try:
    texto = open(TEMPLATE, encoding="utf-8").read()
except OSError as exc:
    achados.append("11c: %s ilegível: %s"
                   % (os.path.relpath(TEMPLATE, root), exc.__class__.__name__))
else:
    m = re.search(r"^```json\s*$(.*?)^```\s*$", texto, re.M | re.S)
    if m is None:
        achados.append("11c: não encontrei o esqueleto ```json em %s (fail-closed)"
                       % os.path.relpath(TEMPLATE, root))
    else:
        try:
            esqueleto = json.loads(m.group(1))
        except ValueError as exc:
            achados.append("11c: o esqueleto de %s não é JSON válido: %s"
                           % (os.path.relpath(TEMPLATE, root), exc))
        else:
            chaves_e_valores(esqueleto, chaves, valores)

for k in sorted(set(chaves)):
    ruins = nao_ascii(k)
    if ruins:
        achados.append("11c: a chave %r do esqueleto do estado tem caractere não-ASCII "
                       "(%s). Chave de JSON é identificador"
                       % (k, ", ".join(repr(c) for c in ruins)))

# 11d — só os valores que DECLARAM ENUM, reconhecidos pela barra do esqueleto ("a|b|c").
# Valor de placeholder em prosa ("<título>") NÃO é enum e está fora: ele é texto para quem
# preenche, em PT-BR como todo o resto do artefato.
enums = 0
for v in sorted(set(valores)):
    if "|" not in v or v.startswith("<"):
        continue
    enums += 1
    for valor in v.split("|"):
        valor = valor.strip()
        ruins = nao_ascii(valor)
        if ruins:
            achados.append("11d: o valor de enum %r (do esqueleto do estado) tem caractere "
                           "não-ASCII (%s). Valor de enum é identificador"
                           % (valor, ", ".join(repr(c) for c in ruins)))

if not chaves and not achados:
    achados.append("11c: nenhuma chave lida do esqueleto do estado (fail-closed)")

for a in achados:
    print("  check 11: " + a)
if achados:
    raise SystemExit(1)
print("  check 11: %d nomes de arquivo e diretório, todos ASCII" % nomes)
print("  check 11: %d ids de regra, todos ASCII e sem palavra da blocklist de PT" % len(ids))
print("  check 11: %d chaves e %d declarações de enum do esqueleto do estado, todas ASCII"
      % (len(set(chaves)), enums))
print("  check 11: chaves do catálogo, internos dos executores e enums de template "
      "markdown NÃO são aferidos (dois limites declarados no cabeçalho do check)")
PYC11
then echo "check 11 — PASS"; else echo "check 11 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 12
if quer 12; then
# NÚCLEO AUTOSSUFICIENTE (DEC-012, parte 1). O bloco gerido dos dois stubs
# (stubs/AGENTS.stub.md, por repositório, e stubs/AGENTS.global.stub.md, global) é a única
# parte do framework carregada sempre. Quatro asserções, sobre os dois stubs:
#
#   a. TETO: no máximo NUCLEO_TETO_PALAVRAS palavras entre os marcadores (exclusive), contadas
#      como `wc -w` conta: sequências separadas por espaço em branco. Núcleo que cresce sem
#      teto volta a ser o carregamento por reflexo que a DEC-012 tirou.
#   b. TABELA DE NÍVEIS: as linhas da tabela de níveis do núcleo são IGUAIS às de
#      framework/agent/level-policy.md, que é a dona. A cópia existe para o Level 1 e 2 não
#      lerem a política inteira; cópia sem confronto drifta.
#   c. PONTEIROS: todo caminho `agent/…`, `skills/…`, `templates/…` ou `commands/…` citado no
#      núcleo existe em framework/. Linha de intenção que aponta para lugar nenhum é rota
#      quebrada que só aparece no repositório filho.
#   e. PONTEIRO DE SEÇÃO (DEC-013, S5): todo `arquivo#Título` citado no núcleo nomeia um
#      cabeçalho que existe em framework/<arquivo>, pela mesma comparação do check 14 (sem
#      crases, sem a marca `(OBRIGATÓRIA…)`/`(OPCIONAL…)`, título inteiro). A carga completa
#      passa a ser por seção, e seção renomeada vira rota quebrada que só aparece no filho.
#      Título com `<` é molde ("Intenção: <intenção>") e não é aferido.
#   d. PARIDADE DE MODO: as seções de níveis, de intenções e de carga completa são idênticas
#      nos dois stubs. Os dois modos de instalação governam igual; o que varia é o
#      cabeçalho e a raiz dos caminhos, declarada uma vez fora dessas seções.
#
# LIMITE DECLARADO: o check afere o stub, não o arquivo instalado. Que o instalador copia o
# bloco sem alterar é asserção de checks/install-fixture.sh (por repositório); a troca do
# token da raiz no modo global troca uma palavra por uma palavra e não muda a contagem.
if python3 - "$ROOT" <<'PYC12'
import os
import re
import sys

root = sys.argv[1]
NUCLEO_TETO_PALAVRAS = 1500
START = "<!-- aisldc" ":managed:start -->"
END = "<!-- aisldc" ":managed:end -->"
STUBS = ("stubs/AGENTS.stub.md", "stubs/AGENTS.global.stub.md")
LEVEL_POLICY = "framework/agent/level-policy.md"
CABECALHO_TABELA = "| Level | Quando | Orçamento de diff por task |"
SECOES_PARIDADE = ("## Níveis e orçamento de diff", "## Intenção → arquivo a carregar",
                   "## Carga completa: quando ler o roteador e as políticas")
RE_PONTEIRO = re.compile(r"`((?:agent|skills|templates|commands)/[A-Za-z0-9_.-]+\.md)`")
RE_PONTEIRO_SECAO = re.compile(
    r"`((?:agent|skills|templates|commands)/[A-Za-z0-9_.-]+\.md)#([^`\n]+)`")
RE_CAB = re.compile(r"^#{1,6} +(.*?)\s*$")
RE_MARCA = re.compile(r"\s*\((?:OBRIGATÓRIA|OPCIONAL)[^)]*\)$")
achados = []
CABECALHOS = {}


def cabecalhos(rel):
    """Títulos de cabeçalho de framework/<rel>, fora de cerca, sem crases e sem a marca."""
    if rel not in CABECALHOS:
        try:
            linhas = open(os.path.join(root, "framework", rel),
                          encoding="utf-8").read().splitlines()
        except (OSError, UnicodeDecodeError):
            CABECALHOS[rel] = None
            return None
        vistos, cerca = set(), False
        for l in linhas:
            if l.startswith("```"):
                cerca = not cerca
                continue
            m = None if cerca else RE_CAB.match(l)
            if m:
                titulo = m.group(1).replace("`", "").strip()
                vistos.add(titulo)
                vistos.add(RE_MARCA.sub("", titulo))
        CABECALHOS[rel] = vistos
    return CABECALHOS[rel]


def ler(rel):
    try:
        return open(os.path.join(root, rel), encoding="utf-8").read()
    except (OSError, UnicodeDecodeError) as exc:
        achados.append("12: %s ilegível (%s), fail-closed" % (rel, exc.__class__.__name__))
        return None


def tabela(texto):
    """Linhas da tabela que começa no cabeçalho de níveis, até a primeira não-tabela."""
    linhas = texto.splitlines()
    for i, l in enumerate(linhas):
        if l.strip() == CABECALHO_TABELA:
            fim = i
            while fim < len(linhas) and linhas[fim].startswith("|"):
                fim += 1
            return [x.rstrip() for x in linhas[i:fim]]
    return None


def secao(bloco, titulo):
    linhas = bloco.splitlines()
    for i, l in enumerate(linhas):
        if l.rstrip() == titulo:
            fim = i + 1
            while fim < len(linhas) and not linhas[fim].startswith("## "):
                fim += 1
            return "\n".join(x.rstrip() for x in linhas[i:fim]).strip()
    return None


dona = ler(LEVEL_POLICY)
tabela_dona = tabela(dona) if dona is not None else None
if dona is not None and tabela_dona is None:
    achados.append("12: %s sem a tabela de níveis (%r), fail-closed"
                   % (LEVEL_POLICY, CABECALHO_TABELA))

blocos = {}
for rel in STUBS:
    texto = ler(rel)
    if texto is None:
        continue
    s_i, e_i = texto.find(START), texto.find(END)
    if s_i == -1 or e_i == -1 or e_i < s_i:
        achados.append("12: %s sem bloco gerido íntegro (marcadores ausentes ou fora de "
                       "ordem)" % rel)
        continue
    bloco = texto[s_i + len(START):e_i]
    blocos[rel] = bloco

    palavras = len(bloco.split())
    if palavras > NUCLEO_TETO_PALAVRAS:
        achados.append("12: %s: núcleo com %d palavras, acima do teto de %d palavras. O "
                       "conserto é mover regra para o arquivo que a intenção carrega, "
                       "nunca subir o teto" % (rel, palavras, NUCLEO_TETO_PALAVRAS))
    print("  check 12: %s: núcleo com %d palavras (teto %d)"
          % (rel, palavras, NUCLEO_TETO_PALAVRAS))

    copia = tabela(bloco)
    if copia is None:
        achados.append("12: %s: núcleo sem a tabela de níveis (%r)" % (rel, CABECALHO_TABELA))
    elif tabela_dona is not None and copia != tabela_dona:
        achados.append("12: %s: tabela de níveis diverge de %s, que é a dona dela"
                       % (rel, LEVEL_POLICY))

    ponteiros = sorted(set(RE_PONTEIRO.findall(bloco)))
    if not ponteiros:
        achados.append("12: %s: núcleo sem nenhum caminho de arquivo a carregar" % rel)
    for ptr in ponteiros:
        if not os.path.isfile(os.path.join(root, "framework", ptr)):
            achados.append("12: %s: núcleo aponta para arquivo inexistente: %s" % (rel, ptr))

    for arq, titulo in sorted(set(RE_PONTEIRO_SECAO.findall(bloco))):
        titulo = titulo.replace("`", "").strip()
        if "<" in titulo:
            continue
        vistos = cabecalhos(arq)
        if vistos is None:
            achados.append("12: %s: núcleo aponta seção em arquivo inexistente: %s#%s"
                           % (rel, arq, titulo))
        elif titulo not in vistos:
            achados.append("12: %s: núcleo aponta seção que não existe: %s#%s — o "
                           "cabeçalho foi renomeado, ou o ponteiro está errado"
                           % (rel, arq, titulo))

for titulo in SECOES_PARIDADE:
    vistos = {}
    for rel, bloco in blocos.items():
        corpo = secao(bloco, titulo)
        if corpo is None:
            achados.append("12: %s: núcleo sem a seção %r" % (rel, titulo))
        else:
            vistos[rel] = corpo
    if len(vistos) == len(STUBS) and len(set(vistos.values())) != 1:
        achados.append("12: a seção %r difere entre os dois modos de instalação (%s)"
                       % (titulo, " x ".join(STUBS)))

for a in achados:
    print("  check 12: " + a)
if achados:
    raise SystemExit(1)
print("  check 12: tabela de níveis igual à de %s, ponteiros de arquivo e de seção existentes e %d seções iguais "
      "nos dois modos" % (LEVEL_POLICY, len(SECOES_PARIDADE)))
PYC12
then echo "check 12 — PASS"; else echo "check 12 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 13
if quer 13; then
# O RUNTIME NÃO CONTA A PRÓPRIA HISTÓRIA (DEC-012, parte 2). Nenhuma citação de versão
# semântica (`vX.Y.Z`) em framework/agent/ e framework/skills/. Esses arquivos são instrução
# para o agente no repositório filho; o que uma versão mudou é do CHANGELOG.md, das DEC-* e
# do EVOLUTION.md. Versão citada no runtime envelhece sem nada acusar e ensina o agente a
# raciocinar sobre o passado do framework em vez de seguir a regra vigente.
#
# Sem lista de exceção, por decisão registrada na DEC-012: um exemplo que precise de número
# de versão é reescrito sem ele.
#
# LIMITE DECLARADO: o check casa só a forma `v<n>.<n>.<n>`. Frase de histórico sem número
# ("desde a consolidação", "na linhagem de origem") está fora do alcance dele, e templates/,
# commands/ e docs/ estão fora do alvo.
if python3 - "$ROOT" <<'PYC13'
import os
import re
import sys

root = sys.argv[1]
ALVOS = ("framework/agent", "framework/skills")
RE_VERSAO = re.compile(r"(?<![A-Za-z0-9_.-])v[0-9]+\.[0-9]+\.[0-9]+")
achados = []
arquivos = 0

for alvo in ALVOS:
    base = os.path.join(root, alvo)
    if not os.path.isdir(base):
        achados.append("13: %s ausente (fail-closed)" % alvo)
        continue
    for atual, dirs, nomes in os.walk(base):
        dirs[:] = sorted(dirs)
        for nome in sorted(nomes):
            abs_p = os.path.join(atual, nome)
            rel = os.path.relpath(abs_p, root).replace(os.sep, "/")
            try:
                texto = open(abs_p, encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                # Não-UTF-8 é achado do check 7b; aqui não conta como varrido.
                continue
            arquivos += 1
            for n, linha in enumerate(texto.splitlines(), 1):
                for v in RE_VERSAO.findall(linha):
                    achados.append("13: %s:%d cita a versão %r. Histórico de versão é do "
                                   "CHANGELOG.md, das DEC-* e do EVOLUTION.md, não do "
                                   "runtime" % (rel, n, v))

if arquivos == 0 and not achados:
    achados.append("13: nenhum arquivo varrido em %s (fail-closed)" % " e ".join(ALVOS))
for a in achados:
    print("  check 13: " + a)
if achados:
    raise SystemExit(1)
print("  check 13: %d arquivos de %s varridos, nenhuma citação de versão"
      % (arquivos, " e ".join(ALVOS)))
PYC13
then echo "check 13 — PASS"; else echo "check 13 — FAIL"; FAIL=1; fi

fi
# =============================================================== check 14
if quer 14; then
# PONTEIRO DE SEÇÃO RESOLVE (DEC-013, S3). Todo ponteiro na forma `arquivo#Título`, entre
# crases ou aspas duplas, em qualquer .md de framework/, nomeia um cabeçalho que existe no
# arquivo apontado. A carga por seção troca "leia o arquivo" por "leia esta seção", e a
# segunda forma quebra em silêncio quando um cabeçalho é renomeado.
#
# Caminho: `.ai/<dir>/x.md` ou `<dir>/x.md`, com <dir> em agent, skills, templates ou
# commands, resolvido em framework/<dir>/x.md. Título: comparado com o texto do cabeçalho
# (`#` a `######`, fora de cerca ```), sem as crases e sem espaço final, em qualquer nível.
# A marca final `(OBRIGATÓRIA…)` ou `(OPCIONAL…)` dos cabeçalhos de template não faz parte do
# título: `planning.md#Riscos da entrega` nomeia `## Riscos da entrega (OPCIONAL — …)`. O
# resto do título tem de ser igual, não só começar igual.
#
# LIMITE DECLARADO: título com `<` é molde ("Gate <N>") e não é aferido. O check afere que a
# seção EXISTE, não que é a seção certa para a etapa; isso é dos cenários de harness/. Os
# stubs do núcleo ficam com o check 12.
if python3 - "$ROOT" <<'PYC14'
import os
import re
import sys

root = sys.argv[1]
ALVO = "framework"
RE_PTR = re.compile(r'([`"])((?:\.ai/)?(?:agent|skills|templates|commands)/[A-Za-z0-9_.-]+\.md)'
                    r'#([^`"\n]+)\1')
RE_CAB = re.compile(r"^#{1,6} +(.*?)\s*$")
RE_MARCA = re.compile(r"\s*\((?:OBRIGATÓRIA|OPCIONAL)[^)]*\)$")
achados = []
ponteiros = 0
cache = {}


def norm(t):
    return t.replace("`", "").strip()


def cabecalhos(rel):
    if rel not in cache:
        try:
            linhas = open(os.path.join(root, rel), encoding="utf-8").read().splitlines()
        except (OSError, UnicodeDecodeError):
            cache[rel] = None
            return None
        vistos, cerca = set(), False
        for l in linhas:
            if l.startswith("```"):
                cerca = not cerca
                continue
            m = None if cerca else RE_CAB.match(l)
            if m:
                t = norm(m.group(1))
                vistos.add(t)
                vistos.add(RE_MARCA.sub("", t))
        cache[rel] = vistos
    return cache[rel]


base = os.path.join(root, ALVO)
if not os.path.isdir(base):
    achados.append("14: %s ausente (fail-closed)" % ALVO)
for atual, dirs, nomes in os.walk(base):
    dirs[:] = sorted(dirs)
    for nome in sorted(nomes):
        if not nome.endswith(".md"):
            continue
        abs_p = os.path.join(atual, nome)
        origem = os.path.relpath(abs_p, root).replace(os.sep, "/")
        try:
            texto = open(abs_p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        for n, linha in enumerate(texto.splitlines(), 1):
            for _, caminho, titulo in RE_PTR.findall(linha):
                if "<" in titulo:
                    continue
                ponteiros += 1
                alvo = "framework/" + (caminho[4:] if caminho.startswith(".ai/") else caminho)
                vistos = cabecalhos(alvo)
                if vistos is None:
                    achados.append("14: %s:%d aponta para arquivo inexistente ou ilegível: "
                                   "%s" % (origem, n, caminho))
                elif norm(titulo) not in vistos:
                    achados.append("14: %s:%d aponta para seção inexistente: %s#%s"
                                   % (origem, n, caminho, titulo))

if ponteiros == 0 and not achados:
    achados.append("14: nenhum ponteiro de seção em %s/ (fail-closed: o leitor quebrou ou "
                   "a carga por seção sumiu)" % ALVO)
for a in achados:
    print("  check 14: " + a)
if achados:
    raise SystemExit(1)
print("  check 14: %d ponteiros de seção em %s/, todos resolvem para cabeçalho existente"
      % (ponteiros, ALVO))
PYC14
then echo "check 14 — PASS"; else echo "check 14 — FAIL"; FAIL=1; fi

fi

# =============================================================== veredito
if [ "$FAIL" -eq 0 ]; then
  echo "validate-source.sh: PASS${ONLY:+ (só os checks $ONLY)}"
  exit 0
fi
echo "validate-source.sh: FAIL"
exit 1
