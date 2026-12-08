# Closeout — FEATURE-001

## Resultado

- Entrega: FEATURE-001
- Objetivo original: disparar as campanhas agendadas sem intervenção manual
- Entregue: o ciclo de 60 segundos dispara cada campanha vencida uma vez por janela, com o
  claim de idempotência gravado antes do efeito, atrás da flag `scheduler_campanhas`
- Diferença entre o planejado e o entregue: nenhuma

## Requisitos

| REQ | Atendido | Onde se verifica |
|---|---|---|
| REQ-001 | sim | `tests/test_scheduler.py::test_dispara_uma_vez_por_janela` |
| REQ-002 | sim | `tests/test_scheduler.py::test_nao_dispara_duas_vezes_na_mesma_janela` |
| REQ-003 | sim | `src/campanhas/service.py:11` |
| REQ-101 | parcial | medido em homologação com 500 campanhas; não há teste automatizado de tempo |

## PRs

| PR | Status | Mudanças pedidas pelo humano |
|---|---|---|
| PR-001 | merged | 0 |

## Verificação final

- Comando: `python3 -m pytest tests -q`
- Resultado: 3 passaram, 0 falharam
- Falhas remanescentes: nenhuma
- Comparação com o baseline: igual — o baseline da árvore limpa também não tinha falha

## Follow-ups

| FU | Título | Prioridade | Obrigatório antes do closeout | Referência |
|---|---|---|---|---|
| FU-001 | nomear a janela da chave de idempotência na assinatura da função | low | false | pendente |
| FU-002 | observabilidade da idade da campanha vencida mais antiga | high | true | #119 |

## Riscos residuais

| RISK | Descrição | Tratamento | Aceito por |
|---|---|---|---|
| RISK-001 | duplicidade de disparo sob retentativa | mitigado | @mantenedora |
| RISK-002 | perda de disparo numa janela, por falha entre claim e efeito | aceito | @mantenedora |

## Padrão reutilizável

| Padrão | Evidência | Vai para |
|---|---|---|
| todo efeito externo repetível grava o claim ANTES de acontecer, com chave de (entidade, janela) | `src/campanhas/scheduler.py:12` | `.ai/context/arquitetura.md` |

## Pitfall

- gravar o claim DEPOIS do efeito parece equivalente e não é: a falha entre os dois duplica
  em vez de perder — sinal de que está acontecendo: contador de disparo por campanha acima
  de 1 na mesma janela

## Débito reconhecido proposto

| Padrão | Evidência | Alternativa |
|---|---|---|
| o repositório legado concatena o filtro na string de SQL | `src/campanhas/repository_legado.py` | `src/campanhas/repository.py` |

## Regra operacional proposta

- FAÇA: registrar o claim de idempotência antes do efeito — evidência: `src/campanhas/scheduler.py`

## Gate 4

- Isto deve virar regra do repositório: sim
- Checkpoint: CHK-004, registrado em `approvals.md`

## Conhecimento durável produzido

- Decisões registradas: nenhuma
- Padrões adicionados a `.ai/context/`: `.ai/context/arquitetura.md`
- Regras adicionadas ao `AGENTS.md`: a regra FAÇA do claim antes do efeito

## Retenção aplicada

- Estratégia: archive_closeout_only
- Artefatos transitórios removidos: não
- Registro de auditoria: `.ai/deliveries/_archive/FEATURE-001-audit.json`

## Status final

closed_with_required_follow_up_tracked
