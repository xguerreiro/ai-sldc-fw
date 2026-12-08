# Design — scheduler de disparo de campanhas

## Problema

O disparo depende de alguém rodar um script. A janela entre o horário agendado e o disparo
real chega a 20 horas, e ninguém sabe quando passou.

## Solução em uma frase

Um ciclo de 60 segundos que lê as campanhas vencidas e dispara cada uma, com claim de
idempotência gravado antes do efeito.

## Fluxo

1. o ciclo lê as campanhas vencidas até `agora`
2. para cada uma, deriva a chave `(campanha, janela de minuto)`
3. consulta o claim; havendo claim, desiste daquela campanha
4. grava o claim e só então chama `service.disparar`

## Caminho de falha

- **ciclo interrompido entre o claim e o disparo:** a campanha não é disparada naquela
  janela, e o ciclo seguinte também desiste dela pelo claim já gravado. Perder um disparo
  é preferível a duplicar um — e a escolha está declarada aqui, não implícita no código.
- **escrita concorrente do mesmo claim:** a restrição de unicidade recusa a segunda, e o
  worker que perdeu a corrida desiste.

## Decisão técnica e alternativas

| Opção | Rejeitada porque |
|---|---|
| lock distribuído por campanha | precisa de um componente novo em produção, e a janela de minuto já dá a exclusão que o caso pede |
| deduplicação no consumidor | o efeito já saiu quando o consumidor decide, e o efeito aqui é mensagem enviada |
| disparo sem claim, só com retentativa idempotente no provedor | o provedor não garante idempotência por chave de cliente |

## Riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| RISK-001 | disparo duplicado chega ao cliente final e não se desfaz | claim gravado antes do efeito, com unicidade no banco |
| RISK-002 | perda de disparo numa janela, por falha entre claim e efeito | declarada e aceita: ver o caminho de falha acima |
