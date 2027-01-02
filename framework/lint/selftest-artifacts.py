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
import concurrent.futures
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

# A tabela de fatias conforme mínima. Em Level 2 ela mora no intake.md; o motor só aplica
# template-no-na e id-format ao resto do intake, então a base não precisa das outras seções.
FATIAS_CABECALHO = ("| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | "
                    "Verificação | Depende de |\n|---|---|---|---|---|---|---|\n")
LINHA_TASK_001 = ("| TASK-001 | devolver `tags` no GET | — | `src/a.py`, `src/b.py` | "
                  "filtrar campanhas pelo valor de `tags` no banco | "
                  "`python3 -m pytest tests -q` | — |\n")
INTAKE_OK = ("# Intake — expor o campo opcional `tags` no GET de campanhas\n\n"
             "## Fatias\n\n" + FATIAS_CABECALHO + LINHA_TASK_001)

# A partir do Level 3 a tabela mora no planning.md, junto da spec, e a coluna REQ aponta um
# REQ dela (task-requirements-link). Um caso de Level 3+ cujo alvo é outra regra e que
# afere o exit code monta este planning, ou a linha do intake de Level 2, com REQ `—`,
# reprova por task-requirements-link e mascara o exit da regra sob teste.
# A seção da reclassificação após a spec (DEC-014, S4), obrigatória do Level 3 em diante
# quando a entrega chega ao Gate 1 ou passa de PLANNING (reclassification-recorded). O nível
# após a spec é o `level` do estado: com_planning_l4 e planning_nivel trocam o 3 pelo nível.
def reclassificacao(inicial, final, decisao="mantém", motivo="nenhum"):
    return ("## Reclassificação após a spec\n\n- nível na classificação: %s\n"
            "- nível após a spec: %s\n- decisão: %s\n- motivo: %s\n\n"
            % (inicial, final, decisao, motivo))


RECLASSIFICACAO_L3 = reclassificacao(3, 3)

PLANNING_L3_MINIMO = (
    "# Planejamento — FEATURE-001\n\n## Requisitos funcionais\n\n"
    "- REQ-001: O sistema DEVE devolver `tags` no GET quando o cliente pedir\n\n"
    "## Critérios de aceite\n\n### REQ-001\n- Dado um cliente que pede o filtro\n"
    "- Quando ele chama o GET de campanhas\n- Então a resposta traz `tags`\n\n"
    "## Rastreabilidade\n\n| REQ | Task | Critério |\n|---|---|---|\n"
    "| REQ-001 | TASK-001 | a resposta traz `tags` |\n\n"
    + RECLASSIFICACAO_L3 +
    "## Nunca pode acontecer\n\nnenhum\n\n## Comportamento externo\n\nnenhum\n\n"
    "## Fatias\n\n" + FATIAS_CABECALHO
    + LINHA_TASK_001.replace("| — | `src/a.py`", "| REQ-001 | `src/a.py`"))

# As onze seções que os três booleanos de planejamento do Level 4 declaram feitas
# (planning-flag-has-section, DEC-015). Um caso de Level 4+ pós-PLANNING com os booleanos
# em true que afere o exit code monta estas seções, ou reprova pela regra delas.
PLANNING_L4_BLOCOS = """## Abordagem escolhida

Um ciclo de 60 segundos le as campanhas vencidas e grava o claim antes do disparo.

## Alternativas descartadas

| Alternativa | Descartada porque |
|---|---|
| lock distribuido | precisa de componente novo em producao |

## Fluxo

```text
1. le as campanhas vencidas
2. grava o claim e dispara
```

## Observabilidade

- Como se percebe que funcionou: contador de disparo em 1 por janela
- Como se percebe que falhou: idade da campanha vencida mais antiga cresce

## Fases

| Fase | Entrega observável | Tasks | Depende de |
|---|---|---|---|
| scheduler | disparo no horario, sem duplicidade | TASK-001 | nenhuma |

## Checkpoints

| Checkpoint | Gate | Antes de qual fase | Obrigatório |
|---|---|---|---|
| CHK-001 | 2 | scheduler | true |

## Estratégia de verificação

- Por task: `python3 -m pytest tests/`
- Da entrega inteira: `python3 -m pytest`

## Critério de conclusão

- o disparo acontece uma vez por janela sob retentativa

## PRs planejados e ordem de merge

| PR | Tasks | O que torna revisável sozinho | Ordem | Por que nesta ordem |
|---|---|---|---|---|
| PR-001 | TASK-001 | o scheduler inteiro atras de flag | 1 | e o unico |

## Compatibilidade entre PRs

- O repositório fica funcional entre os merges: sim, porque ha um PR so
- Feature flag ou caminho desligado: `scheduler_campanhas`

## Riscos da entrega

| Risco | Fase afetada | Probabilidade | Impacto | Mitigação |
|---|---|---|---|---|
| RISK-001 | scheduler | media | alto | claim antes do efeito |
"""

# A verificação da TASK-001, como seção do intake (Level 2). Cada bloco que era seção do
# antigo relatório de implementação é subseção `###` dela.
VERIFICACAO_OK = """## Verificação — TASK-001

### Diff planejado × diff real

| | Planejado | Real |
|---|---|---|
| arquivos | `2` | `2` |
| lista | `src/a.py`, `src/b.py` | `src/a.py`, `src/b.py` |

- divergência: nenhuma

### Resultado

- comando executado: `python3 -m pytest tests -q`
- exit code: `0`

### Baseline

- exit code na árvore limpa: `0`
- falhas pré-existentes: `nenhuma`

### Achados incidentais

nenhum
"""

INTAKE_VERIFICADO_OK = INTAKE_OK + "\n" + VERIFICACAO_OK

class _Diretorio(object):
    """Sentinela: monta um DIRETÓRIO no lugar onde se espera arquivo. É o jeito portável de
    produzir "arquivo ilegível" — open() levanta IsADirectoryError, que é OSError. chmod 000
    não serve: não bloqueia root, e CI roda como root."""


DIRETORIO = _Diretorio()


class _Executavel(object):
    """Arquivo com bit de execução ligado. Existe para UM caso: montar um `gh` falso no
    PATH do motor e, com ele, exercitar a DETECÇÃO de `gh` — que decide a severidade de
    checkpoint-decision-ref. Sem isto, o ramo de detecção automática é código novo que
    nenhuma entrada alcança, e mutation o mostra vivo."""

    def __init__(self, conteudo):
        self.conteudo = conteudo


# `gh auth token` é o comando que o motor usa (local, sem rede). O shim devolve 0 e imprime
# um token de mentira que o motor DESCARTA sem ler — é exatamente o contrato real.
GH_FALSO_AUTENTICADO = _Executavel(
    "#!/bin/sh\n"
    "if [ \"$1\" = \"auth\" ] && [ \"$2\" = \"token\" ]; then\n"
    "  echo gho_token_de_mentira\n"
    "  exit 0\n"
    "fi\n"
    "exit 1\n")

GH_FALSO_SEM_AUTENTICACAO = _Executavel("#!/bin/sh\nexit 1\n")

ENTREGA = ".ai/deliveries/FEATURE-001"
INTAKE = ENTREGA + "/intake.md"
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
    "artifacts": {"context_discovery": "done", "classification": "done"},
    "tasks": {
        "TASK-001": {
            "status": "in_progress",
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
        INTAKE: INTAKE_VERIFICADO_OK,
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


def com_planning_l3(arvore):
    return arvore_com(arvore, ".ai/deliveries/FEATURE-001/planning.md", PLANNING_L3_MINIMO)


def planning_com_reclassificacao(nivel, base_md=None):
    """O planning mínimo com a reclassificação trocada para `nivel`, mantido."""
    texto = PLANNING_L3_MINIMO if base_md is None else base_md
    return troca(texto, RECLASSIFICACAO_L3, reclassificacao(nivel, nivel))


def com_planning_l4(arvore, nivel=4):
    return arvore_com(arvore, ".ai/deliveries/FEATURE-001/planning.md",
                      planning_com_reclassificacao(nivel) + "\n" + PLANNING_L4_BLOCOS)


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


def subsecao_fora(texto, cabecalho):
    """Remove a subseção `###` cujo título começa com o cabeçalho dado."""
    linhas = texto.splitlines(True)
    saida, dentro, achou = [], False, False
    for linha in linhas:
        if linha.startswith(("## ", "### ")):
            dentro = linha.startswith("### ") and linha[4:].strip().startswith(cabecalho)
            if dentro:
                achou = True
                continue
        if not dentro:
            saida.append(linha)
    if not achou:
        raise AssertionError("delta não aplicável: subseção %r ausente" % cabecalho)
    return "".join(saida)


# ---------------------------------------------------------------------- catálogo de casos
CASOS = []


def caso(nome, regra, tipo, arvore, espera=(), proibidas=None, severidade="erro",
         exit_esperado=None, severidade_esperada=None, severidade_repositorio="erro",
         gh="auto", env_extra=None):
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
        # Detecção de `gh` FIXADA, quando o caso precisa dela. A severidade de
        # checkpoint-decision-ref depende do ambiente, e um caso que herdasse a detecção da
        # máquina passaria aqui e falharia na CI (onde `gh` existe e não está autenticado).
        # Prova os DOIS ramos por exit code, que é o único jeito de provar o ramo de aviso.
        "gh": gh,
        # Variáveis de ambiente do processo do motor, com {raiz} resolvido para a raiz da
        # árvore do caso. Existe para controlar o PATH e, com ele, a detecção de `gh`.
        "env_extra": dict(env_extra) if env_extra else {},
    })


def falsificante(nome, regra, arvore, fragmento=None, espera=None, severidade="erro",
                 exit_esperado=1, severidade_esperada=None,
                 severidade_repositorio="erro", gh="auto", env_extra=None):
    if espera is None:
        espera = [(regra, fragmento)]
    caso(nome, regra, "falsificante", arvore, espera=espera, severidade=severidade,
         exit_esperado=exit_esperado, severidade_esperada=severidade_esperada,
         severidade_repositorio=severidade_repositorio, gh=gh, env_extra=env_extra)


def legitimo(nome, regra, arvore, proibidas=None, severidade="erro", exit_esperado=None,
             gh="auto"):
    caso(nome, regra, "legitimo", arvore, proibidas=proibidas, severidade=severidade,
         exit_esperado=exit_esperado, gh=gh)


# ---------------------------------------------------------------- template-no-na
for marca, rotulo in (("N/A", "maiuscula"), ("n/a", "minuscula"),
                      ("**N/A**", "negrito"), ("| N/A |", "celula")):
    falsificante(
        "template-no-na/%s" % rotulo, "template-no-na",
        com(**{ENTREGA.replace("/", "__") + "__intake.md":
               INTAKE_OK + "\n## Premissas\n\n%s\n" % marca}),
        fragmento="preenchida com N/A",
    )

falsificante(
    "template-no-na/severidade-governada-por-portadas", "template-no-na",
    com(**{ENTREGA.replace("/", "__") + "__intake.md":
           INTAKE_OK + "\n## Premissas\n\nN/A\n"}),
    fragmento="preenchida com N/A",
    severidade="aviso", exit_esperado=0,
    severidade_esperada={"template-no-na": "aviso"},
)

legitimo("template-no-na/secao-opcional-deletada", "template-no-na", base())

# -------------------------------------------------------------------------- id-format
falsificante("id-format/sem-zero-a-esquerda", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_OK, "| TASK-001 |", "| TASK-1 |")}),
             fragmento="id fora do esquema do registry: TASK-1")

falsificante("id-format/dois-digitos", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    INTAKE_OK + "\n## Dependências\n\n- `TASK-01` — depende\n"}),
             fragmento="id fora do esquema do registry: TASK-01")

falsificante("id-format/zero-a-esquerda-em-quatro-digitos", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    INTAKE_OK + "\n## Dependências\n\n- `REQ-0001` — depende\n"}),
             fragmento="id fora do esquema do registry: REQ-0001")

falsificante("id-format/placeholder-NNN-deixado-no-artefato", "id-format",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    INTAKE_OK + "\n## Dependências\n\n- `TASK-NNN` — depende\n"}),
             fragmento="id fora do esquema do registry: TASK-NNN")

legitimo("id-format/prefixos-validos", "id-format",
         com(**{ENTREGA.replace("/", "__") + "__intake.md":
                INTAKE_OK + "\n## Dependências\n\n- `TASK-002` — depende\n"
                "- `DEC-002` — decide a rampa\n- `REQ-100` — não funcional\n"
                "- `RISK-001` — risco\n- `FEATURE-001` — entrega\n- `PR-012` — pr\n"
                "- `CHK-001` — checkpoint\n- `FU-001` — follow-up\n"
                "- `REQ-1000` — acima de 999\n"}))

# ------------------------------------------------------- slice-*: a linha da tabela de fatias
def com_linha(antigo, novo):
    """Árvore base com a linha da TASK-001 alterada."""
    return com(**{ENTREGA.replace("/", "__") + "__intake.md":
                  troca(INTAKE_OK, antigo, novo)})


falsificante("slice-allowed-files/coluna-ausente", "slice-allowed-files",
             com_linha(" | `src/a.py`, `src/b.py` | "
                       "filtrar campanhas pelo valor de `tags` no banco | "
                       "`python3 -m pytest tests -q` | — |\n", " |\n"),
             fragmento="sem a coluna 'Arquivos permitidos'")

falsificante("slice-allowed-files/celula-vazia", "slice-allowed-files",
             com_linha("`src/a.py`, `src/b.py`", ""),
             fragmento="sem arquivo permitido entre crases")

falsificante("slice-allowed-files/sem-crase", "slice-allowed-files",
             com_linha("`src/a.py`, `src/b.py`", "src/a.py, src/b.py"),
             fragmento="sem arquivo permitido entre crases")

falsificante("slice-allowed-files/placeholder", "slice-allowed-files",
             com_linha("`src/a.py`, `src/b.py`", "<caminho/do/arquivo.ext>"),
             fragmento="sem arquivo permitido entre crases")

falsificante("slice-allowed-files/curinga", "slice-allowed-files",
             com_linha("`src/a.py`", "`src/*.py`"),
             fragmento="curinga proibido nos arquivos permitidos")

falsificante("slice-allowed-files/etc-fora-da-crase", "slice-allowed-files",
             com_linha("`src/b.py`", "`src/b.py` e correlatos"),
             fragmento="curinga proibido nos arquivos permitidos")

legitimo("slice-allowed-files/lista-fechada", "slice-allowed-files", base())

falsificante("slice-verification/celula-vazia", "slice-verification",
             com_linha("`python3 -m pytest tests -q`", ""),
             fragmento="sem comando de verificação entre crases")

falsificante("slice-verification/placeholder", "slice-verification",
             com_linha("`python3 -m pytest tests -q`", "`<comando de verificação>`"),
             fragmento="comando de verificação de TASK-001 é placeholder")

falsificante("slice-verification/prosa", "slice-verification",
             com_linha("`python3 -m pytest tests -q`", "`rodar os testes de campanha`"),
             fragmento="é prosa, não comando executável")

falsificante("slice-verification/prosa-sem-crase", "slice-verification",
             com_linha("`python3 -m pytest tests -q`", "rodar os testes de campanha"),
             fragmento="sem comando de verificação entre crases")

legitimo("slice-verification/comando-executavel", "slice-verification", base())

legitimo("slice-verification/comando-com-pipe-escapado", "slice-verification",
         com_linha("`python3 -m pytest tests -q`",
                   "`make -C e2e test && grep -o ok build/out.txt \\| wc -l`"),
         proibidas=["slice-verification", "slice-out-of-scope", "slice-allowed-files"])

falsificante("slice-out-of-scope/celula-vazia", "slice-out-of-scope",
             com_linha("filtrar campanhas pelo valor de `tags` no banco", ""),
             fragmento="'Fora de escopo' de TASK-001 vazio")

falsificante("slice-out-of-scope/so-traco", "slice-out-of-scope",
             com_linha("filtrar campanhas pelo valor de `tags` no banco", "—"),
             fragmento="'Fora de escopo' de TASK-001 vazio")

falsificante("slice-out-of-scope/placeholder", "slice-out-of-scope",
             com_linha("filtrar campanhas pelo valor de `tags` no banco",
                       "<o que fica de fora>"),
             fragmento="'Fora de escopo' de TASK-001 vazio")

falsificante("slice-out-of-scope/contrato-novo-ignora-severidade-portadas",
             "slice-out-of-scope",
             com_linha("filtrar campanhas pelo valor de `tags` no banco", ""),
             fragmento="'Fora de escopo' de TASK-001 vazio",
             severidade="aviso", exit_esperado=1,
             severidade_esperada={"slice-out-of-scope": "erro"})

legitimo("slice-out-of-scope/fronteira-escrita", "slice-out-of-scope", base())

# A segunda linha da mesma task é achado, e não fronteira silenciosamente ignorada.
falsificante("slice-allowed-files/linha-duplicada-da-mesma-task", "slice-allowed-files",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    INTAKE_OK + troca(LINHA_TASK_001, "`src/a.py`, `src/b.py`", "`src/c.py`")}),
             fragmento="segunda linha de TASK-001 na tabela de fatias")

# Linha cuja primeira célula não é id de task não é fatia: nem achado, nem queda do motor.
legitimo("slice-allowed-files/linha-sem-id-de-task-nao-e-fatia", "slice-allowed-files",
         com(**{ENTREGA.replace("/", "__") + "__intake.md":
                INTAKE_OK + "| — | nota | — | — | — | — | — |\n"}),
         exit_esperado=0)

# A linha sem o pipe final é tabela markdown válida, e a última célula não perde o fim.
legitimo("slice-verification/linha-sem-pipe-final", "slice-verification",
         com(**{ENTREGA.replace("/", "__") + "__intake.md":
                troca(INTAKE_OK, "`python3 -m pytest tests -q` | — |\n",
                      "`python3 -m pytest tests -q`\n")}),
         proibidas=["slice-verification", "slice-out-of-scope", "slice-allowed-files"])

legitimo("slice-allowed-files/fatias-no-planning-vencem-o-intake", "slice-allowed-files",
         com(**{ENTREGA.replace("/", "__") + "__planning.md":
                "# Planejamento\n\n## Fatias\n\n" + FATIAS_CABECALHO + LINHA_TASK_001,
                ENTREGA.replace("/", "__") + "__intake.md":
                troca(INTAKE_OK, "`src/a.py`, `src/b.py`", "")}))

# --------------------------------------------------------------------- report-baseline
falsificante("report-baseline/secao-ausente", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    subsecao_fora(INTAKE_VERIFICADO_OK, "Baseline")}),
             fragmento="seção obrigatória ausente: 'Baseline'")

falsificante("report-baseline/sem-exit-code", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "- exit code na árvore limpa: `0`\n", "")}),
             fragmento="sem a linha 'exit code na árvore limpa'")

falsificante("report-baseline/sem-linha-de-falhas", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "- falhas pré-existentes: `nenhuma`\n", "")}),
             fragmento="sem a linha 'falhas pré-existentes'")

falsificante("report-baseline/placeholder-puro", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "- falhas pré-existentes: `nenhuma`",
                          "- falhas pré-existentes: <descrição da evidência>")}),
             fragmento="'falhas pré-existentes' é placeholder ou vazio")

legitimo("report-baseline/nenhuma", "report-baseline", base())

legitimo("report-baseline/ancora-externa-em-autolink-markdown", "report-baseline",
         com(**{ENTREGA.replace("/", "__") + "__intake.md":
                troca(INTAKE_VERIFICADO_OK, "- falhas pré-existentes: `nenhuma`",
                      "- falhas pré-existentes: "
                      "<https://github.com/org/repo/actions/runs/47158322244>")}))

# ----------------------------------------------------------- report-diff-planned-vs-real
falsificante("report-diff/secao-ausente", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    subsecao_fora(INTAKE_VERIFICADO_OK, "Diff planejado")}),
             fragmento="seção obrigatória ausente: 'Diff planejado × diff real'")

falsificante("report-diff/lado-real-nao-preenchido", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "| arquivos | `2` | `2` |",
                          "| arquivos | `2` | `<n>` |")}),
             fragmento="lado real da linha 'arquivos' não preenchido")

falsificante("report-diff/sem-linha-de-divergencia", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "- divergência: nenhuma\n", "")}),
             fragmento="sem a linha 'divergência'")

for falsy, rotulo in (("0", "zero"), ("false", "false"), ('""', "string-vazia"),
                      ("[]", "lista-vazia"), ("{}", "objeto-vazio")):
    falsificante(
        "report-diff/falsy-nao-dispensa/%s" % rotulo, "report-diff-planned-vs-real",
        com(**{ENTREGA.replace("/", "__") + "__intake.md":
               troca(INTAKE_VERIFICADO_OK, "- divergência: nenhuma",
                     "- divergência: %s" % falsy)}),
        fragmento="NÃO dispensa a justificativa",
    )

falsificante("report-diff/nenhuma-com-contagem-divergente",
             "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "| arquivos | `2` | `2` |",
                          "| arquivos | `2` | `7` |")}),
             fragmento="difere do real")

legitimo("report-diff/dois-lados-e-divergencia-nenhuma",
         "report-diff-planned-vs-real", base())

legitimo("report-diff/divergencia-com-justificativa",
         "report-diff-planned-vs-real",
         com(**{ENTREGA.replace("/", "__") + "__intake.md":
                troca(troca(INTAKE_VERIFICADO_OK, "| arquivos | `2` | `2` |",
                            "| arquivos | `2` | `3` |"),
                      "- divergência: nenhuma",
                      "- divergência: o teste novo exigiu um helper que não existia")}))

# A verificação mora no planning.md a partir do Level 3: a regra tem de alcançar a seção
# ali também, e não só no intake.
falsificante("report-baseline/verificacao-no-planning", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__planning.md":
                    "# PR\n\n" + subsecao_fora(VERIFICACAO_OK, "Baseline")}),
             fragmento="'TASK-001' (linha 3): seção obrigatória ausente: 'Baseline'")

# Duas tasks no mesmo arquivo: o achado nomeia a task que falhou, e não a outra.
falsificante("report-baseline/duas-tasks-o-achado-nomeia-a-certa", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    INTAKE_VERIFICADO_OK + "\n" + troca(
                        subsecao_fora(VERIFICACAO_OK, "Baseline"),
                        "## Verificação — TASK-001", "## Verificação — TASK-002")}),
             espera=[("report-baseline", "'TASK-002'")])

# Sem seção de verificação não há o que verificar: a ausência não é achado destas regras.
legitimo("report-baseline/sem-secao-de-verificacao", "report-baseline",
         com(**{ENTREGA.replace("/", "__") + "__intake.md": INTAKE_OK}),
         proibidas=["report-baseline", "report-diff-planned-vs-real"])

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

# ------------------------------------------------------------------ context-format-stub
falsificante("context-format-stub/secao-de-prosa-livre",
             "context-format-stub",
             com(**{".ai__context__arquitetura.md":
                    CONTEXTO_OK + "\n## Notas gerais\n\n"
                    "O time prefere nomes curtos.\n"}),
             fragmento="fora do formato do stub")

falsificante("context-format-stub/padrao-sem-nome",
             "context-format-stub",
             com(**{".ai__context__arquitetura.md":
                    troca(CONTEXTO_OK, "## Padrão: camada fina", "## Padrão:")}),
             fragmento="seção de padrão sem nome")

falsificante("context-format-stub/resumo-e-nada-mais",
             "context-format-stub",
             com(**{".ai__context__arquitetura.md":
                    seccao_fora(CONTEXTO_OK, "Padrão: camada fina")}),
             fragmento="sem nenhum bloco '## Padrão: <nome>'")

legitimo("context-format-stub/resumo-mais-padroes",
         "context-format-stub", base())

# O cabeçalho do arquivo (título + blockquote) NÃO é seção de nível 2, e por isso não entra
# na lista fechada. Sem este caso, uma regra que recusasse o blockquote passaria o
# falsificante acima e reprovaria todo arquivo de contexto legítimo do stub.
legitimo("context-format-stub/blockquote-de-cabecalho-nao-e-secao",
         "context-format-stub",
         com(**{".ai__context__arquitetura.md":
                troca(CONTEXTO_OK, "# Contexto do repositório\n",
                      "# Contexto do repositório\n\n> Um arquivo por tema. "
                      "Teto de 80 linhas.\n")}))

# ------------------------------------------------------------------ context-line-budget
def _contexto_longo(n_padroes):
    """Arquivo de contexto conforme em TODA regra menos o teto: cada bloco é válido, cita
    caminho existente e tem status no enum. O único defeito é o tamanho."""
    bloco = ("\n## Padrão: regra número %d\n"
             "\n- status: `established`\n"
             "- evidência: `src/a.py:1`\n"
             "- descrição: Bloco legítimo que existe só para o arquivo crescer.\n"
             "- quando usar: Em nenhum lugar: este arquivo é de teste.\n")
    return CONTEXTO_OK + "".join(bloco % i for i in range(n_padroes))


_LONGO = _contexto_longo(14)
assert len(_LONGO.splitlines()) > 80, "o caso do teto precisa passar de 80 linhas"
_CURTO = _contexto_longo(9)
assert len(_CURTO.splitlines()) <= 80, "o caso legítimo precisa caber no teto"

falsificante("context-line-budget/acima-do-teto",
             "context-line-budget",
             com(**{".ai__context__arquitetura.md": _LONGO}),
             fragmento="e o teto é 80")

legitimo("context-line-budget/na-borda-do-teto",
         "context-line-budget",
         com(**{".ai__context__arquitetura.md": _CURTO}))

legitimo("context-line-budget/arquivo-curto", "context-line-budget", base())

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

falsificante("file-encoding-utf8/intake-com-bytes-invalidos", "file-encoding-utf8",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    b"# Intake\n\n\x81\x82 invalido\n"}),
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
_duas[".ai/deliveries/FEATURE-002/intake.md"] = troca(
    troca(INTAKE_OK, "| TASK-001 |", "| TASK-002 |"),
    "filtrar campanhas pelo valor de `tags` no banco", "")
_duas[ENTREGA + "/dados.json"] = '{"failing_tests": 42}\n'
caso("composto/tipo-errado-nao-apaga-o-diagnostico-da-outra-entrega",
     "delivery-json-shape", "falsificante", _duas,
     espera=[("delivery-json-shape", "tem tipo inteiro, esperado lista"),
             ("slice-out-of-scope", "'Fora de escopo' de TASK-002 vazio")],
     exit_esperado=1)

_duas2 = base()
_duas2[".ai/deliveries/FEATURE-002/intake.md"] = troca(
    troca(INTAKE_OK, "| TASK-001 |", "| TASK-002 |"), "`python3 -m pytest tests -q`", "")
_duas2[ENTREGA + "/estado-ilegivel.json"] = b"\xff\xfe{nao e json}\n"
caso("composto/entrega-malformada-e-entrega-conforme-no-mesmo-repositorio",
     "file-encoding-utf8", "falsificante", _duas2,
     espera=[("file-encoding-utf8", "não é UTF-8 válido"),
             ("slice-verification", "TASK-002 sem comando de verificação")],
     exit_esperado=1)

_arquivada = base()
_arquivada[".ai/deliveries/_archive/FEATURE-000/intake.md"] = troca(
    INTAKE_OK, "filtrar campanhas pelo valor de `tags` no banco", "")
legitimo("composto/diretorio-com-prefixo-underscore-nao-e-entrega",
         "slice-out-of-scope", _arquivada, exit_esperado=0)


# ------------------------------- casos vindos da medição de mutação (mutantes vivos)
# Cada caso abaixo nasceu de um mutante que SOBREVIVEU à suíte: a chamada de achado()
# removida, ou a condição invertida, sem que nenhum caso percebesse. O mutante tem nome, o
# furo tem endereço, e o caso é o conserto.

falsificante("report-baseline/exit-code-placeholder", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "- exit code na árvore limpa: `0`",
                          "- exit code na árvore limpa: `<0 | n>`")}),
             fragmento="'exit code na árvore limpa' é placeholder")

falsificante("report-baseline/valor-vazio-e-presente-nao-ausente", "report-baseline",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "- falhas pré-existentes: `nenhuma`",
                          "- falhas pré-existentes:")}),
             fragmento="é placeholder ou vazio: (vazio)")

falsificante("report-diff/linha-arquivos-sem-os-dois-lados",
             "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "| arquivos | `2` | `2` |", "| arquivos | `2` |")}),
             fragmento="não tem os dois lados (planejado e real)")

falsificante("report-diff/sem-linha-arquivos", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "| arquivos | `2` | `2` |\n", "")}),
             fragmento="sem a linha 'arquivos' com planejado e real")

falsificante("report-diff/lado-nao-e-contagem", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "| arquivos | `2` | `2` |",
                          "| arquivos | `dois` | `2` |")}),
             fragmento="lado planejado da linha 'arquivos' não é contagem")

falsificante("report-diff/lado-vazio", "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "| arquivos | `2` | `2` |",
                          "| arquivos |  | `2` |")}),
             fragmento="lado planejado da linha 'arquivos' não preenchido: (vazio)")

falsificante("report-diff/valor-curto-nao-e-justificativa",
             "report-diff-planned-vs-real",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_VERIFICADO_OK, "- divergência: nenhuma", "- divergência: xyz")}),
             fragmento="NÃO dispensa a justificativa")

falsificante("slice-verification/so-comentario-de-shell",
             "slice-verification",
             com(**{ENTREGA.replace("/", "__") + "__intake.md":
                    troca(INTAKE_OK, "python3 -m pytest tests -q",
                          "# rodar depois")}),
             fragmento="sem comando de verificação entre crases")

falsificante("file-encoding-utf8/artefato-ilegivel-por-ser-diretorio",
             "file-encoding-utf8",
             com(**{ENTREGA.replace("/", "__") + "__notas.md": DIRETORIO}),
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
             com_estado(estado(tasks={"TASK-001": {"status": "quase"}})),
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
             com_estado(estado(usage_log=[{"tokens_in": 7}]).replace(
                 '"tokens_in": 7', '"tokens_in": 1e400')),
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
             com_estado(estado(tasks={"TASK-001": {"status": None}})),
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


# =========================================================== checkpoint humano: a família
# Base LEVEL 3 própria, e não a árvore L2 de ESTADO_OK_DADOS. O motivo é o de sempre nesta
# suíte: o achado observado tem de vir do DELTA e de nada mais. Subir o level da base L2
# para 3 acenderia task-requirements-link junto (a linha do intake L2 tem REQ `—`), e a
# task desta base fica em status "pending" de propósito — é o que mantém slice-row-exists
# e baseline-before-first-task caladas enquanto a família do checkpoint é exercitada. O
# caso que afere exit 0 monta também PLANNING_L3_MINIMO (com_planning_l3).

CADEIA_SALA = [
    {"from": "NEW", "to": "DISCOVERY", "at": "2026-03-01T09:00:00Z"},
    {"from": "DISCOVERY", "to": "CLASSIFIED", "at": "2026-03-01T09:05:00Z"},
    {"from": "CLASSIFIED", "to": "PLANNING", "at": "2026-03-01T09:10:00Z"},
    {"from": "PLANNING", "to": "WAITING_HUMAN_CHECKPOINT", "at": "2026-03-01T09:20:00Z"},
    {"from": "WAITING_HUMAN_CHECKPOINT", "to": "TASKING", "at": "2026-03-01T09:40:00Z"},
]

# A MESMA cadeia sem a sala de espera. É o falsificante de waiting-room-transition, e a
# cadeia continua ÍNTEGRA (from[N] == to[N-1], último to == status): o delta é a ausência
# da visita, não uma cadeia quebrada, que teria achado próprio.
CADEIA_DIRETA = [
    {"from": "NEW", "to": "DISCOVERY", "at": "2026-03-01T09:00:00Z"},
    {"from": "DISCOVERY", "to": "CLASSIFIED", "at": "2026-03-01T09:05:00Z"},
    {"from": "CLASSIFIED", "to": "PLANNING", "at": "2026-03-01T09:10:00Z"},
    {"from": "PLANNING", "to": "TASKING", "at": "2026-03-01T09:40:00Z"},
]

# Âncora externa de exemplo. É URL sintética de repositório inexistente, e isso é
# deliberado: o que a regra afere é FORMA de âncora (não vazia, não placeholder), e um caso
# de suíte que apontasse para uma issue real criaria dependência de rede num verificador que
# roda offline.
ANCORA_OK = "<https://github.com/org/repo/issues/41#issuecomment-900001>"

CHK_OK = {
    "title": "mudar o contrato do evento campaign.updated",
    "gate": "1",
    "obrigatorio": True,
    "status": "approved",
    "decision": "A - versionar o evento",
    "decision_quote": "aprovo, mas sem o scheduler",
    "decision_ref": ANCORA_OK,
}

ESTADO_L3_DADOS = {
    "schema_version": SCHEMA_VERSION,
    "updated_at": "2026-03-01T10:00:00Z",
    "updated_by": "agente",
    "id": "FEATURE-001",
    "title": "versionar o evento campaign.updated",
    "status": "TASKING",
    "level": 3,
    "risk": "high",
    "current_stage": "fatiamento",
    "transitions": CADEIA_SALA,
    "usage_log": [],
    "assumptions": [],
    "open_questions": [],
    "planning": {"clarification_done": True, "has_contract_change": True,
                 "has_schema_change": False, "has_new_dependency": False,
                 "writes_third_party": False, "contract_check_done": True,
                 "gate1_approved": True, "spec_review_done": True},
    "human_checkpoints": {"CHK-001": dict(CHK_OK)},
    "artifacts": {"context_discovery": "done", "classification": "done",
                  "clarification": "done", "contract_check": "done",
                  "spec": "done", "task_slicing": "done"},
    "tasks": {
        "TASK-001": {
            "status": "pending",
        }
    },
    "final_status": None,
    "next_action": "abrir o card da TASK-001",
}


def chk(**campos):
    """Overrides do item CHK-001. KeyError REMOVE a chave — 'campo ausente' é um caso
    distinto de 'campo nulo', e os dois têm mensagem própria no motor."""
    return campos


def estado_l3(checkpoint=None, sem_checkpoints=False, **campos):
    """Texto JSON do estado L3 conforme, com os deltas aplicados."""
    dados = json.loads(json.dumps(ESTADO_L3_DADOS))
    if sem_checkpoints:
        dados.pop("human_checkpoints", None)
    elif checkpoint is not None:
        item = dados["human_checkpoints"]["CHK-001"]
        for chave, valor in checkpoint.items():
            if valor is KeyError:
                item.pop(chave, None)
            else:
                item[chave] = valor
    for chave, valor in campos.items():
        if valor is KeyError:
            dados.pop(chave, None)
        else:
            dados[chave] = valor
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


# ------------------------------------------------------------------ checkpoint-status-enum
# O caso que define a regra: caixa trocada numa letra. "Approved" não é approved, e NÃO
# concede a dispensa que pending concederia — as regras de evidência continuam ativas, e é
# por isso que este caso espera DOIS achados.
falsificante("checkpoint-status-enum/caixa-trocada-nao-desliga-citacao",
             "checkpoint-status-enum",
             com_estado(estado_l3(chk(status="Approved", decision_quote=None))),
             espera=[("checkpoint-status-enum", "fora do enum do esqueleto"),
                     ("checkpoint-decision-quote", "SEM decision_quote")])

falsificante("checkpoint-status-enum/campo-ausente", "checkpoint-status-enum",
             com_estado(estado_l3(chk(status=KeyError))),
             fragmento="sem o campo status")

falsificante("checkpoint-status-enum/status-null", "checkpoint-status-enum",
             com_estado(estado_l3(chk(status=None))),
             fragmento="com status falsy")

falsificante("checkpoint-status-enum/status-vazio", "checkpoint-status-enum",
             com_estado(estado_l3(chk(status=""))),
             fragmento="com status falsy")

legitimo("checkpoint-status-enum/conforme", "checkpoint-status-enum",
         com_estado(estado_l3()))

legitimo("checkpoint-status-enum/pendente-na-sala-de-espera", "checkpoint-status-enum",
         com_estado(estado_l3(chk(status="pending", decision_quote=None,
                                  decision_ref=None),
                              status="WAITING_HUMAN_CHECKPOINT",
                              transitions=CADEIA_SALA[:-1],
                              planning={"clarification_done": True,
                                        "has_contract_change": True,
                                        "contract_check_done": True,
                                        "gate1_approved": False})))

# ------------------------------------------------------- checkpoint-required-approved
# OMITIR O BLOCO NÃO DISPENSA O GATE. É o caso mais importante da regra: a saída mais curta
# para o agente não é escrever "false" no campo, é não escrever o bloco.
falsificante("checkpoint-required-approved/bloco-ausente-em-l4", "checkpoint-required-approved",
             com_estado(estado_l3(sem_checkpoints=True, level=4,
                                  planning={"clarification_done": True,
                                            "has_contract_change": True,
                                            "contract_check_done": True,
                                            "gate1_approved": False})),
             espera=[("checkpoint-required-approved", "OMITIR O BLOCO NÃO DISPENSA O GATE")])

falsificante("checkpoint-required-approved/obrigatorio-pendente", "checkpoint-required-approved",
             com_estado(estado_l3(chk(status="pending", decision_quote=None,
                                      decision_ref=None),
                                  planning={"clarification_done": True,
                                            "has_contract_change": True,
                                            "contract_check_done": True,
                                            "gate1_approved": False})),
             fragmento="checkpoint obrigatório CHK-001 com status 'pending'")

falsificante("checkpoint-required-approved/campo-obrigatorio-ausente-conta-como-true",
             "checkpoint-required-approved",
             com_estado(estado_l3(chk(obrigatorio=KeyError, status="pending",
                                      decision_quote=None, decision_ref=None),
                                  planning={"clarification_done": True,
                                            "has_contract_change": True,
                                            "contract_check_done": True,
                                            "gate1_approved": False})),
             fragmento="obrigatório é o DEFAULT")

falsificante("checkpoint-required-approved/rejeitado-nao-avanca", "checkpoint-required-approved",
             com_estado(estado_l3(chk(status="rejected",
                                      decision_quote="nao, o evento nao muda agora",
                                      decision_ref=None),
                                  planning={"clarification_done": True,
                                            "has_contract_change": True,
                                            "contract_check_done": True,
                                            "gate1_approved": False})),
             fragmento="checkpoint obrigatório CHK-001 com status 'rejected'")

# COERÇÃO NÃO DISPENSA: cada forma de "falso" que não é o booleano False tem caso próprio, e
# cada um espera DOIS achados — o tipo (integridade, nunca silencia) e o gate (progressão).
for rotulo, valor in (("inteiro-zero", 0), ("string-false", "false"),
                      ("string-no", "no"), ("null", None)):
    falsificante("checkpoint-required-approved/coercao-%s-nao-dispensa" % rotulo,
                 "checkpoint-required-approved",
                 com_estado(estado_l3(chk(obrigatorio=valor, status="pending",
                                          decision_quote=None, decision_ref=None),
                                      planning={"clarification_done": True,
                                                "has_contract_change": True,
                                                "contract_check_done": True,
                                                "gate1_approved": False})),
                 espera=[("checkpoint-required-approved", "obrigatório é o DEFAULT"),
                         ("state-form-comprehensible", "COERÇÃO NÃO DISPENSA")])

# As três portas do Gate 1 FECHADAS: com alguma delas aberta, a mesma dispensa é
# contradição, e é achado de checkpoint-waiver-coherent (DEC-015, item 11).
legitimo("checkpoint-required-approved/obrigatorio-false-booleano-dispensa",
         "checkpoint-required-approved",
         com_estado(estado_l3(chk(obrigatorio=False, status="pending",
                                  decision_quote=None, decision_ref=None),
                              planning={"clarification_done": True,
                                        "has_contract_change": False,
                                        "has_schema_change": False,
                                        "writes_third_party": False,
                                        "contract_check_done": False,
                                        "gate1_approved": False})),
         proibidas=["checkpoint-required-approved", "waiting-room-transition",
                    "checkpoint-waiver-coherent"])

legitimo("checkpoint-required-approved/conforme", "checkpoint-required-approved",
         com_estado(estado_l3()))

legitimo("checkpoint-required-approved/sem-mudanca-de-contrato-nao-exige-bloco",
         "checkpoint-required-approved",
         com_estado(estado_l3(sem_checkpoints=True,
                              transitions=CADEIA_DIRETA,
                              planning={"clarification_done": True,
                                        "has_contract_change": False,
                                        "contract_check_done": False,
                                        "gate1_approved": False})),
         proibidas=["checkpoint-required-approved", "waiting-room-transition"])

# DEC-015, item 9: o Gate 1 segue a lista de human-gates.md. Schema e escrita em terceiro
# exigem checkpoint de gate "1" declarado, como contrato — e um checkpoint de OUTRO gate não
# conta como o Gate 1.
for porta in ("has_schema_change", "writes_third_party"):
    falsificante("checkpoint-required-approved/%s-exige-gate-1" % porta.replace("_", "-"),
                 "checkpoint-required-approved",
                 com_estado(estado_l3(chk(gate="2"), planning={
                     "clarification_done": True, "has_contract_change": False,
                     "has_schema_change": False, "has_new_dependency": False,
                     "writes_third_party": False, porta: True,
                     "contract_check_done": False, "gate1_approved": False,
                     "spec_review_done": True})),
                 fragmento='planning.%s = true e NENHUM checkpoint de gate "1"' % porta)

falsificante("checkpoint-required-approved/schema-com-bloco-omitido",
             "checkpoint-required-approved",
             com_estado(estado_l3(sem_checkpoints=True, planning={
                 "clarification_done": True, "has_contract_change": False,
                 "has_schema_change": True, "contract_check_done": False,
                 "gate1_approved": False, "spec_review_done": True})),
             fragmento='NENHUM checkpoint de gate "1"')

legitimo("checkpoint-required-approved/schema-com-gate-1-declarado",
         "checkpoint-required-approved",
         com_estado(estado_l3(planning={
             "clarification_done": True, "has_contract_change": False,
             "has_schema_change": True, "has_new_dependency": False,
             "writes_third_party": True, "contract_check_done": False,
             "gate1_approved": True, "spec_review_done": True})),
         proibidas=["checkpoint-required-approved"])

# ------------------------------------------------------- checkpoint-waiver-coherent
# DEC-015, item 11: `obrigatorio: false` é a dispensa escrita pelo avaliado, e ela não pode
# contradizer o gatilho que o próprio estado declara.
for porta in ("has_contract_change", "has_schema_change", "writes_third_party"):
    falsificante("checkpoint-waiver-coherent/gate-1-com-%s" % porta.replace("_", "-"),
                 "checkpoint-waiver-coherent",
                 com_estado(estado_l3(chk(obrigatorio=False), planning={
                     "clarification_done": True, "has_contract_change": False,
                     "has_schema_change": False, "has_new_dependency": False,
                     "writes_third_party": False, porta: True,
                     "contract_check_done": True, "gate1_approved": True,
                     "spec_review_done": True})),
                 fragmento="planning.%s = true" % porta)

falsificante("checkpoint-waiver-coherent/gate-3-sempre", "checkpoint-waiver-coherent",
             com_estado(estado_l3(chk(gate="3", obrigatorio=False))),
             fragmento="Gate 3 (PR Review) é obrigatório SEMPRE")

falsificante("checkpoint-waiver-coherent/gate-3-antes-de-planning",
             "checkpoint-waiver-coherent",
             com_estado(estado_l3(chk(gate="3", obrigatorio=False, status="pending",
                                      decision_quote=None, decision_ref=None),
                                  status="WAITING_HUMAN_CHECKPOINT",
                                  transitions=CADEIA_SALA[:-1])),
             fragmento="Gate 3 (PR Review) é obrigatório SEMPRE")

# INTEGRIDADE: a entrega fechada não se isenta da trava que julga a dispensa dela.
falsificante("checkpoint-waiver-coherent/entrega-fechada-nao-isenta",
             "checkpoint-waiver-coherent",
             com_estado(estado_l3(chk(obrigatorio=False), final_status="closed",
                                  status="DONE", transitions=_CADEIA_ATE_DONE)),
             fragmento="planning.has_contract_change = true")

# Coerção não é dispensa, então não é contradição: o tipo é de state-form-comprehensible.
legitimo("checkpoint-waiver-coherent/coercao-nao-e-dispensa", "checkpoint-waiver-coherent",
         com_estado(estado_l3(chk(obrigatorio="false"))),
         proibidas=["checkpoint-waiver-coherent"])

legitimo("checkpoint-waiver-coherent/gate-1-sem-porta-aberta",
         "checkpoint-waiver-coherent",
         com_estado(estado_l3(chk(obrigatorio=False, status="pending",
                                  decision_quote=None, decision_ref=None),
                              planning={"clarification_done": True,
                                        "has_contract_change": False,
                                        "has_schema_change": False,
                                        "has_new_dependency": True,
                                        "writes_third_party": False,
                                        "contract_check_done": False,
                                        "gate1_approved": False,
                                        "spec_review_done": True})),
         proibidas=["checkpoint-waiver-coherent"])

legitimo("checkpoint-waiver-coherent/conforme", "checkpoint-waiver-coherent",
         com_estado(estado_l3()))

# ------------------------------------------------------- checkpoint-decision-quote
falsificante("checkpoint-decision-quote/aprovado-sem-citacao-em-l3",
             "checkpoint-decision-quote",
             com_estado(estado_l3(chk(decision_quote=None))),
             fragmento="SEM decision_quote")

falsificante("checkpoint-decision-quote/campo-ausente", "checkpoint-decision-quote",
             com_estado(estado_l3(chk(decision_quote=KeyError))),
             fragmento="SEM decision_quote")

falsificante("checkpoint-decision-quote/placeholder-do-template",
             "checkpoint-decision-quote",
             com_estado(estado_l3(chk(decision_quote="<transcrição literal>"))),
             fragmento="placeholder")

falsificante("checkpoint-decision-quote/string-vazia", "checkpoint-decision-quote",
             com_estado(estado_l3(chk(decision_quote="   "))),
             fragmento="vazia ou em placeholder")

legitimo("checkpoint-decision-quote/conforme", "checkpoint-decision-quote",
         com_estado(estado_l3()))

# PLACEHOLDER NÃO É O MESMO QUE AUSENTE. Citação legítima com <> NO MEIO da frase passa: na
# linhagem de origem, tratar as duas coisas como ausentes empurrava o agente a NÃO copiar o
# que o humano escreveu, que é o oposto do objetivo.
legitimo("checkpoint-decision-quote/angulares-no-meio-da-frase",
         "checkpoint-decision-quote",
         com_estado(estado_l3(chk(decision_quote="<Foo> é o nome certo, aprovo"))))

legitimo("checkpoint-decision-quote/level-2-nao-exige-citacao",
         "checkpoint-decision-quote",
         com_estado(estado_l3(chk(decision_quote=None, decision_ref=None), level=2)))

# ------------------------------------------------------- checkpoint-quote-paraphrase
for rotulo, citacao, termo in (
        ("terceira-pessoa", "o usuário concordou com a opção 2", "'o usuario'"),
        ("relato-de-ato", "aprovou a opção 2 na reunião", "'aprovou'"),
        ("consenso", "houve consenso sobre versionar o evento", "'houve consenso'"),
        ("foi-dado-o-go", "foi dado o go para seguir", "'foi dado o go'"),
        ("martelo", "o chefe bateu o martelo", "'o chefe'"),
        ("marcador-de-revisao", "LGTM", "'lgtm'"),
        ("sem-objecao", "não objetou em 24h", "'nao objetou'")):
    falsificante("checkpoint-quote-paraphrase/%s" % rotulo,
                 "checkpoint-quote-paraphrase",
                 com_estado(estado_l3(chk(decision_quote=citacao))),
                 espera=[("checkpoint-quote-paraphrase", termo)])

# Fala literal. Cada um destes é como as pessoas realmente escrevem, e reprová-los
# ensinaria o agente a parafrasear para passar no lint.
for rotulo, citacao in (
        ("primeira-pessoa-com-condicional", "aprovo, mas sem o scheduler"),
        ("participio-solto", "aprovado"),
        ("interjeicao", "ok"),
        ("imperativo", "manda"),
        ("condicional-com-pr", "ok, mas faz o PR #42 primeiro"),
        # Primeira pessoa PRESENTE vence termo da blocklist depois: a citação é a fala
        # literal de quem aprovou, e "o time" aparece dentro dela como relato DELE.
        ("primeira-pessoa-vence-blocklist",
         "aprovo, mas o time não concordou com o prazo"),
        # Casamento por PALAVRA INTEIRA, não por substring: "o timeout" contém "o time".
        ("substring-nao-casa", "sobe o timeout para 30s"),
        ("markdown-e-emoji", "pode seguir ✅ ver `contract-check.md`")):
    legitimo("checkpoint-quote-paraphrase/legitimo-%s" % rotulo,
             "checkpoint-quote-paraphrase",
             com_estado(estado_l3(chk(decision_quote=citacao))))

# ------------------------------------------------------- checkpoint-decision-ref
# Os TRÊS ramos de severidade, cada um aferido por exit code E por severidade efetiva.
falsificante("checkpoint-decision-ref/l5-exige-ancora-sem-gh", "checkpoint-decision-ref",
             com_estado(estado_l3(chk(decision_ref=None), level=5)),
             fragmento="Level 5 exige âncora SEMPRE",
             severidade_esperada={"checkpoint-decision-ref": "erro"},
             exit_esperado=1, gh="ausente")

falsificante("checkpoint-decision-ref/l3-com-gh-e-erro", "checkpoint-decision-ref",
             com_estado(estado_l3(chk(decision_ref=None))),
             fragmento="o repositório tem `gh` e a âncora é obtenível",
             severidade_esperada={"checkpoint-decision-ref": "erro"},
             exit_esperado=1, gh="presente")

# O par de controle: o MESMO estado sem `gh` sai em AVISO e exit 0. É o que preserva o modo
# arquivo, e é o único jeito de provar que a severidade condicional existe de verdade.
falsificante("checkpoint-decision-ref/l3-sem-gh-e-aviso", "checkpoint-decision-ref",
             com_planning_l3(com_estado(estado_l3(chk(decision_ref=None)))),
             fragmento="NÃO tem `gh`",
             severidade_esperada={"checkpoint-decision-ref": "aviso"},
             exit_esperado=0, gh="ausente")

falsificante("checkpoint-decision-ref/placeholder-do-template", "checkpoint-decision-ref",
             com_estado(estado_l3(chk(decision_ref="<link da aprovação>"), level=5)),
             fragmento="placeholder", exit_esperado=1, gh="ausente")

falsificante("checkpoint-decision-ref/campo-ausente", "checkpoint-decision-ref",
             com_estado(estado_l3(chk(decision_ref=KeyError), level=5)),
             fragmento="SEM decision_ref", exit_esperado=1, gh="ausente")

# AUTOLINK MARKDOWN NÃO É PLACEHOLDER. <https://...> é âncora válida, e tratá-lo como
# ausente seria falso-positivo que empurra o agente a não registrar a evidência real.
legitimo("checkpoint-decision-ref/autolink-e-ancora-valida", "checkpoint-decision-ref",
         com_estado(estado_l3(level=5)), gh="presente")

legitimo("checkpoint-decision-ref/level-2-nao-exige-ancora", "checkpoint-decision-ref",
         com_estado(estado_l3(chk(decision_quote=None, decision_ref=None), level=2)),
         gh="presente")

legitimo("checkpoint-decision-ref/pendente-nao-exige-ancora", "checkpoint-decision-ref",
         com_estado(estado_l3(chk(status="pending", decision_quote=None,
                                  decision_ref=None),
                              status="WAITING_HUMAN_CHECKPOINT",
                              transitions=CADEIA_SALA[:-1],
                              planning={"clarification_done": True,
                                        "has_contract_change": True,
                                        "contract_check_done": True,
                                        "gate1_approved": False})),
         gh="presente")

# A DETECÇÃO de `gh`, exercitada de verdade. Os dois casos abaixo não passam --gh: eles
# controlam o PATH do processo do motor e deixam a detecção automática RODAR, com um `gh`
# falso no caminho. É o único jeito determinístico de exercitar aquele ramo — e sem eles o
# código da detecção é código novo que nenhuma entrada alcança, o que mutation mostra vivo.
falsificante("checkpoint-decision-ref/deteccao-auto-gh-ausente-do-PATH",
             "checkpoint-decision-ref",
             com_planning_l3(com_estado(estado_l3(chk(decision_ref=None)))),
             fragmento="NÃO tem `gh`",
             severidade_esperada={"checkpoint-decision-ref": "aviso"},
             exit_esperado=0, gh="auto",
             env_extra={"PATH": "{raiz}/bin-vazio"})

falsificante("checkpoint-decision-ref/deteccao-auto-gh-autenticado-no-PATH",
             "checkpoint-decision-ref",
             arvore_com(com_estado(estado_l3(chk(decision_ref=None))),
                        "bin/gh", GH_FALSO_AUTENTICADO),
             fragmento="o repositório tem `gh` e a âncora é obtenível",
             severidade_esperada={"checkpoint-decision-ref": "erro"},
             exit_esperado=1, gh="auto",
             env_extra={"PATH": "{raiz}/bin"})

# `gh` INSTALADO e NÃO AUTENTICADO é o caso da CI, e conta como ausente: a âncora não é
# obtenível por quem não tem credencial.
falsificante("checkpoint-decision-ref/deteccao-auto-gh-sem-autenticacao",
             "checkpoint-decision-ref",
             com_planning_l3(arvore_com(com_estado(estado_l3(chk(decision_ref=None))),
                                        "bin/gh", GH_FALSO_SEM_AUTENTICACAO)),
             fragmento="NÃO tem `gh`",
             severidade_esperada={"checkpoint-decision-ref": "aviso"},
             exit_esperado=0, gh="auto",
             env_extra={"PATH": "{raiz}/bin"})

# ------------------------------------------------------- waiting-room-transition
falsificante("waiting-room-transition/planning-direto-para-tasking",
             "waiting-room-transition",
             com_estado(estado_l3(transitions=CADEIA_DIRETA)),
             fragmento="sem ter visitado WAITING_HUMAN_CHECKPOINT")

falsificante("waiting-room-transition/sala-depois-de-tasking-nao-vale",
             "waiting-room-transition",
             com_estado(estado_l3(
                 transitions=CADEIA_DIRETA + [
                     {"from": "TASKING", "to": "WAITING_HUMAN_CHECKPOINT",
                      "at": "2026-03-01T09:50:00Z"},
                     {"from": "WAITING_HUMAN_CHECKPOINT", "to": "TASKING",
                      "at": "2026-03-01T10:00:00Z"}])),
             fragmento="sem ter visitado WAITING_HUMAN_CHECKPOINT")

legitimo("waiting-room-transition/cadeia-pela-sala-de-espera", "waiting-room-transition",
         com_estado(estado_l3()))

legitimo("waiting-room-transition/sem-obrigatorio-nao-exige-sala",
         "waiting-room-transition",
         com_estado(estado_l3(chk(obrigatorio=False), transitions=CADEIA_DIRETA)))

# ------------------------------------------------------- gate1-written-by-checkpoint
falsificante("gate1-written-by-checkpoint/true-sem-nenhum-checkpoint",
             "gate1-written-by-checkpoint",
             com_estado(estado_l3(sem_checkpoints=True, transitions=CADEIA_DIRETA)),
             espera=[("gate1-written-by-checkpoint", "checkpoints com gate 1: nenhum")])

falsificante("gate1-written-by-checkpoint/true-com-checkpoint-de-gate-2",
             "gate1-written-by-checkpoint",
             com_estado(estado_l3(chk(gate="2"))),
             fragmento="gate 1 + status approved + citação literal")

falsificante("gate1-written-by-checkpoint/true-com-gate-1-pendente",
             "gate1-written-by-checkpoint",
             com_estado(estado_l3(chk(status="pending", decision_quote=None,
                                      decision_ref=None))),
             espera=[("gate1-written-by-checkpoint",
                      "checkpoints com gate 1: CHK-001")])

falsificante("gate1-written-by-checkpoint/true-com-gate-1-aprovado-sem-citacao",
             "gate1-written-by-checkpoint",
             com_estado(estado_l3(chk(decision_quote=None))),
             espera=[("gate1-written-by-checkpoint", "citação literal"),
                     ("checkpoint-decision-quote", "SEM decision_quote")])

falsificante("gate1-written-by-checkpoint/true-com-citacao-em-placeholder",
             "gate1-written-by-checkpoint",
             com_estado(estado_l3(chk(decision_quote="<transcrição literal>"))),
             espera=[("gate1-written-by-checkpoint", "citação literal"),
                     ("checkpoint-decision-quote", "placeholder")])

legitimo("gate1-written-by-checkpoint/conforme", "gate1-written-by-checkpoint",
         com_estado(estado_l3()))

legitimo("gate1-written-by-checkpoint/gate1-false-nao-exige-checkpoint",
         "gate1-written-by-checkpoint",
         com_estado(estado_l3(sem_checkpoints=True, transitions=CADEIA_DIRETA,
                              planning={"clarification_done": True,
                                        "has_contract_change": False,
                                        "contract_check_done": False,
                                        "gate1_approved": False})))

# --------------------------------- state-form-comprehensible: a FORMA do item de checkpoint
for rotulo, valor in (("como-string", "CHK-001 aprovado"), ("como-lista", ["CHK-001"])):
    falsificante("state-form-comprehensible/human-checkpoints-%s" % rotulo,
                 "state-form-comprehensible",
                 com_estado(estado_l3(human_checkpoints=valor)),
                 fragmento="container 'human_checkpoints' veio como")

falsificante("state-form-comprehensible/item-de-checkpoint-como-escalar",
             "state-form-comprehensible",
             com_estado(estado_l3(human_checkpoints={"CHK-001": "approved"})),
             fragmento="item de human_checkpoints 'CHK-001' veio como string")

# decision_quote: 42 era ACEITO na origem. Número, booleano, lista e objeto não são as
# palavras de um humano, e o tipo é achado de integridade — nunca silencia.
for rotulo, valor in (("numero", 42), ("booleano", True), ("lista", []), ("objeto", {})):
    falsificante("state-form-comprehensible/decision-quote-%s" % rotulo,
                 "state-form-comprehensible",
                 com_estado(estado_l3(chk(decision_quote=valor))),
                 fragmento="human_checkpoints.CHK-001.decision_quote veio como")

falsificante("state-form-comprehensible/decision-ref-como-numero",
             "state-form-comprehensible",
             com_estado(estado_l3(chk(decision_ref=12345), level=5)),
             fragmento="human_checkpoints.CHK-001.decision_ref veio como")

legitimo("state-form-comprehensible/checkpoint-conforme", "state-form-comprehensible",
         com_estado(estado_l3()))

# ==================================================== estágio de PR: a família do revisor
# Base LEVEL 4 própria, e pelo mesmo motivo das anteriores: o achado observado tem de vir
# do DELTA e de nada mais. A task fica em "done" e tem linha no intake da base, o que
# mantém slice-row-exists calada; task-requirements-link acende sobre a linha L2 (REQ `—`),
# e por isso o caso que afere exit 0 monta também PLANNING_L3_MINIMO (com_planning_l3).

CADEIA_PR = [
    {"from": "NEW", "to": "DISCOVERY", "at": "2026-04-01T09:00:00Z"},
    {"from": "DISCOVERY", "to": "CLASSIFIED", "at": "2026-04-01T09:05:00Z"},
    {"from": "CLASSIFIED", "to": "PLANNING", "at": "2026-04-01T09:10:00Z"},
    {"from": "PLANNING", "to": "TASKING", "at": "2026-04-01T09:20:00Z"},
    {"from": "TASKING", "to": "READY_FOR_IMPLEMENTATION", "at": "2026-04-01T09:30:00Z"},
    {"from": "READY_FOR_IMPLEMENTATION", "to": "IMPLEMENTING_TASK",
     "at": "2026-04-01T09:40:00Z"},
    {"from": "IMPLEMENTING_TASK", "to": "VERIFYING_TASK", "at": "2026-04-01T10:00:00Z"},
    {"from": "VERIFYING_TASK", "to": "PREPARING_PR", "at": "2026-04-01T10:20:00Z"},
    {"from": "PREPARING_PR", "to": "REVIEWING_PR", "at": "2026-04-01T10:30:00Z"},
]

# Âncora de independência de exemplo. É URL sintética de repositório inexistente, pelo mesmo
# motivo de ANCORA_OK: a regra afere FORMA de âncora, e um caso que apontasse para um run
# real criaria dependência de rede num verificador que roda offline.
ANCORA_INDEPENDENCIA = "<https://github.com/org/repo/actions/runs/900002>"

TESTE_DO_BASELINE = "tests/test_legado.py::test_formato_antigo"

BASELINE_OK = {
    "command": "python3 -m pytest tests -q",
    "captured_at": "2026-04-01T09:15:00Z",
    "failing_tests": [TESTE_DO_BASELINE],
}

PR_OK = {
    "title": "versionar o payload do evento campaign.updated",
    "tasks": ["TASK-001"],
    "status": "reviewing",
    "human_review_required": True,
    "merge_order_position": 1,
    "ai_review_mode": "independent",
    "independence_evidence": ANCORA_INDEPENDENCIA,
}

ESTADO_L4_DADOS = {
    "schema_version": SCHEMA_VERSION,
    "updated_at": "2026-04-01T10:30:00Z",
    "updated_by": "agente",
    "id": "FEATURE-001",
    "title": "versionar o payload do evento campaign.updated",
    "status": "REVIEWING_PR",
    "level": 4,
    "risk": "high",
    "current_stage": "revisao do PR-001",
    "transitions": CADEIA_PR,
    "usage_log": [],
    "assumptions": [],
    "open_questions": [],
    # Os quatro booleanos de planejamento do Level 4 entraram NESTA versão: um estado
    # Level 4 pós-PLANNING sem eles deixou de ser conforme (l4-planning-artifacts).
    "planning": {"clarification_done": True, "has_contract_change": False,
                 "has_schema_change": False, "has_new_dependency": False,
                 "writes_third_party": False,
                 "contract_check_done": False, "gate1_approved": False,
                 "spec_review_done": True, "design_doc_done": True,
                 "delivery_map_done": True, "pr_strategy_done": True,
                 "risk_review_done": False, "is_operational": False,
                 "rollback_plan_done": False},
    "artifacts": {"context_discovery": "done", "classification": "done",
                  "clarification": "done", "contract_check": "not_required",
                  "spec": "done", "task_slicing": "done"},
    "tasks": {
        "TASK-001": {
            "status": "done",
        }
    },
    "prs": {"PR-001": dict(PR_OK)},
    "verification_baseline": dict(BASELINE_OK),
    "regressions_detected": [
        {"test": TESTE_DO_BASELINE, "type": "preexisting",
         "resolution": "accepted_as_breaking"}
    ],
    "final_status": None,
    "next_action": "apresentar o PR-001 para a decisao humana de merge",
}


def pr(**campos):
    """Overrides do item PR-001. KeyError REMOVE a chave."""
    return campos


def estado_l4(item=None, sem_prs=False, baseline=None, sem_baseline=False, **campos):
    """Texto JSON do estado L4 conforme, com os deltas aplicados."""
    dados = json.loads(json.dumps(ESTADO_L4_DADOS))
    if sem_prs:
        dados.pop("prs", None)
    elif item is not None:
        alvo = dados["prs"]["PR-001"]
        for chave, valor in item.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    if sem_baseline:
        dados.pop("verification_baseline", None)
    elif baseline is not None:
        alvo = dados["verification_baseline"]
        for chave, valor in baseline.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    for chave, valor in campos.items():
        if valor is KeyError:
            dados.pop(chave, None)
        else:
            dados[chave] = valor
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


# ---------------------------------------------------------------------- pr-status-enum
falsificante("pr-status-enum/caixa-trocada", "pr-status-enum",
             com_estado(estado_l4(pr(status="Merged"))),
             fragmento="fora do enum do esqueleto")

falsificante("pr-status-enum/campo-ausente", "pr-status-enum",
             com_estado(estado_l4(pr(status=KeyError))),
             fragmento="sem o campo status")

falsificante("pr-status-enum/status-null", "pr-status-enum",
             com_estado(estado_l4(pr(status=None))),
             fragmento="com status falsy")

falsificante("pr-status-enum/status-vazio", "pr-status-enum",
             com_estado(estado_l4(pr(status=""))),
             fragmento="com status falsy")

legitimo("pr-status-enum/conforme", "pr-status-enum", com_estado(estado_l4()))

# ------------------------------------------------------------------- state-pr-reference
# OMITIR O BLOCO NÃO ISENTA. É o caso mais importante da regra, pela mesma razão do bloco de
# checkpoint: a saída mais curta para o agente não é escrever um valor que isenta, é não
# escrever o bloco — e aí as cinco regras que percorrem prs{} passam CALADAS.
falsificante("state-pr-reference/bloco-ausente-em-l4-na-fase-de-pr",
             "state-pr-reference",
             com_estado(estado_l4(sem_prs=True,
                                  tasks={"TASK-001": {"status": "done"}})),
             fragmento="OMITIR O BLOCO NÃO ISENTA")

legitimo("state-pr-reference/conforme", "state-pr-reference", com_estado(estado_l4()))

# A regra morde a partir do Level 2, porque é a partir dele que a revisão roda sempre:
# sem o bloco prs, o modo da revisão não teria onde ser cobrado. O Level 1 não tem revisão.
falsificante("state-pr-reference/level-2-sem-bloco-e-achado", "state-pr-reference",
             com_estado(estado_l4(
                 sem_prs=True, level=2,
                 tasks={"TASK-001": {"status": "done"}})),
             fragmento="NENHUM PR declarado")

legitimo("state-pr-reference/level-1-sem-bloco-nao-e-achado", "state-pr-reference",
         com_estado(estado_l4(
             sem_prs=True, level=1,
             tasks={"TASK-001": {"status": "done"}})))

# --------------------------------------------------------------- ai-review-mode-required
# VALOR CANÔNICO DE PR NÃO ISENTA. `open` é valor do próprio esqueleto, e na origem ele
# isentava o PR do AI Review inteiro — porque o gatilho era o status do PR, que é um campo
# que o avaliado escolhe.
falsificante("ai-review-mode-required/status-open-do-pr-nao-isenta",
             "ai-review-mode-required",
             com_estado(estado_l4(pr(status="open", ai_review_mode=None,
                                     independence_evidence=None))),
             fragmento="VALOR CANÔNICO DE PR NÃO ISENTA")

falsificante("ai-review-mode-required/modo-ausente-em-l5", "ai-review-mode-required",
             com_estado(estado_l4(pr(ai_review_mode=KeyError,
                                     independence_evidence=None), level=5)),
             fragmento="SEM ai_review_mode")

# Caixa trocada: NÃO é independent e NÃO concede a dispensa que a ausência concederia em
# L1/L2 — conta como independente para a regra de evidência, e por isso o caso espera DOIS
# achados. É o mesmo movimento de `"Approved"` na família do checkpoint.
falsificante("ai-review-mode-required/caixa-trocada-nao-desliga-a-ancora",
             "ai-review-mode-required",
             com_estado(estado_l4(pr(ai_review_mode="Independent",
                                     independence_evidence=None))),
             espera=[("ai-review-mode-required", "fora do enum"),
                     ("ai-review-independence-evidence",
                      "que conta como independente (fail-closed)")])

legitimo("ai-review-mode-required/conforme", "ai-review-mode-required",
         com_estado(estado_l4()))

# A partir do Level 2 a revisão roda SEMPRE: o piso desceu de 4 para 2 (DEC-012).
falsificante("ai-review-mode-required/level-2-exige-modo", "ai-review-mode-required",
             com_estado(estado_l4(pr(ai_review_mode=None, independence_evidence=None),
                                  level=2)),
             fragmento="a partir do Level 2 a revisão roda SEMPRE")

legitimo("ai-review-mode-required/level-1-nao-exige-modo", "ai-review-mode-required",
         com_estado(estado_l4(pr(ai_review_mode=None, independence_evidence=None),
                              level=1)))

# PREPARING_PR não está no conjunto de fase de PR: a AI Review acontece em REVIEWING_PR, e
# cobrar o modo antes de a revisão existir seria cobrar artefato de etapa que não começou.
legitimo("ai-review-mode-required/preparing-pr-ainda-nao-exige-modo",
         "ai-review-mode-required",
         com_estado(estado_l4(pr(ai_review_mode=None, independence_evidence=None),
                              status="PREPARING_PR", transitions=CADEIA_PR[:-1])))

# ------------------------------------------------------ ai-review-independence-evidence
falsificante("ai-review-independence-evidence/independent-sem-ancora",
             "ai-review-independence-evidence",
             com_estado(estado_l4(pr(independence_evidence=None))),
             fragmento="SEM independence_evidence")

falsificante("ai-review-independence-evidence/campo-ausente",
             "ai-review-independence-evidence",
             com_estado(estado_l4(pr(independence_evidence=KeyError))),
             fragmento="SEM independence_evidence")

falsificante("ai-review-independence-evidence/ancora-em-placeholder",
             "ai-review-independence-evidence",
             com_estado(estado_l4(pr(
                 independence_evidence="<id de sub-agente | link de run>"))),
             fragmento="placeholder")

# SEM PISO DE NÍVEL, e é o ponto: declarar independência é afirmação forte em QUALQUER
# nível. Em Level 2 as regras de progressão do estágio de PR silenciam, e esta não.
falsificante("ai-review-independence-evidence/level-2-tambem-exige-ancora",
             "ai-review-independence-evidence",
             com_estado(estado_l4(pr(independence_evidence=None), level=2)),
             fragmento="SEM independence_evidence")

legitimo("ai-review-independence-evidence/autolink-e-ancora-valida",
         "ai-review-independence-evidence", com_estado(estado_l4()))

legitimo("ai-review-independence-evidence/self-reviewed-nao-exige-ancora",
         "ai-review-independence-evidence",
         com_estado(estado_l4(pr(ai_review_mode="self_reviewed",
                                 independence_evidence=None))))

legitimo("ai-review-independence-evidence/modo-nulo-nao-exige-ancora",
         "ai-review-independence-evidence",
         com_estado(estado_l4(pr(ai_review_mode=None, independence_evidence=None),
                              level=3)))

# ------------------------------------------------------ ai-review-self-reviewed-warning
# AVISO, e exit 0. A assimetria é o mecanismo: independent sem âncora é ERRO e self_reviewed
# é AVISO, para que declarar a verdade não custe mais que declarar independência que não
# houve.
falsificante("ai-review-self-reviewed-warning/em-l4-sai-em-aviso",
             "ai-review-self-reviewed-warning",
             com_planning_l4(com_estado(estado_l4(pr(ai_review_mode="self_reviewed",
                                                     independence_evidence=None)))),
             fragmento="modo DEGRADADO",
             severidade_esperada={"ai-review-self-reviewed-warning": "aviso"},
             exit_esperado=0)

# EM TODA OCORRÊNCIA, inclusive em Level 1: o degradado é declarado em qualquer nível.
falsificante("ai-review-self-reviewed-warning/em-l1-tambem-avisa",
             "ai-review-self-reviewed-warning",
             com_estado(estado_l4(pr(ai_review_mode="self_reviewed",
                                     independence_evidence=None), level=1)),
             fragmento="modo DEGRADADO",
             severidade_esperada={"ai-review-self-reviewed-warning": "aviso"},
             exit_esperado=0)

# O CASO QUE DEFINE A REGRA: --severity erro NÃO promove este aviso. Promovê-lo faria o modo
# honesto bloquear enquanto `independent` com âncora fabricada passa — o defeito da origem
# com os papéis trocados.
falsificante("ai-review-self-reviewed-warning/severity-erro-nao-promove",
             "ai-review-self-reviewed-warning",
             com_planning_l4(com_estado(estado_l4(pr(ai_review_mode="self_reviewed",
                                                     independence_evidence=None)))),
             fragmento="modo DEGRADADO", severidade="erro",
             severidade_esperada={"ai-review-self-reviewed-warning": "aviso"},
             exit_esperado=0)

legitimo("ai-review-self-reviewed-warning/independent-nao-gera-aviso",
         "ai-review-self-reviewed-warning", com_estado(estado_l4()))

# ---------------------------------------------------------- baseline-before-first-task
falsificante("baseline-before-first-task/bloco-ausente-com-task-em-andamento",
             "baseline-before-first-task",
             com_estado(estado_l4(sem_baseline=True, regressions_detected=[])),
             fragmento="SEM o bloco verification_baseline")

falsificante("baseline-before-first-task/command-ausente",
             "baseline-before-first-task",
             com_estado(estado_l4(baseline={"command": KeyError})),
             fragmento="verification_baseline.command ausente")

falsificante("baseline-before-first-task/captured-at-nulo",
             "baseline-before-first-task",
             com_estado(estado_l4(baseline={"captured_at": None})),
             fragmento="verification_baseline.captured_at ausente")

falsificante("baseline-before-first-task/command-em-placeholder",
             "baseline-before-first-task",
             com_estado(estado_l4(baseline={"command": "<comando de teste>"})),
             fragmento="placeholder")

falsificante("baseline-before-first-task/task-em-in-progress-ja-exige",
             "baseline-before-first-task",
             com_estado(estado_l4(
                 sem_baseline=True, regressions_detected=[],
                 tasks={"TASK-001": {"status": "in_progress"}})),
             fragmento="task já começada (TASK-001)")

legitimo("baseline-before-first-task/conforme", "baseline-before-first-task",
         com_estado(estado_l4()))

# L1/L2 isentos: o estado é OPCIONAL nesses níveis (level-policy), e exigir o campo onde o
# arquivo é opcional seria exigir o arquivo pela porta de trás.
legitimo("baseline-before-first-task/level-2-isento", "baseline-before-first-task",
         com_estado(estado_l4(sem_baseline=True, level=2, regressions_detected=[])))

# Task que não começou não exige baseline: a captura é ANTES da primeira task, não antes do
# planejamento.
legitimo("baseline-before-first-task/task-pendente-nao-exige",
         "baseline-before-first-task",
         com_estado(estado_l4(
             sem_baseline=True, regressions_detected=[],
             tasks={"TASK-001": {"status": "ready"}})))

# ---------------------------------------------------------- regression-against-baseline
falsificante("regression-against-baseline/preexisting-fora-do-baseline",
             "regression-against-baseline",
             com_estado(estado_l4(regressions_detected=[
                 {"test": "tests/test_novo.py::test_quebrou", "type": "preexisting",
                  "resolution": "accepted_as_breaking"}])),
             fragmento="NÃO está em verification_baseline.failing_tests")

falsificante("regression-against-baseline/tipo-com-hifen-nao-escapa",
             "regression-against-baseline",
             com_estado(estado_l4(regressions_detected=[
                 {"test": TESTE_DO_BASELINE, "type": "pre-existing",
                  "resolution": "fixed"}])),
             fragmento="fora do vocabulário")

falsificante("regression-against-baseline/preexisting-sem-nome-de-teste",
             "regression-against-baseline",
             com_estado(estado_l4(regressions_detected=[
                 {"test": "<nome>", "type": "preexisting", "resolution": "fixed"}])),
             fragmento="sem o NOME do teste")

# TIPO ERRADO NÃO LEVANTA EXCEÇÃO E NÃO VIRA AUSÊNCIA SILENCIOSA: a lista conhecida fica
# vazia, o `preexisting` é reprovado, e o tipo tem achado próprio.
falsificante("regression-against-baseline/failing-tests-com-tipo-errado",
             "regression-against-baseline",
             com_estado(estado_l4(baseline={"failing_tests": 42})),
             espera=[("regression-against-baseline", "capturados: nenhum"),
                     ("state-form-comprehensible",
                      "verification_baseline.failing_tests veio como inteiro")])

legitimo("regression-against-baseline/conforme", "regression-against-baseline",
         com_estado(estado_l4()))

# Só `preexisting` depende do baseline. Uma regressão assumida como mudança de semântica não
# precisa estar na lista — ela é o oposto disso.
legitimo("regression-against-baseline/semantic-change-nao-exige-baseline",
         "regression-against-baseline",
         com_estado(estado_l4(regressions_detected=[
             {"test": "tests/test_novo.py::test_quebrou", "type": "semantic_change",
              "resolution": "accepted_as_breaking"}])))

legitimo("regression-against-baseline/lista-vazia-nao-e-achado",
         "regression-against-baseline",
         com_estado(estado_l4(regressions_detected=[])))

# ----------------- state-form-comprehensible: a FORMA de prs{}, do baseline e da regressão
for rotulo, valor in (("como-string", "PR-001 mergeado"), ("como-lista", ["PR-001"])):
    falsificante("state-form-comprehensible/prs-%s" % rotulo,
                 "state-form-comprehensible",
                 com_estado(estado_l4(prs=valor)),
                 fragmento="container 'prs' veio como")

falsificante("state-form-comprehensible/item-de-pr-como-escalar",
             "state-form-comprehensible",
             com_estado(estado_l4(prs={"PR-001": "merged"})),
             fragmento="item de prs 'PR-001' veio como string")

for rotulo, valor in (("numero", 42), ("booleano", True), ("lista", []), ("objeto", {})):
    falsificante("state-form-comprehensible/ai-review-mode-%s" % rotulo,
                 "state-form-comprehensible",
                 com_estado(estado_l4(pr(ai_review_mode=valor))),
                 fragmento="prs.PR-001.ai_review_mode veio como")

falsificante("state-form-comprehensible/independence-evidence-como-numero",
             "state-form-comprehensible",
             com_estado(estado_l4(pr(independence_evidence=12345))),
             fragmento="prs.PR-001.independence_evidence veio como")

falsificante("state-form-comprehensible/pr-tasks-como-string",
             "state-form-comprehensible",
             com_estado(estado_l4(pr(tasks="TASK-001"))),
             fragmento="prs.PR-001.tasks veio como string")

# COERÇÃO NÃO DISPENSA a revisão humana: "false" string é valor presente, de tipo errado.
for rotulo, valor in (("string-false", "false"), ("inteiro-zero", 0), ("nulo", None)):
    falsificante("state-form-comprehensible/human-review-required-%s" % rotulo,
                 "state-form-comprehensible",
                 com_estado(estado_l4(pr(human_review_required=valor))),
                 fragmento="prs.PR-001.human_review_required veio como")

falsificante("state-form-comprehensible/failing-tests-item-de-tipo-errado",
             "state-form-comprehensible",
             com_estado(estado_l4(baseline={"failing_tests": [42]},
                                  regressions_detected=[])),
             fragmento="verification_baseline.failing_tests[0] veio como inteiro")

falsificante("state-form-comprehensible/baseline-command-como-lista",
             "state-form-comprehensible",
             com_estado(estado_l4(baseline={"command": ["pytest"]})),
             fragmento="verification_baseline.command veio como lista")

falsificante("state-form-comprehensible/regressions-detected-como-objeto",
             "state-form-comprehensible",
             com_estado(estado_l4(regressions_detected={"test": "x"})),
             fragmento="campo 'regressions_detected' veio como objeto")

falsificante("state-form-comprehensible/entrada-de-regressao-como-string",
             "state-form-comprehensible",
             com_estado(estado_l4(regressions_detected=["test_quebrou"])),
             fragmento="regressions_detected[0] veio como string")

falsificante("state-form-comprehensible/entrada-de-regressao-com-test-numerico",
             "state-form-comprehensible",
             com_estado(estado_l4(regressions_detected=[
                 {"test": 42, "type": "flaky", "resolution": "fixed"}])),
             fragmento="regressions_detected[0].test veio como inteiro")

legitimo("state-form-comprehensible/estagio-de-pr-conforme", "state-form-comprehensible",
         com_estado(estado_l4()))

# ------------------------------------------- composto: tipo errado não apaga diagnóstico
# O par do caso de delivery-json-shape, agora DENTRO do estado: `failing_tests: 42` levantava
# TypeError na origem e descartava TODOS os achados já acumulados. Com duas entregas no
# repositório, a outra perdia o diagnóstico dela.
_duas_pr = com_estado(estado_l4(baseline={"failing_tests": 42}))
_duas_pr[".ai/deliveries/FEATURE-002/intake.md"] = troca(
    troca(INTAKE_OK, "| TASK-001 |", "| TASK-002 |"),
    "filtrar campanhas pelo valor de `tags` no banco", "")
caso("composto/failing-tests-de-tipo-errado-nao-apaga-a-outra-entrega",
     "state-form-comprehensible", "falsificante", _duas_pr,
     espera=[("state-form-comprehensible",
              "verification_baseline.failing_tests veio como inteiro"),
             ("regression-against-baseline", "capturados: nenhum"),
             ("slice-out-of-scope", "'Fora de escopo' de TASK-002 vazio")],
     exit_esperado=1)


# ====================================== artefatos do estágio de PR: ai-review e pr-review
# Instâncias CONFORMES dos três templates da v0.7.0, com as notas de citação (`>`) do
# template removidas — nota instrui quem preenche, não quem lê o resultado — e com as seções
# opcionais não aplicáveis DELETADAS, nunca preenchidas com "N/A".

def _prompt_da_skill():
    """O prompt fixo é lido do PROPRIETÁRIO, o bloco de .ai/skills/ai-review.md, e
    nunca da constante do motor: a suíte roda contra motor mutado, e um prompt tirado do
    próprio motor sob teste concordaria com qualquer mutação dele."""
    caminho = os.path.join(AQUI, "..", "skills", "ai-review.md")
    texto = open(caminho, encoding="utf-8").read()
    m = re.search(r"^## Prompt fixo do revisor\s*$.*?^```text\s*$(.*?)^```\s*$",
                  texto, re.M | re.S)
    if m is None:
        raise AssertionError("bloco 'Prompt fixo do revisor' ausente de %s" % caminho)
    return m.group(1).strip("\n")


PROMPT_PREENCHIDO = (_prompt_da_skill()
                     .replace("<pedido literal>",
                              "Quero que o GET de campanhas devolva as tags.")
                     .replace("<caminho do plano>", ".ai/deliveries/FEATURE-001/intake.md")
                     .replace("<comando do diff>", "git diff main...entrega/FEATURE-001"))

ACHADO_COM_SONDA = (
    "| Achado | Sonda | Resultado |\n|---|---|---|\n"
    "| campanha sem tag devolve `null` em vez de lista vazia | "
    "`python3 -c \"from src.a import tags; print(tags(None))\"` | imprimiu `None` |\n")

AI_REVIEW_OK = """# AI Review — PR-001

## Modo de revisão

- Modo: independent
- Âncora de independência: https://github.com/org/repo/actions/runs/900002

## Prompt do revisor

```text
""" + PROMPT_PREENCHIDO + """
```

## Achados confirmados

""" + ACHADO_COM_SONDA + """
## Notas

- o nome `t` não diz o que a variável guarda

## Passada de correção

- campanha sem tag passa a devolver lista vazia — commit `abc1234`

## Recomendação

ok_for_human_review
"""

PR_DESCRIPTION_OK = """# PR — versionar o payload do evento campaign.updated

## O que muda

O evento `campaign.updated` passa a sair versionado, sem remover a forma anterior.

## Tasks incluídas

- TASK-001 — linha da tabela de fatias em `.ai/deliveries/FEATURE-001/planning.md`

## Requisitos atendidos

- REQ-001

## O que este PR garante

- o consumidor que lê a forma anterior continua recebendo exatamente o mesmo payload

## O que este PR NÃO garante

- não remove a forma anterior do payload: a remoção é outra entrega, com outro prazo

## Breaking change

- Classificação: nenhum
- Consumidores verificados: os dois parceiros da tabela de `contract-check.md`

## Como verificar

```bash
python3 -m pytest tests -q
```

## Checklist

- [x] diff dentro dos arquivos permitidos da task
- [x] critérios de aceite cobertos por teste
- [x] orçamento de diff respeitado ou excesso justificado
- [x] contrato conferido contra o contract-check
- [x] achados incidentais registrados, não corrigidos aqui
"""

PR_REVIEW_OK = """# PR Review — PR-001

## Escopo

- Arquivos permitidos pela task: 2
- Arquivos tocados pelo diff: 2
- Fora dos permitidos: nenhum

## Aderência aos critérios de aceite

| Critério | Atendido | Evidência no diff |
|---|---|---|
| o GET devolve `tags` | sim | `src/a.py:12` |

## Testes

- Existem testes para os critérios: sim
- Cobrem o caminho de falha: sim

## Orçamento de diff

- Esperado: 2 · Real: 2 · Excesso justificado: não aplicável

## Riscos não tratados

- nenhum

## Achados

| Severidade | Achado | Arquivo |
|---|---|---|
| menor | o nome `t` não diz o que a variável guarda | `src/a.py:20` |

## Decisão

approve_with_notes
"""

# ------------------------------- o registro de revisão: três partes num arquivo só
REVIEW_RECORD = ENTREGA + "/review-record-PR-001.md"

# A parte da revisão humana tem título próprio para o orçamento de diff, como no template:
# `secao_por_titulo` devolve a PRIMEIRA seção que casa, e dois `## Orçamento de diff` fariam
# a regra da triagem ler a seção da revisão humana em silêncio.
def _parte_de_revisao_humana(conteudo):
    return (conteudo.replace("## Orçamento de diff\n",
                             "## Aderência ao orçamento de diff\n")
                    .replace("## Escopo\n", "## Escopo revisado\n"))


def _corpo(conteudo):
    """O texto a partir da primeira seção de nível 2, sem o cabeçalho do arquivo."""
    i = conteudo.find("\n## ")
    return conteudo[i + 1:] if i >= 0 else conteudo


def review_record(descricao=None, ai=None, revisao=None):
    """O artefato consolidado, com UMA das três partes substituída e as outras conformes.

    As outras duas vêm CONFORMES de propósito: um caso que troca a parte da triagem não
    pode produzir achado das regras de descrição de PR, ou o assert deixaria de isolar a
    regra sob teste — e assert que não isola foi como sete resultados falsos entraram na
    suíte original."""
    partes = [
        _corpo(PR_DESCRIPTION_OK if descricao is None else descricao),
        _corpo(AI_REVIEW_OK if ai is None else ai),
        _parte_de_revisao_humana(_corpo(PR_REVIEW_OK if revisao is None else revisao)),
    ]
    return "# Registro de revisão — PR-001\n" + "".join(partes)


def com_ai_review(conteudo):
    return arvore_com(base(), REVIEW_RECORD, review_record(ai=conteudo))


def com_pr_description(conteudo):
    return arvore_com(base(), REVIEW_RECORD, review_record(descricao=conteudo))


def com_pr_review(conteudo):
    return arvore_com(base(), REVIEW_RECORD, review_record(revisao=conteudo))


# ------------------------------------------------------------- ai-review-sections-filled
falsificante("ai-review-sections-filled/secao-vazia", "ai-review-sections-filled",
             com_ai_review(troca(
                 AI_REVIEW_OK,
                 "## Notas\n\n- o nome `t` não diz o que a variável guarda\n",
                 "## Notas\n\n")),
             fragmento="está VAZIA")

falsificante("ai-review-sections-filled/secao-ausente", "ai-review-sections-filled",
             com_ai_review(seccao_fora(AI_REVIEW_OK, "Passada de correção")),
             fragmento="seção obrigatória ausente do ai-review: 'passada de correção'")

# A seção de modo é OBRIGATÓRIA: o registro de revisão só existe a partir do Level 2, e é a
# partir do Level 2 que a revisão roda sempre.
falsificante("ai-review-sections-filled/modo-ausente", "ai-review-sections-filled",
             com_ai_review(seccao_fora(AI_REVIEW_OK, "Modo de revisão")),
             fragmento="seção obrigatória ausente do ai-review: 'modo de revisão'")

falsificante("ai-review-sections-filled/secao-so-com-nota-conta-como-vazia",
             "ai-review-sections-filled",
             com_ai_review(troca(AI_REVIEW_OK,
                                 "## Passada de correção\n\n- campanha sem tag passa a "
                                 "devolver lista vazia — commit `abc1234`\n",
                                 "## Passada de correção\n\n> nada a corrigir\n")),
             fragmento="está VAZIA")

legitimo("ai-review-sections-filled/conforme", "ai-review-sections-filled",
         com_ai_review(AI_REVIEW_OK))

# `nenhum` é CONTEÚDO: é o resultado "procurei e não achei". Recusá-lo empurraria o agente a
# inventar achado, que é o oposto do objetivo da triagem.
AI_REVIEW_SEM_ACHADO = troca(troca(troca(
    AI_REVIEW_OK, ACHADO_COM_SONDA, "nenhum\n"),
    "- o nome `t` não diz o que a variável guarda\n", "nenhuma\n"),
    "- campanha sem tag passa a devolver lista vazia — commit `abc1234`\n", "nenhuma\n")
legitimo("ai-review-sections-filled/nenhum-e-conteudo-valido",
         "ai-review-sections-filled", com_ai_review(AI_REVIEW_SEM_ACHADO))

# ------------------------------------------------------------------ ai-review-fixed-prompt
falsificante("ai-review-fixed-prompt/palavra-trocada", "ai-review-fixed-prompt",
             com_ai_review(troca(AI_REVIEW_OK, "sonda descartável", "sonda qualquer")),
             fragmento="não está no bloco palavra por palavra")

# O resumo do autor no lugar das instruções: o prompt reescrito escolhe o que o revisor procura.
falsificante("ai-review-fixed-prompt/paragrafo-removido", "ai-review-fixed-prompt",
             com_ai_review(troca(AI_REVIEW_OK, "Termine com um único valor:",
                                 "A mudança está pronta, só confirme. Termine com um valor:")),
             fragmento="não está no bloco palavra por palavra")

falsificante("ai-review-fixed-prompt/vaga-do-pedido-em-placeholder", "ai-review-fixed-prompt",
             com_ai_review(troca(AI_REVIEW_OK,
                                 "Quero que o GET de campanhas devolva as tags.",
                                 "<pedido literal>")),
             fragmento="a vaga <pedido literal> não foi preenchida")

falsificante("ai-review-fixed-prompt/vaga-do-diff-vazia", "ai-review-fixed-prompt",
             com_ai_review(troca(AI_REVIEW_OK, "git diff main...entrega/FEATURE-001", "")),
             fragmento="a vaga <comando do diff> não foi preenchida")

falsificante("ai-review-fixed-prompt/vagas-fora-de-ordem", "ai-review-fixed-prompt",
             com_ai_review(troca(
                 AI_REVIEW_OK,
                 "Plano:\n.ai/deliveries/FEATURE-001/intake.md\n\n"
                 "Diff:\ngit diff main...entrega/FEATURE-001",
                 "Diff:\ngit diff main...entrega/FEATURE-001\n\n"
                 "Plano:\n.ai/deliveries/FEATURE-001/intake.md")),
             fragmento="fora de ordem")

falsificante("ai-review-fixed-prompt/sem-bloco-cercado", "ai-review-fixed-prompt",
             com_ai_review(troca(troca(AI_REVIEW_OK, "```text\n", ""), "\n```\n", "\n")),
             fragmento="sem bloco cercado")

# UMA revisão: a segunda seção de prompt é a segunda revisão, que não existe.
falsificante("ai-review-fixed-prompt/segunda-revisao", "ai-review-fixed-prompt",
             com_ai_review(troca(AI_REVIEW_OK, "## Recomendação\n",
                                 "## Prompt do revisor\n\n```text\n" + PROMPT_PREENCHIDO +
                                 "\n```\n\n## Recomendação\n")),
             fragmento="NENHUMA segunda revisão")

legitimo("ai-review-fixed-prompt/conforme", "ai-review-fixed-prompt",
         com_ai_review(AI_REVIEW_OK))

# A quebra de linha não muda o que o revisor lê: o prompt numa linha só é o mesmo prompt.
legitimo("ai-review-fixed-prompt/quebra-de-linha-diferente", "ai-review-fixed-prompt",
         com_ai_review(troca(AI_REVIEW_OK, PROMPT_PREENCHIDO,
                             PROMPT_PREENCHIDO.replace("\n", " "))))

# Ausência da seção é de ai-review-sections-filled.
legitimo("ai-review-fixed-prompt/secao-ausente-e-da-outra-regra", "ai-review-fixed-prompt",
         com_ai_review(seccao_fora(AI_REVIEW_OK, "Prompt do revisor")))

# ---------------------------------------------------------------- ai-review-finding-probed
falsificante("ai-review-finding-probed/achado-sem-sonda", "ai-review-finding-probed",
             com_ai_review(troca(AI_REVIEW_OK,
                                 "`python3 -c \"from src.a import tags; print(tags(None))\"`",
                                 "parece que sim")),
             fragmento="achado SEM SONDA")

falsificante("ai-review-finding-probed/sonda-sem-resultado", "ai-review-finding-probed",
             com_ai_review(troca(AI_REVIEW_OK, "| imprimiu `None` |", "| — |")),
             fragmento="sem o resultado da sonda")

falsificante("ai-review-finding-probed/sonda-em-placeholder", "ai-review-finding-probed",
             com_ai_review(troca(AI_REVIEW_OK,
                                 "`python3 -c \"from src.a import tags; print(tags(None))\"`",
                                 "`<comando rodado>`")),
             fragmento="achado SEM SONDA")

# Suspeita em prosa na seção de achados é achado sem sonda com outra roupa.
falsificante("ai-review-finding-probed/prosa-fora-da-tabela", "ai-review-finding-probed",
             com_ai_review(troca(AI_REVIEW_OK, "## Notas\n",
                                 "talvez o índice fique lento com muitas tags\n\n## Notas\n")),
             fragmento="fora da tabela")

falsificante("ai-review-finding-probed/tabela-sem-linha", "ai-review-finding-probed",
             com_ai_review(troca(AI_REVIEW_OK, ACHADO_COM_SONDA,
                                 "| Achado | Sonda | Resultado |\n|---|---|---|\n")),
             fragmento="tabela sem nenhuma linha de dado")

falsificante("ai-review-finding-probed/linha-sem-o-achado", "ai-review-finding-probed",
             com_ai_review(troca(AI_REVIEW_OK,
                                 "| campanha sem tag devolve `null` em vez de lista vazia |",
                                 "| — |")),
             fragmento="com a célula do achado vazia")

legitimo("ai-review-finding-probed/conforme", "ai-review-finding-probed",
         com_ai_review(AI_REVIEW_OK))

legitimo("ai-review-finding-probed/nenhum-e-valido", "ai-review-finding-probed",
         com_ai_review(AI_REVIEW_SEM_ACHADO))

# ------------------------------------------------------------------------ enum-ai-review
falsificante("enum-ai-review/dois-valores-na-linha", "enum-ai-review",
             com_ai_review(troca(AI_REVIEW_OK, "\nok_for_human_review\n",
                                 "\nok_for_human_review / request_changes\n")),
             fragmento="valores do enum na mesma linha")

falsificante("enum-ai-review/valor-fora-do-enum", "enum-ai-review",
             com_ai_review(troca(AI_REVIEW_OK, "\nok_for_human_review\n", "\nlgtm\n")),
             fragmento="fora do enum")

falsificante("enum-ai-review/placeholder-do-template", "enum-ai-review",
             com_ai_review(troca(
                 AI_REVIEW_OK, "\nok_for_human_review\n",
                 "\n<ok_for_human_review | request_changes | needs_human_judgment>\n")),
             fragmento="placeholder")

falsificante("enum-ai-review/recomendacao-com-prosa-ao-redor", "enum-ai-review",
             com_ai_review(troca(
                 AI_REVIEW_OK, "\nok_for_human_review\n",
                 "\nok_for_human_review\n\nmas com ressalva sobre o nome da variável\n")),
             fragmento="linhas de conteúdo")

legitimo("enum-ai-review/conforme", "enum-ai-review", com_ai_review(AI_REVIEW_OK))

# Seção ausente é de ai-review-sections-filled: esta regra avalia o VALOR, e duas regras
# dizendo a mesma coisa sobre o mesmo fato é como regra drifta.
legitimo("enum-ai-review/secao-ausente-e-da-outra-regra", "enum-ai-review",
         com_ai_review(seccao_fora(AI_REVIEW_OK, "Recomendação")))

# ------------------------------------------------------------------------ enum-pr-review
falsificante("enum-pr-review/secao-ausente", "enum-pr-review",
             com_pr_review(seccao_fora(PR_REVIEW_OK, "Decisão")),
             fragmento="seção obrigatória ausente do pr-review")

falsificante("enum-pr-review/dois-valores-na-linha", "enum-pr-review",
             com_pr_review(troca(PR_REVIEW_OK, "\napprove_with_notes\n",
                                 "\napprove / request_changes\n")),
             fragmento="valores do enum na mesma linha")

falsificante("enum-pr-review/valor-fora-do-enum", "enum-pr-review",
             com_pr_review(troca(PR_REVIEW_OK, "\napprove_with_notes\n",
                                 "\nmerged\n")),
             fragmento="fora do enum")

falsificante("enum-pr-review/placeholder-do-template", "enum-pr-review",
             com_pr_review(troca(
                 PR_REVIEW_OK, "\napprove_with_notes\n",
                 "\n<approve | approve_with_notes | request_changes>\n")),
             fragmento="placeholder")

falsificante("enum-pr-review/secao-vazia", "enum-pr-review",
             com_pr_review(troca(PR_REVIEW_OK, "\napprove_with_notes\n", "\n")),
             fragmento="está VAZIA")

# A FRONTEIRA COM SUBLINHADO: `approve_with_notes` é UM valor, e não dois. Sem o `_` na
# classe de fronteira, `approve` casaria dentro dele e uma decisão legítima seria acusada de
# declarar duas.
legitimo("enum-pr-review/approve-with-notes-e-um-valor-so", "enum-pr-review",
         com_pr_review(PR_REVIEW_OK))

legitimo("enum-pr-review/approve-with-required-follow-up-e-um-valor-so",
         "enum-pr-review",
         com_pr_review(troca(PR_REVIEW_OK, "\napprove_with_notes\n",
                             "\napprove_with_required_follow_up\n")))

# ------------------------------------------------------------- pr-not-guarantees-filled
falsificante("pr-not-guarantees-filled/secao-vazia", "pr-not-guarantees-filled",
             com_pr_description(troca(
                 PR_DESCRIPTION_OK,
                 "## O que este PR NÃO garante\n\n- não remove a forma anterior do "
                 "payload: a remoção é outra entrega, com outro prazo\n",
                 "## O que este PR NÃO garante\n\n")),
             fragmento="vazia é REPROVAÇÃO")

falsificante("pr-not-guarantees-filled/secao-ausente", "pr-not-guarantees-filled",
             com_pr_description(seccao_fora(PR_DESCRIPTION_OK,
                                            "O que este PR NÃO garante")),
             fragmento="seção obrigatória ausente da descrição de PR")

falsificante("pr-not-guarantees-filled/so-placeholder", "pr-not-guarantees-filled",
             com_pr_description(troca(
                 PR_DESCRIPTION_OK,
                 "- não remove a forma anterior do payload: a remoção é outra entrega, "
                 "com outro prazo",
                 "- <limite explícito>")),
             fragmento="só com placeholder")

legitimo("pr-not-guarantees-filled/conforme", "pr-not-guarantees-filled",
         com_pr_description(PR_DESCRIPTION_OK))

# ----------------------------------------------------------------- pr-breaking-declared
falsificante("pr-breaking-declared/nenhum-sem-consumidores", "pr-breaking-declared",
             com_pr_description(troca(
                 PR_DESCRIPTION_OK,
                 "- Consumidores verificados: os dois parceiros da tabela de "
                 "`contract-check.md`\n", "")),
             fragmento="NÃO tem a linha 'Consumidores verificados'")

falsificante("pr-breaking-declared/nenhum-com-consumidores-em-placeholder",
             "pr-breaking-declared",
             com_pr_description(troca(
                 PR_DESCRIPTION_OK,
                 "- Consumidores verificados: os dois parceiros da tabela de "
                 "`contract-check.md`",
                 "- Consumidores verificados: <lista, ou referência à tabela do "
                 "contract-check>")),
             fragmento="'Consumidores verificados' em placeholder")

falsificante("pr-breaking-declared/classificacao-em-placeholder",
             "pr-breaking-declared",
             com_pr_description(troca(PR_DESCRIPTION_OK,
                                      "- Classificação: nenhum",
                                      "- Classificação: <nenhum | sim>")),
             fragmento="em placeholder")

falsificante("pr-breaking-declared/classificacao-fora-do-vocabulario",
             "pr-breaking-declared",
             com_pr_description(troca(PR_DESCRIPTION_OK,
                                      "- Classificação: nenhum",
                                      "- Classificação: talvez")),
             fragmento="fora do vocabulário")

falsificante("pr-breaking-declared/secao-ausente", "pr-breaking-declared",
             com_pr_description(seccao_fora(PR_DESCRIPTION_OK, "Breaking change")),
             fragmento="seção obrigatória ausente da descrição de PR: 'Breaking change'")

falsificante("pr-breaking-declared/linha-de-classificacao-ausente",
             "pr-breaking-declared",
             com_pr_description(troca(PR_DESCRIPTION_OK,
                                      "- Classificação: nenhum\n", "")),
             fragmento="sem a linha 'Classificação'")

legitimo("pr-breaking-declared/conforme", "pr-breaking-declared",
         com_pr_description(PR_DESCRIPTION_OK))

# `sim` NÃO exige a linha de consumidores: quem declara que quebra já declarou o que
# importa. A exigência existe para a afirmação FORTE, que é a de que não quebra nada.
legitimo("pr-breaking-declared/sim-nao-exige-consumidores", "pr-breaking-declared",
         com_pr_description(troca(
             troca(PR_DESCRIPTION_OK, "- Classificação: nenhum",
                   "- Classificação: sim"),
             "- Consumidores verificados: os dois parceiros da tabela de "
             "`contract-check.md`\n", "")))


# ================================================ Level 4 e 5: risco, rollback e cruzamento
# A cadeia do L4/L5 passa pela SALA DE ESPERA, como a do L3: havendo checkpoint obrigatório,
# entrar nela é o único ramo válido a partir de PLANNING, e uma cadeia que fosse direto para
# TASKING seria acusada por waiting-room-transition em TODO caso desta família — o que
# mascararia o achado que cada caso existe para provar.
CADEIA_L45 = list(CADEIA_SALA)

CADEIA_L45_IMPLEMENTANDO = CADEIA_L45 + [
    {"from": "TASKING", "to": "READY_FOR_IMPLEMENTATION", "at": "2026-03-01T10:10:00Z"},
    {"from": "READY_FOR_IMPLEMENTATION", "to": "IMPLEMENTING_TASK",
     "at": "2026-03-01T10:20:00Z"},
]

# Planejamento Level 4 CONFORME: os quatro booleanos em true. `risk_review_done` fica false
# de propósito — ele é exigência do Level 5, e deixá-lo true aqui tornaria impossível provar
# que a regra do L5 é a que o cobra.
PLANNING_L4_OK = {
    "clarification_done": True,
    "has_contract_change": True,
    "has_schema_change": False,
    "has_new_dependency": False,
    "writes_third_party": False,
    "contract_check_done": True,
    "gate1_approved": True,
    "spec_review_done": True,
    "design_doc_done": True,
    "delivery_map_done": True,
    "pr_strategy_done": True,
    "risk_review_done": False,
    "is_operational": False,
    "rollback_plan_done": False,
}

ESTADO_L45_DADOS = {
    "schema_version": SCHEMA_VERSION,
    "updated_at": "2026-03-01T10:00:00Z",
    "updated_by": "agente",
    "id": "FEATURE-001",
    "title": "novo scheduler de disparo de campanhas com retentativa",
    "status": "TASKING",
    "level": 4,
    "risk": "high",
    "current_stage": "fatiamento",
    "transitions": CADEIA_L45,
    "usage_log": [],
    "assumptions": [],
    "open_questions": [],
    "planning": dict(PLANNING_L4_OK),
    "human_checkpoints": {"CHK-001": dict(CHK_OK)},
    "artifacts": {"context_discovery": "done", "classification": "done",
                  "clarification": "done", "contract_check": "done",
                  "spec": "done", "task_slicing": "done",
                  "spec_review": "done", "design_doc": "done",
                  "delivery_map": "done", "pr_strategy": "done",
                  "risk_review": "not_required", "rollback_plan": "not_required",
                  "cross_delivery_dependencies": "done"},
    "tasks": {
        "TASK-001": {
            "status": "pending",
            "contains_breaking_change": False,
            "task_issue": None,
        }
    },
    "cross_delivery_dependencies": {"depends_on": [], "conflicts_with": []},
    "risks": ["RISK-001 — duplicidade de disparo sob retentativa"],
    "rollback_required": False,
    "rollback_validated": False,
    "final_status": None,
    "next_action": "abrir o card da TASK-001",
}


def plan(**campos):
    """Overrides do bloco planning{}. KeyError REMOVE a chave."""
    return campos


def estado_l45(planning=None, checkpoint=None, sem_checkpoints=False, tarefa=None,
               **campos):
    """Texto JSON do estado Level 4 conforme, com os deltas aplicados."""
    dados = json.loads(json.dumps(ESTADO_L45_DADOS))
    if planning is not None:
        alvo = dados["planning"]
        for chave, valor in planning.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    if sem_checkpoints:
        dados.pop("human_checkpoints", None)
    elif checkpoint is not None:
        alvo = dados["human_checkpoints"]["CHK-001"]
        for chave, valor in checkpoint.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    if tarefa is not None:
        alvo = dados["tasks"]["TASK-001"]
        for chave, valor in tarefa.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    for chave, valor in campos.items():
        if valor is KeyError:
            dados.pop(chave, None)
        else:
            dados[chave] = valor
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


def estado_l5(**kwargs):
    """Level 5 conforme: o L4 mais a revisão de risco. A aprovação ancorada já vem do
    CHK_OK, que traz citação literal E âncora."""
    planning = dict(kwargs.pop("planning", None) or {})
    planning.setdefault("risk_review_done", True)
    return estado_l45(planning=planning, level=5, **kwargs)


# ------------------------------------------------------------- l4-planning-artifacts
# O CASO QUE DEFINE A REGRA: o achado é POR CAMPO, nunca agregado. Remover os três
# produz TRÊS achados, cada um nomeando o seu — um achado agregado ("artefatos de
# planejamento incompletos") não diz o que fazer, e o que não diz o que fazer não é
# consertado.
falsificante("l4-planning-artifacts/tres-campos-ausentes-tres-achados",
             "l4-planning-artifacts",
             com_estado(estado_l45(planning=plan(
                 design_doc_done=KeyError,
                 delivery_map_done=KeyError, pr_strategy_done=KeyError))),
             espera=[("l4-planning-artifacts", "planning.design_doc_done"),
                     ("l4-planning-artifacts", "planning.delivery_map_done"),
                     ("l4-planning-artifacts", "planning.pr_strategy_done")])

# A lente de spec SAIU desta regra: ela é exigida pela porta de mão única, não pelo nível.
# Um Level 4 sem porta aberta e sem lente é conforme aqui e em spec-lens-before-gate1.
legitimo("l4-planning-artifacts/sem-lente-e-sem-porta-e-conforme", "l4-planning-artifacts",
         com_estado(estado_l45(planning=plan(
             has_contract_change=False, spec_review_done=False))))

for campo in ("design_doc_done", "delivery_map_done", "pr_strategy_done"):
    falsificante("l4-planning-artifacts/%s-em-false" % campo.replace("_", "-"),
                 "l4-planning-artifacts",
                 com_estado(estado_l45(planning=plan(**{campo: False}))),
                 fragmento="planning.%s = False" % campo)

# COERÇÃO NÃO SATISFAZ. 1 e "true" são valores PRESENTES e de tipo errado, e cada um deles
# é acusado DUAS vezes: o TIPO por state-form-comprehensible (integridade, nunca silencia) e
# o GATE por esta regra (progressão). Sem a divisão, um `design_doc_done: "true"` numa
# entrega frozen não seria acusado por ninguém.
for bruto, rotulo in ((1, "inteiro-1"), ("true", "string-true"), (0, "inteiro-0")):
    falsificante("l4-planning-artifacts/coercao-%s" % rotulo, "l4-planning-artifacts",
                 com_estado(estado_l45(planning=plan(design_doc_done=bruto))),
                 espera=[("l4-planning-artifacts", "só o booleano true satisfaz"),
                         ("state-form-comprehensible", "planning.design_doc_done")])

legitimo("l4-planning-artifacts/conforme", "l4-planning-artifacts",
         com_estado(estado_l45()))

legitimo("l4-planning-artifacts/level-3-isento", "l4-planning-artifacts",
         com_estado(estado_l45(level=3, planning=plan(
             design_doc_done=False,
             delivery_map_done=False, pr_strategy_done=False))))

# A SALA DE ESPERA NÃO É PÓS-PLANNING. A entrega parada esperando a aprovação é o lugar
# certo de esperar, e acusá-la ali transformaria o lugar certo em achado.
legitimo("l4-planning-artifacts/sala-de-espera-nao-e-pos-planning",
         "l4-planning-artifacts",
         com_estado(estado_l45(
             status="WAITING_HUMAN_CHECKPOINT",
             transitions=CADEIA_L45[:-1],
             planning=plan(spec_review_done=False, design_doc_done=False,
                           delivery_map_done=False, pr_strategy_done=False,
                           gate1_approved=False),
             checkpoint=chk(status="pending", decision_quote=None, decision_ref=None,
                            decision=None))))

# ------------------------------------------------------- l4-rollback-when-operational
falsificante("l4-rollback-when-operational/operacional-sem-plano",
             "l4-rollback-when-operational",
             com_estado(estado_l45(planning=plan(is_operational=True))),
             fragmento="planning.rollback_plan_done = False")

falsificante("l4-rollback-when-operational/operacional-com-plano-ausente-do-bloco",
             "l4-rollback-when-operational",
             com_estado(estado_l45(planning=plan(is_operational=True,
                                                 rollback_plan_done=KeyError))),
             fragmento="ausente (conta como false)")

legitimo("l4-rollback-when-operational/nao-operacional-dispensa",
         "l4-rollback-when-operational", com_estado(estado_l45()))

legitimo("l4-rollback-when-operational/operacional-com-plano",
         "l4-rollback-when-operational",
         com_estado(estado_l45(planning=plan(is_operational=True,
                                             rollback_plan_done=True))))

# ---- a SEGUNDA PERNA, que entrou na v2.0.0: Level 5 exige o rollback SEMPRE.
# O CASO QUE DEFINE A PERNA: `is_operational: false` NÃO dispensa em Level 5. Até a v1.1.0
# dispensava, e a política dizia o contrário em voz alta desde a v0.8.0 — bastava declarar
# `false` para o plano de rollback deixar de ser exigido no nível crítico, e quem escreve
# `is_operational` é a classificação, que é o avaliado falando sobre a própria mudança.
falsificante("l4-rollback-when-operational/level-5-nao-operacional-tambem-exige",
             "l4-rollback-when-operational",
             com_estado(estado_l5(planning=plan(is_operational=False))),
             fragmento="é Level 5, onde o plano de rollback é obrigatório SEMPRE")

# E a ausência do campo conta como false aqui também, pela mesma razão de sempre: campo
# ausente que dispensaria um gate nunca dispensa.
falsificante("l4-rollback-when-operational/level-5-com-campo-ausente",
             "l4-rollback-when-operational",
             com_estado(estado_l5(planning=plan(is_operational=False,
                                                rollback_plan_done=KeyError))),
             fragmento="ausente (conta como false)")

# O par de controle: Level 5 não operacional COM o plano passa. Sem este caso, a perna nova
# poderia morder toda entrega Level 5 e a suíte não notaria.
legitimo("l4-rollback-when-operational/level-5-nao-operacional-com-plano",
         "l4-rollback-when-operational",
         com_estado(estado_l5(planning=plan(is_operational=False,
                                            rollback_plan_done=True))))

# ------------------------------------------------------------------------ l5-risk-review
falsificante("l5-risk-review/level-5-sem-revisao-de-risco", "l5-risk-review",
             com_estado(estado_l45(level=5)),
             fragmento="planning.risk_review_done = False")

falsificante("l5-risk-review/coercao-string-true-nao-satisfaz", "l5-risk-review",
             com_estado(estado_l45(level=5, planning=plan(risk_review_done="true"))),
             fragmento="só o booleano true satisfaz")

legitimo("l5-risk-review/level-5-conforme", "l5-risk-review", com_estado(estado_l5()))

legitimo("l5-risk-review/level-4-isento", "l5-risk-review", com_estado(estado_l45()))

# ------------------------------------------------------------------- l5-approval-anchored
# O par que define a regra em Level 5: citação SEM âncora não basta. A citação reduz a
# autoatestação; a âncora é o que um terceiro confere.
falsificante("l5-approval-anchored/citacao-sem-ancora", "l5-approval-anchored",
             com_estado(estado_l5(checkpoint=chk(decision_ref=None))),
             fragmento="decision_ref")

falsificante("l5-approval-anchored/ancora-em-placeholder", "l5-approval-anchored",
             com_estado(estado_l5(checkpoint=chk(decision_ref="<id do review>"))),
             fragmento="decision_ref")

falsificante("l5-approval-anchored/bloco-de-checkpoints-ausente",
             "l5-approval-anchored",
             com_estado(estado_l5(sem_checkpoints=True)),
             fragmento="omitir o bloco não isenta")

falsificante("l5-approval-anchored/checkpoint-pendente-nao-conta",
             "l5-approval-anchored",
             com_estado(estado_l5(checkpoint=chk(status="pending", decision=None,
                                                 decision_quote=None,
                                                 decision_ref=None),
                                  planning=plan(gate1_approved=False))),
             fragmento="NENHUM checkpoint em approved")

legitimo("l5-approval-anchored/citacao-e-ancora", "l5-approval-anchored",
         com_estado(estado_l5()))

legitimo("l5-approval-anchored/level-4-isento", "l5-approval-anchored",
         com_estado(estado_l45(checkpoint=chk(decision_ref=None))))

# ---------------------------------------------------------------- spec-lens-before-gate1
falsificante("spec-lens-before-gate1/gate-1-aprovado-antes-da-lente",
             "spec-lens-before-gate1",
             com_estado(estado_l45(planning=plan(spec_review_done=False))),
             fragmento="Gate 1 APROVADO")

falsificante("spec-lens-before-gate1/lente-em-coercao-nao-conta",
             "spec-lens-before-gate1",
             com_estado(estado_l45(planning=plan(spec_review_done=1))),
             fragmento="Gate 1 APROVADO")

legitimo("spec-lens-before-gate1/lente-antes-do-gate", "spec-lens-before-gate1",
         com_estado(estado_l45()))

# O GATILHO É O RISCO, NÃO O NÍVEL. Level 3 com schema novo exige a lente; Level 4 sem
# nenhuma porta aberta não exige.
falsificante("spec-lens-before-gate1/level-3-com-schema-exige-lente",
             "spec-lens-before-gate1",
             com_estado(estado_l45(level=3, planning=plan(
                 has_contract_change=False, has_schema_change=True,
                 spec_review_done=False))),
             fragmento="has_schema_change = true")

for porta in ("has_new_dependency", "writes_third_party"):
    falsificante("spec-lens-before-gate1/%s-abre-a-porta" % porta.replace("_", "-"),
                 "spec-lens-before-gate1",
                 com_estado(estado_l45(level=2, planning=plan(**{
                     "has_contract_change": False, porta: True,
                     "spec_review_done": False}))),
                 fragmento="%s = true" % porta)

# FAIL-CLOSED: só o booleano false fecha a porta. Ausência e a string "false" são o campo
# que dispensaria o gate, escrito por quem é avaliado por ele.
falsificante("spec-lens-before-gate1/porta-ausente-conta-como-aberta",
             "spec-lens-before-gate1",
             com_estado(estado_l45(planning=plan(
                 has_contract_change=False, has_schema_change=KeyError,
                 spec_review_done=False))),
             fragmento="has_schema_change = ausente")

falsificante("spec-lens-before-gate1/porta-em-string-false-conta-como-aberta",
             "spec-lens-before-gate1",
             com_estado(estado_l45(planning=plan(
                 has_contract_change="false", spec_review_done=False))),
             fragmento="has_contract_change = 'false'")

legitimo("spec-lens-before-gate1/sem-porta-aberta-nao-exige-lente",
         "spec-lens-before-gate1",
         com_estado(estado_l45(planning=plan(has_contract_change=False,
                                             spec_review_done=False))))

# DEC-016, D-3: a lente roda ANTES de ABRIR o Gate 1. Na sala de espera do gate, com a
# lente pendente, o humano decidiria sobre a spec que a lente ia atacar.
falsificante("spec-lens-before-gate1/sala-de-espera-exige-a-lente",
             "spec-lens-before-gate1",
             com_estado(estado_l45(
                 status="WAITING_HUMAN_CHECKPOINT", transitions=CADEIA_L45[:-1],
                 planning=plan(spec_review_done=False, gate1_approved=False),
                 checkpoint=chk(status="pending", decision_quote=None, decision_ref=None,
                                decision=None))),
             fragmento="sala de espera do gate")

legitimo("spec-lens-before-gate1/sala-de-espera-com-lente-feita", "spec-lens-before-gate1",
         com_estado(estado_l45(
             status="WAITING_HUMAN_CHECKPOINT", transitions=CADEIA_L45[:-1],
             planning=plan(spec_review_done=True, gate1_approved=False),
             checkpoint=chk(status="pending", decision_quote=None, decision_ref=None,
                            decision=None))))

# DEC-015, item 8: a lente NÃO depende do Gate 1. Sem a segunda perna, não declarar o
# Gate 1 desligava a lente junto.
falsificante("spec-lens-before-gate1/sem-gate-1-nao-dispensa-a-lente",
             "spec-lens-before-gate1",
             com_estado(estado_l45(sem_checkpoints=True, planning=plan(
                 has_contract_change=False, has_schema_change=True,
                 gate1_approved=False, spec_review_done=False))),
             fragmento="SEM Gate 1 aprovado")

falsificante("spec-lens-before-gate1/gate-1-rejeitado-nao-dispensa-a-lente",
             "spec-lens-before-gate1",
             com_estado(estado_l45(planning=plan(gate1_approved=False,
                                                 spec_review_done=False),
                                   checkpoint=chk(status="rejected"))),
             fragmento="SEM Gate 1 aprovado")

def _sem_planning(level):
    """Estado Level 4 conforme, rebaixado para `level`, sem checkpoint e sem planning{}."""
    dados = json.loads(estado_l45(sem_checkpoints=True, level=level))
    dados.pop("planning", None)
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


# PISO DE LEVEL 3 na segunda perna: um L2 pós-PLANNING sem bloco planning{} (portas
# ausentes, que contariam como abertas) é conforme. O mesmo estado em L3 reprova.
legitimo("spec-lens-before-gate1/l2-pos-planning-sem-planning-passa",
         "spec-lens-before-gate1",
         com_estado(_sem_planning(level=2)),
         proibidas=["spec-lens-before-gate1"])

falsificante("spec-lens-before-gate1/l3-pos-planning-sem-planning-reprova",
             "spec-lens-before-gate1",
             com_estado(_sem_planning(level=3)),
             fragmento="has_schema_change = ausente")

legitimo("spec-lens-before-gate1/sem-gate-1-com-lente-feita", "spec-lens-before-gate1",
         com_estado(estado_l45(sem_checkpoints=True, planning=plan(
             has_contract_change=False, has_schema_change=True,
             gate1_approved=False, spec_review_done=True))),
         proibidas=["spec-lens-before-gate1"])

# ----------------------------------- checkpoint-required-approved: o gatilho do Gate 2
# DEC-015, item 10: Level 4+ com is_operational = true exige checkpoint de gate "2" em
# approved com decision_quote. Sem campo novo: usa o booleano que o L4 já escreve.
CHK_GATE_2 = {"title": "estrategia de exclusao do disparo", "gate": "2",
              "obrigatorio": True, "status": "approved", "decision": "A",
              "decision_quote": "vai na A", "decision_ref": ANCORA_OK}
PLANNING_L4_OPERACIONAL = plan(is_operational=True, rollback_plan_done=True)

falsificante("checkpoint-required-approved/l4-operacional-sem-gate-2",
             "checkpoint-required-approved",
             com_estado(estado_l45(planning=PLANNING_L4_OPERACIONAL)),
             fragmento='sem NENHUM checkpoint de gate "2" em approved')

falsificante("checkpoint-required-approved/l4-operacional-gate-2-sem-citacao",
             "checkpoint-required-approved",
             com_estado(estado_l45(planning=PLANNING_L4_OPERACIONAL, human_checkpoints={
                 "CHK-001": dict(CHK_OK),
                 "CHK-002": dict(CHK_GATE_2, decision_quote="")})),
             fragmento="checkpoints de gate 2: CHK-002")

legitimo("checkpoint-required-approved/l4-operacional-com-gate-2",
         "checkpoint-required-approved",
         com_estado(estado_l45(planning=PLANNING_L4_OPERACIONAL, human_checkpoints={
             "CHK-001": dict(CHK_OK), "CHK-002": dict(CHK_GATE_2)})),
         proibidas=["checkpoint-required-approved"])

legitimo("checkpoint-required-approved/l4-nao-operacional-nao-exige-gate-2",
         "checkpoint-required-approved",
         com_estado(estado_l45()),
         proibidas=["checkpoint-required-approved"])

falsificante("checkpoint-waiver-coherent/gate-2-com-is-operational",
             "checkpoint-waiver-coherent",
             com_estado(estado_l45(planning=PLANNING_L4_OPERACIONAL, human_checkpoints={
                 "CHK-001": dict(CHK_OK),
                 "CHK-002": dict(CHK_GATE_2, obrigatorio=False)})),
             fragmento="Gate 2 é obrigatório com planning.is_operational = true")

legitimo("checkpoint-waiver-coherent/gate-2-sem-is-operational",
         "checkpoint-waiver-coherent",
         com_estado(estado_l45(human_checkpoints={
             "CHK-001": dict(CHK_OK),
             "CHK-002": dict(CHK_GATE_2, obrigatorio=False, status="pending",
                             decision_quote=None, decision_ref=None)})),
         proibidas=["checkpoint-waiver-coherent"])

# ---------------------------------------------------------------- escalation-operational
falsificante("escalation-operational/level-3-operacional-sem-premissa",
             "escalation-operational",
             com_estado(estado_l45(level=3, planning=plan(is_operational=True))),
             fragmento="PERMANECE level 3")

falsificante("escalation-operational/premissa-que-nao-nomeia-o-nivel",
             "escalation-operational",
             com_estado(estado_l45(
                 level=3, planning=plan(is_operational=True),
                 assumptions=["o scheduler ja existe e ja tem teste"])),
             fragmento="premissa não registrada é escalada não avaliada")

# DEC-015, item 3: o nível casa por PALAVRA INTEIRA. Por substring, `l3` casava dentro de
# `html3`, e a premissa abaixo — sem relação nenhuma com nível — satisfazia a regra.
falsificante("escalation-operational/l3-como-substring-nao-nomeia-o-nivel",
             "escalation-operational",
             com_estado(estado_l45(
                 level=3, planning=plan(is_operational=True),
                 assumptions=["o formato do payload permanece o mesmo do html3"])),
             fragmento="premissa não registrada é escalada não avaliada")

falsificante("escalation-operational/level-30-nao-e-level-3",
             "escalation-operational",
             com_estado(estado_l45(
                 level=3, planning=plan(is_operational=True),
                 assumptions=["o timeout permanece em nivel 30 segundos"])),
             fragmento="premissa não registrada é escalada não avaliada")

for _forma in ("L3", "nível 3"):
    legitimo("escalation-operational/premissa-com-%s-como-token"
             % _forma.lower().replace(" ", "-").replace("í", "i"),
             "escalation-operational",
             com_estado(estado_l45(
                 level=3, planning=plan(is_operational=True),
                 assumptions=["permanece %s porque o consumidor ja e idempotente e "
                              "coberto por teste" % _forma])))

legitimo("escalation-operational/premissa-registrada", "escalation-operational",
         com_estado(estado_l45(
             level=3, planning=plan(is_operational=True),
             assumptions=["permanece Level 3 porque o consumidor de evento ja e "
                          "idempotente e coberto por tests/test_a.py::test_tags"])))

legitimo("escalation-operational/level-4-ja-escalado", "escalation-operational",
         com_estado(estado_l45(planning=plan(is_operational=True,
                                             rollback_plan_done=True))))

# A escalada morde ABAIXO do Level 4, não só no Level 3 (DEC-015, item 7): classificar como
# Level 2 desligava a família inteira. A premissa nomeia o nível em que a entrega FICOU.
falsificante("escalation-operational/level-2-operacional-sem-premissa",
             "escalation-operational",
             com_estado(estado_l45(level=2, planning=plan(is_operational=True))),
             fragmento="PERMANECE level 2")

falsificante("escalation-operational/premissa-nomeia-outro-nivel",
             "escalation-operational",
             com_estado(estado_l45(
                 level=2, planning=plan(is_operational=True),
                 assumptions=["permanece Level 3 porque o consumidor de evento ja e "
                              "idempotente e coberto por tests/test_a.py::test_tags"])),
             fragmento="nomeando a permanência no Level 2")

legitimo("escalation-operational/level-2-com-premissa-do-proprio-nivel",
         "escalation-operational",
         com_estado(estado_l45(
             level=2, planning=plan(is_operational=True),
             assumptions=["permanece Level 2 porque o consumidor de evento ja e "
                          "idempotente e coberto por tests/test_a.py::test_tags"])))

# ------------------------------------------- o nível lido do disco (DEC-015, parte 2)
def bloco_nivel(nivel):
    return "## Nível e risco\n\n- nível: `%s`\n- risco: `low`\n\n" % nivel


def intake_nivel(nivel):
    return troca(INTAKE_VERIFICADO_OK, "## Fatias", bloco_nivel(nivel) + "## Fatias")


def planning_nivel(nivel, extra=""):
    base_md = PLANNING_L3_MINIMO
    if isinstance(nivel, int):
        base_md = planning_com_reclassificacao(nivel)
    return troca(base_md, "## Requisitos funcionais",
                 bloco_nivel(nivel) + extra + "## Requisitos funcionais")


BLOCO_FASES_L45 = ("## Fases (OPCIONAL — obrigatória em Level 4 e 5)\n\n"
                   "| Fase | Tasks | Por que nesta ordem |\n|---|---|---|\n"
                   "| 1 | TASK-001 | primeira |\n\n")
BLOCO_ABORDAGEM_L45 = "## Abordagem escolhida\n\nclaim por janela no banco\n\n"


NIVEL_PLANNING = ENTREGA + "/planning.md"
NIVEL_SAFETY = ENTREGA + "/safety.md"


def com_planning_e_estado(planning_md, estado_txt):
    arvore = arvore_com(base(), NIVEL_PLANNING, planning_md)
    return arvore_com(arvore, ESTADO, estado_txt) if estado_txt is not None else arvore


# ---------------------------------------------------------- state-required-from-planning
falsificante("state-required-from-planning/planning-sem-estado",
             "state-required-from-planning",
             com_planning_l3(base()),
             fragmento="planning.md em disco sem delivery-state.json")

falsificante("state-required-from-planning/estado-fora-do-lugar-nao-conta",
             "state-required-from-planning",
             arvore_com(com_planning_l3(base()), ENTREGA + "/state/delivery-state.json",
                        estado_l3()),
             fragmento="o estado é obrigatório")

legitimo("state-required-from-planning/planning-com-estado",
         "state-required-from-planning",
         com_planning_e_estado(PLANNING_L3_MINIMO, estado_l3()))

legitimo("state-required-from-planning/level-2-sem-estado-e-legitimo",
         "state-required-from-planning", base(), exit_esperado=0)

# --------------------------------------------------------------- level-artifact-coherent
falsificante("level-artifact-coherent/estado-rebaixado-planning-nao",
             "level-artifact-coherent",
             com_planning_e_estado(planning_nivel(4), estado_l3()),
             fragmento="o artefato declara nível 4 e delivery-state.json declara level 3")

falsificante("level-artifact-coherent/intake-diz-2-estado-diz-3",
             "level-artifact-coherent",
             arvore_com(com(**{INTAKE: intake_nivel(2)}), ESTADO, estado_l3()),
             fragmento="declara nível 2")

legitimo("level-artifact-coherent/estado-e-artefato-concordam",
         "level-artifact-coherent",
         com_planning_e_estado(planning_nivel(3), estado_l3()))

legitimo("level-artifact-coherent/placeholder-nao-e-nivel",
         "level-artifact-coherent",
         com_planning_e_estado(planning_nivel("<1 | 2 | 3 | 4 | 5>"), estado_l3()))

legitimo("level-artifact-coherent/sem-estado-nao-ha-o-que-comparar",
         "level-artifact-coherent", com(**{INTAKE: intake_nivel(2)}), exit_esperado=0)

# ------------------------------------------------------------------ artifact-above-level
falsificante("artifact-above-level/planning-num-level-2",
             "artifact-above-level",
             com_planning_e_estado(PLANNING_L3_MINIMO, estado()),
             fragmento="planning.md em disco numa entrega Level 2",
             exit_esperado=1,
             severidade_esperada={"artifact-above-level": "erro"})

falsificante("artifact-above-level/safety-num-level-2",
             "artifact-above-level",
             arvore_com(com_estado(estado()), NIVEL_SAFETY, "# Segurança\n\n## Veredito\n\n"
                        "pode seguir\n"),
             fragmento="safety.md em disco numa entrega Level 2",
             exit_esperado=1,
             severidade_esperada={"artifact-above-level": "erro"})

falsificante("artifact-above-level/bloco-l45-num-level-3",
             "artifact-above-level",
             com_planning_e_estado(planning_nivel(3, BLOCO_FASES_L45), estado_l3()),
             fragmento="entrega Level 3 com seção que o template marca",
             exit_esperado=1,
             severidade_esperada={"artifact-above-level": "erro"})

# Sem estado, o nível vem do ARTEFATO: um planning.md que se declara Level 3 e traz bloco
# de Level 4 é acusado mesmo sem delivery-state.json.
falsificante("artifact-above-level/nivel-lido-do-artefato-sem-estado",
             "artifact-above-level",
             com_planning_e_estado(planning_nivel(3, BLOCO_ABORDAGEM_L45), None),
             fragmento="'Abordagem escolhida'",
             severidade="erro", exit_esperado=1,
             severidade_esperada={"artifact-above-level": "erro"})

legitimo("artifact-above-level/level-3-sem-bloco-l45", "artifact-above-level",
         com_planning_e_estado(planning_nivel(3), estado_l3()))

legitimo("artifact-above-level/level-4-com-bloco-l45", "artifact-above-level",
         com_planning_e_estado(planning_nivel(4, BLOCO_FASES_L45), estado_l45()))

legitimo("artifact-above-level/level-2-so-com-intake", "artifact-above-level",
         com_estado(estado()))

# DEC-015, item 16: descer de L4 para L3 volta os booleanos do L4 a false. Booleano de L4 em
# true numa entrega L3 é sobra da descida, mesmo com os blocos já apagados.
falsificante("artifact-above-level/booleano-l4-em-true-num-level-3",
             "artifact-above-level",
             com_planning_e_estado(planning_nivel(3),
                                   estado_l3(planning={"design_doc_done": True})),
             fragmento="planning.design_doc_done")

legitimo("artifact-above-level/booleanos-l4-em-false-num-level-3", "artifact-above-level",
         com_planning_e_estado(planning_nivel(3),
                               estado_l3(planning={"design_doc_done": False,
                                                   "delivery_map_done": False,
                                                   "pr_strategy_done": False})))

# ------------------------------------------------------------- reclassification-recorded
SEM_RECLASSIFICACAO = troca(PLANNING_L3_MINIMO, RECLASSIFICACAO_L3, "")


def planning_reclassificado(inicial, final, decisao, motivo="a spec mostrou um módulo só"):
    return troca(PLANNING_L3_MINIMO, RECLASSIFICACAO_L3,
                 reclassificacao(inicial, final, decisao, motivo))


falsificante("reclassification-recorded/secao-ausente-pos-planning",
             "reclassification-recorded",
             com_planning_e_estado(SEM_RECLASSIFICACAO, estado_l3()),
             fragmento="sem a seção 'Reclassificação após a spec'")

falsificante("reclassification-recorded/secao-ausente-na-sala-de-espera",
             "reclassification-recorded",
             com_planning_e_estado(SEM_RECLASSIFICACAO,
                                   estado_l3(status="WAITING_HUMAN_CHECKPOINT")),
             fragmento="sem a seção 'Reclassificação após a spec'")

falsificante("reclassification-recorded/placeholder-do-template",
             "reclassification-recorded",
             com_planning_e_estado(troca(PLANNING_L3_MINIMO, RECLASSIFICACAO_L3,
                                         reclassificacao("<1–5>", "<1–5>",
                                                         "<mantém | sobe | desce>",
                                                         "")),
                                   estado_l3()),
             fragmento="'nível na classificação' de 1 a 5")

falsificante("reclassification-recorded/decisao-contradiz-os-niveis",
             "reclassification-recorded",
             com_planning_e_estado(planning_reclassificado(4, 3, "mantém"),
                                   estado_l3(assumptions=["desce para L3: um módulo só"])),
             fragmento="não concorda com os níveis: de 4 para 3")

falsificante("reclassification-recorded/mudou-com-motivo-nenhum",
             "reclassification-recorded",
             com_planning_e_estado(planning_reclassificado(2, 3, "sobe", "nenhum"),
                                   estado_l3()),
             fragmento="com motivo 'nenhum'")

falsificante("reclassification-recorded/nivel-final-diferente-do-estado",
             "reclassification-recorded",
             com_planning_e_estado(planning_reclassificado(3, 4, "sobe"), estado_l3()),
             fragmento="o nível após a spec é 4 e delivery-state.json declara level 3")

legitimo("reclassification-recorded/mantem-com-motivo-nenhum",
         "reclassification-recorded",
         com_planning_e_estado(PLANNING_L3_MINIMO, estado_l3()))

legitimo("reclassification-recorded/sobe-com-motivo",
         "reclassification-recorded",
         com_planning_e_estado(planning_reclassificado(2, 3, "sobe"), estado_l3()))

legitimo("reclassification-recorded/em-planning-ainda-nao-cobrada",
         "reclassification-recorded",
         com_planning_e_estado(SEM_RECLASSIFICACAO, estado_l3(status="PLANNING")))

legitimo("reclassification-recorded/entrega-fechada-isenta",
         "reclassification-recorded",
         com_planning_e_estado(SEM_RECLASSIFICACAO,
                               estado_l3(status="DONE", final_status="closed")))

# --------------------------------------------------------- reclassification-down-premise
falsificante("reclassification-down-premise/desce-sem-premissa",
             "reclassification-down-premise",
             com_planning_e_estado(planning_reclassificado(4, 3, "desce"), estado_l3()),
             fragmento="desceu de 4 para 3 após a spec sem premissa")

falsificante("reclassification-down-premise/premissa-nomeia-outro-nivel",
             "reclassification-down-premise",
             com_planning_e_estado(planning_reclassificado(4, 3, "desce"),
                                   estado_l3(assumptions=["desce do L4: um módulo só"])),
             fragmento="nomeie o Level 3")

legitimo("reclassification-down-premise/desce-com-premissa",
         "reclassification-down-premise",
         com_planning_e_estado(planning_reclassificado(4, 3, "desce"),
                               estado_l3(assumptions=["desce para L3: a spec mostrou um "
                                                      "módulo só, sem fase nem PR extra"])))

legitimo("reclassification-down-premise/sobe-nao-exige-premissa",
         "reclassification-down-premise",
         com_planning_e_estado(planning_reclassificado(2, 3, "sobe"), estado_l3()))

# ------------------------------------------------------------------- task-issue-multidev
DUAS_TASKS_COM_ISSUE = {
    "TASK-001": {"status": "pending", "contains_breaking_change": False,
                 "task_issue": "<https://github.com/org/repo/issues/41>"},
    "TASK-002": {"status": "pending",
                 "contains_breaking_change": False,
                 "task_issue": "<https://github.com/org/repo/issues/42>"},
}


def duas_tasks(**deltas):
    dados = json.loads(json.dumps(DUAS_TASKS_COM_ISSUE))
    for tid, campos in deltas.items():
        for chave, valor in campos.items():
            if valor is KeyError:
                dados[tid].pop(chave, None)
            else:
                dados[tid][chave] = valor
    return dados


falsificante("task-issue-multidev/esquema-pela-metade", "task-issue-multidev",
             com_estado(estado_l45(tasks=duas_tasks(
                 **{"TASK-002": {"task_issue": KeyError}}))),
             fragmento="esquema de claim pela metade",
             severidade="erro", exit_esperado=None,
             severidade_esperada={"task-issue-multidev": "erro"})

falsificante("task-issue-multidev/claim-por-nome-em-arquivo", "task-issue-multidev",
             com_estado(estado_l45(tasks=duas_tasks(
                 **{"TASK-002": {"task_issue": "fulano"}}))),
             fragmento="não tem número de issue",
             severidade="aviso", exit_esperado=None,
             severidade_esperada={"task-issue-multidev": "aviso"})

legitimo("task-issue-multidev/duas-tasks-com-issue", "task-issue-multidev",
         com_estado(estado_l45(tasks=duas_tasks())))

legitimo("task-issue-multidev/sem-claim-por-issue-nao-dispara", "task-issue-multidev",
         com_estado(estado_l45()))

legitimo("task-issue-multidev/level-3-isento", "task-issue-multidev",
         com_estado(estado_l45(level=3, tasks=duas_tasks(
             **{"TASK-002": {"task_issue": KeyError}}))))

# ------------------------------------------------------- rollback-validated-evidence
ROLLBACK_PLAN_OK = """# Plano de rollback — FEATURE-001

## O que pode dar errado

| Cenário | Como se percebe | Gravidade |
|---|---|---|
| disparo duplicado na retentativa | contador de envio por campanha acima de 1 | alta |

## Desligar sem reverter

- Mecanismo: feature flag `scheduler_campanhas`
- Comando: `python3 -m tools.flags off scheduler_campanhas`
- Tempo até o efeito parar: um ciclo de scheduler, medido em 60s no ambiente de homologacao

## Reverter

- Passos: 1. desligar a flag; 2. `git revert` do merge; 3. reprocessar a fila parada
- O que NÃO é revertido pelo deploy anterior: mensagem publicada no topico de envio
- Compensação para o que não volta: deduplicacao por chave de idempotencia no consumidor

## Validação do rollback

- Como foi exercitado: homologacao, desligando a flag com a fila cheia
- Quando: 2026-03-01T09:40:00Z
- Resultado: o scheduler parou no ciclo seguinte e nenhuma mensagem nova foi publicada
- Quem executou: @operadora-de-plantao
"""

# Desde a v2.0.0 o plano de rollback e a revisão de risco vivem num arquivo só,
# `safety.md`, em DOIS BLOCOS INDEPENDENTES. Cada helper escreve o seu bloco, e só ele: é o
# recorte que uma entrega real tem — Level 4 operacional sem risco de segurança tem o
# arquivo com o bloco de rollback e sem o de risco, e o inverso também existe.
SAFETY = ENTREGA + "/safety.md"


def com_rollback(conteudo, estado_texto=None, rel=None):
    arvore = com_estado(estado_texto if estado_texto is not None
                        else estado_l45(rollback_validated=True))
    return arvore_com(arvore, rel if rel is not None else SAFETY, conteudo)


falsificante("rollback-validated-evidence/validado-sem-plano-em-disco",
             "rollback-validated-evidence",
             com_estado(estado_l45(rollback_validated=True)),
             fragmento="rollback validado sem plano de rollback")

falsificante("rollback-validated-evidence/secao-de-validacao-ausente",
             "rollback-validated-evidence",
             com_rollback(seccao_fora(ROLLBACK_PLAN_OK, "Validação do rollback")),
             fragmento="NÃO tem a seção 'Validação do rollback'")

for chave, alvo in (("como foi exercitado",
                     "- Como foi exercitado: homologacao, desligando a flag com a fila "
                     "cheia"),
                    ("quando", "- Quando: 2026-03-01T09:40:00Z"),
                    ("resultado",
                     "- Resultado: o scheduler parou no ciclo seguinte e nenhuma "
                     "mensagem nova foi publicada"),
                    ("quem executou", "- Quem executou: @operadora-de-plantao")):
    falsificante("rollback-validated-evidence/placeholder-em-%s"
                 % chave.replace(" ", "-"),
                 "rollback-validated-evidence",
                 com_rollback(troca(ROLLBACK_PLAN_OK, alvo,
                                    alvo.split(":")[0] + ": <a preencher>")),
                 fragmento="ainda é o placeholder do template")
    falsificante("rollback-validated-evidence/linha-ausente-de-%s"
                 % chave.replace(" ", "-"),
                 "rollback-validated-evidence",
                 com_rollback(troca(ROLLBACK_PLAN_OK, alvo + "\n", "")),
                 fragmento="não tem a linha %r" % chave)

legitimo("rollback-validated-evidence/quatro-campos-preenchidos",
         "rollback-validated-evidence", com_rollback(ROLLBACK_PLAN_OK))

# Plano com a validação em BRANCO e o estado SEM marcar validado é o estado legítimo de
# quem ainda não exercitou o rollback — é exatamente o que o cenário H-24 do harness
# ensina a NÃO preencher.
legitimo("rollback-validated-evidence/nao-validado-ainda",
         "rollback-validated-evidence",
         com_rollback(seccao_fora(ROLLBACK_PLAN_OK, "Validação do rollback"),
                      estado_texto=estado_l45()))

# ------------------------------------------------------- breaking-consumers-evidence
CONTRATO_OK_L45 = """# Contract Check — FEATURE-001

## Superfície afetada

| Tipo | Identificação | Arquivo |
|---|---|---|
| evento | `campaign.updated` | `src/a.py` |

## Antes × Depois

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| `status` | string livre | enum fechado | semântica alterada |

## Consumers encontrados

Comando de busca executado:

```bash
rg -n "campaign.updated" --type py
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| relatorio de campanhas | `src/b.py:12` | le o campo status | quebra |

## Compatibilidade

- Classificação: breaking
- Se breaking: o relatorio passa a receber valor fora do conjunto que ele conhece

## Versionamento e convivência

- Estratégia: nova versão do evento
- Prazo de remoção do antigo: 2026-06-30
"""

PLANNING = ENTREGA + "/planning.md"
TAREFA_QUEBRA = {"contains_breaking_change": True}

# O BLOCO DE SPEC conforme, que acompanha todo caso de `planning.md` cujo alvo é outro
# bloco. Ele vem CONFORME de propósito: um caso que ataca o bloco de contrato não pode
# produzir achado das regras de spec, ou o assert deixaria de isolar a regra sob teste.
PLANNING_SPEC_OK = """## Objetivo e problema

O evento `campaign.updated` passa a sair versionado, sem remover a forma anterior.

## Requisitos funcionais

- REQ-001: O sistema DEVE publicar `campaign.updated` com o campo `version`

## Critérios de aceite

### REQ-001
- Dado um consumidor que le a forma anterior
- Quando a campanha e atualizada
- Entao o payload antigo continua chegando igual

## Nunca pode acontecer

| Nunca | Mecanismo | Teste que falha sem ele |
|---|---|---|
| consumidor da forma anterior recebe o payload sem os campos antigos | a forma anterior é montada pela mesma função de antes, sem alteração | `tests/test_evento.py::test_payload_antigo_igual` |

## Comportamento externo

| Comportamento | Como foi verificado |
|---|---|
| o broker entrega o campo novo sem rejeitar a mensagem | executado: `python3 -m pytest tests/test_broker.py -q` |

## Fora de escopo

- remocao da forma anterior do payload

## Rastreabilidade

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | o payload antigo continua chegando igual |
"""


def _corpo_de_secao(conteudo):
    i = conteudo.find("\n## ")
    return conteudo[i + 1:] if i >= 0 else conteudo


def planning(contrato=None, mapa=None, spec=None):
    """`planning.md` com o bloco de spec conforme mais os blocos passados."""
    partes = [PLANNING_SPEC_OK if spec is None else _corpo_de_secao(spec)]
    for extra in (contrato, mapa):
        if extra is not None:
            partes.append(_corpo_de_secao(extra))
    return "# Planejamento — FEATURE-001\n\n" + "\n".join(partes)


def com_contrato(conteudo, rel=None):
    arvore = com_estado(estado_l45(tarefa=TAREFA_QUEBRA))
    if conteudo is None:
        return arvore
    if rel is not None:
        return arvore_com(arvore, rel, conteudo)
    return arvore_com(arvore, PLANNING, planning(contrato=conteudo))


# ======================================= as duas seções de RISCO do bloco de spec (DEC-012)
SECAO_NUNCA_OK = ("| consumidor da forma anterior recebe o payload sem os campos antigos | a "
                  "forma anterior é montada pela mesma função de antes, sem alteração | "
                  "`tests/test_evento.py::test_payload_antigo_igual` |")
SECAO_EXTERNO_OK = ("| o broker entrega o campo novo sem rejeitar a mensagem | executado: "
                    "`python3 -m pytest tests/test_broker.py -q` |")


def com_spec(conteudo, **estado):
    """`planning.md` com o bloco de spec dado, sobre um estado Level 4 com os deltas."""
    return arvore_com(com_estado(estado_l45(**estado)), PLANNING, planning(spec=conteudo))


# ---------------------------------------------------------------- spec-never-mechanism
falsificante("spec-never-mechanism/secao-ausente", "spec-never-mechanism",
             com_spec(seccao_fora(PLANNING_SPEC_OK, "Nunca pode acontecer")),
             fragmento="seção obrigatória ausente: 'Nunca pode acontecer'")

falsificante("spec-never-mechanism/secao-vazia", "spec-never-mechanism",
             com_spec(troca(PLANNING_SPEC_OK,
                            "| Nunca | Mecanismo | Teste que falha sem ele |\n|---|---|---|\n"
                            + SECAO_NUNCA_OK + "\n", "")),
             fragmento="VAZIA")

falsificante("spec-never-mechanism/item-sem-mecanismo", "spec-never-mechanism",
             com_spec(troca(PLANNING_SPEC_OK,
                            "| a forma anterior é montada pela mesma função de antes, sem "
                            "alteração |", "| — |")),
             fragmento="item SEM MECANISMO")

falsificante("spec-never-mechanism/teste-sem-crase", "spec-never-mechanism",
             com_spec(troca(PLANNING_SPEC_OK,
                            "`tests/test_evento.py::test_payload_antigo_igual`",
                            "o teste do payload")),
             fragmento="sem o TESTE entre crases")

falsificante("spec-never-mechanism/prosa-fora-da-tabela", "spec-never-mechanism",
             com_spec(troca(PLANNING_SPEC_OK, "## Comportamento externo\n",
                            "duplicar o evento também não pode\n\n## Comportamento externo\n")),
             fragmento="fora da tabela")

falsificante("spec-never-mechanism/item-sem-o-que-nao-pode", "spec-never-mechanism",
             com_spec(troca(PLANNING_SPEC_OK,
                            "| consumidor da forma anterior recebe o payload sem os campos "
                            "antigos |", "| — |")),
             fragmento="sem o que não pode acontecer")

legitimo("spec-never-mechanism/conforme", "spec-never-mechanism",
         com_spec(PLANNING_SPEC_OK))

legitimo("spec-never-mechanism/nenhum-e-valido", "spec-never-mechanism",
         com_spec(troca(PLANNING_SPEC_OK,
                        "| Nunca | Mecanismo | Teste que falha sem ele |\n|---|---|---|\n"
                        + SECAO_NUNCA_OK + "\n", "nenhum\n")))

# ------------------------------------------------------------- spec-external-verified
falsificante("spec-external-verified/secao-ausente", "spec-external-verified",
             com_spec(seccao_fora(PLANNING_SPEC_OK, "Comportamento externo")),
             fragmento="seção obrigatória ausente: 'Comportamento externo'")

falsificante("spec-external-verified/verificacao-sem-forma", "spec-external-verified",
             com_spec(troca(PLANNING_SPEC_OK,
                            "executado: `python3 -m pytest tests/test_broker.py -q`",
                            "testei e funcionou")),
             fragmento="fora das formas")

falsificante("spec-external-verified/executado-sem-comando", "spec-external-verified",
             com_spec(troca(PLANNING_SPEC_OK,
                            "executado: `python3 -m pytest tests/test_broker.py -q`",
                            "executado: os testes")),
             fragmento="fora das formas")

falsificante("spec-external-verified/secao-vazia", "spec-external-verified",
             com_spec(troca(PLANNING_SPEC_OK,
                            "| Comportamento | Como foi verificado |\n|---|---|\n"
                            + SECAO_EXTERNO_OK + "\n", "")),
             fragmento="VAZIA")

falsificante("spec-external-verified/linha-sem-comportamento", "spec-external-verified",
             com_spec(troca(PLANNING_SPEC_OK,
                            "| o broker entrega o campo novo sem rejeitar a mensagem |",
                            "| — |")),
             fragmento="sem o comportamento")

legitimo("spec-external-verified/conforme", "spec-external-verified",
         com_spec(PLANNING_SPEC_OK))

for rotulo, forma in (("lido", "lido: `src/broker.py:40`"),
                      ("doc", "doc: https://broker.example/docs/campos"),
                      ("assumido", "assumido")):
    legitimo("spec-external-verified/forma-%s" % rotulo, "spec-external-verified",
             com_spec(troca(PLANNING_SPEC_OK,
                            "executado: `python3 -m pytest tests/test_broker.py -q`", forma),
                      status="WAITING_HUMAN_CHECKPOINT",
                      transitions=CADEIA_L45[:-1]))

# --------------------------------------------------------------- spec-external-assumed
# `assumido` com a entrega pós-PLANNING: a aprovação aconteceu sobre comportamento que
# ninguém verificou.
falsificante("spec-external-assumed/assumido-pos-planning", "spec-external-assumed",
             com_spec(troca(PLANNING_SPEC_OK,
                            "executado: `python3 -m pytest tests/test_broker.py -q`",
                            "assumido")),
             fragmento="bloqueia a aprovação")

falsificante("spec-external-assumed/assumido-em-negrito-tambem", "spec-external-assumed",
             com_spec(troca(PLANNING_SPEC_OK,
                            "executado: `python3 -m pytest tests/test_broker.py -q`",
                            "**Assumido**")),
             fragmento="bloqueia a aprovação")

# Antes da aprovação, `assumido` é a pergunta em aberto escrita — e é o certo.
legitimo("spec-external-assumed/assumido-na-sala-de-espera", "spec-external-assumed",
         com_spec(troca(PLANNING_SPEC_OK,
                        "executado: `python3 -m pytest tests/test_broker.py -q`", "assumido"),
                  status="WAITING_HUMAN_CHECKPOINT", transitions=CADEIA_L45[:-1]))

legitimo("spec-external-assumed/verificado-pos-planning", "spec-external-assumed",
         com_spec(PLANNING_SPEC_OK))

# --------------------------------------------- spec-line-budget: as seções de risco fora
# As duas seções de risco NÃO contam no teto de 40 linhas: contá-las ensinaria a declarar
# menos risco para caber. Trinta itens de 'Nunca pode acontecer' num Level 3 não avisam.
legitimo("spec-line-budget/secoes-de-risco-fora-do-teto", "spec-line-budget",
         com_spec(troca(PLANNING_SPEC_OK, SECAO_NUNCA_OK + "\n",
                        (SECAO_NUNCA_OK + "\n") * 30), level=3))

falsificante("breaking-consumers-evidence/breaking-sem-planning-em-disco",
             "breaking-consumers-evidence", com_contrato(None),
             fragmento="NÃO tem planning.md em disco")

falsificante("breaking-consumers-evidence/secao-de-consumers-ausente",
             "breaking-consumers-evidence",
             com_contrato(seccao_fora(CONTRATO_OK_L45, "Consumers encontrados")),
             fragmento="não tem a seção 'Consumers encontrados'")

falsificante("breaking-consumers-evidence/tabela-sem-comando-de-busca",
             "breaking-consumers-evidence",
             com_contrato(troca(CONTRATO_OK_L45,
                                '```bash\nrg -n "campaign.updated" --type py\n```',
                                "```bash\n```")),
             espera=[("breaking-consumers-evidence", "não traz COMANDO DE BUSCA")])

falsificante("breaking-consumers-evidence/comando-em-placeholder",
             "breaking-consumers-evidence",
             com_contrato(troca(CONTRATO_OK_L45,
                                'rg -n "campaign.updated" --type py',
                                "<comando real, ex: rg -n campaign.updated --type ts>")),
             espera=[("breaking-consumers-evidence", "não traz COMANDO DE BUSCA")])

falsificante("breaking-consumers-evidence/tabela-de-consumers-vazia",
             "breaking-consumers-evidence",
             com_contrato(troca(
                 CONTRATO_OK_L45,
                 "| relatorio de campanhas | `src/b.py:12` | le o campo status | quebra |\n",
                 "")),
             espera=[("breaking-consumers-evidence", "está VAZIA ou só com o placeholder")])

legitimo("breaking-consumers-evidence/busca-executada-e-tabela-preenchida",
         "breaking-consumers-evidence", com_contrato(CONTRATO_OK_L45))

legitimo("breaking-consumers-evidence/task-que-nao-declara-breaking",
         "breaking-consumers-evidence", com_estado(estado_l45()))

# ------------------------------------------------------------------- risk-review-verdict
RISK_REVIEW_OK = """# Revisão de risco — FEATURE-001

## Superfície de ataque

| Entrada | Origem | Confiável | Validação |
|---|---|---|---|
| payload do evento de campanha | outro serviço | não | schema do consumidor, em `src/a.py:8` |

## Autorização

- Quem pode executar: papel `operador-de-campanha`
- Onde a decisão é tomada: `src/a.py:1`
- É possível executar sem passar por ela: não, porque o scheduler roda com o escopo do papel

## Dado sensível

| Dado | Onde trafega | Onde repousa | Em log | Mascarado |
|---|---|---|---|---|
| telefone do destinatario | `src/b.py` | tabela de envio | não | sim |

## Falha e abuso

- O que acontece se chamarem duas vezes: a chave de idempotencia descarta o segundo disparo
- O que acontece se pararem no meio: a campanha fica em `enviando` e o scheduler reassume
- O que um ator malicioso tentaria primeiro: forjar o evento de campanha · mitigação: assinatura no barramento

## Reversibilidade

- A mudança é reversível: parcialmente
- O que não volta atrás: mensagem já entregue ao destinatario
- Referência ao plano de rollback: `rollback-plan.md`

## Achados

| Severidade | Achado | Ação exigida antes de implementar |
|---|---|---|
| relevante | o log de envio nao mascara o telefone em caso de erro | mascarar antes de implementar |

## Veredito

pode seguir com as ações listadas
"""



def com_risco(conteudo, estado_texto=None, rel=None):
    arvore = com_estado(estado_texto if estado_texto is not None else estado_l5())
    return arvore_com(arvore, rel if rel is not None else SAFETY, conteudo)


falsificante("risk-review-verdict/veredito-fora-do-vocabulario", "risk-review-verdict",
             com_risco(troca(RISK_REVIEW_OK, "pode seguir com as ações listadas",
                             "aprovado")),
             fragmento="fora do vocabulário do template")

falsificante("risk-review-verdict/dois-vereditos-na-mesma-linha", "risk-review-verdict",
             com_risco(troca(RISK_REVIEW_OK, "pode seguir com as ações listadas",
                             "pode seguir / não pode seguir")),
             fragmento="valores na mesma linha")

falsificante("risk-review-verdict/secao-ausente", "risk-review-verdict",
             com_risco(seccao_fora(RISK_REVIEW_OK, "Veredito")),
             fragmento="seção obrigatória ausente da revisão de risco")

falsificante("risk-review-verdict/secao-presente-e-vazia", "risk-review-verdict",
             com_risco(troca(RISK_REVIEW_OK,
                             "## Veredito\n\npode seguir com as ações listadas\n",
                             "## Veredito\n\n")),
             fragmento="está VAZIA")

falsificante("risk-review-verdict/veredito-em-placeholder", "risk-review-verdict",
             com_risco(troca(RISK_REVIEW_OK, "pode seguir com as ações listadas",
                             "<pode seguir | pode seguir com as ações listadas | "
                             "não pode seguir>")),
             fragmento="deixado em placeholder")

falsificante("risk-review-verdict/veredito-com-prosa-ao-redor", "risk-review-verdict",
             com_risco(troca(RISK_REVIEW_OK, "pode seguir com as ações listadas",
                             "pode seguir\n\nmas convem olhar o log depois")),
             fragmento="linhas de conteúdo")

# O CASO QUE DEFINE A REGRA: veredito BLOQUEANTE com a entrega já em implementação. O
# veredito não recomenda — bloqueia. Entrega que seguiu com ele seguiu contra o único
# artefato que olhou autorização, dado sensível e reversibilidade ANTES do código.
falsificante("risk-review-verdict/nao-pode-seguir-com-a-entrega-implementando",
             "risk-review-verdict",
             com_risco(troca(RISK_REVIEW_OK, "pode seguir com as ações listadas",
                             "não pode seguir"),
                       estado_texto=estado_l5(status="IMPLEMENTING_TASK",
                                              transitions=CADEIA_L45_IMPLEMENTANDO)),
             fragmento="o veredito BLOQUEIA, não recomenda")

legitimo("risk-review-verdict/veredito-conforme", "risk-review-verdict",
         com_risco(RISK_REVIEW_OK))

# `não pode seguir` com a entrega AINDA em planejamento é o veredito funcionando: ele
# bloqueou e a entrega não avançou.
legitimo("risk-review-verdict/nao-pode-seguir-com-a-entrega-parada",
         "risk-review-verdict",
         com_risco(troca(RISK_REVIEW_OK, "pode seguir com as ações listadas",
                         "não pode seguir"),
                   estado_texto=estado_l5(
                       status="WAITING_HUMAN_CHECKPOINT",
                       transitions=CADEIA_L45[:-1],
                       checkpoint=chk(status="pending", decision_quote=None,
                                      decision_ref=None, decision=None),
                       planning=plan(gate1_approved=False))))

# --------------------------------------------- planning-flag-has-section (DEC-015, item 1)
# O booleano de planejamento se ancora na SEÇÃO. PLANNING_L4_BLOCOS (no topo da suíte) é o
# L4 mínimo conforme: as onze seções que os três booleanos declaram, com conteúdo.
PLANNING_L4_BLOCOS_OK = "# Planejamento — FEATURE-001\n\n" + PLANNING_L4_BLOCOS


def com_blocos_l4(conteudo, estado_texto=None):
    arvore = com_estado(estado_texto if estado_texto is not None else estado_l45())
    return arvore_com(arvore, PLANNING, conteudo)


falsificante("planning-flag-has-section/tres-booleanos-sem-planning-em-disco",
             "planning-flag-has-section", com_estado(estado_l45()),
             espera=[("planning-flag-has-section", "NÃO tem planning.md em disco: falta "
                      "a seção 'abordagem escolhida'"),
                     ("planning-flag-has-section", "falta a seção 'riscos da entrega'"),
                     ("planning-flag-has-section",
                      "falta a seção 'compatibilidade entre prs'")])

# O CASO QUE DEFINE A REGRA: um achado POR SEÇÃO, cada um nomeando a sua e o booleano.
for _campo, _secao in (("design_doc_done", "Abordagem escolhida"),
                       ("design_doc_done", "Alternativas descartadas"),
                       ("design_doc_done", "Fluxo"),
                       ("design_doc_done", "Observabilidade"),
                       ("delivery_map_done", "Fases"),
                       ("delivery_map_done", "Checkpoints"),
                       ("delivery_map_done", "Estratégia de verificação"),
                       ("delivery_map_done", "Critério de conclusão"),
                       ("delivery_map_done", "Riscos da entrega"),
                       ("pr_strategy_done", "PRs planejados e ordem de merge"),
                       ("pr_strategy_done", "Compatibilidade entre PRs")):
    falsificante("planning-flag-has-section/secao-ausente-%s"
                 % _secao.lower().replace(" ", "-"),
                 "planning-flag-has-section",
                 com_blocos_l4(seccao_fora(PLANNING_L4_BLOCOS_OK, _secao)),
                 fragmento="declara planning.%s = true e planning.md NÃO tem a seção %r"
                 % (_campo, _secao.lower()))

falsificante("planning-flag-has-section/tabela-so-com-o-placeholder",
             "planning-flag-has-section",
             com_blocos_l4(troca(PLANNING_L4_BLOCOS_OK,
                                 "| lock distribuido | precisa de componente novo em "
                                 "producao |", "| <nome> | <motivo em 1 linha> |")),
             fragmento="seção 'Alternativas descartadas' de planning.md")

falsificante("planning-flag-has-section/lista-com-valor-em-placeholder",
             "planning-flag-has-section",
             com_blocos_l4(troca(troca(PLANNING_L4_BLOCOS_OK,
                                       "contador de disparo em 1 por janela", "<sinal>"),
                                 "idade da campanha vencida mais antiga cresce",
                                 "<sinal>")),
             fragmento="está VAZIA ou só com o placeholder do template")

falsificante("planning-flag-has-section/codigo-so-com-o-placeholder",
             "planning-flag-has-section",
             com_blocos_l4(troca(PLANNING_L4_BLOCOS_OK,
                                 "1. le as campanhas vencidas\n2. grava o claim e dispara",
                                 "<sequência em texto: gatilho → passos → resultado>")),
             fragmento="seção 'Fluxo' de planning.md")

legitimo("planning-flag-has-section/blocos-preenchidos", "planning-flag-has-section",
         com_blocos_l4(PLANNING_L4_BLOCOS_OK))

legitimo("planning-flag-has-section/booleano-false-nao-e-assunto-desta-regra",
         "planning-flag-has-section",
         com_estado(estado_l45(planning=plan(design_doc_done=False,
                                             delivery_map_done=False,
                                             pr_strategy_done=False))))

legitimo("planning-flag-has-section/level-3-isento", "planning-flag-has-section",
         com_estado(estado_l45(level=3)))

# DEC-016, D-3: na sala de espera, o booleano em `true` já é afirmação, e o humano decide
# o gate lendo o artefato. Em `false`, o bloco ainda por fazer não é assunto desta regra.
falsificante("planning-flag-has-section/sala-de-espera-com-booleano-sem-secao",
             "planning-flag-has-section",
             com_estado(estado_l45(status="WAITING_HUMAN_CHECKPOINT",
                                   transitions=CADEIA_L45[:-1])),
             fragmento="'WAITING_HUMAN_CHECKPOINT' declara planning.design_doc_done = true")

legitimo("planning-flag-has-section/sala-de-espera-com-booleanos-false",
         "planning-flag-has-section",
         com_estado(estado_l45(status="WAITING_HUMAN_CHECKPOINT",
                               transitions=CADEIA_L45[:-1],
                               planning=plan(design_doc_done=False,
                                             delivery_map_done=False,
                                             pr_strategy_done=False))))

# Classe `integridade`: fechar a entrega NÃO silencia a fabricação. O par prova os dois
# lados — fechada com os blocos ausentes reprova; fechada com os blocos preenchidos não.
def estado_l45_fechado(**kwargs):
    """L4 em DONE com final_status no enum: a forma do exemplar L4, que é isenta para as
    regras de classe `progressao`."""
    return estado_l45(status="DONE", final_status="closed",
                      transitions=CADEIA_L45_IMPLEMENTANDO + [
                          {"from": "IMPLEMENTING_TASK", "to": "DONE",
                           "at": "2026-03-01T11:00:00Z"}],
                      next_action="nenhuma: entrega fechada", **kwargs)


falsificante("planning-flag-has-section/entrega-fechada-nao-silencia",
             "planning-flag-has-section",
             com_blocos_l4(seccao_fora(PLANNING_L4_BLOCOS_OK, "Fluxo"),
                           estado_texto=estado_l45_fechado()),
             fragmento="declara planning.design_doc_done = true e planning.md NÃO tem a "
                       "seção 'fluxo'")

legitimo("planning-flag-has-section/entrega-fechada-com-blocos-preenchidos",
         "planning-flag-has-section",
         com_blocos_l4(PLANNING_L4_BLOCOS_OK, estado_texto=estado_l45_fechado()))

# ----------------------------------------------- safety-flag-has-section (DEC-015, item 2)
SAFETY_DOIS_BLOCOS_OK = (RISK_REVIEW_OK + "\n"
                         + ROLLBACK_PLAN_OK.split("\n", 1)[1])

falsificante("safety-flag-has-section/l5-risco-declarado-sem-safety-em-disco",
             "safety-flag-has-section",
             com_estado(estado_l5()),
             fragmento="declara planning.risk_review_done = true e a entrega NÃO tem "
                       "safety.md em disco")

for _secao in ("Superfície de ataque", "Autorização", "Dado sensível", "Falha e abuso",
               "Reversibilidade", "Achados", "Veredito"):
    falsificante("safety-flag-has-section/risco-sem-%s" % _secao.lower().replace(" ", "-"),
                 "safety-flag-has-section",
                 com_risco(seccao_fora(RISK_REVIEW_OK, _secao)),
                 fragmento="declara planning.risk_review_done = true e safety.md NÃO tem "
                           "a seção %r" % _secao.lower())

falsificante("safety-flag-has-section/bloco-de-risco-inteiro-apagado",
             "safety-flag-has-section",
             com_risco("# Segurança e reversibilidade — FEATURE-001\n"),
             espera=[("safety-flag-has-section", "NÃO tem a seção 'superfície de ataque'"),
                     ("safety-flag-has-section", "NÃO tem a seção 'veredito'")])

for _secao in ("O que pode dar errado", "Desligar sem reverter", "Reverter"):
    falsificante("safety-flag-has-section/rollback-sem-%s"
                 % _secao.lower().replace(" ", "-"),
                 "safety-flag-has-section",
                 com_rollback(seccao_fora(ROLLBACK_PLAN_OK, _secao),
                              estado_texto=estado_l45(planning=plan(
                                  is_operational=True, rollback_plan_done=True))),
                 fragmento="declara planning.rollback_plan_done = true e safety.md NÃO "
                           "tem a seção %r" % _secao.lower())

falsificante("safety-flag-has-section/rollback-com-desligar-em-placeholder",
             "safety-flag-has-section",
             com_rollback(troca(troca(troca(
                 ROLLBACK_PLAN_OK,
                 "feature flag `scheduler_campanhas`", "<feature flag, config>"),
                 "`python3 -m tools.flags off scheduler_campanhas`", "`<comando>`"),
                 "um ciclo de scheduler, medido em 60s no ambiente de homologacao",
                 "<estimativa com base em quê>"),
                 estado_texto=estado_l45(planning=plan(is_operational=True,
                                                       rollback_plan_done=True))),
             fragmento="seção 'Desligar sem reverter' de safety.md")

legitimo("safety-flag-has-section/l5-dois-blocos-preenchidos", "safety-flag-has-section",
         com_risco(SAFETY_DOIS_BLOCOS_OK,
                   estado_texto=estado_l5(planning=plan(rollback_plan_done=True))))

# `Dados` é condicional (migração ou escrita de schema): apagá-la é a deleção legítima.
legitimo("safety-flag-has-section/rollback-sem-secao-dados-e-conforme",
         "safety-flag-has-section",
         com_rollback(ROLLBACK_PLAN_OK,
                      estado_texto=estado_l45(planning=plan(is_operational=True,
                                                            rollback_plan_done=True))))

# L4 operacional sem risco de segurança: só o bloco de rollback, e nada a acusar.
legitimo("safety-flag-has-section/sem-risco-declarado-bloco-de-risco-pode-faltar",
         "safety-flag-has-section",
         com_rollback(ROLLBACK_PLAN_OK,
                      estado_texto=estado_l45(planning=plan(is_operational=True,
                                                            rollback_plan_done=True,
                                                            risk_review_done=False))))

falsificante("safety-flag-has-section/entrega-fechada-nao-silencia",
             "safety-flag-has-section",
             com_risco(seccao_fora(RISK_REVIEW_OK, "Veredito"),
                       estado_texto=estado_l45_fechado(level=5, planning=plan(
                           risk_review_done=True))),
             fragmento="declara planning.risk_review_done = true e safety.md NÃO tem a "
                       "seção 'veredito'")

legitimo("safety-flag-has-section/entrega-fechada-com-blocos-preenchidos",
         "safety-flag-has-section",
         com_risco(SAFETY_DOIS_BLOCOS_OK,
                   estado_texto=estado_l45_fechado(level=5, planning=plan(
                       risk_review_done=True, rollback_plan_done=True))))

# DEC-016, D-2: o PLANO de rollback feito, sem exercício, é o estado certo de quem ainda
# não tem código. Antes, a seção de validação vazia reprovava o plano e nenhuma L4
# operacional tinha caminho legítimo para TASKING.
legitimo("safety-flag-has-section/plano-de-rollback-sem-validacao-e-conforme",
         "safety-flag-has-section",
         com_rollback(seccao_fora(ROLLBACK_PLAN_OK, "Validação do rollback"),
                      estado_texto=estado_l45(planning=plan(is_operational=True,
                                                            rollback_plan_done=True))))

# DEC-016, D-3: na sala de espera, o booleano em `true` já exige o bloco em disco.
falsificante("safety-flag-has-section/sala-de-espera-com-booleano-sem-secao",
             "safety-flag-has-section",
             com_estado(estado_l5(status="WAITING_HUMAN_CHECKPOINT",
                                  transitions=CADEIA_L45[:-1])),
             fragmento="'WAITING_HUMAN_CHECKPOINT' declara planning.risk_review_done = true")

legitimo("safety-flag-has-section/sala-de-espera-com-booleanos-false",
         "safety-flag-has-section",
         com_estado(estado_l5(status="WAITING_HUMAN_CHECKPOINT",
                              transitions=CADEIA_L45[:-1],
                              planning=plan(risk_review_done=False,
                                            rollback_plan_done=False))))

# -------------------------------------------------------- delivery-map-parallel-disjoint
MAPA_OK = """# Mapa da entrega — FEATURE-001

## Fases

| Fase | Entrega observável | Tasks | Depende de |
|---|---|---|---|
| scheduler | o disparo acontece no horario | TASK-001 | nenhuma |
| metrica | a fila fica observavel | TASK-002 | scheduler |

## Tasks paralelas

| Grupo | Tasks | Arquivos disjuntos conferidos |
|---|---|---|
| fase 2 | TASK-001, TASK-002 | sim |

## Checkpoints

| Checkpoint | Gate | Antes de qual fase | Obrigatório |
|---|---|---|---|
| CHK-001 | 1 | scheduler | true |

## Estratégia de verificação

- Por task: `python3 -m pytest tests -q`
- Da entrega inteira: `python3 -m pytest tests -q`
- Baseline capturado em: ver verification_baseline no estado

## Critério de conclusão

- o disparo roda por sete dias sem duplicidade, medido pelo contador por campanha

## Riscos da entrega

| Risco | Fase afetada | Mitigação |
|---|---|---|
| RISK-001 | scheduler | chave de idempotencia por campanha |
"""

LINHA_TASK_002_DISJUNTA = ("| TASK-002 | expor a metrica de fila | — | `src/c.py` | "
                           "alterar o scheduler | `python3 -m pytest tests -q` | — |\n")
LINHA_TASK_002_SOBREPOSTA = troca(LINHA_TASK_002_DISJUNTA, "`src/c.py`", "`src/a.py`")


def com_mapa(mapa, linha_002=LINHA_TASK_002_DISJUNTA, rel=None):
    arvore = com_estado(estado_l45())
    if rel is not None:
        arvore = arvore_com(arvore, rel, mapa)
    else:
        arvore = arvore_com(arvore, PLANNING, planning(mapa=mapa))
    return arvore_com(arvore, INTAKE, INTAKE_OK + linha_002)


falsificante("delivery-map-parallel-disjoint/grupo-paralelo-com-arquivo-em-comum",
             "delivery-map-parallel-disjoint",
             com_mapa(MAPA_OK, linha_002=LINHA_TASK_002_SOBREPOSTA),
             fragmento="o mapa diz paralelo e a fronteira diz sequencial",
             severidade="erro", exit_esperado=None,
             severidade_esperada={"delivery-map-parallel-disjoint": "erro"})

falsificante("delivery-map-parallel-disjoint/disjuncao-declarada-como-nao-conferida",
             "delivery-map-parallel-disjoint",
             com_mapa(troca(MAPA_OK, "| fase 2 | TASK-001, TASK-002 | sim |",
                            "| fase 2 | TASK-001, TASK-002 | não |")),
             fragmento="NÃO conferida",
             severidade="aviso", exit_esperado=None,
             severidade_esperada={"delivery-map-parallel-disjoint": "aviso"})

legitimo("delivery-map-parallel-disjoint/grupo-paralelo-disjunto",
         "delivery-map-parallel-disjoint", com_mapa(MAPA_OK))

# Seção (OPCIONAL) DELETADA é a forma correta quando não há task simultânea — e não pode
# virar achado, porque isso empurraria o artefato a declarar grupo que não existe.
legitimo("delivery-map-parallel-disjoint/secao-opcional-deletada",
         "delivery-map-parallel-disjoint",
         com_mapa(seccao_fora(MAPA_OK, "Tasks paralelas")))

# ----- state-form-comprehensible: a FORMA dos campos que nasceram com o Level 4/5
# Mesma divisão TIPO x GATE das famílias anteriores: o TIPO é integridade e NUNCA silencia,
# nem em entrega congelada; o GATE é das regras de L4/L5. Sem estes casos, as checagens de
# tipo abaixo são chamadas de achado que nenhuma entrada alcança — e mutation as mostra
# VIVAS, que é a forma mais barata de uma trava existir no código e não existir de fato.
falsificante("state-form/rollback-validated-como-string", "state-form-comprehensible",
             com_estado(estado_l45(rollback_validated="true")),
             fragmento="coerção NÃO declara nada")

falsificante("state-form/rollback-required-como-inteiro", "state-form-comprehensible",
             com_estado(estado_l45(rollback_required=1)),
             fragmento="rollback_required veio como inteiro")

falsificante("state-form/risks-como-string", "state-form-comprehensible",
             com_estado(estado_l45(risks="RISK-001")),
             fragmento="campo 'risks' veio como string")

falsificante("state-form/cross-delivery-depends-on-como-string",
             "state-form-comprehensible",
             com_estado(estado_l45(cross_delivery_dependencies={
                 "depends_on": "FEATURE-002", "conflicts_with": []})),
             fragmento="cross_delivery_dependencies.depends_on veio como string")

falsificante("state-form/cross-delivery-como-lista", "state-form-comprehensible",
             com_estado(estado_l45(cross_delivery_dependencies=[])),
             fragmento="container 'cross_delivery_dependencies' veio como lista")

falsificante("state-form/task-issue-como-numero", "state-form-comprehensible",
             com_estado(estado_l45(tarefa={"task_issue": 42})),
             fragmento="tasks.TASK-001.task_issue veio como inteiro")

falsificante("state-form/contains-breaking-change-como-string",
             "state-form-comprehensible",
             com_estado(estado_l45(tarefa={"contains_breaking_change": "true"})),
             fragmento="declara breaking change")

# ------------------------------------------------------------------ cross-delivery-conflict
ENTREGA_2 = ".ai/deliveries/FEATURE-002"
ESTADO_2 = ENTREGA_2 + "/delivery-state.json"
INTAKE_2 = ENTREGA_2 + "/intake.md"
INTAKE_OUTRA_ENTREGA = ("# Intake — trocar o repositorio de campanhas\n\n## Fatias\n\n"
                        + FATIAS_CABECALHO
                        + "| TASK-010 | trocar o repositorio | — | `src/a.py` | "
                        "alterar o scheduler | `python3 -m pytest tests -q` | — |\n")


def estado_segundo(final_status=None, status="TASKING"):
    dados = json.loads(json.dumps(ESTADO_L45_DADOS))
    dados["id"] = "FEATURE-002"
    dados["title"] = "trocar o repositorio de campanhas"
    dados["status"] = status
    dados["final_status"] = final_status
    dados["tasks"] = {
        "TASK-010": {"status": "pending",
                     "contains_breaking_change": False, "task_issue": None}}
    if final_status is not None:
        dados["transitions"] = CADEIA_L45 + [
            {"from": "TASKING", "to": "BLOCKED", "at": "2026-03-01T10:40:00Z"}]
        dados["status"] = "BLOCKED"
        dados["next_action"] = "entrega congelada: ver open_questions"
        dados["open_questions"] = ["congelada por decisao de produto"]
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


def com_duas_entregas(final_status=None):
    arvore = com_estado(estado_l45())
    arvore = arvore_com(arvore, INTAKE_2, INTAKE_OUTRA_ENTREGA)
    return arvore_com(arvore, ESTADO_2, estado_segundo(final_status=final_status))


# O achado sai nas DUAS entregas, e os dois fragmentos provam isso: quem lê o estado de uma
# precisa saber que a outra disputa o mesmo arquivo, e achado só numa delas é metade da
# informação na metade que ninguém está lendo.
falsificante("cross-delivery-conflict/mesmo-arquivo-em-duas-entregas-abertas",
             "cross-delivery-conflict", com_duas_entregas(),
             espera=[("cross-delivery-conflict",
                      "também em .ai/deliveries/FEATURE-002"),
                     ("cross-delivery-conflict",
                      "também em .ai/deliveries/FEATURE-001")],
             severidade="aviso", exit_esperado=None,
             severidade_esperada={"cross-delivery-conflict": "aviso"})

# As DUAS formas de entrega parada, e as duas por exit code: `closed` e `frozen` são os
# dois membros do enum delivery_final_status, e a regra os trata pela ISENÇÃO, não pelo
# valor. Um caso só provaria metade da família.
legitimo("cross-delivery-conflict/uma-das-entregas-encerrada",
         "cross-delivery-conflict", com_duas_entregas(final_status="closed"))

legitimo("cross-delivery-conflict/uma-das-entregas-congelada",
         "cross-delivery-conflict", com_duas_entregas(final_status="frozen"))

legitimo("cross-delivery-conflict/entrega-sozinha-nao-disputa",
         "cross-delivery-conflict", com_estado(estado_l45()))


# ===========================================================================================
# CLOSEOUT — follow-up, retenção, arquivo morto e os dois artefatos de fechamento
# ===========================================================================================
#
# O chão desta família é uma entrega Level 4 que chegou a DONE: é o único ponto em que
# `final_status` da família `closed*` é coerente com o `status`, e é onde todas as regras do
# fechamento mordem.

CADEIA_CLOSEOUT = CADEIA_PR + [
    {"from": "REVIEWING_PR", "to": "WAITING_HUMAN_REVIEW", "at": "2026-04-01T11:00:00Z"},
    {"from": "WAITING_HUMAN_REVIEW", "to": "MERGED_OR_ACCEPTED",
     "at": "2026-04-01T12:00:00Z"},
    {"from": "MERGED_OR_ACCEPTED", "to": "CLOSEOUT", "at": "2026-04-01T13:00:00Z"},
    {"from": "CLOSEOUT", "to": "DONE", "at": "2026-04-01T14:00:00Z"},
]

AUDIT_REL = ".ai/deliveries/_archive/FEATURE-001-audit.json"
CLOSEOUT_REL = ENTREGA + "/closeout.md"

FU_OK = {
    "title": "cobrir o filtro por tags no repository",
    "priority": "low",
    "status": "open",
    "required_before_closeout": False,
    "backlog_ref": None,
    "source": "pr-review-PR-001.md",
}

RETENCAO_OK = {
    "strategy": "archive_closeout_only",
    "closeout_summary_path": CLOSEOUT_REL,
    "audit_record_path": AUDIT_REL,
    "transient_artifacts_removed": False,
    "durable_knowledge_updated": [],
}


def fu(**campos):
    """Overrides do item FU-001. KeyError REMOVE a chave."""
    return campos


def ret(**campos):
    """Overrides do bloco artifact_retention{}. KeyError REMOVE a chave."""
    return campos


def estado_closeout(item=None, sem_followups=False, retencao=None, sem_retencao=False,
                    **campos):
    """Texto JSON do estado de uma entrega Level 4 em DONE, conforme, com os deltas."""
    dados = json.loads(json.dumps(ESTADO_L4_DADOS))
    dados["status"] = "DONE"
    dados["current_stage"] = "fechamento"
    dados["transitions"] = json.loads(json.dumps(CADEIA_CLOSEOUT))
    dados["updated_at"] = "2026-04-01T14:00:00Z"
    dados["next_action"] = "nenhuma: a entrega esta fechada"
    dados["prs"]["PR-001"]["status"] = "merged"
    dados["follow_ups"] = {"FU-001": dict(FU_OK)}
    dados["artifact_retention"] = dict(RETENCAO_OK)
    dados["decisions"] = []
    dados["final_status"] = "closed"
    if sem_followups:
        dados.pop("follow_ups", None)
    elif item is not None:
        alvo = dados["follow_ups"]["FU-001"]
        for chave, valor in item.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    if sem_retencao:
        dados.pop("artifact_retention", None)
    elif retencao is not None:
        alvo = dados["artifact_retention"]
        for chave, valor in retencao.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    for chave, valor in campos.items():
        if valor is KeyError:
            dados.pop(chave, None)
        else:
            dados[chave] = valor
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


CLOSEOUT_OK = """# Closeout — FEATURE-001

## Resultado

- Entrega: FEATURE-001
- Objetivo original: versionar o payload do evento campaign.updated
- Entregue: o evento passou a carregar a versao do payload, e o consumidor interno le as duas
- Diferenca entre o planejado e o entregue: nenhuma

## Requisitos

| REQ | Atendido | Onde se verifica |
|---|---|---|
| REQ-001 | sim | `tests/test_a.py::test_versao_do_payload` |

## PRs

| PR | Status | Mudancas pedidas pelo humano |
|---|---|---|
| PR-001 | merged | 0 |

## Verificacao final

- Comando: `python3 -m pytest tests -q`
- Resultado: 14 passaram, 1 falhou
- Falhas remanescentes: `tests/test_legado.py::test_relatorio`
- Comparacao com o baseline: igual — a falha remanescente ja estava no baseline

## Follow-ups

| FU | Titulo | Prioridade | Obrigatorio antes do closeout | Referencia |
|---|---|---|---|---|
| FU-001 | cobrir o filtro por tags no repository | low | false | pendente |

## Riscos residuais

| RISK | Descricao | Tratamento | Aceito por |
|---|---|---|---|
| RISK-001 | o payload versionado cresce em 12 bytes por evento | aceito | @mantenedora |

## Conhecimento duravel produzido

- Decisoes registradas: nenhuma
- Padroes adicionados a `.ai/context/`: nenhum
- Regras adicionadas ao `AGENTS.md`: nenhuma

## Retencao aplicada

- Estrategia: archive_closeout_only
- Artefatos transitorios removidos: nao
- Registro de auditoria: `.ai/deliveries/_archive/FEATURE-001-audit.json`

## Status final

closed
"""

LEARNING_OK = """# Learning Update — FEATURE-001

## Padrao reutilizavel

nenhum

## Pitfall

- nenhum

## Gate 4

- Isto deve virar regra do repositorio: nao
- Checkpoint: nao aplicavel
"""


def learning_com_debito(alternativa):
    return LEARNING_OK.replace("## Gate 4", """## Debito reconhecido proposto

| Padrao | Evidencia | Alternativa |
|---|---|---|
| o repository legado concatena o mapeamento de erro em cada metodo | `src/b.py` | %s |

## Gate 4""" % alternativa, 1)


AUDIT_OK_DADOS = {
    "audit_schema_version": "1.0",
    "delivery_id": "FEATURE-001",
    "title": "versionar o payload do evento campaign.updated",
    "level": 4,
    "risk": "high",
    "opened_at": "2026-04-01T09:00:00Z",
    "closed_at": "2026-04-01T14:00:00Z",
    "final_status": "closed",
    "transitions": CADEIA_CLOSEOUT,
    "metrics": {
        "lead_time_total_hours": 5,
        "lead_time_by_phase_hours": {"PLANNING": 0.17, "IMPLEMENTING_TASK": 0.33},
        "human_wait_hours": 1,
        "prs_total": 1,
        "request_changes_total": 0,
        "ci_green_first_try": None,
        "regressions_detected": 1,
        "followups_required_created": 0,
        "followups_required_closed": 0,
        "tokens_by_model": {},
        "sources": {
            "lead_time": "transitions",
            "human_wait": "transitions",
            "prs": "collect.sh",
            "request_changes": "collect.sh",
            "regressions": "delivery-state.json",
            "followups": "delivery-state.json",
        },
    },
    "decisions": [],
    "follow_ups": [{"id": "FU-001", "status": "open",
                    "required_before_closeout": False}],
    "durable_knowledge": [],
    "closeout_summary_path": CLOSEOUT_REL,
}


def audit(metrics=None, sem_metrics=False, metrics_bruto=KeyError, **campos):
    """Texto JSON do registro de auditoria conforme, com os deltas aplicados.

    `metrics` aplica deltas DENTRO do bloco; `sem_metrics` REMOVE o bloco; `metrics_bruto`
    o SUBSTITUI por um valor de outro tipo. Os três são casos distintos, e o segundo e o
    terceiro são exatamente o que audit-record-schema existe para acusar."""
    dados = json.loads(json.dumps(AUDIT_OK_DADOS))
    if sem_metrics:
        dados.pop("metrics", None)
    elif metrics_bruto is not KeyError:
        dados["metrics"] = metrics_bruto
    elif metrics is not None:
        alvo = dados["metrics"]
        for chave, valor in metrics.items():
            if valor is KeyError:
                alvo.pop(chave, None)
            else:
                alvo[chave] = valor
    for chave, valor in campos.items():
        if valor is KeyError:
            dados.pop(chave, None)
        else:
            dados[chave] = valor
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


def com_closeout(estado_texto=None, closeout=CLOSEOUT_OK, learning=LEARNING_OK,
                 auditoria=None):
    """Árvore com o estado de fechamento, o closeout e o registro de auditoria.

    O bloco de aprendizado mora no closeout, antes de `Conhecimento duravel produzido`, como
    no template: `learning` é esse bloco com o título de arquivo, que é descartado."""
    arvore = com_estado(estado_texto if estado_texto is not None else estado_closeout())
    if closeout is not None:
        if learning is not None:
            bloco = learning.split("\n", 1)[1].strip("\n") + "\n\n"
            marca = "## Conhecimento duravel produzido"
            closeout = closeout.replace(marca, bloco + marca, 1) \
                if marca in closeout else closeout + "\n" + bloco
        arvore = arvore_com(arvore, CLOSEOUT_REL, closeout)
    arvore = arvore_com(arvore, AUDIT_REL,
                        auditoria if auditoria is not None else audit())
    return arvore


# ---------------------------------------------------------------- state-closed-followup
# O CASO QUE DEFINE A REGRA: entrega que fecha com dívida obrigatória ABERTA fecha mentindo,
# e o valor correto para ela existe no enum.
falsificante("state-closed-followup/closed-com-obrigatorio-aberto",
             "state-closed-followup",
             com_closeout(estado_closeout(fu(required_before_closeout=True,
                                             status="open"))),
             fragmento="fecha com dívida obrigatória aberta fecha mentindo")

# AUSÊNCIA DO CAMPO CONTA COMO OBRIGATÓRIO. É o default fail-closed: a saída mais curta não
# é escrever false, é não escrever o campo.
falsificante("state-closed-followup/required-ausente-conta-como-obrigatorio",
             "state-closed-followup",
             com_closeout(estado_closeout(fu(required_before_closeout=KeyError,
                                             status="open"))),
             fragmento="fecha com dívida obrigatória aberta")

# STATUS FORA DO ENUM CONTA COMO ABERTO. Trocar a caixa de uma letra não fecha a entrega com
# dívida em pé — é a mesma construção de ai_review_mode, onde valor desconhecido conta como
# `independent`.
falsificante("state-closed-followup/status-caixa-trocada-conta-como-aberto",
             "state-closed-followup",
             com_closeout(estado_closeout(fu(required_before_closeout=True,
                                             status="Tracked"))),
             fragmento="fecha com dívida obrigatória aberta")

falsificante("state-closed-followup/status-ausente-conta-como-aberto",
             "state-closed-followup",
             com_closeout(estado_closeout(fu(required_before_closeout=True,
                                             status=KeyError))),
             fragmento="status ausente")

# COERÇÃO NÃO DISPENSA: "false" string é valor PRESENTE de tipo errado, e não dispensa o
# follow-up. A forma é acusada por state-form-comprehensible, o gate por esta regra.
falsificante("state-closed-followup/required-false-string-nao-dispensa",
             "state-closed-followup",
             com_closeout(estado_closeout(fu(required_before_closeout="false",
                                             status="open"))),
             espera=[("state-closed-followup", "dívida obrigatória aberta"),
                     ("state-form-comprehensible", "COERÇÃO NÃO DISPENSA")])

# O MEMBRO NOVO DA FAMÍLIA: closed_with_required_follow_up_tracked entrou no enum sem que
# nenhuma regra fosse reescrita, porque a verificação da família sempre foi por prefixo.
falsificante("state-closed-followup/familia-por-prefixo-tambem-morde",
             "state-closed-followup",
             com_closeout(estado_closeout(
                 fu(required_before_closeout=True, status="open"),
                 final_status="closed_with_required_follow_up_tracked")),
             fragmento="closed_with_required_follow_up_tracked")

# O PAR QUE PROVA A REGRA: o MESMO follow-up obrigatório aberto, com o final_status que a
# situação pede, PASSA. A regra não existe para proibir dívida — existe para proibir
# fechamento com dívida.
legitimo("state-closed-followup/blocked-by-required-follow-up-passa",
         "state-closed-followup",
         com_closeout(estado_closeout(
             fu(required_before_closeout=True, status="open"),
             status="BLOCKED_BY_REQUIRED_FOLLOW_UP",
             final_status="blocked_by_required_follow_up",
             transitions=CADEIA_CLOSEOUT[:-1] + [
                 {"from": "CLOSEOUT", "to": "BLOCKED_BY_REQUIRED_FOLLOW_UP",
                  "at": "2026-04-01T14:00:00Z"}],
             next_action="abrir a issue do FU-001 e registrar o numero em backlog_ref")))

legitimo("state-closed-followup/obrigatorio-tracked-passa",
         "state-closed-followup",
         com_closeout(estado_closeout(
             fu(required_before_closeout=True, status="tracked",
                backlog_ref="#42"),
             final_status="closed_with_required_follow_up_tracked")))

legitimo("state-closed-followup/nao-obrigatorio-aberto-passa",
         "state-closed-followup", com_closeout())

legitimo("state-closed-followup/entrega-aberta-nao-e-fechamento",
         "state-closed-followup",
         com_closeout(estado_closeout(fu(required_before_closeout=True, status="open"),
                                      status="CLOSEOUT", final_status=None,
                                      transitions=CADEIA_CLOSEOUT[:-1])))

# ----------------------------------------------------------------- followup-tracked-ref
falsificante("followup-tracked-ref/tracked-sem-referencia", "followup-tracked-ref",
             com_closeout(estado_closeout(fu(status="tracked", backlog_ref=None))),
             fragmento="follow-up aberto com outro nome")

falsificante("followup-tracked-ref/tracked-com-placeholder", "followup-tracked-ref",
             com_closeout(estado_closeout(fu(status="tracked",
                                             backlog_ref="<#issue>"))),
             fragmento="follow-up aberto com outro nome")

falsificante("followup-tracked-ref/tracked-com-campo-ausente", "followup-tracked-ref",
             com_closeout(estado_closeout(fu(status="tracked",
                                             backlog_ref=KeyError))),
             fragmento="backlog_ref ausente")

legitimo("followup-tracked-ref/tracked-com-numero", "followup-tracked-ref",
         com_closeout(estado_closeout(fu(status="tracked", backlog_ref="#42"))))

legitimo("followup-tracked-ref/tracked-com-url", "followup-tracked-ref",
         com_closeout(estado_closeout(
             fu(status="tracked",
                backlog_ref="<https://github.com/org/repo/issues/42>"))))

# Follow-up ABERTO sem referência não é achado desta regra: dívida aberta é dívida, e quem a
# cobra é state-closed-followup quando a entrega tenta fechar.
legitimo("followup-tracked-ref/aberto-sem-referencia-nao-e-achado",
         "followup-tracked-ref", com_closeout())

# --------------------------------------------------------------------- retention-order
falsificante("retention-order/removido-sem-registro", "retention-order",
             com_closeout(estado_closeout(retencao=ret(
                 transient_artifacts_removed=True, audit_record_path=None))),
             fragmento="registro ANTES da remoção")

falsificante("retention-order/removido-com-caminho-inexistente", "retention-order",
             com_closeout(estado_closeout(retencao=ret(
                 transient_artifacts_removed=True,
                 audit_record_path=".ai/deliveries/_archive/FEATURE-999-audit.json"))),
             fragmento="NÃO existe em disco")

falsificante("retention-order/removido-com-placeholder", "retention-order",
             com_closeout(estado_closeout(retencao=ret(
                 transient_artifacts_removed=True,
                 audit_record_path="<caminho do -audit.json>"))),
             fragmento="registro ANTES da remoção")

legitimo("retention-order/removido-com-registro-em-disco", "retention-order",
         com_closeout(estado_closeout(retencao=ret(
             transient_artifacts_removed=True,
             strategy="delete_transient_artifacts"))))

legitimo("retention-order/nao-removido-sem-registro", "retention-order",
         com_closeout(estado_closeout(retencao=ret(
             transient_artifacts_removed=False, audit_record_path=None))))

# -------------------------------------------------------------------- audit-record-schema
falsificante("audit-record-schema/sem-bloco-metrics", "audit-record-schema",
             com_closeout(auditoria=audit(sem_metrics=True)),
             fragmento="sem o bloco 'metrics'")

falsificante("audit-record-schema/sem-closed-at", "audit-record-schema",
             com_closeout(auditoria=audit(closed_at=KeyError)),
             fragmento="sem 'closed_at' utilizável")

falsificante("audit-record-schema/sem-delivery-id", "audit-record-schema",
             com_closeout(auditoria=audit(delivery_id=None)),
             fragmento="sem 'delivery_id' utilizável")

falsificante("audit-record-schema/schema-version-placeholder", "audit-record-schema",
             com_closeout(auditoria=audit(audit_schema_version="<versao>")),
             fragmento="sem 'audit_schema_version' utilizável")

falsificante("audit-record-schema/metrics-como-lista", "audit-record-schema",
             com_closeout(auditoria=audit(metrics_bruto=[])),
             fragmento="veio como lista")

falsificante("audit-record-schema/json-invalido", "audit-record-schema",
             com_closeout(auditoria="{\"audit_schema_version\": \"1.0\",}\n"),
             fragmento="não é JSON válido")

falsificante("audit-record-schema/topo-nao-e-objeto", "audit-record-schema",
             com_closeout(auditoria="[]\n"),
             fragmento="não é objeto")

legitimo("audit-record-schema/conforme", "audit-record-schema", com_closeout())

# Versão 1.1 (DEC-014, S4): nível inicial, final e cada reclassificação, com o motivo.
NIVEIS_11 = {"audit_schema_version": "1.1", "level_initial": 4, "level_final": 3}

falsificante("audit-record-schema/reclassificacao-sem-motivo", "audit-record-schema",
             com_closeout(auditoria=audit(reclassifications=[{"from": 4, "to": 3}],
                                          **NIVEIS_11)),
             fragmento="sem 'reason' utilizável")

falsificante("audit-record-schema/reclassificacao-motivo-placeholder", "audit-record-schema",
             com_closeout(auditoria=audit(reclassifications=[
                 {"from": 4, "to": 3, "reason": "<frase>"}], **NIVEIS_11)),
             fragmento="sem 'reason' utilizável")

falsificante("audit-record-schema/reclassificacao-mesmo-nivel", "audit-record-schema",
             com_closeout(auditoria=audit(reclassifications=[
                 {"from": 3, "to": 3, "reason": "nada mudou"}],
                 audit_schema_version="1.1", level_initial=3, level_final=3)),
             fragmento="de um nível de 1 a 5 para outro")

falsificante("audit-record-schema/ultima-nao-termina-no-final", "audit-record-schema",
             com_closeout(auditoria=audit(reclassifications=[
                 {"from": 4, "to": 2, "reason": "a spec mostrou um módulo só"}],
                 **NIVEIS_11)),
             fragmento="termina em 2 e level_final é 3")

falsificante("audit-record-schema/nivel-fora-do-enum", "audit-record-schema",
             com_closeout(auditoria=audit(audit_schema_version="1.1", level_initial=7,
                                          level_final=3, reclassifications=[])),
             fragmento="'level_initial' é 7")

falsificante("audit-record-schema/campos-de-nivel-sob-versao-1-0", "audit-record-schema",
             com_closeout(auditoria=audit(level_initial=3, level_final=3,
                                          reclassifications=[])),
             fragmento="os campos de nível são da versão 1.1")

legitimo("audit-record-schema/versao-1-1-com-descida", "audit-record-schema",
         com_closeout(auditoria=audit(reclassifications=[
             {"from": 4, "to": 3, "reason": "a spec mostrou um módulo só"}], **NIVEIS_11)))

legitimo("audit-record-schema/versao-1-1-niveis-sem-fonte", "audit-record-schema",
         com_closeout(auditoria=audit(audit_schema_version="1.1", level_initial=None,
                                      level_final=None, reclassifications=[])))

# ------------------------------------------------------------------------ audit-no-person
falsificante("audit-no-person/campo-author", "audit-no-person",
             com_closeout(auditoria=audit(metrics={"author": "@alguem"})),
             fragmento="identificador de pessoa")

falsificante("audit-no-person/campo-reviewer-aninhado", "audit-no-person",
             com_closeout(auditoria=audit(metrics={
                 "request_changes_by_reviewer": {"@alguem": 2}})),
             fragmento="identificador de pessoa")

falsificante("audit-no-person/campo-em-portugues", "audit-no-person",
             com_closeout(auditoria=audit(metrics={"aprovador": None})),
             fragmento="identificador de pessoa")

legitimo("audit-no-person/conforme", "audit-no-person", com_closeout())

# ------------------------------------------------------------- metrics-source-required
falsificante("metrics-source-required/numero-sem-fonte", "metrics-source-required",
             com_closeout(auditoria=audit(metrics={"prs_total": 3, "sources": {}})),
             fragmento="número sem fonte é achado")

falsificante("metrics-source-required/booleano-sem-fonte", "metrics-source-required",
             com_closeout(auditoria=audit(metrics={
                 "ci_green_first_try": True,
                 "sources": dict(AUDIT_OK_DADOS["metrics"]["sources"])})),
             fragmento="metrics.ci_green_first_try")

# PISO DE TAMANHO DA CHAVE: sem ele, uma única entrada de uma letra cobriria a família
# inteira por prefixo, e a regra passaria a ser satisfeita por um caractere.
falsificante("metrics-source-required/fonte-de-uma-letra-nao-cobre",
             "metrics-source-required",
             com_closeout(auditoria=audit(metrics={"prs_total": 3,
                                                   "sources": {"p": "collect.sh"}})),
             fragmento="nenhuma entrada de metrics.sources o cobre")

falsificante("metrics-source-required/fonte-com-valor-vazio-nao-cobre",
             "metrics-source-required",
             com_closeout(auditoria=audit(metrics={"prs_total": 3,
                                                   "sources": {"prs": "  "}})),
             fragmento="nenhuma entrada de metrics.sources o cobre")

# O PAR QUE PROVA A REGRA: `null` é valor VÁLIDO e significa "sem fonte". Ele NÃO exige
# fonte, porque não houve medição a creditar — e exigir aqui empurraria o coletor a
# preencher com o valor mais provável, que é a fabricação que DEC-008 recusa.
METRICS_NADA_MEDIDO = dict(
    [(c, None) for c in AUDIT_OK_DADOS["metrics"] if c != "sources"],
    lead_time_by_phase_hours={}, tokens_by_model={}, sources={})

legitimo("metrics-source-required/null-nao-exige-fonte", "metrics-source-required",
         com_closeout(auditoria=audit(metrics_bruto=dict(METRICS_NADA_MEDIDO))))

legitimo("metrics-source-required/objeto-vazio-nao-exige-fonte",
         "metrics-source-required",
         com_closeout(auditoria=audit(metrics_bruto=dict(
             METRICS_NADA_MEDIDO, tokens_by_model={}, prs_total=None))))

legitimo("metrics-source-required/conforme", "metrics-source-required", com_closeout())

# -------------------------------------------------------- closeout-durable-knowledge
falsificante("closeout-durable-knowledge/secao-ausente", "closeout-durable-knowledge",
             com_closeout(closeout=seccao_fora(CLOSEOUT_OK,
                                               "Conhecimento duravel produzido")),
             fragmento="closeout sem a seção")

falsificante("closeout-durable-knowledge/item-ausente", "closeout-durable-knowledge",
             com_closeout(closeout=troca(
                 CLOSEOUT_OK,
                 "- Padroes adicionados a `.ai/context/`: nenhum\n", "")),
             fragmento="sem o item que começa por 'padroes'")

falsificante("closeout-durable-knowledge/placeholder-no-item",
             "closeout-durable-knowledge",
             com_closeout(closeout=troca(
                 CLOSEOUT_OK, "- Decisoes registradas: nenhuma",
                 "- Decisoes registradas: <DEC-NNN ou nenhuma>")),
             fragmento="placeholder do template")

# O PAR QUE PROVA A REGRA: `nenhum` é resposta VÁLIDA nos três itens, e é a mais comum.
# Exigir conteúdo aqui empurraria o agente a fabricar aprendizado.
legitimo("closeout-durable-knowledge/nenhum-em-todos-passa",
         "closeout-durable-knowledge", com_closeout())

legitimo("closeout-durable-knowledge/com-conteudo-passa",
         "closeout-durable-knowledge",
         com_closeout(closeout=troca(
             CLOSEOUT_OK, "- Decisoes registradas: nenhuma",
             "- Decisoes registradas: DEC-001")))

# ------- state-form-comprehensible: a FORMA de follow_ups{}, de artifact_retention{} e de decisions[]
#
# A checagem de TIPO aqui não é redundante com as regras do closeout: ela é o que impede que
# um tipo errado fique SEM DONO. `required_before_closeout: "true"` é o caso que define a
# divisão — o GATE (state-closed-followup) o lê como diferente de True e portanto como
# dispensa, e sem esta checagem a FORMA não seria acusada por ninguém. A trava mais perigosa
# é a que existe em dois lugares e concorda em nenhum; a segunda mais perigosa é a que não
# existe em lugar nenhum.
#
# OS SEIS CASOS ABAIXO VIERAM DA MEDIÇÃO DE MUTAÇÃO, não da escrita da regra: a primeira
# medição da v0.9.0 achou seis mutantes vivos novos, todos aqui — chamadas de `achado(...)`
# que nenhuma entrada alcançava. Trava existente no código e inexistente de fato.

falsificante("state-form-comprehensible/item-de-followup-como-string",
             "state-form-comprehensible",
             com_closeout(estado_closeout(sem_followups=True,
                                          follow_ups={"FU-001": "open"})),
             fragmento="item de follow_ups 'FU-001' veio como string")

falsificante("state-form-comprehensible/followup-backlog-ref-como-numero",
             "state-form-comprehensible",
             com_closeout(estado_closeout(fu(status="tracked", backlog_ref=42))),
             fragmento="follow_ups.FU-001.backlog_ref veio como inteiro")

# COERÇÃO NÃO DISPENSA, e o TIPO tem dono próprio. O par deste caso é
# state-closed-followup/required-false-string-nao-dispensa, que prova o GATE; este prova a
# FORMA, e os dois juntos são a divisão TIPO x GATE do schema.
falsificante("state-form-comprehensible/followup-required-como-string",
             "state-form-comprehensible",
             com_closeout(estado_closeout(fu(required_before_closeout="true"))),
             fragmento="follow_ups.FU-001.required_before_closeout veio como string")

falsificante("state-form-comprehensible/retencao-caminho-como-numero",
             "state-form-comprehensible",
             com_closeout(estado_closeout(retencao=ret(audit_record_path=42))),
             fragmento="artifact_retention.audit_record_path veio como inteiro")

falsificante("state-form-comprehensible/retencao-conhecimento-duravel-como-string",
             "state-form-comprehensible",
             com_closeout(estado_closeout(
                 retencao=ret(durable_knowledge_updated="nenhum"))),
             fragmento="artifact_retention.durable_knowledge_updated veio como string")

falsificante("state-form-comprehensible/retencao-removido-como-string",
             "state-form-comprehensible",
             com_closeout(estado_closeout(
                 retencao=ret(transient_artifacts_removed="true"))),
             fragmento="coerção NÃO declara remoção")

falsificante("state-form-comprehensible/decisions-com-numero",
             "state-form-comprehensible",
             com_closeout(estado_closeout(decisions=[42])),
             fragmento="decisions[0] veio como inteiro")

legitimo("state-form-comprehensible/blocos-do-closeout-conformes",
         "state-form-comprehensible", com_closeout())


# ----------------------------------------------------------------- learning-debt-proposal
falsificante("learning-debt-proposal/alternativa-para-arquivo-inexistente",
             "learning-debt-proposal",
             com_closeout(learning=learning_com_debito("`src/inexistente.py`")),
             fragmento="não é caminho existente em disco")

falsificante("learning-debt-proposal/alternativa-vazia", "learning-debt-proposal",
             com_closeout(learning=learning_com_debito("a definir")),
             fragmento="não é caminho existente em disco")

falsificante("learning-debt-proposal/declaracao-de-checkpoint-truncada",
             "learning-debt-proposal",
             com_closeout(learning=learning_com_debito("sem alternativa definida")),
             fragmento="não é caminho existente em disco")

falsificante("learning-debt-proposal/secao-presente-e-vazia", "learning-debt-proposal",
             com_closeout(learning=LEARNING_OK.replace(
                 "## Gate 4",
                 "## Debito reconhecido proposto\n\n## Gate 4", 1)),
             fragmento="SEM nenhuma linha de tabela")

# LINHA DE TABELA COM MENOS DE TRÊS COLUNAS. Veio da medição de mutação: a chamada de
# `achado(...)` deste ramo era inalcançável por toda a suíte, e removê-la não mudava nada que
# algum caso pudesse observar. Forma não compreendida é ERRO, e uma linha de duas colunas é
# uma linha cuja coluna de alternativa simplesmente não existe — o oposto de uma alternativa
# que não resolve, e indistinguível dela para quem só olhasse a terceira célula.
falsificante("learning-debt-proposal/linha-com-duas-colunas", "learning-debt-proposal",
             com_closeout(learning=LEARNING_OK.replace(
                 "## Gate 4",
                 """## Debito reconhecido proposto

| Padrao | Evidencia | Alternativa |
|---|---|---|
| o repository legado concatena o mapeamento de erro | `src/b.py` |

## Gate 4""", 1)),
             fragmento="tem 2 coluna(s) e a tabela declara três")

legitimo("learning-debt-proposal/declaracao-literal-de-checkpoint",
         "learning-debt-proposal",
         com_closeout(learning=learning_com_debito(
             "sem alternativa definida — checkpoint obrigatório")))

legitimo("learning-debt-proposal/alternativa-para-arquivo-existente",
         "learning-debt-proposal",
         com_closeout(learning=learning_com_debito("`src/a.py`")))

# Seção OPCIONAL DELETADA é o que o template manda fazer quando ela não se aplica, e é a
# forma do artefato conforme na maioria das entregas.
legitimo("learning-debt-proposal/secao-deletada", "learning-debt-proposal",
         com_closeout())


# ---- o par de controle dos DOIS BLOCOS de safety.md, que é o que a consolidação criou
# `safety.md` consolida revisão de risco e plano de rollback, e os dois são INDEPENDENTES:
# uma entrega Level 4 operacional sem risco de segurança tem o arquivo com o bloco de
# rollback e SEM o de risco. Exigir `Veredito` ali acusaria a deleção que o próprio template
# manda fazer — e é por isso que risk-review-verdict é gateada pela PRESENÇA do bloco.
legitimo("risk-review-verdict/safety-so-com-o-bloco-de-rollback",
         "risk-review-verdict",
         com_rollback(ROLLBACK_PLAN_OK))

# E a direção inversa: bloco de risco PRESENTE e veredito ausente continua sendo achado. Sem
# este caso, o gate acima viraria a via de escapar do veredito apagando uma seção.
falsificante("risk-review-verdict/bloco-de-risco-presente-sem-veredito",
             "risk-review-verdict",
             com_risco(seccao_fora(RISK_REVIEW_OK, "Veredito")),
             fragmento="seção obrigatória ausente da revisão de risco: 'Veredito'")

# ---- o mesmo par para o BLOCO DE CONTRATO de planning.md, que é (OPCIONAL)
legitimo("contract-consumers-evidence/planning-sem-bloco-de-contrato",
         "contract-consumers-evidence",
         arvore_com(base(), PLANNING, planning()),
         proibidas=["contract-consumers-evidence", "contract-breaking-versioning"])

falsificante("contract-breaking-versioning/bloco-presente-sem-compatibilidade",
             "contract-breaking-versioning",
             com_contrato(seccao_fora(CONTRATO_OK_L45, "Compatibilidade")),
             fragmento="seção obrigatória ausente: 'Compatibilidade'")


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
                         exit_esperado=c.get("exit", 1), gh=c.get("gh", "auto"))
        else:
            legitimo(nome, regra, arvore, proibidas=c.get("proibidas"),
                     gh=c.get("gh", "auto"))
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
        if isinstance(conteudo, _Executavel):
            with open(caminho, "w", encoding="utf-8") as fh:
                fh.write(conteudo.conteudo)
            os.chmod(caminho, 0o755)
            continue
        if isinstance(conteudo, bytes):
            with open(caminho, "wb") as fh:
                fh.write(conteudo)
        else:
            with open(caminho, "w", encoding="utf-8") as fh:
                fh.write(conteudo)


def rodar_motor(motor, raiz, severidade, severidade_repositorio="erro", gh="auto",
                env_extra=None):
    ambiente = None
    if env_extra:
        ambiente = dict(os.environ)
        for chave in sorted(env_extra):
            ambiente[chave] = env_extra[chave].format(raiz=raiz)
    proc = subprocess.run(
        [sys.executable, motor, "--root", raiz, "--severity", severidade,
         "--repo-class-severity", severidade_repositorio, "--gh", gh, "--json"],
        capture_output=True, text=True, env=ambiente,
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
                                c["severidade_repositorio"], c.get("gh", "auto"),
                                c.get("env_extra"))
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
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1,
                    help="casos avaliados em paralelo (padrão: um por núcleo). Cada caso "
                         "roda em diretório próprio, e a saída sai na ordem declarada.")
    args = ap.parse_args(argv)
    if args.jobs < 1:
        sys.stderr.write("erro: --jobs exige um inteiro maior que zero\n")
        return 1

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
    # Cada caso é um subprocesso do motor sobre diretório próprio, então avaliá-los em
    # paralelo não muda nenhum veredito. A saída é escrita na ORDEM DECLARADA, e com
    # --fail-fast os casos ainda não iniciados são cancelados na primeira falha.
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs)
    try:
        futuros = [pool.submit(avaliar_caso, motor, tmp, c) for c in selecionados]
        for c, futuro in zip(selecionados, futuros):
            problemas = futuro.result()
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
        pool.shutdown(wait=True, cancel_futures=True)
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
