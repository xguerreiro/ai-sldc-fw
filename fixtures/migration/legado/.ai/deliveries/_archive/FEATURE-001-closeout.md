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
