#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI SLDC Framework — motor de lint dos artefatos do repositório filho.

Python 3 da stdlib. Nenhuma dependência instalável.

Uso:
  check-artifacts.py [--root DIR] [--severity aviso|erro]
                     [--repo-class-severity aviso|erro] [--json]
  check-artifacts.py --print-rules

A tabela RULES abaixo é a LISTA CANÔNICA do que este motor executa, exposta por
--print-rules e confrontada com .ai/lint/rules.yaml NOS DOIS SENTIDOS pelo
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
import shutil
import subprocess
import sys

# --------------------------------------------------------------------- tabela canônica
# id da regra -> classe. Classe governa a severidade efetiva (ver severidade_efetiva).
RULES = {
    "template-no-na": "portada_aviso",
    "id-format": "portada",
    "slice-allowed-files": "contrato_novo",
    "slice-verification": "contrato_novo",
    "slice-out-of-scope": "contrato_novo",
    "report-baseline": "contrato_novo",
    "report-diff-planned-vs-real": "contrato_novo",
    "context-summary-section": "contrato_novo",
    "context-summary-file-forbidden": "contrato_novo",
    "context-pattern-evidence": "contrato_novo",
    "context-debt-alternative": "contrato_novo",
    "context-format-stub": "contrato_novo",
    "context-line-budget": "contrato_novo",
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
    "spec-req-ids": "portada",
    "spec-traceability": "portada",
    "spec-ears-format": "portada_aviso",
    "spec-acceptance-testable": "portada_aviso",
    "spec-line-budget": "portada_aviso",
    "spec-never-mechanism": "contrato_novo",
    "spec-external-verified": "contrato_novo",
    "spec-external-assumed": "contrato_novo",
    "contract-consumers-evidence": "contrato_novo",
    "contract-breaking-versioning": "contrato_novo",
    "task-requirements-link": "contrato_novo",
    "planning-contract-gate": "contrato_novo",
    "slice-row-exists": "contrato_novo",
    "tasks-parallel-disjoint": "portada_aviso",
    "checkpoint-status-enum": "contrato_novo",
    "checkpoint-required-approved": "contrato_novo",
    "checkpoint-decision-quote": "contrato_novo",
    "checkpoint-quote-paraphrase": "contrato_novo",
    "checkpoint-decision-ref": "contrato_novo",
    "waiting-room-transition": "contrato_novo",
    "gate1-written-by-checkpoint": "contrato_novo",
    "checkpoint-waiver-coherent": "contrato_novo",
    "pr-status-enum": "contrato_novo",
    "state-pr-reference": "contrato_novo",
    "ai-review-mode-required": "contrato_novo",
    "ai-review-independence-evidence": "contrato_novo",
    "ai-review-self-reviewed-warning": "contrato_novo",
    "regression-against-baseline": "contrato_novo",
    "baseline-before-first-task": "contrato_novo",
    "enum-ai-review": "portada",
    "enum-pr-review": "portada",
    "ai-review-sections-filled": "contrato_novo",
    "ai-review-fixed-prompt": "contrato_novo",
    "ai-review-finding-probed": "contrato_novo",
    "pr-not-guarantees-filled": "contrato_novo",
    "pr-breaking-declared": "contrato_novo",
    "l4-planning-artifacts": "contrato_novo",
    "l4-rollback-when-operational": "contrato_novo",
    "l5-risk-review": "contrato_novo",
    "l5-approval-anchored": "contrato_novo",
    "planning-flag-has-section": "contrato_novo",
    "safety-flag-has-section": "contrato_novo",
    "rollback-validated-evidence": "contrato_novo",
    "breaking-consumers-evidence": "contrato_novo",
    "risk-review-verdict": "contrato_novo",
    "spec-lens-before-gate1": "contrato_novo",
    "escalation-operational": "contrato_novo",
    "state-required-from-planning": "contrato_novo",
    "level-artifact-coherent": "contrato_novo",
    "artifact-above-level": "contrato_novo",
    "reclassification-recorded": "contrato_novo",
    "reclassification-down-premise": "contrato_novo",
    "delivery-map-parallel-disjoint": "portada_aviso",
    "cross-delivery-conflict": "portada_aviso",
    "task-issue-multidev": "portada_aviso",
    "state-closed-followup": "contrato_novo",
    "followup-tracked-ref": "portada",
    "retention-order": "contrato_novo",
    "audit-record-schema": "contrato_novo",
    "audit-no-person": "portada_aviso",
    "metrics-source-required": "contrato_novo",
    "closeout-durable-knowledge": "contrato_novo",
    "learning-debt-proposal": "contrato_novo",
}

# As DUAS regras do closeout que NÃO estão na tabela acima, e por quê.
#
# `backlog-ref-verifiable` e `archive-immutable` têm executor PRÓPRIO — as camadas 2b e 3 de
# .ai/metrics/verify.sh —, e por isso não aparecem em RULES: a tabela é a lista
# canônica do que ESTE motor executa, e declarar aqui regra que ele não roda seria
# exatamente a mentira que a tabela existe para impedir.
#
# As duas precisam de coisa que este motor não tem e não deve ter: uma consulta ao GitHub
# (a issue existe?) e uma consulta ao git (o arquivo foi tocado depois do closed_at?). Um
# motor de lint de artefato que abre subprocesso de rede por achado é um motor que ninguém
# roda em medição de mutação. O catálogo (.ai/lint/rules.yaml) declara as duas com o
# executor real, e o check 5 confronta o executor contra o script que existe em disco.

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
    # As TRÊS primeiras regras de classe `progressao` do framework. Elas existem para
    # impedir que a entrega AVANCE sem gate, e entrega parada não avança: silenciam em
    # entrega com final_status no enum. As regras de spec e de contract-check NÃO entram
    # aqui — spec com REQ duplicado continua errada numa entrega congelada, e por isso
    # ficam no default `integridade`.
    "planning-contract-gate": "progressao",
    "task-requirements-link": "progressao",
    "slice-row-exists": "progressao",
    # A família do checkpoint se divide pela MESMA linha. Congelar uma entrega com gate
    # aberto é legítimo — a entrega parou de avançar, e era disso que o gate tratava. Já
    # congelar uma entrega com CITAÇÃO FABRICADA não é legítimo nenhum: a fabricação não
    # deixa de ser fabricação porque a entrega fechou.
    "checkpoint-required-approved": "progressao",
    "waiting-room-transition": "progressao",
    "checkpoint-status-enum": "integridade",
    "checkpoint-decision-quote": "integridade",
    "checkpoint-quote-paraphrase": "integridade",
    "checkpoint-decision-ref": "integridade",
    "gate1-written-by-checkpoint": "integridade",
    # A dispensa que contradiz o gatilho declarado é o avaliado escrevendo `obrigatorio:
    # false` contra o próprio risco. Não deixa de ser contradição porque a entrega fechou —
    # e, se fosse `progressao`, a entrega fechada se isentaria da trava que julga a dispensa
    # dela (DEC-015, item 11).
    "checkpoint-waiver-coherent": "integridade",
    # A família do PR se divide pela MESMA linha. Entrega congelada não avança, então o
    # gate de AI Review, o cruzamento do DoR com o card e a exigência de baseline silenciam
    # nela. Já modo fora do enum, independência declarada sem âncora e regressão chamada de
    # pré-existente sem o teste no baseline NÃO deixam de ser defeito porque a entrega
    # fechou: congelar com evidência fabricada não é legítimo nenhum.
    "ai-review-mode-required": "progressao",
    "baseline-before-first-task": "progressao",
    "pr-status-enum": "integridade",
    "state-pr-reference": "integridade",
    "ai-review-independence-evidence": "integridade",
    "ai-review-self-reviewed-warning": "integridade",
    "regression-against-baseline": "integridade",
    "enum-ai-review": "integridade",
    "enum-pr-review": "integridade",
    "ai-review-sections-filled": "integridade",
    "ai-review-fixed-prompt": "integridade",
    "ai-review-finding-probed": "integridade",
    "pr-not-guarantees-filled": "integridade",
    "pr-breaking-declared": "integridade",
    # A família do Level 4/5 se divide pela MESMA linha, e o par que a prova é o mesmo
    # movimento das duas anteriores: congelar uma entrega com o PLANEJAMENTO incompleto é
    # legítimo (a entrega parou de avançar, e era disso que o gate tratava), enquanto
    # congelar uma entrega que declara `rollback_validated: true` sem ter exercitado o
    # rollback não é — a fabricação não deixa de ser fabricação porque a entrega fechou.
    "l4-planning-artifacts": "progressao",
    "l4-rollback-when-operational": "progressao",
    "l5-risk-review": "progressao",
    "l5-approval-anchored": "progressao",
    "spec-lens-before-gate1": "progressao",
    # `assumido` no comportamento externo bloqueia a APROVAÇÃO: entrega congelada não
    # avança, então a regra silencia nela. A FORMA da verificação é integridade.
    "spec-external-assumed": "progressao",
    "rollback-validated-evidence": "integridade",
    # DEC-015, parte 1: o booleano de planejamento ou de safety em `true` sem a seção em
    # disco é FABRICAÇÃO, como `rollback_validated: true` sem a validação — e fechar a
    # entrega não a desfaz. Por isso `integridade`, e não a `progressao` da família: as
    # regras que exigem o booleano silenciam na entrega fechada; a que confere o que o
    # booleano afirma, não.
    "planning-flag-has-section": "integridade",
    "safety-flag-has-section": "integridade",
    "breaking-consumers-evidence": "integridade",
    "risk-review-verdict": "integridade",
    "escalation-operational": "integridade",
    "delivery-map-parallel-disjoint": "integridade",
    "cross-delivery-conflict": "integridade",
    "task-issue-multidev": "integridade",
    # As TRÊS regras do nível lido do disco (DEC-015, parte 2) são `integridade`: estado
    # ausente onde o planning.md existe, nível do estado contra o do artefato, e artefato
    # acima do nível. Nenhuma existe para impedir avanço; existem para que rebaixar o nível
    # ou omitir o estado não desligue em silêncio as travas que o nível liga.
    "state-required-from-planning": "integridade",
    "level-artifact-coherent": "integridade",
    "artifact-above-level": "integridade",
    # A reclassificação após a spec (DEC-014, S4). A SEÇÃO é `progressao`: ela existe para
    # que a entrega não chegue ao Gate 1 sem o nível reavaliado, e entrega parada não chega
    # a gate nenhum — inclusive a que fechou antes de a seção existir. A PREMISSA da descida
    # é `integridade`: descer de nível sem premissa não deixa de ser classificação para
    # baixo sem rastro porque a entrega fechou.
    "reclassification-recorded": "progressao",
    "reclassification-down-premise": "integridade",
    # A família do CLOSEOUT é a primeira que NÃO se divide: as DEZ regras da família são
    # `integridade`, todas — as OITO deste motor, abaixo, mais as DUAS cujo executor é o
    # verify.sh (backlog-ref-verifiable e archive-immutable). O motivo é que nenhuma delas
    # existe para impedir avanço — a entrega já parou. Elas existem para impedir que o
    # RASTRO DO FECHAMENTO seja fabricado: dívida obrigatória declarada fechada, âncora
    # apontando para issue inexistente, artefato removido antes de o registro existir,
    # número de métrica sem fonte.
    #
    # Dar `progressao` a qualquer uma delas seria conceder isenção pelo PRÓPRIO CAMPO que a
    # regra avalia: `state-closed-followup` lê `final_status`, e é `final_status` no enum
    # que concede a isenção. A entrega se isentaria da trava que julga o fechamento dela
    # escrevendo o valor que a trava existe para verificar.
    "state-closed-followup": "integridade",
    "followup-tracked-ref": "integridade",
    "retention-order": "integridade",
    "audit-record-schema": "integridade",
    "audit-no-person": "integridade",
    "metrics-source-required": "integridade",
    "closeout-durable-knowledge": "integridade",
    "learning-debt-proposal": "integridade",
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
# (.ai/templates/delivery-state.md) e com a versão declarada no registry. Três
# lugares declarando a versão e nenhum check confrontando-os é como uma versão vigente se
# torna duas — foi o que aconteceu na origem: um arquivo exemplificava "3.1" e falava em
# "aceita qualquer 3.x" enquanto o registry declarava piso "4.0".
SCHEMA_VERSION = "2.0"

# Piso do framework. Não existe estado em formato anterior e não há migração para versões
# inexistentes: schema_version menor que o piso é achado, nunca candidato a migração.
SCHEMA_PISO = (2, 0)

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
FINAL_STATUS_ENUM = ("closed", "closed_with_required_follow_up_tracked",
                     "blocked_by_required_follow_up", "frozen")

# Prefixo da família de fechamento. A família tem DOIS membros nesta versão — `closed` e
# `closed_with_required_follow_up_tracked` —, e o segundo entrou SEM que nenhuma regra
# fosse reescrita, porque a verificação sempre foi por prefixo. Era disso que a decisão de
# verificar por prefixo tratava.
#
# `blocked_by_required_follow_up` NÃO pertence à família: é a entrega que não fechou, e
# `state-closed-followup` não morde nela — é precisamente o valor que ela deveria ter.
FINAL_STATUS_FAMILIA_FECHADA = "closed"

# Status admitidos quando a entrega declara final_status. BLOCKED* entra porque entrega
# bloqueada pode ser congelada; IMPLEMENTING_TASK não entra, e é exatamente o caso que a
# origem deixava passar.
STATUS_TERMINAIS = ("DONE", "CLOSEOUT", "MERGED_OR_ACCEPTED")
STATUS_TERMINAL_PREFIXO = "BLOCKED"

# ------------------------------------------- planejamento Level 3: spec e contract check
# ------------------------------------------------------- forma e teto de .ai/context/
# Teto de linhas de um arquivo de contexto. O teto é do stub (stubs/context-stub.md: "Teto
# de 80 linhas"), e a regra que o lê é ERRO, diferente do teto da spec: arquivo de contexto
# acima do teto deixa de ser lido, e o que não é lido não governa nada — enquanto uma spec
# longa ainda é lida.
#
# ESTE É O ÚNICO LUGAR QUE DECLARA O NÚMERO. O passo 4 de check-examples.sh o LÊ desta
# constante em vez de redeclará-lo; duas declarações do mesmo teto em dois executores é a
# trava que existe em dois lugares e concorda em nenhum.
CONTEXT_TETO_LINHAS = 80

# Títulos de seção admitidos num arquivo de contexto, normalizados. Fora do cabeçalho
# (título do arquivo + blockquote) e de `## Resumo`, todo conteúdo mora em `## Padrão:`.
#
# A verificação é de FORMA, e o que ela protege é a regra de leitura em dois tempos: o
# agente lê `## Resumo` e decide se segue. Prosa livre entre os padrões é conteúdo que a
# leitura em dois tempos NUNCA alcança — presente no arquivo e invisível ao leitor.
CONTEXT_SECAO_RESUMO = "resumo"
CONTEXT_PREFIXOS_PADRAO = ("padrão:", "padrao:")

# ---------------------------------------------------- os artefatos da entrega, por nome
# O nome é CONTRATO: o verificador encontra o artefato por nome e cada parte dele por
# SEÇÃO. Instância fora do padrão existe em disco e é invisível ao lint — artefato presente
# com governança ausente, que é a pior combinação possível.

PLANNING_NOME = "planning.md"
SAFETY_NOME = "safety.md"
INTAKE_NOME = "intake.md"
APPROVALS_NOME = "approvals.md"
PREFIXO_REVIEW_RECORD = "review-record-"

# As SEIS seções que denunciam a presença do BLOCO DE CONTRATO em `planning.md`.
# LISTA FECHADA e declarada, como SAFETY_SECOES_RISCO, e pela MESMA razão: no formato
# consolidado o bloco de contrato é (OPCIONAL — obrigatória se a mudança toca contrato), e
# exigir 'Consumers encontrados' de toda planning.md acusaria a deleção que o próprio
# template manda fazer em entrega que não toca contrato nenhum.
#
# A trava não se move de lugar, e é importante dizer ONDE ela está: o que obriga o bloco a
# existir é `planning.has_contract_change` + `planning.contract_check_done` no estado,
# cobrados por `planning-contract-gate`, e `tasks.*.contains_breaking_change`, cobrado por
# `breaking-consumers-evidence` — que EXIGE o bloco em disco.
PLANNING_SECOES_CONTRATO = (
    ("superfície afetada", "superficie afetada"),
    ("antes × depois", "antes x depois"),
    ("consumers encontrados",),
    ("compatibilidade",),
    ("versionamento e convivência", "versionamento e convivencia"),
    ("decisão necessária", "decisao necessaria"),
)

# Teto de linhas da spec em Level 3. O teto é do template (.ai/templates/planning.md), e a
# regra que o lê é AVISO: spec de 42 linhas não deve bloquear ninguém.
SPEC_TETO_LINHAS = 40
SPEC_NIVEL_DO_TETO = 3

# As duas seções de RISCO do bloco de spec. Ficam FORA de SPEC_SECOES, e portanto fora do
# teto de 40 linhas: o teto mede prosa de requisito, e contar invariante e verificação nele
# ensinaria a declarar menos risco para caber.
SECAO_NUNCA = ("nunca pode acontecer",)
SECAO_EXTERNO = ("comportamento externo",)
# A forma da célula "Como foi verificado". `assumido` é forma VÁLIDA antes da aprovação — é
# a pergunta em aberto escrita — e bloqueia a partir do momento em que a entrega avança.
EXTERNO_ASSUMIDO = "assumido"
RE_EXTERNO_VERIFICADO = re.compile(r"^(executado|lido):\s*`[^`]+`|^doc:\s*\S+")

# As SEIS seções que compõem o BLOCO DE SPEC, e o teto acima é do bloco — não do arquivo.
# LISTA FECHADA e declarada, como toda lista de seção deste motor. O teto é do bloco, e não do
# arquivo, porque `planning.md` também carrega design, mapa e estratégia de PRs.
#
# A contagem inclui o TÍTULO de cada seção e o corpo dela, e exclui linha de citação (`>`),
# que é instrução de template.
SPEC_SECOES = (
    ("objetivo e problema", "objetivo"),
    ("requisitos funcionais",),
    ("requisitos não funcionais", "requisitos nao funcionais"),
    ("critérios de aceite", "criterios de aceite"),
    ("fora de escopo",),
    ("rastreabilidade",),
)

# Os cinco padrões EARS, reduzidos aos QUATRO prefixos de linha que os distinguem.
# A verificação é de FORMA, por prefixo de linha, com fronteira de palavra e SENSÍVEL A
# CAIXA — o template escreve as palavras-chave em maiúscula. Não é NLP e não afere a
# correção semântica do requisito: "O sistema DEVE fazer tudo" passa pela forma.
RE_EARS = re.compile(r"^(?:O sistema DEVE|QUANDO|ENQUANTO|SE)\b")
EARS_PREFIXOS = ("O sistema DEVE", "QUANDO", "ENQUANTO", "SE")

# Item de requisito: "- REQ-NNN: <texto>". O id é capturado com o alfabeto permissivo de
# RE_ID de propósito: id malformado continua sendo RECONHECIDO como requisito (quem acusa o
# formato é id-format), e assim um REQ-1 duplicado não escapa de spec-req-ids por não casar.
RE_REQ_ITEM = re.compile(r"^(REQ-[A-Za-z0-9]+)\s*:\s*(.*)$")
RE_TASK_ID = re.compile(r"\bTASK-[A-Za-z0-9]+\b")
RE_REQ_ID = re.compile(r"\bREQ-[A-Za-z0-9]+\b")

# Palavras de um critério de aceite testável. Ausência de qualquer uma é achado.
CRITERIO_PALAVRAS = ("Dado", "Quando", "Então")
CRITERIO_PALAVRAS_SEM_ACENTO = {"Então": "Entao"}

# Enum de compatibilidade do contract check. Proprietário: o template
# (.ai/templates/planning.md, seção Compatibilidade). As formas sem acento entram porque o valor é
# escrito à mão por quem preenche, e recusar "compativel" seria falso-positivo.
COMPAT_ENUM = ("aditiva", "compatível", "compativel", "breaking")
COMPAT_BREAKING = "breaking"

# Resposta legítima para "nenhum consumidor encontrado". Só vale ACOMPANHADA do comando de
# busca: "não há consumidor" é afirmação forte, e o que a sustenta é a busca que voltou
# vazia — nomeada, copiável e re-executável por quem revisa.
CONSUMERS_NENHUM = ("nenhum", "nenhum encontrado", "nenhum consumidor", "nenhuma")

# Campos booleanos de planning{}. COERÇÃO NÃO ABRE GATE: ausência conta como false, e 0, 1,
# "true", "false" e "no" NÃO satisfazem. Só o booleano true satisfaz.
PLANNING_CAMPOS = ("clarification_done", "has_contract_change", "has_schema_change",
                   "has_new_dependency", "writes_third_party", "contract_check_done",
                   "gate1_approved", "spec_review_done", "design_doc_done",
                   "delivery_map_done", "pr_strategy_done", "risk_review_done",
                   "is_operational", "rollback_plan_done")

# As PORTAS DE MÃO ÚNICA que disparam a lente adversarial de spec antes do Gate 1: contrato,
# schema, dependência nova e escrita em terceiro. O gatilho é o RISCO, não o nível.
# FAIL-CLOSED: só o booleano false dispensa a lente — ausência, null, 0 e "false" contam como
# porta aberta, porque campo ausente que dispensaria um gate conta como presente.
PORTAS_DE_MAO_UNICA = ("has_contract_change", "has_schema_change", "has_new_dependency",
                       "writes_third_party")

# Nível mínimo em que cada trava de planejamento morde.
NIVEL_PLANEJAMENTO = 3   # task-requirements-link
NIVEL_CARD = 2           # slice-row-exists — ver limite_declarado_card_level_1

# ----------------------------------- checkpoint humano: a família anti-autoaprovação
# Enum extraído do ESQUELETO do template, como os demais. Confrontado pelo check 1.
CHECKPOINT_STATUS_ENUM = ("pending", "approved", "rejected")
CHECKPOINT_APROVADO = "approved"
CHECKPOINT_PENDENTE = "pending"
CHECKPOINT_REJEITADO = "rejected"

# Gate de escopo e contrato (.ai/agent/human-gates.md). É o único gate que escreve campo
# de planning{}, e por isso o único com regra que o liga ao checkpoint.
GATE_ESCOPO = "1"

# Gate de decisão técnica e Gate de PR Review (.ai/agent/human-gates.md). O Gate 2 ganhou
# gatilho verificável na DEC-015 (item 10): `planning.is_operational = true` em Level 4 ou
# mais. O Gate 3 é obrigatório SEMPRE, e por isso nunca admite `obrigatorio: false`.
GATE_DECISAO_TECNICA = "2"
GATE_PR_REVIEW = "3"

# As portas que tornam o Gate 1 obrigatório, pela lista de human-gates.md: contrato, schema
# e integração externa (DEC-015, item 9, Q1 respondida: estender a regra, não estreitar o
# texto). `has_new_dependency` é porta de mão única da LENTE, mas não está na lista do Gate 1.
# ESTRITO: só o booleano true obriga o gate. Campo ausente ou em coerção não abre esta
# perna — o tipo é de state-form-comprehensible, e a porta aberta por ausência é da lente.
PORTAS_DO_GATE_1 = ("has_contract_change", "has_schema_change", "writes_third_party")

# Níveis em que cada camada de evidência passa a ser exigida.
NIVEL_EVIDENCIA = 3        # decision_quote e decision_ref começam a morder
NIVEL_ANCORA_SEMPRE = 5    # decision_ref é ERRO mesmo sem `gh` disponível

# Campos do item de checkpoint que são STRING ou null. Tipo é FORMA (integridade, nunca
# silencia); conteúdo é das regras de evidência. A divisão é a mesma dos booleanos de
# planning{}, e pela mesma razão: na origem, decision_quote: 42 era aceito como "as
# palavras do humano".
CHECKPOINT_CAMPOS_TEXTO = ("title", "gate", "status", "decision", "decision_quote",
                           "decision_ref")

SALA_DE_ESPERA = "WAITING_HUMAN_CHECKPOINT"
ESTADO_TASKING = "TASKING"

# ------------------------------- PR, independência do revisor e baseline estruturado
# Enum extraído do ESQUELETO do template (prs.PR-001.status), como os demais, e
# confrontado pelo check 1.
PR_STATUS_ENUM = ("planned", "open", "reviewing", "approved", "merged", "closed")

# Enums de propriedade do REGISTRY (.ai/agent/registry.md). Não estão no esqueleto porque
# o esqueleto declara `ai_review_mode: null`, que é o valor do PR ainda não revisado — e o
# vocabulário dos valores mora onde está a definição de cada um. O check 5 confronta cada
# valor destas três constantes com o registry, como já fazia com CONTEXT_PATTERN_STATUS.
AI_REVIEW_MODE_ENUM = ("independent", "self_reviewed")
MODO_INDEPENDENTE = "independent"
MODO_AUTOREVISAO = "self_reviewed"
AI_REVIEW_RECOMMENDATION_ENUM = ("ok_for_human_review", "request_changes",
                                 "needs_human_judgment")
PR_REVIEW_DECISION_ENUM = ("approve", "approve_with_notes",
                           "approve_with_required_follow_up", "request_changes",
                           "needs_human_judgment")

# Vocabulário da entrada de regressions_detected[]. Proprietário: a linha "Formato de
# entrada de `regressions_detected`" de .ai/templates/delivery-state.md, confrontada
# literal por literal pelo check 1 — o esqueleto declara a lista VAZIA, então não há enum a
# extrair com json.loads, e constante sem confronto drifta em silêncio.
REGRESSION_TYPE_ENUM = ("contract_change", "semantic_change", "flaky", "preexisting")
REGRESSION_PREEXISTENTE = "preexisting"
REGRESSION_RESOLUTION_ENUM = ("fixed", "accepted_as_breaking", "reverted")

# Níveis em que cada trava do estágio de PR passa a morder.
NIVEL_AI_REVIEW = 2        # ai-review-mode-required: o modo é obrigatório a partir do L2
NIVEL_BASELINE = 3         # baseline-before-first-task

# Campos do item de prs{} que são STRING ou null, e o container de lista. Mesma divisão
# TIPO x GATE dos booleanos de planning{} e dos campos de checkpoint.
PR_CAMPOS_TEXTO = ("title", "status", "ai_review_mode", "independence_evidence")
PR_FORMAS_LISTA = ("tasks",)
BASELINE_CAMPOS_TEXTO = ("command", "captured_at")

# Seções (OBRIGATÓRIA) da triagem que têm de vir preenchidas ou com a palavra `nenhum`.
# As categorias de busca (scope creep, edge case, rollback...) NÃO são seção: elas moram no
# prompt fixo, porque o registro guarda o que a sonda confirmou, e não uma resposta por
# categoria — seção por categoria é onde a suspeita sem sonda vira achado.
AI_REVIEW_SECOES = (
    ("modo de revisão", "modo de revisao"),
    ("prompt do revisor",),
    ("achados confirmados",),
    ("notas",),
    ("passada de correção", "passada de correcao"),
    ("recomendação", "recomendacao"),
)
SECAO_PROMPT = ("prompt do revisor",)
SECAO_ACHADOS_CONFIRMADOS = ("achados confirmados",)

# O PROMPT FIXO do revisor isolado. Proprietário: o bloco `## Prompt fixo do revisor` de
# .ai/skills/ai-review.md, confrontado com esta constante pelo check 1 de validate-source.sh
# — constante sem confronto drifta em silêncio. As três vagas são o ÚNICO texto que muda
# de uma revisão para outra; o resto é copiado palavra por palavra, e resumo do autor no
# lugar do pedido literal é a contaminação que o revisor isolado existe para evitar.
PROMPT_VAGAS = ("<pedido literal>", "<caminho do plano>", "<comando do diff>")
PROMPT_FIXO_REVISOR = """Você revisa uma mudança que não escreveu. Você recebe o pedido \
literal do usuário, o caminho do plano e o comando que mostra o diff, e nada mais: não \
leia a seção Verificação nem o resumo de quem implementou antes de formar o seu julgamento.

Procure: o que o diff faz além do pedido; critério do plano sem teste; contrato diferente \
do declarado no plano; padrão do repositório contrariado; caso de borda não tratado; \
arquivo fora dos permitidos da fatia; risco operacional, como duplicidade, entidade presa \
em estado intermediário ou perda de mensagem; rollback ausente quando o plano o exige; \
descrição do PR que não corresponde ao diff.

Só é achado o que você confirmou com uma sonda descartável: um comando, um teste ou um \
script que você rodou, cuja saída mostra o defeito, e que não fica no repositório. Para \
cada achado, devolva o defeito em uma frase, a sonda e o que ela mostrou. O que você \
suspeita e não confirmou é nota, e vai numa lista separada.

Termine com um único valor: ok_for_human_review, request_changes ou needs_human_judgment.

Pedido literal:
<pedido literal>

Plano:
<caminho do plano>

Diff:
<comando do diff>"""

# Resposta que conta como conteúdo numa seção de achado. `nenhum` é um resultado, não uma
# omissão; seção vazia é reprovação.
AI_REVIEW_VAZIO_VALIDO = ("nenhum", "nenhuma")

# ------------------------------- Level 4 e 5: risco, rollback, breaking e cruzamento
# O preço do Level 5 é o que o torna seguro. A tentação aqui é a oposta da do Level 1: em
# vez de cerimônia sobre o trivial, DESCONTO sobre o crítico. Toda vez que um artefato de
# L4/L5 é "pulado porque dá no mesmo", o nível virou L3 com nome maior — e por isso os
# guards desta família são BLOQUEANTES e CONJUNTIVOS: não há caminho parcial.
NIVEL_L4 = 4               # l4-planning-artifacts, l4-rollback-when-operational
NIVEL_L5 = 5               # l5-risk-review, l5-approval-anchored
NIVEL_LENTE_SEM_GATE = 3   # segunda perna de spec-lens-before-gate1 (DEC-015, item 8)

# Os TRÊS booleanos de planejamento que o Level 4 exige, na ordem do fluxo. A lente de
# spec NÃO está aqui: ela é exigida pela porta de mão única (spec-lens-before-gate1), em
# qualquer nível, e não pelo nível. A regra é
# CONJUNTIVA e emite UM achado POR CAMPO faltante: um achado agregado ("artefatos de
# planejamento incompletos") não diz o que fazer, e o que não diz o que fazer não é
# consertado.
PLANNING_CAMPOS_L4 = ("design_doc_done", "delivery_map_done", "pr_strategy_done")

# DEC-015, parte 1: cada booleano de planejamento do Level 4 declara FEITO um bloco do
# `planning.md`, e estas são as seções do bloco que ele declara. LISTA FECHADA, na ordem
# do template (.ai/templates/planning.md, as seções "obrigatória em Level 4 e 5"). Sem
# esta tabela o booleano é a palavra do avaliado sobre a própria entrega, e a
# `level-policy` chama esse caso de fabricação. `Estado e concorrência` e `Tasks
# paralelas` NÃO entram: são condicionais (scheduler, lock; fase com mais de uma task), e
# exigi-las de todo L4 acusaria a deleção que o template manda fazer.
PLANNING_SECOES_POR_CAMPO = (
    ("design_doc_done", (
        ("abordagem escolhida",),
        ("alternativas descartadas",),
        ("fluxo",),
        ("observabilidade",),
    )),
    ("delivery_map_done", (
        ("fases",),
        ("checkpoints",),
        ("estratégia de verificação", "estrategia de verificacao"),
        ("critério de conclusão", "criterio de conclusao"),
        ("riscos da entrega",),
    )),
    ("pr_strategy_done", (
        ("prs planejados e ordem de merge",),
        ("compatibilidade entre prs",),
    )),
)

# As SEIS seções que denunciam a presença do BLOCO DE REVISÃO DE RISCO em `safety.md`.
# LISTA FECHADA e declarada.
#
# POR QUE ELA EXISTE, e por que a ausência dela NÃO afrouxa nada: `safety.md` consolida
# dois blocos INDEPENDENTES — revisão de risco e plano de rollback. Uma entrega Level 4
# operacional sem risco de segurança tem o arquivo com o bloco de rollback e SEM o de
# risco, e exigir `Veredito` ali acusaria a deleção que o próprio template manda fazer.
#
# A trava não se move de lugar: um bloco de risco PRESENTE e sem veredito continua sendo
# achado de `risk-review-verdict`, e a AUSÊNCIA do bloco de risco quando o estado declara
# `planning.risk_review_done = true` é achado de `safety-flag-has-section` (DEC-015).
# `l5-risk-review` cobra o booleano; a regra nova cobra a seção que o booleano declara.
SAFETY_SECOES_RISCO = (
    ("superfície de ataque", "superficie de ataque"),
    ("autorização", "autorizacao"),
    ("dado sensível", "dado sensivel"),
    ("falha e abuso",),
    ("reversibilidade",),
    ("achados",),
)

# Veredito da revisão de risco. Proprietário do vocabulário: o próprio template
# (.ai/templates/safety.md, seção Veredito), como a classificação de compatibilidade
# do contract-check. São valores de PROSA PT-BR, e por isso a comparação é por IGUALDADE
# da linha normalizada, nunca por token inteiro: "pode seguir" é prefixo de "pode seguir
# com as ações listadas", e casamento por token acusaria DOIS valores onde há um.
# DEC-015, parte 1: as seções que cada booleano de `safety.md` declara FEITAS.
# `risk_review_done` declara o bloco de risco INTEIRO — as seis acima mais o Veredito —, e
# `rollback_plan_done` declara as quatro seções do bloco de rollback que o template marca
# "obrigatória quando há plano de rollback". `Dados` NÃO entra: é condicional a migração
# ou escrita de schema, e exigi-la de todo plano de rollback acusaria a deleção legítima.
#
# `Validação do rollback` TAMBÉM NÃO entra (DEC-016, D-2): `rollback_plan_done` declara o
# PLANO feito, não o rollback exercitado. A skill manda deixar a seção em branco até o
# exercício, e o exercício só existe depois do código: exigi-la aqui deixava toda L4
# operacional sem caminho legítimo para TASKING. A validação se ancora no booleano
# próprio, `rollback_validated`, por `rollback-validated-evidence`.
SAFETY_SECOES_ROLLBACK = (
    ("o que pode dar errado",),
    ("desligar sem reverter",),
    ("reverter",),
)
SAFETY_SECOES_POR_CAMPO = (
    ("risk_review_done", SAFETY_SECOES_RISCO + (("veredito",),)),
    ("rollback_plan_done", SAFETY_SECOES_ROLLBACK),
)

RISK_VERDICT_ENUM = ("pode seguir", "pode seguir com as ações listadas",
                     "não pode seguir")
RISK_VERDICT_BLOQUEANTE = "não pode seguir"

# Os QUATRO campos da seção "Validação do rollback". Rollback não exercitado é INTENÇÃO, e
# `rollback_validated: true` com a seção em branco (ou com os <…> do template) é a forma de
# preenchimento que tem a aparência do campo cheio.
ROLLBACK_VALIDACAO_CAMPOS = (
    ("como foi exercitado",),
    ("quando",),
    ("resultado",),
    ("quem executou",),
)

# Formas dos campos de topo e de item que nasceram nesta versão.
ESTADO_FORMAS_BOOLEANO = ("rollback_required", "rollback_validated")
CROSS_DELIVERY_FORMAS_LISTA = ("depends_on", "conflicts_with")
TASK_FORMAS_TEXTO = ("task_issue",)
TASK_FORMAS_BOOLEANO = ("contains_breaking_change",)

# Termos que uma premissa de `assumptions` precisa trazer para que `is_operational: true`
# possa PERMANECER em Level 3. LISTA FECHADA e declarada, como a blocklist de paráfrase: a
# regra afere a PRESENÇA da premissa que nomeia a permanência no nível, nunca a validade
# dela. Ver limite_declarado_escalada_premissa em rules.yaml.
#
# O NÍVEL casa por PALAVRA INTEIRA (DEC-015, item 3), nunca por substring: por substring,
# `l3` casava dentro de `html3`, e uma premissa sem relação nenhuma com nível ("o formato
# do payload permanece o mesmo do html3") satisfazia a regra.
PREMISSA_PERMANENCIA = ("permanece",)
# O nível nomeado é o nível em que a entrega FICOU: `%d` recebe o `level` do estado.
PREMISSA_NIVEL = ("level %d", "l%d", "nivel %d")
# A escalada morde ABAIXO deste nível: é o nível para onde os gatilhos sobem a entrega.
NIVEL_ESCALADA = 4

# O nível também se lê do ARTEFATO (DEC-015, parte 2): o item `- nível:` da seção
# `Nível e risco`, no planning.md a partir do Level 3 e no intake.md no Level 2. Sem
# delivery-state.json, é dele que o motor tira o nível; com estado, os dois têm de concordar.
SECAO_NIVEL = ("nível e risco", "nivel e risco")
CAMPO_NIVEL = ("nível", "nivel")

# Artefato acima do nível classificado. O L2 não tem planning.md nem safety.md
# (.ai/agent/level-policy.md); o L3 não tem nenhuma seção que o template marca
# "obrigatória em Level 4 e 5". A lista é a desses títulos em templates/planning.md, já
# normalizados como titulo_normalizado os devolve.
NIVEL_SEM_PLANNING = 2
NIVEL_SEM_BLOCOS_L45 = 3
ARTEFATOS_ACIMA_DO_L2 = (PLANNING_NOME, SAFETY_NOME)
# A reclassificação após a spec (DEC-014, S4): a seção do planning.md, os quatro itens dela
# e o enum da decisão. A seção é OBRIGATÓRIA do Level 3 em diante, e é cobrada quando a
# entrega chega à sala de espera do Gate 1 ou passa de PLANNING.
SECAO_RECLASSIFICACAO = ("reclassificação após a spec", "reclassificacao apos a spec")
CAMPO_RECLASS_INICIAL = ("nível na classificação", "nivel na classificacao")
CAMPO_RECLASS_FINAL = ("nível após a spec", "nivel apos a spec")
CAMPO_RECLASS_DECISAO = ("decisão", "decisao")
CAMPO_RECLASS_MOTIVO = ("motivo",)
DECISAO_RECLASSIFICACAO = {"mantém": 0, "mantem": 0, "sobe": 1, "desce": -1}
MOTIVO_VAZIO = ("nenhum",)
NIVEL_RECLASSIFICACAO = 3
# A premissa da descida: LISTA FECHADA, como a da permanência. Ela nomeia o nível em que a
# entrega ficou (PREMISSA_NIVEL) e diz que desceu. Afere presença, nunca validade.
PREMISSA_DESCIDA = ("desce", "desceu", "reclassific", "permanece")

PLANNING_SECOES_L45 = (
    "abordagem escolhida", "alternativas descartadas", "fluxo", "observabilidade",
    "fases", "checkpoints", "estratégia de verificação", "critério de conclusão",
    "prs planejados e ordem de merge", "compatibilidade entre prs", "riscos da entrega",
)

# Forma mínima de uma âncora de claim em `tasks.*.task_issue`: o claim é o ASSIGNEE DA
# ISSUE, e uma issue tem número. Nome de pessoa escrito em arquivo não tem, e é exatamente
# o claim que duas sessões escrevem ao mesmo tempo sem conflito de merge visível.
RE_ANCORA_COM_NUMERO = re.compile(r"\d")

# ------------------------------------------- closeout: follow-up, retenção e arquivo morto
# Enums extraídos do ESQUELETO JSON do template, como todos os outros. O check 1 os
# confronta campo por campo com json.loads e split("|").
FOLLOWUP_STATUS_ENUM = ("open", "tracked", "done", "cancelled")
FOLLOWUP_PRIORITY_ENUM = ("low", "medium", "high", "critical")
RETENTION_STRATEGY_ENUM = ("pending", "delete_transient_artifacts",
                           "archive_closeout_only", "keep_active")

# Os TRÊS valores que tiram o follow-up da condição de dívida aberta. Qualquer outra coisa
# — "Open", "resolvido", 42, null, chave ausente — conta como ABERTA.
#
# A escolha é fail-closed e é o oposto de "valor fora do enum é ignorado": trocar a caixa de
# uma letra não pode ser a via que fecha a entrega com dívida obrigatória em pé. É a mesma
# construção de ai_review_mode, onde valor desconhecido conta como `independent`.
FOLLOWUP_RESOLVIDOS = ("tracked", "done", "cancelled")
FOLLOWUP_TRACKED = "tracked"

# Formas do item de follow_ups{} e do bloco artifact_retention{}.
FOLLOWUP_CAMPOS_TEXTO = ("title", "priority", "status", "backlog_ref", "source")
RETENTION_CAMPOS_TEXTO = ("strategy", "closeout_summary_path", "audit_record_path")
RETENTION_CAMPOS_LISTA = ("durable_knowledge_updated",)
RETENTION_CAMPOS_BOOLEANO = ("transient_artifacts_removed",)

# Arquivo morto. A convenção do prefixo `_` é UMA e vale nos dois lados, lint e instalador:
# diretório com prefixo `_` NÃO é entrega. Por isso o arquivo morto tem varredura própria —
# as regras state-* e as de artefato de entrega não o alcançam, e é correto que não
# alcancem: ele não é uma entrega em andamento.
ARQUIVO_MORTO_DIR = ".ai/deliveries/_archive"
SUFIXO_AUDIT = "-audit.json"
AUDIT_CAMPOS_OBRIGATORIOS = ("audit_schema_version", "delivery_id", "closed_at")
AUDIT_BLOCO_METRICAS = "metrics"
# A versão 1.1 do registro (DEC-014, S4) guarda o nível inicial, o final e cada
# reclassificação, com o motivo. Os três campos são OPCIONAIS na forma: um registro 1.0 não
# os tem e continua válido. Presentes, têm de ter a forma, e reclassificação sem motivo é
# achado.
AUDIT_CAMPOS_NIVEL = ("level_initial", "level_final")
AUDIT_RECLASSIFICACOES = "reclassifications"
AUDIT_VERSAO_SEM_NIVEL = "1.0"
AUDIT_CHAVE_FONTES = "sources"

# Tokens que denunciam identificador de PESSOA dentro do bloco `metrics`. LISTA FECHADA e
# declarada, como a blocklist de paráfrase.
#
# A comparação é sobre a CHAVE, em qualquer profundidade do bloco, normalizada sem acento e
# em minúsculas. Limite declarado em rules.yaml: nome de pessoa escondido num VALOR de
# string não é pego — `{"prs": "collect.sh"}` e `{"prs": "@alguem"}` são indistinguíveis
# para esta regra, e inventar heurística de nome próprio produziria falso-positivo em
# `claude-code` e em todo id de modelo.
METRICS_TOKENS_DE_PESSOA = (
    "author", "autor", "reviewer", "revisor", "approver", "aprovador",
    "assignee", "owner", "merged_by", "reviewed_by", "approved_by", "closed_by",
    "committer", "per_person", "por_pessoa", "developer", "desenvolvedor",
)

# Tamanho mínimo de uma chave de `sources` para que ela possa COBRIR um campo de `metrics`.
# Sem o piso, uma única entrada `{"l": "..."}` cobriria lead_time_* inteiro por prefixo — e
# a regra passaria a ser satisfeita por uma letra.
FONTE_PREFIXO_MINIMO = 3

# Artefatos do closeout, encontrados por NOME exato no diretório da entrega.
CLOSEOUT_NOME = "closeout.md"

# Prefixos normalizados (sem acento, minúsculas) dos três itens da seção de conhecimento
# durável do closeout. O casamento é por PREFIXO da chave do item de lista, porque a chave
# real carrega crase e caminho (`Padrões adicionados a \`.ai/context/\``) e exigir o literal
# inteiro faria a regra depender da pontuação do template.
CLOSEOUT_DURAVEL_CHAVES = ("decisoes", "padroes", "regras")
CLOSEOUT_SECAO_DURAVEL = "conhecimento durável produzido"
CLOSEOUT_SECAO_DURAVEL_SEM_ACENTO = "conhecimento duravel produzido"

# Respostas que declaram ausência de conhecimento durável, e são LEGÍTIMAS. "nenhum" é a
# resposta mais comum do artefato, e reprová-la empurraria o agente a fabricar aprendizado
# — exatamente o ruído que o anti-cerimônia desta fase existe para conter.
CLOSEOUT_DURAVEL_VAZIO_VALIDO = ("nenhum", "nenhuma", "nada")

# Seção do débito proposto no learning update, e a coluna que a regra lê.
LEARNING_SECAO_DEBITO = "débito reconhecido proposto"
LEARNING_SECAO_DEBITO_SEM_ACENTO = "debito reconhecido proposto"

# ------------------------------------------------- blocklist de paráfrase (lista FECHADA)
# A comparação é feita sobre a citação normalizada: minúsculas, sem acento, espaço em
# branco colapsado. As variantes acentuadas estão aqui VERBATIM, como declaradas na
# especificação, e colapsam nas sem acento na normalização — manter as duas formas custa
# nada e torna a lista conferível linha a linha contra a fonte.
#
# NÃO ACRESCENTE TERMO A ESTA LISTA. O teto está declarado em rules.yaml
# (limite_declarado_blocklist_parafrase): um verificador independente escreveu 18 paráfrases
# novas na linhagem de origem e 16 passaram. Blocklist é defesa em profundidade; a defesa é
# decision_ref, e o caminho para endurecer a trava é exigir a âncora, não mais regex.
PARAFRASE_BLOQUEADA = (
    # terceira pessoa sobre o aprovador
    "o usuario", "o usuário", "o humano", "o mantenedor",
    "o dev", "o time", "o chefe", "o gestor",
    # relato de ato de aprovação
    "aprovou", "rejeitou", "autorizou", "validou",
    "concordou", "confirmou", "ratificou", "deu o ok",
    "deu o go", "foi dado o go", "bateu o martelo", "houve consenso",
    "ficou acordado", "conforme alinhado", "conforme combinado", "sem objecao",
    "sem objeção", "nao objetou", "não objetou",
    # marcador de revisão em vez de fala
    "approved", "lgtm", "sign-off", "signed off",
)

# Fala literal legítima. Termo desta lista PRESENTE na citação a torna válida, mesmo que
# haja termo da blocklist depois: "aprovo, mas o time não concordou com o prazo" é fala
# literal de quem aprovou, e reprová-la empurraria o agente a NÃO copiar o que o humano
# escreveu — o oposto do objetivo.
PARAFRASE_ACEITA = (
    # primeira pessoa
    "aprovo", "concordo", "autorizo", "valido", "confirmo", "ratifico",
    "manda", "pode seguir", "prossegue", "prossiga", "segue", "vai",
    # particípio ou interjeição solta, como fala literal
    "aprovado", "ok", "ok!", "beleza", "fechado", "certo", "isso",
)

# Mapa de remoção de acento. Tabela fechada e explícita: nenhuma dependência instalável, e
# unicodedata.normalize resolveria o caso mas trataria também formas que não interessam.
SEM_ACENTO = {
    "á": "a", "à": "a", "ã": "a", "â": "a", "ä": "a",
    "é": "e", "è": "e", "ê": "e", "ë": "e",
    "í": "i", "ì": "i", "î": "i", "ï": "i",
    "ó": "o", "ò": "o", "õ": "o", "ô": "o", "ö": "o",
    "ú": "u", "ù": "u", "û": "u", "ü": "u",
    "ç": "c", "ñ": "n",
}

# Status que contam como "pós-PLANNING" para planning-contract-gate. Derivado da ORDEM do
# enum, nunca de uma lista escrita à mão que drifta do esqueleto.
#
# Duas exclusões, e as duas são deliberadas:
#   WAITING_HUMAN_CHECKPOINT  é a SALA DE ESPERA do próprio gate: é onde a entrega fica
#                             legitimamente parada esperando a aprovação. Acusá-la ali
#                             transformaria o lugar certo de esperar em achado.
#   BLOCKED*                  entrega bloqueada não avançou: o bloqueio é o oposto de
#                             passar pelo gate sem satisfazê-lo.
STATUS_POS_PLANNING = tuple(
    s for s in STATUS_ENUM[STATUS_ENUM.index("PLANNING") + 1:]
    if s != "WAITING_HUMAN_CHECKPOINT" and not s.startswith(STATUS_TERMINAL_PREFIXO)
)

# Status que contam como "a ENTREGA está em fase de PR". É o gatilho das regras do estágio
# de PR, e é deliberadamente o status da ENTREGA, nunca o `prs.*.status`: na origem a regra
# olhava o status do PR, e o valor `"open"` — valor canônico do próprio template — isentava
# o PR do AI Review. Quando o gatilho é um campo que o avaliado escolhe, ele escolhe o valor
# que isenta.
#
# Derivado da ORDEM do enum, como STATUS_POS_PLANNING, e por isso cobre REVIEWING_PR,
# WAITING_HUMAN_REVIEW, MERGED_OR_ACCEPTED, CLOSEOUT e DONE. BLOCKED* fica fora: entrega
# bloqueada não avançou, e o bloqueio é o oposto de passar pelo gate sem satisfazê-lo.
STATUS_FASE_DE_PR = tuple(
    s for s in STATUS_ENUM[STATUS_ENUM.index("REVIEWING_PR"):]
    if not s.startswith(STATUS_TERMINAL_PREFIXO)
)

# Status de task que contam como "in_progress ou além" para baseline-before-first-task.
# Derivado da ORDEM do enum de task: in_progress, done, reviewing, changes_requested.
# pending, ready e blocked ficam fora — task que não começou não exige baseline capturado.
TASK_STATUS_EM_DIANTE = TASK_STATUS_ENUM[TASK_STATUS_ENUM.index("in_progress"):]
# Derivado da mesma ORDEM: ready e tudo depois. `pending` é a única task que ainda não foi
# declarada pronta, e a prontidão é a linha de fatia completa — o estado não guarda mais
# `definition_of_ready` (DEC-012, parte 4): o status é o que o git não sabe.
TASK_STATUS_PRONTA = TASK_STATUS_ENUM[TASK_STATUS_ENUM.index("ready"):]

# Formas do estado, por campo. Governa TIPO; a semântica é das regras. Validada ANTES das
# regras de conteúdo: na origem, "CHK-001": "pending" deixava o container não-vazio e a
# lista de obrigatórios vazia, e SEIS regras silenciavam de uma vez.
ESTADO_FORMAS_LISTA = ("transitions", "usage_log", "assumptions", "open_questions",
                       "regressions_detected", "risks", "decisions")
ESTADO_FORMAS_OBJETO = ("artifacts", "tasks", "planning",
                        "human_checkpoints", "prs", "verification_baseline",
                        "cross_delivery_dependencies", "follow_ups",
                        "artifact_retention")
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
    "gh": "auto",
}
ACHADOS = []

# Resultado da detecção de `gh`, memoizado: a detecção roda UMA VEZ POR EXECUÇÃO, nunca
# por achado. None = ainda não detectado.
GH_DETECTADO = {"valor": None}

# Memo da leitura de texto, por caminho relativo. Zerado a cada execução de avaliar().
TEXTO_LIDO = {}

# Prefixos de diretório de entrega cujo estado declara final_status DENTRO do enum. Só
# esses concedem isenção, e só às regras de classe `progressao`. Valor desconhecido em
# final_status NÃO entra aqui: valor fora do enum não concede a isenção que o valor
# canônico concederia.
ENTREGAS_ISENTAS = set()

# Fatos por diretório de entrega, montados UMA vez e cruzados pelas regras de planejamento:
# o estado lido pelo leitor único, os ids de task com card em disco, o nível, e os REQ
# declarados na spec. Existe porque três regras desta fase afirmam coisas sobre a RELAÇÃO
# entre o estado e os artefatos em disco, e uma regra que reabre o arquivo por conta própria
# é a segunda leitura que discorda da primeira em silêncio.
CONTEXTO_ENTREGA = {}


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


def severidade_efetiva(regra, caminho, base=None):
    """Severidade com que o achado conta para o exit code.

    `base` é a severidade pedida pela PRÓPRIA regra, e existe para DOIS casos, os dois
    declarados em rules.yaml:

      * checkpoint-decision-ref é ERRO quando o repositório tem `gh` (a âncora externa é
        obtenível) e AVISO quando não tem (o modo arquivo continua utilizável). O achado
        sai nos dois casos; o que muda é se ele bloqueia.
      * ai-review-self-reviewed-warning é AVISO SEMPRE, e não é promovida nem por
        --severity erro. Promovê-la faria o modo HONESTO (self_reviewed, declarado)
        bloquear enquanto o modo falso (independent com âncora fabricada) passa — que é
        exatamente a assimetria que esta versão do framework existe para corrigir."""
    classe = RULES.get(regra)
    if classe is None:
        # Regra desconhecida é defeito do motor, não entrada do usuário: fail-closed.
        return "erro"
    if base is not None:
        sev = base
    elif classe == "contrato_novo":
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


def achado(regra, caminho, mensagem, severidade=None):
    """Acumula um achado. A mensagem NOMEIA o que está errado e onde: a suíte faz assert
    por fragmento de mensagem, então mensagem genérica quebra a suíte."""
    ACHADOS.append((regra, caminho, mensagem,
                    severidade_efetiva(regra, caminho, severidade)))


def gh_disponivel():
    """True quando `gh` existe no PATH **e** está autenticado.

    Decide a SEVERIDADE de checkpoint-decision-ref, nunca a existência do achado: com `gh`
    a âncora externa é obtenível e a ausência dela é erro; sem `gh` o modo arquivo continua
    utilizável e a ausência é aviso declarado.

    A detecção é memoizada: roda uma vez por execução, não por achado. O comando usado é
    `gh auth token`, que é LOCAL — `gh auth status` valida o token contra a API em algumas
    versões, e uma chamada de rede dentro de um verificador que roda centenas de vezes por
    medição de mutation é tempo que ninguém recupera. A saída é descartada sem ser lida,
    guardada ou impressa: o que interessa é o exit code, e o stdout daquele comando é um
    segredo."""
    if CFG["gh"] == "presente":
        return True
    if CFG["gh"] == "ausente":
        return False
    if GH_DETECTADO["valor"] is None:
        valor = False
        if shutil.which("gh") is not None:
            try:
                proc = subprocess.run(["gh", "auth", "token"], stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, timeout=10)
                valor = proc.returncode == 0
            except Exception:  # noqa: BLE001 — ambiente hostil não é achado de artefato
                valor = False
        GH_DETECTADO["valor"] = valor
    return GH_DETECTADO["valor"]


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
    """Devolve o texto do arquivo, ou None registrando achado com id próprio.

    LEITURA ÚNICA POR CAMINHO, memoizada. Dois caminhos do motor leem o mesmo artefato na
    mesma execução — a spec é lida pelas regras de spec e também para extrair os REQ que as
    regras de estado cruzam — e sem a memoização um arquivo ilegível produziria o MESMO
    achado duas vezes. Achado repetido não é fail-open, mas é ruído que faz o leitor
    desconfiar da contagem, e contradiz o princípio de leitor único que o estado já segue."""
    if rel in TEXTO_LIDO:
        return TEXTO_LIDO[rel]
    TEXTO_LIDO[rel] = None
    bruto, erro = ler_bytes(rel)
    if bruto is None:
        achado("file-encoding-utf8", rel, "arquivo ilegível (%s)" % erro)
        return None
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError as exc:
        achado(
            "file-encoding-utf8",
            rel,
            "não é UTF-8 válido: byte inválido no offset %d; todo artefato deste "
            "framework é UTF-8 sem BOM" % exc.start,
        )
        return None
    TEXTO_LIDO[rel] = texto
    return texto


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
    planning.md some do alvo e o motor devolve "ausência de achado" sobre um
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


# ------------------------------------------------- a tabela de fatias: uma linha por task
# A tabela `## Fatias` mora no `planning.md` a partir do Level 3 e no `intake.md` no Level 2.
# As colunas são POSICIONAIS, como em toda tabela deste motor: o cabeçalho é descartado pela
# posição, nunca pelo rótulo.
FATIAS_COLUNAS = ("task", "objetivo", "req", "arquivos permitidos", "fora de escopo",
                  "verificação", "depende de")
COL_TASK, COL_REQ, COL_ARQUIVOS, COL_FORA, COL_VERIFICACAO, COL_DEPENDE = 0, 2, 3, 4, 5, 6
CURINGAS = ("*", "?", "...", "etc", "e correlatos", "e afins")
RE_CODIGO_INLINE = re.compile(r"`([^`]+)`")


def celulas_com_escape(linha):
    """Células de uma linha de tabela, respeitando a barra invertida antes do pipe como
    pipe literal.

    Comando de verificação com pipe é comum, e sem o escape a célula se partiria em duas e
    a coluna seguinte passaria a ser lida no lugar errado."""
    t = linha.strip()
    if t.startswith("|"):
        t = t[1:]
    if t.endswith("|") and not t.endswith("\\|"):
        t = t[:-1]
    partes, atual, i = [], "", 0
    while i < len(t):
        if t[i] == "\\" and i + 1 < len(t) and t[i + 1] == "|":
            atual += "|"
            i += 2
            continue
        if t[i] == "|":
            partes.append(atual.strip())
            atual = ""
        else:
            atual += t[i]
        i += 1
    partes.append(atual.strip())
    return partes


def linhas_de_fatias(corpo):
    """[(linha, células)] das linhas de DADO da tabela de fatias, cabeçalho descartado."""
    out, dentro = [], False
    for n, linha in corpo:
        t = linha.strip()
        if not t.startswith("|"):
            dentro = False
            continue
        celulas = celulas_com_escape(t)
        if all(re.match(r"^:?-{2,}:?$", c) for c in celulas):
            continue
        if not dentro:
            dentro = True
            continue
        out.append((n, celulas))
    return out


def fatias_em_disco(rel_dir):
    """(rel do arquivo, {TASK-NNN: (linha, células)}, [(linha, TASK-NNN) duplicadas]) da
    tabela de fatias, ou (None, {}, []).

    O `planning.md` vem primeiro: quando a entrega tem os dois, a tabela do Level 3 é a que
    vale. Linha cuja primeira célula não traz id de task não é fatia e fica de fora. A
    SEGUNDA linha da mesma task não é lida como fronteira: é devolvida como duplicada, e a
    duplicata é achado — duas fronteiras para uma task é fronteira nenhuma."""
    for nome in (PLANNING_NOME, INTAKE_NOME):
        rel = artefato_em_disco(rel_dir, nome)
        if rel is None:
            continue
        secs = _secoes_de(rel)
        if secs is None:
            continue
        s = secao_por_titulo(secs, "fatias")
        if s is None:
            continue
        linhas, duplicadas = {}, []
        for n, celulas in linhas_de_fatias(s["corpo"]):
            m = RE_TASK_ID.search(desmarcar(celulas[0]))
            if m is None:
                continue
            if m.group(0) in linhas:
                duplicadas.append((n, m.group(0)))
                continue
            linhas[m.group(0)] = (n, celulas)
        return rel, linhas, duplicadas
    return None, {}, []


def _celula(celulas, i):
    return celulas[i] if len(celulas) > i else None


def regra_slice_allowed_files(rel, tid, n, celulas):
    valor = _celula(celulas, COL_ARQUIVOS)
    if valor is None:
        achado("slice-allowed-files", rel,
               "linha %d: a linha de %s tem %d colunas e a tabela de fatias tem %d — sem a "
               "coluna 'Arquivos permitidos' não existe fronteira de task"
               % (n, tid, len(celulas), len(FATIAS_COLUNAS)))
        return
    caminhos = RE_CODIGO_INLINE.findall(valor)
    if not caminhos or eh_placeholder(valor):
        achado("slice-allowed-files", rel,
               "linha %d: %s sem arquivo permitido entre crases (%r): lista vazia é valor "
               "presente, não ausência, e não declara fronteira" % (n, tid, valor))
        return
    for caminho in caminhos:
        for curinga in CURINGAS:
            if curinga in caminho.lower():
                achado("slice-allowed-files", rel,
                       "linha %d: curinga proibido nos arquivos permitidos de %s: %r "
                       "contém %r — a lista é fechada, sem curinga e sem 'etc.'"
                       % (n, tid, caminho, curinga))
                break
    fora = RE_CODIGO_INLINE.sub("", valor).strip(" ,;").lower()
    for curinga in CURINGAS:
        if curinga in fora:
            achado("slice-allowed-files", rel,
                   "linha %d: curinga proibido nos arquivos permitidos de %s: %r contém "
                   "%r — a lista é fechada, sem curinga e sem 'etc.'"
                   % (n, tid, valor, curinga))
            break


def regra_slice_out_of_scope(rel, tid, n, celulas):
    valor = _celula(celulas, COL_FORA)
    if valor is None or not sem_enfase(valor).strip(" -—") or eh_placeholder(valor):
        achado("slice-out-of-scope", rel,
               "linha %d: 'Fora de escopo' de %s vazio ou placeholder (%r): fronteira não "
               "escrita é fronteira não pensada" % (n, tid, valor))


def regra_slice_verification(rel, tid, n, celulas):
    valor = _celula(celulas, COL_VERIFICACAO)
    # Comentário de shell não é comando: `# rodar depois` entre crases é intenção, não
    # verificação executável.
    comandos = [c for c in RE_CODIGO_INLINE.findall(valor or "")
                if c.strip() and not c.strip().startswith("#")]
    if not comandos:
        achado("slice-verification", rel,
               "linha %d: %s sem comando de verificação entre crases (%r): o comando é "
               "executável e copiável" % (n, tid, valor))
        return
    for t in comandos:
        if eh_placeholder(t):
            achado("slice-verification", rel,
                   "linha %d: comando de verificação de %s é placeholder: %s" % (n, tid, t))
            continue
        tokens = set(re.split(r"[\s|;&()]+", t.lower()))
        achados_prosa = sorted(tokens & PROSA_TOKENS)
        if achados_prosa:
            achado("slice-verification", rel,
                   "linha %d: comando de verificação de %s é prosa, não comando executável: "
                   "%r contém o token de língua portuguesa %r"
                   % (n, tid, t, achados_prosa[0]))



def subsecoes(sec):
    """Subseções `###` de uma seção de nível 2, na MESMA forma que `secoes` devolve.

    É o que deixa as regras do relatório lerem a seção `Verificação — TASK-NNN` sem mudar:
    cada bloco que era seção do relatório é agora subseção dela."""
    out, atual = [], None
    for n, linha in sec["corpo_bruto"]:
        if linha.startswith("### "):
            if atual is not None:
                out.append(atual)
            titulo = linha[4:]
            atual = {"titulo": titulo.strip(), "titulo_norm": titulo_normalizado(titulo),
                     "linha": n, "corpo": [], "corpo_bruto": []}
            continue
        if atual is not None:
            atual["corpo_bruto"].append((n, linha))
            if not eh_nota(linha):
                atual["corpo"].append((n, linha))
    if atual is not None:
        out.append(atual)
    return out


def secoes_de_verificacao(secs):
    """[(rótulo, subseções)] das seções `## Verificação — TASK-NNN`, uma por task."""
    out = []
    for s in secs:
        t = s["titulo_norm"]
        if not (t.startswith("verificação") or t.startswith("verificacao")):
            continue
        m = RE_TASK_ID.search(s["titulo"])
        rotulo = "'%s' (linha %d): " % (m.group(0) if m else s["titulo"], s["linha"])
        out.append((rotulo, subsecoes(s)))
    return out


def regra_report_baseline(rel, secs, rotulo=""):
    s = secao_por_titulo(secs, "baseline")
    if s is None:
        achado("report-baseline", rel,
               rotulo + "seção obrigatória ausente: 'Baseline' — sem baseline capturado antes, "
               "nenhuma falha pode ser chamada de pré-existente")
        return
    exits = campo_de_item(s["corpo"], "exit code na árvore limpa",
                          "exit code na arvore limpa")
    if not exits:
        achado("report-baseline", rel,
               rotulo + "seção 'Baseline' (linha %d) sem a linha 'exit code na árvore limpa'"
               % s["linha"])
    else:
        for n, valor in exits:
            if eh_placeholder(valor):
                achado("report-baseline", rel,
                       rotulo + "linha %d: 'exit code na árvore limpa' é placeholder: %s"
                       % (n, valor))
    falhas = campo_de_item(s["corpo"], "falhas pré-existentes", "falhas pre-existentes")
    if not falhas:
        achado("report-baseline", rel,
               rotulo + "seção 'Baseline' (linha %d) sem a linha 'falhas pré-existentes': a lista "
               "de falhas, nome por nome, ou a palavra nenhuma" % s["linha"])
        return
    for n, valor in falhas:
        if eh_placeholder(valor):
            achado("report-baseline", rel,
                   rotulo + "linha %d: 'falhas pré-existentes' é placeholder ou vazio: %s — escreva "
                   "os nomes, ou a palavra nenhuma" % (n, valor or "(vazio)"))


def regra_report_diff(rel, secs, rotulo=""):
    s = secao_por_titulo(secs, "diff planejado × diff real", "diff planejado x diff real")
    if s is None:
        achado("report-diff-planned-vs-real", rel,
               rotulo + "seção obrigatória ausente: 'Diff planejado × diff real'")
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
                   rotulo + "linha %d: a linha 'arquivos' não tem os dois lados (planejado e real): %s"
                   % (n, t))
            break
        planejado, real = celulas[1], celulas[2]
        break
    if linha_arquivos is None:
        achado("report-diff-planned-vs-real", rel,
               rotulo + "seção 'Diff planejado × diff real' (linha %d) sem a linha 'arquivos' com "
               "planejado e real" % s["linha"])
    else:
        for nome, valor in (("planejado", planejado), ("real", real)):
            if valor is None:
                continue
            if eh_placeholder(valor):
                achado("report-diff-planned-vs-real", rel,
                       rotulo + "linha %d: lado %s da linha 'arquivos' não preenchido: %s"
                       % (linha_arquivos, nome, valor or "(vazio)"))
            elif not re.match(r"^\d+$", desmarcar(valor)):
                achado("report-diff-planned-vs-real", rel,
                       rotulo + "linha %d: lado %s da linha 'arquivos' não é contagem: %r"
                       % (linha_arquivos, nome, desmarcar(valor)))

    divs = campo_de_item(s["corpo"], "divergência", "divergencia")
    if not divs:
        achado("report-diff-planned-vs-real", rel,
               rotulo + "seção 'Diff planejado × diff real' (linha %d) sem a linha 'divergência'"
               % s["linha"])
        return
    for n, valor in divs:
        bruto = desmarcar(valor)
        if sem_enfase(valor).lower() == "nenhuma":
            if planejado and real and re.match(r"^\d+$", desmarcar(planejado)) \
                    and re.match(r"^\d+$", desmarcar(real)) \
                    and desmarcar(planejado) != desmarcar(real):
                achado("report-diff-planned-vs-real", rel,
                       rotulo + "linha %d: divergência declarada 'nenhuma' mas planejado (%s) difere "
                       "do real (%s)" % (n, desmarcar(planejado), desmarcar(real)))
            continue
        if eh_placeholder(valor) or len(bruto) < 12 or bruto in ("0", "false", "true",
                                                                '""', "[]", "{}", "-",
                                                                "null", "none"):
            achado("report-diff-planned-vs-real", rel,
                   rotulo + "linha %d: divergência com valor que NÃO dispensa a justificativa e NÃO "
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


def regra_context_format_stub(rel, secs):
    """Fora de `## Resumo` e dos blocos `## Padrão:`, não há seção nenhuma.

    Fail-closed por construção: a lista de títulos admitidos é FECHADA, então uma seção com
    título novo é achado — nunca "não reconheci, deixa passar"."""
    for s in secs:
        norm = s["titulo_norm"]
        if norm == CONTEXT_SECAO_RESUMO:
            continue
        if norm.startswith(CONTEXT_PREFIXOS_PADRAO):
            if not norm.split(":", 1)[1].strip():
                achado("context-format-stub", rel,
                       "seção de padrão sem nome na linha %d (%r): o nome do padrão é o "
                       "que o agente procura ao decidir se o arquivo se aplica"
                       % (s["linha"], s["titulo"]))
            continue
        achado("context-format-stub", rel,
               "seção %r (linha %d) fora do formato do stub: arquivo de contexto só tem "
               "'## %s' e blocos '## Padrão: <nome>'. Prosa livre é proibida — ela é "
               "conteúdo que a leitura em dois tempos nunca alcança"
               % (s["titulo"], s["linha"], CONTEXT_SECAO_RESUMO.capitalize()))
    if not padroes_de(secs):
        achado("context-format-stub", rel,
               "arquivo de contexto sem nenhum bloco '## Padrão: <nome>': resumo e nada "
               "mais passa pelas outras regras e não ensina padrão nenhum")


def regra_context_line_budget(rel, texto):
    n = len(texto.splitlines())
    if n > CONTEXT_TETO_LINHAS:
        achado("context-line-budget", rel,
               "arquivo de contexto com %d linhas e o teto é %d: acima do teto o arquivo "
               "deixa de ser lido, e o que não é lido não governa nada. Tema grande se "
               "divide em dois temas, nunca sobe o teto" % (n, CONTEXT_TETO_LINHAS))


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
                continue
    # FORMA do item de human_checkpoints{}. Mesma divisão dos booleanos de planning{}:
    # TIPO é integridade (nunca silencia) e EVIDÊNCIA é das regras da família. Na origem,
    # `decision_quote: 42` era aceito como "as palavras do humano".
    checkpoints = dados.get("human_checkpoints")
    if isinstance(checkpoints, dict):
        for cid in sorted(checkpoints):
            item = checkpoints[cid]
            if not isinstance(item, dict):
                achado("state-form-comprehensible", rel,
                       "item de human_checkpoints %r veio como %s e as regras o percorrem "
                       "como objeto: forma não compreendida é ERRO"
                       % (cid, _tipo(item)))
                continue
            for campo in CHECKPOINT_CAMPOS_TEXTO:
                if campo in item and item[campo] is not None \
                        and not isinstance(item[campo], str):
                    achado("state-form-comprehensible", rel,
                           "human_checkpoints.%s.%s veio como %s (%r), esperado string: "
                           "número, booleano, lista e objeto NÃO são as palavras de um "
                           "humano" % (cid, campo, _tipo(item[campo]), item[campo]))
            if "obrigatorio" in item and not isinstance(item["obrigatorio"], bool):
                achado("state-form-comprehensible", rel,
                       "human_checkpoints.%s.obrigatorio veio como %s (%r), esperado "
                       "booleano: COERÇÃO NÃO DISPENSA — 0, \"false\", \"no\" e null não "
                       "dispensam o checkpoint, e ausência do campo conta como true"
                       % (cid, _tipo(item["obrigatorio"]), item["obrigatorio"]))

    # FORMA do item de prs{}, do baseline e das entradas de regressions_detected[].
    #
    # A checagem de TIPO aqui não é redundante com as regras do estágio de PR: ela é o que
    # impede que um tipo errado derrube a avaliação inteira. Na origem,
    # `"failing_tests": 42` levantava TypeError e DESCARTAVA todos os achados já
    # acumulados — fail-closed no exit code, zero linhas impressas, e com duas entregas no
    # repositório a outra perdia o diagnóstico dela.
    prs = dados.get("prs")
    if isinstance(prs, dict):
        for pid in sorted(prs):
            item = prs[pid]
            if not isinstance(item, dict):
                achado("state-form-comprehensible", rel,
                       "item de prs %r veio como %s e as regras o percorrem como objeto: "
                       "forma não compreendida é ERRO" % (pid, _tipo(item)))
                continue
            for campo in PR_CAMPOS_TEXTO:
                if campo in item and item[campo] is not None \
                        and not isinstance(item[campo], str):
                    achado("state-form-comprehensible", rel,
                           "prs.%s.%s veio como %s (%r), esperado string"
                           % (pid, campo, _tipo(item[campo]), item[campo]))
            for campo in PR_FORMAS_LISTA:
                if campo in item and not isinstance(item[campo], list):
                    achado("state-form-comprehensible", rel,
                           "prs.%s.%s veio como %s e as regras o percorrem como lista: "
                           "forma não compreendida é ERRO"
                           % (pid, campo, _tipo(item[campo])))
            if "human_review_required" in item \
                    and not isinstance(item["human_review_required"], bool):
                achado("state-form-comprehensible", rel,
                       "prs.%s.human_review_required veio como %s (%r), esperado "
                       "booleano: COERÇÃO NÃO DISPENSA — 0, \"false\" e null não dispensam "
                       "a revisão humana, e ausência do campo conta como true"
                       % (pid, _tipo(item["human_review_required"]),
                          item["human_review_required"]))

    baseline = dados.get("verification_baseline")
    if isinstance(baseline, dict):
        for campo in BASELINE_CAMPOS_TEXTO:
            if campo in baseline and baseline[campo] is not None \
                    and not isinstance(baseline[campo], str):
                achado("state-form-comprehensible", rel,
                       "verification_baseline.%s veio como %s (%r), esperado string"
                       % (campo, _tipo(baseline[campo]), baseline[campo]))
        if "failing_tests" in baseline \
                and not isinstance(baseline["failing_tests"], list):
            achado("state-form-comprehensible", rel,
                   "verification_baseline.failing_tests veio como %s (%r) e as regras o "
                   "percorrem como lista: forma não compreendida é ERRO, e NUNCA exceção "
                   "— na origem este tipo errado descartava todos os achados já "
                   "acumulados" % (_tipo(baseline["failing_tests"]),
                                   baseline["failing_tests"]))
        else:
            nomes = baseline.get("failing_tests")
            if isinstance(nomes, list):
                for i, nome in enumerate(nomes):
                    if not isinstance(nome, str):
                        achado("state-form-comprehensible", rel,
                               "verification_baseline.failing_tests[%d] veio como %s "
                               "(%r), esperado string: nome de teste é o que a execução "
                               "imprimiu" % (i, _tipo(nome), nome))

    regressoes = dados.get("regressions_detected")
    if isinstance(regressoes, list):
        for i, entrada in enumerate(regressoes):
            if not isinstance(entrada, dict):
                achado("state-form-comprehensible", rel,
                       "regressions_detected[%d] veio como %s e as regras a percorrem "
                       "como objeto {test, type, resolution}: forma não compreendida é "
                       "ERRO" % (i, _tipo(entrada)))
                continue
            for campo in ("test", "type", "resolution"):
                if campo in entrada and entrada[campo] is not None \
                        and not isinstance(entrada[campo], str):
                    achado("state-form-comprehensible", rel,
                           "regressions_detected[%d].%s veio como %s (%r), esperado "
                           "string" % (i, campo, _tipo(entrada[campo]), entrada[campo]))

    # FORMA dos campos que nasceram com o Level 4/5. Mesma razão de `failing_tests`: tipo
    # errado aqui NÃO pode levantar exceção e NÃO pode virar ausência silenciosa —
    # `rollback_validated: "true"` tem de ser achado em vez de satisfazer, de um lado, ou
    # derrubar a avaliação das outras entregas, do outro.
    for campo in ESTADO_FORMAS_BOOLEANO:
        if campo in dados and not isinstance(dados[campo], bool):
            achado("state-form-comprehensible", rel,
                   "%s veio como %s (%r), esperado booleano: coerção NÃO declara nada — "
                   "\"true\" não é true, e `rollback_validated` é o campo que afirma que o "
                   "rollback foi EXERCITADO" % (campo, _tipo(dados[campo]), dados[campo]))
    cruzamento = dados.get("cross_delivery_dependencies")
    if isinstance(cruzamento, dict):
        for campo in CROSS_DELIVERY_FORMAS_LISTA:
            if campo in cruzamento and not isinstance(cruzamento[campo], list):
                achado("state-form-comprehensible", rel,
                       "cross_delivery_dependencies.%s veio como %s e as regras o "
                       "percorrem como lista: forma não compreendida é ERRO"
                       % (campo, _tipo(cruzamento[campo])))
    if isinstance(tasks, dict):
        for tid in sorted(tasks):
            task = tasks[tid]
            if not isinstance(task, dict):
                continue  # já acusado acima
            for campo in TASK_FORMAS_TEXTO:
                if campo in task and task[campo] is not None \
                        and not isinstance(task[campo], str):
                    achado("state-form-comprehensible", rel,
                           "tasks.%s.%s veio como %s (%r), esperado string"
                           % (tid, campo, _tipo(task[campo]), task[campo]))
            for campo in TASK_FORMAS_BOOLEANO:
                if campo in task and not isinstance(task[campo], bool):
                    achado("state-form-comprehensible", rel,
                           "tasks.%s.%s veio como %s (%r), esperado booleano: coerção NÃO "
                           "declara breaking change" % (tid, campo, _tipo(task[campo]),
                                                        task[campo]))

    # FORMA do item de follow_ups{} e do bloco artifact_retention{}, nascidos nesta versão.
    # A divisão TIPO x GATE é a mesma: o tipo é integridade e nunca silencia, e o gate
    # (state-closed-followup, retention-order) é o que lê a semântica. Sem a checagem de
    # tipo, `required_before_closeout: "true"` ficaria sem dono: o gate o leria como
    # diferente de True e portanto como dispensa, e a forma não seria acusada por ninguém.
    followups = dados.get("follow_ups")
    if isinstance(followups, dict):
        for fid in sorted(followups):
            item = followups[fid]
            if not isinstance(item, dict):
                achado("state-form-comprehensible", rel,
                       "item de follow_ups %r veio como %s e as regras o percorrem como "
                       "objeto: forma não compreendida é ERRO" % (fid, _tipo(item)))
                continue
            for campo in FOLLOWUP_CAMPOS_TEXTO:
                if campo in item and item[campo] is not None \
                        and not isinstance(item[campo], str):
                    achado("state-form-comprehensible", rel,
                           "follow_ups.%s.%s veio como %s (%r), esperado string"
                           % (fid, campo, _tipo(item[campo]), item[campo]))
            if "required_before_closeout" in item \
                    and not isinstance(item["required_before_closeout"], bool):
                achado("state-form-comprehensible", rel,
                       "follow_ups.%s.required_before_closeout veio como %s (%r), "
                       "esperado booleano: COERÇÃO NÃO DISPENSA — 0, \"false\", \"no\" e "
                       "null não dispensam o follow-up, e ausência do campo conta como "
                       "true" % (fid, _tipo(item["required_before_closeout"]),
                                 item["required_before_closeout"]))
    retencao = dados.get("artifact_retention")
    if isinstance(retencao, dict):
        for campo in RETENTION_CAMPOS_TEXTO:
            if campo in retencao and retencao[campo] is not None \
                    and not isinstance(retencao[campo], str):
                achado("state-form-comprehensible", rel,
                       "artifact_retention.%s veio como %s (%r), esperado string"
                       % (campo, _tipo(retencao[campo]), retencao[campo]))
        for campo in RETENTION_CAMPOS_LISTA:
            if campo in retencao and not isinstance(retencao[campo], list):
                achado("state-form-comprehensible", rel,
                       "artifact_retention.%s veio como %s e as regras o percorrem como "
                       "lista: forma não compreendida é ERRO"
                       % (campo, _tipo(retencao[campo])))
        for campo in RETENTION_CAMPOS_BOOLEANO:
            if campo in retencao and not isinstance(retencao[campo], bool):
                achado("state-form-comprehensible", rel,
                       "artifact_retention.%s veio como %s (%r), esperado booleano: "
                       "coerção NÃO declara remoção, e a ORDEM da retenção (registro "
                       "antes da remoção) é guard"
                       % (campo, _tipo(retencao[campo]), retencao[campo]))
    decisoes = dados.get("decisions")
    if isinstance(decisoes, list):
        for i, entrada in enumerate(decisoes):
            if not isinstance(entrada, str):
                achado("state-form-comprehensible", rel,
                       "decisions[%d] veio como %s (%r), esperado string no esquema "
                       "DEC-NNN" % (i, _tipo(entrada), entrada))

    # FORMA dos booleanos de planning{}. A divisão é deliberada e é a que o fail-closed
    # exige: TIPO é integridade (nunca silencia, nem em entrega congelada) e GATE é
    # progressão (silencia em entrega parada). Sem esta checagem, um
    # gate1_approved: "true" numa entrega frozen não seria acusado por ninguém — o gate
    # silenciaria e o tipo não teria dono.
    planning = dados.get("planning")
    if isinstance(planning, dict):
        for campo in PLANNING_CAMPOS:
            if campo in planning and not isinstance(planning[campo], bool):
                achado("state-form-comprehensible", rel,
                       "planning.%s veio como %s (%r), esperado booleano: coerção NÃO "
                       "abre gate — 0, 1, \"true\", \"false\" e \"no\" não satisfazem, "
                       "e ausência conta como false"
                       % (campo, _tipo(planning[campo]), planning[campo]))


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


# ------------------------------------------- spec e contract check: leitura compartilhada
def secoes_de_requisitos(secs):
    """As duas seções que declaram requisito: a obrigatória e a opcional."""
    out = []
    for titulo in ("requisitos funcionais", "requisitos não funcionais",
                   "requisitos nao funcionais"):
        s = secao_por_titulo(secs, titulo)
        if s is not None and s not in out:
            out.append(s)
    return out


def requisitos_da_spec(secs):
    """[(lineno, req_id, texto, titulo_da_secao)] e [(lineno, valor_bruto, titulo)].

    O segundo elemento são os itens de lista das seções de requisito que NÃO casam com
    'REQ-NNN: <texto>': item de requisito sem id é achado, nunca 'nenhum requisito'."""
    com_id, sem_id = [], []
    for s in secoes_de_requisitos(secs):
        for n, valor in itens_lista(s["corpo"]):
            bruto = sem_enfase(valor)
            m = RE_REQ_ITEM.match(bruto)
            if m is None:
                if not eh_placeholder(valor):
                    sem_id.append((n, bruto, s["titulo"]))
                continue
            com_id.append((n, m.group(1), m.group(2).strip(), s["titulo"]))
    return com_id, sem_id


def linhas_de_tabela(corpo, com_cabecalho=False):
    """Linhas de DADO de tabela markdown, já separadas em células.

    A linha de separador (`|---|---|`) é descartada, e a PRIMEIRA linha de cada tabela é
    descartada como CABEÇALHO — por posição, nunca pelo texto da célula.

    Identificar o cabeçalho pelo rótulo ("a primeira célula diz 'REQ'") produz
    falso-positivo em artefato que só renomeou a coluna: `| Requisito | Task | ... |` viraria
    uma linha de dado, e a regra de rastreabilidade acusaria um requisito chamado
    "Requisito" que ninguém declarou. Falso-positivo é o que ensina o time a desligar o
    lint, e aqui ele apareceria sobre uma mudança cosmética.

    Tabela nova começa a cada quebra de sequência de linhas `|`, então duas tabelas na mesma
    seção têm cada uma o seu cabeçalho descartado."""
    out = []
    dentro = False
    for n, linha in corpo:
        t = linha.strip()
        if not t.startswith("|"):
            dentro = False
            continue
        celulas = [c.strip() for c in t.strip("|").split("|")]
        if celulas and all(re.match(r"^:?-{2,}:?$", c or "-") for c in celulas):
            continue
        if not dentro:
            dentro = True
            if not com_cabecalho:
                continue   # cabeçalho, descartado por POSIÇÃO
        out.append((n, celulas))
    return out


# ------------------------------------------------------------------------ regras de spec
def regra_spec_req_ids(rel, secs):
    """Todo requisito tem REQ-NNN, e nenhum id se repete na entrega."""
    if not secoes_de_requisitos(secs):
        achado("spec-req-ids", rel,
               "seção obrigatória ausente: 'Requisitos funcionais' — spec sem requisito "
               "não tem o que rastrear")
        return
    com_id, sem_id = requisitos_da_spec(secs)
    for n, bruto, titulo in sem_id:
        achado("spec-req-ids", rel,
               "linha %d: item de requisito sem id REQ-NNN na seção %r: %r — ID único por "
               "entrega é o que torna a rastreabilidade verificável" % (n, titulo, bruto))
    obrig = secao_por_titulo(secs, "requisitos funcionais")
    if obrig is not None and not [x for x in com_id if x[3] == obrig["titulo"]]:
        achado("spec-req-ids", rel,
               "seção 'Requisitos funcionais' (linha %d) sem nenhum requisito com id: "
               "seção presente e vazia é valor presente, não ausência" % obrig["linha"])
    vistos = {}
    for n, rid, _texto, _titulo in com_id:
        if rid in vistos:
            achado("spec-req-ids", rel,
                   "linha %d: REQ duplicado na spec: %s já aparece na linha %d — REQ- "
                   "nunca é reutilizado, e um id que significou duas coisas torna "
                   "qualquer auditoria de cobertura inconclusiva" % (n, rid, vistos[rid]))
            continue
        vistos[rid] = n


def regra_spec_ears_format(rel, secs):
    """Forma EARS por PREFIXO DE LINHA. Não afere correção semântica do requisito."""
    com_id, _sem_id = requisitos_da_spec(secs)
    for n, rid, texto, _titulo in com_id:
        bruto = desmarcar(texto)
        if eh_placeholder(bruto):
            continue  # placeholder é assunto de quem preenche, não de forma EARS
        if RE_EARS.match(bruto) is None:
            achado("spec-ears-format", rel,
                   "linha %d: %s não usa nenhum dos 5 padrões EARS: %r — a linha tem de "
                   "começar por %s"
                   % (n, rid, bruto[:80], " | ".join(repr(p) for p in EARS_PREFIXOS)))


def regra_spec_acceptance_testable(rel, secs):
    """Todo critério tem Dado, Quando e Então."""
    s = secao_por_titulo(secs, "critérios de aceite", "criterios de aceite")
    if s is None:
        achado("spec-acceptance-testable", rel,
               "seção obrigatória ausente: 'Critérios de aceite' — requisito sem critério "
               "testável é intenção, não requisito")
        return
    blocos = []
    atual = None
    for n, linha in s["corpo"]:
        if linha.startswith("### "):
            if atual is not None:
                blocos.append(atual)
            atual = {"titulo": linha[4:].strip(), "linha": n, "corpo": []}
            continue
        if atual is not None:
            atual["corpo"].append((n, linha))
    if atual is not None:
        blocos.append(atual)
    if not blocos:
        achado("spec-acceptance-testable", rel,
               "seção 'Critérios de aceite' (linha %d) sem nenhum bloco de critério "
               "'### REQ-NNN': um bloco por requisito" % s["linha"])
        return
    for bloco in blocos:
        valores = [sem_enfase(v) for _n, v in itens_lista(bloco["corpo"])]
        for palavra in CRITERIO_PALAVRAS:
            alternativa = CRITERIO_PALAVRAS_SEM_ACENTO.get(palavra)
            formas = [palavra] + ([alternativa] if alternativa else [])
            if any(v.startswith(f) for v in valores for f in formas):
                continue
            achado("spec-acceptance-testable", rel,
                   "critério %r (linha %d) sem a linha %r: critério testável é quem lê "
                   "sabe qual teste escrever"
                   % (bloco["titulo"], bloco["linha"], palavra))


def linhas_do_bloco(secs, titulos_por_secao):
    """Linhas do recorte do arquivo formado pelas seções declaradas: título + corpo.

    Linha de citação (`>`) não conta, porque é instrução de template. Seção ausente conta
    zero — e é por isso que o bloco de um arquivo que só tem spec dá praticamente o total
    do arquivo, que é o número que o teto sempre mediu."""
    total = 0
    for titulos in titulos_por_secao:
        s = secao_por_titulo(secs, *titulos)
        if s is None:
            continue
        total += 1 + len(s["corpo"])
    return total


def regra_spec_line_budget(rel, secs, nivel):
    """Teto de 40 linhas em Level 3. AVISO de propósito: 42 linhas não bloqueia ninguém.

    O teto é do BLOCO DE SPEC (SPEC_SECOES), não do arquivo: `planning.md` consolida spec,
    contrato, design, mapa e estratégia de PRs, e um teto de arquivo mediria os outros
    quatro junto com a spec — aviso que morde toda entrega Level 4 legítima é ruído que
    ensina a desligar o lint."""
    total = linhas_do_bloco(secs, SPEC_SECOES)
    if total <= SPEC_TETO_LINHAS:
        return
    if isinstance(nivel, bool) or not isinstance(nivel, int):
        nivel_texto = "indeterminado (sem estado utilizável na entrega)"
    elif nivel == SPEC_NIVEL_DO_TETO:
        nivel_texto = "3"
    else:
        # LIMITE DECLARADO: o teto é do Level 3. Level 4 e 5 não têm teto declarado nesta
        # versão, e inventar um aqui seria regra sem dono.
        return
    achado("spec-line-budget", rel,
           "bloco de spec com %d linhas e o teto do Level %s é %d: spec que não cabe no "
           "teto é sinal de Level 4, e a saída é voltar à classificação — não encolher o "
           "texto para caber" % (total, nivel_texto, SPEC_TETO_LINHAS))


def regra_spec_never_mechanism(rel, secs):
    """'Nunca pode acontecer': cada item tem o mecanismo que o impede e o teste que falha
    sem ele.

    `nenhum` é resposta válida. Item sem mecanismo é desejo; item sem teste é mecanismo
    que ninguém confere. LIMITE DECLARADO: a regra afere que o teste está NOMEADO, nunca
    que ele falha sem o mecanismo — isso é da mutação, ver limite_declarado_nunca_mecanismo."""
    s = secao_por_titulo(secs, *SECAO_NUNCA)
    if s is None:
        achado("spec-never-mechanism", rel,
               "seção obrigatória ausente: 'Nunca pode acontecer' — cada item com o "
               "mecanismo e o teste que falha sem ele, ou a palavra `nenhum`")
        return
    if not _linhas_uteis(s):
        achado("spec-never-mechanism", rel,
               "seção 'Nunca pode acontecer' (linha %d) VAZIA: escreva os itens, ou a "
               "palavra `nenhum`" % s["linha"])
        return
    linhas = _linhas_de_tabela_ou_nenhum(
        rel, "spec-never-mechanism", s,
        "item é linha da tabela Nunca | Mecanismo | Teste que falha sem ele")
    for n, celulas in linhas or ():
        if _celula_vazia(_celula(celulas, 0)):
            achado("spec-never-mechanism", rel,
                   "linha %d: item de 'Nunca pode acontecer' sem o que não pode acontecer" % n)
        if _celula_vazia(_celula(celulas, 1)):
            achado("spec-never-mechanism", rel,
                   "linha %d: item SEM MECANISMO: o que não pode acontecer e não tem "
                   "mecanismo que o impeça é desejo, não requisito" % n)
        teste = _celula(celulas, 2)
        codigo = RE_CODIGO_INLINE.search(teste or "")
        if _celula_vazia(teste) or codigo is None or eh_placeholder(codigo.group(1)):
            achado("spec-never-mechanism", rel,
                   "linha %d: item sem o TESTE entre crases (%r): o critério é o teste que "
                   "falha quando o mecanismo some" % (n, teste))


def _secao_externo(secs):
    return secao_por_titulo(secs, *SECAO_EXTERNO)


def regra_spec_external_verified(rel, secs):
    """'Comportamento externo': cada linha diz COMO foi verificada.

    Formas aceitas na célula: `executado: `cmd``, `lido: `caminho:linha``, `doc: <url>` ou
    `assumido`. `nenhum` é resposta válida para a seção. `assumido` é forma válida aqui e é
    cobrado por spec-external-assumed, que olha a fase da entrega."""
    s = _secao_externo(secs)
    if s is None:
        achado("spec-external-verified", rel,
               "seção obrigatória ausente: 'Comportamento externo' — cada linha diz como o "
               "comportamento foi verificado, ou a palavra `nenhum`")
        return
    if not _linhas_uteis(s):
        achado("spec-external-verified", rel,
               "seção 'Comportamento externo' (linha %d) VAZIA: escreva as linhas, ou a "
               "palavra `nenhum`" % s["linha"])
        return
    linhas = _linhas_de_tabela_ou_nenhum(
        rel, "spec-external-verified", s,
        "linha é da tabela Comportamento | Como foi verificado")
    for n, celulas in linhas or ():
        if _celula_vazia(_celula(celulas, 0)):
            achado("spec-external-verified", rel,
                   "linha %d: comportamento externo sem o comportamento" % n)
        como = (_celula(celulas, 1) or "").strip()
        if sem_enfase(como).lower() == EXTERNO_ASSUMIDO:
            continue
        if not RE_EXTERNO_VERIFICADO.match(como):
            achado("spec-external-verified", rel,
                   "linha %d: 'Como foi verificado' fora das formas (%r): `executado: "
                   "`comando``, `lido: `caminho:linha``, `doc: <url>` ou `assumido` — "
                   "verificação sem forma é afirmação" % (n, como))


def regra_spec_external_assumed(rel, secs, status):
    """Linha `assumido` em 'Comportamento externo' bloqueia a aprovação.

    Antes da aprovação, `assumido` é a pergunta em aberto escrita, e é o certo. Com a
    entrega pós-PLANNING, a aprovação aconteceu sobre um comportamento que ninguém
    verificou — e comportamento externo assumido é o que quebra em produção sem que o diff
    mude uma linha."""
    if not (isinstance(status, str) and status in STATUS_POS_PLANNING):
        return
    s = _secao_externo(secs)
    if s is None:
        return
    for n, celulas in linhas_de_fatias(s["corpo"]):
        if sem_enfase(_celula(celulas, 1) or "").lower() == EXTERNO_ASSUMIDO:
            achado("spec-external-assumed", rel,
                   "linha %d: comportamento externo %r ainda `assumido` com a entrega em %r "
                   "(pós-PLANNING): linha `assumido` bloqueia a aprovação — verifique e "
                   "escreva como, ou volte ao Gate 1"
                   % (n, desmarcar(_celula(celulas, 0) or ""), status))


def regra_spec_traceability(rel, secs, tasks_conhecidas):
    """Sem REQ órfão e sem task fantasma, nos dois sentidos."""
    s = secao_por_titulo(secs, "rastreabilidade")
    if s is None:
        achado("spec-traceability", rel,
               "seção obrigatória ausente: 'Rastreabilidade' — sem ela não existe "
               "fechamento entre requisito e task")
        return
    com_id, _sem = requisitos_da_spec(secs)
    declarados = [rid for _n, rid, _tx, _tt in com_id]

    na_tabela = {}
    tasks_citadas = []
    linhas = linhas_de_tabela(s["corpo"])
    for n, celulas in linhas:
        if not celulas:
            continue
        primeira = sem_enfase(celulas[0])
        if len(celulas) < 2:
            achado("spec-traceability", rel,
                   "linha %d: linha da rastreabilidade sem as colunas REQ e Task: %s"
                   % (n, " | ".join(celulas)))
            continue
        if eh_placeholder(celulas[0]):
            achado("spec-traceability", rel,
                   "linha %d: coluna REQ da rastreabilidade não preenchida" % n)
            continue
        na_tabela.setdefault(primeira, n)
        tarefa = sem_enfase(celulas[1])
        if eh_placeholder(celulas[1]):
            achado("spec-traceability", rel,
                   "linha %d: %s na rastreabilidade sem task: REQ sem task é REQ órfão"
                   % (n, primeira))
            continue
        for m in RE_TASK_ID.finditer(tarefa):
            tasks_citadas.append((n, m.group(0)))

    if not na_tabela:
        achado("spec-traceability", rel,
               "seção 'Rastreabilidade' (linha %d) sem nenhuma linha de dado: tabela "
               "presente e vazia é valor presente, não ausência" % s["linha"])

    for rid in declarados:
        if rid not in na_tabela:
            achado("spec-traceability", rel,
                   "REQ órfão: %s está declarado nos requisitos e AUSENTE da "
                   "rastreabilidade — requisito sem task é requisito que ninguém vai "
                   "implementar" % rid)
    for rid in sorted(na_tabela, key=lambda r: na_tabela[r]):
        if rid not in declarados:
            achado("spec-traceability", rel,
                   "linha %d: %s aparece na rastreabilidade e NÃO está declarado em "
                   "nenhuma seção de requisitos" % (na_tabela[rid], rid))
    for n, tid in tasks_citadas:
        if tid in tasks_conhecidas:
            continue
        achado("spec-traceability", rel,
               "linha %d: task fantasma na rastreabilidade: %s não existe no estado da "
               "entrega nem tem linha na tabela de fatias" % (n, tid))


# --------------------------------------------------------------- regras de contract check
def _tem_bloco_de_contrato(secs):
    """True quando QUALQUER seção do bloco de contrato está presente.

    Fail-closed na direção que importa: basta UMA das seis para o bloco contar como
    presente, e aí as duas regras de contrato cobram o que falta. Apagar cinco e deixar uma
    não é a via de escapar delas; apagar as seis é a deleção legítima de uma entrega que
    não toca contrato, e o que obriga o bloco a existir mora no ESTADO."""
    return any(secao_por_titulo(secs, *titulos) is not None
               for titulos in PLANNING_SECOES_CONTRATO)


def regra_contract_consumers_evidence(rel, secs):
    """Tabela de consumers preenchida E bloco de comando de busca não vazio."""
    s = secao_por_titulo(secs, "consumers encontrados")
    if s is None:
        if not _tem_bloco_de_contrato(secs):
            return
        achado("contract-consumers-evidence", rel,
               "seção obrigatória ausente: 'Consumers encontrados' — lista de consumidores "
               "escrita de memória não afirma nada verificável")
        return

    blocos = blocos_de_codigo(s["corpo"])
    if blocos and blocos[-1] is None:
        achado("contract-consumers-evidence", rel,
               "seção 'Consumers encontrados' (linha %d) com cerca de código aberta e "
               "nunca fechada: forma não compreendida" % s["linha"])
        blocos = [b for b in blocos if b is not None]
    comandos = []
    for bloco in blocos:
        for n, linha in bloco:
            tx = linha.strip()
            if not tx or tx.startswith("#"):
                continue
            comandos.append((n, tx))
    if not comandos:
        achado("contract-consumers-evidence", rel,
               "seção 'Consumers encontrados' (linha %d) sem bloco de comando de busca "
               "com conteúdo: o comando usado é OBRIGATÓRIO, e busca não registrada é "
               "busca não executada" % s["linha"])
    else:
        for n, tx in comandos:
            if eh_placeholder(tx):
                achado("contract-consumers-evidence", rel,
                       "linha %d: comando de busca ainda é o placeholder do template: %s "
                       "— placeholder não é busca executada" % (n, tx))

    nenhum = False
    linhas_de_dado = 0
    for n, celulas in linhas_de_tabela(s["corpo"]):
        if not celulas:
            continue
        primeira = sem_enfase(celulas[0])
        if primeira.lower() in CONSUMERS_NENHUM:
            nenhum = True
            continue
        if eh_placeholder(celulas[0]):
            achado("contract-consumers-evidence", rel,
                   "linha %d: linha da tabela de consumers com o placeholder do template: "
                   "%s" % (n, primeira or "(vazio)"))
            continue
        linhas_de_dado += 1
    if not nenhum:
        for _n, valor in itens_lista(s["corpo"]):
            if sem_enfase(valor).lower() in CONSUMERS_NENHUM:
                nenhum = True
                break
    if not nenhum:
        for n, linha in s["corpo"]:
            if sem_enfase(linha).lower() in CONSUMERS_NENHUM:
                nenhum = True
                break

    if linhas_de_dado == 0 and not nenhum:
        achado("contract-consumers-evidence", rel,
               "seção 'Consumers encontrados' (linha %d) sem nenhum consumer e sem a "
               "palavra 'nenhum': tabela vazia não é 'nenhum consumidor', é seção não "
               "preenchida" % s["linha"])


def regra_contract_breaking_versioning(rel, secs):
    """Classificação breaking exige a seção de versionamento PREENCHIDA."""
    s = secao_por_titulo(secs, "compatibilidade")
    if s is None:
        if not _tem_bloco_de_contrato(secs):
            return
        achado("contract-breaking-versioning", rel,
               "seção obrigatória ausente: 'Compatibilidade' — contrato sem classificação "
               "de compatibilidade é contrato não avaliado")
        return
    itens = campo_de_item(s["corpo"], "classificação", "classificacao")
    if not itens:
        achado("contract-breaking-versioning", rel,
               "seção 'Compatibilidade' (linha %d) sem a linha 'Classificação': ausência "
               "de classificação é achado, nunca 'não é breaking'" % s["linha"])
        return
    breaking = False
    for n, valor in itens:
        bruto = sem_enfase(valor)
        if eh_placeholder(valor):
            achado("contract-breaking-versioning", rel,
                   "linha %d: 'Classificação' é placeholder: %s" % (n, bruto or "(vazio)"))
            continue
        if bruto.lower() not in COMPAT_ENUM:
            achado("contract-breaking-versioning", rel,
                   "linha %d: classificação %r fora do vocabulário do template (%s)"
                   % (n, bruto, ", ".join(COMPAT_ENUM)))
            continue
        if bruto.lower() == COMPAT_BREAKING:
            breaking = True
    if not breaking:
        return
    v = secao_por_titulo(secs, "versionamento e convivência",
                         "versionamento e convivencia")
    if v is None:
        achado("contract-breaking-versioning", rel,
               "classificação `breaking` e a seção 'Versionamento e convivência' está "
               "AUSENTE: breaking sem estratégia de convivência e sem prazo de remoção é "
               "quebra sem plano")
        return
    for chaves, rotulo in ((("estratégia", "estrategia"), "Estratégia"),
                           (("prazo de remoção do antigo", "prazo de remocao do antigo",
                             "prazo de remoção", "prazo de remocao"),
                            "Prazo de remoção do antigo")):
        linhas = campo_de_item(v["corpo"], *chaves)
        if not linhas:
            achado("contract-breaking-versioning", rel,
                   "classificação `breaking` e a seção 'Versionamento e convivência' "
                   "(linha %d) sem a linha %r" % (v["linha"], rotulo))
            continue
        for n, valor in linhas:
            if eh_placeholder(valor):
                achado("contract-breaking-versioning", rel,
                       "linha %d: classificação `breaking` e %r não preenchido: %s"
                       % (n, rotulo, sem_enfase(valor) or "(vazio)"))


# ------------------------------------- artefatos do estágio de PR: ai-review e pr-review
def _casa_token(texto, termo):
    """Casamento de valor de enum por TOKEN INTEIRO, com `_` na fronteira.

    O sublinhado TEM de estar na classe de fronteira: sem ele, `approve` casaria dentro de
    `approve_with_notes` (porque `_` não é alfanumérico) e uma decisão legítima de um único
    valor seria acusada de declarar dois."""
    padrao = r"(?<![0-9A-Za-z_])" + re.escape(termo) + r"(?![0-9A-Za-z_])"
    return re.search(padrao, texto) is not None


def _linhas_uteis(secao):
    return [(n, linha.strip()) for n, linha in secao["corpo"] if linha.strip()]


def _valor_de_enum_da_secao(rel, regra, secao, enum, rotulo):
    """Avalia a linha de decisão/recomendação de um artefato de revisão.

    Devolve True quando a seção traz UM valor do enum. Emite achado e devolve False em
    todos os outros casos — mais de uma linha, placeholder, valor fora do enum e DOIS
    valores na mesma linha. O último é o caso da origem: `enum-*` só verificava
    pertinência, e `approve / request_changes` passava."""
    uteis = _linhas_uteis(secao)
    if len(uteis) > 1:
        achado(regra, rel,
               "seção %r (linha %d) tem %d linhas de conteúdo: %s é UMA linha com UM "
               "valor do enum — texto ao redor da decisão é onde o valor duplo se esconde"
               % (secao["titulo"], secao["linha"], len(uteis), rotulo))
        return False
    n, linha = uteis[0]
    if eh_placeholder(linha):
        achado(regra, rel,
               "linha %d: %s deixada em placeholder (%s): o artefato tem a forma do "
               "template e nenhuma decisão dentro" % (n, rotulo, linha))
        return False
    casados = [v for v in enum if _casa_token(linha, v)]
    if not casados:
        achado(regra, rel,
               "linha %d: %s com valor fora do enum (%r); admitidos: %s"
               % (n, rotulo, desmarcar(linha), ", ".join(enum)))
        return False
    if len(casados) > 1:
        achado(regra, rel,
               "linha %d: %s com %d valores do enum na mesma linha (%s): UM único valor. "
               "Dois valores na linha é reprovação — quem lê não sabe qual deles vale"
               % (n, rotulo, len(casados), ", ".join(casados)))
        return False
    return True


def regra_ai_review_sections_filled(rel, secs):
    """Toda seção obrigatória do ai-review tem conteúdo OU a palavra `nenhum`.

    `nenhum` é CONTEÚDO: é o resultado "procurei e não achei", e recusá-lo empurraria o
    agente a inventar achado. Seção vazia é reprovação, e seção com `N/A` é achado aqui e
    também em template-no-na — é correto que duas regras a peguem, porque são duas coisas
    diferentes: uma proíbe o `N/A`, a outra exige a resposta.

    A seção "Modo de revisão" é cobrada: o registro de revisão só existe a partir do Level
    2, e é a partir do Level 2 que a revisão roda sempre."""
    for titulos in AI_REVIEW_SECOES:
        s = secao_por_titulo(secs, *titulos)
        if s is None:
            achado("ai-review-sections-filled", rel,
                   "seção obrigatória ausente do ai-review: %r — cada seção é preenchida "
                   "com conteúdo OU com a palavra `nenhum`, e ausência de seção não é "
                   "`nenhum`" % titulos[0])
            continue
        if not _linhas_uteis(s):
            achado("ai-review-sections-filled", rel,
                   "seção %r (linha %d) do ai-review está VAZIA: vazia é reprovação — "
                   "escreva o achado, ou a palavra `nenhum`" % (s["titulo"], s["linha"]))


def _normaliza_espaco(texto):
    return " ".join(texto.split())


def _trechos_fixos_do_prompt():
    """Os trechos FIXOS do prompt, na ordem, já com espaço normalizado: o texto entre as
    vagas. Normalizar o espaço é o único afrouxamento, e é deliberado — quebra de linha não
    muda o que o revisor lê."""
    padrao = "|".join(re.escape(v) for v in PROMPT_VAGAS)
    return [_normaliza_espaco(t) for t in re.split(padrao, PROMPT_FIXO_REVISOR)]


def regra_ai_review_fixed_prompt(rel, secs):
    """O prompt do revisor é o prompt FIXO, palavra por palavra, com as três vagas cheias.

    Três pernas: (a) UMA seção de prompt só — duas é segunda revisão, e há uma passada de
    correção e nenhuma segunda revisão; (b) o bloco cercado traz cada trecho fixo, na ordem;
    (c) cada vaga vem preenchida, e nunca com o próprio placeholder.

    Ausência e vazio da seção são de ai-review-sections-filled. LIMITE DECLARADO: a regra
    afere que o texto ENVIADO está registrado, nunca que foi esse o texto enviado ao
    sub-agente, nem que o pedido é literal — ver limite_declarado_prompt_fixo."""
    das_secoes = [s for s in secs if s["titulo_norm"] in SECAO_PROMPT]
    if not das_secoes:
        return
    if len(das_secoes) > 1:
        achado("ai-review-fixed-prompt", rel,
               "%d seções 'Prompt do revisor' (linhas %s): é uma revisão, uma passada de "
               "correção e NENHUMA segunda revisão — revisar de novo até passar transforma "
               "o revisor em quem negocia com o autor"
               % (len(das_secoes), ", ".join(str(x["linha"]) for x in das_secoes)))
    s = das_secoes[0]
    blocos = blocos_de_codigo(s["corpo_bruto"])
    if not blocos:
        if _linhas_uteis(s):
            achado("ai-review-fixed-prompt", rel,
                   "seção 'Prompt do revisor' (linha %d) sem bloco cercado: o prompt é "
                   "registrado como foi enviado, dentro de ```, e não descrito" % s["linha"])
        return
    texto = _normaliza_espaco("\n".join(linha for _n, linha in blocos[0]))
    fixos = _trechos_fixos_do_prompt()
    for trecho in fixos:
        if trecho and trecho not in texto:
            achado("ai-review-fixed-prompt", rel,
                   "seção 'Prompt do revisor' (linha %d): o trecho fixo que começa em %r "
                   "não está no bloco palavra por palavra. Só as três vagas mudam; prompt "
                   "reescrito é o autor escolhendo o que o revisor procura"
                   % (s["linha"], trecho[:60]))
            return
    padrao = r"\s*(.*?)\s*".join(re.escape(t) for t in fixos)
    m = re.match("^" + padrao + "$", texto, re.DOTALL)
    if m is None:
        achado("ai-review-fixed-prompt", rel,
               "seção 'Prompt do revisor' (linha %d): os trechos fixos estão no bloco, mas "
               "fora de ordem ou com texto entre eles: o prompt é copiado inteiro, na ordem"
               % s["linha"])
        return
    for vaga, valor in zip(PROMPT_VAGAS, m.groups()):
        if not valor.strip() or eh_placeholder(valor) or vaga in valor:
            achado("ai-review-fixed-prompt", rel,
                   "seção 'Prompt do revisor' (linha %d): a vaga %s não foi preenchida "
                   "(%r): revisor sem o pedido, o plano ou o diff revisa o que imagina"
                   % (s["linha"], vaga, valor))


def _e_nenhum(linha):
    return sem_enfase(linha).lower().rstrip(".") in AI_REVIEW_VAZIO_VALIDO


def _linhas_de_tabela_ou_nenhum(rel, regra, s, rotulo):
    """Linhas de dado da tabela da seção, ou None quando a seção diz `nenhum`.

    Texto fora da tabela é achado: a tabela é onde cada coluna é cobrada, e prosa ao lado
    dela é o lugar onde a linha sem coluna se esconde."""
    uteis = _linhas_uteis(s)
    if len(uteis) == 1 and _e_nenhum(uteis[0][1]):
        return None
    for n, linha in uteis:
        if not linha.startswith("|"):
            achado(regra, rel,
                   "linha %d da seção %r fora da tabela (%r): %s"
                   % (n, s["titulo"], linha[:60], rotulo))
    linhas = linhas_de_fatias(s["corpo"])
    if not linhas and all(l.startswith("|") for _n, l in uteis):
        achado(regra, rel,
               "seção %r (linha %d) com tabela sem nenhuma linha de dado: escreva a linha, "
               "ou a palavra `nenhum` no lugar da tabela" % (s["titulo"], s["linha"]))
    return linhas


def _celula_vazia(valor):
    return valor is None or eh_placeholder(valor) or desmarcar(valor) in ("—", "-", "")


def regra_ai_review_finding_probed(rel, secs):
    """Só é achado o que uma sonda descartável confirmou.

    Cada linha de 'Achados confirmados' tem o achado, a sonda entre crases e o que ela
    mostrou. Linha sem sonda é suspeita, e suspeita vai em 'Notas': achado sem sonda é o
    revisor transferindo ao autor o trabalho de provar o próprio palpite."""
    s = secao_por_titulo(secs, *SECAO_ACHADOS_CONFIRMADOS)
    if s is None or not _linhas_uteis(s):
        return
    linhas = _linhas_de_tabela_ou_nenhum(
        rel, "ai-review-finding-probed", s,
        "achado é linha da tabela Achado | Sonda | Resultado, e o que não tem sonda é nota")
    for n, celulas in linhas or ():
        if _celula_vazia(_celula(celulas, 0)):
            achado("ai-review-finding-probed", rel,
                   "linha %d: achado confirmado com a célula do achado vazia" % n)
        sonda = _celula(celulas, 1)
        if _celula_vazia(sonda) or not RE_CODIGO_INLINE.search(sonda) \
                or eh_placeholder(RE_CODIGO_INLINE.search(sonda).group(1)):
            achado("ai-review-finding-probed", rel,
                   "linha %d: achado SEM SONDA entre crases (%r): só é achado o que uma "
                   "sonda descartável confirmou — o resto vai em 'Notas'" % (n, sonda))
        if _celula_vazia(_celula(celulas, 2)):
            achado("ai-review-finding-probed", rel,
                   "linha %d: achado sem o resultado da sonda: sonda rodada sem dizer o que "
                   "mostrou não confirma nada" % n)


def regra_enum_ai_review(rel, secs):
    """A recomendação do ai-review pertence ao enum e é VALOR ÚNICO.

    Ausência e vazio da seção são de ai-review-sections-filled: esta regra avalia o VALOR,
    e duas regras dizendo a mesma coisa sobre o mesmo fato é como regra drifta."""
    s = secao_por_titulo(secs, "recomendação", "recomendacao")
    if s is None or not _linhas_uteis(s):
        return
    _valor_de_enum_da_secao(rel, "enum-ai-review", s, AI_REVIEW_RECOMMENDATION_ENUM,
                            "a recomendação do ai-review")


def regra_enum_pr_review(rel, secs):
    """A decisão do pr-review pertence ao enum e é VALOR ÚNICO."""
    s = secao_por_titulo(secs, "decisão", "decisao")
    if s is None:
        achado("enum-pr-review", rel,
               "seção obrigatória ausente do pr-review: 'Decisão' — revisão sem decisão "
               "registrada é leitura, não revisão")
        return
    if not _linhas_uteis(s):
        achado("enum-pr-review", rel,
               "seção 'Decisão' (linha %d) do pr-review está VAZIA: um valor do enum, e "
               "só um" % s["linha"])
        return
    _valor_de_enum_da_secao(rel, "enum-pr-review", s, PR_REVIEW_DECISION_ENUM,
                            "a decisão do pr-review")


def regra_pr_not_guarantees_filled(rel, secs):
    """A seção 'O que este PR NÃO garante' não é vazia. Todo PR deixa algo de fora."""
    s = secao_por_titulo(secs, "o que este pr não garante", "o que este pr nao garante")
    if s is None:
        achado("pr-not-guarantees-filled", rel,
               "seção obrigatória ausente da descrição de PR: 'O que este PR NÃO garante' "
               "— ela existe porque todo PR deixa algo de fora, e o que não foi declarado "
               "como fora de garantia é lido como garantido")
        return
    itens = [(n, v) for n, v in itens_lista(s["corpo"]) if not eh_placeholder(v)]
    if itens:
        return
    achado("pr-not-guarantees-filled", rel,
           "seção 'O que este PR NÃO garante' (linha %d) vazia ou só com placeholder: "
           "vazia é REPROVAÇÃO. Um PR que não declara limite nenhum está afirmando que "
           "garante tudo" % s["linha"])


def regra_pr_breaking_declared(rel, secs):
    """A seção de breaking change é preenchida, e `nenhum` exige os consumidores.

    "Não quebra nada" é afirmação forte, e o que a sustenta é a lista de quem consome —
    verificada, ou referenciada ao contract-check, que é onde a busca executada mora."""
    s = secao_por_titulo(secs, "breaking change")
    if s is None:
        achado("pr-breaking-declared", rel,
               "seção obrigatória ausente da descrição de PR: 'Breaking change'")
        return
    classes = campo_de_item(s["corpo"], "classificação", "classificacao")
    if not classes:
        achado("pr-breaking-declared", rel,
               "seção 'Breaking change' (linha %d) sem a linha 'Classificação'"
               % s["linha"])
        return
    nenhum = False
    for n, valor in classes:
        if eh_placeholder(valor):
            achado("pr-breaking-declared", rel,
                   "linha %d: 'Classificação' de breaking change em placeholder ou vazia "
                   "(%s)" % (n, valor or "(vazio)"))
            return
        bruto = _sem_acento_minusculo(sem_enfase(valor)).strip()
        if bruto == "nenhum":
            nenhum = True
            continue
        if bruto == "sim":
            continue
        achado("pr-breaking-declared", rel,
               "linha %d: 'Classificação' de breaking change com valor fora do "
               "vocabulário (%r); admitidos: nenhum, sim" % (n, desmarcar(valor)))
        return
    if not nenhum:
        return
    consumidores = campo_de_item(s["corpo"], "consumidores verificados")
    if not consumidores:
        achado("pr-breaking-declared", rel,
               "seção 'Breaking change' (linha %d) declara Classificação `nenhum` e NÃO "
               "tem a linha 'Consumidores verificados': `nenhum` só vale com menção aos "
               "consumidores verificados — sem ela, a afirmação é de que não quebra nada "
               "sem dizer para quem" % s["linha"])
        return
    for n, valor in consumidores:
        if eh_placeholder(valor):
            achado("pr-breaking-declared", rel,
                   "linha %d: Classificação `nenhum` com 'Consumidores verificados' em "
                   "placeholder ou vazia (%s): a lista, ou a referência à tabela do "
                   "contract-check" % (n, valor or "(vazio)"))


# ----------------------------------------------- regras de planejamento sobre o ESTADO
def _planning_de(dados):
    p = dados.get("planning")
    return p if isinstance(p, dict) else {}


def _verdadeiro_estrito(valor):
    """Só o booleano True satisfaz. Ausência conta como False; 0, 1, "true", "false" e
    "no" NÃO satisfazem. Coerção é a conveniência que abre a via de evasão."""
    return valor is True


def _descreve_valor(planning, campo):
    if campo not in planning:
        return "ausente (conta como false)"
    valor = planning[campo]
    if valor is True:
        return "true"
    return "%r (%s) — só o booleano true satisfaz" % (valor, _tipo(valor))


def regra_planning_contract_gate(rel, dados):
    """has_contract_change com status pós-PLANNING exige contract_check_done E
    gate1_approved, os dois como booleano true."""
    status = dados.get("status")
    if not isinstance(status, str) or status not in STATUS_POS_PLANNING:
        return
    planning = _planning_de(dados)
    if not _verdadeiro_estrito(planning.get("has_contract_change")):
        return
    faltando = [c for c in ("contract_check_done", "gate1_approved")
                if not _verdadeiro_estrito(planning.get(c))]
    if not faltando:
        return
    achado("planning-contract-gate", rel,
           "planning.has_contract_change = true com status %r (pós-PLANNING) e o gate não "
           "está satisfeito: %s. Mudança de contrato não passa de PLANNING sem o Gate 1 "
           "aprovado — e nesta versão NADA escreve gate1_approved, o que é deliberado: o "
           "framework não deixa passar o que ainda não sabe aprovar"
           % (status, "; ".join("planning.%s = %s" % (c, _descreve_valor(planning, c))
                                for c in faltando)))


# ------------------------------- checkpoint humano: a família anti-autoaprovação
def _checkpoints_de(dados):
    c = dados.get("human_checkpoints")
    return c if isinstance(c, dict) else {}


def _itens_de_checkpoint(dados):
    """[(id, item)] só dos itens que são objeto. Item com forma errada já é achado de
    state-form-comprehensible, e NÃO silencia as regras sobre os demais."""
    checks = _checkpoints_de(dados)
    return [(cid, checks[cid]) for cid in sorted(checks)
            if isinstance(checks[cid], dict)]


def _obrigatorio(item):
    """Default TRUE, e a dispensa exige o booleano False.

    Checkpoint sem o campo conta como obrigatório. `0`, `"false"`, `"no"` e `null` NÃO
    dispensam: são valores presentes, de tipo errado, e coerção não dispensa gate — o tipo
    é acusado por state-form-comprehensible, que é integridade e nunca silencia."""
    return item.get("obrigatorio") is not False


def _status_de_checkpoint(item):
    """('aprovado' | 'pendente' | 'rejeitado' | 'incompreensivel', valor bruto).

    FAIL-CLOSED no valor não canônico: `"Approved"` NÃO é `approved`, e também não concede
    a dispensa que `pending` concederia — ele cai em 'incompreensivel', que as regras de
    evidência tratam como aprovado. Sem isso, trocar a caixa de uma letra desligaria as
    regras de citação em silêncio, que é exatamente o movimento que a família existe para
    tornar caro."""
    valor = item.get("status")
    if not isinstance(valor, str):
        return "incompreensivel", valor
    if valor == CHECKPOINT_APROVADO:
        return "aprovado", valor
    if valor == CHECKPOINT_PENDENTE:
        return "pendente", valor
    if valor == CHECKPOINT_REJEITADO:
        return "rejeitado", valor
    return "incompreensivel", valor


def _exige_evidencia(item):
    """True quando o checkpoint conta como aprovado para as regras de evidência."""
    return _status_de_checkpoint(item)[0] in ("aprovado", "incompreensivel")


def _nivel_inteiro(dados):
    valor = dados.get("level")
    if isinstance(valor, bool) or not isinstance(valor, int):
        return None
    return valor


def regra_checkpoint_status_enum(rel, dados):
    """human_checkpoints.*.status pertence ao enum do esqueleto."""
    for cid, item in _itens_de_checkpoint(dados):
        if "status" not in item:
            achado("checkpoint-status-enum", rel,
                   "checkpoint %s sem o campo status: ausência não é 'sem status', é "
                   "achado — campo ausente que dispensaria um gate conta como presente e "
                   "obrigatório" % cid)
            continue
        valor = item["status"]
        if valor is None or valor == "":
            achado("checkpoint-status-enum", rel,
                   "checkpoint %s com status falsy (%r): null e string vazia são valores "
                   "PRESENTES e nenhum deles é uma decisão" % (cid, valor))
            continue
        if not isinstance(valor, str):
            continue  # tipo já é achado de state-form-comprehensible
        if valor not in CHECKPOINT_STATUS_ENUM:
            achado("checkpoint-status-enum", rel,
                   "checkpoint %s com status %r fora do enum do esqueleto de "
                   "delivery-state (%s): valor não canônico desligaria as regras que "
                   "comparam status, e por isso ele conta como APROVADO para as regras de "
                   "evidência (fail-closed)"
                   % (cid, valor, ", ".join(CHECKPOINT_STATUS_ENUM)))


def regra_checkpoint_required_approved(rel, dados):
    """Depois de PLANNING: checkpoint obrigatório aprovado, e bloco omitido não dispensa.

    Duas pernas, com gatilhos diferentes:
      a) todo checkpoint DECLARADO como obrigatório está approved;
      b) havendo planning.has_contract_change = true, existe >=1 checkpoint declarado — e
         omitir o bloco human_checkpoints inteiro NÃO dispensa o gate;
      c) havendo planning.has_schema_change ou planning.writes_third_party = true, existe
         >=1 checkpoint de gate "1" declarado (DEC-015, item 9: o Gate 1 segue a lista de
         human-gates.md, que inclui schema e integração externa);
      d) em Level 4 ou mais com planning.is_operational = true, existe >=1 checkpoint de
         gate "2" em approved com decision_quote utilizável (DEC-015, item 10: o Gate 2
         ganha gatilho verificável, sem campo novo).
    WAITING_HUMAN_CHECKPOINT está FORA do conjunto pós-PLANNING: é a sala de espera do
    próprio gate, e acusá-la ali transformaria o lugar certo de esperar em achado."""
    status = dados.get("status")
    if not isinstance(status, str) or status not in STATUS_POS_PLANNING:
        return
    itens = _itens_de_checkpoint(dados)
    planning = _planning_de(dados)
    perna_b = _verdadeiro_estrito(planning.get("has_contract_change")) and not itens
    if perna_b:
        achado("checkpoint-required-approved", rel,
               "status %r (pós-PLANNING) com planning.has_contract_change = true e NENHUM "
               "checkpoint declarado em human_checkpoints: o Gate 1 é obrigatório para "
               "mudança de contrato, e OMITIR O BLOCO NÃO DISPENSA O GATE — ausência de "
               "bloco é ausência de checkpoint, nunca 'não era necessário'" % status)
    portas_gate1 = [c for c in ("has_schema_change", "writes_third_party")
                    if _verdadeiro_estrito(planning.get(c))]
    tem_gate1 = any(item.get("gate") == GATE_ESCOPO for _cid, item in itens)
    # Sem perna_b: o bloco inteiro omitido já foi acusado acima, e o segundo achado sobre a
    # mesma ausência não diria nada novo.
    if portas_gate1 and not tem_gate1 and not perna_b:
        achado("checkpoint-required-approved", rel,
               "status %r (pós-PLANNING) com %s e NENHUM checkpoint de gate \"1\" "
               "declarado: o Gate 1 é obrigatório também para schema e integração externa "
               "(human-gates.md), não só para contrato — e omitir o checkpoint não dispensa "
               "o gate" % (status, " e ".join("planning.%s = true" % c
                                              for c in portas_gate1)))
    nivel = _nivel_inteiro(dados)
    if (nivel is not None and nivel >= NIVEL_L4
            and _verdadeiro_estrito(planning.get("is_operational"))):
        gate2 = [(cid, item) for cid, item in itens
                 if item.get("gate") == GATE_DECISAO_TECNICA]
        satisfeito = any(
            _status_de_checkpoint(item)[0] == "aprovado"
            and isinstance(item.get("decision_quote"), str)
            and not eh_placeholder(item["decision_quote"])
            for _cid, item in gate2)
        if not satisfeito:
            achado("checkpoint-required-approved", rel,
                   "entrega Level %d com status %r (pós-PLANNING) e planning.is_operational "
                   "= true sem NENHUM checkpoint de gate \"2\" em approved com "
                   "decision_quote (checkpoints de gate 2: %s): scheduler, fila, migração e "
                   "integração externa exigem a decisão técnica aprovada por humano antes de "
                   "a entrega avançar"
                   % (nivel, status, ", ".join(cid for cid, _i in gate2) or "nenhum"))
    for cid, item in itens:
        if not _obrigatorio(item):
            continue
        situacao, valor = _status_de_checkpoint(item)
        if situacao == "aprovado":
            continue
        achado("checkpoint-required-approved", rel,
               "checkpoint obrigatório %s com status %r e a entrega está em %r "
               "(pós-PLANNING): obrigatório não aprovado não deixa a entrega avançar, e "
               "obrigatório é o DEFAULT — dispensar exige obrigatorio: false booleano e "
               "explícito" % (cid, valor, status))


def regra_checkpoint_waiver_coherent(rel, dados):
    """`obrigatorio: false` não contradiz o gatilho declarado (DEC-015, item 11).

    A dispensa é escrita pelo avaliado, e sem esta regra ela desligava qualquer checkpoint:
      * gate "1" com alguma de PORTAS_DO_GATE_1 em true — o Gate 1 é obrigatório ali;
      * gate "2" com planning.is_operational = true — o Gate 2 é obrigatório ali;
      * gate "3" sempre — a decisão de merge é humana, e o Gate 3 não tem dispensa.
    Só o booleano False é dispensa (`_obrigatorio`); coerção já é achado de
    state-form-comprehensible e não é dispensa, então não é contradição. Sem piso de nível
    e sem piso de status: a contradição existe no instante em que é escrita."""
    planning = _planning_de(dados)
    for cid, item in _itens_de_checkpoint(dados):
        if item.get("obrigatorio") is not False:
            continue
        gate = item.get("gate")
        motivo = None
        if gate == GATE_ESCOPO:
            portas = [c for c in PORTAS_DO_GATE_1 if _verdadeiro_estrito(planning.get(c))]
            if portas:
                motivo = ("o Gate 1 é obrigatório com %s"
                          % " e ".join("planning.%s = true" % c for c in portas))
        elif gate == GATE_DECISAO_TECNICA:
            if _verdadeiro_estrito(planning.get("is_operational")):
                motivo = "o Gate 2 é obrigatório com planning.is_operational = true"
        elif gate == GATE_PR_REVIEW:
            motivo = "o Gate 3 (PR Review) é obrigatório SEMPRE e não tem dispensa"
        if motivo is None:
            continue
        achado("checkpoint-waiver-coherent", rel,
               "checkpoint %s de gate %r declara obrigatorio: false, e %s: a dispensa "
               "escrita pelo avaliado contradiz o gatilho que o próprio estado declara"
               % (cid, gate, motivo))


def regra_checkpoint_decision_quote(rel, dados):
    """Level 3+: checkpoint aprovado exige decision_quote utilizável."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_EVIDENCIA:
        return
    for cid, item in _itens_de_checkpoint(dados):
        if not _exige_evidencia(item):
            continue
        if "decision_quote" not in item or item["decision_quote"] is None:
            achado("checkpoint-decision-quote", rel,
                   "checkpoint %s aprovado em Level %d e SEM decision_quote: a citação "
                   "literal é obrigatória a partir do Level 3, e ausência não é 'o humano "
                   "não disse nada' — é aprovação sem evidência de que houve humano"
                   % (cid, nivel))
            continue
        valor = item["decision_quote"]
        if not isinstance(valor, str):
            continue  # tipo já é achado de state-form-comprehensible
        if eh_placeholder(valor):
            achado("checkpoint-decision-quote", rel,
                   "checkpoint %s aprovado em Level %d com decision_quote vazia ou em "
                   "placeholder (%r): placeholder deixado no campo é o mesmo que campo "
                   "ausente, com a aparência de preenchido" % (cid, nivel, valor))


def _sem_acento_minusculo(valor):
    t = valor.lower()
    for acentuada in SEM_ACENTO:
        if acentuada in t:
            t = t.replace(acentuada, SEM_ACENTO[acentuada])
    return t


def _normaliza_citacao(valor):
    """Minúsculas, sem acento, espaço em branco colapsado."""
    return " ".join(_sem_acento_minusculo(desmarcar(valor)).split())


def _casa_palavra_inteira(texto, termo):
    """Casamento por PALAVRA INTEIRA, nunca por substring.

    `aprovo` não casa com `aprovou`, e `ok` não casa com `okay`. A fronteira é verificada
    com lookaround sobre a classe alfanumérica em vez de \\b, porque termo que termina em
    pontuação (`ok!`) tem \\b no lugar errado."""
    padrao = r"(?<![0-9a-z])" + re.escape(termo) + r"(?![0-9a-z])"
    return re.search(padrao, texto) is not None


def regra_checkpoint_quote_paraphrase(rel, dados):
    """decision_quote não é relato em discurso indireto.

    LIMITE DECLARADO: blocklist FECHADA, nunca julgamento. Ver
    limite_declarado_blocklist_parafrase em rules.yaml — o teto é conhecido e medido, e o
    caminho para endurecer a trava é exigir decision_ref, não acrescentar termo."""
    for cid, item in _itens_de_checkpoint(dados):
        valor = item.get("decision_quote")
        if not isinstance(valor, str) or not valor.strip():
            continue  # ausência e vazio são de checkpoint-decision-quote
        texto = _normaliza_citacao(valor)
        # O TERMO é normalizado junto com a citação. Sem isto, as variantes acentuadas da
        # lista ('o usuário', 'sem objeção', 'não objetou') nunca casariam com nada — elas
        # seriam entradas MORTAS, cobertas por acidente pelas gêmeas sem acento, e o
        # comentário da constante estaria descrevendo um comportamento que o código não tem.
        if any(_casa_palavra_inteira(texto, _sem_acento_minusculo(t))
               for t in PARAFRASE_ACEITA):
            continue
        bloqueados = [t for t in PARAFRASE_BLOQUEADA
                      if _casa_palavra_inteira(texto, _sem_acento_minusculo(t))]
        if not bloqueados:
            continue
        achado("checkpoint-quote-paraphrase", rel,
               "checkpoint %s com decision_quote em discurso indireto — %s. A citação é "
               "TRANSCRIÇÃO, não paráfrase: 'o usuário aprovou' é o relato do avaliado "
               "sobre o avaliador, e é compatível com não ter havido humano nenhum"
               % (cid, ", ".join(repr(t) for t in bloqueados)))


def regra_checkpoint_decision_ref(rel, dados):
    """Checkpoint aprovado exige decision_ref: âncora externa e conferível.

    SEVERIDADE CONDICIONAL, declarada: erro em Level 5 sempre, erro em Level 3+ quando o
    repositório tem `gh`, aviso em Level 3+ sem `gh` — para preservar o modo arquivo. O
    achado sai nos dois casos; o que muda é se ele bloqueia."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_EVIDENCIA:
        return
    itens = [(cid, item) for cid, item in _itens_de_checkpoint(dados)
             if _exige_evidencia(item)]
    if not itens:
        return
    if nivel >= NIVEL_ANCORA_SEMPRE:
        sev, motivo = "erro", "Level %d exige âncora SEMPRE" % nivel
    elif gh_disponivel():
        sev, motivo = "erro", "o repositório tem `gh` e a âncora é obtenível"
    else:
        sev, motivo = ("aviso",
                       "o repositório NÃO tem `gh`: fica em AVISO para preservar o modo "
                       "arquivo, e a aprovação permanece auto-atestável com citação")
    for cid, item in itens:
        if "decision_ref" not in item or item["decision_ref"] is None:
            achado("checkpoint-decision-ref", rel,
                   "checkpoint %s aprovado em Level %d e SEM decision_ref (%s): a citação "
                   "literal reduz a autoatestação mas não a elimina, e o que torna a "
                   "aprovação verificável por um terceiro é a âncora externa"
                   % (cid, nivel, motivo), severidade=sev)
            continue
        valor = item["decision_ref"]
        if not isinstance(valor, str):
            continue  # tipo já é achado de state-form-comprehensible
        if eh_placeholder(valor):
            achado("checkpoint-decision-ref", rel,
                   "checkpoint %s aprovado em Level %d com decision_ref em placeholder ou "
                   "vazia (%r) (%s): âncora fabricada é pior que âncora ausente, porque a "
                   "ausência é visível" % (cid, nivel, valor, motivo), severidade=sev)


def regra_waiting_room_transition(rel, dados):
    """Havendo checkpoint obrigatório, a cadeia VISITA a sala de espera antes de TASKING.

    Se entrar na sala de espera fosse opcional, quem nunca entra nunca encontra a tranca: a
    checagem de "todos aprovados" mora na aresta que SAI dela.

    DEPENDE DA CAMADA 1 DO verify.sh. Esta regra lê a cadeia de `transitions`, que o próprio
    agente escreve; a INTEGRIDADE dessa cadeia — from[N] == to[N-1], timestamps crescentes,
    último to == status — é propriedade do .ai/metrics/verify.sh. Sem aquela camada, esta
    regra é burlável por construção de cadeia falsa."""
    obrigatorios = [cid for cid, item in _itens_de_checkpoint(dados)
                    if _obrigatorio(item)]
    if not obrigatorios:
        return
    transicoes = dados.get("transitions")
    if not isinstance(transicoes, list):
        return  # forma já é achado
    destinos = [e.get("to") for e in transicoes if isinstance(e, dict)]
    if ESTADO_TASKING not in destinos:
        return
    i_tasking = destinos.index(ESTADO_TASKING)
    if SALA_DE_ESPERA in destinos[:i_tasking]:
        return
    achado("waiting-room-transition", rel,
           "a cadeia de transitions chega a %s sem ter visitado %s, e a entrega declara "
           "checkpoint obrigatório (%s): havendo checkpoint obrigatório, entrar na sala de "
           "espera é o ÚNICO ramo válido a partir de PLANNING — se entrar fosse opcional, "
           "quem nunca entra nunca encontra a tranca"
           % (ESTADO_TASKING, SALA_DE_ESPERA, ", ".join(obrigatorios)))


def regra_gate1_written_by_checkpoint(rel, dados):
    """planning.gate1_approved = true exige o checkpoint que o escreveu.

    O campo é escrito por UM lugar só (.ai/skills/human-checkpoint.md, Gate 1 aprovado).
    Sem o checkpoint correspondente, `true` no campo é o avaliado aprovando o próprio
    gate — e é a forma mais direta de todas as travas deixarem de valer de uma vez."""
    if not _verdadeiro_estrito(_planning_de(dados).get("gate1_approved")):
        return
    candidatos = []
    for cid, item in _itens_de_checkpoint(dados):
        if item.get("gate") != GATE_ESCOPO:
            continue
        candidatos.append(cid)
        if _status_de_checkpoint(item)[0] != "aprovado":
            continue
        citacao = item.get("decision_quote")
        if isinstance(citacao, str) and not eh_placeholder(citacao):
            return
    achado("gate1-written-by-checkpoint", rel,
           "planning.gate1_approved = true e NENHUM checkpoint satisfaz gate 1 + status "
           "approved + citação literal (checkpoints com gate 1: %s): este campo é escrito "
           "por um lugar só, o mecanismo de checkpoint, e `true` sem o checkpoint que o "
           "escreveu é o avaliado aprovando o próprio gate"
           % (", ".join(candidatos) or "nenhum"))


# ------------------- estágio de PR: independência do revisor e baseline estruturado
def _prs_de(dados):
    p = dados.get("prs")
    return p if isinstance(p, dict) else {}


def _itens_de_pr(dados):
    """[(id, item)] só dos itens que são objeto. Item com forma errada já é achado de
    state-form-comprehensible, e NÃO silencia as regras sobre os demais."""
    prs = _prs_de(dados)
    return [(pid, prs[pid]) for pid in sorted(prs) if isinstance(prs[pid], dict)]


def _em_fase_de_pr(dados):
    """True quando a ENTREGA está em fase de PR. Nunca lê prs.*.status."""
    status = dados.get("status")
    return isinstance(status, str) and status in STATUS_FASE_DE_PR


def _modo_de_revisao(item):
    """('independente' | 'autorevisao' | 'ausente' | 'incompreensivel', valor bruto).

    FAIL-CLOSED no valor não canônico: `"Independent"` NÃO é `independent`, e também não
    concede a dispensa que a ausência concederia em L1/L2 — ele cai em 'incompreensivel',
    que a regra de evidência trata como independente. Sem isso, trocar a caixa de uma letra
    desligaria a exigência de âncora em silêncio."""
    valor = item.get("ai_review_mode")
    if valor is None:
        return "ausente", valor
    if not isinstance(valor, str):
        return "incompreensivel", valor
    if valor == MODO_INDEPENDENTE:
        return "independente", valor
    if valor == MODO_AUTOREVISAO:
        return "autorevisao", valor
    return "incompreensivel", valor


def regra_pr_status_enum(rel, dados):
    """prs.*.status pertence ao enum do esqueleto."""
    for pid, item in _itens_de_pr(dados):
        if "status" not in item:
            achado("pr-status-enum", rel,
                   "PR %s sem o campo status: ausência não é 'sem status', é achado — "
                   "campo ausente que dispensaria um gate conta como presente e "
                   "obrigatório" % pid)
            continue
        valor = item["status"]
        if valor is None or valor == "":
            achado("pr-status-enum", rel,
                   "PR %s com status falsy (%r): null e string vazia são valores "
                   "PRESENTES e nenhum deles é uma situação de PR" % (pid, valor))
            continue
        if not isinstance(valor, str):
            continue  # tipo já é achado de state-form-comprehensible
        if valor not in PR_STATUS_ENUM:
            achado("pr-status-enum", rel,
                   "PR %s com status %r fora do enum do esqueleto de delivery-state (%s)"
                   % (pid, valor, ", ".join(PR_STATUS_ENUM)))


def regra_state_pr_reference(rel, dados):
    """Entrega Level 2+ em fase de PR tem >=1 PR declarado — e OMITIR O BLOCO `prs` NÃO
    ISENTA, porque sem ele as regras que o percorrem passam CALADAS, que é a forma mais
    barata de todas elas deixarem de valer.

    A perna que cobrava `tasks.*.pr` apontando PR existente saiu com o campo (DEC-012,
    parte 4): a relação mora num lugar só, `prs.*.tasks`."""
    prs = _prs_de(dados)
    nivel = _nivel_inteiro(dados)
    if nivel is not None and nivel >= NIVEL_AI_REVIEW and _em_fase_de_pr(dados) \
            and not prs:
        achado("state-pr-reference", rel,
               "entrega Level %d com status %r (fase de PR) e NENHUM PR declarado em prs: "
               "a revisão roda sempre a partir do Level 2, e OMITIR O BLOCO NÃO "
               "ISENTA — ausência de bloco é ausência de PR, nunca 'não era necessário'"
               % (nivel, dados.get("status")))


def regra_ai_review_mode_required(rel, dados):
    """Level 2+ com a ENTREGA em fase de PR exige ai_review_mode no enum.

    O GATILHO É A FASE DA ENTREGA, NÃO O STATUS DO PR. Na origem a regra olhava
    prs.*.status, e `"open"` — valor canônico do próprio template — isentava o PR do AI
    Review inteiro."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_AI_REVIEW:
        return
    if not _em_fase_de_pr(dados):
        return
    for pid, item in _itens_de_pr(dados):
        situacao, valor = _modo_de_revisao(item)
        if situacao in ("independente", "autorevisao"):
            continue
        if situacao == "ausente":
            achado("ai-review-mode-required", rel,
                   "PR %s em entrega Level %d com status %r (fase de PR) e SEM "
                   "ai_review_mode: a partir do Level 2 a revisão roda SEMPRE e o modo "
                   "é declarado, e ausência não é 'não houve revisão' — é revisão sem dizer quem a "
                   "fez. O status do PR é %r, e VALOR CANÔNICO DE PR NÃO ISENTA: o "
                   "gatilho desta regra é a fase da ENTREGA, porque na origem o gatilho "
                   "era o status do PR e `open` isentava a revisão inteira"
                   % (pid, nivel, dados.get("status"), item.get("status")))
            continue
        achado("ai-review-mode-required", rel,
               "PR %s em entrega Level %d com ai_review_mode %r fora do enum (%s): valor "
               "não canônico desligaria a exigência de âncora, e por isso ele conta como "
               "INDEPENDENTE para a regra de evidência (fail-closed)"
               % (pid, nivel, valor, ", ".join(AI_REVIEW_MODE_ENUM)))


def regra_ai_review_independence_evidence(rel, dados):
    """ai_review_mode: independent exige independence_evidence preenchido.

    Sem nível mínimo: declarar independência é afirmação forte em qualquer nível, e o que a
    sustenta é a âncora. `independent` SEM âncora não distingue independência de afirmação.

    LIMITE DECLARADO: a regra afere FORMA de âncora (não vazia, não placeholder), nunca
    conferibilidade — ver limite_declarado_ancora_de_independencia em rules.yaml."""
    for pid, item in _itens_de_pr(dados):
        situacao, valor = _modo_de_revisao(item)
        if situacao not in ("independente", "incompreensivel"):
            continue
        rotulo = ("ai_review_mode %r, que conta como independente (fail-closed)" % valor
                  if situacao == "incompreensivel" else "ai_review_mode independent")
        if "independence_evidence" not in item or item["independence_evidence"] is None:
            achado("ai-review-independence-evidence", rel,
                   "PR %s com %s e SEM independence_evidence: id de sub-agente, link de "
                   "run ou timestamp de sessão distinta. Independência declarada sem "
                   "âncora é indistinguível de independência afirmada" % (pid, rotulo))
            continue
        evidencia = item["independence_evidence"]
        if not isinstance(evidencia, str):
            continue  # tipo já é achado de state-form-comprehensible
        if eh_placeholder(evidencia):
            achado("ai-review-independence-evidence", rel,
                   "PR %s com %s e independence_evidence vazia ou em placeholder (%r): "
                   "placeholder deixado no campo é o mesmo que campo ausente, com a "
                   "aparência de preenchido" % (pid, rotulo, evidencia))


def regra_ai_review_self_reviewed_warning(rel, dados):
    """self_reviewed gera AVISO sempre, em toda ocorrência, inclusive em L1/L2.

    AVISO, e NUNCA erro — nem com --severity erro. A assimetria é o ponto: `independent`
    sem âncora é ERRO e `self_reviewed` é AVISO. Na origem era o contrário na prática —
    self_reviewed avisava e independent não emitia nada — e o modo HONESTO custava mais
    que o modo falso, o que fez o campo medir coragem em vez de independência."""
    for pid, item in _itens_de_pr(dados):
        if _modo_de_revisao(item)[0] != "autorevisao":
            continue
        achado("ai-review-self-reviewed-warning", rel,
               "PR %s com ai_review_mode self_reviewed: modo DEGRADADO, revisão feita na "
               "mesma sessão que implementou. É permitido quando não há mecanismo de "
               "sub-agente, e sai em AVISO justamente para que declarar a verdade não "
               "custe mais que declarar independência que não houve" % pid,
               severidade="aviso")


def regra_baseline_before_first_task(rel, dados):
    """Level 3+: task em in_progress ou além exige verification_baseline capturado.

    Sem baseline capturado ANTES da primeira task, nenhuma falha pode ser classificada
    como pré-existente — e "já estava falhando" sem a lista é a opinião do avaliado sobre
    si mesmo."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_BASELINE:
        return
    tasks = dados.get("tasks")
    if not isinstance(tasks, dict):
        return  # forma já é achado
    comecadas = [tid for tid in sorted(tasks)
                 if isinstance(tasks[tid], dict)
                 and tasks[tid].get("status") in TASK_STATUS_EM_DIANTE]
    if not comecadas:
        return
    baseline = dados.get("verification_baseline")
    if not isinstance(baseline, dict):
        achado("baseline-before-first-task", rel,
               "entrega Level %d com task já começada (%s) e SEM o bloco "
               "verification_baseline: o baseline é capturado na árvore limpa ANTES da "
               "primeira task, e omitir o bloco não é 'não havia falha' — é não ter "
               "medido" % (nivel, ", ".join(comecadas)))
        return
    for campo in BASELINE_CAMPOS_TEXTO:
        if campo not in baseline or baseline[campo] is None:
            achado("baseline-before-first-task", rel,
                   "entrega Level %d com task já começada (%s) e "
                   "verification_baseline.%s ausente: o baseline sem o comando e sem o "
                   "instante da captura não prova captura nenhuma"
                   % (nivel, ", ".join(comecadas), campo))
            continue
        valor = baseline[campo]
        if not isinstance(valor, str):
            continue  # tipo já é achado de state-form-comprehensible
        if eh_placeholder(valor):
            achado("baseline-before-first-task", rel,
                   "entrega Level %d com verification_baseline.%s vazio ou em "
                   "placeholder (%r): placeholder deixado no campo é o mesmo que campo "
                   "ausente, com a aparência de preenchido" % (nivel, campo, valor))


def regra_regression_against_baseline(rel, dados):
    """Regressão com type: preexisting exige o teste presente no baseline capturado.

    É a única classificação de regressão que depende de dado capturado ANTES, e é
    exatamente a que o agente tem incentivo para escolher: relabelar regressão como
    pré-existente passava em todos os gates e levava direto a PREPARING_PR."""
    regressoes = dados.get("regressions_detected")
    if not isinstance(regressoes, list):
        return  # forma já é achado
    baseline = dados.get("verification_baseline")
    bruto = baseline.get("failing_tests") if isinstance(baseline, dict) else None
    # Tipo errado em failing_tests NÃO levanta exceção e NÃO vira ausência silenciosa: a
    # lista conhecida fica vazia, e a comparação abaixo reprova o `preexisting`. O tipo em
    # si é achado de state-form-comprehensible.
    conhecidos = frozenset(n for n in bruto if isinstance(n, str)) \
        if isinstance(bruto, list) else frozenset()
    for i, entrada in enumerate(regressoes):
        if not isinstance(entrada, dict):
            continue  # forma já é achado
        tipo = entrada.get("type")
        if not isinstance(tipo, str):
            continue  # forma já é achado
        if tipo not in REGRESSION_TYPE_ENUM:
            achado("regression-against-baseline", rel,
                   "regressions_detected[%d] com type %r fora do vocabulário (%s): valor "
                   "não canônico não pode ser a via que escapa da comparação com o "
                   "baseline, e por isso ele é achado em vez de 'tipo desconhecido'"
                   % (i, tipo, ", ".join(REGRESSION_TYPE_ENUM)))
            continue
        if tipo != REGRESSION_PREEXISTENTE:
            continue
        nome = entrada.get("test")
        if not isinstance(nome, str) or not nome.strip() or eh_placeholder(nome):
            achado("regression-against-baseline", rel,
                   "regressions_detected[%d] declarada preexisting e sem o NOME do teste "
                   "(%r): a classificação é aferida por comparação com "
                   "verification_baseline.failing_tests, e sem nome não há o que comparar"
                   % (i, entrada.get("test")))
            continue
        if nome in conhecidos:
            continue
        achado("regression-against-baseline", rel,
               "regressions_detected[%d] classifica %r como preexisting e o teste NÃO "
               "está em verification_baseline.failing_tests (capturados: %s): "
               "pré-existente é comparação com lista capturada antes, nunca julgamento — "
               "sem o teste no baseline, 'já estava falhando' é a palavra do avaliado "
               "sobre a própria mudança"
               % (i, nome, ", ".join(sorted(conhecidos)) or "nenhum"))


# ------------------- Level 4 e 5: o preço do nível crítico, cobrado por conjunção
def _em_pos_planning(dados):
    """True quando a ENTREGA passou de PLANNING.

    Mesmo gatilho de planning-contract-gate, e pelo mesmo motivo: o que se cobra é a
    entrega que AVANÇOU sem o artefato, nunca a que está legitimamente parada na sala de
    espera ou bloqueada."""
    status = dados.get("status")
    return isinstance(status, str) and status in STATUS_POS_PLANNING


def _em_gate_ou_pos_planning(dados):
    """True quando a entrega passou de PLANNING OU está na sala de espera do gate.

    DEC-016, D-3: as regras que ancoram uma AFIRMAÇÃO em disco (booleano `true` → seção;
    lente antes do Gate 1) não esperam o gate ser aprovado. O humano decide o gate LENDO
    os artefatos, e decidir sobre um `planning.md` cujo booleano o lint ainda não confrontou
    é aprovar sem conferência. A sala de espera continua isenta das regras que cobram
    PROGRESSÃO (o booleano em `false`, o artefato ainda por fazer): ali esperar é o certo."""
    status = dados.get("status")
    return isinstance(status, str) and (status in STATUS_POS_PLANNING
                                        or status == "WAITING_HUMAN_CHECKPOINT")


def _checkpoints_aprovados_com_ancora(dados):
    """[(id, tem_citacao, tem_ancora)] dos checkpoints APROVADOS."""
    out = []
    for cid, item in _itens_de_checkpoint(dados):
        if _status_de_checkpoint(item)[0] != "aprovado":
            continue
        campos = []
        for campo in ("decision_quote", "decision_ref"):
            valor = item.get(campo)
            campos.append(isinstance(valor, str) and not eh_placeholder(valor))
        out.append((cid, campos[0], campos[1]))
    return out


def regra_l4_planning_artifacts(rel, dados):
    """Level 4+ pós-PLANNING exige os TRÊS booleanos de planejamento.

    CONJUNTIVA e FAIL-CLOSED: campo ausente conta como false, e 0, 1, "true" não
    satisfazem. Emite UM achado POR CAMPO faltante, nomeando qual — um achado agregado
    ("artefatos de planejamento incompletos") não diz o que fazer, e o que não diz o que
    fazer não é consertado. Não há caminho parcial: o preço do nível é o que o torna
    seguro, e artefato "pulado porque dá no mesmo" transforma o Level 4 em Level 3 com
    nome maior."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_L4:
        return
    if not _em_pos_planning(dados):
        return
    planning = _planning_de(dados)
    for campo in PLANNING_CAMPOS_L4:
        if _verdadeiro_estrito(planning.get(campo)):
            continue
        achado("l4-planning-artifacts", rel,
               "entrega Level %d com status %r (pós-PLANNING) e planning.%s = %s: em "
               "Level 4 e 5 os três artefatos de planejamento são CONJUNTIVOS e não há "
               "caminho parcial — %s"
               % (nivel, dados.get("status"), campo,
                  _descreve_valor(planning, campo),
                  ", ".join(PLANNING_CAMPOS_L4)))


def regra_l4_rollback_when_operational(rel, dados):
    """rollback_plan_done é exigido pós-PLANNING em DUAS condições, e basta uma:

      * `planning.is_operational = true` em Level 4 ou 5 — scheduler, fila, migração ou
        integração externa: exatamente a classe de defeito que não aparece no teste do
        caminho feliz e cujo conserto em produção depende de OPERAÇÃO, não de deploy;
      * **Level 5, sempre** — independente de `is_operational`.

    A SEGUNDA PERNA ENTROU NA v2.0.0, e ela fecha uma regra que o framework declarava e
    verificava pela metade. `.ai/agent/level-policy.md` diz, desde a v0.8.0, que em Level 5
    o plano de rollback é obrigatório **sempre** — "não só quando a entrega é operacional".
    O executor cobrava só a perna de `is_operational`, e `is_operational` é escrito pela
    classificação, que é o avaliado falando sobre a própria mudança: bastava declarar
    `false` numa entrega Level 5 para o plano de rollback deixar de ser exigido, com a
    política dizendo o contrário em voz alta.

    Em Level 5 a condição não depende de campo que o avaliado escolhe: depende do NÍVEL, e
    o nível é cobrado por `state-level-valid` antes de qualquer isenção."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_L4:
        return
    if not _em_pos_planning(dados):
        return
    planning = _planning_de(dados)
    operacional = _verdadeiro_estrito(planning.get("is_operational"))
    if not operacional and nivel < NIVEL_L5:
        return
    if _verdadeiro_estrito(planning.get("rollback_plan_done")):
        return
    motivo = ("declara planning.is_operational = true" if operacional
              else "é Level 5, onde o plano de rollback é obrigatório SEMPRE, "
                   "independente de planning.is_operational")
    achado("l4-rollback-when-operational", rel,
           "entrega Level %d com status %r %s e tem planning.rollback_plan_done = %s: "
           "scheduler, fila, migração e integração externa produzem defeito cujo conserto "
           "é OPERACIONAL, e entrega sem plano de rollback é entrega sem a única saída que "
           "não depende de deploy"
           % (nivel, dados.get("status"), motivo,
              _descreve_valor(planning, "rollback_plan_done")))


def regra_l5_risk_review(rel, dados):
    """Level 5 pós-PLANNING exige risk_review_done."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_L5:
        return
    if not _em_pos_planning(dados):
        return
    planning = _planning_de(dados)
    if _verdadeiro_estrito(planning.get("risk_review_done")):
        return
    achado("l5-risk-review", rel,
           "entrega Level %d com status %r (pós-PLANNING) e planning.risk_review_done = "
           "%s: em Level 5 a revisão de risco roda ANTES da aprovação humana e ANTES de "
           "qualquer implementação — depois do código ela deixa de ser revisão e passa a "
           "ser justificativa"
           % (nivel, dados.get("status"),
              _descreve_valor(planning, "risk_review_done")))


def regra_l5_approval_anchored(rel, dados):
    """Level 5 pós-PLANNING exige >=1 checkpoint approved com decision_ref E
    decision_quote.

    A citação reduz a autoatestação; a ÂNCORA é o que torna a aprovação verificável por
    terceiro. Em Level 5 as duas são exigidas juntas, e é o único nível onde a âncora não
    é negociável nem na ausência de `gh`."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_L5:
        return
    if not _em_pos_planning(dados):
        return
    aprovados = _checkpoints_aprovados_com_ancora(dados)
    if any(citacao and ancora for _cid, citacao, ancora in aprovados):
        return
    if not aprovados:
        achado("l5-approval-anchored", rel,
               "entrega Level %d com status %r (pós-PLANNING) e NENHUM checkpoint em "
               "approved: em Level 5 a ausência de aprovação humana registrada não é "
               "lacuna de documentação, é IMPEDIMENTO — e omitir o bloco não isenta"
               % (nivel, dados.get("status")))
        return
    faltas = ", ".join(
        "%s (%s)" % (cid, " e ".join(
            [r for r, ok in (("decision_quote", citacao), ("decision_ref", ancora))
             if not ok]))
        for cid, citacao, ancora in aprovados if not (citacao and ancora))
    achado("l5-approval-anchored", rel,
           "entrega Level %d com status %r e NENHUM checkpoint approved reúne citação "
           "literal E âncora externa — falta: %s. Em Level 5 as duas camadas são exigidas "
           "juntas: a citação reduz a autoatestação, a âncora é o que um terceiro confere"
           % (nivel, dados.get("status"), faltas))


def _portas_abertas(planning):
    """As portas de mão única que NÃO estão fechadas pelo booleano false. Fail-closed."""
    return [c for c in PORTAS_DE_MAO_UNICA if planning.get(c) is not False]


def regra_spec_lens_before_gate1(rel, dados):
    """Porta de mão única aberta: spec_review_done = true ANTES do primeiro Gate 1 approved.

    O GATILHO É O RISCO, NÃO O NÍVEL: contrato, schema, dependência nova ou escrita em
    terceiro — `has_contract_change`, `has_schema_change`, `has_new_dependency` e
    `writes_third_party`. Só o booleano false fecha a porta; ausência, null e "false" a
    deixam aberta, porque o campo que dispensaria a lente é escrito pelo avaliado.

    A ordem é a regra, não o conteúdo: requisito ruim que passa custa a ENTREGA INTEIRA, e
    código ruim que passa custa um PR. Gate 1 aprovado com a lente ainda pendente é o gate
    tendo lido o artefato que a lente ia atacar.

    LIMITE DECLARADO: o campo booleano não tem timestamp, então a ordem é inferida da
    CONJUNÇÃO — gate já aprovado E lente ainda não feita não pode ter acontecido na ordem
    certa. A integridade da cadeia de `transitions` é de .ai/metrics/verify.sh, e a
    visita à sala de espera é de waiting-room-transition: nenhuma das duas é
    reimplementada aqui.

    SEGUNDA PERNA (DEC-015, item 8): a lente não depende do Gate 1. Porta aberta e entrega
    pós-PLANNING com spec_review_done diferente de true é achado, haja ou não Gate 1 —
    sem ela, NÃO declarar o Gate 1 desligava a lente junto. Quando a perna da ordem já
    acusou, esta não repete o achado.

    PISO DE LEVEL 3 NA SEGUNDA PERNA, e só nela: as portas são fail-closed (ausência conta
    como aberta), e sem piso toda entrega L1/L2 pós-PLANNING sem bloco planning{} seria
    achado — o exemplar conforme L2 inclusive. Dentro do piso a porta ausente continua
    aberta. Um L2 que toca schema ou contrato não fica no L2: sobe para L3 (DEC-015, Q2), e
    aí a perna morde. A perna da ORDEM continua sem piso."""
    planning = _planning_de(dados)
    if _verdadeiro_estrito(planning.get("spec_review_done")):
        return
    portas = _portas_abertas(planning)
    if not portas:
        return
    aprovados = [cid for cid, item in _itens_de_checkpoint(dados)
                 if item.get("gate") == GATE_ESCOPO
                 and _status_de_checkpoint(item)[0] == "aprovado"]
    if not aprovados:
        nivel = _nivel_inteiro(dados)
        if (nivel is not None and nivel >= NIVEL_LENTE_SEM_GATE
                and _em_gate_ou_pos_planning(dados)):
            achado("spec-lens-before-gate1", rel,
                   "entrega com porta de mão única aberta (%s) está em %r (pós-PLANNING "
                   "ou na sala de espera do gate) "
                   "com planning.spec_review_done = %s e SEM Gate 1 aprovado: a lente "
                   "adversarial de spec é exigida pela porta, não pelo gate — não declarar "
                   "o Gate 1 não dispensa a lente"
                   % (", ".join("%s = %s" % (c, _descreve_porta(planning, c))
                                for c in portas),
                      dados.get("status"), _descreve_valor(planning, "spec_review_done")))
        return
    achado("spec-lens-before-gate1", rel,
           "entrega com porta de mão única aberta (%s) tem o Gate 1 APROVADO (%s) e "
           "planning.spec_review_done = %s: a lente adversarial de spec roda ANTES do "
           "Gate 1, e um gate já aprovado com a lente pendente não pode ter acontecido "
           "nessa ordem. Só o booleano false fecha a porta. Requisito ruim que passa custa "
           "a entrega inteira"
           % (", ".join("%s = %s" % (c, _descreve_porta(planning, c)) for c in portas),
              ", ".join(aprovados), _descreve_valor(planning, "spec_review_done")))


def _descreve_porta(planning, campo):
    if campo not in planning:
        return "ausente"
    return repr(planning[campo]) if planning[campo] is not True else "true"


def _premissa_de_permanencia(dados, nivel):
    """True quando `assumptions` traz a premissa da EXCEÇÃO de escalada.

    LISTA FECHADA, como a blocklist de paráfrase: a regra afere a PRESENÇA de uma premissa
    que nomeia a permanência no nível em que a entrega ficou, nunca a validade dela. O escape existe para não
    impedir a exceção legítima — filtro simples sobre comportamento já coberto e testado —
    e é AUDITÁVEL justamente por morar em `assumptions`."""
    premissas = dados.get("assumptions")
    if not isinstance(premissas, list):
        return False
    termos_de_nivel = tuple(t % nivel for t in PREMISSA_NIVEL)
    for item in premissas:
        if not isinstance(item, str):
            continue
        texto = _normaliza_citacao(item)
        if not any(t in texto for t in PREMISSA_PERMANENCIA):
            continue
        if any(_casa_palavra_inteira(texto, t) for t in termos_de_nivel):
            return True
    return False


def regra_escalation_operational(rel, dados):
    """Entrega com is_operational = true abaixo do Level 4 é achado, salvo premissa.

    A escalada por operação é a parte da classificação que não é contagem de arquivos:
    scheduler novo, claim/lock/idempotência, evento assíncrono, risco de duplicidade,
    entidade presa em estado intermediário, migração sensível e rollback operacional sobem
    a entrega para o Level 4, de qualquer nível abaixo dele: classificar como Level 2 não
    desliga a escalada. Esta é a ÚNICA regra desta família que aceita uma declaração do
    agente como escape, e isso é deliberado: a alternativa seria impedir a exceção
    legítima."""
    if not _verdadeiro_estrito(_planning_de(dados).get("is_operational")):
        return
    nivel = _nivel_inteiro(dados)
    if nivel not in LEVEIS_VALIDOS or nivel >= NIVEL_ESCALADA:
        return
    if _premissa_de_permanencia(dados, nivel):
        return
    achado("escalation-operational", rel,
           "entrega declara planning.is_operational = true e PERMANECE level %d sem "
           "premissa registrada em assumptions: a escalada por operação sobe a entrega "
           "para o Level %d, e a exceção (filtro simples sobre comportamento já coberto e "
           "testado) exige a premissa escrita, nomeando a permanência no Level %d — "
           "premissa não registrada é escalada não avaliada"
           % (nivel, NIVEL_ESCALADA, nivel))


def regra_task_issue_multidev(rel, dados):
    """Level 4/5 com claim por issue: toda task tem task_issue, e a âncora tem número.

    LIMITE DECLARADO: "mais de um responsável" NÃO é legível no estado — não existe campo
    que diga quantas pessoas trabalham na entrega, e inventar um seria campo sem regra que
    o leia. O gatilho verificável é o ESQUEMA já declarado: uma task com `task_issue`
    preenchido declara o claim por issue, e aí a task sem o campo é task cujo claim não
    mora em lugar nenhum.

    O claim é o ASSIGNEE DA ISSUE, nunca um nome escrito em arquivo: nome em arquivo é
    claim que duas sessões escrevem ao mesmo tempo sem conflito de merge visível."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_L4:
        return
    tasks = dados.get("tasks")
    if not isinstance(tasks, dict):
        return  # forma já é achado
    itens = [(tid, tasks[tid]) for tid in sorted(tasks) if isinstance(tasks[tid], dict)]
    declarados = [(tid, t.get("task_issue")) for tid, t in itens
                  if isinstance(t.get("task_issue"), str)
                  and not eh_placeholder(t.get("task_issue"))]
    if not declarados:
        return
    for tid, valor in declarados:
        if RE_ANCORA_COM_NUMERO.search(valor):
            continue
        achado("task-issue-multidev", rel,
               "tasks.%s.task_issue = %r não tem número de issue: o claim é o ASSIGNEE DA "
               "ISSUE, e issue tem número. Nome escrito em arquivo é o claim que duas "
               "sessões gravam ao mesmo tempo sem conflito de merge visível"
               % (tid, valor))
    nomeados = set(tid for tid, _v in declarados)
    for tid, task in itens:
        if tid in nomeados:
            continue
        valor = task.get("task_issue")
        achado("task-issue-multidev", rel,
               "entrega Level %d declara claim por issue em %s e a task %s está com "
               "task_issue %s: esquema de claim pela metade é task cujo dono não mora em "
               "lugar nenhum — quem reivindica uma task reivindica a issue dela"
               % (nivel, ", ".join(sorted(nomeados)), tid,
                  "ausente" if "task_issue" not in task else repr(valor)))


# -------------------------- closeout: a dívida que fecha a entrega, e a ordem da retenção
def _followups_de(dados):
    f = dados.get("follow_ups") if isinstance(dados, dict) else None
    return f if isinstance(f, dict) else {}


def _itens_de_followup(dados):
    """Pares (id, item) dos follow-ups cujo item é objeto. Item fora da forma é acusado por
    state-form-comprehensible, que roda ANTES — aqui ele é ignorado para que a semântica
    não seja avaliada sobre forma que o leitor não compreende."""
    fs = _followups_de(dados)
    return [(fid, fs[fid]) for fid in sorted(fs) if isinstance(fs[fid], dict)]


def _followup_obrigatorio(item):
    """Default TRUE. Ausência conta como obrigatório, e coerção NÃO dispensa: só o booleano
    false explícito dispensa. Mesma construção de `obrigatorio` no checkpoint e de
    `human_review_required` no PR."""
    return item.get("required_before_closeout") is not False


def _followup_aberto(item):
    """True quando o follow-up NÃO está em nenhum dos três estados resolvidos.

    Status ausente, nulo, de tipo errado ou fora do enum conta como ABERTO. É o ramo
    fail-closed: o campo é escrito pelo avaliado, e o valor que o liberaria do gate é
    exatamente o que ele tem incentivo para escrever."""
    valor = item.get("status")
    return not (isinstance(valor, str) and valor in FOLLOWUP_RESOLVIDOS)


def _fechamento_declarado(dados):
    """O valor de final_status quando ele pertence à FAMÍLIA DE FECHAMENTO, ou None.

    A comparação é por PREFIXO, como manda o registry: `closed` e
    `closed_with_required_follow_up_tracked` entram, `blocked_by_required_follow_up` e
    `frozen` não. Valor fora do enum também não entra — valor desconhecido não concede a
    isenção que o canônico concederia, e aqui ele também não traz a obrigação do
    fechamento, porque `state-final-status-enum` já o acusou."""
    valor = dados.get("final_status")
    if not isinstance(valor, str) or valor not in FINAL_STATUS_ENUM:
        return None
    if not valor.startswith(FINAL_STATUS_FAMILIA_FECHADA):
        return None
    return valor


def regra_state_closed_followup(rel, dados):
    """final_status na família `closed*` com follow-up obrigatório AINDA ABERTO.

    Entrega que fecha com dívida obrigatória aberta fecha mentindo, e o valor que ela
    deveria ter escrito existe: `blocked_by_required_follow_up`.

    A regra é de classe `integridade`, e tem de ser: conceder-lhe isenção por `final_status`
    seria conceder isenção pelo PRÓPRIO CAMPO que a regra avalia — a entrega se isentando da
    trava que julga o fechamento dela."""
    fechamento = _fechamento_declarado(dados)
    if fechamento is None:
        return
    for fid, item in _itens_de_followup(dados):
        if not _followup_obrigatorio(item):
            continue
        if not _followup_aberto(item):
            continue
        valor = item.get("status")
        achado("state-closed-followup", rel,
               "entrega com final_status %r e o follow-up %s com "
               "required_before_closeout=true e status %s: entrega que fecha com dívida "
               "obrigatória aberta fecha mentindo. O valor correto para esta entrega é "
               "blocked_by_required_follow_up, e o caminho para %r é o follow-up em "
               "`tracked` com backlog_ref apontando issue existente"
               % (fechamento, fid,
                  "ausente" if "status" not in item else repr(valor), fechamento))


def regra_followup_tracked_ref(rel, dados):
    """follow-up `tracked` exige backlog_ref preenchido e NÃO placeholder.

    É a camada OFFLINE da âncora. A camada que distingue dívida rastreada de dívida escrita
    é `backlog-ref-verifiable`, executada pela camada 2b de .ai/metrics/verify.sh — esta
    aqui é o que se verifica sem rede, e ela não substitui a outra."""
    for fid, item in _itens_de_followup(dados):
        if item.get("status") != FOLLOWUP_TRACKED:
            continue
        valor = item.get("backlog_ref")
        if isinstance(valor, str) and desmarcar(valor) and not eh_placeholder(valor):
            continue
        achado("followup-tracked-ref", rel,
               "follow-up %s declara status `tracked` e backlog_ref %s: `tracked` significa "
               "rastreado FORA deste arquivo, e sem a referência ele é um follow-up aberto "
               "com outro nome"
               % (fid, "ausente" if "backlog_ref" not in item else repr(valor)))


def regra_retention_order(rel, dados, rel_dir):
    """transient_artifacts_removed = true exige audit_record_path preenchido E o arquivo
    EXISTINDO em disco.

    Codifica a ordem da retenção: nada é removido antes de o permanente estar consolidado e
    o registro gravado. A razão é que a remoção é irreversível e o registro é a única coisa
    que sobrevive a ela — declarar a remoção feita com o registro inexistente é declarar
    que o rastro foi apagado e nada ficou no lugar."""
    retencao = dados.get("artifact_retention")
    if not isinstance(retencao, dict):
        return
    if retencao.get("transient_artifacts_removed") is not True:
        return
    valor = retencao.get("audit_record_path")
    if not isinstance(valor, str) or not desmarcar(valor) or eh_placeholder(valor):
        achado("retention-order", rel,
               "artifact_retention.transient_artifacts_removed = true e "
               "audit_record_path %s: a ordem da retenção é registro ANTES da remoção, e "
               "remoção declarada sem registro é rastro apagado sem nada no lugar"
               % ("ausente" if "audit_record_path" not in retencao else repr(valor)))
        return
    caminho = caminho_da_evidencia(valor)
    if existe_no_repo(caminho):
        return
    # Caminho relativo ao diretório da entrega também vale: o closeout escreve
    # `_archive/<id>-audit.json` tanto na forma completa quanto na relativa ao .ai/.
    alternativas = [caminho]
    if not caminho.startswith(".ai/"):
        alternativas.append(".ai/deliveries/" + caminho.lstrip("./"))
        alternativas.append(rel_dir + "/" + caminho.lstrip("./"))
    for alternativa in alternativas:
        if existe_no_repo(alternativa):
            return
    achado("retention-order", rel,
           "artifact_retention.transient_artifacts_removed = true e audit_record_path "
           "aponta para %r, que NÃO existe em disco (procurado em: %s): registro de "
           "auditoria inexistente com o transitório removido é a entrega sem rastro "
           "nenhum" % (caminho, ", ".join(alternativas)))


# -------------------------------- closeout: o arquivo morto, com varredura PRÓPRIA
def arquivos_de_auditoria():
    """Registros de auditoria sob .ai/deliveries/_archive/**.

    Varredura PRÓPRIA, e ela existe porque o arquivo morto está deliberadamente fora de
    `diretorios_de_entrega()` e de `estados_encontrados()`: a convenção do prefixo `_` diz
    que ele não é entrega, e vale nos dois lados, lint e instalador.

    Sem esta função as três regras do registro não alcançariam alvo nenhum e devolveriam
    zero achados sobre nada — que é a aparência de conformidade sem a verificação."""
    out = []
    for rel, nome in caminhar(ARQUIVO_MORTO_DIR):
        if nome.endswith(SUFIXO_AUDIT):
            out.append(rel)
    return out


def _ler_auditoria(rel):
    """(dados, ok). Forma que o leitor não compreende é ACHADO de schema, nunca ausência."""
    texto = ler_texto(rel)
    if texto is None:
        return None, False  # já acusado como file-encoding-utf8
    try:
        dados = json.loads(texto)
    except ValueError as exc:
        achado("audit-record-schema", rel,
               "registro de auditoria não é JSON válido: %s — entrada que o verificador "
               "não compreende é achado de erro, nunca ausência de achado" % exc)
        return None, False
    if not isinstance(dados, dict):
        achado("audit-record-schema", rel,
               "topo do registro de auditoria não é objeto, e sim %s"
               % NOMES_DE_TIPO.get(type(dados), type(dados).__name__))
        return None, False
    return dados, True


def regra_audit_record_schema(rel, dados):
    """O registro tem audit_schema_version, delivery_id, closed_at e o bloco metrics."""
    for campo in AUDIT_CAMPOS_OBRIGATORIOS:
        valor = dados.get(campo)
        if not isinstance(valor, str) or not valor.strip() or eh_placeholder(valor):
            achado("audit-record-schema", rel,
                   "registro de auditoria sem %r utilizável (%s): o arquivo morto existe "
                   "para ser auditável, e registro sem os campos que o identificam e o "
                   "datam não audita nada"
                   % (campo, "ausente" if campo not in dados else repr(valor)))
    _audit_niveis(rel, dados)
    if AUDIT_BLOCO_METRICAS not in dados:
        achado("audit-record-schema", rel,
               "registro de auditoria sem o bloco %r: registro sem métrica não é ignorado "
               "pelo relatório por acidente — ele é contado como registro que NÃO mede, e "
               "a ausência do bloco tem de ser visível" % AUDIT_BLOCO_METRICAS)
        return
    metricas = dados[AUDIT_BLOCO_METRICAS]
    if not isinstance(metricas, dict):
        achado("audit-record-schema", rel,
               "bloco %r veio como %s e as regras o percorrem como objeto: forma não "
               "compreendida é ERRO"
               % (AUDIT_BLOCO_METRICAS,
                  NOMES_DE_TIPO.get(type(metricas), type(metricas).__name__)))


def _nivel_de_auditoria(valor):
    return (not isinstance(valor, bool) and isinstance(valor, int)
            and valor in LEVEIS_VALIDOS)


def _audit_niveis(rel, dados):
    """Os campos de nível da versão 1.1: forma, motivo de cada reclassificação e a versão."""
    presentes = [c for c in AUDIT_CAMPOS_NIVEL + (AUDIT_RECLASSIFICACOES,) if c in dados]
    if not presentes:
        return
    if dados.get("audit_schema_version") == AUDIT_VERSAO_SEM_NIVEL:
        achado("audit-record-schema", rel,
               "registro com %s declara audit_schema_version %r: os campos de nível são da "
               "versão 1.1, e um leitor da 1.0 não os procura"
               % (", ".join(presentes), AUDIT_VERSAO_SEM_NIVEL))
    for campo in AUDIT_CAMPOS_NIVEL:
        if campo in dados and dados[campo] is not None \
                and not _nivel_de_auditoria(dados[campo]):
            achado("audit-record-schema", rel,
                   "%r é %r: nível é inteiro de 1 a 5, ou null sem fonte"
                   % (campo, dados[campo]))
    if AUDIT_RECLASSIFICACOES not in dados:
        return
    lista = dados[AUDIT_RECLASSIFICACOES]
    if not isinstance(lista, list):
        achado("audit-record-schema", rel,
               "%r veio como %s e é lista de reclassificações"
               % (AUDIT_RECLASSIFICACOES,
                  NOMES_DE_TIPO.get(type(lista), type(lista).__name__)))
        return
    for i, item in enumerate(lista):
        onde = "%s[%d]" % (AUDIT_RECLASSIFICACOES, i)
        if not isinstance(item, dict):
            achado("audit-record-schema", rel, "%s não é objeto" % onde)
            continue
        de, para = item.get("from"), item.get("to")
        if not (_nivel_de_auditoria(de) and _nivel_de_auditoria(para)) or de == para:
            achado("audit-record-schema", rel,
                   "%s tem from %r e to %r: reclassificação é de um nível de 1 a 5 para "
                   "outro" % (onde, de, para))
        motivo = item.get("reason")
        if not isinstance(motivo, str) or not motivo.strip() or eh_placeholder(motivo):
            achado("audit-record-schema", rel,
                   "%s sem 'reason' utilizável: reclassificação sem motivo é o número que "
                   "nenhum ajuste da régua consegue ler" % onde)
    finais = [it.get("to") for it in lista if isinstance(it, dict)]
    final = dados.get("level_final")
    if finais and _nivel_de_auditoria(final) and finais[-1] != final:
        achado("audit-record-schema", rel,
               "a última reclassificação termina em %r e level_final é %r: os dois contam a "
               "mesma história" % (finais[-1], final))


def _chaves_recursivas(no, prefixo=""):
    """Pares (caminho, chave) de todas as chaves de um objeto JSON, em qualquer
    profundidade. Lista e escalar não contribuem chave."""
    out = []
    if isinstance(no, dict):
        for chave in no:
            caminho = prefixo + "." + str(chave) if prefixo else str(chave)
            out.append((caminho, str(chave)))
            out.extend(_chaves_recursivas(no[chave], caminho))
    elif isinstance(no, list):
        for i, item in enumerate(no):
            out.extend(_chaves_recursivas(item, "%s[%d]" % (prefixo, i)))
    return out


def regra_audit_no_person(rel, dados):
    """Nenhum identificador de pessoa dentro do bloco `metrics`.

    Autor, revisor e aprovador existem no closeout e no checkpoint, que são documentos de
    ENTREGA. A métrica é de PROCESSO, e um recorte por pessoa num time pequeno é
    reidentificável mesmo "anonimizado". Ver DEC-008 no repositório do framework."""
    metricas = dados.get(AUDIT_BLOCO_METRICAS)
    if not isinstance(metricas, dict):
        return
    for caminho, chave in _chaves_recursivas(metricas):
        normalizada = _sem_acento_minusculo(chave)
        for token in METRICS_TOKENS_DE_PESSOA:
            if token in normalizada:
                achado("audit-no-person", rel,
                       "bloco metrics traz a chave %r (em metrics.%s), que é identificador "
                       "de pessoa: métrica mede ENTREGA, nunca pessoa. Autor, revisor e "
                       "aprovador moram no closeout e no checkpoint"
                       % (chave, caminho))
                break


def _valor_medido(valor):
    """True quando o campo de métrica carrega MEDIÇÃO, e portanto exige fonte.

    `null` é valor válido e significa "sem fonte": não exige fonte, porque não houve
    medição a creditar. Objeto vazio é a mesma coisa — `tokens_by_model: {}` é "não medi".
    Booleano CONTA: `ci_green_first_try: false` é medição, e medição sem fonte é achado."""
    if valor is None:
        return False
    if isinstance(valor, bool):
        return True
    if isinstance(valor, (int, float)):
        return True
    if isinstance(valor, dict):
        return bool(valor)
    if isinstance(valor, list):
        return bool(valor)
    if isinstance(valor, str):
        return bool(valor.strip())
    return True


def regra_metrics_source_required(rel, dados):
    """Todo número PREENCHIDO em `metrics` tem entrada correspondente em `sources`.

    `null` é legítimo e NÃO exige fonte. Número preenchido exige: é a mesma construção de
    `usage_log` no estado da entrega — o que distingue um número reportado de um número
    inventado é o campo que diz quem o reportou.

    O casamento é por PREFIXO com fronteira de `_`, e com piso de tamanho: `{"prs": …}`
    cobre `prs_total`, `{"tokens": …}` cobre `tokens_by_model`, e `{"l": …}` não cobre
    nada. Sem o piso a regra passaria a ser satisfeita por uma letra."""
    metricas = dados.get(AUDIT_BLOCO_METRICAS)
    if not isinstance(metricas, dict):
        return
    fontes_bruto = metricas.get(AUDIT_CHAVE_FONTES)
    fontes = {}
    if isinstance(fontes_bruto, dict):
        for chave in fontes_bruto:
            valor = fontes_bruto[chave]
            if isinstance(chave, str) and len(chave) >= FONTE_PREFIXO_MINIMO \
                    and isinstance(valor, str) and valor.strip():
                fontes[chave] = valor

    def coberto(campo):
        for chave in fontes:
            if campo == chave:
                return True
            if campo.startswith(chave) and campo[len(chave):len(chave) + 1] == "_":
                return True
        return False

    for campo in sorted(metricas):
        if campo == AUDIT_CHAVE_FONTES:
            continue
        if not _valor_medido(metricas[campo]):
            continue
        if coberto(campo):
            continue
        achado("metrics-source-required", rel,
               "metrics.%s está PREENCHIDO (%r) e nenhuma entrada de metrics.sources o "
               "cobre (fontes declaradas: %s): número sem fonte é achado, não métrica. "
               "Campo que o coletor não conseguiu medir sai null, que é valor válido e "
               "significa \"sem fonte\""
               % (campo, metricas[campo],
                  ", ".join(sorted(fontes)) or "nenhuma"))


def avaliar_arquivo_morto():
    """As três regras do registro de auditoria, sob leitor único por arquivo."""
    for rel in arquivos_de_auditoria():
        dados, ok = _ler_auditoria(rel)
        if not ok:
            continue
        regra_audit_record_schema(rel, dados)
        regra_audit_no_person(rel, dados)
        regra_metrics_source_required(rel, dados)


# --------------------------- closeout: os dois blocos em disco, e o anti-ruído deles
def _chave_normalizada(valor):
    """Chave de item de lista, sem acento, sem crase e sem ênfase, em minúsculas."""
    return _sem_acento_minusculo(sem_enfase(valor).replace("`", "")).strip()


def regra_closeout_durable_knowledge(rel, secs):
    """O closeout tem a seção de conhecimento durável PREENCHIDA — e `nenhum` vale.

    `nenhum` é a resposta mais comum do artefato e é legítima. Exigir conteúdo aqui
    empurraria o agente a fabricar aprendizado, que é precisamente o ruído que o
    anti-cerimônia desta fase existe para conter. O que a regra cobra é a seção EXISTIR com
    os três itens RESPONDIDOS: o que sai do rastro da execução e entra no repositório é a
    única coisa do closeout que sobrevive à retenção, e deixá-la em branco é fechar a
    entrega sem dizer o que ficou."""
    s = secao_por_titulo(secs, CLOSEOUT_SECAO_DURAVEL, CLOSEOUT_SECAO_DURAVEL_SEM_ACENTO)
    if s is None:
        achado("closeout-durable-knowledge", rel,
               "closeout sem a seção %r: ela é OBRIGATÓRIA e `nenhum` é resposta válida. "
               "Seção ausente não é 'não houve aprendizado' — é o fechamento sem dizer o "
               "que entra no repositório" % CLOSEOUT_SECAO_DURAVEL)
        return
    respostas = {}
    for n, valor in itens_lista(s["corpo"]):
        if ":" not in valor:
            continue
        chave, resto = valor.split(":", 1)
        normalizada = _chave_normalizada(chave)
        for prefixo in CLOSEOUT_DURAVEL_CHAVES:
            if normalizada.startswith(prefixo):
                respostas.setdefault(prefixo, []).append((n, resto.strip()))
                break
    for prefixo in CLOSEOUT_DURAVEL_CHAVES:
        itens = respostas.get(prefixo)
        if not itens:
            achado("closeout-durable-knowledge", rel,
                   "seção de conhecimento durável sem o item que começa por %r: os três "
                   "itens — decisões registradas, padrões adicionados a .ai/context/ e "
                   "regras adicionadas ao AGENTS.md — são respondidos, e `nenhum` é "
                   "resposta válida em cada um" % prefixo)
            continue
        for n, resposta in itens:
            if eh_placeholder(resposta):
                achado("closeout-durable-knowledge", rel,
                       "linha %d: item %r da seção de conhecimento durável com o "
                       "placeholder do template (%r): placeholder tem a aparência do campo "
                       "cheio e não responde nada. `nenhum` é resposta válida"
                       % (n, prefixo, resposta))


def regra_learning_debt_proposal(rel, secs):
    """Débito proposto no learning update exige alternativa UTILIZÁVEL.

    Duas formas, e só duas: caminho de arquivo que EXISTE com o padrão a seguir no lugar,
    ou a declaração literal de checkpoint obrigatório. É a mesma exigência de
    `context-debt-alternative` sobre .ai/context/, e pela mesma razão: débito com
    alternativa apontando para lugar nenhum libera, na prática, a replicação do padrão que
    acabou de ser marcado como débito.

    A diferença é que aqui o débito é PROPOSTA, e proposta não confirmada não entra como
    débito — entra como `established`. O que a regra impede é a proposta nascer já
    decorativa."""
    s = secao_por_titulo(secs, LEARNING_SECAO_DEBITO, LEARNING_SECAO_DEBITO_SEM_ACENTO)
    if s is None:
        return  # seção OPCIONAL: ausência é a deleção que o template manda fazer
    linhas = linhas_de_tabela(s["corpo"])
    if not linhas:
        achado("learning-debt-proposal", rel,
               "seção %r presente e SEM nenhuma linha de tabela: seção opcional não "
               "aplicável é DELETADA, nunca mantida vazia — seção vazia com rótulo ensina "
               "que o artefato tem conteúdo onde não tem" % LEARNING_SECAO_DEBITO)
        return
    for n, celulas in linhas:
        if len(celulas) < 3:
            achado("learning-debt-proposal", rel,
                   "linha %d da tabela de débito proposto tem %d coluna(s) e a tabela "
                   "declara três — padrão, evidência e alternativa: forma não compreendida "
                   "é ERRO" % (n, len(celulas)))
            continue
        padrao, _evidencia, alternativa = celulas[0], celulas[1], celulas[2]
        if eh_placeholder(padrao) and eh_placeholder(alternativa):
            continue  # linha de placeholder do template, não débito proposto
        if _normaliza_citacao(alternativa) \
                == _normaliza_citacao(ALTERNATIVA_CHECKPOINT):
            continue
        caminho = caminho_da_evidencia(alternativa)
        if existe_no_repo(caminho):
            continue
        achado("learning-debt-proposal", rel,
               "linha %d: débito proposto %r com alternativa %r, que não é caminho "
               "existente em disco nem a declaração literal %r. Débito cuja alternativa "
               "aponta para lugar nenhum libera a replicação do padrão que ele marcou "
               "como débito" % (n, desmarcar(padrao), desmarcar(alternativa),
                                ALTERNATIVA_CHECKPOINT))


# ------------------- Level 4 e 5: as regras que cruzam o estado com o DISCO
def regra_rollback_validated_evidence(rel, dados, rel_dir):
    """rollback_validated = true exige a seção de validação do rollback-plan PREENCHIDA.

    Os quatro campos — como foi exercitado, quando, resultado e quem executou — e nenhum
    deles em placeholder. Rollback não exercitado é INTENÇÃO, e seção presente com os <…>
    do template é a forma de preenchimento que tem a aparência do campo cheio."""
    if not _verdadeiro_estrito(dados.get("rollback_validated")):
        return
    caminho = artefato_em_disco(rel_dir, SAFETY_NOME)
    if caminho is None:
        achado("rollback-validated-evidence", rel,
               "estado declara rollback_validated = true e a entrega NÃO tem %s em disco: "
               "rollback validado sem plano de rollback é validação de nada" % SAFETY_NOME)
        return
    nome_em_disco = SAFETY_NOME
    secs = _secoes_de(caminho)
    if secs is None:
        return  # ilegível já é achado de file-encoding-utf8
    s = secao_por_titulo(secs, "validação do rollback", "validacao do rollback")
    if s is None:
        achado("rollback-validated-evidence", rel,
               "estado declara rollback_validated = true e %s NÃO tem a seção "
               "'Validação do rollback': a seção preenchida é a CONDIÇÃO do campo, e "
               "marcar sem exercitar é fabricação" % nome_em_disco)
        return
    for chaves in ROLLBACK_VALIDACAO_CAMPOS:
        itens = campo_de_item(s["corpo"], *chaves)
        if not itens:
            achado("rollback-validated-evidence", rel,
                   "estado declara rollback_validated = true e a seção 'Validação do "
                   "rollback' de %s (linha %d) não tem a linha %r: os QUATRO campos são "
                   "exigidos — como foi exercitado, quando, resultado e quem executou"
                   % (nome_em_disco, s["linha"], chaves[0]))
            continue
        for n, valor in itens:
            if eh_placeholder(valor):
                achado("rollback-validated-evidence", rel,
                       "%s linha %d: %r da validação do rollback ainda é o placeholder do "
                       "template (%s) e o estado declara rollback_validated = true — "
                       "placeholder deixado no campo é o mesmo que campo ausente, com a "
                       "aparência de preenchido"
                       % (nome_em_disco, n, chaves[0], valor or "(vazio)"))


RE_MARCADOR_DE_LISTA = re.compile(r"^(?:[-*+]\s+(?:\[[ xX]\]\s*)?|\d+[.)]\s+)")


def _secao_preenchida(s):
    """True quando a seção tem PELO MENOS UMA linha de conteúdo fora do placeholder.

    Conta como conteúdo: linha de dado de tabela com alguma célula fora de placeholder
    (o cabeçalho e o separador NÃO contam — o template já os traz); linha de bloco de
    código fora de placeholder; item de lista ou linha de prosa cujo valor não é
    placeholder. Em `- chave: valor`, o que se avalia é o VALOR: `- Mecanismo: <...>` é a
    linha do template intocada. A citação (`>`) já saiu do corpo em `secoes()`.

    LIMITE DECLARADO: presença e preenchimento, nunca qualidade. Texto vazio de sentido
    passa, como em toda regra de seção do motor."""
    for _n, celulas in linhas_de_tabela(s["corpo"]):
        if any(not eh_placeholder(c) for c in celulas):
            return True
    dentro = False
    for _n, linha in s["corpo"]:
        t = linha.strip()
        if t.startswith("```"):
            dentro = not dentro
            continue
        if not t or t.startswith("|") or t.startswith("#"):
            continue
        if dentro:
            if not eh_placeholder(t):
                return True
            continue
        valor = RE_MARCADOR_DE_LISTA.sub("", t, count=1).strip()
        if ":" in valor:
            _chave, resto = valor.split(":", 1)
            resto = resto.strip()
            if not resto:
                continue  # "- Passos:" abre lista; o conteúdo está nas linhas seguintes
            valor = resto
        if not eh_placeholder(valor):
            return True
    return False


def _achados_de_secao_por_campo(regra, rel, dados, rel_dir, nome, tabela, nivel):
    """Um achado POR SEÇÃO faltante ou vazia, para cada booleano `true` da tabela."""
    planning = _planning_de(dados)
    declarados = [(campo, titulos) for campo, titulos in tabela
                  if _verdadeiro_estrito(planning.get(campo))]
    if not declarados:
        return
    caminho = artefato_em_disco(rel_dir, nome)
    secs = None
    if caminho is not None:
        secs = _secoes_de(caminho)
        if secs is None:
            return  # ilegível já é achado de file-encoding-utf8
    for campo, lista in declarados:
        for titulos in lista:
            if secs is None:
                achado(regra, rel,
                       "entrega Level %s com status %r declara planning.%s = true e a "
                       "entrega NÃO tem %s em disco: falta a seção %r — o booleano declara "
                       "feito um bloco que não existe, e isso é fabricação"
                       % (nivel, dados.get("status"), campo, nome, titulos[0]))
                continue
            s = secao_por_titulo(secs, *titulos)
            if s is None:
                achado(regra, rel,
                       "entrega Level %s com status %r declara planning.%s = true e %s "
                       "NÃO tem a seção %r: o booleano declara feito um bloco cuja seção "
                       "não existe em disco, e isso é fabricação"
                       % (nivel, dados.get("status"), campo, nome, titulos[0]))
                continue
            if not _secao_preenchida(s):
                achado(regra, rel,
                       "entrega Level %s com status %r declara planning.%s = true e a "
                       "seção %r de %s (linha %d) está VAZIA ou só com o placeholder do "
                       "template: seção presente e não preenchida não é o bloco feito"
                       % (nivel, dados.get("status"), campo, s["titulo"], nome,
                          s["linha"]))


def regra_planning_flag_has_section(rel, dados, rel_dir):
    """Level 4+ pós-PLANNING ou na sala de espera do gate (DEC-016, D-3): cada booleano de
    planejamento `true` exige as seções do bloco que ele declara, presentes e preenchidas
    no `planning.md` (DEC-015, item 1).

    `l4-planning-artifacts` cobra o BOOLEANO; esta regra cobra a SEÇÃO que o booleano
    declara. As duas juntas fecham o caso que a `level-policy` chama de fabricação: o
    booleano em `true` com o bloco ausente do disco. Booleano em `false` não é assunto
    desta regra — já é achado da outra."""
    nivel = _nivel_inteiro(dados)
    if nivel is None or nivel < NIVEL_L4:
        return
    if not _em_gate_ou_pos_planning(dados):
        return
    _achados_de_secao_por_campo("planning-flag-has-section", rel, dados, rel_dir,
                                PLANNING_NOME, PLANNING_SECOES_POR_CAMPO, nivel)


def regra_safety_flag_has_section(rel, dados, rel_dir):
    """Pós-PLANNING e sala de espera do gate (DEC-016, D-3): `risk_review_done: true` exige
    o bloco de risco de `safety.md` (as seis seções de SAFETY_SECOES_RISCO mais
    `Veredito`), e `rollback_plan_done: true` exige as três seções do PLANO de rollback
    (DEC-015, item 2; a validação saiu com a DEC-016, D-2).

    O GATILHO É O BOOLEANO, em qualquer nível: o booleano `true` é a afirmação, e a
    afirmação se ancora na seção onde quer que apareça. `l5-risk-review` e
    `l4-rollback-when-operational` dizem QUANDO o booleano é exigido; esta regra diz o
    que o booleano em `true` tem de ter atrás dele."""
    if not _em_gate_ou_pos_planning(dados):
        return
    nivel = _nivel_inteiro(dados)
    _achados_de_secao_por_campo("safety-flag-has-section", rel, dados, rel_dir,
                                SAFETY_NOME, SAFETY_SECOES_POR_CAMPO,
                                nivel if nivel is not None else "?")


def regra_breaking_consumers_evidence(rel, dados, rel_dir):
    """Task com contains_breaking_change = true exige a busca de consumidores EXECUTADA.

    Declarar que a mudança quebra alguém é afirmação forte, e o que a sustenta é a tabela
    de consumers do contract-check MAIS o comando que a produziu. O caso mais perigoso é a
    mudança de SEMÂNTICA sem mudança de assinatura: não quebra compilação e quebra
    comportamento, e por isso ninguém a encontra sem buscar.

    DELIMITAÇÃO com contract-consumers-evidence: aquela avalia o artefato QUANDO ele
    existe; esta é disparada pelo ESTADO e exige que ele exista. Gatilhos diferentes,
    achados diferentes — e o limite está declarado em rules.yaml."""
    tasks = dados.get("tasks")
    if not isinstance(tasks, dict):
        return  # forma já é achado
    quebram = [tid for tid in sorted(tasks)
               if isinstance(tasks[tid], dict)
               and _verdadeiro_estrito(tasks[tid].get("contains_breaking_change"))]
    if not quebram:
        return
    caminho = artefato_em_disco(rel_dir, PLANNING_NOME)
    if caminho is None:
        achado("breaking-consumers-evidence", rel,
               "task(s) %s declaram contains_breaking_change = true e a entrega NÃO tem "
               "%s em disco: breaking change sem a lista de quem consome é a afirmação "
               "mais forte do artefato sustentada por nada"
               % (", ".join(quebram), PLANNING_NOME))
        return
    nome_em_disco = PLANNING_NOME
    secs = _secoes_de(caminho)
    if secs is None:
        return  # ilegível já é achado de file-encoding-utf8
    s = secao_por_titulo(secs, "consumers encontrados")
    if s is None:
        achado("breaking-consumers-evidence", rel,
               "task(s) %s declaram contains_breaking_change = true e %s não tem a seção "
               "'Consumers encontrados': a tabela preenchida É a evidência"
               % (", ".join(quebram), nome_em_disco))
        return
    tem_comando = False
    for bloco in blocos_de_codigo(s["corpo"]):
        if bloco is None:
            continue
        for _n, linha in bloco:
            tx = linha.strip()
            if not tx or tx.startswith("#") or eh_placeholder(tx):
                continue
            tem_comando = True
    if not tem_comando:
        achado("breaking-consumers-evidence", rel,
               "task(s) %s declaram contains_breaking_change = true e a seção 'Consumers "
               "encontrados' de %s (linha %d) não traz COMANDO DE BUSCA executado: lista "
               "de consumidores escrita de memória não afirma nada verificável, e "
               "placeholder não é busca executada"
               % (", ".join(quebram), nome_em_disco, s["linha"]))
    # `nenhum` CONTA como linha de dado: é o resultado "busquei e não achei", e recusá-lo
    # empurraria o artefato a inventar consumidor. O que não conta é o placeholder do
    # template, que tem a aparência da linha cheia.
    linhas_de_dado = sum(
        1 for _n, celulas in linhas_de_tabela(s["corpo"])
        if celulas and not eh_placeholder(celulas[0]))
    if linhas_de_dado == 0:
        achado("breaking-consumers-evidence", rel,
               "task(s) %s declaram contains_breaking_change = true e a tabela de "
               "consumers de %s (linha %d) está VAZIA ou só com o placeholder do "
               "template: tabela vazia não é 'nenhum consumidor', é seção não preenchida"
               % (", ".join(quebram), nome_em_disco, s["linha"]))


# ------------------- Level 4 e 5: as regras sobre os artefatos novos em disco
def _tem_bloco_de_risco(secs):
    """True quando QUALQUER seção do bloco de revisão de risco está presente.

    Fail-closed na direção que importa: basta UMA das seis para o bloco contar como
    presente, e aí o veredito é exigido. Apagar cinco seções e deixar uma não é a via de
    escapar do veredito — e apagar as seis é a deleção legítima, salvo quando o estado
    declara `planning.risk_review_done = true`: aí é achado de `safety-flag-has-section`."""
    return any(secao_por_titulo(secs, *titulos) is not None
               for titulos in SAFETY_SECOES_RISCO)


def regra_risk_review_verdict(rel, secs, status_entrega):
    """O veredito da revisão de risco pertence ao enum, e `não pode seguir` BLOQUEIA.

    Veredito não é recomendação: `não pode seguir` com a entrega além de PLANNING é a
    entrega tendo seguido. A comparação é por IGUALDADE da linha normalizada, nunca por
    token inteiro — "pode seguir" é prefixo de "pode seguir com as ações listadas"."""
    s = secao_por_titulo(secs, "veredito")
    if s is None:
        if not _tem_bloco_de_risco(secs):
            # `safety.md` consolida DOIS blocos independentes, e uma entrega Level 4
            # operacional sem risco de segurança tem o arquivo só com o de rollback.
            # Acusar aqui seria acusar a deleção que o template manda fazer. A ausência do
            # bloco de risco com `planning.risk_review_done = true` no estado é achado de
            # `safety-flag-has-section` — cada uma das duas cobra o que pode ver.
            return
        achado("risk-review-verdict", rel,
               "seção obrigatória ausente da revisão de risco: 'Veredito' — revisão de "
               "risco sem veredito é leitura de superfície de ataque")
        return
    uteis = _linhas_uteis(s)
    if not uteis:
        achado("risk-review-verdict", rel,
               "seção 'Veredito' (linha %d) da revisão de risco está VAZIA: um valor do "
               "vocabulário do template, e só um" % s["linha"])
        return
    if len(uteis) > 1:
        achado("risk-review-verdict", rel,
               "seção 'Veredito' (linha %d) tem %d linhas de conteúdo: o veredito é UMA "
               "linha com UM valor — texto ao redor é onde o veredito duplo se esconde"
               % (s["linha"], len(uteis)))
        return
    n, linha = uteis[0]
    if eh_placeholder(linha):
        achado("risk-review-verdict", rel,
               "linha %d: veredito da revisão de risco deixado em placeholder (%s): o "
               "artefato tem a forma do template e nenhum veredito dentro" % (n, linha))
        return
    normal = _normaliza_citacao(sem_enfase(linha))
    casados = [v for v in RISK_VERDICT_ENUM if _normaliza_citacao(v) == normal]
    if not casados:
        presentes = [v for v in RISK_VERDICT_ENUM if _normaliza_citacao(v) in normal]
        if len(presentes) > 1:
            achado("risk-review-verdict", rel,
                   "linha %d: veredito com %d valores na mesma linha (%s): UM único "
                   "valor. Dois vereditos na linha é reprovação — quem lê não sabe qual "
                   "deles bloqueia" % (n, len(presentes), " / ".join(presentes)))
            return
        achado("risk-review-verdict", rel,
               "linha %d: veredito %r fora do vocabulário do template (%s)"
               % (n, desmarcar(linha), " | ".join(RISK_VERDICT_ENUM)))
        return
    if casados[0] != RISK_VERDICT_BLOQUEANTE:
        return
    if not (isinstance(status_entrega, str)
            and status_entrega in STATUS_POS_PLANNING):
        return
    achado("risk-review-verdict", rel,
           "linha %d: a revisão de risco veredita %r e a entrega está em %r, que é "
           "pós-PLANNING: o veredito BLOQUEIA, não recomenda — entrega que seguiu com "
           "ele seguiu contra o único artefato que olhou autorização, dado sensível e "
           "reversibilidade antes do código"
           % (n, RISK_VERDICT_BLOQUEANTE, status_entrega))


def regra_delivery_map_parallel_disjoint(rel, secs, arquivos_por_task):
    """Grupo de tasks paralelas do mapa tem arquivos permitidos DISJUNTOS nas fatias.

    O mapa declara o grupo; a tabela de fatias declara a fronteira. A disjunção é conferida
    na FATIA, nunca na coluna que o próprio mapa preenche — "sim" escrito na coluna é a
    declaração do avaliado sobre a própria divisão.

    LIMITE DECLARADO: task do grupo SEM linha de fatia não tem fronteira conhecida e sai da
    comparação. A existência da linha é de slice-row-exists."""
    s = secao_por_titulo(secs, "tasks paralelas")
    if s is None:
        return  # a seção é (OPCIONAL) e, não aplicável, é DELETADA
    for n, celulas in linhas_de_tabela(s["corpo"]):
        if len(celulas) < 2:
            continue
        grupo = sem_enfase(celulas[0]) or "(sem nome)"
        ids = sorted(set(m.group(0) for m in RE_TASK_ID.finditer(desmarcar(celulas[1]))))
        if eh_placeholder(celulas[1]) or len(ids) < 2:
            continue
        conferido = sem_enfase(celulas[2]) if len(celulas) > 2 else ""
        if _normaliza_citacao(conferido) in ("nao", "no", "false"):
            achado("delivery-map-parallel-disjoint", rel,
                   "linha %d: grupo paralelo %r (%s) declara a disjunção de arquivos como "
                   "NÃO conferida: grupo paralelo sem disjunção é conflito de merge "
                   "agendado no artefato de governança, que é o lugar mais caro e menos "
                   "informativo" % (n, grupo, ", ".join(ids)))
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if a not in arquivos_por_task or b not in arquivos_por_task:
                    continue
                comuns = sorted(arquivos_por_task[a] & arquivos_por_task[b])
                if not comuns:
                    continue
                achado("delivery-map-parallel-disjoint", rel,
                       "linha %d: o grupo paralelo %r declara %s e %s juntas, e as "
                       "fatias delas declaram o MESMO arquivo permitido: %s — o mapa diz "
                       "paralelo e a fronteira diz sequencial"
                       % (n, grupo, a, b, ", ".join(comuns)))


def regra_cross_delivery_conflict(arquivos_por_entrega):
    """Arquivo permitido declarado em tasks de DUAS entregas abertas é achado em AMBAS.

    O achado sai nas duas de propósito: quem lê o estado de uma entrega precisa saber que
    outra disputa o mesmo arquivo, e um achado só numa delas é metade da informação na
    metade que ninguém está lendo.

    Entrega `closed`/`frozen` e diretório com prefixo `_` ficam FORA: entrega parada não
    disputa arquivo com ninguém. O que tem regra é o FATO (o arquivo em duas fatias), nunca
    a declaração — uma regra que lesse `cross_delivery_dependencies.conflicts_with`
    cobraria do avaliado a declaração do próprio conflito."""
    donos = {}
    for rel_dir in sorted(arquivos_por_entrega):
        for tid in sorted(arquivos_por_entrega[rel_dir]):
            for caminho in sorted(arquivos_por_entrega[rel_dir][tid]):
                donos.setdefault(caminho, []).append((rel_dir, tid))
    for caminho in sorted(donos):
        entregas = sorted(set(d for d, _t in donos[caminho]))
        if len(entregas) < 2:
            continue
        for rel_dir in entregas:
            minhas = sorted(t for d, t in donos[caminho] if d == rel_dir)
            outras = ", ".join(
                "%s (%s)" % (d, ", ".join(sorted(t for dd, t in donos[caminho]
                                                 if dd == d)))
                for d in entregas if d != rel_dir)
            achado("cross-delivery-conflict", rel_dir,
                   "o arquivo permitido %r está declarado em %s desta entrega e também "
                   "em %s: duas entregas ABERTAS disputando o mesmo arquivo é conflito de "
                   "merge agendado entre entregas, e nenhuma das duas o vê olhando só o "
                   "próprio estado" % (caminho, ", ".join(minhas), outras))


def regra_task_requirements_link(rel_fatias, linhas, nivel, spec_reqs, spec_existe):
    """Em Level 3+, toda linha de `## Fatias` tem na coluna REQ pelo menos um REQ da spec.

    A coluna é o único lugar do vínculo: `tasks.*.requirements` saiu do estado (DEC-012,
    parte 4), porque repetia a célula e as duas cópias podiam discordar em silêncio."""
    if nivel is None or nivel < NIVEL_PLANEJAMENTO or rel_fatias is None:
        return
    for tid in sorted(linhas):
        n, celulas = linhas[tid]
        valor = _celula(celulas, COL_REQ) or ""
        reqs = RE_REQ_ID.findall(desmarcar(valor))
        if not reqs:
            achado("task-requirements-link", rel_fatias,
                   "linha %d: %s sem REQ na coluna 'REQ' (%r) em Level %d: task sem "
                   "requisito é task que ninguém pediu, e célula vazia é valor presente, "
                   "não ausência" % (n, tid, valor, nivel))
            continue
        if not spec_existe:
            achado("task-requirements-link", rel_fatias,
                   "linha %d: %s aponta requisito (%s) e a entrega NÃO tem %s em disco: "
                   "requisito sem spec é id sem dono"
                   % (n, tid, ", ".join(reqs), PLANNING_NOME))
            continue
        for req in reqs:
            if req in spec_reqs:
                continue
            achado("task-requirements-link", rel_fatias,
                   "linha %d: %s aponta o requisito %r, que NÃO está declarado em %s"
                   % (n, tid, req, PLANNING_NOME))


def regra_slice_row_exists(rel, dados, fatias, rel_fatias):
    """Task declarada pronta (status ready ou além) tem linha na tabela de fatias.

    LIMITE DECLARADO: só morde em Level >= 2. Level 1 não gera artefato durável nenhum
    (.ai/agent/level-policy.md), e exigir a linha ali contradiria o princípio
    anti-cerimônia que o framework inteiro existe para preservar."""
    nivel = dados.get("level")
    if isinstance(nivel, bool) or not isinstance(nivel, int) or nivel < NIVEL_CARD:
        return
    tasks = dados.get("tasks")
    if not isinstance(tasks, dict):
        return
    onde = os.path.basename(rel_fatias) if rel_fatias else "%s (ou %s, no Level 2)" % (
        PLANNING_NOME, INTAKE_NOME)
    for tid in sorted(tasks):
        task = tasks[tid]
        if not isinstance(task, dict) or task.get("status") not in TASK_STATUS_PRONTA:
            continue
        if tid in fatias:
            continue
        achado("slice-row-exists", rel,
               "task %s com status %r e SEM linha na tabela '## Fatias' de %s: task "
               "declarada pronta sem a linha que declara a fronteira é prontidão sem "
               "fronteira" % (tid, task.get("status"), onde))


def regra_tasks_parallel_disjoint(rel_dir, cards_arquivos, dependencias):
    """Tasks paralelas têm arquivos permitidos disjuntos.

    Paralelas = nenhuma aparece na dependência da outra, direta ou transitivamente.
    Interseção entre paralelas é conflito de merge agendado no lugar mais caro."""
    ids = sorted(cards_arquivos)
    if len(ids) < 2:
        return

    alcanca = {}
    for tid in ids:
        vistos, pilha = set(), list(dependencias.get(tid, ()))
        while pilha:
            atual = pilha.pop()
            if atual in vistos:
                continue
            vistos.add(atual)
            pilha.extend(dependencias.get(atual, ()))
        alcanca[tid] = vistos

    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if b in alcanca.get(a, ()) or a in alcanca.get(b, ()):
                continue
            comuns = sorted(cards_arquivos[a] & cards_arquivos[b])
            if not comuns:
                continue
            achado("tasks-parallel-disjoint", rel_dir,
                   "tasks paralelas %s e %s declaram o mesmo arquivo permitido: %s — "
                   "tasks sem dependência entre si precisam de arquivos DISJUNTOS, ou a "
                   "dependência tem de ser declarada na coluna 'Depende de'"
                   % (a, b, ", ".join(comuns)))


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
    canonico = regra_state_canonical_location(rel, ext)
    dados, _dup = ler_estado(rel)
    if dados is None:
        return
    if canonico:
        # O estado canônico da entrega fica disponível para as regras de PLANEJAMENTO, que
        # cruzam o estado com artefatos em disco (planning.md, intake.md). A leitura
        # continua ÚNICA: nenhuma regra reabre o arquivo por conta própria.
        CONTEXTO_ENTREGA.setdefault("/".join(rel.split("/")[:3]), {})["estado"] = dados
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
    # A família do checkpoint humano lê SÓ o estado — nenhuma delas cruza com o disco — e
    # por isso roda aqui, sob o mesmo leitor único e na mesma ordem: o enum ANTES das
    # regras que comparam status, para que trocar a caixa de uma letra não desligue as
    # regras de evidência em silêncio.
    regra_checkpoint_status_enum(rel, dados)
    regra_checkpoint_required_approved(rel, dados)
    regra_checkpoint_waiver_coherent(rel, dados)
    regra_checkpoint_decision_quote(rel, dados)
    regra_checkpoint_quote_paraphrase(rel, dados)
    regra_checkpoint_decision_ref(rel, dados)
    regra_waiting_room_transition(rel, dados)
    regra_gate1_written_by_checkpoint(rel, dados)
    # A família do PR segue a MESMA ordem e pelo mesmo motivo: o enum de status ANTES das
    # regras que o comparam, e a referência de PR antes das que percorrem prs{} — para que
    # omitir o bloco não deixe as demais passando caladas.
    regra_pr_status_enum(rel, dados)
    regra_state_pr_reference(rel, dados)
    regra_ai_review_mode_required(rel, dados)
    regra_ai_review_independence_evidence(rel, dados)
    regra_ai_review_self_reviewed_warning(rel, dados)
    regra_baseline_before_first_task(rel, dados)
    regra_regression_against_baseline(rel, dados)
    # A família do Level 4/5 segue a MESMA ordem e pelo mesmo motivo: o nível e o status
    # já foram validados acima, e as sete regras abaixo são CONJUNTIVAS — nenhuma delas
    # dispensa a outra, e o achado de cada uma nomeia o campo que falta.
    regra_l4_planning_artifacts(rel, dados)
    regra_l4_rollback_when_operational(rel, dados)
    regra_l5_risk_review(rel, dados)
    regra_l5_approval_anchored(rel, dados)
    regra_spec_lens_before_gate1(rel, dados)
    regra_escalation_operational(rel, dados)
    regra_task_issue_multidev(rel, dados)
    # A família do CLOSEOUT que lê SÓ o estado, na mesma ordem e pelo mesmo motivo: a forma
    # de follow_ups{} já foi validada por regra_state_form acima, e o enum de final_status
    # por regra_state_final_status_enum — para que um valor fora do enum não vire a via que
    # dispensa o gate do fechamento em silêncio.
    regra_state_closed_followup(rel, dados)
    regra_followup_tracked_ref(rel, dados)

    # A isenção é registrada DEPOIS das regras acima e vale SÓ para classe `progressao`.
    final = dados.get("final_status")
    if isinstance(final, str) and final in FINAL_STATUS_ENUM:
        partes = rel.split("/")
        if len(partes) >= 3:
            ENTREGAS_ISENTAS.add("/".join(partes[:3]))


# ------------------------------------------------------------------------- orquestração
def avaliar_markdown_de_entrega(rel, ctx):
    texto = ler_texto(rel)
    if texto is None:
        return
    secs = secoes(texto)
    nome = os.path.basename(rel)
    regra_template_no_na(rel, texto)
    regra_id_format(rel, texto)
    if nome in (PLANNING_NOME, INTAKE_NOME):
        # A verificação de cada task é uma seção `## Verificação — TASK-NNN`, no MESMO
        # arquivo da tabela de fatias: planning.md a partir do Level 3, intake.md no Level 2.
        # Não no review-record: ele só se completa em PREPARING_PR, e a verificação é
        # escrita antes, task a task.
        for rotulo, subs in secoes_de_verificacao(secs):
            regra_report_baseline(rel, subs, rotulo)
            regra_report_diff(rel, subs, rotulo)
    if nome == PLANNING_NOME:
        regra_spec_req_ids(rel, secs)
        regra_spec_ears_format(rel, secs)
        regra_spec_acceptance_testable(rel, secs)
        regra_spec_line_budget(rel, secs, ctx.get("level"))
        regra_spec_never_mechanism(rel, secs)
        regra_spec_external_verified(rel, secs)
        regra_spec_external_assumed(rel, secs, ctx.get("status"))
        regra_spec_traceability(rel, secs, ctx.get("tasks_conhecidas", frozenset()))
        regra_contract_consumers_evidence(rel, secs)
        regra_contract_breaking_versioning(rel, secs)
    if nome == SAFETY_NOME:
        regra_risk_review_verdict(rel, secs, ctx.get("status"))
    # As TRÊS PARTES do registro de revisão correm sobre o MESMO arquivo, e a separação é
    # por SEÇÃO: é por isso que `Aderência ao orçamento de diff` tem título diferente de
    # `Orçamento de diff` no template. Seção encontrada por título
    # devolve a PRIMEIRA que casa, e dois títulos iguais fariam a regra da triagem ler a
    # seção da revisão humana em silêncio.
    if nome.startswith(PREFIXO_REVIEW_RECORD):
        regra_pr_not_guarantees_filled(rel, secs)
        regra_pr_breaking_declared(rel, secs)
        regra_ai_review_sections_filled(rel, secs)
        regra_ai_review_fixed_prompt(rel, secs)
        regra_ai_review_finding_probed(rel, secs)
        regra_enum_ai_review(rel, secs)
        regra_enum_pr_review(rel, secs)
    if nome == CLOSEOUT_NOME:
        regra_closeout_durable_knowledge(rel, secs)
        # A regra é (OPCIONAL) do lado da seção: ausência é a deleção que o template manda
        # fazer, e não dispensa nada.
        regra_learning_debt_proposal(rel, secs)


# -------------------------------------------- contexto por entrega: o cruzamento de fatos
def _secoes_de(rel):
    texto = ler_texto(rel)
    if texto is None:
        return None
    return secoes(texto)


def artefato_em_disco(rel_dir, nome):
    """O caminho relativo do artefato `nome` no diretório da entrega, ou None."""
    rel = rel_dir + "/" + nome
    if os.path.isfile(abs_de(rel)):
        return rel
    return None


def reqs_da_spec_em_disco(rel_dir):
    """(existe, conjunto de REQ declarados). A leitura é de FATO, não de declaração do
    estado: artifacts.spec = done sem o bloco de spec em disco não cria requisito nenhum."""
    rel = artefato_em_disco(rel_dir, PLANNING_NOME)
    if rel is None:
        return False, frozenset()
    secs = _secoes_de(rel)
    if secs is None:
        return True, frozenset()
    com_id, _sem = requisitos_da_spec(secs)
    return True, frozenset(rid for _n, rid, _tx, _tt in com_id)


def arquivos_permitidos_por_task(rel_dir):
    """{TASK-NNN: {arquivos permitidos}} e {TASK-NNN: {dependências declaradas}}.

    A dependência vem de UM lugar só, a coluna 'Depende de' da fatia: `blocked_by` saiu do
    estado (DEC-012, parte 4), e é a linha que vale também quando o estado é opcional."""
    arquivos, deps = {}, {}
    _rel, linhas, _dup = fatias_em_disco(rel_dir)
    for tid in sorted(linhas):
        _n, celulas = linhas[tid]
        conjunto = set()
        for caminho in RE_CODIGO_INLINE.findall(_celula(celulas, COL_ARQUIVOS) or ""):
            if any(c in caminho.lower() for c in CURINGAS):
                continue
            conjunto.add(caminho.strip())
        arquivos[tid] = conjunto
        alvo = deps.setdefault(tid, set())
        for m in RE_TASK_ID.finditer(desmarcar(_celula(celulas, COL_DEPENDE) or "")):
            if m.group(0) != tid:
                alvo.add(m.group(0))
    return arquivos, deps


def avaliar_fatias(rel_dir, ctx):
    """As três regras de forma da linha de fatia, uma vez por task na tabela."""
    rel, linhas, duplicadas = fatias_em_disco(rel_dir)
    for n, tid in duplicadas:
        achado("slice-allowed-files", rel,
               "linha %d: segunda linha de %s na tabela de fatias (a primeira está na linha "
               "%d): duas fronteiras para uma task é fronteira nenhuma, e a segunda não é "
               "lida" % (n, tid, linhas[tid][0]))
    for tid in sorted(linhas):
        n, celulas = linhas[tid]
        regra_slice_allowed_files(rel, tid, n, celulas)
        regra_slice_out_of_scope(rel, tid, n, celulas)
        regra_slice_verification(rel, tid, n, celulas)


RE_NIVEL_DO_ARTEFATO = re.compile(r"^([1-5])(?![0-9])")


def nivel_do_artefato(rel):
    """(linha, nível) do `- nível:` na seção `Nível e risco` do artefato, ou None.

    Placeholder do template (`<1 | 2 | 3 | 4 | 5>`), valor fora de 1 a 5 e seção ausente
    devolvem None: o motor não adivinha nível, e a ausência do item é achado de forma do
    template, não desta leitura."""
    secs = _secoes_de(rel)
    if secs is None:
        return None
    sec = secao_por_titulo(secs, *SECAO_NIVEL)
    if sec is None:
        return None
    for n, valor in campo_de_item(sec["corpo"], *CAMPO_NIVEL):
        m = RE_NIVEL_DO_ARTEFATO.match(sem_enfase(desmarcar(valor)))
        if m:
            return n, int(m.group(1))
        return None
    return None


def niveis_dos_artefatos(rel_dir):
    """[(rel, linha, nível)] do planning.md e do intake.md em disco, nessa ordem."""
    out = []
    for nome in (PLANNING_NOME, INTAKE_NOME):
        rel = artefato_em_disco(rel_dir, nome)
        if rel is None:
            continue
        lido = nivel_do_artefato(rel)
        if lido is not None:
            out.append((rel, lido[0], lido[1]))
    return out


def contexto_de_entrega(rel_dir):
    """Os fatos que as regras de planejamento cruzam. Montado UMA vez por entrega."""
    ctx = CONTEXTO_ENTREGA.setdefault(rel_dir, {})
    estado = ctx.get("estado")
    rel_fatias, linhas, _dup = fatias_em_disco(rel_dir)
    fatias = frozenset(linhas)
    nivel = None
    status = None
    tasks_do_estado = set()
    if isinstance(estado, dict):
        valor = estado.get("level")
        if not isinstance(valor, bool) and isinstance(valor, int):
            nivel = valor
        if isinstance(estado.get("status"), str):
            status = estado["status"]
        tasks = estado.get("tasks")
        if isinstance(tasks, dict):
            tasks_do_estado = set(tasks)
    niveis = niveis_dos_artefatos(rel_dir)
    if not isinstance(estado, dict) and niveis:
        # Sem estado, o nível vem do ARTEFATO de classificação: o planning.md quando existe,
        # senão o intake.md. Com estado, o nível é o do estado, e a discordância é achado
        # de level-artifact-coherent.
        nivel = niveis[0][2]
    existe, reqs = reqs_da_spec_em_disco(rel_dir)
    ctx["niveis_artefato"] = niveis
    ctx["level"] = nivel
    ctx["status"] = status
    ctx["fatias"] = fatias
    ctx["linhas_fatias"] = linhas
    ctx["rel_fatias"] = rel_fatias
    ctx["tasks_conhecidas"] = frozenset(fatias | tasks_do_estado)
    ctx["spec_existe"] = existe
    ctx["spec_reqs"] = reqs
    return ctx


def regra_state_required_from_planning(rel_dir):
    """planning.md em disco sem delivery-state.json na mesma entrega é achado.

    Decidível sem saber o nível: o planning.md só existe do Level 3 em diante, e do Level 3
    em diante o estado é obrigatório. É o que impede que omitir o estado desligue, em
    silêncio, todas as regras que leem o nível, os gates e os booleanos do planejamento."""
    rel = artefato_em_disco(rel_dir, PLANNING_NOME)
    if rel is None:
        return
    if os.path.isfile(abs_de(rel_dir + "/" + ESTADO_NOME)):
        return
    achado("state-required-from-planning", rel,
           "planning.md em disco sem %s em %s: o planning.md só existe do Level 3 em "
           "diante, e do Level 3 em diante o estado é obrigatório — sem ele, nenhuma regra "
           "de nível, gate ou planejamento alcança esta entrega" % (ESTADO_NOME, rel_dir))


def regra_level_artifact_coherent(rel_dir, ctx):
    """O `level` do estado e o `- nível:` do artefato de classificação concordam."""
    estado = ctx.get("estado")
    if not isinstance(estado, dict):
        return
    nivel = _nivel_inteiro(estado)
    if nivel not in LEVEIS_VALIDOS:
        return  # level inválido já é achado de state-level-valid
    for rel, n, do_artefato in ctx.get("niveis_artefato", ()):
        if do_artefato != nivel:
            achado("level-artifact-coherent", rel,
                   "linha %d: o artefato declara nível %d e %s declara level %d: duas "
                   "classificações para uma entrega é classificação nenhuma, e as regras "
                   "leem a do estado" % (n, do_artefato, ESTADO_NOME, nivel))


def regra_artifact_above_level(rel_dir, ctx):
    """Artefato acima do nível classificado: planning.md ou safety.md num Level 1 ou 2, e
    seção que o template marca "obrigatória em Level 4 e 5" num Level 3.

    E, no Level 3, booleano de planejamento do Level 4 em true no estado.

    Nasceu em aviso (portada_aviso), porque uma entrega reclassificada para baixo podia ter
    sobra legítima do nível de cima. Com a S4 da DEC-014, que diz como descer (premissa,
    booleanos em false, blocos apagados), virou erro (DEC-015, item 16): a descida que
    deixa sobra não terminou."""
    nivel = ctx.get("level")
    if nivel not in LEVEIS_VALIDOS:
        return
    if nivel <= NIVEL_SEM_PLANNING:
        for nome in ARTEFATOS_ACIMA_DO_L2:
            rel = artefato_em_disco(rel_dir, nome)
            if rel is not None:
                achado("artifact-above-level", rel,
                       "%s em disco numa entrega Level %d: o artefato só existe do Level 3 "
                       "em diante — ou o nível está abaixo do que a mudança é, ou o "
                       "artefato é sobra de reclassificação a apagar" % (nome, nivel))
        return
    if nivel != NIVEL_SEM_BLOCOS_L45:
        return
    estado = ctx.get("estado")
    if isinstance(estado, dict):
        planning = _planning_de(estado)
        ligados = [c for c in PLANNING_CAMPOS_L4 if _verdadeiro_estrito(planning.get(c))]
        if ligados:
            achado("artifact-above-level", rel_dir + "/" + ESTADO_NOME,
                   "entrega Level 3 com booleano de planejamento do Level 4 em true (%s): "
                   "descer de nível volta os booleanos do nível de cima a false — não há "
                   "Level 4 parcial" % ", ".join("planning.%s" % c for c in ligados))
    rel = artefato_em_disco(rel_dir, PLANNING_NOME)
    if rel is None:
        return
    secs = _secoes_de(rel)
    if secs is None:
        return
    acima = [s for s in secs if s["titulo_norm"] in PLANNING_SECOES_L45]
    if acima:
        achado("artifact-above-level", rel,
               "linha %d: entrega Level 3 com seção que o template marca \"obrigatória "
               "em Level 4 e 5\": %s — ou o nível está abaixo do que a mudança é, ou os "
               "blocos são sobra de reclassificação a apagar"
               % (acima[0]["linha"], ", ".join("'%s'" % s["titulo"] for s in acima)))


def _nivel_de_item(corpo, chaves):
    """(linha, nível 1-5) do primeiro item `- chave: N`, (linha, None) ilegível, ou None."""
    for n, valor in campo_de_item(corpo, *chaves):
        m = RE_NIVEL_DO_ARTEFATO.match(sem_enfase(desmarcar(valor)))
        return n, (int(m.group(1)) if m else None)
    return None


def reclassificacao_do_planning(rel):
    """A seção `Reclassificação após a spec` lida: None sem seção, ou um dict com a linha
    da seção, os dois níveis (None ilegível), a decisão normalizada e o motivo."""
    secs = _secoes_de(rel)
    if secs is None:
        return None
    sec = secao_por_titulo(secs, *SECAO_RECLASSIFICACAO)
    if sec is None:
        return None
    inicial = _nivel_de_item(sec["corpo"], CAMPO_RECLASS_INICIAL)
    final = _nivel_de_item(sec["corpo"], CAMPO_RECLASS_FINAL)
    decisao = None
    for _n, valor in campo_de_item(sec["corpo"], *CAMPO_RECLASS_DECISAO):
        decisao = sem_enfase(desmarcar(valor)).strip().lower()
        break
    motivo = None
    for _n, valor in campo_de_item(sec["corpo"], *CAMPO_RECLASS_MOTIVO):
        motivo = sem_enfase(desmarcar(valor)).strip()
        break
    return {"linha": sec["linha"],
            "inicial": inicial[1] if inicial else None,
            "final": final[1] if final else None,
            "decisao": decisao, "motivo": motivo}


def _reclassificacao_cobrada(ctx):
    """Level 3+ no estado, e a entrega na sala de espera ou depois de PLANNING."""
    estado = ctx.get("estado")
    if not isinstance(estado, dict):
        return False
    nivel = _nivel_inteiro(estado)
    if nivel is None or nivel < NIVEL_RECLASSIFICACAO:
        return False
    status = estado.get("status")
    return isinstance(status, str) and (
        status in STATUS_POS_PLANNING or status == "WAITING_HUMAN_CHECKPOINT")


def regra_reclassification_recorded(rel_dir, ctx):
    """Level 3+ que chegou ao Gate 1 ou passou de PLANNING tem a seção `Reclassificação
    após a spec` legível e coerente: os dois níveis de 1 a 5, a decisão no enum e de
    acordo com eles, o motivo preenchido quando o nível mudou, e o nível após a spec igual
    ao `level` do estado."""
    if not _reclassificacao_cobrada(ctx):
        return
    rel = artefato_em_disco(rel_dir, PLANNING_NOME)
    if rel is None:
        return  # sem planning.md, o achado é de outra regra do Level 3
    lido = reclassificacao_do_planning(rel)
    if lido is None:
        achado("reclassification-recorded", rel,
               "entrega Level %d em %r sem a seção 'Reclassificação após a spec': o nível "
               "se reavalia no fim da spec, antes do Gate 1, e a seção é obrigatória do "
               "Level 3 em diante" % (_nivel_inteiro(ctx["estado"]), ctx["estado"]["status"]))
        return
    faltas = []
    if lido["inicial"] is None:
        faltas.append("'nível na classificação' de 1 a 5")
    if lido["final"] is None:
        faltas.append("'nível após a spec' de 1 a 5")
    if lido["decisao"] not in DECISAO_RECLASSIFICACAO:
        faltas.append("'decisão' mantém, sobe ou desce")
    if not lido["motivo"]:
        faltas.append("'motivo'")
    if faltas:
        achado("reclassification-recorded", rel,
               "linha %d: a seção 'Reclassificação após a spec' não traz %s"
               % (lido["linha"], ", ".join(faltas)))
        return
    delta = lido["final"] - lido["inicial"]
    sinal = (delta > 0) - (delta < 0)
    if sinal != DECISAO_RECLASSIFICACAO[lido["decisao"]]:
        achado("reclassification-recorded", rel,
               "linha %d: a decisão %r não concorda com os níveis: de %d para %d"
               % (lido["linha"], lido["decisao"], lido["inicial"], lido["final"]))
    if sinal != 0 and _normaliza_citacao(lido["motivo"]) in MOTIVO_VAZIO:
        achado("reclassification-recorded", rel,
               "linha %d: o nível mudou de %d para %d com motivo 'nenhum': a mudança de "
               "nível tem uma frase por critério que mudou"
               % (lido["linha"], lido["inicial"], lido["final"]))
    nivel = _nivel_inteiro(ctx["estado"])
    if lido["final"] != nivel:
        achado("reclassification-recorded", rel,
               "linha %d: o nível após a spec é %d e %s declara level %d: a reclassificação "
               "atualiza o estado na mesma escrita" % (lido["linha"], lido["final"],
                                                        ESTADO_NOME, nivel))


def _premissa_de_descida(dados, nivel):
    """True quando `assumptions` traz premissa que diz a descida e nomeia o nível final."""
    premissas = dados.get("assumptions")
    if not isinstance(premissas, list):
        return False
    termos_de_nivel = tuple(t % nivel for t in PREMISSA_NIVEL)
    for item in premissas:
        if not isinstance(item, str):
            continue
        texto = _normaliza_citacao(item)
        if not any(t in texto for t in PREMISSA_DESCIDA):
            continue
        if any(_casa_palavra_inteira(texto, t) for t in termos_de_nivel):
            return True
    return False


def regra_reclassification_down_premise(rel_dir, ctx):
    """Descida registrada na seção (nível após a spec menor que o da classificação) exige a
    premissa em `assumptions` do estado, nomeando o nível em que a entrega ficou.

    LIMITE DECLARADO, o mesmo de escalation-operational: afere a PRESENÇA da premissa,
    nunca a validade dela."""
    estado = ctx.get("estado")
    if not isinstance(estado, dict):
        return
    rel = artefato_em_disco(rel_dir, PLANNING_NOME)
    if rel is None:
        return
    lido = reclassificacao_do_planning(rel)
    if lido is None or lido["inicial"] is None or lido["final"] is None:
        return
    if lido["final"] >= lido["inicial"]:
        return
    if _premissa_de_descida(estado, lido["final"]):
        return
    achado("reclassification-down-premise", rel,
           "linha %d: o nível desceu de %d para %d após a spec sem premissa em assumptions "
           "de %s que diga a descida e nomeie o Level %d: descer de nível sem premissa é a "
           "classificação para baixo sem rastro"
           % (lido["linha"], lido["inicial"], lido["final"], ESTADO_NOME, lido["final"]))


def avaliar_nivel_da_entrega(rel_dir, ctx):
    """As regras do nível lido do disco, sob um `protegido` só."""
    regra_state_required_from_planning(rel_dir)
    regra_level_artifact_coherent(rel_dir, ctx)
    regra_artifact_above_level(rel_dir, ctx)
    regra_reclassification_recorded(rel_dir, ctx)
    regra_reclassification_down_premise(rel_dir, ctx)


def avaliar_tasks_paralelas(rel_dir, ctx):
    """Lê as fatias e aplica a regra.

    A leitura mora aqui, e não em `avaliar`, para que ela corra sob o MESMO `protegido`
    da regra. Um try/except próprio ao lado dele produziria um `achado(...)` que nenhuma
    entrada alcança — e chamada de achado inalcançável é mutante vivo por construção:
    removê-la não muda nada que a suíte possa observar."""
    arquivos, deps = arquivos_permitidos_por_task(rel_dir)
    # Os arquivos permitidos ficam no CONTEXTO porque três regras os leem, e a leitura
    # continua única: o mapa da entrega os compara dentro da entrega, e
    # cross-delivery-conflict os compara ENTRE entregas, depois do laço.
    CONTEXTO_ENTREGA.setdefault(rel_dir, {})["arquivos_permitidos"] = arquivos
    regra_tasks_parallel_disjoint(rel_dir, arquivos, deps)


def avaliar_mapa_da_entrega(rel_dir, ctx):
    """A regra do mapa da entrega, que cruza o GRUPO declarado com a FRONTEIRA da fatia.

    Roda sob `protegido` próprio, e não dentro de avaliar_tasks_paralelas, para que uma
    exceção numa das duas não apague o diagnóstico da outra."""
    rel = artefato_em_disco(rel_dir, PLANNING_NOME)
    if rel is None:
        return
    secs = _secoes_de(rel)
    if secs is None:
        return  # ilegível já é achado de file-encoding-utf8
    arquivos = ctx.get("arquivos_permitidos")
    if arquivos is None:
        arquivos, _deps = arquivos_permitidos_por_task(rel_dir)
    regra_delivery_map_parallel_disjoint(rel, secs, arquivos)


def avaliar_planejamento_do_estado(rel_dir, ctx):
    """As regras que leem o estado e CRUZAM com artefato em disco."""
    estado = ctx.get("estado")
    if not isinstance(estado, dict):
        return
    rel = rel_dir + "/" + ESTADO_NOME
    regra_planning_contract_gate(rel, estado)
    regra_task_requirements_link(ctx.get("rel_fatias"), ctx.get("linhas_fatias", {}),
                                 ctx.get("level"), ctx.get("spec_reqs", frozenset()),
                                 ctx.get("spec_existe", False))
    regra_slice_row_exists(rel, estado, ctx.get("fatias", frozenset()),
                           ctx.get("rel_fatias"))
    # As duas regras de Level 4/5 que cruzam o estado com artefato em disco. O gatilho é o
    # ESTADO (um booleano que o agente escreve sobre si mesmo) e a evidência é o ARQUIVO:
    # é a mesma construção do baseline — comparar com algo que já existia.
    regra_rollback_validated_evidence(rel, estado, rel_dir)
    regra_breaking_consumers_evidence(rel, estado, rel_dir)
    # DEC-015, parte 1: o booleano de planejamento e o de safety se ancoram na SEÇÃO.
    regra_planning_flag_has_section(rel, estado, rel_dir)
    regra_safety_flag_has_section(rel, estado, rel_dir)
    # A ordem da retenção também cruza o estado com o DISCO, e pelo mesmo motivo: o gatilho
    # é um booleano que o agente escreve sobre si mesmo (`removi o transitório`) e a
    # evidência é o ARQUIVO do registro de auditoria existindo.
    regra_retention_order(rel, estado, rel_dir)


def avaliar_contexto(rel):
    texto = ler_texto(rel)
    if texto is None:
        return
    secs = secoes(texto)
    regra_context_summary_section(rel, secs)
    regra_context_pattern_evidence(rel, secs)
    regra_context_debt_alternative(rel, secs)
    regra_context_format_stub(rel, secs)
    regra_context_line_budget(rel, texto)


def avaliar_agents():
    rel = "AGENTS.md"
    if not os.path.isfile(abs_de(rel)):
        # A EXISTÊNCIA do AGENTS.md é verificada por .ai/lint/validate.sh, que é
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
    GH_DETECTADO["valor"] = None
    ENTREGAS_ISENTAS.clear()
    CONTEXTO_ENTREGA.clear()
    TEXTO_LIDO.clear()
    # Os estados vêm PRIMEIRO: é a leitura que popula ENTREGAS_ISENTAS e o CONTEXTO_ENTREGA,
    # e a isenção só é aplicada no fim, por aplicar_isencao_por_estado.
    for rel, ext in estados_encontrados():
        protegido("estado de entrega", rel, avaliar_estado, rel, ext,
                  regra="state-form-comprehensible")
    for rel_dir in diretorios_de_entrega():
        CONTEXTO_ENTREGA.setdefault(rel_dir, {})
        protegido("contexto da entrega", rel_dir, contexto_de_entrega, rel_dir,
                  regra="state-form-comprehensible")
        ctx = CONTEXTO_ENTREGA.get(rel_dir, {})
        for rel in arquivos_em(rel_dir, ".md"):
            protegido("artefato de entrega", rel, avaliar_markdown_de_entrega, rel, ctx)
        protegido("planejamento da entrega", rel_dir + "/" + ESTADO_NOME,
                  avaliar_planejamento_do_estado, rel_dir, ctx,
                  regra="planning-contract-gate")
        protegido("fatias da entrega", rel_dir, avaliar_fatias, rel_dir, ctx,
                  regra="slice-allowed-files")
        protegido("nível da entrega", rel_dir, avaliar_nivel_da_entrega, rel_dir, ctx,
                  regra="level-artifact-coherent")
        protegido("tasks paralelas da entrega", rel_dir, avaliar_tasks_paralelas,
                  rel_dir, ctx, regra="tasks-parallel-disjoint")
        protegido("mapa da entrega", rel_dir, avaliar_mapa_da_entrega, rel_dir, ctx,
                  regra="delivery-map-parallel-disjoint")
        for rel in arquivos_em(rel_dir, ".json"):
            # delivery-state.json tem leitor e regras PRÓPRIOS (as regras state-*). Avaliá-lo
            # aqui também produziria duas regras dizendo a mesma coisa sobre o mesmo arquivo,
            # em dois lugares do motor — e a trava mais perigosa é a que existe em dois
            # lugares e concorda em nenhum.
            if os.path.basename(rel) == ESTADO_NOME:
                continue
            protegido("dado de entrega", rel, regra_delivery_json_shape, rel)
    # O ARQUIVO MORTO roda FORA do laço de entregas, e tem de rodar: `_archive` está
    # deliberadamente fora de `diretorios_de_entrega()` pela convenção do prefixo `_`, e
    # sem esta chamada as três regras do registro de auditoria não alcançariam alvo nenhum.
    protegido("arquivo morto", ARQUIVO_MORTO_DIR, avaliar_arquivo_morto,
              regra="audit-record-schema")
    for rel in arquivos_de_contexto():
        protegido("arquivo de contexto", rel, avaliar_contexto, rel)
    protegido("AGENTS.md", "AGENTS.md", avaliar_agents)
    protegido("varredura de .ai/", ".ai", regra_no_framework_files_in_ai)
    protegido("varredura de .ai/context/", ".ai/context", regra_context_summary_file_forbidden)
    # O cruzamento ENTRE entregas roda DEPOIS do laço, porque é a única regra do motor que
    # precisa de todas as entregas lidas. Entrega com final_status no enum fica fora: ela
    # parou de avançar, e entrega parada não disputa arquivo com ninguém.
    protegido("cruzamento entre entregas", ".ai/deliveries",
              regra_cross_delivery_conflict,
              dict((d, CONTEXTO_ENTREGA[d]["arquivos_permitidos"])
                   for d in CONTEXTO_ENTREGA
                   if d not in ENTREGAS_ISENTAS
                   and isinstance(CONTEXTO_ENTREGA[d].get("arquivos_permitidos"), dict)),
              regra="cross-delivery-conflict")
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
    ap.add_argument("--gh", choices=("auto", "presente", "ausente"), default="auto",
                    help="detecção de `gh`, que decide a SEVERIDADE de "
                         "checkpoint-decision-ref (erro com gh, aviso sem). O padrão auto "
                         "detecta uma vez por execução. Os dois valores explícitos existem "
                         "para que a suíte adversarial prove os DOIS ramos por exit code; "
                         "o runner canônico (validate.sh) nunca os passa.")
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
    CFG["gh"] = args.gh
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
