# Segurança e reversibilidade — scheduler de disparo de campanhas

## Superfície de ataque

| Entrada | Origem | Confiável | Validação |
|---|---|---|---|
| papel de quem pede disparo manual | externa | não | `service.pode_disparar` |
| horário agendado da campanha | interna | sim | restrição de coluna no banco |

## Autorização

- Quem pode executar: papel `operador`, para o disparo manual
- Onde a decisão é tomada: `src/campanhas/service.py:11`
- É possível executar sem passar por ela: não, porque o ciclo automático não aceita pedido
  externo e o caminho manual chama `pode_disparar` antes de qualquer efeito

## Dado sensível

| Dado | Onde trafega | Onde repousa | Em log | Mascarado |
|---|---|---|---|---|
| endereço de destino do disparo | `src/campanhas/service.py` | tabela `campanha` | não | sim |

## Falha e abuso

- O que acontece se chamarem duas vezes: o claim já existe e o segundo disparo desiste
- O que acontece se pararem no meio: a campanha perde aquela janela; o claim gravado
  impede o disparo repetido, e a perda está declarada no fluxo de `planning.md`
- O que um ator malicioso tentaria primeiro: pedir disparo manual sem o papel `operador` ·
  mitigação: a decisão de autorização mora no service, antes do efeito

## Reversibilidade

- A mudança é reversível: parcialmente
- O que não volta atrás: a mensagem já enviada ao cliente final
- Referência ao plano de rollback: as seções de rollback deste mesmo arquivo, abaixo

## Achados

| Severidade | Achado | Ação exigida antes de implementar |
|---|---|---|
| relevante | a tabela de claim precisa de restrição de unicidade, ou dois workers duplicam | criar a restrição na mesma migração |
| aceito | a perda de disparo numa janela não tem compensação | nenhuma |

## Veredito

pode seguir com as ações listadas

## O que pode dar errado

| Cenário | Como se percebe | Gravidade |
|---|---|---|
| disparo duplicado na retentativa | contador de disparo por campanha acima de 1 na mesma janela | alta |
| ciclo travado | idade da campanha vencida mais antiga crescendo sem parar | média |

## Desligar sem reverter

- Mecanismo: feature flag `scheduler_campanhas`
- Comando: `python3 -m tools.flags off scheduler_campanhas`
- Tempo até o efeito parar: um ciclo, medido em 60s pela constante `CICLO_SEGUNDOS`

## Reverter

- Passos: 1. desligar a flag; 2. `git revert` do merge do PR-001; 3. deploy
- O que NÃO é revertido pelo deploy anterior: a mensagem já enviada ao cliente final
- Compensação para o que não volta: nenhuma compensação possível para mensagem enviada. É
  risco declarado, e é a razão de o claim ser gravado ANTES do efeito

## Dados

- Migração é reversível: sim
- Script de reversão: `migrations/0007_disparo_claim_down.sql`
- Perda de dado possível: o histórico de claim é descartado na reversão, e com ele a
  proteção contra duplicidade de janelas antigas

## Validação do rollback

- Como foi exercitado: homologação, desligando a flag com 40 campanhas vencidas na fila
- Quando: 2026-04-01T11:30:00Z
- Resultado: o ciclo parou no ciclo seguinte e nenhum disparo novo aconteceu
- Quem executou: @operadora-de-plantao
