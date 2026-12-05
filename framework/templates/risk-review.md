# Revisão de risco — <entrega>

> Obrigatória em Level 5 e sempre que houver segurança, auth, dado sensível, pagamento,
> compliance, migração produtiva ou concorrência crítica.
> Roda ANTES da aprovação humana e ANTES de qualquer implementação.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## Superfície de ataque (OBRIGATÓRIA)

| Entrada | Origem | Confiável | Validação |
|---|---|---|---|
| <parâmetro, payload, header, arquivo> | <externa \| interna \| outro serviço> | <sim \| não> | <mecanismo ou "ausente"> |

## Autorização (OBRIGATÓRIA)

- Quem pode executar: <papel/escopo>
- Onde a decisão é tomada: `<arquivo:linha>`
- É possível executar sem passar por ela: <não, porque … | sim, e é um achado>

## Dado sensível (OBRIGATÓRIA)

| Dado | Onde trafega | Onde repousa | Em log | Mascarado |
|---|---|---|---|---|
| <nome> | <caminho> | <tabela/arquivo> | <sim \| não> | <sim \| não> |

## Falha e abuso (OBRIGATÓRIA)

- O que acontece se chamarem duas vezes: <comportamento>
- O que acontece se pararem no meio: <comportamento>
- O que um ator malicioso tentaria primeiro: <hipótese> · mitigação: <ação>

## Reversibilidade (OBRIGATÓRIA)

- A mudança é reversível: <sim | não | parcialmente>
- O que não volta atrás: <dado, efeito externo, notificação enviada, ou "nada">
- Referência ao plano de rollback: `<caminho>`

## Achados (OBRIGATÓRIA)

| Severidade | Achado | Ação exigida antes de implementar |
|---|---|---|
| <bloqueante \| relevante \| aceito> | <descrição> | <ação ou "nenhuma"> |

## Veredito (OBRIGATÓRIA)

<pode seguir | pode seguir com as ações listadas | não pode seguir>
