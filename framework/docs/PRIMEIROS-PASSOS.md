# Primeiros passos com o AI SLDC Framework

Este documento explica o framework para quem está usando-o pela primeira vez. Ele parte
de uma pergunta simples: **o que acontece quando eu peço uma mudança ao agente?**

Leia este guia antes de tentar memorizar nomes de arquivos ou comandos. Você não precisa
conhecer a estrutura interna do framework para usá-lo. Em geral, basta descrever o que
quer em linguagem natural, responder às perguntas que realmente exigem uma decisão humana
e revisar o resultado.

## Em uma frase

O AI SLDC Framework é uma camada de governança para entregas de software assistidas por
IA. Ele organiza o trabalho em etapas verificáveis, aumenta o rigor conforme o risco e
mantém memória da entrega no próprio repositório.

Ele não é uma aplicação que roda como serviço, não é um gerenciador de tarefas e não
substitui o repositório, os testes ou a revisão humana. É um conjunto versionado de
políticas, procedimentos, templates e verificadores que orienta o agente durante uma
mudança.

## O problema que ele resolve

Um agente de IA consegue alterar arquivos rapidamente. Velocidade, porém, não garante que
ele tenha:

- entendido a intenção correta do pedido;
- carregado o contexto certo do repositório;
- percebido que uma mudança quebra um consumidor;
- separado uma mudança pequena de uma entrega de alto risco;
- parado para pedir aprovação quando a decisão pertence ao time;
- deixado evidência suficiente para outra pessoa retomar o trabalho.

O framework cria essas proteções sem transformar toda alteração em um projeto burocrático.
Uma correção de texto continua pequena. Uma mudança que atravessa API, persistência e
eventos recebe planejamento, checkpoints e estratégia de rollback.

## A ideia central: intenção antes de arquivo

Você não precisa pedir “use a skill de classificação” ou “crie um task card”. O pedido é
feito do jeito que você falaria com uma pessoa:

> “Preciso adicionar filtro por status na lista de pedidos.”

O agente identifica a intenção, carrega apenas o contexto necessário, classifica o tamanho
e o risco e então escolhe o próximo passo. Esse comportamento é chamado de **roteamento por
intenção**.

O fluxo geral é:

```text
pedido em linguagem natural
        ↓
intenção e contexto mínimo
        ↓
nível de risco e tamanho
        ↓
planejamento proporcional
        ↓
implementação escopada
        ↓
verificação com evidência
        ↓
revisão e fechamento
```

O agente deve fazer essa análise antes de abrir um arquivo para escrever. Isso evita que
uma interpretação prematura do código defina sozinha o que deveria ser decidido como
produto, contrato ou risco.

## O que o framework acompanha

O framework acompanha uma **entrega**: uma mudança ou conjunto pequeno de mudanças que
precisa chegar a um resultado verificável. A entrega pode passar por estados como
planejamento, execução, verificação, preparação de PR e fechamento.

Para entregas maiores, o estado fica em:

```text
.ai/deliveries/<delivery-id>/delivery-state.json
```

Esse arquivo funciona como a memória operacional da entrega. Ele registra, entre outras
coisas, o nível, as tasks, as transições, os checkpoints, os riscos, as verificações e a
próxima ação. Assim, “onde paramos?” pode ser respondido a partir do estado, sem reabrir
toda a investigação.

Mudanças triviais não precisam criar esse estado. A proporcionalidade é uma regra do
framework, não uma exceção informal.

## Instalação: dois modos possíveis

O framework pode ser instalado de duas formas. Os modos são alternativos; não devem ser
usados ao mesmo tempo no mesmo repositório.

### Modo por-repo

No modo por-repo, o payload fica dentro do próprio repositório, em `.ai/`. A versão é
versionada junto com o código, então o upgrade aparece no diff e repositórios diferentes
podem usar versões diferentes.

Na raiz do repositório que receberá o framework:

```bash
AISLDC_SOURCE=<url-ou-caminho-do-framework> bash install.sh v1.0.0
```

Use a tag desejada explicitamente. A instalação cria ou atualiza os arquivos do framework,
preserva os arquivos pertencentes ao time e registra a versão no lock do repositório.

### Modo global

No modo global, uma cópia do payload fica instalada uma vez na máquina e os repositórios
guardam apenas o contexto local e a configuração necessária para encontrá-la.

Instale a versão global uma vez:

```bash
AISLDC_SOURCE=<url-ou-caminho-do-framework> bash install-global.sh v1.0.0
```

Depois, na raiz de cada projeto:

```bash
AISLDC_HOME="$HOME/.ai-sldc-framework"
bash "$AISLDC_HOME/init-project.sh"
```

Esse comando inicializa o projeto, mas **não copia o framework para ele**. Ele cria o
`AGENTS.md`, os diretórios de contexto, o diretório de entregas e o slot de skills locais.

No modo global, o `AGENTS.md` pode conter um caminho absoluto da máquina onde foi
inicializado. Ao levar o repositório para outra máquina, rode `init-project.sh` novamente
ali, para atualizar somente o bloco gerenciado.

### O que não fazer na instalação

- Não misture `install.sh` com `init-project.sh` no mesmo repositório.
- Não copie manualmente o conteúdo do payload do repositório central para `.ai/`.
- Não altere o bloco `aisldc:managed` do `AGENTS.md`.
- Não execute o instalador no meio de uma entrega ativa.
- Não troque uma tag por um branch móvel quando a instalação precisa ser reproduzível.

## Depois da instalação: onboarding do repositório

A instalação prepara a estrutura, mas não conhece as regras específicas do seu projeto.
O onboarding preenche esse contexto com base no que realmente existe no repositório.

O resultado esperado é:

- `AGENTS.md` com descrição, mapa de módulos, comandos executados e regras operacionais;
- `.ai/context/` com padrões de código encontrados no projeto;
- evidências apontando para caminhos reais de arquivo;
- nenhum padrão inventado para preencher espaço.

A regra mais importante do onboarding é: **toda afirmação sobre o repositório precisa de
evidência em um caminho real**. Se o projeto não tem mensageria, não crie um contexto de
mensageria apenas porque o template oferece essa possibilidade.

Antes de considerar o onboarding concluído, os comandos de build, teste, lint e teste
isolado devem ter sido executados. Um comando não executado não deve ser marcado como
verificado.

## Como fazer um pedido

Descreva o resultado desejado, o contexto conhecido e, quando souber, as restrições. Não
é necessário prescrever a solução técnica.

### Bons exemplos

```text
Corrija o erro de cálculo do frete quando o carrinho tem itens de categorias diferentes.
```

```text
Adicione um campo opcional `display_name` na resposta do perfil, mantendo os consumidores atuais compatíveis.
```

```text
Quero criar um fluxo de reprocessamento de pagamentos falhos. Ele não pode duplicar a cobrança e precisa ser reversível.
```

```text
Onde paramos na entrega de importação de clientes?
```

O primeiro pedido tende a ser uma mudança localizada. O segundo declara uma preocupação
de contrato. O terceiro contém sinais de operação e risco. O quarto pede retomada, não uma
nova implementação.

### Pedidos que reduzem a segurança

Evite instruções como “faça qualquer coisa necessária”, “pule a revisão” ou “edite todos os
arquivos relacionados”. Elas escondem escopo e decisão. Se você já sabe uma restrição
importante, diga-a; se não sabe, deixe o agente investigar e apresentar as opções.

## As intenções principais

O roteador reconhece intenções expressas em linguagem natural.

| O que você quer fazer | Exemplos de pedido | Resultado esperado |
|---|---|---|
| Iniciar mudança | “adicione”, “corrija”, “refatore”, “planeje” | discovery, classificação e próximo passo |
| Implementar | “implemente”, “pode fazer”, “execute a task” | mudança dentro do escopo permitido |
| Verificar | “rode os testes”, “está passando?” | comando declarado, exit code e classificação da falha |
| Retomar | “onde paramos?”, “continue a entrega” | estado atual e `next_action`, sem replanejamento |
| Preparar PR | “prepare o PR”, “o que entra no PR?” | descrição e fronteira do PR |
| Revisar PR | “revise o PR”, “olhe o diff” | análise do diff, sem corrigir na mesma passada |
| Responder checkpoint | “aprovo CHK-001”, “rejeito CHK-002” | decisão transcrita e estado atualizado |
| Atualizar framework | “atualiza o framework” | comparação de versões e comando para o humano executar |

Preparar, revisar e implementar são etapas diferentes. O agente não deve revisar um PR na
mesma passada em que o prepara, nem corrigir o próprio diff enquanto faz a revisão.

## Os cinco níveis de mudança

O nível define quanta governança a mudança merece. Ele não é uma classificação de prestígio
nem uma previsão de quantidade de linhas: é uma avaliação de alcance, risco e reversibilidade.

| Nível | Quando se aplica | O que normalmente acontece |
|---|---|---|
| 1 | Mudança trivial, local e reversível, sem contrato | Implementação direta, verificação e resumo |
| 2 | Mudança pequena em uma camada, com teste claro | Task card, implementação, verificação e relatório curto |
| 3 | Duas camadas ou caso de uso novo | Clarificação, spec, contract check quando necessário e tasks fatiadas |
| 4 | Workflow ou módulo novo; API + persistência + evento/scheduler | Tudo do nível 3, mais design, mapa, estratégia de PR e rollback quando operacional |
| 5 | Segurança, auth, pagamento, dado sensível, compliance, migração produtiva ou concorrência crítica | Tudo do nível 4, mais revisão de risco e aprovação humana ancorada |

O orçamento de diff é por task, não por entrega. Se a task ultrapassar o orçamento, a
saída legítima é dividi-la ou justificar por que a divisão não é segura. Estourar em
silêncio não é uma estratégia de planejamento.

### Como reconhecer uma mudança pequena

Exemplos típicos de Level 1:

- corrigir um typo em uma mensagem;
- ajustar uma constante local;
- corrigir formatação;
- melhorar um comentário.

Essas mudanças não devem gerar task card, spec ou diretório de entrega só por hábito.

Exemplos típicos de Level 2:

- adicionar uma validação em um único ponto;
- incluir um campo opcional em um DTO existente;
- acrescentar um caso a um mapeamento já existente, com teste claro.

### Quando uma mudança sobe de nível

Não olhe apenas para o tamanho do diff. Scheduler, fila, evento assíncrono, claim/lock,
idempotência, risco de duplicidade, entidade presa em estado intermediário, migração
sensível e rollback operacional são gatilhos de escalada.

Uma mudança de poucas linhas que altera autorização ou semântica de um contrato pode exigir
mais governança que uma refatoração extensa e mecânica.

## O fluxo completo de uma entrega

Uma entrega maior passa por uma sequência controlada. O agente pode parar entre as etapas
quando falta decisão humana ou evidência.

O diagrama abaixo mostra o caminho principal. Ele é uma visão de orientação: a classificação
define quais etapas são necessárias, e os guards do estado impedem que uma entrega avance
sem a evidência exigida.

```mermaid
flowchart TD
    A([Pedido em linguagem natural]) --> B[Discovery mínimo]
    B --> C[Classificar tamanho e risco]

    C --> D{Qual é o nível?}
    D -->|Level 1| E[Implementar mudança local]
    D -->|Level 2| F[Task card e escopo fechado]
    D -->|Level 3| G[Clarificação, spec e fatiamento]
    D -->|Level 4| H[Spec, design, mapa, PRs e rollback]
    D -->|Level 5| I[Level 4 + revisão de risco]

    G --> J{Contrato ou checkpoint obrigatório?}
    H --> J
    I --> K{Aprovação humana ancorada}
    K -->|Aprovada| J
    K -->|Rejeitada| X([BLOCKED])

    J -->|Sim| L[WAITING_HUMAN_CHECKPOINT]
    J -->|Não| M[Tasks prontas]
    L -->|Aprovada| M
    L -->|Rejeitada| X

    E --> N[Verificar com baseline]
    F --> O[Implementar task]
    M --> O
    O --> N

    N --> P{Verificação passou?}
    P -->|Não| Q[Registrar falha ou regressão]
    Q --> O
    P -->|Sim| R[Preparar PR]
    R --> S[Revisar diff e evidências]
    S --> T{Decisão humana de merge}
    T -->|Aprovado| U[Fechar entrega e arquivar evidências]
    T -->|Achados| O
    U --> V([DONE])

    classDef human fill:#fff3cd,stroke:#b58105,color:#4a3600;
    classDef blocked fill:#f8d7da,stroke:#b02a37,color:#58151c;
    classDef done fill:#d1e7dd,stroke:#146c43,color:#0f5132;
    class L,K,T human;
    class X blocked;
    class V done;
```

Leia os losangos como decisões, não como etapas automáticas. Os pontos amarelos pertencem
ao humano: o agente prepara a evidência, mas não aprova contrato, risco ou merge sozinho.
Um retorno para implementação significa que há achados para corrigir; não é uma falha do
fluxo.

### 1. Discovery

O agente identifica os arquivos afetados, os comandos de verificação e os padrões locais
relevantes. As conclusões devem citar arquivos reais; “parece que o projeto usa X” não é
evidência suficiente.

### 2. Classificação

O agente determina o nível, avalia os gatilhos de operação e registra premissas quando uma
decisão não foi respondida. Essa etapa impede que uma mudança complexa siga como se fosse um
ajuste local.

### 3. Clarificação e planejamento

As perguntas devem ser poucas e úteis. O agente pergunta apenas sobre algo que possa mudar:

- contrato;
- regra de negócio;
- risco;
- rollout ou rollback;
- divisão do trabalho.

No Level 3, o planejamento inclui uma spec com requisitos testáveis, contract check quando
há contrato envolvido e fatiamento em tasks. Nos níveis 4 e 5, entram também design,
mapa da entrega, estratégia de PRs e plano de rollback. No Level 5, entra a revisão de
risco antes do código.

### 4. Checkpoints humanos

Quando uma decisão pertence ao time, o agente entra em uma sala de espera e pergunta. Isso
é esperado. Silêncio não é aprovação e o agente não deve escrever a aprovação por conta
própria.

Ao responder, escreva a decisão claramente. O framework registra suas palavras literalmente
em `decision_quote`; ele não deve substituir sua fala por “o usuário aprovou”. Nos níveis
que exigem âncora, a decisão também aponta para uma issue, PR ou run verificável.

### 5. Tasks e implementação

Cada task tem uma fronteira explícita: requisitos, arquivos permitidos e critérios de
pronto. A implementação deve permanecer dentro dessa fronteira. Um problema incidental
encontrado em outro lugar é registrado para depois; ele não vira correção silenciosa no
mesmo trabalho.

### 6. Verificação

Antes da primeira alteração, o agente captura o baseline. Depois, executa os comandos
declarados pelo repositório e informa o exit code. Se algo falhar, a falha é classificada
como causada pela mudança ou como pré-existente somente quando o baseline permite essa
conclusão.

### 7. PR e revisão

O PR é preparado a partir das tasks concluídas e dos relatórios medidos. A revisão analisa
o diff real contra o escopo, critérios, contrato, testes e riscos. Preparar o PR não é
aprová-lo; o merge continua sendo uma decisão humana.

### 8. Fechamento

No closeout, decisões e aprendizados duráveis são preservados antes que artefatos
transitórios sejam arquivados ou removidos. Um follow-up obrigatório sem referência externa
impede o fechamento; parar com esse bloqueio é o comportamento correto.

## Artefatos: o que significa cada um

Você não precisa criar esses arquivos manualmente em uma mudança comum. Eles aparecem quando
o nível e a etapa justificam sua existência.

Desde a `v2.0.0` eles são **nove**, e a unidade de decisão é a **seção**: o nível decide
quais blocos de cada arquivo existem, e seção que não se aplica é **deletada**.

| Artefato | Para que serve | Quando aparece |
|---|---|---|
| `intake.md` | Nível, risco, gatilhos avaliados, evidências do discovery, premissas e a lista do que **não** foi gerado | Level 2 e acima |
| `planning.md` | Spec (requisitos e critérios testáveis), contrato (consumidores encontrados, antes/depois, compatibilidade), design (abordagem e alternativas), mapa (fases, dependências, checkpoints, conclusão) e estratégia de PRs | Level 3 e acima, com os blocos que o nível exige |
| `safety.md` | Revisão de risco com **veredito** e plano de rollback com a validação dele | Level 5 sempre; Level 4 quando a entrega é operacional |
| `approvals.md` | O registro de cada checkpoint humano, **uma seção por gate** | quando um gate de `.ai/agent/human-gates.md` é obrigatório |
| `task-card-*.md` | Define uma unidade implementável com arquivos permitidos e critérios | Level 2 e acima, um por task |
| `implementation-report-*.md` | Registra o que foi implementado e como foi verificado | Level 2 e acima, um por task |
| `review-record-*.md` | Descrição do PR, triagem da AI Review e análise humana do diff | um por PR |
| `closeout.md` | Resultado, requisitos atendidos, follow-ups, riscos residuais, aprendizado proposto, conhecimento durável e a retenção aplicada | no fechamento |
| `delivery-state.json` | Mantém a memória e a cadeia de estados da entrega | Level 3 e acima (obrigatório); opcional em Level 1 e 2 |
| `<delivery-id>-audit.json` | Preserva evidências essenciais após o fechamento, em `.ai/deliveries/_archive/` | no fechamento |

**Entrega criada antes da `v2.0.0` continua funcionando.** O lint lê os nomes antigos
(`spec.md`, `risk-review.md`, `human-checkpoint-CHK-001.md`, …) com as **mesmas** regras, e
avisa nomeando o arquivo consolidado de destino. Para converter:

```bash
python3 .ai/lint/migrate-artifacts.py          # relatório, nada é escrito
python3 .ai/lint/migrate-artifacts.py --apply  # escreve e remove o legado
```

A regra é gerar somente o que reduz risco ou responde uma decisão. Template disponível não
é sinônimo de artefato obrigatório.

## O papel do humano

O framework não tenta automatizar decisões que precisam de responsabilidade do time. Você
continua responsável por:

- confirmar escopo quando ele muda o resultado;
- decidir contratos e regras de negócio ambíguos;
- aprovar ou rejeitar checkpoints;
- revisar o diff e os limites do PR;
- decidir merge, rollout e follow-ups;
- corrigir o contexto do projeto quando ele estiver desatualizado.

Uma aprovação deve ser verificável. Use a intenção de checkpoint depois que o agente abrir
um checkpoint; não use “implemente” para tentar atravessar uma sala de espera.

## O que fazer quando o agente para

Parar pode ser o resultado correto. Primeiro identifique o motivo:

| Sintoma | Significado | Próxima ação |
|---|---|---|
| Pergunta de decisão com artefato pronto | Checkpoint humano pendente | Responda com aprovação, rejeição ou condição |
| Artefato necessário não existe na versão instalada | O nível exige capacidade ausente | Conduza fora do framework ou atualize a instalação conscientemente |
| Duas fontes trazem regras diferentes | Conflito de autoridade | Pare e reporte; não escolha silenciosamente |
| Validação acusa guard ou transição | Estado não pode avançar com a evidência atual | Leia o achado e complete a pré-condição |
| Upgrade bloqueado | Há entrega aberta ou estado ilegível | Feche/congele a entrega ou corrija o estado antes do upgrade |

Não contorne um bloqueio alterando diretamente `status`, preenchendo `true` ou inventando
uma âncora. O estado existe para tornar essas decisões auditáveis.

## Comandos úteis no dia a dia

Os comandos abaixo são pontos de referência para o repositório filho. Use os comandos
declarados no `AGENTS.md` do projeto para build, teste e lint; não invente uma verificação
substituta.

Verificar a instalação:

```bash
bash .ai/lint/validate.sh --install-check
```

Rodar a validação completa:

```bash
bash .ai/lint/validate.sh
```

Retomar uma entrega pela linguagem natural:

```text
Onde paramos na entrega de <nome ou id>?
```

Atualizar o framework também começa em linguagem natural:

```text
Atualiza o framework e me mostra o que muda.
```

O agente apresenta o comando do instalador; ele não executa o instalador por conta própria.

## Primeira sessão recomendada

Se você acabou de instalar o framework, siga esta sequência:

1. Confirme se o repositório está em modo por-repo ou global.
2. Rode o onboarding e preencha o contexto com evidências reais.
3. Execute o install-check.
4. Faça uma mudança pequena e reversível para conhecer a rota.
5. Faça uma mudança de duas camadas para observar spec, tasks e checkpoint.
6. Revise o estado e os artefatos produzidos antes de iniciar uma entrega crítica.

Um primeiro pedido simples pode ser:

```text
Corrija apenas o texto da mensagem de erro exibida quando o arquivo não é encontrado.
Faça a verificação declarada e me diga quais arquivos foram alterados.
```

Depois, experimente uma mudança que atravesse camadas:

```text
Adicione suporte a busca por e-mail no endpoint de clientes, na regra de negócio e no acesso a dados. Preserve consumidores existentes e proponha os testes necessários.
```

O objetivo da primeira sessão não é produzir uma grande feature. É aprender onde o agente
classifica, quando ele pergunta, que evidência ele registra e como você retoma a entrega.

## Perguntas frequentes

### Preciso decorar comandos?

Não. Linguagem natural é o caminho principal. Os atalhos existem para quem já conhece uma
etapa, mas não mudam as regras do framework.

### Toda mudança cria uma entrega em `.ai/deliveries/`?

Não. Level 1 e Level 2 podem ser concluídos em uma sessão sem estado durável. O estado é
obrigatório a partir do Level 3.

### Posso pedir ao agente para ignorar um teste?

Você pode explicar por que um teste é inviável ou desnecessário; o agente deve registrar a
decisão e o impacto. “Ignore” não transforma uma verificação não executada em verificação
verde.

### Posso aprovar dizendo apenas “ok”?

Se houver um checkpoint aberto, uma resposta curta pode ser suficiente, desde que seja
inequívoca. O agente deve registrar exatamente suas palavras e preservar qualquer condição
que você tenha incluído.

### O que faço com um achado incidental?

Peça para registrá-lo como follow-up ou abra uma nova mudança. Não misture a correção com a
task atual sem reavaliar o escopo e o risco.

### Quem decide o nível?

O agente aplica a política do framework com base no discovery. Se você discordar, discuta a
evidência, o alcance ou o risco; não force o nível apenas para reduzir a documentação.

### O framework substitui code review?

Não. Ele melhora a preparação e a evidência da revisão. A decisão de merge continua humana.

## Onde consultar depois

Este guia é a porta de entrada. Quando precisar de mais detalhe:

- `.ai/docs/GUIA.md` explica o fluxo do ponto de vista de quem usa;
- `.ai/docs/REFERENCIA.md` lista regras e estruturas de forma mais técnica;
- `.ai/docs/PROBLEMAS.md` organiza sintomas e soluções;
- `.ai/agent/delivery-router.md` define o roteamento das intenções;
- `.ai/agent/level-policy.md` é a fonte única dos níveis e do orçamento de diff;
- `.ai/agent/state-machine.md` define estados, arestas e guards;
- `.ai/agent/human-gates.md` explica os checkpoints humanos;
- `.ai/skills/local/INDEX.md` lista procedimentos específicos do time, quando existirem.

Se houver conflito entre este guia e uma política normativa, a política normativa vence. O
guia explica o uso; não substitui as regras que o framework executa.
