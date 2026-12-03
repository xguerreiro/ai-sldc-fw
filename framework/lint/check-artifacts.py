#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI SLDC Framework — motor de lint dos artefatos do repositório filho.

Python 3 da stdlib. Nenhuma dependência instalável.

Uso:
  check-artifacts.py [--root DIR] [--severity aviso|erro]
                     [--repo-class-severity aviso|erro] [--json]
  check-artifacts.py --print-rules

A tabela RULES abaixo é a LISTA CANÔNICA do que este motor executa, exposta por
--print-rules e confrontada com framework/lint/rules.yaml NOS DOIS SENTIDOS pelo
check 5 de framework/lint/validate-source.sh.

Invariantes de implementação, cada um vindo de defeito real medido:

  * Fail-closed em forma não compreendida. Entrada que o leitor não entende é achado de
    erro, com o lugar e o motivo. Nunca "ausência de achado".
  * Nenhum achado destrói outro. Erro ao avaliar um arquivo é capturado, vira achado, e a
    avaliação continua nos demais. Na origem, um campo com tipo errado levantava TypeError
    e DESCARTAVA todos os achados já acumulados: fail-closed no exit code, zero linhas
    impressas, e com duas entregas no repositório a outra perdia o diagnóstico dela.
  * Tipo inesperado é achado, não exceção. Verifique o tipo antes de iterar, indexar ou
    chamar str().
  * Falsy não é ausente. 0, false, [], {} e "" são valores PRESENTES. Só None e chave
    ausente são ausência — e, para campo que dispensa gate, ausência conta como
    obrigatório.
  * Coerção nunca dispensa. Dispensa de gate só vale com o valor literal declarado.
  * Placeholder não é valor. MAS uma URL entre <> NÃO é placeholder: autolink markdown
    (<https://github.com/...>) é âncora válida, e tratá-lo como ausente é falso-positivo
    que empurra o agente a NÃO registrar a evidência real.
  * UTF-8 explícito na leitura; arquivo que não decodifica é achado com id próprio.
"""

import argparse
import json
import os
import re
import sys

# --------------------------------------------------------------------- tabela canônica
# id da regra -> classe. Classe governa a severidade efetiva (ver severidade_efetiva).
RULES = {
    "template-no-na": "portada_aviso",
    "id-format": "portada",
    "task-card-allowed-files": "contrato_novo",
    "task-card-verification": "contrato_novo",
    "task-card-out-of-scope": "contrato_novo",
    "report-baseline": "contrato_novo",
    "report-diff-planned-vs-real": "contrato_novo",
    "context-summary-section": "contrato_novo",
    "context-summary-file-forbidden": "contrato_novo",
    "context-pattern-evidence": "contrato_novo",
    "context-debt-alternative": "contrato_novo",
    "agents-managed-block": "contrato_novo",
    "agents-local-filled": "contrato_novo",
    "no-framework-files-in-ai": "contrato_novo",
    "file-encoding-utf8": "contrato_novo",
    "delivery-json-shape": "contrato_novo",
    "state-form-comprehensible": "contrato_novo",
    "state-required-fields": "contrato_novo",
    "state-status-enum": "contrato_novo",
    "state-level-valid": "contrato_novo",
    "state-final-status-enum": "contrato_novo",
    "state-final-status-coherent": "contrato_novo",
    "state-schema-current": "contrato_novo",
    "state-canonical-location": "contrato_novo",
    "task-status-enum": "contrato_novo",
    "state-transition-registered": "contrato_novo",
}

# --------------------------------------------------- classe de ISENÇÃO POR ESTADO DA ENTREGA
# id da regra -> progressao | integridade. Ver .ai/agent/registry.md.
#
#   progressao  — a regra existe para impedir que a entrega AVANCE sem gate. Entrega
#                 fechada ou congelada não avança, então a regra silencia nela.
#   integridade — NUNCA silencia. Enum inválido, forma incompreensível e coerência de
#                 final_status não deixam de ser defeito porque a entrega fechou.
#
# AUSÊNCIA SIGNIFICA integridade. É o default fail-closed: uma regra nova que esquecer de
# se declarar NÃO ganha isenção de graça. Na origem, trocar um único campo
# (final_status: null -> frozen) silenciava SEIS travas de uma vez, com o status ainda em
# IMPLEMENTING_TASK, porque o campo que concede isenção era lido antes dos campos que
# dizem se o arquivo faz sentido.
ISENCAO_PADRAO = "integridade"
RULES_ISENCAO = {
    "state-form-comprehensible": "integridade",
    "state-required-fields": "integridade",
    "state-status-enum": "integridade",
    "state-level-valid": "integridade",
    "state-final-status-enum": "integridade",
    "state-final-status-coherent": "integridade",
    "state-schema-current": "integridade",
    "state-canonical-location": "integridade",
    "task-status-enum": "integridade",
    "state-transition-registered": "integridade",
}

# --------------------------------------------------------------------------- constantes
MARKER_START = "<!-- aisldc:managed:start -->"
MARKER_END = "<!-- aisldc:managed:end -->"

# Enum de propriedade de .ai/agent/registry.md. O motor NÃO redeclara o vocabulário por
# conveniência: o check 5 confronta cada valor desta constante com o registry.
CONTEXT_PATTERN_STATUS = ("established", "acknowledged_debt")
STATUS_DEBITO = "acknowledged_debt"

# ------------------------------------------------------- estado da entrega: fonte única
# Versão vigente do schema do estado da entrega. CONSTANTE ÚNICA DO MOTOR, confrontada
# pelo check 1 de validate-source.sh com o schema_version do esqueleto do template
# (framework/templates/delivery-state.md) e com a versão declarada no registry. Três
# lugares declarando a versão e nenhum check confrontando-os é como uma versão vigente se
# torna duas — foi o que aconteceu na origem: um arquivo exemplificava "3.1" e falava em
# "aceita qualquer 3.x" enquanto o registry declarava piso "4.0".
SCHEMA_VERSION = "1.0"

# Piso do framework. Não existe estado em formato anterior e não há migração para versões
# inexistentes: schema_version menor que o piso é achado, nunca candidato a migração.
SCHEMA_PISO = (1, 0)

ESTADO_NOME = "delivery-state.json"
ESTADO_BASE = "delivery-state"

# Enums extraídos do ESQUELETO JSON do template. O motor não pode ler o template em tempo
# de execução de forma confiável (ele roda com --root contra árvores que não são
# instalações completas), então os valores são constantes aqui e o check 1 os confronta com
# o esqueleto, campo por campo, com json.loads e split("|") — nunca com regex. É o mesmo
# arranjo de AGENTS_PLACEHOLDERS x stub: constante no motor, confronto no gate.
STATUS_ENUM = (
    "NEW", "DISCOVERY", "CLASSIFIED", "PLANNING", "WAITING_HUMAN_CHECKPOINT", "TASKING",
    "READY_FOR_IMPLEMENTATION", "IMPLEMENTING_TASK", "VERIFYING_TASK", "PREPARING_PR",
    "REVIEWING_PR", "WAITING_HUMAN_REVIEW", "MERGED_OR_ACCEPTED", "CLOSEOUT", "DONE",
    "BLOCKED", "BLOCKED_BY_REQUIRED_FOLLOW_UP", "BLOCKED_BY_REGRESSION",
)

TASK_STATUS_ENUM = ("pending", "ready", "blocked", "in_progress", "done", "reviewing",
                    "changes_requested")

RISK_ENUM = ("low", "medium", "high", "critical")

# Placeholder de enum do esqueleto. Instância que o deixa no campo DESLIGA todas as regras
# por nível em silêncio: é achado, não valor.
LEVEL_PLACEHOLDER = "1|2|3|4|5"
LEVEIS_VALIDOS = (1, 2, 3, 4, 5)

# Enum de propriedade do registry (delivery_final_status). O esqueleto declara
# final_status: null, que é o valor da entrega ABERTA; os valores de fechamento são do
# registry, porque é lá que mora a regra de tolerância que depende deles. O check 5
# confronta cada valor desta constante com o registry.
FINAL_STATUS_ENUM = ("closed", "frozen")

# Prefixo da família de fechamento. A família tem UM membro nesta versão (closed); a
# verificação é por prefixo para que um membro novo não exija reescrever a regra.
FINAL_STATUS_FAMILIA_FECHADA = "closed"

# Status admitidos quando a entrega declara final_status. BLOCKED* entra porque entrega
# bloqueada pode ser congelada; IMPLEMENTING_TASK não entra, e é exatamente o caso que a
# origem deixava passar.
STATUS_TERMINAIS = ("DONE", "CLOSEOUT", "MERGED_OR_ACCEPTED")
STATUS_TERMINAL_PREFIXO = "BLOCKED"

# Formas do estado, por campo. Governa TIPO; a semântica é das regras. Validada ANTES das
# regras de conteúdo: na origem, "CHK-001": "pending" deixava o container não-vazio e a
# lista de obrigatórios vazia, e SEIS regras silenciavam de uma vez.
ESTADO_FORMAS_LISTA = ("transitions", "usage_log", "assumptions", "open_questions")
ESTADO_FORMAS_OBJETO = ("diff_budget", "artifacts", "tasks")
ESTADO_FORMAS_TEXTO = ("schema_version", "updated_at", "updated_by", "id", "title",
                       "risk", "current_stage", "next_action")

ESTADO_CAMPOS_OBRIGATORIOS = ("updated_at", "id", "status", "level", "risk", "artifacts",
                              "final_status")

TRANSICAO_CAMPOS = ("from", "to", "at")

# Declaração literal admitida quando o débito não tem substituto conhecido. Comparada
# depois de normalizar espaço em branco; o travessão é o do stub.
ALTERNATIVA_CHECKPOINT = "sem alternativa definida — checkpoint obrigatório"

# Literais de placeholder do stub do AGENTS.md. O stub vive no repositório CENTRAL e não
# é instalado no filho, então o motor não pode lê-lo em tempo de execução: a lista é
# constante aqui e o check 5 confronta cada literal com stubs/AGENTS.stub.md, para que a
# constante não drifte do stub em silêncio.
AGENTS_PLACEHOLDERS = (
    "<nome-do-repositorio>",
    "<3 frases: o que este repositório faz, para quem, e qual é o risco dominante.>",
    "<Uma linha por módulo de topo: caminho — responsabilidade — o que não pertence a ele.>",
    "<comando de build>",
    "<comando de teste>",
    "<comando de lint>",
    "<ok | falhou: motivo>",
    "<regra> — evidência: <caminho:linha | commit | incidente>",
    "<antipadrão> — evidência: <caminho:linha | commit | incidente>",
)

# Arquivos que pertencem ao repositório do framework e nunca a .ai/.
NOMES_DO_FRAMEWORK = ("CHANGELOG", "EVOLUTION", "LATEST")

# Caminhos de classe REPOSITÓRIO (MANIFEST.md). Achado sobre eles é rebaixado a aviso
# quando --repo-class-severity aviso: conteúdo que o framework não governa não bloqueia
# instalação.
PREFIXOS_REPOSITORIO = (".ai/context", ".ai/deliveries", ".ai/skills/local")

# Regras cujo ALVO é caminho HÍBRIDO ou FRAMEWORK, mas cujo CONTEÚDO avaliado pertence ao
# repositório filho. Elas seguem a severidade de classe REPOSITÓRIO.
# O caso concreto: AGENTS.md é HÍBRIDO, mas só o bloco aisldc:managed é do framework. O que
# está FORA do bloco é conteúdo do filho, e o MANIFEST diz que não-conformidade em conteúdo
# de classe REPOSITÓRIO não bloqueia instalação. Sem esta distinção, nenhuma instalação
# limpa jamais termina: o stub ENTREGA as seções locais com placeholder, de propósito, para
# o humano preencher — e o install-check reprovaria a própria instalação que acabou de criá-las.
REGRAS_DE_CONTEUDO_REPOSITORIO = frozenset(("agents-local-filled",))

# Tabela de FORMAS de campo JSON dentro de diretório de entrega. Governa tipo, nunca
# semântica. Nasce com o único campo que esta fase conhece; cresce junto com as regras
# que leem o estado, na fase que as cria.
JSON_SHAPES = {
    "failing_tests": list,
}

NOMES_DE_TIPO = {list: "lista", dict: "objeto", str: "string", bool: "booleano",
                 int: "inteiro", float: "número"}

# Variantes de N/A proibidas. Comparadas depois de remover ênfase e espaço.
NA_PROIBIDAS = ("n/a", "n\\a", "naoseaplica", "nãoseaplica")

# Tokens de língua portuguesa que, isolados, denunciam prosa onde se espera comando.
# Lista FECHADA e declarada: palavras de uma letra ficam fora de propósito, porque
# aparecem como flag ou argumento em comando real.
PROSA_TOKENS = frozenset((
    "os", "as", "de", "do", "da", "das", "dos", "com", "para", "que", "em",
    "no", "na", "nos", "nas", "todos", "todas", "uma", "aos", "pelo", "pela",
))

PREFIXOS_ID = ("FEATURE", "REQ", "TASK", "PR", "CHK", "DEC", "FU", "RISK")
RE_ID = re.compile(r"\b(" + "|".join(PREFIXOS_ID) + r")-([A-Za-z0-9]+)")
RE_ID_VALIDO = re.compile(r"^(?:\d{3}|[1-9]\d{3,})$")

RE_MARCA_SECAO = re.compile(r"\s*\((?:OBRIGAT[ÓO]RIA|OPCIONAL[^)]*)\)\s*$", re.IGNORECASE)
RE_AUTOLINK = re.compile(r"^(?:https?|ftp|mailto):", re.IGNORECASE)

# ------------------------------------------------------------------- estado da execução
CFG = {
    "root": ".",
    "severidade_portadas": "aviso",
    "severidade_repositorio": "erro",
}
ACHADOS = []

# Prefixos de diretório de entrega cujo estado declara final_status DENTRO do enum. Só
# esses concedem isenção, e só às regras de classe `progressao`. Valor desconhecido em
# final_status NÃO entra aqui: valor fora do enum não concede a isenção que o valor
# canônico concederia.
ENTREGAS_ISENTAS = set()


def classe_de_isencao(regra):
    return RULES_ISENCAO.get(regra, ISENCAO_PADRAO)


def silenciada_por_estado(regra, caminho):
    """True quando o achado é dispensado pelo estado da entrega.

    Só acontece com regra de classe `progressao` dentro de entrega cujo final_status está
    no enum. Regra de classe `integridade` NUNCA é silenciada — a isenção não é um
    interruptor geral."""
    if classe_de_isencao(regra) != "progressao":
        return False
    alvo = caminho.replace(os.sep, "/")
    for prefixo in ENTREGAS_ISENTAS:
        if alvo == prefixo or alvo.startswith(prefixo + "/"):
            return True
    return False


def severidade_efetiva(regra, caminho):
    """Severidade com que o achado conta para o exit code."""
    classe = RULES.get(regra)
    if classe is None:
        # Regra desconhecida é defeito do motor, não entrada do usuário: fail-closed.
        return "erro"
    if classe == "contrato_novo":
        sev = "erro"
    else:
        sev = CFG["severidade_portadas"]
    if sev == "erro" and CFG["severidade_repositorio"] == "aviso":
        if regra in REGRAS_DE_CONTEUDO_REPOSITORIO:
            return "aviso"
        alvo = caminho.replace(os.sep, "/")
        for prefixo in PREFIXOS_REPOSITORIO:
            if alvo == prefixo or alvo.startswith(prefixo + "/"):
                return "aviso"
    return sev


def achado(regra, caminho, mensagem):
    """Acumula um achado. A mensagem NOMEIA o que está errado e onde: a suíte faz assert
    por fragmento de mensagem, então mensagem genérica quebra a suíte."""
    ACHADOS.append((regra, caminho, mensagem, severidade_efetiva(regra, caminho)))


# ------------------------------------------------------------------------- utilitários
def abs_de(rel):
    return os.path.join(CFG["root"], rel)


def ler_bytes(rel):
    try:
        with open(abs_de(rel), "rb") as fh:
            return fh.read(), None
    except OSError as exc:
        return None, exc.__class__.__name__


def ler_texto(rel):
    """Devolve o texto do arquivo, ou None registrando achado com id próprio."""
    bruto, erro = ler_bytes(rel)
    if bruto is None:
        achado("file-encoding-utf8", rel, "arquivo ilegível (%s)" % erro)
        return None
    try:
        return bruto.decode("utf-8")
    except UnicodeDecodeError as exc:
        achado(
            "file-encoding-utf8",
            rel,
            "não é UTF-8 válido: byte inválido no offset %d; todo artefato deste "
            "framework é UTF-8 sem BOM" % exc.start,
        )
        return None


def desmarcar(valor):
    """Remove espaço e crase ao redor do valor. NÃO remove '*': curinga tem de sobreviver
    até a checagem que o procura."""
    if not isinstance(valor, str):
        return ""
    t = valor.strip()
    while len(t) >= 2 and t.startswith("`") and t.endswith("`"):
        t = t[1:-1].strip()
    return t


def sem_enfase(valor):
    t = desmarcar(valor)
    return t.strip("*_ ").strip()


def eh_placeholder(valor):
    """Vazio ou <descrição> inteira. Autolink markdown (<https://...>) NÃO é placeholder."""
    t = desmarcar(valor)
    if t == "":
        return True
    if len(t) >= 2 and t.startswith("<") and t.endswith(">"):
        interno = t[1:-1].strip()
        if RE_AUTOLINK.match(interno):
            return False
        return True
    return False


def eh_na(valor):
    t = sem_enfase(valor).lower().replace(" ", "")
    return t in NA_PROIBIDAS


def linhas_numeradas(texto):
    return list(enumerate(texto.splitlines(), 1))


def eh_nota(linha):
    """Linha de citação é instrução de template: não satisfaz requisito nem é avaliada
    como valor. Ela também não pode SATISFAZER nada, então não abre via de evasão."""
    return linha.lstrip().startswith(">")


def titulo_normalizado(titulo):
    return RE_MARCA_SECAO.sub("", titulo.strip()).strip().lower()


def secoes(texto):
    """Seções de nível 2. Devolve lista de dicts com titulo, titulo_norm, linha e corpo
    (lista de (lineno, linha), já sem as linhas de citação)."""
    out = []
    atual = None
    for n, linha in linhas_numeradas(texto):
        if linha.startswith("## "):
            if atual is not None:
                out.append(atual)
            titulo = linha[3:]
            atual = {
                "titulo": titulo.strip(),
                "titulo_norm": titulo_normalizado(titulo),
                "linha": n,
                "corpo": [],
                "corpo_bruto": [],
            }
            continue
        if atual is not None:
            atual["corpo_bruto"].append((n, linha))
            if not eh_nota(linha):
                atual["corpo"].append((n, linha))
    if atual is not None:
        out.append(atual)
    return out


def secao_por_titulo(secs, *titulos_norm):
    alvo = set(titulos_norm)
    for s in secs:
        if s["titulo_norm"] in alvo:
            return s
    return None


def itens_lista(corpo):
    """Itens de lista markdown com (lineno, valor). Caixas de checklist entram como item
    com o valor sem o marcador."""
    out = []
    for n, linha in corpo:
        s = linha.strip()
        if s.startswith(("- ", "* ", "+ ")):
            valor = s[2:].strip()
            m = re.match(r"^\[[ xX]\]\s*(.*)$", valor)
            if m:
                valor = m.group(1).strip()
            out.append((n, valor))
    return out


def campo_de_item(corpo, *chaves):
    """Procura itens de lista no formato '- chave: valor'. Devolve lista de (lineno, valor).
    A comparação de chave ignora acento ausente nas formas declaradas."""
    alvo = set(k.lower() for k in chaves)
    out = []
    for n, valor in itens_lista(corpo):
        if ":" not in valor:
            continue
        chave, resto = valor.split(":", 1)
        if sem_enfase(chave).lower() in alvo:
            out.append((n, resto.strip()))
    return out


def blocos_de_codigo(corpo):
    """Blocos cercados por ```. Devolve lista de listas de (lineno, linha)."""
    blocos = []
    dentro = False
    atual = []
    for n, linha in corpo:
        if linha.strip().startswith("```"):
            if dentro:
                blocos.append(atual)
                atual = []
                dentro = False
            else:
                dentro = True
            continue
        if dentro:
            atual.append((n, linha))
    if dentro:
        # Cerca aberta e nunca fechada é forma não compreendida: devolve o que há e
        # quem chama registra o achado.
        blocos.append(atual)
        blocos.append(None)
    return blocos


def caminho_da_evidencia(valor):
    """Extrai o caminho de uma evidência 'caminho/arquivo.ext:linha'."""
    t = desmarcar(valor)
    if not t:
        return ""
    t = t.split()[0]
    # 'caminho:linha' -> 'caminho'. Dois-pontos de esquema (http:) não é caminho local.
    if re.search(r":\d+(?:-\d+)?$", t):
        t = t.rsplit(":", 1)[0]
    return t.strip().rstrip(",;.")


def existe_no_repo(caminho):
    if not caminho or caminho.startswith(("<", "/")) or RE_AUTOLINK.match(caminho):
        return False
    return os.path.exists(os.path.join(CFG["root"], caminho))


# ------------------------------------------------------------------- descoberta de alvos
def diretorios_de_entrega():
    base = abs_de(os.path.join(".ai", "deliveries"))
    if not os.path.isdir(base):
        return []
    out = []
    try:
        nomes = sorted(os.listdir(base))
    except OSError as exc:
        achado("delivery-json-shape", ".ai/deliveries",
               "diretório de entregas ilegível (%s)" % exc.__class__.__name__)
        return []
    for nome in nomes:
        if nome.startswith("_"):
            continue  # convenção: diretório com prefixo '_' não é entrega
        if os.path.isdir(os.path.join(base, nome)):
            out.append(".ai/deliveries/" + nome)
    return out


def arquivos_em(rel_dir, sufixo):
    """Entradas que CASAM COM O NOME de artefato, sejam elas arquivo legível ou não.

    Filtrar por os.path.isfile aqui seria fail-OPEN: um diretório chamado
    task-card-TASK-009.md some do alvo e o motor devolve "ausência de achado" sobre um
    caminho que se apresenta como artefato. Quem decide se a entrada é legível é o leitor,
    e entrada ilegível é achado com id próprio (file-encoding-utf8)."""
    base = abs_de(rel_dir)
    if not os.path.isdir(base):
        return []
    try:
        nomes = sorted(os.listdir(base))
    except OSError:
        return []
    return [rel_dir + "/" + n for n in nomes if n.endswith(sufixo)]


def arquivos_de_contexto():
    """.ai/context/*.md exceto README.md — ver limite declarado em rules.yaml."""
    return [p for p in arquivos_em(".ai/context", ".md")
            if os.path.basename(p) != "README.md"]


def caminhar(rel_dir):
    base = abs_de(rel_dir)
    if not os.path.isdir(base):
        return
    for atual, dirs, nomes in os.walk(base):
        dirs[:] = sorted(dirs)
        for nome in sorted(nomes):
            abs_p = os.path.join(atual, nome)
            yield os.path.relpath(abs_p, CFG["root"]).replace(os.sep, "/"), nome


# ------------------------------------------------------------------------------- regras
def regra_template_no_na(rel, texto):
    for n, linha in linhas_numeradas(texto):
        if eh_nota(linha):
            continue
        s = linha.strip()
        if not s:
            continue
        candidatos = [s]
        if s.startswith("|"):
            candidatos += s.strip("|").split("|")
        if s.startswith(("- ", "* ", "+ ")):
            candidatos.append(s[2:])
        if ":" in s:
            candidatos.append(s.split(":", 1)[1])
        for c in candidatos:
            if eh_na(c):
                achado("template-no-na", rel,
                       "linha %d preenchida com N/A (%s): seção opcional não aplicável é "
                       "DELETADA, nunca preenchida com N/A" % (n, s))
                return


def regra_id_format(rel, texto):
    vistos = set()
    for n, linha in linhas_numeradas(texto):
        if eh_nota(linha):
            continue
        for m in RE_ID.finditer(linha):
            prefixo, corpo = m.group(1), m.group(2)
            if RE_ID_VALIDO.match(corpo):
                continue
            token = prefixo + "-" + corpo
            if token in vistos:
                continue
            vistos.add(token)
            achado("id-format", rel,
                   "linha %d: id fora do esquema do registry: %s — o formato é %s-NNN com "
                   "decimal de três dígitos e zeros à esquerda (ex: %s-001)"
                   % (n, token, prefixo, prefixo))


def regra_task_card_allowed_files(rel, secs):
    s = secao_por_titulo(secs, "arquivos permitidos")
    if s is None:
        achado("task-card-allowed-files", rel,
               "seção obrigatória ausente: 'Arquivos permitidos' — sem lista fechada não "
               "existe fronteira de task")
        return
    itens = itens_lista(s["corpo"])
    if not itens:
        achado("task-card-allowed-files", rel,
               "seção 'Arquivos permitidos' presente e lista VAZIA (linha %d): lista vazia "
               "é valor presente, não ausência, e não declara fronteira" % s["linha"])
        return
    for n, valor in itens:
        if eh_placeholder(valor):
            achado("task-card-allowed-files", rel,
                   "linha %d: item placeholder na lista de arquivos permitidos: %s"
                   % (n, valor.strip() or "(vazio)"))
            continue
        bruto = desmarcar(valor)
        for curinga in ("*", "?", "...", "etc", "e correlatos", "e afins"):
            if curinga in bruto.lower():
                achado("task-card-allowed-files", rel,
                       "linha %d: curinga proibido na lista de arquivos permitidos: %r "
                       "contém %r — a lista é fechada, sem curinga e sem 'etc.'"
                       % (n, bruto, curinga))
                break


def regra_task_card_out_of_scope(rel, secs):
    s = secao_por_titulo(secs, "fora de escopo")
    if s is None:
        achado("task-card-out-of-scope", rel,
               "seção obrigatória ausente: 'Fora de escopo' — fronteira não escrita é "
               "fronteira não pensada")
        return
    itens = [(n, v) for n, v in itens_lista(s["corpo"]) if not eh_placeholder(v)]
    if not itens:
        achado("task-card-out-of-scope", rel,
               "seção 'Fora de escopo' vazia ou só com placeholder (linha %d): não pode "
               "ficar vazia" % s["linha"])


def regra_task_card_verification(rel, secs):
    s = secao_por_titulo(secs, "comando de verificação", "comando de verificacao")
    if s is None:
        achado("task-card-verification", rel,
               "seção obrigatória ausente: 'Comando de verificação'")
        return
    blocos = blocos_de_codigo(s["corpo"])
    if blocos and blocos[-1] is None:
        achado("task-card-verification", rel,
               "seção 'Comando de verificação' (linha %d) tem cerca de código aberta e "
               "nunca fechada: forma não compreendida" % s["linha"])
        blocos = [b for b in blocos if b is not None]
    uteis = []
    for bloco in blocos:
        for n, linha in bloco:
            t = linha.strip()
            if not t or t.startswith("#"):
                continue
            uteis.append((n, t))
    if not blocos or not uteis:
        achado("task-card-verification", rel,
               "seção 'Comando de verificação' (linha %d) sem bloco de código com comando: "
               "comando de verificação é executável e copiável" % s["linha"])
        return
    for n, t in uteis:
        if eh_placeholder(t):
            achado("task-card-verification", rel,
                   "linha %d: comando de verificação é placeholder: %s" % (n, t))
            continue
        tokens = set(re.split(r"[\s|;&()]+", t.lower()))
        achados_prosa = sorted(tokens & PROSA_TOKENS)
        if achados_prosa:
            achado("task-card-verification", rel,
                   "linha %d: comando de verificação é prosa, não comando executável: %r "
                   "contém o token de língua portuguesa %r" % (n, t, achados_prosa[0]))


def regra_report_baseline(rel, secs):
    s = secao_por_titulo(secs, "baseline")
    if s is None:
        achado("report-baseline", rel,
               "seção obrigatória ausente: 'Baseline' — sem baseline capturado antes, "
               "nenhuma falha pode ser chamada de pré-existente")
        return
    exits = campo_de_item(s["corpo"], "exit code na árvore limpa",
                          "exit code na arvore limpa")
    if not exits:
        achado("report-baseline", rel,
               "seção 'Baseline' (linha %d) sem a linha 'exit code na árvore limpa'"
               % s["linha"])
    else:
        for n, valor in exits:
            if eh_placeholder(valor):
                achado("report-baseline", rel,
                       "linha %d: 'exit code na árvore limpa' é placeholder: %s"
                       % (n, valor))
    falhas = campo_de_item(s["corpo"], "falhas pré-existentes", "falhas pre-existentes")
    if not falhas:
        achado("report-baseline", rel,
               "seção 'Baseline' (linha %d) sem a linha 'falhas pré-existentes': a lista "
               "de falhas, nome por nome, ou a palavra nenhuma" % s["linha"])
        return
    for n, valor in falhas:
        if eh_placeholder(valor):
            achado("report-baseline", rel,
                   "linha %d: 'falhas pré-existentes' é placeholder ou vazio: %s — escreva "
                   "os nomes, ou a palavra nenhuma" % (n, valor or "(vazio)"))


def regra_report_diff(rel, secs):
    s = secao_por_titulo(secs, "diff planejado × diff real", "diff planejado x diff real")
    if s is None:
        achado("report-diff-planned-vs-real", rel,
               "seção obrigatória ausente: 'Diff planejado × diff real'")
        return
    planejado = real = None
    linha_arquivos = None
    for n, linha in s["corpo"]:
        t = linha.strip()
        if not t.startswith("|"):
            continue
        celulas = [c.strip() for c in t.strip("|").split("|")]
        if not celulas:
            continue
        if sem_enfase(celulas[0]).lower() != "arquivos":
            continue
        linha_arquivos = n
        if len(celulas) < 3:
            achado("report-diff-planned-vs-real", rel,
                   "linha %d: a linha 'arquivos' não tem os dois lados (planejado e real): %s"
                   % (n, t))
            break
        planejado, real = celulas[1], celulas[2]
        break
    if linha_arquivos is None:
        achado("report-diff-planned-vs-real", rel,
               "seção 'Diff planejado × diff real' (linha %d) sem a linha 'arquivos' com "
               "planejado e real" % s["linha"])
    else:
        for nome, valor in (("planejado", planejado), ("real", real)):
            if valor is None:
                continue
            if eh_placeholder(valor):
                achado("report-diff-planned-vs-real", rel,
                       "linha %d: lado %s da linha 'arquivos' não preenchido: %s"
                       % (linha_arquivos, nome, valor or "(vazio)"))
            elif not re.match(r"^\d+$", desmarcar(valor)):
                achado("report-diff-planned-vs-real", rel,
                       "linha %d: lado %s da linha 'arquivos' não é contagem: %r"
                       % (linha_arquivos, nome, desmarcar(valor)))

    divs = campo_de_item(s["corpo"], "divergência", "divergencia")
    if not divs:
        achado("report-diff-planned-vs-real", rel,
               "seção 'Diff planejado × diff real' (linha %d) sem a linha 'divergência'"
               % s["linha"])
        return
    for n, valor in divs:
        bruto = desmarcar(valor)
        if sem_enfase(valor).lower() == "nenhuma":
            if planejado and real and re.match(r"^\d+$", desmarcar(planejado)) \
                    and re.match(r"^\d+$", desmarcar(real)) \
                    and desmarcar(planejado) != desmarcar(real):
                achado("report-diff-planned-vs-real", rel,
                       "linha %d: divergência declarada 'nenhuma' mas planejado (%s) difere "
                       "do real (%s)" % (n, desmarcar(planejado), desmarcar(real)))
            continue
        if eh_placeholder(valor) or len(bruto) < 12 or bruto in ("0", "false", "true",
                                                                '""', "[]", "{}", "-",
                                                                "null", "none"):
            achado("report-diff-planned-vs-real", rel,
                   "linha %d: divergência com valor que NÃO dispensa a justificativa e NÃO "
                   "é justificativa: %r — só a palavra literal 'nenhuma' dispensa; 0, "
                   "false, \"\", [] e {} são valores presentes e não dispensam"
                   % (n, bruto or "(vazio)"))


def regra_context_summary_section(rel, secs):
    if secao_por_titulo(secs, "resumo") is None:
        achado("context-summary-section", rel,
               "arquivo de contexto sem a seção '## Resumo': sem resumo o agente lê o "
               "arquivo inteiro para descobrir se ele importa")


def padroes_de(secs):
    return [s for s in secs if s["titulo_norm"].startswith("padrão:")
            or s["titulo_norm"].startswith("padrao:")]


def regra_context_pattern_evidence(rel, secs):
    for s in padroes_de(secs):
        evidencias = campo_de_item(s["corpo"], "evidência", "evidencia")
        if not evidencias:
            achado("context-pattern-evidence", rel,
                   "padrão %r (linha %d) sem linha de evidência: padrão sem evidência é "
                   "preferência pessoal disfarçada de norma" % (s["titulo"], s["linha"]))
            continue
        algum_existe = False
        problemas = []
        for n, valor in evidencias:
            if eh_placeholder(valor):
                problemas.append("linha %d: evidência é placeholder: %s"
                                 % (n, valor or "(vazio)"))
                continue
            caminho = caminho_da_evidencia(valor)
            if existe_no_repo(caminho):
                algum_existe = True
            else:
                problemas.append("linha %d: evidência cita caminho que NÃO existe em "
                                 "disco: %s" % (n, caminho or desmarcar(valor)))
        if not algum_existe:
            for p in problemas:
                achado("context-pattern-evidence", rel,
                       "padrão %r: %s" % (s["titulo"], p))


def regra_context_debt_alternative(rel, secs):
    for s in padroes_de(secs):
        status_itens = campo_de_item(s["corpo"], "status")
        status = None
        for n, valor in status_itens:
            bruto = sem_enfase(valor)
            if bruto and bruto not in CONTEXT_PATTERN_STATUS:
                achado("context-debt-alternative", rel,
                       "padrão %r (linha %d): status %r fora do enum "
                       "context_pattern_status do registry (%s)"
                       % (s["titulo"], n, bruto, ", ".join(CONTEXT_PATTERN_STATUS)))
                status = STATUS_DEBITO  # forma não compreendida: fail-closed
                continue
            status = bruto
        if status != STATUS_DEBITO:
            continue
        alternativas = campo_de_item(s["corpo"], "alternativa")
        if not alternativas:
            achado("context-debt-alternative", rel,
                   "padrão %r (linha %d) com status acknowledged_debt e SEM linha "
                   "'alternativa:': exige caminho de arquivo existente ou a declaração "
                   "literal %r" % (s["titulo"], s["linha"], ALTERNATIVA_CHECKPOINT))
            continue
        ok = False
        problemas = []
        for n, valor in alternativas:
            normalizado = " ".join(desmarcar(valor).split())
            if normalizado == ALTERNATIVA_CHECKPOINT:
                ok = True
                continue
            caminho = caminho_da_evidencia(valor)
            if existe_no_repo(caminho):
                ok = True
            else:
                problemas.append(
                    "linha %d: alternativa aponta para caminho que NÃO existe em disco: "
                    "%s — alternativa para lugar nenhum libera na prática a replicação do "
                    "padrão marcado como débito" % (n, caminho or normalizado or "(vazio)")
                )
        if not ok:
            for p in problemas or ["alternativa não é caminho existente nem a declaração "
                                   "literal de checkpoint"]:
                achado("context-debt-alternative", rel, "padrão %r: %s" % (s["titulo"], p))


def regra_agents(rel, texto):
    i, j = texto.find(MARKER_START), texto.find(MARKER_END)
    if i == -1:
        achado("agents-managed-block", rel,
               "AGENTS.md sem o marcador de abertura do bloco gerenciado (%s)" % MARKER_START)
    if j == -1:
        achado("agents-managed-block", rel,
               "AGENTS.md sem o marcador de fechamento do bloco gerenciado (%s)" % MARKER_END)
    if i != -1 and j != -1 and j < i:
        achado("agents-managed-block", rel,
               "AGENTS.md com os marcadores do bloco gerenciado fora de ordem: "
               "fechamento antes da abertura")
    if i != -1 and j != -1 and i <= j:
        fora = texto[:i] + texto[j + len(MARKER_END):]
    else:
        fora = texto
    for literal in AGENTS_PLACEHOLDERS:
        if literal in fora:
            achado("agents-local-filled", rel,
                   "seção local do AGENTS.md ainda com o placeholder literal do stub: %r"
                   % literal)


def regra_no_framework_files_in_ai():
    for rel, nome in caminhar(".ai"):
        base = nome.split(".", 1)[0]
        if base in NOMES_DO_FRAMEWORK:
            achado("no-framework-files-in-ai", rel,
                   "arquivo %s pertence ao repositório do framework e nunca a .ai/: "
                   "cópia manual produz divergência que o próximo install.sh apaga sem "
                   "avisar" % nome)


def regra_context_summary_file_forbidden():
    for rel, nome in caminhar(".ai/context"):
        if nome.endswith(".summary.md"):
            achado("context-summary-file-forbidden", rel,
                   "arquivo *.summary.md é proibido em .ai/context/: resumo de resumo "
                   "desatualiza sem que nada acuse")


def regra_delivery_json_shape(rel):
    bruto, erro = ler_bytes(rel)
    if bruto is None:
        achado("file-encoding-utf8", rel, "arquivo ilegível (%s)" % erro)
        return
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError as exc:
        achado("file-encoding-utf8", rel,
               "não é UTF-8 válido: byte inválido no offset %d" % exc.start)
        return
    try:
        dados = json.loads(texto)
    except ValueError as exc:
        achado("delivery-json-shape", rel,
               "não é JSON válido: %s — entrada que o verificador não compreende é achado "
               "de erro, nunca ausência de achado" % exc)
        return
    if not isinstance(dados, dict):
        achado("delivery-json-shape", rel,
               "topo do JSON não é objeto, e sim %s"
               % NOMES_DE_TIPO.get(type(dados), type(dados).__name__))
        return
    for campo, tipo in sorted(JSON_SHAPES.items(), key=lambda kv: kv[0]):
        if campo not in dados:
            continue
        valor = dados[campo]
        if isinstance(valor, bool) or not isinstance(valor, tipo):
            achado("delivery-json-shape", rel,
                   "campo %r tem tipo %s, esperado %s — tipo inesperado é achado, nunca "
                   "exceção que descarte os achados já acumulados"
                   % (campo, NOMES_DE_TIPO.get(type(valor), type(valor).__name__),
                      NOMES_DE_TIPO.get(tipo, str(tipo))))


# --------------------------------------------------------- estado da entrega: o leitor
class EstadoIncompreensivel(ValueError):
    """Forma que o leitor não compreende. Fail-closed: vira achado com lugar e motivo,
    nunca estrutura parcial e nunca 'ausência de achado'."""


def _constante_proibida(bruto):
    raise EstadoIncompreensivel(
        "literal %s no documento. json.load aceita NaN, Infinity e -Infinity por padrão e "
        "nenhum schema deveria: este leitor os recusa" % bruto)


def _hook_de_pares(duplicadas):
    """object_pairs_hook que ACUSA chave duplicada no mesmo escopo.

    json.load sozinho fica com a última em silêncio. Esta trava existiu na linhagem, foi
    PERDIDA numa troca de formato sob a premissa escrita no código de que "JSON a torna
    desnecessária", e teve de ser restaurada."""
    def hook(pares):
        vistas = {}
        for chave, valor in pares:
            if chave in vistas:
                duplicadas.append(chave)
            vistas[chave] = valor
        return vistas
    return hook


def ler_estado(rel):
    """Leitura ÚNICA do estado da entrega, usada por TODAS as regras de estado.

    Devolve (dados, duplicadas) ou (None, []) quando o documento não é compreensível.
    Nenhuma regra abre o arquivo por conta própria: dois leitores do mesmo artefato
    discordam, e o que discorda em silêncio é o que concede a isenção."""
    bruto, erro = ler_bytes(rel)
    if bruto is None:
        achado("file-encoding-utf8", rel, "arquivo de estado ilegível (%s)" % erro)
        return None, []
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError as exc:
        achado("file-encoding-utf8", rel,
               "estado não é UTF-8 válido: byte inválido no offset %d; todo artefato "
               "deste framework é UTF-8 sem BOM" % exc.start)
        return None, []

    duplicadas = []
    try:
        dados = json.loads(texto, object_pairs_hook=_hook_de_pares(duplicadas),
                           parse_constant=_constante_proibida)
    except EstadoIncompreensivel as exc:
        achado("state-form-comprehensible", rel, "forma não compreendida: %s" % exc)
        return None, []
    except json.JSONDecodeError as exc:
        achado("state-form-comprehensible", rel,
               "forma não compreendida: não é JSON válido: %s (linha %d, coluna %d) — "
               "entrada que o verificador não compreende é ERRO, nunca ausência de achado"
               % (exc.msg, exc.lineno, exc.colno))
        return None, []
    except ValueError as exc:
        achado("state-form-comprehensible", rel,
               "forma não compreendida ao ler o JSON: %s: %s"
               % (exc.__class__.__name__, exc))
        return None, []

    for chave in sorted(set(duplicadas)):
        achado("state-form-comprehensible", rel,
               "chave duplicada no mesmo escopo: %r — json.load fica com a última em "
               "silêncio, e a chave que o leitor usa não é a que o autor leu" % chave)

    if not isinstance(dados, dict):
        achado("state-form-comprehensible", rel,
               "topo do estado não é objeto, e sim %s"
               % NOMES_DE_TIPO.get(type(dados), type(dados).__name__))
        return None, duplicadas
    return dados, duplicadas


def _tipo(valor):
    return NOMES_DE_TIPO.get(type(valor), type(valor).__name__)


def _numero_finito(valor):
    """float('inf') e float('nan') entram por literal de overflow (1e400), que json.load
    aceita sem passar por parse_constant."""
    if isinstance(valor, float):
        return valor == valor and valor not in (float("inf"), float("-inf"))
    return True


def _numeros_nao_finitos(rel, dados):
    pilha = [("", dados)]
    while pilha:
        caminho, no = pilha.pop()
        if isinstance(no, dict):
            for k in sorted(no):
                pilha.append((caminho + "." + str(k) if caminho else str(k), no[k]))
        elif isinstance(no, list):
            for i, v in enumerate(no):
                pilha.append(("%s[%d]" % (caminho, i), v))
        elif not _numero_finito(no):
            achado("state-form-comprehensible", rel,
                   "campo %r tem número não finito (%r): NaN e Infinity não são valores "
                   "de schema" % (caminho or "(topo)", no))


# -------------------------------------------------- estado da entrega: regras de forma
def regra_state_form(rel, dados):
    """Validação de FORMA antes de qualquer regra de conteúdo.

    Container esperado como objeto que vem como string ou lista é achado; item esperado
    como objeto que vem como escalar é achado. Na origem, "CHK-001": "pending" deixava o
    container não-vazio e a lista de obrigatórios vazia — SEIS regras silenciavam de uma
    vez, e o lint dizia OK."""
    _numeros_nao_finitos(rel, dados)
    for campo in ESTADO_FORMAS_OBJETO:
        if campo in dados and not isinstance(dados[campo], dict):
            achado("state-form-comprehensible", rel,
                   "container %r veio como %s e as regras o percorrem como objeto: forma "
                   "não compreendida é ERRO" % (campo, _tipo(dados[campo])))
    for campo in ESTADO_FORMAS_LISTA:
        if campo in dados and not isinstance(dados[campo], list):
            achado("state-form-comprehensible", rel,
                   "campo %r veio como %s e as regras o percorrem como lista: forma não "
                   "compreendida é ERRO" % (campo, _tipo(dados[campo])))
    for campo in ESTADO_FORMAS_TEXTO:
        if campo in dados and dados[campo] is not None \
                and not isinstance(dados[campo], str):
            achado("state-form-comprehensible", rel,
                   "campo %r veio como %s, esperado string" % (campo, _tipo(dados[campo])))
    tasks = dados.get("tasks")
    if isinstance(tasks, dict):
        for tid in sorted(tasks):
            if not isinstance(tasks[tid], dict):
                achado("state-form-comprehensible", rel,
                       "item de tasks %r veio como %s e as regras o percorrem como "
                       "objeto: forma não compreendida é ERRO"
                       % (tid, _tipo(tasks[tid])))


def regra_state_required_fields(rel, dados):
    for campo in ESTADO_CAMPOS_OBRIGATORIOS:
        if campo not in dados:
            achado("state-required-fields", rel,
                   "campo obrigatório ausente do estado: %r — campo ausente que "
                   "dispensaria um gate conta como PRESENTE E OBRIGATÓRIO" % campo)


def regra_state_status_enum(rel, dados):
    """status pertence ao enum do esqueleto. Valor falsy é achado, nunca string vazia."""
    if "status" not in dados:
        return  # ausência é de state-required-fields; um achado não cobre o outro
    valor = dados["status"]
    if not isinstance(valor, str) or not valor:
        achado("state-status-enum", rel,
               "status com valor falsy ou de tipo errado (%r, %s): 0, false, [], {}, \"\" e "
               "null são valores PRESENTES e nenhum deles é um estado"
               % (valor, _tipo(valor)))
        return
    if valor not in STATUS_ENUM:
        achado("state-status-enum", rel,
               "status %r fora do enum do esqueleto de delivery-state (%s)"
               % (valor, ", ".join(STATUS_ENUM)))


def regra_state_level_valid(rel, dados):
    """level é inteiro de 1 a 5. Ausente, nulo ou o placeholder do template é achado: o
    placeholder desliga TODAS as regras por nível em silêncio."""
    if "level" not in dados:
        achado("state-level-valid", rel,
               "level ausente: sem nível não existe orçamento de diff nem escalada, e as "
               "regras por nível ficam desligadas em silêncio")
        return
    valor = dados["level"]
    if valor is None:
        achado("state-level-valid", rel, "level nulo: nulo não é nível")
        return
    if isinstance(valor, str):
        if valor == LEVEL_PLACEHOLDER:
            achado("state-level-valid", rel,
                   "level com o placeholder %r do template: placeholder deixado no "
                   "artefato desliga as regras por nível em silêncio" % LEVEL_PLACEHOLDER)
        else:
            achado("state-level-valid", rel,
                   "level %r é string, esperado inteiro de 1 a 5 — \"3\" não é 3, e "
                   "coerção de tipo é exatamente a conveniência que abre a via de evasão"
                   % valor)
        return
    if isinstance(valor, bool) or not isinstance(valor, int):
        achado("state-level-valid", rel,
               "level veio como %s (%r), esperado inteiro de 1 a 5" % (_tipo(valor), valor))
        return
    if valor not in LEVEIS_VALIDOS:
        achado("state-level-valid", rel,
               "level %d fora da faixa 1..5 declarada em .ai/agent/level-policy.md" % valor)


def regra_state_final_status_enum(rel, dados):
    """final_status no enum ou nulo. Valor desconhecido é achado E NÃO concede isenção."""
    if "final_status" not in dados:
        return  # ausência é de state-required-fields
    valor = dados["final_status"]
    if valor is None:
        return
    if not isinstance(valor, str) or valor not in FINAL_STATUS_ENUM:
        achado("state-final-status-enum", rel,
               "final_status %r fora do enum delivery_final_status do registry (%s) ou "
               "nulo — valor desconhecido NÃO concede a isenção que o valor canônico "
               "concederia" % (valor, ", ".join(FINAL_STATUS_ENUM)))


def regra_state_final_status_coherent(rel, dados):
    """Entrega que declara fechamento exige status terminal."""
    valor = dados.get("final_status")
    if not isinstance(valor, str) or valor not in FINAL_STATUS_ENUM:
        return
    status = dados.get("status")
    if not isinstance(status, str) or status not in STATUS_ENUM:
        return  # status inválido já é achado próprio; não se empilha diagnóstico
    if status in STATUS_TERMINAIS or status.startswith(STATUS_TERMINAL_PREFIXO):
        return
    achado("state-final-status-coherent", rel,
           "final_status %r com status %r, que não é terminal (admitidos: %s e %s*) — "
           "entrega não avança e declara fechamento ao mesmo tempo"
           % (valor, status, ", ".join(STATUS_TERMINAIS), STATUS_TERMINAL_PREFIXO))


def _versao_de_schema(valor):
    m = re.match(r"^(\d+)\.(\d+)$", valor or "")
    if m is None:
        return None
    return (int(m.group(1)), int(m.group(2)))


def regra_state_schema_current(rel, dados):
    """Entrega aberta exige a versão vigente; fechada ou congelada mantém a sua.

    NÃO EXISTE CONJUNTO DE VERSÕES ACEITAS: um conjunto cresce a cada bump e torna a
    tolerância permanente por acumulação. O eixo é o ESTADO DA ENTREGA."""
    valor = dados.get("schema_version")
    if "schema_version" not in dados or not isinstance(valor, str) or not valor:
        achado("state-schema-current", rel,
               "schema_version ausente ou não utilizável (%r): sem a versão do schema "
               "nenhuma regra de contrato sabe se se aplica" % valor)
        return
    par = _versao_de_schema(valor)
    if par is None:
        achado("state-schema-current", rel,
               "schema_version %r fora do formato MAIOR.MENOR" % valor)
        return
    if par < SCHEMA_PISO:
        achado("state-schema-current", rel,
               "schema_version %r é menor que o piso %d.%d do framework: não existe estado "
               "em formato anterior e não há migração para versão inexistente"
               % (valor, SCHEMA_PISO[0], SCHEMA_PISO[1]))
        return
    fechada = isinstance(dados.get("final_status"), str) \
        and dados.get("final_status") in FINAL_STATUS_ENUM
    if fechada:
        return
    if valor != SCHEMA_VERSION:
        achado("state-schema-current", rel,
               "entrega ABERTA com schema_version %r e a versão vigente é %r: estado "
               "aberto em versão diferente da vigente é achado de erro, não aviso"
               % (valor, SCHEMA_VERSION))


def regra_task_status_enum(rel, dados):
    tasks = dados.get("tasks")
    if not isinstance(tasks, dict):
        return  # forma já é achado de state-form-comprehensible
    for tid in sorted(tasks):
        task = tasks[tid]
        if not isinstance(task, dict):
            continue  # forma já é achado; e NÃO silencia as outras regras
        if "status" not in task:
            achado("task-status-enum", rel,
                   "task %s sem o campo status: ausência não é 'sem status', é achado" % tid)
            continue
        valor = task["status"]
        if not isinstance(valor, str) or not valor:
            achado("task-status-enum", rel,
                   "task %s com status falsy ou de tipo errado (%r, %s)"
                   % (tid, valor, _tipo(valor)))
            continue
        if valor not in TASK_STATUS_ENUM:
            achado("task-status-enum", rel,
                   "task %s com status %r fora do enum do esqueleto de delivery-state (%s)"
                   % (tid, valor, ", ".join(TASK_STATUS_ENUM)))


def regra_state_transition_registered(rel, dados):
    """Mudança de status tem entrada correspondente em transitions.

    LIMITE DECLARADO: a asserção "último to == status" aparece também na camada 1 de
    .ai/metrics/verify.sh. A duplicação é deliberada e única, e está declarada em
    rules.yaml: o motor roda com --root fora de validate.sh (harness, esqueleto de
    composição), e nessas execuções verify.sh não corre. A INTEGRIDADE DA CADEIA
    (from[N] == to[N-1], timestamps, from != to) é propriedade exclusiva do verify.sh e
    NÃO é reimplementada aqui."""
    transicoes = dados.get("transitions")
    if not isinstance(transicoes, list):
        return  # forma já é achado
    for i, entrada in enumerate(transicoes):
        if not isinstance(entrada, dict):
            achado("state-transition-registered", rel,
                   "transitions[%d] veio como %s, esperado objeto {from, to, at}"
                   % (i, _tipo(entrada)))
            continue
        faltando = [c for c in TRANSICAO_CAMPOS if c not in entrada]
        if faltando:
            achado("state-transition-registered", rel,
                   "transitions[%d] sem o(s) campo(s) %s: entrada de transição é "
                   "{from, to, at}" % (i, ", ".join(faltando)))

    status = dados.get("status")
    if not isinstance(status, str) or status not in STATUS_ENUM:
        return  # status inválido já é achado próprio
    uteis = [e for e in transicoes if isinstance(e, dict) and "to" in e]
    if not uteis:
        if status != STATUS_ENUM[0]:
            achado("state-transition-registered", rel,
                   "status %r com transitions vazio: mudança de status SEM entrada "
                   "correspondente em transitions é violação da regra de escrita 4"
                   % status)
        return
    ultimo = uteis[-1].get("to")
    if ultimo != status:
        achado("state-transition-registered", rel,
               "status corrente %r e a última transição registrada aponta para %r: a "
               "mudança de status não tem entrada correspondente em transitions"
               % (status, ultimo))


# --------------------------------------------- estado da entrega: descoberta e lugar
def _tem_componente_morto(partes):
    """Diretório com prefixo '_' é NÃO-ENTREGA (arquivo morto) nos dois lados, lint e
    instalador. A convenção é uma só."""
    return any(p.startswith("_") for p in partes)


def estados_encontrados():
    """Varredura ABRANGENTE de .ai/deliveries/**.

    Encontra o estado em qualquer profundidade, não só no nível canônico, porque na origem
    estado um nível mais fundo era INVISÍVEL ao lint enquanto o instalador bloqueava por
    ele — governança zero com aparência de conformidade."""
    base = abs_de(os.path.join(".ai", "deliveries"))
    if not os.path.isdir(base):
        return []
    out = []
    for atual, dirs, nomes in os.walk(base):
        dirs[:] = sorted(d for d in dirs if not d.startswith("_"))
        # Entradas que CASAM COM O NOME do estado entram no alvo, sejam elas arquivo
        # legível ou não — DIRETÓRIO incluído. Filtrar por os.path.isfile aqui seria
        # fail-OPEN: um diretório chamado delivery-state.json sai do alvo e o motor devolve
        # "ausência de achado" sobre um caminho que se apresenta como o estado da entrega.
        # Quem decide se a entrada é legível é o leitor, e entrada ilegível é achado com id
        # próprio (file-encoding-utf8).
        candidatos = [(n, False) for n in nomes] + [(d, True) for d in list(dirs)]
        for nome, eh_dir in sorted(candidatos):
            raiz, ext = os.path.splitext(nome)
            if raiz != ESTADO_BASE:
                continue
            abs_p = os.path.join(atual, nome)
            rel = os.path.relpath(abs_p, CFG["root"]).replace(os.sep, "/")
            if _tem_componente_morto(rel.split("/")[2:-1]):
                continue
            if eh_dir:
                # Não descer dentro do impostor: o que está lá embaixo não é estado.
                dirs[:] = [d for d in dirs if d != nome]
            out.append((rel, ext))
    return out


def regra_state_canonical_location(rel, ext):
    """.ai/deliveries/<delivery-id>/delivery-state.json e mais nada."""
    partes = rel.split("/")
    canonico = len(partes) == 4 and partes[3] == ESTADO_NOME
    if canonico:
        return True
    if ext != ".json":
        achado("state-canonical-location", rel,
               "estado em formato não-JSON: %s — o lugar canônico é "
               ".ai/deliveries/<delivery-id>/%s, e a instância é JSON, nunca markdown"
               % (rel, ESTADO_NOME))
        return False
    achado("state-canonical-location", rel,
           "estado fora do caminho canônico: %s — o único lugar é "
           ".ai/deliveries/<delivery-id>/%s; estado em outro lugar existe em disco e é "
           "invisível para quem o procura no lugar certo" % (rel, ESTADO_NOME))
    return False


def avaliar_estado(rel, ext):
    regra_state_canonical_location(rel, ext)
    dados, _dup = ler_estado(rel)
    if dados is None:
        return
    # ORDEM NÃO NEGOCIÁVEL: forma, depois status e level, e só então o campo que concede
    # isenção. Na origem, com final_status: frozen, um status: "LIXO" e um level: 99
    # passavam, porque o campo que concede isenção era lido ANTES dos campos que dizem se
    # o arquivo faz sentido.
    regra_state_form(rel, dados)
    regra_state_status_enum(rel, dados)
    regra_state_level_valid(rel, dados)
    regra_state_required_fields(rel, dados)
    regra_state_final_status_enum(rel, dados)
    regra_state_final_status_coherent(rel, dados)
    regra_state_schema_current(rel, dados)
    regra_task_status_enum(rel, dados)
    regra_state_transition_registered(rel, dados)

    # A isenção é registrada DEPOIS das regras acima e vale SÓ para classe `progressao`.
    final = dados.get("final_status")
    if isinstance(final, str) and final in FINAL_STATUS_ENUM:
        partes = rel.split("/")
        if len(partes) >= 3:
            ENTREGAS_ISENTAS.add("/".join(partes[:3]))


# ------------------------------------------------------------------------- orquestração
def avaliar_markdown_de_entrega(rel):
    texto = ler_texto(rel)
    if texto is None:
        return
    secs = secoes(texto)
    nome = os.path.basename(rel)
    regra_template_no_na(rel, texto)
    regra_id_format(rel, texto)
    if nome.startswith("task-card-"):
        regra_task_card_allowed_files(rel, secs)
        regra_task_card_out_of_scope(rel, secs)
        regra_task_card_verification(rel, secs)
    if nome.startswith("implementation-report-"):
        regra_report_baseline(rel, secs)
        regra_report_diff(rel, secs)


def avaliar_contexto(rel):
    texto = ler_texto(rel)
    if texto is None:
        return
    secs = secoes(texto)
    regra_context_summary_section(rel, secs)
    regra_context_pattern_evidence(rel, secs)
    regra_context_debt_alternative(rel, secs)


def avaliar_agents():
    rel = "AGENTS.md"
    if not os.path.isfile(abs_de(rel)):
        # A EXISTÊNCIA do AGENTS.md é verificada por framework/lint/validate.sh, que é
        # quem conhece o layout instalado. Duplicar aqui criaria duas cópias da mesma
        # regra em lugares diferentes, que é como regra drifta.
        return
    texto = ler_texto(rel)
    if texto is None:
        return
    regra_agents(rel, texto)


def protegido(rotulo, caminho, funcao, *args, **kwargs):
    """Um achado nunca destrói outro: exceção ao avaliar um alvo vira achado e a avaliação
    segue nos demais."""
    regra = kwargs.pop("regra", "delivery-json-shape")
    try:
        funcao(*args)
    except Exception as exc:  # noqa: BLE001 — fail-closed deliberado
        achado(regra, caminho,
               "falha interna do verificador ao avaliar %s: %s: %s — registrada como "
               "achado para que a avaliação dos outros alvos continue"
               % (rotulo, exc.__class__.__name__, exc))


def aplicar_isencao_por_estado():
    """Remove os achados DISPENSADOS pelo estado da entrega.

    Roda DEPOIS de toda a avaliação, de propósito: assim o campo que concede isenção
    (final_status) nunca é lido antes das regras que dizem se o arquivo faz sentido. Só
    achado de regra de classe `progressao` em entrega com final_status no enum sai da
    lista; integridade nunca sai."""
    sobreviventes = [a for a in ACHADOS if not silenciada_por_estado(a[0], a[1])]
    if len(sobreviventes) != len(ACHADOS):
        del ACHADOS[:]
        ACHADOS.extend(sobreviventes)


def avaliar(root):
    CFG["root"] = root
    ENTREGAS_ISENTAS.clear()
    # Os estados vêm PRIMEIRO: é a leitura que popula ENTREGAS_ISENTAS, e a isenção só é
    # aplicada no fim, por aplicar_isencao_por_estado.
    for rel, ext in estados_encontrados():
        protegido("estado de entrega", rel, avaliar_estado, rel, ext,
                  regra="state-form-comprehensible")
    for rel_dir in diretorios_de_entrega():
        for rel in arquivos_em(rel_dir, ".md"):
            protegido("artefato de entrega", rel, avaliar_markdown_de_entrega, rel)
        for rel in arquivos_em(rel_dir, ".json"):
            # delivery-state.json tem leitor e regras PRÓPRIOS (as regras state-*). Avaliá-lo
            # aqui também produziria duas regras dizendo a mesma coisa sobre o mesmo arquivo,
            # em dois lugares do motor — e a trava mais perigosa é a que existe em dois
            # lugares e concorda em nenhum.
            if os.path.basename(rel) == ESTADO_NOME:
                continue
            protegido("dado de entrega", rel, regra_delivery_json_shape, rel)
    for rel in arquivos_de_contexto():
        protegido("arquivo de contexto", rel, avaliar_contexto, rel)
    protegido("AGENTS.md", "AGENTS.md", avaliar_agents)
    protegido("varredura de .ai/", ".ai", regra_no_framework_files_in_ai)
    protegido("varredura de .ai/context/", ".ai/context", regra_context_summary_file_forbidden)
    aplicar_isencao_por_estado()


# --------------------------------------------------------------------------------- saída
def imprimir_rules():
    """Formato estável: id<TAB>classe<TAB>classe_de_isencao. Consumido pelo check 5 de
    validate-source.sh e pela suíte adversarial, nos dois sentidos."""
    for rid in sorted(RULES):
        sys.stdout.write("%s\t%s\t%s\n" % (rid, RULES[rid], classe_de_isencao(rid)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=True, description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--severity", choices=("aviso", "erro"), default="aviso",
                    help="severidade das classes portada e portada_aviso. NÃO governa "
                         "contrato_novo, que nasce e permanece em erro.")
    ap.add_argument("--repo-class-severity", choices=("aviso", "erro"), default="erro",
                    help="severidade de achado sobre caminho de classe REPOSITÓRIO. O "
                         "install-check usa aviso: conteúdo não governado pelo framework "
                         "não bloqueia instalação.")
    ap.add_argument("--json", action="store_true", help="emite os achados em JSON")
    ap.add_argument("--print-rules", action="store_true",
                    help="lista canônica das regras que este motor executa")
    args = ap.parse_args(argv)

    if args.print_rules:
        return imprimir_rules()

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        sys.stderr.write("erro: --root não é diretório: %s\n" % root)
        return 1

    del ACHADOS[:]
    CFG["severidade_portadas"] = args.severity
    CFG["severidade_repositorio"] = args.repo_class_severity
    avaliar(root)

    achados = sorted(ACHADOS, key=lambda a: (a[1], a[0], a[2]))
    erros = [a for a in achados if a[3] == "erro"]

    if args.json:
        sys.stdout.write(json.dumps(
            [{"regra": r, "caminho": c, "mensagem": m, "severidade": s}
             for r, c, m, s in achados], ensure_ascii=False, indent=2) + "\n")
    else:
        for r, c, m, s in achados:
            sys.stdout.write("  %-5s %-30s %s: %s\n" % (s, r, c, m))
        sys.stdout.write(
            "check-artifacts: %d achado(s) · %d erro(s) · %d aviso(s) · "
            "severidade das portadas: %s\n"
            % (len(achados), len(erros), len(achados) - len(erros), args.severity))

    if erros:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
