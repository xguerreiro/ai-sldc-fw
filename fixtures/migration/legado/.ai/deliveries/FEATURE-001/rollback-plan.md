# Plano de rollback — FEATURE-001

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

- A migração é reversível: sim
- Script de reversão: `migrations/0007_disparo_claim_down.sql`
- Perda de dado possível: o histórico de claim é descartado na reversão, e com ele a
  proteção contra duplicidade de janelas antigas

## Validação do rollback

- Como foi exercitado: homologação, desligando a flag com 40 campanhas vencidas na fila
- Quando: 2026-04-01T11:30:00Z
- Resultado: o ciclo parou no ciclo seguinte e nenhum disparo novo aconteceu
- Quem executou: @operadora-de-plantao
