# Plano de rollback — <entrega>

> Obrigatório em Level 5 sempre; em Level 4 quando houver scheduler, job, fila, evento,
> migração de dados, integração externa ou mudança de contrato em produção.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## O que pode dar errado (OBRIGATÓRIA)

| Cenário | Como se percebe | Gravidade |
|---|---|---|
| <descrição> | <sinal observável> | <baixa \| média \| alta> |

## Desligar sem reverter (OBRIGATÓRIA)

> O caminho mais barato primeiro: existe forma de parar o efeito sem desfazer o deploy?

- Mecanismo: <feature flag, config, desabilitar job, ou "não existe">
- Comando: `<comando>`
- Tempo até o efeito parar: <estimativa com base em quê>

## Reverter (OBRIGATÓRIA)

- Passos: <lista numerada e executável>
- O que NÃO é revertido pelo deploy anterior: <dado migrado, mensagem publicada, notificação enviada, ou "nada">
- Compensação para o que não volta: <ação ou "não aplicável">

## Dados (OPCIONAL — obrigatória se houve migração ou escrita de schema)

- Migração é reversível: <sim | não>
- Script de reversão: `<caminho>` ou "não existe"
- Perda de dado possível: <descrição ou "nenhuma">

## Validação do rollback (OBRIGATÓRIA)

> Rollback não testado é intenção. Esta seção preenchida é a condição para marcar
> `rollback_validated: true` no estado.

- Como foi exercitado: <ambiente, procedimento>
- Quando: <ISO 8601 UTC>
- Resultado: <o que se observou>
- Quem executou: <nome ou handle>
