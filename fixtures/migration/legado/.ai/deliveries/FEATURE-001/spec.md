# Spec — scheduler de disparo de campanhas com retentativa

## Objetivo

Disparar as campanhas agendadas sem intervenção manual. Hoje alguém roda um script à mão
uma vez por dia, e a janela entre o horário agendado e o disparo real chega a 20 horas.

## Requisitos funcionais

- REQ-001: O sistema DEVE disparar cada campanha vencida exatamente uma vez por janela de agendamento
- REQ-002: QUANDO o ciclo do scheduler falhar no meio, o sistema DEVE retomar sem disparar de novo o que já disparou
- REQ-003: SE o disparo for pedido manualmente, ENTÃO o sistema DEVE recusar quem não é operador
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

## Premissas

- a tabela de claim aceita escrita concorrente com restrição de unicidade na chave — se
  falsa, impacto: dois workers registram o mesmo claim e o disparo duplica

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
