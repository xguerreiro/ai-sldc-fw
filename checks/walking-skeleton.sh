#!/usr/bin/env bash
# AI SLDC Framework — prova de COMPOSIÇÃO da máquina de estados (esqueleto ambulante).
#
# Uso: checks/walking-skeleton.sh [--root <caminho-do-framework>] [--check]
#
#   --check   não escreve GAPS.md; apenas verifica se o arquivo em disco é idêntico ao que
#             o executor geraria. Use em revisão; o modo padrão GERA o arquivo, porque
#             GAPS.md é a saída principal deste executor.
#
# POR QUE ESTE EXECUTOR EXISTE
# O roteiro é decomposto horizontalmente no eixo do ciclo de entrega: a F4 entrega o
# estágio de planejamento, a F5 o de aprovação, a F6 o de revisão, a F8 o de fechamento.
# Sem este executor, guards escritos em quatro fases diferentes se encontrariam pela
# primeira vez na F8 — e guard que contradiz outro aparece no dia em que os dois se
# encontram.
#
# SETE PASSOS. TODOS correm SEMPRE; o exit code agrega. Nenhum passo fica atrás de
# "if falhou_antes".
#
# LIMITE DECLARADO: o passo 3 só exercita o predicado dos guards que a cadeia do esqueleto
# ATRAVESSA. Guard ativo de aresta não atravessada tem predicado escrito e NÃO exercitado;
# o executor imprime a lista nominal desses predicados em vez de fingir cobertura.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
MODO="gera"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$(cd "$1" && pwd -P)"; shift ;;
    --check) MODO="check"; shift ;;
    -h|--help)
      echo "uso: walking-skeleton.sh [--root <caminho>] [--check]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

exec python3 - "$ROOT" "$MODO" <<'PY'
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

root, modo = sys.argv[1], sys.argv[2]

MAQUINA = os.path.join(root, "framework", "agent", "state-machine.md")
MOTOR = os.path.join(root, "framework", "lint", "check-artifacts.py")
VERIFY = os.path.join(root, "framework", "metrics", "verify.sh")
ESQUELETO = os.path.join(root, "fixtures", "walking-skeleton")
CADEIAS = os.path.join(root, "fixtures", "rules", "state", "chain")
ESTADO = os.path.join(ESQUELETO, "delivery-state.json")
README = os.path.join(ESQUELETO, "README.md")
GAPS = os.path.join(ESQUELETO, "GAPS.md")
ENTREGA_REL = os.path.join(".ai", "deliveries", "FEATURE-003")

# Artefatos REAIS do esqueleto: produzidos a partir de template do payload, não stand-in.
# Eles são materializados na árvore canônica porque guards ATIVOS os exigem em disco —
# o relatório (IMPLEMENTING_TASK -> VERIFYING_TASK), o card (TASKING -> READY) e a spec
# (PLANNING -> WAITING_HUMAN_CHECKPOINT). Stand-in NÃO entra aqui: o passo 7 exige que
# tudo o que não está nesta lista carregue o prefixo literal `stub-`.
#
# `human-checkpoint-` entrou na lista na v0.6.0: o estágio de aprovação deixou de ser
# fingido. O stub-checkpoint.md foi DELETADO, e não melhorado — stand-in bom é a tentação
# que transforma fixture em payload sem trava.
#
# `pr-description-`, `pr-review-` e `ai-review-` entraram na v0.7.0, pelo mesmo motivo e
# com o mesmo movimento: o `stub-pr-description.md` foi DELETADO. O estágio de PR deixou de
# ser fingido, e as quatro arestas que eram [pendente: F6] estão [ativo].
ARTEFATOS_REAIS = ("spec.md", "contract-check.md")
PREFIXOS_REAIS = ("implementation-report-", "task-card-", "human-checkpoint-",
                  "pr-description-", "pr-review-", "ai-review-")

falhas = []
RE_ARESTA = re.compile(
    r"^(?P<de>[A-Z][A-Z_]*)\s*->\s*(?P<para>[^\[]+?)\s*(?:\[(?P<marca>[^\]]+)\])?\s*$")
RE_PENDENTE = re.compile(r"^pendente:\s*F(\d+)$")
RE_JUSTIFICADO = re.compile(
    r"^-\s*ramo alternativo n[ãa]o exercitado:\s*([A-Z][A-Z_]*)\s*—")


def falha(passo, texto):
    falhas.append("passo %s: %s" % (passo, texto))


def ok(texto):
    sys.stdout.write("    ok: %s\n" % texto)


# ===================================================================== leitura da máquina
def bloco_de_texto(texto, titulo):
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
    return corpo if dentro_bloco else None


estados_declarados = []
arestas = {}          # (de, para) -> ("ativo" | "pendente", fase_ou_None, guard_texto)

if not os.path.isfile(MAQUINA):
    falha("0", "framework/agent/state-machine.md ausente: sem a máquina não há composição "
               "a provar")
else:
    texto_maquina = open(MAQUINA, encoding="utf-8").read()
    corpo = bloco_de_texto(texto_maquina, "Estados")
    if corpo is None:
        falha("0", "state-machine.md sem o bloco de estados")
    else:
        for linha in corpo:
            for token in linha.split():
                if re.match(r"^[A-Z][A-Z_]*$", token):
                    estados_declarados.append(token)

    corpo = bloco_de_texto(texto_maquina, "Transições e guards")
    if corpo is None:
        falha("0", "state-machine.md sem o bloco de transições e guards")
    else:
        atual = None
        for linha in corpo:
            if linha.strip() and not linha.startswith((" ", "\t")):
                m = RE_ARESTA.match(linha.strip())
                atual = None
                if m is None:
                    continue
                destinos = [d.strip() for d in m.group("para").split("|")]
                if any(d.startswith("(") for d in destinos):
                    continue
                marca = (m.group("marca") or "").strip()
                pend = RE_PENDENTE.match(marca)
                if marca == "ativo":
                    situacao, fase = "ativo", None
                elif pend:
                    situacao, fase = "pendente", int(pend.group(1))
                else:
                    continue
                atual = []
                for d in destinos:
                    arestas[(m.group("de"), d)] = [situacao, fase, ""]
                    atual.append((m.group("de"), d))
            elif atual and linha.strip().startswith("guard"):
                for chave in atual:
                    if not arestas[chave][2]:
                        arestas[chave][2] = linha.strip()

# ===================================================================== leitura do estado
estado = None
if not os.path.isfile(ESTADO):
    falha("0", "fixtures/walking-skeleton/delivery-state.json ausente")
else:
    try:
        with open(ESTADO, encoding="utf-8") as fh:
            estado = json.load(fh)
    except Exception as exc:
        falha("0", "estado do esqueleto ilegível: %s: %s" % (exc.__class__.__name__, exc))

# ============================================== árvore canônica temporária para os gates
# O esqueleto mora PLANO em fixtures/walking-skeleton/ (ver o README dele). O motor de lint
# e o verify.sh procuram o estado em .ai/deliveries/<id>/delivery-state.json, então o
# executor materializa a forma canônica num diretório temporário. Sem isso o passo 5 seria
# vazio por construção — o motor não encontraria estado nenhum e devolveria zero achados
# sobre nada, que é a aparência de conformidade sem a verificação.
tmp = tempfile.mkdtemp(prefix="aisldc-skeleton-")
destino = os.path.join(tmp, ENTREGA_REL)
os.makedirs(destino, exist_ok=True)
if os.path.isfile(ESTADO):
    shutil.copy(ESTADO, os.path.join(destino, "delivery-state.json"))
for nome in sorted(os.listdir(ESQUELETO)) if os.path.isdir(ESQUELETO) else []:
    if nome in ARTEFATOS_REAIS or any(nome.startswith(pre) for pre in PREFIXOS_REAIS):
        shutil.copy(os.path.join(ESQUELETO, nome), os.path.join(destino, nome))

try:
    # ============================================================================ passo 0
    # A camada 1 do verify.sh MORDE: cada falsificante de cadeia reprova, e o conforme passa.
    sys.stdout.write("passo 0 — a camada 1 do verify.sh morde nos falsificantes de cadeia\n")
    if not os.path.isfile(VERIFY):
        falha("0", "framework/metrics/verify.sh ausente")
    elif not os.path.isdir(CADEIAS):
        falha("0", "fixtures/rules/state/chain/ ausente: sem falsificante a camada 1 não "
                   "tem prova de que morde (ausência de medição não é aprovação)")
    else:
        nomes = sorted(n for n in os.listdir(CADEIAS) if n.endswith(".json"))
        if not nomes:
            falha("0", "fixtures/rules/state/chain/ sem nenhum artefato")
        for nome in nomes:
            caminho = os.path.join(CADEIAS, nome)
            proc = subprocess.run(["bash", VERIFY, caminho], capture_output=True, text=True)
            esperado = 0 if nome == "conforme.json" else 1
            if proc.returncode != esperado:
                falha("0", "verify.sh sobre %s devolveu exit %d, esperado %d"
                           % (nome, proc.returncode, esperado))
            else:
                ok("verify.sh exit %d sobre chain/%s" % (proc.returncode, nome))

    # ============================================================================ passo 1
    sys.stdout.write("passo 1 — cadeia sem buraco: verify.sh camada 1 sobre o esqueleto\n")
    if os.path.isfile(VERIFY):
        proc = subprocess.run(["bash", VERIFY, "--root", tmp],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            falha("1", "verify.sh reprovou a cadeia do esqueleto (exit %d)"
                       % proc.returncode)
            for linha in proc.stdout.splitlines():
                if "achado:" in linha:
                    falha("1", "  " + linha.strip())
        else:
            ok("verify.sh camada 1 verde sobre a cadeia do esqueleto")

    # ============================================================================ passo 2
    sys.stdout.write("passo 2 — cobertura de estados: visitado OU justificado no README\n")
    visitados = []
    if isinstance(estado, dict):
        cadeia = estado.get("transitions") or []
        if cadeia and isinstance(cadeia[0], dict):
            visitados.append(cadeia[0].get("from"))
        for e in cadeia:
            if isinstance(e, dict):
                visitados.append(e.get("to"))
    visitados = [v for v in visitados if isinstance(v, str)]

    justificados = []
    if not os.path.isfile(README):
        falha("2", "fixtures/walking-skeleton/README.md ausente: sem ele nenhum ramo "
                   "alternativo pode ser justificado")
    else:
        for linha in open(README, encoding="utf-8").read().splitlines():
            m = RE_JUSTIFICADO.match(linha.strip())
            if m:
                justificados.append(m.group(1))

    for e in estados_declarados:
        if e in visitados:
            continue
        if e in justificados:
            ok("%s: ramo alternativo não exercitado, justificado no README" % e)
            continue
        falha("2", "estado %s não é visitado pela cadeia NEM justificado como ramo "
                   "alternativo no README do esqueleto" % e)
    for e in sorted(set(justificados)):
        if e not in estados_declarados:
            falha("2", "README justifica o estado %r, que não está na máquina de estados" % e)
        elif e in visitados:
            falha("2", "README justifica o estado %s como não exercitado, e a cadeia o "
                       "visita: justificativa e cadeia discordam" % e)
    if estados_declarados:
        ok("%d de %d estados visitados pela cadeia; %d justificados"
           % (len([e for e in estados_declarados if e in visitados]),
              len(estados_declarados), len(set(justificados))))

    # ============================================================================ passo 3
    sys.stdout.write("passo 3 — guards ATIVOS respeitados em todo ponto da cadeia\n")

    def tasks_de(st):
        t = st.get("tasks") if isinstance(st, dict) else None
        return t if isinstance(t, dict) else {}

    def guard_nenhum(st):
        return True, "guard: nenhum"

    def guard_discovery(st):
        art = st.get("artifacts")
        valor = art.get("context_discovery") if isinstance(art, dict) else None
        if valor in ("done", "not_required"):
            return True, "artifacts.context_discovery = %r" % valor
        return False, ("artifacts.context_discovery = %r; exigido done ou not_required"
                       % valor)

    def _nivel_e_risco(st):
        nivel, risco = st.get("level"), st.get("risk")
        if isinstance(nivel, bool) or not isinstance(nivel, int) \
                or nivel not in (1, 2, 3, 4, 5):
            return None, None, "level %r não é inteiro de 1 a 5" % nivel
        if not isinstance(risco, str) or risco not in RISK_ENUM:
            return None, None, "risk %r fora do enum %s" % (risco, ", ".join(RISK_ENUM))
        return nivel, risco, None

    def guard_classified_planning(st):
        nivel, risco, erro = _nivel_e_risco(st)
        if erro:
            return False, erro
        if nivel < 3:
            return False, "ramo PLANNING exige level >= 3, e o level é %d" % nivel
        return True, "level %d e risk %r definidos; level >= 3" % (nivel, risco)

    def guard_classified_ready(st):
        nivel, risco, erro = _nivel_e_risco(st)
        if erro:
            return False, erro
        if nivel > 2:
            return False, "ramo READY exige level <= 2, e o level é %d" % nivel
        return True, "level %d e risk %r definidos; level <= 2" % (nivel, risco)

    def guard_tasking(st):
        prontas = [t for t, d in tasks_de(st).items()
                   if isinstance(d, dict) and d.get("definition_of_ready") == "done"]
        if not prontas:
            return False, "nenhuma task com definition_of_ready=done"
        com_card, sem_card = [], []
        for tid in sorted(prontas):
            if os.path.isfile(os.path.join(destino, "task-card-%s.md" % tid)):
                com_card.append(tid)
            else:
                sem_card.append(tid)
        if not com_card:
            return False, ("task(s) com DoR=done e SEM task card em disco: %s — o guard "
                           "exige o card da task, não só o campo do estado"
                           % ", ".join(sem_card))
        return True, "tasks com DoR=done e card em disco: %s" % ", ".join(com_card)


    def checkpoints_de(st):
        c = st.get("human_checkpoints") if isinstance(st, dict) else None
        if not isinstance(c, dict):
            return []
        return [(cid, c[cid]) for cid in sorted(c) if isinstance(c[cid], dict)]

    def guard_sala_de_espera(st):
        """Entrada em WAITING_HUMAN_CHECKPOINT.

        LIMITE DESTE EXECUTOR, e ele vale para TODO predicado aqui: o estado do esqueleto é
        UM SNAPSHOT, o final. A condição de entrada declarada na máquina de estados é
        "existe checkpoint obrigatório com status = pending", e `pending` é o status no
        MOMENTO da entrada — no snapshot final ele já foi decidido. O que sobrevive no
        estado final, e é o que este predicado afere, é a EXISTÊNCIA do checkpoint
        obrigatório que levou a entrega para a sala de espera. Exigir `pending` aqui seria
        exigir que a entrega nunca tivesse saído de lá."""
        obrigatorios = [cid for cid, item in checkpoints_de(st)
                        if item.get("obrigatorio") is not False]
        if not obrigatorios:
            return False, ("nenhum checkpoint obrigatório declarado: entrar na sala de "
                           "espera sem checkpoint obrigatório é esperar por decisão que "
                           "ninguém pediu")
        art = st.get("artifacts")
        valor = art.get("spec") if isinstance(art, dict) else None
        if valor != "done":
            return False, "artifacts.spec = %r; exigido done" % valor
        if not os.path.isfile(os.path.join(destino, "spec.md")):
            return False, ("artifacts.spec = done e spec.md NÃO existe no diretório da "
                           "entrega: declaração do avaliado sobre si mesmo sem o artefato "
                           "que ela afirma")
        planning = st.get("planning")
        if not isinstance(planning, dict):
            return False, "planning veio como %s, esperado objeto" % type(planning).__name__
        if planning.get("clarification_done") is not True:
            return False, ("planning.clarification_done = %r; só o booleano true satisfaz "
                           "(coerção não abre gate)" % planning.get("clarification_done"))
        if planning.get("has_contract_change") is True \
                and planning.get("contract_check_done") is not True:
            return False, ("mudança de contrato declarada e planning.contract_check_done = "
                           "%r" % planning.get("contract_check_done"))
        return True, ("checkpoint obrigatório declarado (%s), spec em disco e clarificação "
                      "feita" % ", ".join(obrigatorios))

    def guard_sai_da_sala(st):
        """Saída da sala de espera para TASKING.

        É a aresta que a v0.6.0 promoveu de [pendente: F5] para [ativo], e a tranca mora
        AQUI — não na entrada. Todos os obrigatórios aprovados; em Level 3+, citação
        literal em cada aprovado; âncora externa em Level 5 sempre, e em Level 3+ quando o
        repositório tem `gh`.

        A detecção de `gh` NÃO é feita aqui: o executor do esqueleto não pode ter veredito
        que depende da máquina que o roda. O predicado exige a âncora em Level 3+ SEMPRE,
        que é a leitura mais estrita das duas — se o esqueleto passa na estrita, passa na
        outra."""
        itens = checkpoints_de(st)
        if not itens:
            return False, "nenhum checkpoint declarado: não há o que aprovar"
        nivel = st.get("level")
        if isinstance(nivel, bool) or not isinstance(nivel, int):
            return False, "level %r não é inteiro de 1 a 5" % nivel
        for cid, item in itens:
            obrigatorio = item.get("obrigatorio") is not False
            if obrigatorio and item.get("status") != "approved":
                return False, ("checkpoint obrigatório %s com status %r; exigido o literal "
                               "'approved'" % (cid, item.get("status")))
            if item.get("status") != "approved" or nivel < 3:
                continue
            citacao = item.get("decision_quote")
            if not isinstance(citacao, str) or not citacao.strip():
                return False, ("checkpoint %s aprovado em Level %d sem decision_quote: a "
                               "citação literal é obrigatória a partir do Level 3"
                               % (cid, nivel))
            ancora = item.get("decision_ref")
            if not isinstance(ancora, str) or not ancora.strip():
                return False, ("checkpoint %s aprovado em Level %d sem decision_ref: sem "
                               "âncora externa a aprovação é a palavra do avaliado sobre "
                               "si mesmo" % (cid, nivel))
        return True, ("todos os obrigatórios aprovados, com citação literal e âncora "
                      "externa: %s" % ", ".join(cid for cid, _i in itens))

    def guard_rejeicao(st):
        """Saída da sala de espera para BLOCKED: algum checkpoint em rejected.

        Rejeição é resultado VÁLIDO e leva a BLOCKED, nunca a nova tentativa de
        convencimento. A cadeia do esqueleto é um caminho feliz e não atravessa esta
        aresta — ela aparece na lista de guards ativos NÃO exercitados, que o executor
        imprime em vez de fingir cobertura."""
        rejeitados = [cid for cid, item in checkpoints_de(st)
                      if item.get("status") == "rejected"]
        if rejeitados:
            return True, "checkpoint rejeitado: %s" % ", ".join(rejeitados)
        return False, ("nenhum checkpoint em rejected: BLOCKED por esta aresta exige "
                       "rejeição registrada, não ausência de resposta")

    def guard_implementar(st):
        tarefas = tasks_de(st)
        for tid in sorted(tarefas):
            d = tarefas[tid]
            if not isinstance(d, dict) or d.get("definition_of_ready") != "done":
                continue
            bloqueios = d.get("blocked_by")
            if not isinstance(bloqueios, list):
                return False, "task %s com blocked_by em forma inesperada" % tid
            pendentes = [b for b in bloqueios
                         if not (isinstance(tarefas.get(b), dict)
                                 and tarefas[b].get("status") == "done")]
            if pendentes:
                continue
            return True, "task %s com DoR=done e blocked_by resolvido" % tid
        return False, "nenhuma task com DoR=done e todas as de blocked_by em done"

    def guard_verificar(st):
        relatorios = [n for n in sorted(os.listdir(destino))
                      if n.startswith("implementation-report-") and n.endswith(".md")]
        if not relatorios:
            return False, ("nenhum implementation-report-<TASK>.md no diretório da "
                           "entrega: o guard exige relatório EXISTENTE")
        proc = subprocess.run(
            [sys.executable, MOTOR, "--root", tmp, "--severity", "erro", "--json"],
            capture_output=True, text=True)
        try:
            achados = json.loads(proc.stdout) if proc.stdout.strip() else []
        except ValueError:
            return False, "o motor não emitiu JSON ao avaliar o relatório"
        sujos = [a for a in achados if isinstance(a, dict)
                 and os.path.basename(str(a.get("caminho", ""))) in relatorios]
        if sujos:
            return False, ("relatório existe e NÃO está preenchido: %s"
                           % "; ".join(str(a.get("mensagem"))[:120] for a in sujos))
        return True, "relatório %s existe e passa limpo no lint" % ", ".join(relatorios)

    def guard_proxima_task(st):
        pendentes = [t for t, d in tasks_de(st).items()
                     if isinstance(d, dict) and d.get("status") in ("pending", "ready")]
        if pendentes:
            return True, "próxima task pendente: %s" % ", ".join(sorted(pendentes))
        return False, "nenhuma task pendente"

    def guard_bloqueio_visivel(st):
        """Entrada e saída de BLOCKED_BY_REGRESSION.

        A condição de negócio ("a verificação detectou regressão") vive na EXECUÇÃO da
        verificação, não no estado: este schema não tem campo de regressão, e ele nasce
        numa fase posterior. O que é verificável aqui, e é exigido pela seção
        "Visibilidade de bloqueio" da própria máquina de estados, é o motivo registrado:
        bloqueio invisível não é bloqueio tratado."""
        abertas = st.get("open_questions")
        if not isinstance(abertas, list):
            return False, "open_questions em forma inesperada"
        marcadas = [q for q in abertas
                    if isinstance(q, str) and "regress" in q.lower()]
        if marcadas:
            return True, "motivo do bloqueio registrado em open_questions"
        return False, ("entrada/saída de BLOCKED_BY_REGRESSION sem motivo registrado em "
                       "open_questions: bloqueio invisível não é bloqueio tratado")

    def guard_planning_tasking(st):
        """Saída de PLANNING direto para TASKING, sem passar pela sala de espera.

        L1/L2: nenhum checkpoint obrigatório pendente.
        L3+:   clarificação feita E, havendo mudança de contrato, contract check feito E
               Gate 1 aprovado. Nesta versão NADA escreve gate1_approved, então esta aresta
               é intransponível para L3 com contrato — e é correto que seja."""
        planning = st.get("planning")
        if not isinstance(planning, dict):
            planning = {}
        nivel = st.get("level")
        if isinstance(nivel, bool) or not isinstance(nivel, int):
            return False, "level %r não é inteiro de 1 a 5" % nivel
        pendentes = [cid for cid, item in checkpoints_de(st)
                     if item.get("obrigatorio") is not False
                     and item.get("status") != "approved"]
        if pendentes:
            return False, ("checkpoint obrigatório não aprovado (%s): havendo obrigatório "
                           "pendente, a sala de espera é o ÚNICO ramo válido a partir de "
                           "PLANNING" % ", ".join(pendentes))
        if nivel < 3:
            return True, "Level %d: nenhum checkpoint obrigatório pendente" % nivel
        if planning.get("clarification_done") is not True:
            return False, ("planning.clarification_done = %r; só o booleano true satisfaz"
                           % planning.get("clarification_done"))
        if planning.get("has_contract_change") is not True:
            return True, ("Level %d sem mudança de contrato e clarificação feita" % nivel)
        faltando = [c for c in ("contract_check_done", "gate1_approved")
                    if planning.get(c) is not True]
        if faltando:
            return False, ("mudança de contrato declarada e %s"
                           % "; ".join("planning.%s = %r" % (c, planning.get(c))
                                       for c in faltando))
        return True, "Level %d com contrato, contract check feito e Gate 1 aprovado" % nivel

    RISK_ENUM = ("low", "medium", "high", "critical")

    # Enum duplicado aqui pelo mesmo motivo de RISK_ENUM: este executor não importa o
    # motor de lint (ele roda o motor como subprocesso, no passo 5), e precisa do
    # vocabulário para ler a recomendação do artefato. O proprietário é
    # framework/agent/registry.md, e o check 1 de validate-source.sh confronta a constante
    # do MOTOR com ele.
    AI_REVIEW_RECOMMENDATION_ENUM = ("ok_for_human_review", "request_changes",
                                     "needs_human_judgment")
    GATE_PR_REVIEW = "3"

    def prs_de(st):
        p = st.get("prs") if isinstance(st, dict) else None
        if not isinstance(p, dict):
            return []
        return [(pid, p[pid]) for pid in sorted(p) if isinstance(p[pid], dict)]

    def guard_preparar_pr(st):
        """VERIFYING_TASK -> PREPARING_PR.

        Era [pendente: F6]. Três pernas, e a terceira é a que fecha a autoavaliação
        "já estava falhando": `zero regressões` lê regressions_detected, que o agente
        escreve sobre si mesmo, e o que o ancora é o baseline capturado na árvore limpa."""
        tarefas = tasks_de(st)
        if not tarefas:
            return False, "nenhuma task declarada: não há o que empacotar num PR"
        pendentes = [t for t, d in tarefas.items()
                     if not isinstance(d, dict) or d.get("status") != "done"]
        if pendentes:
            return False, ("task(s) fora de done: %s — o PR é preparado quando a entrega "
                           "terminou de implementar" % ", ".join(sorted(pendentes)))
        baseline = st.get("verification_baseline")
        if not isinstance(baseline, dict):
            return False, ("verification_baseline ausente: sem baseline capturado antes, "
                           "nenhuma falha pode ser classificada como pré-existente")
        for campo in ("command", "captured_at"):
            valor = baseline.get(campo)
            if not isinstance(valor, str) or not valor.strip():
                return False, ("verification_baseline.%s = %r: o baseline sem o comando e "
                               "sem o instante da captura não prova captura nenhuma"
                               % (campo, valor))
        regressoes = st.get("regressions_detected")
        if not isinstance(regressoes, list):
            return False, ("regressions_detected veio como %s, esperado lista"
                           % type(regressoes).__name__)
        conhecidos = baseline.get("failing_tests")
        conhecidos = set(conhecidos) if isinstance(conhecidos, list) else set()
        for i, entrada in enumerate(regressoes):
            if not isinstance(entrada, dict):
                return False, "regressions_detected[%d] não é objeto" % i
            resolucao = entrada.get("resolution")
            if not isinstance(resolucao, str) or not resolucao.strip():
                return False, ("regressions_detected[%d] sem resolution: regressão não "
                               "resolvida leva a BLOCKED_BY_REGRESSION, não a PREPARING_PR"
                               % i)
            if entrada.get("type") == "preexisting" \
                    and entrada.get("test") not in conhecidos:
                return False, ("regressions_detected[%d] chamada de preexisting e o teste "
                               "%r NÃO está no baseline capturado" % (i, entrada.get("test")))
        return True, ("todas as tasks em done, baseline capturado (%s) e nenhuma regressão "
                      "sem resolução" % baseline["command"])

    def guard_descricao_de_pr(st):
        """PREPARING_PR -> REVIEWING_PR: descrição em disco e tasks do PR em done."""
        itens = prs_de(st)
        if not itens:
            return False, "nenhum PR declarado em prs{}: não há descrição a produzir"
        tarefas = tasks_de(st)
        for pid, item in itens:
            nome = "pr-description-%s.md" % pid
            if not os.path.isfile(os.path.join(destino, nome)):
                return False, ("%s NÃO existe no diretório da entrega: o guard exige a "
                               "descrição produzida a partir do template, não o campo do "
                               "estado dizendo que ela existe" % nome)
            declaradas = item.get("tasks")
            if not isinstance(declaradas, list) or not declaradas:
                return False, "%s sem a lista de tasks: prs.%s.tasks é a fronteira do PR" % (pid, pid)
            for tid in declaradas:
                d = tarefas.get(tid)
                if not isinstance(d, dict) or d.get("status") != "done":
                    return False, ("%s declara a task %r, que não está em done" % (pid, tid))
        return True, ("descrição em disco e tasks em done: %s"
                      % ", ".join(pid for pid, _i in itens))

    def guard_ai_review(st):
        """REVIEWING_PR -> WAITING_HUMAN_REVIEW.

        A tranca da independência mora AQUI. Em L4/5 o modo é obrigatório; sendo
        `independent`, a âncora é obrigatória em qualquer nível — porque declarar
        independência é afirmação forte, e o que a sustenta é a evidência externa."""
        itens = prs_de(st)
        if not itens:
            return False, "nenhum PR declarado em prs{}: não há o que revisar"
        nivel = st.get("level")
        if isinstance(nivel, bool) or not isinstance(nivel, int):
            return False, "level %r não é inteiro de 1 a 5" % nivel
        for pid, item in itens:
            nome = "ai-review-%s.md" % pid
            caminho = os.path.join(destino, nome)
            if not os.path.isfile(caminho):
                return False, "%s NÃO existe no diretório da entrega" % nome
            texto = open(caminho, encoding="utf-8").read()
            recomendado = [v for v in AI_REVIEW_RECOMMENDATION_ENUM
                           if any(l.strip() == v for l in texto.splitlines())]
            if len(recomendado) != 1:
                return False, ("%s sem UMA recomendação do enum numa linha própria "
                               "(encontradas: %s): triagem sem recomendação registrada é "
                               "leitura" % (nome, ", ".join(recomendado) or "nenhuma"))
            modo = item.get("ai_review_mode")
            if nivel >= 4 and modo not in ("independent", "self_reviewed"):
                return False, ("%s em Level %d com ai_review_mode %r: em L4/5 o modo é "
                               "declarado SEMPRE" % (pid, nivel, modo))
            if modo == "independent":
                ancora = item.get("independence_evidence")
                if not isinstance(ancora, str) or not ancora.strip():
                    return False, ("%s declara ai_review_mode independent e "
                                   "independence_evidence = %r: independência sem âncora é "
                                   "indistinguível de independência afirmada"
                                   % (pid, ancora))
        return True, ("ai-review em disco com recomendação registrada para %s"
                      % ", ".join(pid for pid, _i in itens))

    def guard_merge(st):
        """WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED: é o Gate 3 com mecanismo.

        Reusa o registro de checkpoint, porque a decisão de merge é decisão humana como as
        dos Gates 1 e 2 — e `human_review_required` é booleano com default true: ausência
        do campo conta como true, e coerção não dispensa."""
        itens = prs_de(st)
        if not itens:
            return False, "nenhum PR declarado em prs{}: não há merge a decidir"
        nivel = st.get("level")
        if isinstance(nivel, bool) or not isinstance(nivel, int):
            return False, "level %r não é inteiro de 1 a 5" % nivel
        gate3 = []
        for cid, item in checkpoints_de(st):
            if item.get("gate") != GATE_PR_REVIEW:
                continue
            if item.get("status") != "approved":
                continue
            if nivel >= 3:
                citacao = item.get("decision_quote")
                if not isinstance(citacao, str) or not citacao.strip():
                    continue
            gate3.append(cid)
        for pid, item in itens:
            if item.get("status") != "merged":
                return False, ("%s com status %r; exigido o literal 'merged': a entrega "
                               "não é integrada por declaração de etapa"
                               % (pid, item.get("status")))
            if item.get("human_review_required") is False:
                continue
            if not gate3:
                return False, ("%s exige revisão humana e NENHUM checkpoint satisfaz "
                               "gate 3 + status approved%s: o Gate 3 é obrigatório sempre, "
                               "antes de merge"
                               % (pid, " + citação literal" if nivel >= 3 else ""))
        return True, ("PR(s) em merged com o Gate 3 aprovado (%s)" % ", ".join(gate3))

    def guard_mudancas_pedidas(st):
        """WAITING_HUMAN_REVIEW -> IMPLEMENTING_TASK: o humano pediu mudanças.

        Pedido de mudança é decisão REGISTRADA no estado, não impressão da conversa."""
        pedidas = [t for t, d in tasks_de(st).items()
                   if isinstance(d, dict) and d.get("status") == "changes_requested"]
        if pedidas:
            return True, "task(s) em changes_requested: %s" % ", ".join(sorted(pedidas))
        return False, ("nenhuma task em changes_requested: voltar a implementar por esta "
                       "aresta exige o pedido registrado, não a lembrança dele")

    def guard_pr_rejeitado(st):
        """WAITING_HUMAN_REVIEW -> BLOCKED: o humano rejeitou definitivamente."""
        fechados = [pid for pid, item in prs_de(st) if item.get("status") == "closed"]
        if not fechados:
            return False, ("nenhum PR em closed: BLOCKED por esta aresta exige a rejeição "
                           "registrada, não ausência de resposta")
        abertas = st.get("open_questions")
        if not isinstance(abertas, list) or not any(isinstance(q, str) and q.strip()
                                                    for q in abertas):
            return False, ("PR em closed e NENHUM motivo em open_questions: bloqueio "
                           "invisível não é bloqueio tratado")
        return True, "PR(s) em closed com motivo registrado: %s" % ", ".join(fechados)

    PREDICADOS = {
        ("NEW", "DISCOVERY"): guard_nenhum,
        ("DISCOVERY", "CLASSIFIED"): guard_discovery,
        ("CLASSIFIED", "PLANNING"): guard_classified_planning,
        ("CLASSIFIED", "READY_FOR_IMPLEMENTATION"): guard_classified_ready,
        ("PLANNING", "WAITING_HUMAN_CHECKPOINT"): guard_sala_de_espera,
        ("PLANNING", "TASKING"): guard_planning_tasking,
        ("WAITING_HUMAN_CHECKPOINT", "TASKING"): guard_sai_da_sala,
        ("WAITING_HUMAN_CHECKPOINT", "BLOCKED"): guard_rejeicao,
        ("TASKING", "READY_FOR_IMPLEMENTATION"): guard_tasking,
        ("READY_FOR_IMPLEMENTATION", "IMPLEMENTING_TASK"): guard_implementar,
        ("IMPLEMENTING_TASK", "VERIFYING_TASK"): guard_verificar,
        ("VERIFYING_TASK", "READY_FOR_IMPLEMENTATION"): guard_proxima_task,
        ("VERIFYING_TASK", "BLOCKED_BY_REGRESSION"): guard_bloqueio_visivel,
        ("BLOCKED_BY_REGRESSION", "VERIFYING_TASK"): guard_bloqueio_visivel,
        ("VERIFYING_TASK", "PREPARING_PR"): guard_preparar_pr,
        ("PREPARING_PR", "REVIEWING_PR"): guard_descricao_de_pr,
        ("REVIEWING_PR", "WAITING_HUMAN_REVIEW"): guard_ai_review,
        ("WAITING_HUMAN_REVIEW", "MERGED_OR_ACCEPTED"): guard_merge,
        ("WAITING_HUMAN_REVIEW", "IMPLEMENTING_TASK"): guard_mudancas_pedidas,
        ("WAITING_HUMAN_REVIEW", "BLOCKED"): guard_pr_rejeitado,
        ("MERGED_OR_ACCEPTED", "READY_FOR_IMPLEMENTATION"): guard_proxima_task,
    }

    # Confronto bidirecional: guard declarado [ativo] sem predicado é guard sem executor, e
    # predicado sem guard declarado é código que verifica uma regra que não existe.
    ativos_declarados = set(k for k, v in arestas.items() if v[0] == "ativo")
    for chave in sorted(ativos_declarados - set(PREDICADOS)):
        falha("3", "aresta %s -> %s está marcada [ativo] na máquina de estados e NÃO tem "
                   "predicado neste executor: guard que se apresenta como ativo e é "
                   "verificado por ninguém" % chave)
    for chave in sorted(set(PREDICADOS) - ativos_declarados):
        falha("3", "este executor tem predicado para %s -> %s, que a máquina de estados "
                   "NÃO declara [ativo]" % chave)

    atravessadas = []
    if isinstance(estado, dict):
        for e in estado.get("transitions") or []:
            if isinstance(e, dict):
                atravessadas.append((e.get("from"), e.get("to")))

    exercitados = set()
    for chave in atravessadas:
        if chave not in arestas:
            falha("3", "a cadeia atravessa %s -> %s, que NÃO está declarada na máquina de "
                       "estados" % chave)
            continue
        if arestas[chave][0] != "ativo":
            continue
        pred = PREDICADOS.get(chave)
        if pred is None:
            continue
        aceito, motivo = pred(estado if isinstance(estado, dict) else {})
        exercitados.add(chave)
        if aceito:
            ok("guard ativo respeitado em %s -> %s (%s)" % (chave[0], chave[1], motivo))
        else:
            falha("3", "guard ATIVO violado em %s -> %s: %s. O defeito está no guard ou no "
                       "esqueleto, e as duas hipóteses valem investigação"
                       % (chave[0], chave[1], motivo))

    nao_exercitados = sorted(ativos_declarados - exercitados)
    if nao_exercitados:
        sys.stdout.write("    LIMITE DECLARADO: %d guard(s) ativo(s) com predicado escrito "
                         "e NÃO exercitado (aresta fora da cadeia do esqueleto):\n"
                         % len(nao_exercitados))
        for de, para in nao_exercitados:
            sys.stdout.write("      - %s -> %s\n" % (de, para))

    # ============================================================================ passo 4
    sys.stdout.write("passo 4 — guards PENDENTES atravessados, registrados em GAPS.md\n")

    # As entradas da F4, da F5 e da F6 saíram desta tabela porque as lacunas delas
    # FECHARAM. A da F4: o estágio de planejamento deixou de ser fingido e as duas arestas
    # de saída de PLANNING estão [ativo]. A da F5: o estágio de aprovação deixou de ser
    # fingido — o stub-checkpoint.md foi deletado e a tranca mora na SAÍDA da sala de
    # espera. A da F6: o estágio de PR deixou de ser fingido — o stub-pr-description.md foi
    # deletado, a descrição, a revisão de diff e a triagem são artefatos reais dos
    # templates, e as QUATRO arestas do estágio estão [ativo]. Lacuna fechada não tem linha
    # no burndown.
    FINGIDO = {
        8: "fechamento fingido em stub-closeout.md, sem follow-up e sem retenção",
    }
    REGRA_PREVISTA = {
        8: "closeout-follow-ups-resolved",
    }

    linhas_gaps = []
    por_fase = {}
    for chave in atravessadas:
        dados = arestas.get(chave)
        if dados is None or dados[0] != "pendente":
            continue
        fase = dados[1]
        por_fase[fase] = por_fase.get(fase, 0) + 1
        linhas_gaps.append(
            "- [ ] %s -> %s · fingido: %s · fecha em: F%d · regra prevista: %s"
            % (chave[0], chave[1],
               FINGIDO.get(fase, "estágio inexistente nesta versão do schema"),
               fase, REGRA_PREVISTA.get(fase, "(a fase que fecha declara o id)")))

    if not linhas_gaps:
        falha("4", "a cadeia não atravessou nenhum guard pendente: ou o esqueleto deixou de "
                   "atravessar os estágios que ainda não existem, ou a máquina de estados "
                   "deixou de declará-los pendentes. Lacuna que desaparece sozinha é "
                   "lacuna não fechada")

    conteudo = []
    conteudo.append("# GAPS — lacunas atravessadas pelo esqueleto ambulante\n")
    conteudo.append("\n")
    conteudo.append("> **GERADO** por `checks/walking-skeleton.sh`. Não edite à mão: a "
                    "próxima execução sobrescreve.\n")
    conteudo.append(">\n")
    conteudo.append("> Este arquivo é **burndown**, não documentação. A partir da F4, o "
                    "gate de saída de cada fase\n")
    conteudo.append("> exige que as linhas daquela fase tenham **desaparecido** daqui: a "
                    "fase que entrega o estágio\n")
    conteudo.append("> tem de fazer este executor reclassificar a travessia de *fingida* "
                    "para *coberta*. Lacuna que\n")
    conteudo.append("> não some é fase que não terminou.\n")
    conteudo.append(">\n")
    conteudo.append("> A coluna `regra prevista` é **previsão do roteiro, não contrato**: "
                    "a fase que fecha a lacuna\n")
    conteudo.append("> declara o id definitivo no seu próprio catálogo.\n")
    conteudo.append("\n")
    conteudo.append("## Lacunas abertas\n")
    conteudo.append("\n")
    for linha in linhas_gaps:
        conteudo.append(linha + "\n")
    conteudo.append("\n")
    conteudo.append("## Por fase\n")
    conteudo.append("\n")
    conteudo.append("| Fase | Lacunas |\n")
    conteudo.append("|---|---|\n")
    for fase in sorted(por_fase):
        conteudo.append("| F%d | %d |\n" % (fase, por_fase[fase]))
    conteudo.append("| **total** | **%d** |\n" % len(linhas_gaps))
    texto_gaps = "".join(conteudo)

    anterior = None
    if os.path.isfile(GAPS):
        anterior = open(GAPS, encoding="utf-8").read()
    if modo == "check":
        if anterior != texto_gaps:
            falha("4", "GAPS.md em disco difere do que o executor geraria. Rode "
                       "checks/walking-skeleton.sh sem --check e comite o resultado")
        else:
            ok("GAPS.md em disco é idêntico ao gerado (%d lacunas)" % len(linhas_gaps))
    else:
        if anterior != texto_gaps:
            with open(GAPS, "w", encoding="utf-8") as fh:
                fh.write(texto_gaps)
            ok("GAPS.md escrito com %d lacunas" % len(linhas_gaps))
        else:
            ok("GAPS.md já atualizado (%d lacunas)" % len(linhas_gaps))
    for fase in sorted(por_fase):
        sys.stdout.write("      F%d: %d lacuna(s)\n" % (fase, por_fase[fase]))

    # ============================================================================ passo 5
    sys.stdout.write("passo 5 — achado esperado do esqueleto é SÓ de regra inexistente\n")
    if not os.path.isfile(MOTOR):
        falha("5", "framework/lint/check-artifacts.py ausente")
    else:
        proc = subprocess.run(
            [sys.executable, MOTOR, "--root", tmp, "--severity", "erro", "--json"],
            capture_output=True, text=True)
        try:
            achados = json.loads(proc.stdout) if proc.stdout.strip() else []
        except ValueError:
            achados = None
        if achados is None:
            falha("5", "o motor não emitiu JSON de achados (exit %d)" % proc.returncode)
        elif achados:
            falha("5", "o motor produziu %d achado(s) de regra JÁ EXISTENTE sobre o "
                       "esqueleto. Ou o esqueleto está errado, ou a regra está errada, e "
                       "as duas hipóteses valem investigação:" % len(achados))
            for a in achados:
                falha("5", "  %s em %s: %s" % (a.get("regra"), a.get("caminho"),
                                               str(a.get("mensagem"))[:160]))
        else:
            ok("zero achados de regra existente: as %d lacunas estão em GAPS.md, não na "
               "saída do lint" % len(linhas_gaps))

    # ============================================================================ passo 6
    sys.stdout.write("passo 6 — contenção: nenhum arquivo de framework/ cita o esqueleto\n")
    ocorrencias = []
    base_payload = os.path.join(root, "framework")
    for atual, dirs, nomes in os.walk(base_payload):
        dirs[:] = sorted(dirs)
        for nome in sorted(nomes):
            caminho = os.path.join(atual, nome)
            try:
                with open(caminho, "rb") as fh:
                    bruto = fh.read()
            except OSError:
                continue
            if b"\x00" in bruto:
                continue
            try:
                conteudo_arq = bruto.decode("utf-8")
            except UnicodeDecodeError:
                continue
            for n, linha in enumerate(conteudo_arq.splitlines(), 1):
                if "walking-skeleton" in linha:
                    ocorrencias.append("%s:%d"
                                       % (os.path.relpath(caminho, root), n))
    if ocorrencias:
        falha("6", "o payload cita o esqueleto ambulante, que é fixture descartável: %s. "
                   "Artefato sem trava que se torna o modelo que os filhos imitam ensina o "
                   "erro por few-shot" % ", ".join(ocorrencias))
    else:
        ok("grep walking-skeleton em framework/ = vazio")

    # ============================================================================ passo 7
    sys.stdout.write("passo 7 — stand-ins contidos e data de morte declarada\n")
    if not os.path.isdir(ESQUELETO):
        falha("7", "fixtures/walking-skeleton/ ausente")
    else:
        for nome in sorted(os.listdir(ESQUELETO)):
            if nome in ("README.md", "GAPS.md", "delivery-state.json"):
                continue
            if nome in ARTEFATOS_REAIS or any(nome.startswith(pre)
                                              for pre in PREFIXOS_REAIS):
                continue
            if not nome.startswith("stub-"):
                falha("7", "arquivo %r no esqueleto sem o prefixo literal 'stub-': "
                           "stand-in sem o prefixo é indistinguível de template" % nome)
        templates = os.path.join(root, "framework", "templates")
        if os.path.isdir(templates):
            vazados = [n for n in sorted(os.listdir(templates)) if n.startswith("stub-")]
            if vazados:
                falha("7", "stand-in virou template: %s em framework/templates/"
                           % ", ".join(vazados))
        if os.path.isfile(README):
            texto_readme = open(README, encoding="utf-8").read()
            if "F8" not in texto_readme or "DELETA" not in texto_readme:
                falha("7", "o README do esqueleto não declara a data de morte (a F8 DELETA "
                           "este diretório). Esqueleto que sobrevive ao exemplar real vira "
                           "segunda fonte de verdade")
            else:
                ok("README declara a data de morte: a F8 deleta o diretório")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

sys.stdout.write("\nwalking-skeleton: 7 passos executados · falhas: %d\n" % len(falhas))
for f in falhas:
    sys.stdout.write("  FALHOU %s\n" % f)
if falhas:
    sys.stdout.write("walking-skeleton: FAIL\n")
    raise SystemExit(1)
sys.stdout.write("walking-skeleton: PASS\n")
raise SystemExit(0)
PY
