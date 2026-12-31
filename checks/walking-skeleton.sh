#!/usr/bin/env bash
# AI SLDC Framework — prova de COMPOSIÇÃO da máquina de estados.
#
# Uso: checks/walking-skeleton.sh [--root <caminho-do-framework>] [--check]
#
#   --check   aceito e SEM EFEITO desde a v0.9.0. Ele existia porque este executor GERAVA
#             um burndown (fixtures/walking-skeleton/GAPS.md), e o modo --check conferia o
#             arquivo em disco contra o que seria gerado. O burndown FECHOU — nenhuma
#             aresta da máquina está [pendente] —, o arquivo deixou de existir, e a flag
#             fica aceita para não quebrar chamador antigo.
#
# ===================================================================== O ESQUELETO MORREU
# Até a v0.8.0 este executor lia um fixture descartável, fixtures/walking-skeleton/: uma
# entrega sintética com STAND-INS nos estágios que ainda não existiam, cada um com o prefixo
# literal `stub-` e uma data de morte declarada.
#
# A v0.9.0 entregou o último estágio que faltava — o fechamento — e o esqueleto cumpriu a
# função: fixtures/walking-skeleton/ foi DELETADO, e este executor passou a apontar para o
# EXEMPLAR REAL, framework/examples/exemplar-l4-completo/. O motivo é o de sempre:
# esqueleto que sobrevive ao exemplar real vira SEGUNDA FONTE DE VERDADE sobre a mesma
# coisa, e duas fontes sobre o mesmo contrato driftam.
#
# A diferença entre os dois não é de qualidade, é de natureza: o esqueleto tinha stand-ins
# SEM TRAVA, e no exemplar todo artefato é real, nasce de template do payload e passa o lint
# em severidade `erro`.
#
# POR QUE ESTE EXECUTOR CONTINUA EXISTINDO
# Porque a pergunta dele é outra. O lint governa a CONFORMIDADE de cada artefato; este
# executor governa a COMPOSIÇÃO: cada guard [ativo] que a cadeia atravessa é respeitado
# NAQUELE PONTO dela. Guards escritos em cinco fases diferentes se encontram aqui, e guard
# que contradiz outro aparece no dia em que os dois se encontram.
#
# DIVISÃO COM framework/lint/check-examples.sh: aquele responde "o exemplar é conforme como
# alvo de few-shot?"; este responde "a máquina de estados se sustenta ao longo dele?". Os
# dois rodam o mesmo motor sobre o mesmo exemplar, e isso é deliberado — não é a mesma
# REGRA em dois lugares, é o mesmo EXECUTOR consumido por gates com perguntas diferentes.
#
# SETE PASSOS. TODOS correm SEMPRE; o exit code agrega. Nenhum passo fica atrás de
# "if falhou_antes".
#
# LIMITE DECLARADO: o passo 3 só exercita o predicado dos guards que a cadeia do exemplar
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
ORACULO = os.path.join(root, "fixtures", "oracles", "issue-oracle.sh")
CADEIAS = os.path.join(root, "fixtures", "rules", "state", "chain")
# O alvo é o EXEMPLAR REAL. Era fixtures/walking-skeleton/ até a v0.8.0 — ver o cabeçalho.
EXEMPLAR = os.path.join(root, "framework", "examples", "exemplar-l4-completo")
ENTREGA_REL = os.path.join(".ai", "deliveries", "FEATURE-001")
ESTADO = os.path.join(EXEMPLAR, ENTREGA_REL, "delivery-state.json")
README = os.path.join(EXEMPLAR, "README.md")
# O esqueleto que morreu. Nenhum arquivo do repositório pode citá-lo: o passo 6 prova a
# morte, e é a mesma trava de contenção que antes impedia o payload de citar o fixture.
ESQUELETO_MORTO = os.path.join("fixtures", "walking-skeleton")

# NÃO EXISTE MAIS LISTA DE ARTEFATO REAL, e a ausência dela é o fato que a v0.9.0 produziu.
#
# Até a v0.8.0 este executor mantinha duas listas: os artefatos REAIS do esqueleto (nascidos
# de template do payload) e, por exclusão, os STAND-INS — tudo o que não estava nelas tinha
# de carregar o prefixo literal `stub-`. A divisão existia porque havia estágio do ciclo que
# o framework ainda não entregava, e o esqueleto o fingia.
#
# O fechamento foi o último, e com ele a divisão perdeu o objeto: no exemplar TODO artefato é
# real. O passo 7 deixou de confrontar duas listas e passou a provar a coisa mais simples e
# mais forte: nenhum stand-in sobrevive em lugar nenhum do repositório.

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
    falha("0", "estado do exemplar ausente: %s"
               % os.path.relpath(ESTADO, root).replace(os.sep, "/"))
else:
    try:
        with open(ESTADO, encoding="utf-8") as fh:
            estado = json.load(fh)
    except Exception as exc:
        falha("0", "estado do exemplar ilegível: %s: %s" % (exc.__class__.__name__, exc))

# ===================================================== a árvore JÁ é canônica: sem cópia
# O esqueleto morava PLANO em fixtures/walking-skeleton/, e este executor materializava a
# forma canônica (.ai/deliveries/<id>/) num diretório temporário para que o motor de lint e
# o verify.sh encontrassem o estado. O exemplar é um fragmento de repositório filho DE
# VERDADE: ele já está na forma canônica, e a cópia temporária deixou de ter função.
#
# A diferença não é de conveniência. A cópia existia para dar ao fixture a aparência de uma
# instalação; aqui a árvore avaliada é a árvore versionada, e o que o executor afere é o
# arquivo que qualquer pessoa abre no repositório.
tmp = EXEMPLAR
destino = os.path.join(EXEMPLAR, ENTREGA_REL)
if not os.path.isdir(destino):
    falha("0", "diretório da entrega do exemplar ausente: %s"
               % os.path.relpath(destino, root).replace(os.sep, "/"))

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
    sys.stdout.write("passo 1 — cadeia sem buraco: verify.sh sobre o exemplar\n")
    if os.path.isfile(VERIFY):
        # O ORÁCULO DE ISSUE É DECLARADO. A camada 2b confere a EXISTÊNCIA da issue de cada
        # follow-up obrigatório, e as issues do exemplar são sintéticas: sem o oráculo, este
        # passo dependeria de rede e de uma issue que alguém pode fechar. O verify.sh imprime
        # a substituição no veredito da camada, em toda execução — oráculo substituído e não
        # dito seria a via de evasão.
        cmd = ["bash", VERIFY, "--root", tmp, "--gh", "presente"]
        if os.path.isfile(ORACULO):
            cmd += ["--issue-oracle", "bash " + ORACULO]
        else:
            falha("1", "fixtures/oracles/issue-oracle.sh ausente: sem o oráculo declarado "
                       "a camada 2b sobre o exemplar dependeria de rede")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            falha("1", "verify.sh reprovou o exemplar (exit %d)" % proc.returncode)
            for linha in proc.stdout.splitlines():
                if "achado" in linha:
                    falha("1", "  " + linha.strip())
        else:
            executadas = [l.strip() for l in proc.stdout.splitlines()
                          if "EXECUTADA" in l]
            ok("verify.sh verde sobre o exemplar · %d camada(s) relatada(s)"
               % len(executadas))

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
        falha("2", "README.md do exemplar ausente: sem ele nenhum ramo alternativo "
                   "pode ser justificado")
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
                   "alternativo no README do exemplar" % e)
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
                   if isinstance(d, dict) and d.get("status") in PRONTA]
        if not prontas:
            return False, "nenhuma task com status em ready ou além"
        # A fronteira da task é a linha dela na tabela `## Fatias` (planning.md, ou
        # intake.md no Level 2). O guard lê a LINHA, não só o campo do estado.
        texto = ""
        for nome in ("planning.md", "intake.md"):
            caminho = os.path.join(destino, nome)
            if os.path.isfile(caminho):
                with open(caminho, encoding="utf-8") as fh:
                    texto += fh.read()
        com_linha, sem_linha = [], []
        for tid in sorted(prontas):
            if re.search(r"^\|\s*`?%s`?\s*\|" % re.escape(tid), texto, re.M):
                com_linha.append(tid)
            else:
                sem_linha.append(tid)
        if not com_linha:
            return False, ("task(s) em ready ou além e SEM linha na tabela de fatias: %s — o "
                           "guard exige a fronteira da task, não só o campo do estado"
                           % ", ".join(sem_linha))
        return True, "tasks em ready ou além e linha de fatia em disco: %s" % ", ".join(com_linha)


    def checkpoints_de(st):
        c = st.get("human_checkpoints") if isinstance(st, dict) else None
        if not isinstance(c, dict):
            return []
        return [(cid, c[cid]) for cid in sorted(c) if isinstance(c[cid], dict)]

    def guard_sala_de_espera(st):
        """Entrada em WAITING_HUMAN_CHECKPOINT.

        LIMITE DESTE EXECUTOR, e ele vale para TODO predicado aqui: o estado do exemplar é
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
        # O esqueleto ambulante afere que o artefato que a declaração afirma EXISTE.
        if not os.path.isfile(os.path.join(destino, "planning.md")):
            return False, ("artifacts.spec = done e planning.md não existe no diretório da "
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

        A detecção de `gh` NÃO é feita aqui: este executor não pode ter veredito
        que depende da máquina que o roda. O predicado exige a âncora em Level 3+ SEMPRE,
        que é a leitura mais estrita das duas — se o exemplar passa na estrita, passa na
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
        convencimento. A cadeia do exemplar é um caminho feliz e não atravessa esta
        aresta — ela aparece na lista de guards ativos NÃO exercitados, que o executor
        imprime em vez de fingir cobertura."""
        rejeitados = [cid for cid, item in checkpoints_de(st)
                      if item.get("status") == "rejected"]
        if rejeitados:
            return True, "checkpoint rejeitado: %s" % ", ".join(rejeitados)
        return False, ("nenhum checkpoint em rejected: BLOCKED por esta aresta exige "
                       "rejeição registrada, não ausência de resposta")

    # `ready` e tudo depois no enum de task. O esqueleto lê o estado FINAL do exemplar, em
    # que a task já passou de `ready`: a prontidão é "foi declarada pronta", e a única task
    # que não foi é a `pending`. É a mesma leitura de slice-row-exists no motor.
    PRONTA = ("ready", "blocked", "in_progress", "done", "reviewing", "changes_requested")

    def dependencias_da_linha(tid):
        """{TASK} da coluna 'Depende de' (sétima) da linha de fatia de `tid`, ou None."""
        for nome in ("planning.md", "intake.md"):
            caminho = os.path.join(destino, nome)
            if not os.path.isfile(caminho):
                continue
            with open(caminho, encoding="utf-8") as fh:
                for linha in fh.read().splitlines():
                    celulas = [c.strip() for c in linha.strip().strip("|").split("|")]
                    if len(celulas) >= 7 and re.findall(r"\bTASK-\w+", celulas[0]) == [tid]:
                        return set(re.findall(r"\bTASK-\w+", celulas[6])) - {tid}
        return None

    def guard_implementar(st):
        # A dependência mora na coluna 'Depende de' da linha de fatia: o estado só guarda o
        # status (DEC-012, parte 4).
        tarefas = tasks_de(st)
        for tid in sorted(tarefas):
            d = tarefas[tid]
            if not isinstance(d, dict) or d.get("status") not in PRONTA:
                continue
            deps = dependencias_da_linha(tid)
            if deps is None:
                return False, "task %s em ready ou além e SEM linha de fatia em disco" % tid
            pendentes = [b for b in deps
                         if not (isinstance(tarefas.get(b), dict)
                                 and tarefas[b].get("status") == "done")]
            if pendentes:
                continue
            return True, "task %s em ready ou além e as da coluna 'Depende de' em done" % tid
        return False, "nenhuma task em ready ou além com todas as da coluna 'Depende de' em done"

    def guard_verificar(st):
        # A verificação da task é a seção `## Verificação — TASK-NNN` no MESMO arquivo da
        # tabela de fatias (planning.md, ou intake.md no Level 2).
        alvos = [n for n in ("planning.md", "intake.md")
                 if os.path.isfile(os.path.join(destino, n))]
        com_secao = []
        for n in alvos:
            with open(os.path.join(destino, n), encoding="utf-8") as fh:
                if re.search(r"^## Verifica[çc][ãa]o\b.*TASK-\d{3}", fh.read(), re.M):
                    com_secao.append(n)
        if not com_secao:
            return False, ("nenhuma seção '## Verificação — TASK-NNN' em planning.md nem em "
                           "intake.md: o guard exige a verificação EXISTENTE")
        proc = subprocess.run(
            [sys.executable, MOTOR, "--root", tmp, "--severity", "erro", "--json"],
            capture_output=True, text=True)
        try:
            achados = json.loads(proc.stdout) if proc.stdout.strip() else []
        except ValueError:
            return False, "o motor não emitiu JSON ao avaliar a verificação"
        sujos = [a for a in achados if isinstance(a, dict)
                 and str(a.get("regra", a.get("rule", ""))).startswith("report-")
                 and os.path.basename(str(a.get("caminho", ""))) in com_secao]
        if sujos:
            return False, ("a verificação existe e NÃO está preenchida: %s"
                           % "; ".join(str(a.get("mensagem"))[:120] for a in sujos))
        return True, "verificação em %s existe e passa limpo no lint" % ", ".join(com_secao)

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
            # O guard afere que o registro de revisão EXISTE em disco.
            nome = "review-record-%s.md" % pid
            if not os.path.isfile(os.path.join(destino, nome)):
                return False, ("%s não existe no diretório da entrega: o guard exige a "
                               "descrição produzida a partir do template, não o campo do "
                               "estado dizendo que ela existe" % nome)
            declaradas = item.get("tasks")
            if not isinstance(declaradas, list) or not declaradas:
                return False, "%s sem a lista de tasks: prs.%s.tasks é a fronteira do PR" % (pid, pid)
            for tid in declaradas:
                d = tarefas.get(tid)
                if not isinstance(d, dict) or d.get("status") != "done":
                    return False, ("%s declara a task %r, que não está em done" % (pid, tid))
        return True, ("registro de revisão em disco e tasks em done: %s"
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
            nome = "review-record-%s.md" % pid
            if not os.path.isfile(os.path.join(destino, nome)):
                return False, "%s não existe no diretório da entrega" % nome
            caminho = os.path.join(destino, nome)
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
        return True, ("triagem em disco com recomendação registrada para %s"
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

    FOLLOWUP_RESOLVIDOS = ("tracked", "done", "cancelled")
    RETENTION_STRATEGY_PENDENTE = "pending"

    def followups_de(st):
        f = st.get("follow_ups") if isinstance(st, dict) else None
        if not isinstance(f, dict):
            return []
        return [(fid, f[fid]) for fid in sorted(f) if isinstance(f[fid], dict)]

    def _obrigatorio_fu(item):
        """Default TRUE. Ausência conta como obrigatório, e coerção NÃO dispensa."""
        return item.get("required_before_closeout") is not False

    def _aberto_fu(item):
        """Status fora dos três resolvidos conta como ABERTO: é o ramo fail-closed, e o
        campo é escrito pelo avaliado."""
        valor = item.get("status")
        return not (isinstance(valor, str) and valor in FOLLOWUP_RESOLVIDOS)

    def guard_abrir_closeout(st):
        """MERGED_OR_ACCEPTED -> CLOSEOUT.

        Era [pendente: F8]. A conjunção inteira passou a ser verificável porque a segunda
        metade — follow-ups LEVANTADOS — ganhou o campo que a carrega. `follow_ups: {}` é a
        declaração 'levantei e não encontrei nenhum'; a AUSÊNCIA do bloco é a ausência do
        levantamento, e ausência que dispensaria um gate conta como presente e
        obrigatória."""
        tarefas = tasks_de(st)
        if not tarefas:
            return False, "nenhuma task declarada: não há entrega integrada a fechar"
        pendentes = [t for t, d in tarefas.items()
                     if not isinstance(d, dict) or d.get("status") != "done"]
        if pendentes:
            return False, ("task(s) fora de done: %s" % ", ".join(sorted(pendentes)))
        itens = prs_de(st)
        if not itens:
            return False, "nenhum PR declarado em prs{}: não há integração a fechar"
        nao_integrados = [pid for pid, item in itens
                          if item.get("status") not in ("merged", "closed")]
        if nao_integrados:
            return False, ("PR(s) fora de merged/closed: %s"
                           % ", ".join(sorted(nao_integrados)))
        if "follow_ups" not in st:
            return False, ("bloco follow_ups AUSENTE: `{}` é a declaração de que o "
                           "levantamento aconteceu e não achou nada; a ausência do bloco é "
                           "a ausência do levantamento")
        if not isinstance(st.get("follow_ups"), dict):
            return False, ("follow_ups veio como %s, esperado objeto"
                           % type(st.get("follow_ups")).__name__)
        return True, ("tasks e PRs integrados, e follow_ups declarado com %d item(ns)"
                      % len(followups_de(st)))

    def guard_fechar(st):
        """CLOSEOUT -> DONE.

        Três pernas CONJUNTIVAS: nenhum follow-up obrigatório aberto, estratégia de retenção
        decidida, e o registro de auditoria EXISTINDO em disco. A terceira é a ordem da
        retenção: nada é removido antes de o registro existir, porque a remoção é
        irreversível e o registro é a única coisa que sobrevive a ela."""
        abertos = [fid for fid, item in followups_de(st)
                   if _obrigatorio_fu(item) and _aberto_fu(item)]
        if abertos:
            return False, ("follow-up(s) obrigatório(s) em aberto: %s — o ramo válido daqui "
                           "é BLOCKED_BY_REQUIRED_FOLLOW_UP, e entrega que fecha com dívida "
                           "obrigatória aberta fecha mentindo" % ", ".join(abertos))
        retencao = st.get("artifact_retention")
        if not isinstance(retencao, dict):
            return False, ("artifact_retention veio como %s, esperado objeto: retenção não "
                           "decidida não é retenção aplicada"
                           % type(retencao).__name__)
        estrategia = retencao.get("strategy")
        if not isinstance(estrategia, str) or not estrategia.strip() \
                or estrategia == RETENTION_STRATEGY_PENDENTE:
            return False, ("artifact_retention.strategy = %r: `pending` é a estratégia não "
                           "decidida, e o guard exige a decisão" % estrategia)
        caminho = retencao.get("audit_record_path")
        if not isinstance(caminho, str) or not caminho.strip():
            return False, ("artifact_retention.audit_record_path = %r: sem o registro de "
                           "auditoria a entrega fecha sem deixar rastro auditável"
                           % caminho)
        absoluto = os.path.join(EXEMPLAR, caminho.replace("/", os.sep))
        if not os.path.isfile(absoluto):
            return False, ("audit_record_path aponta para %r, que NÃO existe em disco: "
                           "caminho declarado e arquivo ausente é o registro que ninguém "
                           "gravou" % caminho)
        return True, ("nenhum follow-up obrigatório aberto, estratégia %r e registro de "
                      "auditoria em disco" % estrategia)

    def guard_bloqueio_por_followup(st):
        """CLOSEOUT -> BLOCKED_BY_REQUIRED_FOLLOW_UP.

        O ramo oposto do anterior, e é por isso que ele é guard e não observação: a entrega
        que tem dívida obrigatória aberta tem UM destino, e ele não é DONE."""
        abertos = [fid for fid, item in followups_de(st)
                   if _obrigatorio_fu(item) and _aberto_fu(item)]
        if abertos:
            return True, ("follow-up(s) obrigatório(s) em aberto: %s"
                          % ", ".join(abertos))
        return False, ("nenhum follow-up obrigatório em aberto: bloquear o fechamento por "
                       "esta aresta exige a dívida registrada, não a suspeita dela")

    def guard_sai_do_bloqueio_por_followup(st):
        """BLOCKED_BY_REQUIRED_FOLLOW_UP -> CLOSEOUT.

        A condição de saída é VERIFICÁVEL, e é a correção central desta versão: todo
        follow-up obrigatório em `tracked` com `backlog_ref` preenchido.

        A EXISTÊNCIA da issue NÃO é aferida aqui, e o limite é o mesmo de `gh` no guard da
        sala de espera: este executor não pode ter veredito que depende da máquina que o
        roda. Quem confere a existência é a camada 2b de framework/metrics/verify.sh, com
        achado próprio e com oráculo declarado — e o passo 1 deste executor a roda."""
        obrigatorios = [(fid, item) for fid, item in followups_de(st)
                        if _obrigatorio_fu(item)]
        if not obrigatorios:
            return False, ("nenhum follow-up obrigatório declarado: sair deste bloqueio "
                           "exige a dívida que o causou")
        for fid, item in obrigatorios:
            if item.get("status") not in FOLLOWUP_RESOLVIDOS:
                return False, ("follow-up obrigatório %s com status %r: exigido `tracked`, "
                               "`done` ou `cancelled`" % (fid, item.get("status")))
            if item.get("status") != "tracked":
                continue
            ancora = item.get("backlog_ref")
            if not isinstance(ancora, str) or not ancora.strip():
                return False, ("follow-up %s declara `tracked` e backlog_ref = %r: "
                               "`tracked` significa rastreado FORA deste arquivo, e sem a "
                               "referência ele é um follow-up aberto com outro nome"
                               % (fid, ancora))
        return True, ("todo follow-up obrigatório resolvido, com âncora nos `tracked`: %s"
                      % ", ".join(fid for fid, _i in obrigatorios))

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
        ("MERGED_OR_ACCEPTED", "CLOSEOUT"): guard_abrir_closeout,
        ("CLOSEOUT", "DONE"): guard_fechar,
        ("CLOSEOUT", "BLOCKED_BY_REQUIRED_FOLLOW_UP"): guard_bloqueio_por_followup,
        ("BLOCKED_BY_REQUIRED_FOLLOW_UP", "CLOSEOUT"): guard_sai_do_bloqueio_por_followup,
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
                       "exemplar, e as duas hipóteses valem investigação"
                       % (chave[0], chave[1], motivo))

    nao_exercitados = sorted(ativos_declarados - exercitados)
    if nao_exercitados:
        sys.stdout.write("    LIMITE DECLARADO: %d guard(s) ativo(s) com predicado escrito "
                         "e NÃO exercitado (aresta fora da cadeia do exemplar):\n"
                         % len(nao_exercitados))
        for de, para in nao_exercitados:
            sys.stdout.write("      - %s -> %s\n" % (de, para))

    # ============================================================================ passo 4
    sys.stdout.write("passo 4 — o burndown FECHOU: nenhuma aresta pendente de fase futura\n")

    # ===================================================================== O QUE MUDOU AQUI
    # Até a v0.8.0 este passo GERAVA um burndown: fixtures/walking-skeleton/GAPS.md, com uma
    # linha por aresta [pendente: F<N>] que a cadeia atravessava fingindo o estágio. O gate de
    # saída de cada fase exigia que as linhas daquela fase tivessem DESAPARECIDO.
    #
    # A v0.9.0 fechou as quatro últimas — as do fechamento —, e com elas o burndown fechou:
    # NENHUMA aresta da máquina está [pendente]. O arquivo deixou de existir, e este passo
    # deixou de escrever: ele passou a provar o inverso, que é a condição terminal.
    #
    # E a inversão é necessária, não cosmética. O passo antigo FALHAVA quando não encontrava
    # lacuna nenhuma — "lacuna que desaparece sozinha é lacuna não fechada" —, porque até
    # então a ausência de lacuna só podia significar que a cadeia parou de atravessar os
    # estágios inexistentes, ou que a máquina parou de declará-los pendentes. Agora a
    # ausência tem uma terceira causa, e ela é a verdadeira: não existe mais estágio
    # inexistente. Manter o passo como estava reprovaria o gate justamente por ele ter sido
    # cumprido.
    pendentes_na_maquina = sorted(k for k, v in arestas.items() if v[0] == "pendente")
    if pendentes_na_maquina:
        for de, para in pendentes_na_maquina:
            fase = arestas[(de, para)][1]
            falha("4", "a máquina de estados declara %s -> %s como [pendente: F%s] e o "
                       "burndown desta versão está FECHADO: ou a aresta voltou a ser "
                       "pendente, ou a marca ficou para trás numa fase que a entregou"
                       % (de, para, fase))
    else:
        ok("nenhuma das %d arestas está [pendente: F<N>]: o burndown fechou"
           % len(arestas))

    # O arquivo do burndown NÃO pode ressuscitar em lugar nenhum. GAPS.md sobrevivente é um
    # documento que lista lacunas fechadas e se apresenta como aberto — pior que ausente,
    # porque tem a aparência de rastro vivo.
    sobreviventes = []
    for atual, dirs, nomes in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for nome in sorted(nomes):
            if nome == "GAPS.md":
                sobreviventes.append(
                    os.path.relpath(os.path.join(atual, nome), root).replace(os.sep, "/"))
    if sobreviventes:
        falha("4", "burndown fechado e GAPS.md ainda em disco: %s. Arquivo que lista "
                   "lacunas fechadas e se apresenta como aberto é pior que arquivo ausente"
                   % ", ".join(sobreviventes))
    else:
        ok("nenhum GAPS.md sobrevivente no repositório")

    # ============================================================================ passo 5
    sys.stdout.write("passo 5 — o exemplar não produz achado de regra existente\n")
    if not os.path.isfile(MOTOR):
        falha("5", "framework/lint/check-artifacts.py ausente")
    else:
        proc = subprocess.run(
            [sys.executable, MOTOR, "--root", tmp, "--severity", "erro",
             "--gh", "ausente", "--json"],
            capture_output=True, text=True)
        try:
            achados = json.loads(proc.stdout) if proc.stdout.strip() else []
        except ValueError:
            achados = None
        if achados is None:
            falha("5", "o motor não emitiu JSON de achados (exit %d)" % proc.returncode)
        elif achados:
            falha("5", "o motor produziu %d achado(s) sobre o exemplar. Ou o exemplar está "
                       "errado, ou a regra está errada, e as duas hipóteses valem "
                       "investigação:" % len(achados))
            for a in achados:
                falha("5", "  %s em %s: %s" % (a.get("regra"), a.get("caminho"),
                                               str(a.get("mensagem"))[:160]))
        else:
            # Até a v0.8.0 este passo terminava dizendo "as N lacunas estão em GAPS.md, não
            # na saída do lint": havia estágio fingido, e o burndown era o lugar honesto de
            # registrá-lo. Não há mais lacuna, e por isso não há mais essa frase.
            ok("zero achados: não há lacuna a registrar em lugar nenhum")

    # ============================================================================ passo 6
    sys.stdout.write("passo 6 — o esqueleto ambulante MORREU: nenhum EXECUTOR o lê\n")

    # A trava de contenção MUDOU DE OBJETO, e a mudança é o fato.
    #
    # Até a v0.8.0 ela protegia o payload do fixture: `framework/` não podia citar
    # fixtures/walking-skeleton/, porque stand-in sem trava que se torna o modelo que os
    # filhos imitam ensina o erro por few-shot.
    #
    # O fixture foi DELETADO, e a trava passou a provar a morte: o diretório não existe, e
    # NENHUM EXECUTOR o lê. Executor que abre um caminho inexistente não falha ruidosamente
    # — ele devolve "nada encontrado", que é a aparência de conformidade sobre verificação
    # nenhuma. Foi assim que a camada 2 do verify.sh virou código morto na linhagem de
    # origem.
    #
    # ESCOPO DECLARADO, e ele é estreito de propósito: `checks/`, `framework/lint/`,
    # `framework/metrics/` e `.github/` — os lugares onde uma referência a caminho é
    # LEITURA. Prosa que NARRA a morte fica deliberadamente fora: o CHANGELOG registra que o
    # diretório foi deletado, o README do exemplar explica por que o executor foi
    # repontado, e o HANDOFF conta a história. Proibir a narrativa apagaria o rastro da
    # remoção — e rastro apagado é exatamente o que o arquivo morto desta versão existe
    # para evitar. A distinção entre ponteiro vivo e menção histórica não é decidível por
    # grep, então ela é feita por ESCOPO DE DIRETÓRIO, declarado aqui.
    #
    # Este próprio arquivo é a exceção nomeada dentro do escopo: o cabeçalho e estes
    # comentários citam o caminho morto para explicar a morte.
    ESCOPO_DE_EXECUTOR = (
        os.path.join("checks", ""),
        os.path.join("framework", "lint", ""),
        os.path.join("framework", "metrics", ""),
        os.path.join(".github", ""),
    )
    EU = os.path.join("checks", "walking-skeleton.sh").replace(os.sep, "/")
    CAMINHO_MORTO = ESQUELETO_MORTO.replace(os.sep, "/")

    if os.path.isdir(os.path.join(root, ESQUELETO_MORTO)):
        falha("6", "%s ainda existe em disco: o esqueleto ambulante tinha data de morte "
                   "declarada nesta versão, e esqueleto que sobrevive ao exemplar real vira "
                   "segunda fonte de verdade sobre o mesmo contrato" % CAMINHO_MORTO)
    else:
        ok("%s não existe: o esqueleto morreu" % CAMINHO_MORTO)

    ocorrencias = []
    for prefixo in ESCOPO_DE_EXECUTOR:
        base = os.path.join(root, prefixo)
        if not os.path.isdir(base):
            continue
        for atual, dirs, nomes in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d != ".git")
            for nome in sorted(nomes):
                caminho = os.path.join(atual, nome)
                rel = os.path.relpath(caminho, root).replace(os.sep, "/")
                if rel == EU:
                    continue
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
                    if CAMINHO_MORTO in linha:
                        ocorrencias.append("%s:%d" % (rel, n))
    if ocorrencias:
        falha("6", "executor lê o diretório morto %s: %s. Executor que abre caminho "
                   "inexistente devolve 'nada encontrado' em vez de falhar, e isso é a "
                   "aparência de conformidade sobre verificação nenhuma"
                   % (CAMINHO_MORTO, ", ".join(ocorrencias)))
    else:
        ok("nenhum executor de checks/, framework/lint/, framework/metrics/ ou .github/ "
           "lê %s (fora deste arquivo)" % CAMINHO_MORTO)

    # ============================================================================ passo 7
    sys.stdout.write("passo 7 — nenhum stand-in sobrevive em lugar nenhum\n")

    # O passo 7 era o CONFRONTO DE DUAS LISTAS: os artefatos reais do esqueleto e, por
    # exclusão, os stand-ins — tudo o que não estava nas listas tinha de carregar o prefixo
    # literal `stub-`. A divisão existia porque havia estágio do ciclo que o framework ainda
    # não entregava, e o esqueleto o fingia.
    #
    # O fechamento era o último, e com ele a divisão perdeu o objeto. O passo passou a provar
    # a coisa mais simples e mais forte: NENHUM stand-in sobrevive, em nenhum diretório. É a
    # asserção que o confronto de listas nunca podia fazer, porque ela nega a existência da
    # categoria em vez de contê-la.
    stand_ins = []
    for atual, dirs, nomes in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for nome in sorted(nomes):
            if nome.startswith("stub-"):
                stand_ins.append(
                    os.path.relpath(os.path.join(atual, nome), root).replace(os.sep, "/"))
    if stand_ins:
        falha("7", "stand-in sobrevivente: %s. Todo estágio do ciclo de entrega existe nesta "
                   "versão, e stand-in sem estágio para fingir é artefato sem trava à espera "
                   "de ser confundido com template" % ", ".join(stand_ins))
    else:
        ok("nenhum arquivo com o prefixo literal 'stub-' no repositório")

    # O que o stub nunca pode ter se tornado: template. A asserção sobrevive à morte do
    # esqueleto porque ela é sobre o PAYLOAD, não sobre o fixture.
    templates = os.path.join(root, "framework", "templates")
    if os.path.isdir(templates):
        vazados = [n for n in sorted(os.listdir(templates)) if n.startswith("stub-")]
        if vazados:
            falha("7", "stand-in virou template: %s em framework/templates/"
                       % ", ".join(vazados))
        else:
            ok("framework/templates/ sem nenhum arquivo 'stub-'")

    # E o README do exemplar declara que ele SUBSTITUIU o esqueleto. Sem essa linha, quem
    # abrir o exemplar daqui a seis meses não sabe por que o executor de composição aponta
    # para framework/examples/ em vez de para um fixture.
    if not os.path.isfile(README):
        falha("7", "README.md do exemplar ausente")
    else:
        texto_readme = open(README, encoding="utf-8").read()
        if "SUBSTITUIU o esqueleto" not in texto_readme:
            falha("7", "o README do exemplar não declara que ele SUBSTITUIU o esqueleto "
                       "ambulante: sem a linha, a troca de alvo deste executor fica sem "
                       "explicação em disco")
        else:
            ok("README do exemplar declara a substituição do esqueleto")
finally:
    # NADA a remover: `tmp` é o próprio exemplar versionado, e não um diretório temporário.
    # O `shutil.rmtree(tmp)` que existia aqui apagaria framework/examples/ inteiro — e é
    # exatamente o tipo de linha que sobrevive a um repontamento de caminho sem ninguém
    # notar, porque ela não falha: ela funciona, destruindo o alvo.
    pass

sys.stdout.write("\nwalking-skeleton: 7 passos executados sobre o exemplar · "
                 "falhas: %d\n" % len(falhas))
for f in falhas:
    sys.stdout.write("  FALHOU %s\n" % f)
if falhas:
    sys.stdout.write("walking-skeleton: FAIL\n")
    raise SystemExit(1)
sys.stdout.write("walking-skeleton: PASS\n")
raise SystemExit(0)
PY
