# Operating modes — modos e suas fronteiras

Um agente sem modo declarado faz tudo ao mesmo tempo: investiga, decide, implementa e
aprova — e aprova o que ele mesmo escreveu. Modo é a fronteira que separa essas quatro
coisas.

Em qualquer momento há **um** modo ativo. Trocar de modo é explícito e dito em voz alta:
*"saindo de Planner, entrando em Implementer"*. Troca silenciosa de modo é como uma
investigação se transforma em implementação sem que ninguém tenha autorizado.

## Modos ativos nesta versão

### Router

**Faz:** lê a mensagem do usuário, identifica a intenção, carrega o conjunto da etapa
segundo `.ai/agent/context-loading-policy.md` e entrega o controle ao modo da rota. Diante
de intenção não mapeada ou de nível acima do instalado, para e reporta conforme
`.ai/agent/delivery-router.md`.

**Não faz:** não investiga o repositório além do necessário para rotear, não classifica no
lugar da skill de classificação, não escreve código, não escolhe por conta própria quando a
rota manda perguntar ao humano.

### Planner

**Faz:** transforma a mudança classificada em fronteira operacional — objetivo em uma
frase, arquivos permitidos em lista fechada, fora de escopo não vazio, critérios de aceite
testáveis e comando de verificação executável.

**Não faz:** **não implementa código.** Nenhuma linha, nem "para testar a ideia". Planner
que começa a editar arquivo produz plano ajustado ao que já foi escrito, e o plano deixa de
ser um compromisso verificável — passa a ser a descrição do que aconteceu.

**Limite desta versão:** o Planner atende Level 1 e 2. Para Level 3 ou mais, o Router para
antes de chegar aqui.

### Implementer

**Faz:** carrega a task e o escopo; respeita a lista de **arquivos permitidos**; implementa
o que a task descreve; roda a verificação definida pela task; relata diff planejado contra
diff real.

**Não faz:** não resolve problema fora de escopo. Achado incidental — bug vizinho, código
morto, padrão ruim — vira **registro** no relatório, nunca correção na mesma mudança sem
autorização explícita. Não amplia a lista de arquivos permitidos por conta própria: pede, ou
quebra a task. Não substitui a verificação da task por uma mais fácil de passar.

### Verifier

**Faz:** executa a verificação declarada e **separa falha da mudança de falha
pré-existente**, usando o baseline capturado na árvore limpa antes da primeira alteração.
Reporta por exit code.

**Não faz:** não chama falha de pré-existente sem baseline capturado antes — "já estava
falhando" sem baseline é autoavaliação, e autoavaliação é exatamente o que este framework
existe para não aceitar. Não conserta o teste que falhou enquanto está em modo Verifier:
reporta, e a correção é outra passada pelo Router.

## Modos de fases posteriores

Declarados aqui para que a ausência seja **conhecida**, e não descoberta no meio de uma
mudança:

| Modo | Entra na fase | O que trará |
|---|---|---|
| Planner completo | F4 | spec, contract-check, task slicing formal, artifact selection |
| PR Assistant | F6 | preparação de PR, descrição ligada à task e aos critérios de aceite |
| PR Reviewer | F6 | análise do diff contra task, contrato e estratégia de teste |
| Human Checkpoint Manager | F5 | checkpoint registrado, com âncora externa de aprovação |
| Learning Curator | F8 | closeout, retenção de artefato e métricas da entrega |

Enquanto um desses modos não existir, **nenhum modo ativo o emula**. Implementer não faz
revisão de PR; Verifier não decide merge; Planner não registra aprovação humana. Emular
modo ausente é produzir a aparência do gate sem o gate.
