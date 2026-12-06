# Revisão de risco — scheduler de disparo de campanhas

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
  impede o disparo repetido, e a perda está declarada no design
- O que um ator malicioso tentaria primeiro: pedir disparo manual sem o papel `operador` ·
  mitigação: a decisão de autorização mora no service, antes do efeito

## Reversibilidade

- A mudança é reversível: parcialmente
- O que não volta atrás: a mensagem já enviada ao cliente final
- Referência ao plano de rollback: `.ai/deliveries/FEATURE-001/rollback-plan.md`

## Achados

| Severidade | Achado | Ação exigida antes de implementar |
|---|---|---|
| relevante | a tabela de claim precisa de restrição de unicidade, ou dois workers duplicam | criar a restrição na mesma migração |
| aceito | a perda de disparo numa janela não tem compensação | nenhuma |

## Veredito

pode seguir com as ações listadas
