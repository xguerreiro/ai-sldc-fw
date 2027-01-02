#!/usr/bin/env bash
# AI SLDC Framework — teste do gerador de esqueleto de entrega (DEC-017).
#
# Uso: checks/new-delivery-selftest.sh [--root <caminho>]
#
# O resultado é o exit code: 0 se todo caso deu o resultado esperado, 1 caso contrário.
#
# O QUE TESTA
# framework/bin/new-delivery.py tira do modelo o que é mecânico numa entrega nova: os tipos
# do estado, a cadeia de transições, quais seções do template existem e as linhas fixas.
# Este teste roda o gerador contra raízes temporárias FORA do repositório e confere o que
# ele grava com o próprio motor de lint e o verify.sh do repositório — nenhuma segunda
# implementação de regra mora aqui. Nenhum modelo roda.
#
# Casos:
#   L2               intake.md + estado; level 2 inteiro; status CLASSIFIED; só as seções do
#                    intake menos a Verificação (escrita quando a task é verificada)
#   L3, L4, L5       planning.md + estado; status PLANNING; cadeia NEW -> DISCOVERY ->
#                    CLASSIFIED -> PLANNING; seções do nível e nada acima dele
#   --contract       bloco de contrato (de Superfície afetada a Compatibilidade, mais
#                    Decisão necessária e Consumidores externos); has_contract_change true
#   --schema         o bloco de contrato sem Decisão necessária; has_schema_change true
#   --operational    Estado e concorrência no L4; is_operational true; rollback pending
#   --sensitive      risk_review pending no L4
#   --new-dependency, --third-party   as portas em true e a lente (spec_review) pending
#   cru reprova      o esqueleto recém-gerado sai com 1 no lint: placeholder é acusado
#   preenchido passa os mesmos esqueletos, com cada <…> trocado, saem com 0 no lint e no
#                    verify.sh: o que o esqueleto deixa é só conteúdo, não forma
#   id automático    a segunda entrega é FEATURE-002
#   recusas (exit 2, nada gravado): Level 1; id repetido; id já arquivado em _archive/;
#                    id fora do esquema; --root sem .ai/; --contract ou --schema no Level 2;
#                    --operational abaixo do Level 4; template com seção que o gerador não
#                    conhece (fail-closed contra drift do template)
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root) shift; [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
            ROOT="$(cd "$1" && pwd -P)"; shift ;;
    -h|--help) echo "uso: new-delivery-selftest.sh [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

GEN="$ROOT/framework/bin/new-delivery.py"
[ -f "$GEN" ] || { echo "erro: $GEN ausente" >&2; exit 1; }

TMP="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
trap 'rm -rf "$TMP"' EXIT

python3 - "$ROOT" "$TMP" <<'PY'
import io
import json
import os
import re
import shutil
import subprocess
import sys

root, tmp = sys.argv[1], sys.argv[2]
GEN = os.path.join(root, "framework", "bin", "new-delivery.py")
LINT = os.path.join(root, "framework", "lint", "check-artifacts.py")
VERIFY = os.path.join(root, "framework", "metrics", "verify.sh")

casos = 0
falhas = 0


def caso(nome, ok, detalhe=""):
    global casos, falhas
    casos += 1
    if ok:
        print("  ok    %s" % nome)
    else:
        falhas += 1
        print("  FALHA %s%s" % (nome, (": " + detalhe) if detalhe else ""))


def raiz(nome):
    d = os.path.join(tmp, nome)
    os.makedirs(os.path.join(d, ".ai", "deliveries"))
    return d


def gerar(d, *args, gen=GEN):
    p = subprocess.run([sys.executable, gen, "--root", d] + list(args),
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def lint(d):
    p = subprocess.run([sys.executable, LINT, "--root", d, "--severity", "erro"],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def verify(d):
    p = subprocess.run(["bash", VERIFY, "--root", d], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def entrega(d, did="FEATURE-001"):
    base = os.path.join(d, ".ai", "deliveries", did)
    st = json.load(io.open(os.path.join(base, "delivery-state.json"), encoding="utf-8"))
    md = [n for n in os.listdir(base) if n.endswith(".md")]
    texto = io.open(os.path.join(base, md[0]), encoding="utf-8").read() if md else ""
    return base, st, md, texto


def titulos(texto):
    return [l[3:] for l in texto.splitlines() if l.startswith("## ")]


COMUM = ["Nível e risco", "Critérios decisivos", "Gatilhos de escalada avaliados",
         "O que faria o nível subir", "Estrutura e áreas afetadas",
         "Padrões aplicáveis com evidência", "Comandos de build, teste e lint — executados",
         "Riscos", "Desconhecidos", "Premissas"]
SPEC = ["Objetivo e problema", "Requisitos funcionais", "Critérios de aceite",
        "Nunca pode acontecer", "Comportamento externo", "Fora de escopo", "Rastreabilidade",
        "Reclassificação após a spec", "Fatias"]
CONTRATO = ["Superfície afetada", "Antes × Depois", "Consumers encontrados",
            "Compatibilidade"]
L4 = ["Abordagem escolhida", "Alternativas descartadas", "Fluxo", "Observabilidade",
      "Fases", "Checkpoints", "Estratégia de verificação", "Critério de conclusão",
      "PRs planejados e ordem de merge", "Compatibilidade entre PRs", "Riscos da entrega"]


def ordem_template(lista):
    tpl = io.open(os.path.join(root, "framework", "templates", "planning.md"),
                  encoding="utf-8").read()
    ordem = [re.sub(r" \((OBRIGATÓRIA|OPCIONAL)[^)]*\)$", "", l[3:])
             for l in tpl.splitlines() if l.startswith("## ")]
    return [t for t in ordem if t in lista]


# ------------------------------------------------------------------ preenchimento
# Troca cada placeholder por um valor na forma que a regra lê. É o "modelo perfeito": se o
# esqueleto preenchido assim não passa no lint, o defeito é de FORMA do esqueleto.
PREENCHE = [
    (r"^# (Planejamento|Intake) — .*$", r"# \1 — entrega sintética"),
    (r"^- orçamento de diff aplicável: .*$", "- orçamento de diff aplicável: até 10 arquivos"),
    (r"^- (escopo|camadas atravessadas|contrato|schema|segurança / dado sensível|migração"
     r"|assincronia|incerteza): <.*$", r"- \1: uma frase"),
    (r"`<presente \\\| ausente>`", "`ausente`"),
    (r"^- <condição>$", "- consumidor externo da rota"),
    (r"^\| `<caminho/do/arquivo.ext>` \| <uma frase> \| <uma frase> \|$",
     "| `src/app.py` | HTTP | rota nova |"),
    (r"^\| <nome> \| `<caminho:linha>` \| .*$", "| DTO | `src/app.py:1` | `established` | `—` |"),
    (r"^\| `<comando>` \| `<0 \\\| n>` \| .*$", "| `python3 -m unittest` | `0` | ok |"),
    (r"^- <risco> — evidência: .*$", "- regressão — evidência: `tests/test_app.py`"),
    (r"^- <o que não foi possível determinar> — .*$", "- nenhum"),
    (r"^- <premissa> — .*$", "- nenhuma"),
    (r"^- `<caminho ou sistema consumidor>` — .*$", "- nenhum chamador local; procurado em src/"),
    (r"^<o quê e por quê.*$", "Exportar em CSV."),
    (r"^<o que não funciona hoje.*$", "Hoje não há exportação."),
    (r"^- REQ-001: .*$", "- REQ-001: QUANDO o cliente pede, o sistema DEVE devolver o CSV"),
    (r"^- REQ-002: .*\n", ""),
    (r"^- Dado <contexto>$", "- Dado duas linhas"),
    (r"^- Quando <ação>$", "- Quando o cliente pede"),
    (r"^- Então <resultado observável>$", "- Então o CSV tem duas linhas"),
    (r"^\| <o que não pode acontecer> \| .*$",
     "| CSV sem cabeçalho | serializador fixo | `tests/test_app.py::test_export` |"),
    (r"^\| <o que se espera do sistema externo> \| .*$",
     "| csv da stdlib | lido: `src/app.py:1` |"),
    (r"^- <item>$", "- paginação"),
    (r"^\| REQ-001 \| TASK-001 \| <referência ao critério> \|$", "| REQ-001 | TASK-001 | REQ-001 |"),
    (r"^- decisão: .*$", "- decisão: mantém"),
    (r"^- motivo: .*$", "- motivo: nenhum"),
    (r"^\| TASK-001 \| <uma frase> \| (REQ-001|—) \| .*$",
     r"| TASK-001 | exportar | \1 | `src/app.py` | paginação | `python3 -m unittest` | — |"),
    (r"^\| <API REST .*$", "| API REST | GET /export | `src/app.py` |"),
    (r"^\| <nome> \| <forma atual> \| .*$", "| rota | ausente | GET /export | adicionado |"),
    (r"^<comando real, .*$", 'rg -n "export" src'),
    (r"^\| <módulo/serviço/cliente> \| .*$", "| nenhum | `src/app.py:1` | sem chamador | nenhum |"),
    (r"^- Classificação: .*$", "- Classificação: aditiva"),
    (r"^- Se breaking: .*$", "- Se breaking: não quebra, é aditiva"),
    (r"^- Pergunta para o Gate 1: .*$", "- Pergunta para o Gate 1: a rota pode ser pública?"),
    (r"^<como, em até 5 frases.*\n.*\n", "Job chama o dispatcher.\n"),
    (r"^\| <nome> \| <motivo em 1 linha> \|$", "| fila | sem broker |"),
    (r"^<sequência em texto.*$", "job -> dispatcher -> repository; a falha registra tentativa"),
    (r"^- Quem escreve o quê: .*$", "- Quem escreve o quê: o job grava tentativas"),
    (r"^- Garantia de idempotência: .*$", "- Garantia de idempotência: chave por tentativa"),
    (r"^- Comportamento sob execução concorrente: .*$",
     "- Comportamento sob execução concorrente: lock"),
    (r"^- Entidade pode ficar presa .*$",
     "- Entidade pode ficar presa em estado intermediário: não, a tentativa é atômica"),
    (r"^- Como se percebe que funcionou: .*$", "- Como se percebe que funcionou: log"),
    (r"^- Como se percebe que falhou: .*$", "- Como se percebe que falhou: log de erro"),
    (r"^\| <nome> \| <o que passa a funcionar> \| TASK-001 \| .*$",
     "| F1 | reenvio | TASK-001 | nenhuma |"),
    (r"^\| CHK-001 \| <1\\\|2\\\|3\\\|4> \| .*$", "| CHK-001 | 1 | F1 | true |"),
    (r"^- Por task: .*$", "- Por task: `python3 -m unittest`"),
    (r"^- Da entrega inteira: .*$", "- Da entrega inteira: `python3 -m unittest`"),
    (r"^- Baseline capturado em: .*$", "- Baseline capturado em: ver verification_baseline"),
    (r"^- <critério>$", "- testes verdes"),
    (r"^\| PR-001 \| TASK-001 \| <1 frase> \| .*$", "| PR-001 | TASK-001 | uma task | 1 | único |"),
    (r"^- O repositório fica funcional entre os merges: .*$",
     "- O repositório fica funcional entre os merges: sim, é um PR só"),
    (r"^- Feature flag ou caminho desligado: .*$", "- Feature flag ou caminho desligado: nenhum"),
    (r"^\| RISK-001 \| <fase> \| .*$", "| RISK-001 | F1 | baixa | médio | teste |"),
]


def preencher(caminho):
    s = io.open(caminho, encoding="utf-8").read()
    nivel = re.search(r"^- nível: (\d)$", s, re.M).group(1)
    s = re.sub(r"^- nível após a spec: .*$", "- nível após a spec: " + nivel, s, flags=re.M)
    for pat, rep in PREENCHE:
        s = re.sub(pat, rep, s, flags=re.M)
    io.open(caminho, "w", encoding="utf-8").write(s)
    return [l for l in s.splitlines() if re.search(r"<[^>]+>", l) and not l.startswith(">")]


# ------------------------------------------------------------------ casos por nível
MATRIZ = [
    ("L2", ["--level", "2", "--risk", "low"], "intake.md", "CLASSIFIED",
     ["Nível e risco", "Critérios decisivos", "Gatilhos de escalada avaliados",
      "O que faria o nível subir", "Fatias", "Premissas"]),
    ("L3", ["--level", "3", "--risk", "medium"], "planning.md", "PLANNING", COMUM + SPEC),
    ("L3 --contract", ["--level", "3", "--risk", "medium", "--contract"], "planning.md",
     "PLANNING", COMUM + ["Consumidores externos"] + SPEC + CONTRATO + ["Decisão necessária"]),
    ("L3 --schema", ["--level", "3", "--risk", "medium", "--schema"], "planning.md",
     "PLANNING", COMUM + ["Consumidores externos"] + SPEC + CONTRATO),
    ("L4", ["--level", "4", "--risk", "high"], "planning.md", "PLANNING", COMUM + SPEC + L4),
    ("L4 --operational --sensitive",
     ["--level", "4", "--risk", "high", "--operational", "--sensitive"], "planning.md",
     "PLANNING", COMUM + SPEC + L4 + ["Estado e concorrência"]),
    ("L5 --contract --new-dependency --third-party",
     ["--level", "5", "--risk", "critical", "--contract", "--new-dependency",
      "--third-party"], "planning.md", "PLANNING",
     COMUM + ["Consumidores externos"] + SPEC + CONTRATO + ["Decisão necessária"] + L4),
]

CADEIA = {"CLASSIFIED": ["DISCOVERY", "CLASSIFIED"],
          "PLANNING": ["DISCOVERY", "CLASSIFIED", "PLANNING"]}

for i, (nome, args, arquivo, status, secoes_esperadas) in enumerate(MATRIZ, 1):
    d = raiz("n%d" % i)
    rc, out = gerar(d, *args)
    caso("%s: gera (exit 0)" % nome, rc == 0, out[-300:])
    if rc != 0:
        continue
    base, st, md, texto = entrega(d)
    caso("%s: grava %s e delivery-state.json, e só eles" % (nome, arquivo),
         sorted(os.listdir(base)) == sorted([arquivo, "delivery-state.json"]),
         str(os.listdir(base)))
    lv = int(args[1])
    caso("%s: level é inteiro %d" % (nome, lv),
         type(st["level"]) is int and st["level"] == lv, repr(st["level"]))
    caso("%s: status %s e é o 'to' da última transição" % (nome, status),
         st["status"] == status and st["transitions"][-1]["to"] == status)
    caso("%s: cadeia NEW -> ... -> %s" % (nome, status),
         [t["from"] for t in st["transitions"]][0] == "NEW"
         and [t["to"] for t in st["transitions"]] == CADEIA[status])
    etapa = {k: v for k, v in st["planning"].items()
             if k.endswith("_done") or k == "gate1_approved"}
    caso("%s: booleanos de etapa em false, tipados" % nome,
         all(v is False for v in etapa.values()), str(etapa))
    esperado = (ordem_template(secoes_esperadas) if arquivo == "planning.md"
                else secoes_esperadas)
    caso("%s: seções do nível e das condições, na ordem do template" % nome,
         titulos(texto) == esperado,
         "\n      obtido:   %s\n      esperado: %s" % (titulos(texto), esperado))
    caso("%s: nível e risco escritos, sem marca de seção" % nome,
         ("- nível: %d\n" % lv) in texto and ("- risco: %s\n" % args[3]) in texto
         and "(OBRIGATÓRIA" not in texto and "(OPCIONAL" not in texto)
    if arquivo == "planning.md":
        caso("%s: linhas fixas (Reclassificação, molde EARS)" % nome,
             ("- nível na classificação: %d" % lv) in texto
             and "- REQ-001: QUANDO <gatilho>, o sistema DEVE <comportamento>" in texto
             and "> Evento:    QUANDO" in texto and "TASK-<NNN>" not in texto)
    if "Compatibilidade" in secoes_esperadas:
        caso("%s: linha Classificação do contrato" % nome,
             "- Classificação: <aditiva | compatível | breaking>" in texto)
    rc, out = lint(d)
    caso("%s: esqueleto cru REPROVA no lint (placeholder acusado)" % nome,
         rc == 1 and "erro" in out, out[-300:])
    rc, out = verify(d)
    caso("%s: verify.sh aceita a cadeia (exit 0)" % nome, rc == 0, out[-400:])
    restos = preencher(os.path.join(base, arquivo))
    caso("%s: preenchimento não deixa <…>" % nome, not restos, str(restos[:3]))
    rc, out = lint(d)
    caso("%s: esqueleto PREENCHIDO passa no lint (exit 0)" % nome, rc == 0, out[-600:])

# ------------------------------------------------------------------ condições no estado
d = raiz("cond")
gerar(d, "--level", "4", "--risk", "high", "--operational", "--sensitive",
      "--contract", "--schema", "--new-dependency", "--third-party")
_, st, _, _ = entrega(d)
pl, art = st["planning"], st["artifacts"]
caso("condições: portas e is_operational em true",
     all(pl[k] is True for k in ("has_contract_change", "has_schema_change",
                                  "has_new_dependency", "writes_third_party",
                                  "is_operational")), str(pl))
caso("condições: artifacts pelo nível e flags (contract_check, spec_review, rollback, "
     "risk_review pending)",
     all(art[k] == "pending" for k in ("contract_check", "spec_review", "rollback_plan",
                                       "risk_review", "design_doc", "delivery_map",
                                       "pr_strategy")), str(art))
d = raiz("semcond")
gerar(d, "--level", "3", "--risk", "medium")
_, st, _, _ = entrega(d)
caso("sem condição: portas em false e blocos de L4 not_required",
     not any(st["planning"].values())
     and all(st["artifacts"][k] == "not_required"
             for k in ("contract_check", "spec_review", "design_doc", "delivery_map",
                       "pr_strategy", "risk_review", "rollback_plan")),
     str(st["artifacts"]))

# ------------------------------------------------------------------ id
d = raiz("ids")
gerar(d, "--level", "3", "--risk", "low")
rc, out = gerar(d, "--level", "3", "--risk", "low")
caso("id automático: a segunda entrega é FEATURE-002",
     rc == 0 and os.path.isdir(os.path.join(d, ".ai", "deliveries", "FEATURE-002")), out)
antes = sorted(os.listdir(os.path.join(d, ".ai", "deliveries")))
rc, out = gerar(d, "--level", "3", "--risk", "low", "--id", "FEATURE-001")
caso("recusa: id repetido (exit 2, nada gravado)",
     rc == 2 and "já existe" in out
     and sorted(os.listdir(os.path.join(d, ".ai", "deliveries"))) == antes, out)
os.makedirs(os.path.join(d, ".ai", "deliveries", "_archive"))
io.open(os.path.join(d, ".ai", "deliveries", "_archive", "FEATURE-007-audit.json"),
        "w").write("{}")
rc, out = gerar(d, "--level", "3", "--risk", "low", "--id", "FEATURE-007")
caso("recusa: id já arquivado em _archive/", rc == 2 and "_archive" in out, out)
rc, out = gerar(d, "--level", "3", "--risk", "low")
caso("id automático pula o arquivado: FEATURE-008",
     rc == 0 and os.path.isdir(os.path.join(d, ".ai", "deliveries", "FEATURE-008")), out)
rc, out = gerar(d, "--level", "3", "--risk", "low", "--id", "FEAT-1")
caso("recusa: id fora do esquema FEATURE-NNN", rc == 2 and "esquema" in out, out)

# ------------------------------------------------------------------ recusas
def recusa(nome, d, args, trecho):
    antes = sorted(os.listdir(os.path.join(d, ".ai", "deliveries"))) \
        if os.path.isdir(os.path.join(d, ".ai", "deliveries")) else None
    rc, out = gerar(d, *args)
    depois = sorted(os.listdir(os.path.join(d, ".ai", "deliveries"))) \
        if os.path.isdir(os.path.join(d, ".ai", "deliveries")) else None
    caso("recusa: %s (exit 2, nada gravado)" % nome,
         rc == 2 and trecho in out and antes == depois, out)


d = raiz("rec")
recusa("Level 1", d, ["--level", "1", "--risk", "low"], "Level 1 não abre entrega")
recusa("--contract no Level 2", d, ["--level", "2", "--risk", "low", "--contract"],
       "puramente aditivo")
recusa("--schema no Level 2", d, ["--level", "2", "--risk", "low", "--schema"], "Level 2")
recusa("--operational no Level 3", d, ["--level", "3", "--risk", "high", "--operational"],
       "--level 4")
sem = os.path.join(tmp, "sem-ai")
os.makedirs(sem)
rc, out = gerar(sem, "--level", "3", "--risk", "low")
caso("recusa: --root sem .ai/ (exit 2, nada criado)",
     rc == 2 and "não tem .ai/" in out and os.listdir(sem) == [], out)

# ------------------------------------------------------------------ drift do template
copia = os.path.join(tmp, "payload")
shutil.copytree(os.path.join(root, "framework", "bin"), os.path.join(copia, "bin"))
shutil.copytree(os.path.join(root, "framework", "templates"), os.path.join(copia, "templates"))
tpl = os.path.join(copia, "templates", "planning.md")
io.open(tpl, "a", encoding="utf-8").write("\n## Seção nova (OBRIGATÓRIA)\n\n- <x>\n")
d = raiz("drift")
rc, out = gerar(d, "--level", "3", "--risk", "low",
                gen=os.path.join(copia, "bin", "new-delivery.py"))
caso("recusa: template com seção que o gerador não conhece (fail-closed)",
     rc == 2 and "mudou" in out and os.listdir(os.path.join(d, ".ai", "deliveries")) == [],
     out)

print("")
if falhas:
    print("new-delivery-selftest.sh: FAIL (%d de %d caso(s))" % (falhas, casos))
    raise SystemExit(1)
print("new-delivery-selftest.sh: PASS (%d casos)" % casos)
PY
