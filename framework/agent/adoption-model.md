# Adoption model — as quatro fases de adoção de um time

Este arquivo responde uma pergunta só: **o que um time liga primeiro, e o que ele liga
depois?** Ligar tudo de uma vez é a forma mais confiável de o framework ser contornado na
segunda semana — e um framework contornado é pior que nenhum, porque o repositório passa a
conter artefatos que ninguém mantém e que o agente lê como verdade.

A progressão é por **evidência de uso**, nunca por calendário. Fase anunciada com data vira
data que chega sem ninguém ter colhido nada.

## Fase 1 — Rota e proporcionalidade

**O que ativar:**

- `AGENTS.md` instalado, com o bloco gerenciado íntegro;
- `.ai/agent/delivery-router.md` e `.ai/agent/context-loading-policy.md` em uso: todo pedido
  passa pela rota antes de abrir arquivo;
- `.ai/agent/level-policy.md` como fonte única do nível e do orçamento de diff;
- `.ai/lint/validate.sh --install-check` rodando ao final de cada instalação.

**O que NÃO ativar ainda:** nada de `.ai/deliveries/`. Level 1 e 2 não exigem estado, e o
time precisa primeiro sentir que **mudança pequena continua pequena**.

**O sinal de que a fase pegou:** uma correção de typo produz um resumo e **nenhum**
artefato, e ninguém reclama de cerimônia.

**O sinal de que ela NÃO pegou:** diretório de entrega nascendo para mudança trivial. O
conserto é na classificação, não no roteiro.

## Fase 2 — Contexto local com evidência

**O que ativar:**

- o onboarding, que gera `.ai/context/` e preenche as seções locais do `AGENTS.md`;
- as regras de contexto do lint, no modo completo;
- o **slot de skills do time** (`.ai/skills/local/INDEX.md`), se o time tem procedimento
  próprio a registrar.

**A regra que organiza a fase: afirmação sobre o repositório sem citação de arquivo real é
proibida.** Um `.ai/context/` com padrões plausíveis e inventados é **pior que um vazio** —
ele é carregado como verdade em toda entrega seguinte, e o agente passa a replicar um padrão
que não existe.

**O sinal de que a fase pegou:** o agente cita caminho de arquivo real do repositório ao
justificar uma escolha, e os caminhos existem.

## Fase 3 — Entrega com estado e gates

**O que ativar:**

- `.ai/deliveries/<delivery-id>/delivery-state.json` em Level 3 e acima;
- `.ai/agent/state-machine.md` como guard de transição;
- os gates **1** e **3** (`.ai/agent/human-gates.md`), que são os dois de maior retorno: o
  escopo antes do trabalho, e o merge depois dele;
- `.ai/lint/validate.sh` em modo completo no CI do repositório.

**O que NÃO ativar ainda:** Level 4 e 5 completos. Lente adversarial de spec, design, mapa
da entrega, estratégia de PRs e revisão de risco custam caro e só se pagam quando o time já
tem entrega Level 3 rodando sem atrito.

**O sinal de que a fase pegou:** uma entrega retomada por "onde paramos?" responde pelo
**estado**, sem reabrir a entrega inteira.

## Fase 4 — Nível crítico e fechamento

**O que ativar:**

- o fluxo completo de Level 4 e 5, na ordem do fluxo — lente **antes** do Gate 1;
- AI Review `independent`, com âncora verificável;
- os gates **2** e **4**;
- o closeout: retenção de artefato, registro de auditoria e learning update;
- `.ai/metrics/verify.sh` no merge gate, com `gh` disponível — sem ele a âncora da dívida se
  declara não executada.

**O sinal de que a fase pegou:** uma entrega fecha como
`blocked_by_required_follow_up` e **ninguém trata isso como falha**. Parar é o resultado
correto quando há dívida obrigatória sem âncora.

## Métricas sugeridas

| Métrica | Como é lida |
|---|---|
| percentual de PRs com task vinculada | quantos PRs do período apontam uma `TASK-NNN` |
| tamanho médio de PR | arquivos por PR, do registro de auditoria |
| taxa de CI verde na **primeira** submissão | quantos PRs passaram sem reenvio |
| bugs pós-merge | incidentes atribuídos a uma entrega já fechada |
| tempo de ciclo por nível | lead time do arquivo morto, com a **espera humana separada** |
| percentual de entregas com learning update reaproveitável | quantos learning updates viraram padrão em `.ai/context/` ou regra no `AGENTS.md` |

**Essas métricas medem adoção do processo, nunca pessoas, e nunca são gate.**

É a mesma regra do relatório de métricas de entrega, e ela tem três proibições absolutas:
**ranking ou recorte por pessoa**, **índice composto único**, e **uso como gate**. Ver
`docs/decisions/DEC-008-metrica-mede-entrega.md` no repositório do framework.

A consequência negativa está aceita e declarada: o conjunto é menos "apresentável" e **não
serve para comparar times**. Um índice único de adoção seria mais fácil de mostrar numa
reunião — e é exatamente por isso que ele não existe: no momento em que o número vira meta,
ele deixa de medir adoção e passa a medir a produção do número.

**Leia a espera humana separada do tempo de trabalho.** Um lead time que soma as duas mede
a agenda de quem aprova, não o processo — e o conserto que ele sugere ("acelerar a entrega")
é o errado.

**Tendência só com amostra.** Abaixo de 10 entregas no nível, o dado cru e a frase "amostra
insuficiente para tendência", **sem narrativa**. Número sem fonte sai como "sem fonte",
nunca interpolado.

## O que fazer quando uma fase regride

Regressão é normal e tem um conserto só: **voltar uma fase e nomear o que não se sustentou**
— no `AGENTS.md`, nas seções locais. Não é voltar "informalmente", que é como o framework
passa a existir só no papel.

O defeito é presumido **no framework** até prova em contrário: template ambíguo, regra
inverificável, gate sem gatilho claro. A linhagem de origem errou na direção oposta — tratou
reprovação como limitação de quem usava — e gastou duas releases ensinando a contornar um
template que estava errado.
