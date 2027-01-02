# Segurança e reversibilidade — <entrega>

> **Nome do arquivo da instância: `safety.md`**, dentro de
> `.ai/deliveries/<delivery-id>/`.
> O nome é contrato, não preferência: o verificador encontra este artefato por nome, e
> encontra cada parte dele **por seção**. Instância fora do padrão existe em disco e é
> **invisível ao lint** — artefato presente e governança ausente.
>
> **Quando este arquivo existe.** O bloco de **revisão de risco** é obrigatório em Level 5
> e sempre que houver segurança, auth, dado sensível, pagamento, compliance, migração
> produtiva ou concorrência crítica; ele roda **ANTES** da aprovação humana e **ANTES** de
> qualquer implementação. O bloco de **rollback** é obrigatório em Level 5 **sempre**, e em
> Level 4 quando `planning.is_operational` é `true` — scheduler, job, fila, evento,
> migração de dados, integração externa ou mudança de contrato em produção.
>
> **Os dois blocos são independentes.** Uma entrega Level 4 operacional sem risco de
> segurança tem este arquivo com o bloco de rollback e **sem** o de revisão de risco: as
> seções do bloco ausente são deletadas, como qualquer `(OPCIONAL)` não aplicável. Nunca
> preenchidas com `N/A`.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido.**
>
> **DUAS SKILLS ESCREVEM ESTE ARQUIVO, cada uma o SEU bloco.**
> `.ai/skills/risk-review.md` escreve o bloco de revisão de risco e
> `.ai/skills/rollback-plan.md` o de rollback. A regra de escrita é **uma**:
>
> **Escreva a SUA seção e nunca reescreva as da outra.** Quem chega depois **lê o arquivo
> inteiro**, insere ou substitui as seções do seu bloco e preserva o resto, byte a byte.
> Reescrever o arquivo a partir do template apaga o trabalho de quem veio antes — e apaga em
> silêncio, porque o arquivo volta bem formado e plausível.
>
> **Limite declarado: nenhuma regra verifica isso.** Não existe trava que distinga "a seção
> nunca foi escrita" de "a seção foi escrita e depois apagada". O que acusa a ausência do
> bloco de risco em Level 5 é `l5-risk-review`, pelo estado, e o que acusa o veredito
> faltando num bloco de risco PRESENTE é `risk-review-verdict`.
>
> **Este arquivo consolida o que até a `v1.1.0` eram dois:** `risk-review.md` e
> `rollback-plan.md`. A substituição e o motivo estão em
> `docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md` no repositório do
> framework.

## Superfície de ataque (OPCIONAL — obrigatória quando há revisão de risco)

| Entrada | Origem | Confiável | Validação |
|---|---|---|---|
| <parâmetro, payload, header, arquivo> | <externa \| interna \| outro serviço> | <sim \| não> | <mecanismo ou "ausente"> |

## Autorização (OPCIONAL — obrigatória quando há revisão de risco)

- Quem pode executar: <papel/escopo>
- Onde a decisão é tomada: `<arquivo:linha>`
- É possível executar sem passar por ela: <não, porque … | sim, e é um achado>

## Dado sensível (OPCIONAL — obrigatória quando há revisão de risco)

| Dado | Onde trafega | Onde repousa | Em log | Mascarado |
|---|---|---|---|---|
| <nome> | <caminho> | <tabela/arquivo> | <sim \| não> | <sim \| não> |

## Falha e abuso (OPCIONAL — obrigatória quando há revisão de risco)

- O que acontece se chamarem duas vezes: <comportamento>
- O que acontece se pararem no meio: <comportamento>
- O que um ator malicioso tentaria primeiro: <hipótese> · mitigação: <ação>

## Reversibilidade (OPCIONAL — obrigatória quando há revisão de risco)

- A mudança é reversível: <sim | não | parcialmente>
- O que não volta atrás: <dado, efeito externo, notificação enviada, ou "nada">
- Referência ao plano de rollback: <as seções de rollback deste mesmo arquivo, abaixo>

## Achados (OPCIONAL — obrigatória quando há revisão de risco)

| Severidade | Achado | Ação exigida antes de implementar |
|---|---|---|
| <bloqueante \| relevante \| aceito> | <descrição> | <ação ou "nenhuma"> |

## Veredito (OPCIONAL — obrigatória quando há revisão de risco)

> **Este veredito BLOQUEIA, não recomenda.** `não pode seguir` com a entrega além de
> `PLANNING` é achado de `risk-review-verdict`, e a regra é de classe `integridade`: ela
> não silencia em entrega congelada. UM único valor do vocabulário abaixo, nada mais na
> linha.

<pode seguir | pode seguir com as ações listadas | não pode seguir>

## O que pode dar errado (OPCIONAL — obrigatória quando há plano de rollback)

| Cenário | Como se percebe | Gravidade |
|---|---|---|
| <descrição> | <sinal observável> | <baixa \| média \| alta> |

## Desligar sem reverter (OPCIONAL — obrigatória quando há plano de rollback)

> O caminho mais barato primeiro: existe forma de parar o efeito sem desfazer o deploy?

- Mecanismo: <feature flag, config, desabilitar job, ou "não existe">
- Comando: `<comando>`
- Tempo até o efeito parar: <estimativa com base em quê>

## Reverter (OPCIONAL — obrigatória quando há plano de rollback)

- Passos: <lista numerada e executável>
- O que NÃO é revertido pelo deploy anterior: <dado migrado, mensagem publicada, notificação enviada, ou "nada">
- Compensação para o que não volta: <ação ou "não aplicável">

## Dados (OPCIONAL — obrigatória se houve migração ou escrita de schema)

- Migração é reversível: <sim | não>
- Script de reversão: `<caminho>` ou "não existe"
- Perda de dado possível: <descrição ou "nenhuma">

## Validação do rollback (OPCIONAL — em branco até o rollback ser exercitado; obrigatória com `rollback_validated: true`)

> Rollback não testado é intenção. Esta seção preenchida é a condição para marcar
> `rollback_validated: true` no estado, e quem o cobra é `rollback-validated-evidence` —
> regra de classe `integridade`, que não silencia em entrega congelada.

- Como foi exercitado: <ambiente, procedimento>
- Quando: <ISO 8601 UTC>
- Resultado: <o que se observou>
- Quem executou: <nome ou handle>
