# Planejamento — scheduler de disparo de campanhas com retentativa

## Nível e risco

- nível: 4
- risco: high
- orçamento de diff aplicável: até 10 arquivos por task

## Critérios decisivos

- escopo: módulo novo de scheduler, mais o claim de idempotência no repositório existente
- camadas atravessadas: scheduler, service e persistência
- contrato: nenhuma borda pública muda; a tabela `disparo_claim` é nova e interna
- schema: tabela nova, com restrição de unicidade na chave do claim
- segurança / dado sensível: o disparo manual decide autorização no service, e o endereço
  de destino é mascarado em log
- migração: a migração que cria `disparo_claim` roda antes do deploy
- assincronia: ciclo de 60 segundos, com retentativa — é o gatilho que trouxe o Level 4
- incerteza: o comportamento do provedor sob retentativa não é documentado, e por isso a
  idempotência é resolvida deste lado
- por que não é L5: ver a premissa de nível em `## Premissas`

## Gatilhos de escalada avaliados

| Gatilho | Avaliação |
|---|---|
| scheduler novo que escreve ou dispara efeito externo | presente |
| claim / lock / idempotência implementados pela mudança | presente |
| evento novo ou consumidor novo | ausente |
| escrita não idempotente que retry, fila ou reprocessamento repetem | presente |
| entidade presa em estado intermediário | presente |
| migração sensível (dado a transformar ou lock que bloqueia escrita) | ausente |
| rollback com ação manual além do redeploy | presente |

## O que faria o nível subir

- o disparo passar a tocar dado de pagamento ou credencial de cliente
- a entrega precisar de migração com reescrita de linha já existente em produção

## Estrutura e áreas afetadas

| Caminho | Responsabilidade | O que muda |
|---|---|---|
| `src/campanhas/scheduler.py` | ciclo de disparo | módulo novo: lê vencidas, grava claim, dispara |
| `src/campanhas/repository.py` | persistência de campanha | passa a registrar e consultar o claim |
| `src/campanhas/service.py` | regra de disparo e autorização | passa a ser chamado pelo ciclo |
| `tests/test_scheduler.py` | suíte do ciclo | arquivo novo: ciclo e deduplicação |

## Padrões aplicáveis com evidência

| Padrão | Evidência | Status | Alternativa (se débito) |
|---|---|---|---|
| claim por chave de idempotência antes do efeito | `.ai/context/arquitetura.md:12` | established | — |
| autorização decidida em um lugar só | `.ai/context/arquitetura.md:24` | established | — |
| filtro concatenado na string de SQL | `src/campanhas/repository_legado.py:7` | acknowledged_debt | `src/campanhas/repository.py` |

## Comandos de build, teste e lint — executados

| Comando | Exit code | Observação |
|---|---|---|
| `python3 -m pytest tests -q` | 0 | 1 teste passou na árvore limpa, antes da primeira task |

## Riscos

- disparo duplicado chega ao cliente final e não se desfaz — evidência: `src/campanhas/service.py:19`
- perda de disparo numa janela, por falha entre claim e efeito — evidência: a execução do
  ciclo em homologação, registrada na validação do rollback em `safety.md`

## Desconhecidos

- o provedor de envio não documenta idempotência por chave de cliente — procurado na
  biblioteca do provedor em `src/campanhas/service.py` e na documentação pública dele

## Premissas

- a entrega fica em L4, e não em L5, porque não muda quem pode o quê: o disparo manual usa
  o papel que já existe; o endereço de destino não ganha leitor novo e só sai mascarado em
  log; a migração cria tabela nova, sem reescrita de linha, e volta com drop; e o pior caso
  da concorrência é um disparo de campanha duplicado, que o claim evita e que não move
  dinheiro nem dado sensível — se falsa, impacto: a entrega precisa da revisão de risco e da
  aprovação ancorada do L5
- a tabela de claim aceita escrita concorrente com restrição de unicidade na chave — se
  falsa, impacto: dois workers registram o mesmo claim e o disparo duplica

## Consumidores externos

- `src/campanhas/` — a busca `rg -n "disparar|disparo_claim" --type py` não encontrou
  chamador fora do próprio pacote — evidência: `src/campanhas/service.py:19`
- o painel interno não chama o scheduler e nenhuma rota muda nesta entrega: ausência de
  chamador local **não** é prova de ausência de consumidor, e é por isso que a linha acima
  nomeia a busca executada

## Decisões arquiteturais relacionadas

- `DEC-001` — a autorização do disparo é decidida no service, e esta entrega a respeita no
  caminho manual — `docs/decisions/DEC-001-autorizacao-decidida-no-service.md`

## Objetivo e problema

Disparar as campanhas agendadas sem intervenção manual, com retentativa segura.

O disparo depende de alguém rodar um script à mão uma vez por dia. A janela entre o horário
agendado e o disparo real chega a 20 horas, e ninguém sabe quando passou.

## Requisitos funcionais

- REQ-001: O sistema DEVE disparar cada campanha vencida exatamente uma vez por janela de agendamento
- REQ-002: QUANDO o ciclo do scheduler falhar no meio, o sistema DEVE retomar sem disparar de novo o que já disparou
- REQ-003: SE o disparo for pedido manualmente, ENTÃO o sistema DEVE recusar quem não é operador

## Requisitos não funcionais

- REQ-101: O sistema DEVE concluir um ciclo de 500 campanhas em menos de 60 segundos

## Critérios de aceite

### REQ-001
- Dado uma campanha vencida e ativa
- Quando o ciclo roda duas vezes na mesma janela
- Então o disparo acontece uma vez só

### REQ-002
- Dado um ciclo interrompido depois de registrar o claim e antes de disparar
- Quando o ciclo roda de novo
- Então a campanha com claim registrado não é disparada outra vez

### REQ-003
- Dado um pedido de disparo manual feito por quem não é operador
- Quando o pedido chega ao service
- Então ele é recusado e nenhum disparo acontece

### REQ-101
- Dado um lote de 500 campanhas vencidas
- Quando o ciclo roda
- Então ele termina em menos de 60 segundos, medido pelo tempo de parede do ciclo

## Nunca pode acontecer

| Nunca | Mecanismo | Teste que falha sem ele |
|---|---|---|
| a mesma campanha disparada duas vezes na mesma janela | claim gravado antes do disparo, com unicidade na chave `(campanha, janela de minuto)` | `tests/test_scheduler.py::test_nao_dispara_duas_vezes_na_mesma_janela` |

## Comportamento externo

| Comportamento | Como foi verificado |
|---|---|
| o provedor não garante idempotência por chave de cliente na retentativa | doc: https://provedor.example/docs/retentativa |

## Fora de escopo

- reagendamento automático de campanha que falhou no disparo
- painel de observabilidade da fila de disparo

## Rastreabilidade

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | disparo acontece uma vez por janela |
| REQ-002 | TASK-001 | claim registrado impede o segundo disparo |
| REQ-003 | TASK-001 | pedido manual de não-operador é recusado |
| REQ-101 | TASK-001 | ciclo de 500 campanhas abaixo de 60 segundos |

## Reclassificação após a spec

- nível na classificação: 4
- nível após a spec: 4
- decisão: mantém
- motivo: nenhum — a spec confirmou o scheduler que escreve e a retentativa com escrita não
  idempotente, que são gatilhos de escalada; e nenhum requisito muda quem pode o quê

## Superfície afetada

| Tipo | Identificação | Arquivo |
|---|---|---|
| scheduler | ciclo de disparo de campanhas | `src/campanhas/scheduler.py` |
| schema de banco | tabela `disparo_claim` | `src/campanhas/repository.py` |

## Antes × Depois

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| tabela `disparo_claim` | inexistente | tabela com chave única `chave` | adicionado |
| disparo de campanha | script manual, uma vez ao dia | ciclo automático a cada 60s | alterado |

## Consumers encontrados

Comando de busca executado:

```bash
rg -n "disparar|disparo_claim" --type py
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| nenhum consumidor externo | — | a busca não encontrou chamador fora de `src/campanhas` | nenhum |

## Compatibilidade

- Classificação: aditiva

## Abordagem escolhida

Um ciclo de 60 segundos que lê as campanhas vencidas e dispara cada uma, com claim de
idempotência gravado antes do efeito. O claim mora em `src/campanhas/repository.py` e a
decisão de autorização do caminho manual continua em `src/campanhas/service.py`.

## Alternativas descartadas

| Alternativa | Descartada porque |
|---|---|
| lock distribuído por campanha | precisa de um componente novo em produção, e a janela de minuto já dá a exclusão que o caso pede |
| deduplicação no consumidor | o efeito já saiu quando o consumidor decide, e o efeito aqui é mensagem enviada |
| disparo sem claim, só com retentativa idempotente no provedor | o provedor não garante idempotência por chave de cliente |

## Fluxo

```text
1. o ciclo lê as campanhas vencidas até `agora`
2. para cada uma, deriva a chave (campanha, janela de minuto)
3. consulta o claim; havendo claim, desiste daquela campanha
4. grava o claim e só então chama `service.disparar`

caminho de falha — ciclo interrompido entre o claim e o disparo:
   a campanha não é disparada naquela janela, e o ciclo seguinte também desiste dela pelo
   claim já gravado. Perder um disparo é preferível a duplicar um, e a escolha está
   declarada aqui, não implícita no código.
caminho de falha — escrita concorrente do mesmo claim:
   a restrição de unicidade recusa a segunda, e o worker que perdeu a corrida desiste.
```

## Estado e concorrência

- Quem escreve o quê: o ciclo grava o claim; o service grava o resultado do disparo
- Garantia de idempotência: chave `(campanha, janela de minuto)` com unicidade no banco
- Comportamento sob execução concorrente: a segunda escrita do mesmo claim é recusada pela
  restrição de unicidade, e o worker que perdeu a corrida desiste daquela campanha
- Entidade pode ficar presa em estado intermediário: sim, mitigado por aceitar a perda do
  disparo naquela janela — está declarada no caminho de falha acima e aceita como RISK-002

## Observabilidade

- Como se percebe que funcionou: o contador de disparo por campanha fica em 1 por janela
- Como se percebe que falhou: a idade da campanha vencida mais antiga cresce sem parar

## Fases

| Fase | Entrega observável | Tasks | Depende de |
|---|---|---|---|
| scheduler | o disparo acontece no horário agendado, sem duplicidade | TASK-001 | nenhuma |

## Fatias

| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | Verificação | Depende de |
|---|---|---|---|---|---|---|
| TASK-001 | ciclo de disparo com claim de idempotência | REQ-001, REQ-002, REQ-003, REQ-101 | `src/campanhas/scheduler.py`, `src/campanhas/repository.py`, `tests/test_scheduler.py` | reagendar campanha que falhou no disparo; observabilidade da fila de disparo | `python3 -m pytest tests -q` | — |

## Verificação — TASK-001

### Diff planejado × diff real

| | Planejado | Real |
|---|---|---|
| arquivos | `3` | `3` |
| lista | `src/campanhas/scheduler.py`, `src/campanhas/repository.py`, `tests/test_scheduler.py` | `src/campanhas/scheduler.py`, `src/campanhas/repository.py`, `tests/test_scheduler.py` |

- divergência: nenhuma

### Resultado

- comando executado: `python3 -m pytest tests -q`
- exit code: `0`

### Baseline

- exit code na árvore limpa: `0`
- falhas pré-existentes: `nenhuma`

### Achados incidentais

- `src/campanhas/repository_legado.py:5` replica o padrão marcado como débito reconhecido;
  registrado, não corrigido nesta task

## Tasks paralelas

| Grupo | Tasks | Arquivos disjuntos conferidos |
|---|---|---|
| nenhum | TASK-001 | sim |

## Checkpoints

| Checkpoint | Gate | Antes de qual fase | Obrigatório |
|---|---|---|---|
| CHK-001 | 1 | scheduler | true |
| CHK-002 | 2 | scheduler | true |
| CHK-003 | 3 | merge do PR-001 | true |

## Estratégia de verificação

- Por task: `python3 -m pytest tests -q`
- Da entrega inteira: `python3 -m pytest tests -q`
- Baseline capturado em: ver verification_baseline no estado

## Critério de conclusão

- o ciclo roda por sete dias sem duplicidade, medido pelo contador de disparo por campanha

## PRs planejados e ordem de merge

| PR | Tasks | O que torna revisável sozinho | Ordem | Por que nesta ordem |
|---|---|---|---|---|
| PR-001 | TASK-001 | quem revisa julga uma pergunta só: o claim é gravado antes do efeito? O diff tem o ciclo, o claim e os testes de deduplicação no mesmo lugar | 1 | a entrega tem um PR só, então não há ordem a justificar entre PRs — a ordem que importa é externa: a migração que cria `disparo_claim` roda antes do deploy |

## Compatibilidade entre PRs

- O repositório fica funcional entre os merges: sim, porque o PR único entra atrás da
  feature flag `scheduler_campanhas`, desligada no merge — entre o merge e o ligamento da
  flag o repositório não dispara nada
- Feature flag ou caminho desligado: `scheduler_campanhas`, desligada no merge

## Riscos da entrega

| Risco | Fase afetada | Probabilidade | Impacto | Mitigação |
|---|---|---|---|---|
| RISK-001 | scheduler | média | alto | claim de idempotência gravado antes do efeito, com unicidade no banco |
| RISK-002 | scheduler | baixa | médio | perda de disparo numa janela, declarada e aceita no caminho de falha do fluxo |
