#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI SLDC Framework — suíte adversarial do motor de lint.

Python 3 da stdlib. Monta artefatos em diretório temporário, roda o
check-artifacts.py com --root e verifica o resultado.

Uso:
  selftest-artifacts.py [--engine CAMINHO] [--fail-fast] [--caso SUBSTRING]

Requisitos não negociáveis desta suíte:

  1. ASSERT POR ID DA REGRA **E** POR FRAGMENTO DA MENSAGEM. Nunca pelo exit code
     sozinho, nunca só pelo id. Durante a construção da suíte original, SETE resultados
     falsos vieram de uma regra mascarando outra: o caso passava porque *alguma* regra
     reprovava, não porque a regra certa reprovou.
  2. DOIS TIPOS DE CASO, ambos obrigatórios por regra: falsificante (a regra TEM de
     reprovar) e legítimo (artefato conforme que a regra NÃO pode reprovar — prova de
     ausência de falso-positivo).
  3. COBERTURA MÍNIMA: toda regra da tabela RULES do motor tem >=1 falsificante e >=1
     legítimo. A suíte FALHA se alguma regra ficar sem caso: descobrir isso por
     conferência manual não escala.
  4. O exit code também é aferido, caso a caso. Sem isso, um motor cujo main() sempre
     devolve 0 sobrevive à suíte inteira.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
MOTOR_PADRAO = os.path.join(AQUI, "check-artifacts.py")

MARKER_START = "<!-- aisldc:managed:start -->"
MARKER_END = "<!-- aisldc:managed:end -->"

# ----------------------------------------------------------------- árvore base conforme
# Minimalista de propósito: NÃO é cópia do exemplar de framework/examples/. O exemplar
# prova conformidade em disco versionado; esta árvore é o chão sobre o qual cada caso
# aplica um delta pequeno, para que o achado observado venha do delta e de nada mais.

AGENTS_OK = """# AGENTS.md — cobaia

%s
> Bloco gerido pelo instalador.
%s

## Sobre este repositório

Serviço de campanhas consumido por dois parceiros. O risco dominante é contrato de API.

## Mapa de módulos

- `src` — regra de negócio — não contém camada HTTP.

## Comandos do repositório

```bash
python3 -m compileall src   # verificado: ok
```

## Regras específicas deste repositório

- FAÇA: consulta parametrizada — evidência: `src/a.py:1`
- NÃO FAÇA: concatenar SQL — evidência: `src/b.py:1`
""" % (MARKER_START, MARKER_END)

CONTEXTO_OK = """# Contexto do repositório

## Resumo

Três camadas, regra de negócio em `src/a.py`, maior risco no contrato de saída.

## Padrão: camada fina

- status: `established`
- evidência: `src/a.py:1`
- descrição: O controller só traduz requisição em chamada de service.
- quando usar: Em todo endpoint novo.
"""

TASK_CARD_OK = """# TASK-001 — expor o campo opcional `tags` no GET de campanhas

## Objetivo

Devolver o campo `tags` na resposta do GET de campanhas.

## Arquivos permitidos

- `src/a.py`
- `src/b.py`

## Fora de escopo

- filtrar campanhas pelo valor de `tags` no banco

## Critérios de aceite

- o GET devolve `tags` — observável por: `tests/test_a.py::test_tags`

## Comando de verificação

```bash
python3 -m pytest tests -q
```

## Orçamento de diff esperado

- nível da mudança: `2`
- arquivos previstos: `2`

## Definition of Ready

- [x] objetivo cabe em uma frase

## Baseline da verificação

- exit code na árvore limpa: `0`
- falhas já existentes: `nenhuma`
"""

REPORT_OK = """# Relatório de implementação — TASK-001

## Diff planejado × diff real

| | Planejado | Real |
|---|---|---|
| arquivos | `2` | `2` |
| lista | `src/a.py`, `src/b.py` | `src/a.py`, `src/b.py` |

- divergência: nenhuma

## Critérios de aceite com evidência

| Critério | Evidência | Situação |
|---|---|---|
| o GET devolve `tags` | `tests/test_a.py::test_tags` | `cumprido` |

## Resultado da verificação

- comando executado: `python3 -m pytest tests -q`
- exit code: `0`

## Baseline

- exit code na árvore limpa: `0`
- falhas pré-existentes: `nenhuma`

## Achados incidentais

nenhum
"""

class _Diretorio(object):
    """Sentinela: monta um DIRETÓRIO no lugar onde se espera arquivo. É o jeito portável de
    produzir "arquivo ilegível" — open() levanta IsADirectoryError, que é OSError. chmod 000
    não serve: não bloqueia root, e CI roda como root."""


DIRETORIO = _Diretorio()

ENTREGA = ".ai/deliveries/FEATURE-001"
CARD = ENTREGA + "/task-card-TASK-001.md"
REPORT = ENTREGA + "/implementation-report-TASK-001.md"
CONTEXTO = ".ai/context/arquitetura.md"
ESTADO = ENTREGA + "/delivery-state.json"

# Diretório de artefatos em disco (repositório CENTRAL). Carregado quando existe, e
# OBRIGATÓRIO quando --fixtures é passado explicitamente — o check 6 o passa.
#
# O diretório pode ser um conjunto de casos (tem MANIFEST.json próprio) ou o PAI de vários
# (fixtures/rules/, com um subdiretório por família de artefato: state, spec, contract,
# planning). A descoberta é de um nível, por MANIFEST.json presente, e é fail-closed: pai
# sem nenhum subdiretório manifestado é ERRO quando --fixtures foi pedido, nunca "sem
# casos". Passar o pai em vez de enumerar os filhos existe por um motivo concreto: família
# nova de fixture que ninguém acrescenta ao chamador é família que não roda, e a ausência
# não apareceria em lugar nenhum.
FIXTURES_PADRAO = os.path.join(AQUI, "..", "..", "fixtures", "rules")


def _versao_do_motor(caminho):
    """A versão vigente do schema NÃO é redeclarada aqui: é lida da constante do motor.

    Esta suíte precisa escrever estados conformes, e um estado conforme carrega a
    schema_version vigente. Copiar o literal para cá criaria um terceiro lugar declarando a
    versão — exatamente o drift que o check 1 existe para impedir."""
    try:
        with open(caminho, encoding="utf-8") as fh:
            fonte = fh.read()
    except OSError:
        return None
    m = re.search(r'^SCHEMA_VERSION\s*=\s*["\']([^"\']+)["\']', fonte, re.M)
    return m.group(1) if m is not None else None


SCHEMA_VERSION = _versao_do_motor(MOTOR_PADRAO)

# Estado conforme mínimo: entrega ABERTA, Level 2, cadeia coerente com o status. É o chão
# sobre o qual cada caso de estado aplica um delta pequeno.
ESTADO_OK_DADOS = {
    "schema_version": SCHEMA_VERSION,
    "updated_at": "2026-01-15T10:15:00Z",
    "updated_by": "agente",
    "id": "FEATURE-001",
    "title": "expor o campo opcional tags no GET de campanhas",
    "status": "IMPLEMENTING_TASK",
    "level": 2,
    "risk": "low",
    "current_stage": "implementacao",
    "transitions": [
        {"from": "NEW", "to": "DISCOVERY", "at": "2026-01-15T09:00:00Z"},
        {"from": "DISCOVERY", "to": "CLASSIFIED", "at": "2026-01-15T09:10:00Z"},
        {"from": "CLASSIFIED", "to": "READY_FOR_IMPLEMENTATION",
         "at": "2026-01-15T09:20:00Z"},
        {"from": "READY_FOR_IMPLEMENTATION", "to": "IMPLEMENTING_TASK",
         "at": "2026-01-15T09:30:00Z"},
    ],
    "usage_log": [],
    "assumptions": [],
    "open_questions": [],
    "diff_budget": {"expected_files_per_task": 2, "exceeded": False,
                    "justification": None},
    "artifacts": {"context_discovery": "done", "classification": "done"},
    "tasks": {
        "TASK-001": {
            "title": "devolver tags no GET",
            "status": "in_progress",
            "blocked_by": [],
            "definition_of_ready": "done",
            "diff_budget_expected_files": 2,
            "diff_budget_exceeded": False,
            "incidental_findings": [],
            "pr": None,
        }
    },
    "final_status": None,
    "next_action": "rodar a verificacao declarada da TASK-001",
}


def estado(**campos):
    """Texto JSON do estado conforme com os campos dados sobrescritos. O valor KeyError
    REMOVE a chave — é o jeito de produzir 'campo ausente', que é um caso distinto de
    'campo nulo'."""
    dados = json.loads(json.dumps(ESTADO_OK_DADOS))
    for chave, valor in campos.items():
        if valor is KeyError:
            dados.pop(chave, None)
        else:
            dados[chave] = valor
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


def com_estado(conteudo, caminho=ESTADO):
    return arvore_com(base(), caminho, conteudo)


def base():
    return {
        "src/a.py": "x = 1\n",
        "src/b.py": "y = 2\n",
        "AGENTS.md": AGENTS_OK,
        CONTEXTO: CONTEXTO_OK,
        CARD: TASK_CARD_OK,
        REPORT: REPORT_OK,
    }


def com(**arquivos):
    """Árvore base com os arquivos dados sobrescritos. Valor None remove o arquivo."""
    arvore = base()
    for rel, conteudo in arquivos.items():
        rel = rel.replace("__", "/")
        if conteudo is None:
            arvore.pop(rel, None)
        else:
            arvore[rel] = conteudo
    return arvore


def arvore_com(arvore, rel, conteudo):
    nova = dict(arvore)
    if conteudo is None:
        nova.pop(rel, None)
    else:
        nova[rel] = conteudo
    return nova


def troca(texto, antigo, novo):
    """Substituição que FALHA se o alvo não existir: caso que deixou de aplicar o delta
    testaria a árvore base e passaria por engano."""
    if antigo not in texto:
        raise AssertionError("delta não aplicável: %r ausente do artefato" % antigo)
    return texto.replace(antigo, novo, 1)


def seccao_fora(texto, cabecalho):
    """Remove a seção de nível 2 cujo título começa com o cabeçalho dado."""
    linhas = texto.splitlines(True)
    saida, dentro, achou = [], False, False
    for linha in linhas:
        if linha.startswith("## "):
            dentro = linha[3:].strip().startswith(cabecalho)
            if dentro:
                achou = True
                continue
        if not dentro:
            saida.append(linha)
    if not achou:
        raise AssertionError("delta não aplicável: seção %r ausente" % cabecalho)
    return "".join(saida)


# ---------------------------------------------------------------------- catálogo de casos
CASOS = []


def caso(nome, regra, tipo, arvore, espera=(), proibidas=None, severidade="erro",
         exit_esperado=None, severidade_esperada=None, severidade_repositorio="erro"):
    CASOS.append({
        "nome": nome,
        "regra": regra,
        "tipo": tipo,
        "arvore": arvore,
        "espera": list(espera),
        "proibidas": list(proibidas) if proibidas is not None else [regra],
        "severidade": severidade,
        "severidade_repositorio": severidade_repositorio,
        "exit": exit_esperado,
        "severidade_esperada": severidade_esperada or {},
    })


def falsificante(nome, regra, arvore, fragmento=None, espera=None, severidade="erro",
                 exit_esperado=1, severidade_esperada=None,
                 severidade_repositorio="erro"):
    if espera is None:
        espera = [(regra, fragmento)]
    caso(nome, regra, "falsificante", arvore, espera=espera, severidade=severidade,
         exit_esperado=exit_esperado, severidade_esperada=severidade_esperada,
         severidade_repositorio=severidade_repositorio)


def legitimo(nome, regra, arvore, proibidas=None, severidade="erro", exit_esperado=None):
    caso(nome, regra, "legitimo", arvore, proibidas=proibidas, severidade=severidade,
         exit_esperado=exit_esperado)


# ---------------------------------------------------------------- template-no-na
for marca, rotulo in (("N/A", "maiuscula"), ("n/a", "minuscula"),
                      ("**N/A**", "negrito"), ("| N/A |", "celula")):
    falsificante(
        "template-no-na/%s" % rotulo, "template-no-na",
        com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
               TASK_CARD_OK + "\n## Premissas\n\n%s\n" % marca}),
        fragmento="preenchida com N/A",
    )

falsificante(
    "template-no-na/severidade-governada-por-portadas", "template-no-na",
    com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
           TASK_CARD_OK + "\n## Premissas\n\nN/A\n"}),
    fragmento="preenchida com N/A",
    severidade="aviso", exit_esperado=0,
    severidade_esperada={"template-no-na": "aviso"},
)

legitimo("template-no-na/secao-opcional-deletada", "template-no-na", base())

# -------------------------------------------------------------------------- id-format
falsificante("id-format/sem-zero-a-esquerda", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "# TASK-001", "# TASK-1")}),
             fragmento="id fora do esquema do registry: TASK-1")

falsificante("id-format/dois-digitos", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    TASK_CARD_OK + "\n## Dependências\n\n- `TASK-01` — depende\n"}),
             fragmento="id fora do esquema do registry: TASK-01")

falsificante("id-format/zero-a-esquerda-em-quatro-digitos", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    TASK_CARD_OK + "\n## Dependências\n\n- `REQ-0001` — depende\n"}),
             fragmento="id fora do esquema do registry: REQ-0001")

falsificante("id-format/placeholder-NNN-deixado-no-artefato", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    TASK_CARD_OK + "\n## Dependências\n\n- `TASK-NNN` — depende\n"}),
             fragmento="id fora do esquema do registry: TASK-NNN")

legitimo("id-format/prefixos-validos", "id-format",
         com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                TASK_CARD_OK + "\n## Dependências\n\n- `TASK-002` — depende\n"
                "- `DEC-002` — decide a rampa\n- `REQ-100` — não funcional\n"
                "- `RISK-001` — risco\n- `FEATURE-001` — entrega\n- `PR-012` — pr\n"
                "- `CHK-001` — checkpoint\n- `FU-001` — follow-up\n"
                "- `REQ-1000` — acima de 999\n"}))

# ------------------------------------------------------------- task-card-allowed-files
falsificante("task-card-allowed-files/secao-ausente", "task-card-allowed-files",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    seccao_fora(TASK_CARD_OK, "Arquivos permitidos")}),
             fragmento="seção obrigatória ausente: 'Arquivos permitidos'")

falsificante("task-card-allowed-files/lista-presente-e-vazia", "task-card-allowed-files",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "- `src/a.py`\n- `src/b.py`\n", "")}),
             fragmento="lista VAZIA")

falsificante("task-card-allowed-files/item-placeholder", "task-card-allowed-files",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "- `src/a.py`", "- `<caminho/do/arquivo.ext>`")}),
             fragmento="item placeholder na lista de arquivos permitidos")

falsificante("task-card-allowed-files/curinga", "task-card-allowed-files",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "- `src/a.py`", "- `src/*.py`")}),
             fragmento="curinga proibido na lista de arquivos permitidos")

falsificante("task-card-allowed-files/etc", "task-card-allowed-files",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "- `src/b.py`", "- `src/b.py` e correlatos")}),
             fragmento="curinga proibido na lista de arquivos permitidos")

legitimo("task-card-allowed-files/lista-fechada", "task-card-allowed-files", base())

# -------------------------------------------------------------- task-card-verification
falsificante("task-card-verification/secao-ausente", "task-card-verification",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    seccao_fora(TASK_CARD_OK, "Comando de verificação")}),
             fragmento="seção obrigatória ausente: 'Comando de verificação'")

falsificante("task-card-verification/placeholder", "task-card-verification",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "python3 -m pytest tests -q",
                          "<comando de verificação desta task>")}),
             fragmento="comando de verificação é placeholder")

falsificante("task-card-verification/prosa", "task-card-verification",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "python3 -m pytest tests -q",
                          "rodar os testes de campanha")}),
             fragmento="é prosa, não comando executável")

falsificante("task-card-verification/bloco-vazio", "task-card-verification",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "```bash\npython3 -m pytest tests -q\n```",
                          "```bash\n```")}),
             fragmento="sem bloco de código com comando")

falsificante("task-card-verification/cerca-aberta", "task-card-verification",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "```bash\npython3 -m pytest tests -q\n```",
                          "```bash\npython3 -m pytest tests -q")}),
             fragmento="cerca de código aberta e nunca fechada")

legitimo("task-card-verification/comando-executavel", "task-card-verification", base())

legitimo("task-card-verification/comando-com-flag-de-uma-letra",
         "task-card-verification",
         com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                troca(TASK_CARD_OK, "python3 -m pytest tests -q",
                      "make -C e2e test && grep -o ok build/out.txt")}))

# ------------------------------------------------------------- task-card-out-of-scope
falsificante("task-card-out-of-scope/secao-ausente", "task-card-out-of-scope",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    seccao_fora(TASK_CARD_OK, "Fora de escopo")}),
             fragmento="seção obrigatória ausente: 'Fora de escopo'")

falsificante("task-card-out-of-scope/so-placeholder", "task-card-out-of-scope",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "- filtrar campanhas pelo valor de `tags` no banco",
                          "- <o que fica de fora>")}),
             fragmento="vazia ou só com placeholder")

falsificante("task-card-out-of-scope/contrato-novo-ignora-severidade-portadas",
             "task-card-out-of-scope",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    seccao_fora(TASK_CARD_OK, "Fora de escopo")}),
             fragmento="seção obrigatória ausente: 'Fora de escopo'",
             severidade="aviso", exit_esperado=1,
             severidade_esperada={"task-card-out-of-scope": "erro"})

legitimo("task-card-out-of-scope/fronteira-escrita", "task-card-out-of-scope", base())

# --------------------------------------------------------------------- report-baseline
falsificante("report-baseline/secao-ausente", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    seccao_fora(REPORT_OK, "Baseline")}),
             fragmento="seção obrigatória ausente: 'Baseline'")

falsificante("report-baseline/sem-exit-code", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "- exit code na árvore limpa: `0`\n", "")}),
             fragmento="sem a linha 'exit code na árvore limpa'")

falsificante("report-baseline/sem-linha-de-falhas", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "- falhas pré-existentes: `nenhuma`\n", "")}),
             fragmento="sem a linha 'falhas pré-existentes'")

falsificante("report-baseline/placeholder-puro", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "- falhas pré-existentes: `nenhuma`",
                          "- falhas pré-existentes: <descrição da evidência>")}),
             fragmento="'falhas pré-existentes' é placeholder ou vazio")

legitimo("report-baseline/nenhuma", "report-baseline", base())

legitimo("report-baseline/ancora-externa-em-autolink-markdown", "report-baseline",
         com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                troca(REPORT_OK, "- falhas pré-existentes: `nenhuma`",
                      "- falhas pré-existentes: "
                      "<https://github.com/org/repo/actions/runs/47158322244>")}))

# ----------------------------------------------------------- report-diff-planned-vs-real
falsificante("report-diff/secao-ausente", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    seccao_fora(REPORT_OK, "Diff planejado")}),
             fragmento="seção obrigatória ausente: 'Diff planejado × diff real'")

falsificante("report-diff/lado-real-nao-preenchido", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "| arquivos | `2` | `2` |",
                          "| arquivos | `2` | `<n>` |")}),
             fragmento="lado real da linha 'arquivos' não preenchido")

falsificante("report-diff/sem-linha-de-divergencia", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "- divergência: nenhuma\n", "")}),
             fragmento="sem a linha 'divergência'")

for falsy, rotulo in (("0", "zero"), ("false", "false"), ('""', "string-vazia"),
                      ("[]", "lista-vazia"), ("{}", "objeto-vazio")):
    falsificante(
        "report-diff/falsy-nao-dispensa/%s" % rotulo, "report-diff-planned-vs-real",
        com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
               troca(REPORT_OK, "- divergência: nenhuma",
                     "- divergência: %s" % falsy)}),
        fragmento="NÃO dispensa a justificativa",
    )

falsificante("report-diff/nenhuma-com-contagem-divergente",
             "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "| arquivos | `2` | `2` |",
                          "| arquivos | `2` | `7` |")}),
             fragmento="difere do real")

legitimo("report-diff/dois-lados-e-divergencia-nenhuma",
         "report-diff-planned-vs-real", base())

legitimo("report-diff/divergencia-com-justificativa",
         "report-diff-planned-vs-real",
         com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                troca(troca(REPORT_OK, "| arquivos | `2` | `2` |",
                            "| arquivos | `2` | `3` |"),
                      "- divergência: nenhuma",
                      "- divergência: o teste novo exigiu um helper que não existia")}))

# --------------------------------------------------------------- context-summary-section
falsificante("context-summary-section/sem-resumo", "context-summary-section",
             com(**{".ai__context__arquitetura.md":
                    troca(CONTEXTO_OK, "## Resumo", "## Visão geral")}),
             fragmento="sem a seção '## Resumo'")

legitimo("context-summary-section/com-resumo", "context-summary-section", base())

legitimo("context-summary-section/readme-do-stub-fora-do-alvo",
         "context-summary-section",
         com(**{".ai__context__README.md":
                "# Contexto do repositório\n\n<3 a 5 linhas: arquitetura.>\n"}))

# -------------------------------------------------------- context-summary-file-forbidden
falsificante("context-summary-file-forbidden/arquivo-summary",
             "context-summary-file-forbidden",
             com(**{".ai__context__arquitetura.summary.md": "# resumo do resumo\n"}),
             fragmento="é proibido em .ai/context/")

falsificante("context-summary-file-forbidden/summary-em-subdiretorio",
             "context-summary-file-forbidden",
             com(**{".ai__context__dominio__vendas.summary.md": "# resumo\n"}),
             fragmento="é proibido em .ai/context/")

legitimo("context-summary-file-forbidden/sem-summary",
         "context-summary-file-forbidden", base())

# --------------------------------------------------------------- context-pattern-evidence
falsificante("context-pattern-evidence/caminho-inexistente",
             "context-pattern-evidence",
             com(**{".ai__context__arquitetura.md":
                    troca(CONTEXTO_OK, "- evidência: `src/a.py:1`",
                          "- evidência: `src/nao-existe.py`")}),
             fragmento="evidência cita caminho que NÃO existe em disco")

falsificante("context-pattern-evidence/sem-linha-de-evidencia",
             "context-pattern-evidence",
             com(**{".ai__context__arquitetura.md":
                    troca(CONTEXTO_OK, "- evidência: `src/a.py:1`\n", "")}),
             fragmento="sem linha de evidência")

falsificante("context-pattern-evidence/evidencia-placeholder",
             "context-pattern-evidence",
             com(**{".ai__context__arquitetura.md":
                    troca(CONTEXTO_OK, "- evidência: `src/a.py:1`",
                          "- evidência: `<caminho/do/arquivo.ext:linha>`")}),
             fragmento="evidência é placeholder")

legitimo("context-pattern-evidence/caminho-existente",
         "context-pattern-evidence", base())

legitimo("context-pattern-evidence/caminho-existente-com-autolink-na-mesma-linha",
         "context-pattern-evidence",
         com(**{".ai__context__arquitetura.md":
                troca(CONTEXTO_OK, "- evidência: `src/a.py:1`",
                      "- evidência: src/a.py:1 — ver também "
                      "<https://github.com/org/repo/issues/1>")}))

# -------------------------------------------------------------- context-debt-alternative
DEBITO = """
## Padrão: SQL concatenado no legado

- status: `acknowledged_debt`
- evidência: `src/b.py:1`
- descrição: O legado concatena o filtro na string de SQL.
- quando usar: Nunca em código novo.
%s- motivo: Entrada do usuário entra na consulta.
"""

falsificante("context-debt-alternative/debito-sem-alternativa",
             "context-debt-alternative",
             com(**{".ai__context__arquitetura.md": CONTEXTO_OK + DEBITO % ""}),
             fragmento="SEM linha 'alternativa:'")

falsificante("context-debt-alternative/alternativa-para-arquivo-inexistente",
             "context-debt-alternative",
             com(**{".ai__context__arquitetura.md":
                    CONTEXTO_OK + DEBITO % "- alternativa: `src/nao-existe.py`\n"}),
             fragmento="alternativa aponta para caminho que NÃO existe em disco")

falsificante("context-debt-alternative/status-fora-do-enum",
             "context-debt-alternative",
             com(**{".ai__context__arquitetura.md":
                    CONTEXTO_OK + (DEBITO % "- alternativa: `src/a.py`\n").replace(
                        "`acknowledged_debt`", "`debito`")}),
             fragmento="fora do enum context_pattern_status")

legitimo("context-debt-alternative/alternativa-existente",
         "context-debt-alternative",
         com(**{".ai__context__arquitetura.md":
                CONTEXTO_OK + DEBITO % "- alternativa: `src/a.py`\n"}))

legitimo("context-debt-alternative/declaracao-literal-de-checkpoint",
         "context-debt-alternative",
         com(**{".ai__context__arquitetura.md":
                CONTEXTO_OK + DEBITO %
                "- alternativa: sem alternativa definida — checkpoint obrigatório\n"}))

legitimo("context-debt-alternative/padrao-established-sem-alternativa",
         "context-debt-alternative", base())

# ------------------------------------------------------------------- agents-managed-block
falsificante("agents-managed-block/sem-marcador-de-abertura", "agents-managed-block",
             com(**{"AGENTS.md": troca(AGENTS_OK, MARKER_START, "")}),
             fragmento="sem o marcador de abertura do bloco gerenciado")

falsificante("agents-managed-block/sem-marcador-de-fechamento", "agents-managed-block",
             com(**{"AGENTS.md": troca(AGENTS_OK, MARKER_END, "")}),
             fragmento="sem o marcador de fechamento do bloco gerenciado")

falsificante("agents-managed-block/marcadores-fora-de-ordem", "agents-managed-block",
             com(**{"AGENTS.md": AGENTS_OK.replace(
                 "%s\n> Bloco gerido pelo instalador.\n%s" % (MARKER_START, MARKER_END),
                 "%s\n> Bloco gerido pelo instalador.\n%s" % (MARKER_END, MARKER_START))}),
             fragmento="fora de ordem")

legitimo("agents-managed-block/dois-marcadores-em-ordem", "agents-managed-block", base())

# -------------------------------------------------------------------- agents-local-filled
falsificante("agents-local-filled/placeholder-de-comando", "agents-local-filled",
             com(**{"AGENTS.md": troca(AGENTS_OK,
                                       "python3 -m compileall src   # verificado: ok",
                                       "<comando de build>      # verificado: "
                                       "<ok | falhou: motivo>")}),
             fragmento="ainda com o placeholder literal do stub")

falsificante("agents-local-filled/placeholder-de-nome-do-repositorio",
             "agents-local-filled",
             com(**{"AGENTS.md": troca(AGENTS_OK, "# AGENTS.md — cobaia",
                                       "# AGENTS.md — <nome-do-repositorio>")}),
             fragmento="ainda com o placeholder literal do stub")

falsificante("agents-local-filled/placeholder-de-regra-sem-evidencia",
             "agents-local-filled",
             com(**{"AGENTS.md": troca(
                 AGENTS_OK, "- FAÇA: consulta parametrizada — evidência: `src/a.py:1`",
                 "- FAÇA: <regra> — evidência: <caminho:linha | commit | incidente>")}),
             fragmento="ainda com o placeholder literal do stub")

falsificante("agents-local-filled/install-check-rebaixa-conteudo-do-filho",
             "agents-local-filled",
             com(**{"AGENTS.md": troca(AGENTS_OK,
                                       "python3 -m compileall src   # verificado: ok",
                                       "<comando de build>")}),
             fragmento="ainda com o placeholder literal do stub",
             severidade_repositorio="aviso", exit_esperado=0,
             severidade_esperada={"agents-local-filled": "aviso"})

falsificante("agents-managed-block/install-check-nao-rebaixa-o-bloco-gerenciado",
             "agents-managed-block",
             com(**{"AGENTS.md": troca(AGENTS_OK, MARKER_START, "")}),
             fragmento="sem o marcador de abertura do bloco gerenciado",
             severidade_repositorio="aviso", exit_esperado=1,
             severidade_esperada={"agents-managed-block": "erro"})

legitimo("agents-local-filled/secoes-locais-preenchidas", "agents-local-filled", base())

# --------------------------------------------------------------- no-framework-files-in-ai
falsificante("no-framework-files-in-ai/LATEST", "no-framework-files-in-ai",
             com(**{".ai__LATEST": "v0.3.0\n"}),
             fragmento="pertence ao repositório do framework e nunca a .ai/")

falsificante("no-framework-files-in-ai/CHANGELOG-em-subdiretorio",
             "no-framework-files-in-ai",
             com(**{".ai__docs__CHANGELOG.md": "# changelog\n"}),
             fragmento="pertence ao repositório do framework e nunca a .ai/")

falsificante("no-framework-files-in-ai/EVOLUTION", "no-framework-files-in-ai",
             com(**{".ai__EVOLUTION.md": "# evolution\n"}),
             fragmento="pertence ao repositório do framework e nunca a .ai/")

legitimo("no-framework-files-in-ai/sem-arquivo-do-framework",
         "no-framework-files-in-ai", base())

# -------------------------------------------------------------------- file-encoding-utf8
falsificante("file-encoding-utf8/contexto-com-bytes-invalidos", "file-encoding-utf8",
             com(**{".ai__context__quebrado.md":
                    b"# Contexto\n\n## Resumo\n\n\xff\xfe quebrado\n"}),
             fragmento="não é UTF-8 válido")

falsificante("file-encoding-utf8/task-card-com-bytes-invalidos", "file-encoding-utf8",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-002.md":
                    b"# TASK-002\n\n\x81\x82 invalido\n"}),
             fragmento="não é UTF-8 válido")

legitimo("file-encoding-utf8/arvore-toda-utf8", "file-encoding-utf8", base())

legitimo("file-encoding-utf8/acentos-e-travessao-sao-utf8-valido", "file-encoding-utf8",
         com(**{".ai__context__dominio.md":
                "# Domínio\n\n## Resumo\n\nAção, coração, travessão — tudo UTF-8.\n"}))

# -------------------------------------------------------------------- delivery-json-shape
falsificante("delivery-json-shape/tipo-errado-em-campo-de-lista",
             "delivery-json-shape",
             com(**{ENTREGA.replace("/", "__") + "__dados.json":
                    '{"failing_tests": 42}\n'}),
             fragmento="tem tipo inteiro, esperado lista")

falsificante("delivery-json-shape/json-invalido", "delivery-json-shape",
             com(**{ENTREGA.replace("/", "__") + "__dados.json":
                    '{"failing_tests": [,]}\n'}),
             fragmento="não é JSON válido")

falsificante("delivery-json-shape/topo-nao-e-objeto", "delivery-json-shape",
             com(**{ENTREGA.replace("/", "__") + "__dados.json": '[1, 2, 3]\n'}),
             fragmento="topo do JSON não é objeto")

falsificante("delivery-json-shape/booleano-nao-e-lista", "delivery-json-shape",
             com(**{ENTREGA.replace("/", "__") + "__dados.json":
                    '{"failing_tests": false}\n'}),
             fragmento="tem tipo booleano, esperado lista")

legitimo("delivery-json-shape/lista-vazia-e-forma-valida", "delivery-json-shape",
         com(**{ENTREGA.replace("/", "__") + "__dados.json":
                '{"failing_tests": []}\n'}))

legitimo("delivery-json-shape/campo-desconhecido-nao-e-governado",
         "delivery-json-shape",
         com(**{ENTREGA.replace("/", "__") + "__dados.json":
                '{"campo_que_o_motor_nao_conhece": 42}\n'}))

# ------------------------------------------------- casos compostos: achado não destrói achado
_duas = base()
_duas[".ai/deliveries/FEATURE-002/task-card-TASK-002.md"] = seccao_fora(
    troca(TASK_CARD_OK, "# TASK-001", "# TASK-002"), "Fora de escopo")
_duas[ENTREGA + "/dados.json"] = '{"failing_tests": 42}\n'
caso("composto/tipo-errado-nao-apaga-o-diagnostico-da-outra-entrega",
     "delivery-json-shape", "falsificante", _duas,
     espera=[("delivery-json-shape", "tem tipo inteiro, esperado lista"),
             ("task-card-out-of-scope",
              "seção obrigatória ausente: 'Fora de escopo'")],
     exit_esperado=1)

_duas2 = base()
_duas2[".ai/deliveries/FEATURE-002/task-card-TASK-002.md"] = seccao_fora(
    troca(TASK_CARD_OK, "# TASK-001", "# TASK-002"), "Comando de verificação")
_duas2[ENTREGA + "/estado-ilegivel.json"] = b"\xff\xfe{nao e json}\n"
caso("composto/entrega-malformada-e-entrega-conforme-no-mesmo-repositorio",
     "file-encoding-utf8", "falsificante", _duas2,
     espera=[("file-encoding-utf8", "não é UTF-8 válido"),
             ("task-card-verification",
              "seção obrigatória ausente: 'Comando de verificação'")],
     exit_esperado=1)

_arquivada = base()
_arquivada[".ai/deliveries/_archive/FEATURE-000/task-card-TASK-000.md"] = seccao_fora(
    TASK_CARD_OK, "Fora de escopo")
legitimo("composto/diretorio-com-prefixo-underscore-nao-e-entrega",
         "task-card-out-of-scope", _arquivada, exit_esperado=0)


# ------------------------------- casos vindos da medição de mutação (mutantes vivos)
# Cada caso abaixo nasceu de um mutante que SOBREVIVEU à suíte: a chamada de achado()
# removida, ou a condição invertida, sem que nenhum caso percebesse. O mutante tem nome, o
# furo tem endereço, e o caso é o conserto.

falsificante("report-baseline/exit-code-placeholder", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "- exit code na árvore limpa: `0`",
                          "- exit code na árvore limpa: `<0 | n>`")}),
             fragmento="'exit code na árvore limpa' é placeholder")

falsificante("report-baseline/valor-vazio-e-presente-nao-ausente", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "- falhas pré-existentes: `nenhuma`",
                          "- falhas pré-existentes:")}),
             fragmento="é placeholder ou vazio: (vazio)")

falsificante("report-diff/linha-arquivos-sem-os-dois-lados",
             "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "| arquivos | `2` | `2` |", "| arquivos | `2` |")}),
             fragmento="não tem os dois lados (planejado e real)")

falsificante("report-diff/sem-linha-arquivos", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "| arquivos | `2` | `2` |\n", "")}),
             fragmento="sem a linha 'arquivos' com planejado e real")

falsificante("report-diff/lado-nao-e-contagem", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "| arquivos | `2` | `2` |",
                          "| arquivos | `dois` | `2` |")}),
             fragmento="lado planejado da linha 'arquivos' não é contagem")

falsificante("report-diff/lado-vazio", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "| arquivos | `2` | `2` |",
                          "| arquivos |  | `2` |")}),
             fragmento="lado planejado da linha 'arquivos' não preenchido: (vazio)")

falsificante("report-diff/valor-curto-nao-e-justificativa",
             "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__implementation-report-TASK-001.md":
                    troca(REPORT_OK, "- divergência: nenhuma", "- divergência: xyz")}),
             fragmento="NÃO dispensa a justificativa")

falsificante("task-card-verification/bloco-so-com-comentario",
             "task-card-verification",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-001.md":
                    troca(TASK_CARD_OK, "python3 -m pytest tests -q",
                          "# rodar depois")}),
             fragmento="sem bloco de código com comando")

falsificante("file-encoding-utf8/artefato-ilegivel-por-ser-diretorio",
             "file-encoding-utf8",
             com(**{ENTREGA.replace("/", "__") + "__task-card-TASK-009.md": DIRETORIO}),
             fragmento="arquivo ilegível")

falsificante("file-encoding-utf8/json-de-entrega-ilegivel-por-ser-diretorio",
             "file-encoding-utf8",
             com(**{ENTREGA.replace("/", "__") + "__dados.json": DIRETORIO}),
             fragmento="arquivo ilegível")

falsificante("context-pattern-evidence/evidencia-absoluta-fora-do-repositorio",
             "context-pattern-evidence",
             com(**{".ai__context__arquitetura.md":
                    troca(CONTEXTO_OK, "- evidência: `src/a.py:1`", "- evidência: `/`")}),
             fragmento="evidência cita caminho que NÃO existe em disco")

legitimo("context-pattern-evidence/duas-evidencias-uma-existente-basta",
         "context-pattern-evidence",
         com(**{".ai__context__arquitetura.md":
                troca(CONTEXTO_OK, "- evidência: `src/a.py:1`",
                      "- evidência: `src/nao-existe.py`\n- evidência: `src/a.py:1`")}))

legitimo("agents-local-filled/placeholder-dentro-do-bloco-gerenciado-nao-conta",
         "agents-local-filled",
         com(**{"AGENTS.md": troca(
             AGENTS_OK, "> Bloco gerido pelo instalador.",
             "> Bloco gerido pelo instalador.\n> Exemplo citado pelo bloco: "
             "`<comando de build>` e `<comando de teste>`.")}))

falsificante("context-summary-section/install-check-rebaixa-conteudo-de-contexto",
             "context-summary-section",
             com(**{".ai__context__arquitetura.md":
                    troca(CONTEXTO_OK, "## Resumo", "## Visão geral")}),
             fragmento="sem a seção '## Resumo'",
             severidade_repositorio="aviso", exit_esperado=0,
             severidade_esperada={"context-summary-section": "aviso"})


# ------------------------------------------------------------ estado da entrega (inline)
# Cobertura MÍNIMA por regra, embutida nesta suíte de propósito: ela precisa ficar de pé
# sozinha, sem fixtures/ em disco, porque é instalada no repositório filho. Os casos
# adversariais em profundidade vivem em fixtures/rules/state/ e entram por --fixtures.

_CADEIA_ATE_DONE = ESTADO_OK_DADOS["transitions"] + [
    {"from": "IMPLEMENTING_TASK", "to": "VERIFYING_TASK", "at": "2026-01-15T09:40:00Z"},
    {"from": "VERIFYING_TASK", "to": "PREPARING_PR", "at": "2026-01-15T09:50:00Z"},
    {"from": "PREPARING_PR", "to": "REVIEWING_PR", "at": "2026-01-15T10:00:00Z"},
    {"from": "REVIEWING_PR", "to": "WAITING_HUMAN_REVIEW", "at": "2026-01-15T10:05:00Z"},
    {"from": "WAITING_HUMAN_REVIEW", "to": "MERGED_OR_ACCEPTED",
     "at": "2026-01-15T10:08:00Z"},
    {"from": "MERGED_OR_ACCEPTED", "to": "CLOSEOUT", "at": "2026-01-15T10:10:00Z"},
    {"from": "CLOSEOUT", "to": "DONE", "at": "2026-01-15T10:12:00Z"},
]

falsificante("state-form-comprehensible/json-invalido", "state-form-comprehensible",
             com_estado('{"status": "NEW",\n'),
             fragmento="não é JSON válido")
legitimo("state-form-comprehensible/estado-conforme", "state-form-comprehensible",
         com_estado(estado()))

falsificante("state-required-fields/sem-updated-at", "state-required-fields",
             com_estado(estado(updated_at=KeyError)),
             fragmento="campo obrigatório ausente do estado: 'updated_at'")
legitimo("state-required-fields/estado-conforme", "state-required-fields",
         com_estado(estado()))

falsificante("state-status-enum/string-vazia", "state-status-enum",
             com_estado(estado(status="")),
             fragmento="status com valor falsy ou de tipo errado")
legitimo("state-status-enum/estado-conforme", "state-status-enum",
         com_estado(estado()))

falsificante("state-level-valid/string-com-numero", "state-level-valid",
             com_estado(estado(level="2")),
             fragmento="é string, esperado inteiro de 1 a 5")
legitimo("state-level-valid/estado-conforme", "state-level-valid",
         com_estado(estado()))

falsificante("state-final-status-enum/valor-inventado", "state-final-status-enum",
             com_estado(estado(final_status="arquivada")),
             fragmento="fora do enum delivery_final_status")
legitimo("state-final-status-enum/aberta-com-nulo", "state-final-status-enum",
         com_estado(estado()))

falsificante("state-final-status-coherent/closed-com-status-de-avanco",
             "state-final-status-coherent",
             com_estado(estado(final_status="closed")),
             fragmento="que não é terminal")
legitimo("state-final-status-coherent/closed-com-status-done",
         "state-final-status-coherent",
         com_estado(estado(final_status="closed", status="DONE",
                           transitions=_CADEIA_ATE_DONE)))

falsificante("state-schema-current/aberta-em-versao-nao-vigente", "state-schema-current",
             com_estado(estado(schema_version="9.9")),
             fragmento="entrega ABERTA com schema_version")
legitimo("state-schema-current/aberta-na-vigente", "state-schema-current",
         com_estado(estado()))

falsificante("state-canonical-location/um-nivel-mais-fundo",
             "state-canonical-location",
             com_estado(estado(), caminho=ENTREGA + "/sub/delivery-state.json"),
             fragmento="estado fora do caminho canônico")
legitimo("state-canonical-location/no-lugar-canonico", "state-canonical-location",
         com_estado(estado()))

falsificante("task-status-enum/valor-inventado", "task-status-enum",
             com_estado(estado(tasks={"TASK-001": {"title": "x", "status": "quase"}})),
             fragmento="fora do enum do esqueleto de delivery-state")
legitimo("task-status-enum/estado-conforme", "task-status-enum",
         com_estado(estado()))

falsificante("state-transition-registered/cadeia-vazia", "state-transition-registered",
             com_estado(estado(transitions=[])),
             fragmento="com transitions vazio")
legitimo("state-transition-registered/estado-conforme", "state-transition-registered",
         com_estado(estado()))

# A ISENÇÃO NÃO É INTERRUPTOR GERAL: entrega congelada não silencia achado de integridade.
caso("state-final-status-enum/frozen-nao-silencia-integridade",
     "state-final-status-enum", "falsificante",
     com_estado(estado(final_status="frozen", status="LIXO", level=99)),
     espera=[("state-status-enum", "status 'LIXO' fora do enum"),
             ("state-level-valid", "level 99 fora da faixa 1..5")],
     exit_esperado=1)

# Entrada que o LEITOR ÚNICO do estado não compreende: cada forma com id próprio.
falsificante("state-form-comprehensible/estado-ilegivel", "file-encoding-utf8",
             arvore_com(base(), ESTADO, DIRETORIO),
             fragmento="arquivo de estado ilegível")

falsificante("state-form-comprehensible/estado-nao-utf8", "file-encoding-utf8",
             arvore_com(base(), ESTADO, b'\xff\xfe{"status": "NEW"}\n'),
             fragmento="estado não é UTF-8 válido")

falsificante("state-form-comprehensible/topo-nao-e-objeto", "state-form-comprehensible",
             com_estado("[1, 2, 3]\n"),
             fragmento="topo do estado não é objeto")

falsificante("state-form-comprehensible/numero-nao-finito-por-overflow",
             "state-form-comprehensible",
             com_estado(estado().replace('"expected_files_per_task": 2',
                                         '"expected_files_per_task": 1e400')),
             fragmento="tem número não finito")

falsificante("state-form-comprehensible/campo-de-texto-com-numero",
             "state-form-comprehensible",
             com_estado(estado(title=42)),
             fragmento="veio como inteiro, esperado string")

falsificante("state-schema-current/schema-version-ausente", "state-schema-current",
             com_estado(estado(schema_version=KeyError)),
             fragmento="schema_version ausente ou não utilizável")

falsificante("state-schema-current/schema-version-fora-do-formato",
             "state-schema-current",
             com_estado(estado(schema_version="um-ponto-zero")),
             fragmento="fora do formato MAIOR.MENOR")

falsificante("task-status-enum/status-nulo", "task-status-enum",
             com_estado(estado(tasks={"TASK-001": {"title": "x", "status": None}})),
             fragmento="com status falsy ou de tipo errado")

falsificante("state-transition-registered/entrada-nao-e-objeto",
             "state-transition-registered",
             com_estado(estado(transitions=["NEW"])),
             fragmento="veio como string, esperado objeto {from, to, at}")

# Diretório com prefixo '_' não é entrega: nem achado, nem isenção.
legitimo("state-canonical-location/archive-nao-e-entrega", "state-canonical-location",
         arvore_com(base(), ".ai/deliveries/_archive/FEATURE-009/delivery-state.json",
                    estado(status="LIXO", level=99)),
         proibidas=["state-canonical-location", "state-status-enum",
                    "state-level-valid"])


# ------------------------------------------------------------- casos de estado em disco
def carregar_fixtures_de_disco(diretorio, obrigatorio):
    """Carrega os casos de disco de `diretorio`, ou de cada subdiretório manifestado dele.

    Fail-closed em todas as pontas: diretório pedido e inexistente, pai sem nenhum
    subdiretório manifestado, manifesto ilegível, caso malformado ou artefato citado e
    inexistente é ERRO que interrompe a suíte — caso que não aplicou o delta testaria a
    árvore base e passaria por engano."""
    if os.path.isfile(os.path.join(diretorio, "MANIFEST.json")):
        return _carregar_um_manifesto(diretorio, obrigatorio)
    if not os.path.isdir(diretorio):
        if obrigatorio:
            raise AssertionError(
                "diretório de fixtures ausente: %s. --fixtures foi pedido "
                "explicitamente, então a ausência é erro, não 'sem casos'" % diretorio)
        return 0
    filhos = sorted(n for n in os.listdir(diretorio)
                    if os.path.isfile(os.path.join(diretorio, n, "MANIFEST.json")))
    if not filhos:
        if obrigatorio:
            raise AssertionError(
                "%s não tem MANIFEST.json nem nenhum subdiretório com MANIFEST.json. "
                "--fixtures foi pedido explicitamente, então a ausência é erro, não "
                "'sem casos'" % diretorio)
        return 0
    total = 0
    for nome in filhos:
        total += _carregar_um_manifesto(os.path.join(diretorio, nome), True)
    return total


def _carregar_um_manifesto(diretorio, obrigatorio):
    manifesto = os.path.join(diretorio, "MANIFEST.json")
    if not os.path.isdir(diretorio) or not os.path.isfile(manifesto):
        if obrigatorio:
            raise AssertionError(
                "fixtures ausentes: %s não tem MANIFEST.json. --fixtures foi pedido "
                "explicitamente, então a ausência é erro, não 'sem casos'" % diretorio)
        return 0
    with open(manifesto, encoding="utf-8") as fh:
        dados = json.load(fh)
    if not isinstance(dados, dict) or not isinstance(dados.get("casos"), list):
        raise AssertionError("%s: chave 'casos' ausente ou não é lista" % manifesto)
    carregados = 0
    for i, c in enumerate(dados["casos"]):
        if not isinstance(c, dict):
            raise AssertionError("%s: caso #%d não é objeto" % (manifesto, i))
        nome, regra, tipo = c.get("nome"), c.get("regra"), c.get("tipo")
        if not nome or not regra or tipo not in ("falsificante", "legitimo"):
            raise AssertionError("%s: caso #%d sem nome, regra ou tipo utilizável"
                                 % (manifesto, i))
        arquivos = c.get("arquivos")
        if not isinstance(arquivos, dict) or not arquivos:
            raise AssertionError("%s: caso %s sem a tabela 'arquivos'" % (manifesto, nome))
        arvore = base()
        for rel, fonte in sorted(arquivos.items()):
            caminho = os.path.join(diretorio, fonte)
            if not os.path.isfile(caminho):
                raise AssertionError(
                    "%s: caso %s cita o artefato %s, que NÃO existe em disco"
                    % (manifesto, nome, fonte))
            with open(caminho, "rb") as fh:
                arvore[rel] = fh.read()
        if tipo == "falsificante":
            espera = c.get("espera")
            if not isinstance(espera, list) or not espera:
                raise AssertionError("%s: caso falsificante %s sem 'espera'"
                                     % (manifesto, nome))
            pares = []
            for par in espera:
                if not isinstance(par, list) or len(par) != 2:
                    raise AssertionError(
                        "%s: caso %s com entrada de 'espera' fora do formato "
                        "[regra, fragmento]" % (manifesto, nome))
                pares.append((par[0], par[1]))
            falsificante(nome, regra, arvore, espera=pares,
                         exit_esperado=c.get("exit", 1))
        else:
            legitimo(nome, regra, arvore, proibidas=c.get("proibidas"))
        carregados += 1
    return carregados


# ------------------------------------------------------------------------------ execução
def montar(destino, arvore):
    for rel, conteudo in sorted(arvore.items()):
        caminho = os.path.join(destino, rel)
        pai = os.path.dirname(caminho)
        if pai:
            os.makedirs(pai, exist_ok=True)
        if isinstance(conteudo, _Diretorio):
            os.makedirs(caminho, exist_ok=True)
            continue
        if isinstance(conteudo, bytes):
            with open(caminho, "wb") as fh:
                fh.write(conteudo)
        else:
            with open(caminho, "w", encoding="utf-8") as fh:
                fh.write(conteudo)


def rodar_motor(motor, raiz, severidade, severidade_repositorio="erro"):
    proc = subprocess.run(
        [sys.executable, motor, "--root", raiz, "--severity", severidade,
         "--repo-class-severity", severidade_repositorio, "--json"],
        capture_output=True, text=True,
    )
    try:
        achados = json.loads(proc.stdout) if proc.stdout.strip() else []
    except ValueError:
        return None, proc
    if not isinstance(achados, list):
        return None, proc
    return achados, proc


def avaliar_caso(motor, tmp, c):
    raiz = os.path.join(tmp, c["nome"].replace("/", "__"))
    os.makedirs(raiz, exist_ok=True)
    montar(raiz, c["arvore"])
    achados, proc = rodar_motor(motor, raiz, c["severidade"],
                                c["severidade_repositorio"])
    if achados is None:
        return ["motor não emitiu JSON de achados (exit %d): %s"
                % (proc.returncode, (proc.stderr or proc.stdout).strip()[:300])]

    problemas = []
    ids = set()
    for a in achados:
        if not isinstance(a, dict):
            problemas.append("achado não é objeto: %r" % (a,))
            continue
        ids.add(a.get("regra"))

    if c["tipo"] == "falsificante":
        for regra, fragmento in c["espera"]:
            casados = [a for a in achados
                       if isinstance(a, dict) and a.get("regra") == regra]
            if not casados:
                problemas.append(
                    "a regra %s NÃO reprovou. Regras que reprovaram: %s"
                    % (regra, ", ".join(sorted(x for x in ids if x)) or "nenhuma"))
                continue
            if fragmento is None:
                continue
            if not any(fragmento in str(a.get("mensagem", "")) for a in casados):
                problemas.append(
                    "a regra %s reprovou, mas por OUTRO motivo: nenhuma mensagem contém "
                    "%r. Mensagens: %s"
                    % (regra, fragmento,
                       " | ".join(str(a.get("mensagem"))[:160] for a in casados)))
    else:
        for regra in c["proibidas"]:
            indevidos = [a for a in achados
                         if isinstance(a, dict) and a.get("regra") == regra]
            if indevidos:
                problemas.append(
                    "falso-positivo: a regra %s reprovou artefato legítimo: %s"
                    % (regra, " | ".join(str(a.get("mensagem"))[:160]
                                         for a in indevidos)))

    for regra, sev in c["severidade_esperada"].items():
        obtidas = set(a.get("severidade") for a in achados
                      if isinstance(a, dict) and a.get("regra") == regra)
        if obtidas != {sev}:
            problemas.append(
                "severidade efetiva de %s era %r e deveria ser %r"
                % (regra, sorted(x for x in obtidas if x), sev))

    if c["exit"] is not None and proc.returncode != c["exit"]:
        problemas.append("exit code do motor era %d e deveria ser %d"
                         % (proc.returncode, c["exit"]))
    return problemas


def regras_do_motor(motor):
    proc = subprocess.run([sys.executable, motor, "--print-rules"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    out = {}
    for linha in proc.stdout.splitlines():
        if not linha.strip():
            continue
        partes = linha.split("\t")
        # Formato estável: id<TAB>classe<TAB>classe_de_isencao. Linha fora do formato é
        # fail-closed: a cobertura não pode ser aferida.
        if len(partes) != 3:
            return None
        out[partes[0].strip()] = partes[1].strip()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default=MOTOR_PADRAO)
    ap.add_argument("--fail-fast", action="store_true")
    ap.add_argument("--caso", default=None,
                    help="roda só os casos cujo nome contém esta substring")
    ap.add_argument("--fixtures", default=None,
                    help="diretório de artefatos em disco (fixtures/rules, ou um dos seus "
                         "subdiretórios). Dado o pai, cada subdiretório com MANIFEST.json "
                         "é carregado. Passado explicitamente, a ausência é ERRO: "
                         "ausência de medição não é aprovação.")
    args = ap.parse_args(argv)

    motor = os.path.abspath(args.engine)
    if not os.path.isfile(motor):
        sys.stderr.write("erro: motor não encontrado: %s\n" % motor)
        return 1

    if SCHEMA_VERSION is None:
        sys.stderr.write(
            "erro: a constante SCHEMA_VERSION não pôde ser lida de %s. Esta suíte NÃO "
            "redeclara a versão vigente do schema, e sem ela não pode escrever estado "
            "conforme (fail-closed).\n" % MOTOR_PADRAO)
        return 1

    diretorio_fixtures = args.fixtures or FIXTURES_PADRAO
    try:
        de_disco = carregar_fixtures_de_disco(diretorio_fixtures,
                                              obrigatorio=args.fixtures is not None)
    except (AssertionError, ValueError, OSError) as exc:
        sys.stderr.write("erro ao carregar os fixtures de disco: %s\n" % exc)
        return 1

    regras = regras_do_motor(motor)
    if regras is None:
        sys.stderr.write("erro: --print-rules do motor não é legível; a cobertura não "
                         "pode ser aferida (fail-closed)\n")
        return 1

    selecionados = [c for c in CASOS
                    if args.caso is None or args.caso in c["nome"]]

    falhas = 0
    por_regra = {}
    tmp = tempfile.mkdtemp(prefix="aisldc-selftest-")
    try:
        for c in selecionados:
            problemas = avaliar_caso(motor, tmp, c)
            veredito = "OK" if not problemas else "FALHA"
            sys.stdout.write("CASO rule=%s tipo=%s nome=%s veredito=%s\n"
                             % (c["regra"], c["tipo"], c["nome"], veredito))
            for p in problemas:
                sys.stdout.write("  detalhe: %s\n" % p)
            por_regra.setdefault(c["regra"], {"falsificante": 0, "legitimo": 0})
            por_regra[c["regra"]][c["tipo"]] += 1
            if problemas:
                falhas += 1
                if args.fail_fast:
                    break
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    sem_falsificante = sorted(r for r in regras
                              if por_regra.get(r, {}).get("falsificante", 0) == 0)
    sem_legitimo = sorted(r for r in regras
                          if por_regra.get(r, {}).get("legitimo", 0) == 0)
    orfas = sorted(r for r in por_regra if r not in regras)

    sys.stdout.write("CASOS_EXECUTADOS=%d\n"
                     % sum(v["falsificante"] + v["legitimo"]
                           for v in por_regra.values()))
    sys.stdout.write("CASOS_FALSIFICANTES=%d\n"
                     % sum(v["falsificante"] for v in por_regra.values()))
    sys.stdout.write("CASOS_LEGITIMOS=%d\n"
                     % sum(v["legitimo"] for v in por_regra.values()))
    sys.stdout.write("REGRAS_NA_TABELA=%d\n" % len(regras))
    sys.stdout.write("REGRAS_SEM_FALSIFICANTE=%s\n"
                     % (",".join(sem_falsificante) or "nenhuma"))
    sys.stdout.write("REGRAS_SEM_LEGITIMO=%s\n" % (",".join(sem_legitimo) or "nenhuma"))
    sys.stdout.write("REGRAS_ORFAS=%s\n" % (",".join(orfas) or "nenhuma"))
    sys.stdout.write("CASOS_DE_DISCO=%d\n" % de_disco)

    cobertura_ok = True
    if args.caso is None and not args.fail_fast:
        if sem_falsificante:
            cobertura_ok = False
            sys.stdout.write("FALHA cobertura: regra sem caso falsificante: %s\n"
                             % ", ".join(sem_falsificante))
        if sem_legitimo:
            cobertura_ok = False
            sys.stdout.write("FALHA cobertura: regra sem caso legítimo: %s\n"
                             % ", ".join(sem_legitimo))
        if orfas:
            cobertura_ok = False
            sys.stdout.write("FALHA cobertura: caso para regra fora da tabela RULES do "
                             "motor: %s\n" % ", ".join(orfas))

    sys.stdout.write("FALHAS=%d\n" % falhas)
    if falhas or not cobertura_ok:
        sys.stdout.write("selftest-artifacts: FAIL\n")
        return 1
    sys.stdout.write("selftest-artifacts: PASS\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
