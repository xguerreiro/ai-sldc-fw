#!/usr/bin/env python3
"""AI SLDC Framework — gerador de esqueleto de entrega.

Uso:
  python3 .ai/bin/new-delivery.py --root <repo> --level <2-5> --risk <low|medium|high|critical>
      [--id FEATURE-NNN] [--title "<título>"]
      [--contract] [--schema] [--operational] [--sensitive]
      [--new-dependency] [--third-party]

Cria `.ai/deliveries/<id>/` com:
  - `delivery-state.json`: tipos certos (`level` inteiro), `status` e `transitions`
    coerentes, `planning{}` com os booleanos de etapa em `false` e as portas de mão única
    pelas condições passadas, e `artifacts{}` com a seleção que o nível e as condições
    decidem;
  - Level 2: `intake.md`; Level 3 em diante: `planning.md`, só com as seções obrigatórias do
    nível e das condições passadas, tiradas de `templates/` pelas marcas `(OBRIGATÓRIA…)` e
    `(OPCIONAL…)` dos cabeçalhos.

O que ele tira do modelo é o MECÂNICO: tipos, transições, quais seções existem, linhas fixas
e moldes. O CONTEÚDO continua placeholder, e o esqueleto recém-gerado NÃO passa no lint
como entrega pronta: o `<…>` que sobra é o que falta preencher, e é acusado.

Level 1 não abre entrega (nenhum artefato durável): o gerador recusa.

Sem dependência instalável: só a biblioteca padrão. Os templates vêm de `../templates/` em
relação a este arquivo, que é o mesmo lugar no payload por repositório (`.ai/bin/` e
`.ai/templates/`), no global e no repositório central.
"""

import argparse
import datetime
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.normpath(os.path.join(AQUI, "..", "templates"))

RISCOS = ("low", "medium", "high", "critical")
RE_ID = re.compile(r"^FEATURE-(?:\d{3}|[1-9]\d{3,})$")
RE_ID_SOLTO = re.compile(r"FEATURE-(\d{3,})")
RE_NNN = re.compile(r"\b(TASK|CHK|PR|RISK|FU|REQ)-<NNN>")
RE_CABECALHO =re.compile(r"^(#{2,3}) (.+?)(?: \((OBRIGATÓRIA|OPCIONAL)([^)]*)\))?\s*$")

# --------------------------------------------------------------------------- seleção
# Uma linha por seção `##` de cada template: a marca que o template deve ter, e o
# predicado que decide se a seção entra no esqueleto. É uma tabela fechada e FAIL-CLOSED:
# seção nova no template que não está aqui, ou marca que mudou, faz o gerador recusar em
# voz alta, em vez de gerar um esqueleto sem ela (o drift seria silencioso).
#
# `c` é o dicionário de condições: level, contract, schema, operational.
SEMPRE = lambda c: True  # noqa: E731
NUNCA = lambda c: False  # noqa: E731
BORDA = lambda c: c["contract"] or c["schema"]  # noqa: E731
L4 = lambda c: c["level"] >= 4  # noqa: E731

PLANNING = [
    ("Nível e risco", "OBRIGATÓRIA", SEMPRE),
    ("Critérios decisivos", "OBRIGATÓRIA", SEMPRE),
    ("Gatilhos de escalada avaliados", "OBRIGATÓRIA", SEMPRE),
    ("O que faria o nível subir", "OBRIGATÓRIA", SEMPRE),
    ("Estrutura e áreas afetadas", "OBRIGATÓRIA", SEMPRE),
    ("Padrões aplicáveis com evidência", "OBRIGATÓRIA", SEMPRE),
    ("Comandos de build, teste e lint — executados", "OBRIGATÓRIA", SEMPRE),
    ("Riscos", "OBRIGATÓRIA", SEMPRE),
    ("Desconhecidos", "OBRIGATÓRIA", SEMPRE),
    ("Premissas", "OBRIGATÓRIA", SEMPRE),
    ("Consumidores externos", "OPCIONAL", BORDA),
    # Sem condição que o gerador conheça: quem encontra a decisão, o resíduo ou a exceção
    # acrescenta a seção a partir do template.
    ("Decisões arquiteturais relacionadas", "OPCIONAL", NUNCA),
    ("Exceção de escalada", "OPCIONAL", NUNCA),
    ("Resíduos encontrados", "OPCIONAL", NUNCA),
    ("Objetivo e problema", "OBRIGATÓRIA", SEMPRE),
    ("Requisitos funcionais", "OBRIGATÓRIA", SEMPRE),
    ("Requisitos não funcionais", "OPCIONAL", NUNCA),
    ("Critérios de aceite", "OBRIGATÓRIA", SEMPRE),
    ("Nunca pode acontecer", "OBRIGATÓRIA", SEMPRE),
    ("Comportamento externo", "OBRIGATÓRIA", SEMPRE),
    ("Fora de escopo", "OBRIGATÓRIA", SEMPRE),
    ("Rastreabilidade", "OBRIGATÓRIA", SEMPRE),
    ("Reclassificação após a spec", "OBRIGATÓRIA", SEMPRE),
    ("Fatias", "OBRIGATÓRIA", SEMPRE),
    # Obrigatória, mas escrita quando a task é VERIFICADA (skill verification), não no
    # planejamento: gerada aqui, seria um relatório de verificação em placeholder.
    ("Verificação — TASK-<NNN>", "OBRIGATÓRIA", NUNCA),
    ("Superfície afetada", "OPCIONAL", BORDA),
    ("Antes × Depois", "OPCIONAL", BORDA),
    ("Consumers encontrados", "OPCIONAL", BORDA),
    ("Compatibilidade", "OPCIONAL", BORDA),
    # Só com classificação `breaking`, que sai do contract check, depois deste esqueleto.
    ("Versionamento e convivência", "OPCIONAL", NUNCA),
    ("Decisão necessária", "OPCIONAL", lambda c: c["contract"]),
    ("Abordagem escolhida", "OPCIONAL", L4),
    ("Alternativas descartadas", "OPCIONAL", L4),
    ("Fluxo", "OPCIONAL", L4),
    ("Estado e concorrência", "OPCIONAL", lambda c: c["level"] >= 4 and c["operational"]),
    ("Observabilidade", "OPCIONAL", L4),
    ("Fases", "OPCIONAL", L4),
    # Só quando alguma fase tem mais de uma task simultânea: decisão do mapa da entrega.
    ("Tasks paralelas", "OPCIONAL", NUNCA),
    ("Checkpoints", "OPCIONAL", L4),
    ("Estratégia de verificação", "OPCIONAL", L4),
    ("Critério de conclusão", "OPCIONAL", L4),
    ("PRs planejados e ordem de merge", "OPCIONAL", L4),
    ("Compatibilidade entre PRs", "OPCIONAL", L4),
    ("Dependência externa", "OPCIONAL", NUNCA),
    ("Riscos da entrega", "OPCIONAL", L4),
]

INTAKE = [
    ("Nível e risco", "OBRIGATÓRIA", SEMPRE),
    ("Critérios decisivos", "OBRIGATÓRIA", SEMPRE),
    ("Gatilhos de escalada avaliados", "OBRIGATÓRIA", SEMPRE),
    ("O que faria o nível subir", "OBRIGATÓRIA", SEMPRE),
    ("Fatias", "OBRIGATÓRIA", SEMPRE),
    ("Verificação — TASK-<NNN>", "OBRIGATÓRIA", NUNCA),
    ("Premissas", "OBRIGATÓRIA", SEMPRE),
]

# A única nota em citação que o esqueleto conserva: o molde EARS, que é o formato que
# `spec-ears-format` lê. Toda outra nota do template é deletada no artefato preenchido.
NOTAS_MANTIDAS = {"Requisitos funcionais"}


class Recusa(Exception):
    pass


def agora():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def ler(nome):
    caminho = os.path.join(TEMPLATES, nome)
    try:
        with open(caminho, encoding="utf-8") as fh:
            return fh.read()
    except OSError as exc:
        raise Recusa("template ilegível: %s (%s)" % (caminho, exc.__class__.__name__))


def secoes(texto):
    """Devolve (titulo_h1, [(titulo, marca, linhas_do_corpo)]) das seções `##`."""
    h1 = None
    lista = []
    atual = None
    for linha in texto.splitlines():
        if linha.startswith("# ") and h1 is None:
            h1 = linha
            continue
        if linha.startswith("## "):
            m = RE_CABECALHO.match(linha)
            titulo = m.group(2) if m else linha[3:].strip()
            marca = m.group(3) if m else None
            atual = [titulo, marca, []]
            lista.append(atual)
            continue
        if atual is not None:
            atual[2].append(linha)
    return h1, lista


def limpar_corpo(titulo, corpo):
    """Tira as notas em citação (menos as mantidas) e as marcas dos `###`."""
    saida = []
    for linha in corpo:
        if linha.startswith(">") and titulo not in NOTAS_MANTIDAS:
            continue
        m = RE_CABECALHO.match(linha)
        if m and m.group(1) == "###" and m.group(3):
            linha = "### " + m.group(2)
        saida.append(linha)
    # colapsa linhas em branco repetidas e apara as pontas
    limpo = []
    for linha in saida:
        if linha.strip() == "" and (not limpo or limpo[-1].strip() == ""):
            continue
        limpo.append(linha)
    while limpo and limpo[-1].strip() == "":
        limpo.pop()
    return limpo


def montar(nome_template, tabela, cond, titulo_entrega):
    h1, lista = secoes(ler(nome_template))
    esperado = [t for t, _, _ in tabela]
    achado = [t for t, _, _ in lista]
    if esperado != achado:
        raise Recusa(
            "templates/%s mudou: as seções `##` não são as que o gerador conhece.\n"
            "  esperado: %s\n  no template: %s\n"
            "Atualize a tabela de seleção do gerador junto com o template."
            % (nome_template, esperado, achado))
    incluidas, omitidas = [], []
    partes = []
    if h1:
        if titulo_entrega:
            h1 = re.sub(r"<[^>]*>", titulo_entrega, h1, count=1)
        partes.append(h1)
    for (titulo, marca_esperada, pred), (_, marca, corpo) in zip(tabela, lista):
        if marca != marca_esperada:
            raise Recusa("templates/%s: a seção %r tem marca %r, e o gerador espera %r"
                         % (nome_template, titulo, marca, marca_esperada))
        if not pred(cond):
            omitidas.append(titulo)
            continue
        incluidas.append(titulo)
        corpo = limpar_corpo(titulo, corpo)
        corpo = preencher(titulo, corpo, cond)
        partes.append("")
        partes.append("## " + titulo)
        if corpo and corpo[0].strip() != "":
            partes.append("")
        partes.extend(corpo)
    return "\n".join(partes).rstrip() + "\n", incluidas, omitidas


def preencher(titulo, corpo, cond):
    """Troca o que o gerador SABE: o nível e o risco passados. O resto fica placeholder."""
    out = []
    for linha in corpo:
        # o primeiro id de cada esquema é mecânico (agent/registry.md, Esquemas de ID):
        # `<NNN>` deixado no artefato é achado de id-format
        linha = RE_NNN.sub(lambda m: m.group(1) + "-001", linha)
        if titulo == "Nível e risco":
            if linha.startswith("- nível:"):
                linha = "- nível: %d" % cond["level"]
            elif linha.startswith("- risco:"):
                linha = "- risco: %s" % cond["risk"]
        elif titulo == "Reclassificação após a spec":
            if linha.startswith("- nível na classificação:"):
                linha = "- nível na classificação: %d" % cond["level"]
        elif titulo == "Requisitos funcionais":
            # o molde EARS no próprio item: o placeholder mostra a forma que a regra lê
            if linha.startswith("- REQ-001:"):
                linha = "- REQ-001: QUANDO <gatilho>, o sistema DEVE <comportamento>"
            elif linha.startswith("- REQ-002:"):
                linha = "- REQ-002: O sistema DEVE <comportamento>"
        out.append(linha)
    return out


# ----------------------------------------------------------------------------- estado
def artifacts(cond):
    lv = cond["level"]
    porta = cond["contract"] or cond["schema"] or cond["new_dependency"] or cond["third_party"]

    def se(v):
        return "pending" if v else "not_required"

    return {
        "context_discovery": "done",
        "classification": "done",
        "clarification": se(lv >= 3),
        "contract_check": se(cond["contract"] or cond["schema"]),
        "spec": se(lv >= 3),
        "task_slicing": "pending",
        "spec_review": se(porta),
        "design_doc": se(lv >= 4),
        "delivery_map": se(lv >= 4),
        "pr_strategy": se(lv >= 4),
        "risk_review": se(lv >= 5 or (lv >= 4 and cond["sensitive"])),
        "rollback_plan": se(lv >= 5 or (lv >= 4 and cond["operational"])),
        "cross_delivery_dependencies": se(lv >= 4),
    }


def estado(did, cond, titulo, t0):
    lv = cond["level"]
    cadeia = [("NEW", "DISCOVERY"), ("DISCOVERY", "CLASSIFIED")]
    if lv >= 3:
        cadeia.append(("CLASSIFIED", "PLANNING"))
    # um segundo entre as entradas: a cadeia é estritamente crescente, como o verify.sh lê
    transicoes = [{"from": a, "to": b, "at": iso(t0 + datetime.timedelta(seconds=i))}
                  for i, (a, b) in enumerate(cadeia)]
    status = cadeia[-1][1]
    artefato = "planning.md" if lv >= 3 else "intake.md"
    if lv >= 3:
        proxima = ("preencher o bloco de classificação de .ai/deliveries/%s/planning.md "
                   "(skill change-classification) e seguir para a spec (skill "
                   "spec-planning); o lint acusa o que ainda é placeholder" % did)
    else:
        proxima = ("preencher .ai/deliveries/%s/intake.md (classificação e fatias); o lint "
                   "acusa o que ainda é placeholder" % did)
    return {
        "schema_version": "2.0",
        "updated_at": transicoes[-1]["at"],
        "updated_by": "new-delivery.py",
        "id": did,
        "title": titulo or "<título da entrega>",
        "status": status,
        "level": lv,
        "risk": cond["risk"],
        "current_stage": "planning" if lv >= 3 else "classification",
        "transitions": transicoes,
        "usage_log": [],
        "assumptions": [],
        "open_questions": [],
        "planning": {
            "clarification_done": False,
            "has_contract_change": bool(cond["contract"]),
            "has_schema_change": bool(cond["schema"]),
            "has_new_dependency": bool(cond["new_dependency"]),
            "writes_third_party": bool(cond["third_party"]),
            "contract_check_done": False,
            "gate1_approved": False,
            "spec_review_done": False,
            "design_doc_done": False,
            "delivery_map_done": False,
            "pr_strategy_done": False,
            "risk_review_done": False,
            "is_operational": bool(cond["operational"]),
            "rollback_plan_done": False,
        },
        "human_checkpoints": {},
        "artifacts": artifacts(cond),
        "tasks": {},
        "prs": {},
        "verification_baseline": {"command": None, "captured_at": None, "failing_tests": []},
        "regressions_detected": [],
        "cross_delivery_dependencies": {"depends_on": [], "conflicts_with": []},
        "risks": [],
        "rollback_required": False,
        "rollback_validated": False,
        "follow_ups": {},
        "artifact_retention": {
            "strategy": "pending",
            "closeout_summary_path": None,
            "audit_record_path": None,
            "transient_artifacts_removed": False,
            "durable_knowledge_updated": [],
        },
        "decisions": [],
        "final_status": None,
        "next_action": proxima,
    }, artefato


# ------------------------------------------------------------------------------- id
def ids_ocupados(base):
    ocupados = set()
    if not os.path.isdir(base):
        return ocupados
    for nome in os.listdir(base):
        m = RE_ID_SOLTO.search(nome)
        if m:
            ocupados.add(int(m.group(1)))
    arquivo = os.path.join(base, "_archive")
    if os.path.isdir(arquivo):
        for nome in os.listdir(arquivo):
            m = RE_ID_SOLTO.search(nome)
            if m:
                ocupados.add(int(m.group(1)))
    return ocupados


def proximo_id(base):
    ocupados = ids_ocupados(base)
    n = (max(ocupados) + 1) if ocupados else 1
    return "FEATURE-%03d" % n


# ----------------------------------------------------------------------------- main
def validar(a):
    if a.level == 1:
        raise Recusa("Level 1 não abre entrega: nenhum artefato durável, nem diretório de "
                     "entrega. A saída da classificação vive na conversa "
                     "(skill artifact-selection).")
    if a.level == 2 and (a.contract or a.schema):
        raise Recusa("--contract e --schema não cabem no Level 2: contrato não aditivo e "
                     "schema são Level 3 ou mais (agent/level-policy.md). Contrato "
                     "puramente aditivo (agent/delivery-router.md, \"O que conta como "
                     "contrato puramente aditivo\") fica no Level 2 SEM --contract.")
    if a.operational and a.level < 4:
        raise Recusa("--operational exige --level 4 ou 5: gatilho de escalada presente sobe "
                     "o nível para 4 (skill change-classification, passo 3). Na exceção de "
                     "escalada, gatilho já coberto e testado, não passe --operational e "
                     "registre a premissa em assumptions, nomeando o nível.")


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="new-delivery.py",
        description="Gera o esqueleto de uma entrega: estado e artefato do nível.")
    p.add_argument("--root", required=True, help="raiz do repositório (tem .ai/)")
    p.add_argument("--level", required=True, type=int, choices=[1, 2, 3, 4, 5])
    p.add_argument("--risk", required=True, choices=RISCOS)
    p.add_argument("--id", help="FEATURE-NNN; sem ele, o próximo livre")
    p.add_argument("--title", help="título da entrega")
    p.add_argument("--contract", action="store_true",
                   help="toca contrato público (borda pública não puramente aditiva)")
    p.add_argument("--schema", action="store_true",
                   help="toca schema ou migração (porta has_schema_change)")
    p.add_argument("--operational", action="store_true",
                   help="gatilho de escalada por operação presente (is_operational); L4+")
    p.add_argument("--sensitive", action="store_true",
                   help="segurança ou dado sensível (revisão de risco no Level 4)")
    p.add_argument("--new-dependency", action="store_true",
                   help="biblioteca, serviço ou ferramenta nova (porta has_new_dependency)")
    p.add_argument("--third-party", action="store_true",
                   help="escrita em sistema que o repositório não controla")
    a = p.parse_args(argv)

    try:
        validar(a)
        raiz = os.path.abspath(a.root)
        if not os.path.isdir(os.path.join(raiz, ".ai")):
            raise Recusa("%s não tem .ai/: rode o instalador (install.sh ou init-project.sh) "
                         "antes de abrir entrega" % raiz)
        base = os.path.join(raiz, ".ai", "deliveries")
        if a.id is not None:
            if not RE_ID.match(a.id):
                raise Recusa("id fora do esquema FEATURE-NNN (agent/registry.md, Esquemas "
                             "de ID): %r" % a.id)
            did = a.id
            n = int(RE_ID_SOLTO.search(did).group(1))
            if os.path.exists(os.path.join(base, did)) or n in ids_ocupados(base):
                raise Recusa("a entrega %s já existe (ou já existiu, em _archive/): id de "
                             "entrega não é reutilizado" % did)
        else:
            did = proximo_id(base)

        cond = {
            "level": a.level, "risk": a.risk, "contract": a.contract, "schema": a.schema,
            "operational": a.operational, "sensitive": a.sensitive,
            "new_dependency": a.new_dependency, "third_party": a.third_party,
        }
        st, nome_artefato = estado(did, cond, a.title, agora())
        if a.level >= 3:
            texto, incl, omit = montar("planning.md", PLANNING, cond, a.title)
        else:
            texto, incl, omit = montar("intake.md", INTAKE, cond, a.title)
    except Recusa as exc:
        print("new-delivery: recusado: %s" % exc, file=sys.stderr)
        return 2

    destino = os.path.join(base, did)
    os.makedirs(destino)
    with open(os.path.join(destino, nome_artefato), "w", encoding="utf-8") as fh:
        fh.write(texto)
    with open(os.path.join(destino, "delivery-state.json"), "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    rel = os.path.relpath(destino, raiz)
    print("entrega criada: %s (Level %d, status %s)" % (rel, a.level, st["status"]))
    print("  %s/delivery-state.json" % rel)
    print("  %s/%s — %d seções:" % (rel, nome_artefato, len(incl)))
    for t in incl:
        print("    + " + t)
    print("  seções do template fora deste esqueleto (nível ou condição não pedem):")
    for t in omit:
        print("    - " + t)
    print("próximo passo: troque cada <…> por conteúdo real, sem apagar linhas fixas nem "
          "seções; rode o lint (bash .ai/lint/validate.sh, ou check-artifacts.py --root) até "
          "ele não acusar nada. Esqueleto com placeholder NÃO é entrega pronta.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
