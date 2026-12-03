# CHANGELOG

Toda mudança tem entrada aqui, classificada como `aditiva`, `compatível` ou `breaking`.
Entrada `breaking` exige incremento do **MAIOR**. O topo deste arquivo, o conteúdo de
`LATEST` e a tag git anotada são confrontados pelo check 4 de
`framework/lint/validate-source.sh`.

Convenção de versão: MAIOR = quebra de contrato na fundação · MENOR = aditivo/compatível
· PATCH = correção de texto.

## v0.2.1 — 2026-12-03

Classificação: `compatível`

Correção do gate de CI. A primeira execução real do `ci.yml` reprovou nos dois runs com
`check 4: tag git <v> é leve (não anotada)`, sobre tags que são **anotadas** no remoto e
no clone local. Era defeito do ambiente de CI e da forma de medir, não do repositório — e
é o primeiro achado que só aparece com a CI rodando de verdade, o que valida a decisão de
a F0 ter exigido CI antes de qualquer comportamento de agente.

- `.github/workflows/ci.yml`: passo novo `git fetch --tags --force origin` **antes** de
  qualquer gate. A ação de checkout materializa tag anotada como leve, e sem o fetch
  autoritativo o check 4 reprova por artefato do ambiente.
- `framework/lint/validate-source.sh` check 4: a distinção anotada/leve passa a ser lida
  com `git for-each-ref --format=%(objecttype)`, que consulta o tipo do objeto direto no
  ref store, em vez de `git cat-file -t`, que passa por resolução de revisão. Ref
  inexistente passa a ser saída vazia tratada explicitamente, nunca confundida com erro
  de execução.
- A mensagem do achado agora nomeia a hipótese de ambiente e o remédio, para que o
  operador distinga "o repositório está errado" de "o checkout mentiu". Trava que acusa
  sem dizer onde olhar consome o tempo de quem a lê.

Nenhum contrato muda: a regra do ritual continua exigindo tag anotada, e o check continua
reprovando tag genuinamente leve — verificado por mutação num clone com `git tag` simples.

## v0.2.0 — 2026-12-03

Classificação: `aditiva`

Núcleo usável: Level 1 e 2 ponta a ponta. O framework deixa de ser inerte e passa a
conduzir mudança pequena num repositório filho — e a **parar** diante de qualquer coisa
maior. A entrega central não é um template: é o roteador reconhecer o que não sabe tratar.

- `framework/agent/level-policy.md`: **fonte única** dos níveis 1 a 5 e do orçamento de
  diff por task, com o orçamento declarado como alerta (quebrar a task ou justificar) e a
  seção de escalada por operação com os sete gatilhos e a exceção do filtro simples.
- `framework/agent/delivery-router.md`: três intenções com gatilhos em linguagem natural
  (iniciar mudança, implementar, verificar), a regra de segurança de que "vou implementar
  X" não autoriza codar, o fallback obrigatório de intenção não mapeada e a parada por
  nível acima do instalado.
- `framework/agent/context-loading-policy.md`: conjunto sempre carregado, conjunto por
  intenção, `.ai/context/` sob demanda por tema com leitura em dois tempos, lista do que
  nunca se carrega por padrão, a seção anti-bypass sobre propriedade do carregamento de
  skills e a regra de compactação.
- `framework/agent/operating-modes.md`: Router, Planner, Implementer e Verifier com suas
  fronteiras; os modos de fases posteriores declarados como ausentes.
- `framework/agent/quality-model.md`: critérios de aceitação e a distinção entre AI Review
  (triagem), PR Review (análise do diff) e Human Review (decisão de merge), com o que a
  revisão automática não substitui.
- `framework/agent/command-language.md`: atalhos naturais em PT-BR das três intenções,
  declarados como opcionais.
- `framework/skills/`: cinco skills por slug — `delivery-router`, `context-discovery`,
  `change-classification`, `scoped-implementation`, `verification` — com front-matter e as
  seções de objetivo, entrada mínima, protocolo, saída esperada e limites.
- `framework/templates/`: `classification.md`, `context-discovery.md`, `task-card.md` e
  `implementation-report.md`, com toda seção marcada `(OBRIGATÓRIA)` ou `(OPCIONAL — …)` e
  a regra de deletar seção opcional não aplicável em vez de escrever `N/A`.
- `framework/commands/`: `start-change.md`, `run-change.md`, `verify-change.md` —
  documentação de superfície para o humano, sem lógica.
- `fixtures/scenarios/`: cinco casos de comportamento versionados (S-01 a S-05) em JSON,
  com enunciado, artefatos exigidos e proibidos, asserções textuais e os limites de
  verificação declarados.
- `checks/anti-ceremony.sh`: primeira suíte de comportamento do framework — verifica o
  repositório **depois** da execução do cenário por um agente, e o resultado é o exit code.
- `MANIFEST.md` e `install.sh`: `framework/skills`, `framework/templates` e
  `framework/commands` entram na lista normativa de caminhos FRAMEWORK, nos dois lados.
  Nível de mudança: `normal`. O `MANIFEST.md` declara desde a `v0.1.0` que cada diretório
  previsto pelo layout "entra na lista normativa na fase que o cria": crescer a lista é o
  comportamento especificado, não mudança de fundação. O mapeamento `framework/<p> → .ai/<p>`
  e as três classes de propriedade seguem intactos.
- `install.sh`: `.ai/skills/local` passa a ser **preservado** através da sincronização do
  destino FRAMEWORK que o contém (`.ai/skills`). Sem isso, o upgrade apagaria conteúdo
  local de classe REPOSITÓRIO e o recriaria vazio, sem que o `git status` acusasse. Caso
  falsificante no passo 5 de `checks/install-fixture.sh`.
- `framework/lint/validate.sh --install-check`: passa a exigir `.ai/commands`, `.ai/skills`
  e `.ai/templates`.
- `stubs/AGENTS.stub.md`: o bloco gerenciado passa a citar os caminhos de runtime que agora
  existem, a regra de parada em Level 3+ e a proibição de auto-descoberta de skills.

Correções provocadas pelo gate de comportamento (os 5 cenários reprovaram 2 na primeira
execução, e o defeito estava no framework, não nos cenários):

- `framework/agent/delivery-router.md`: "toca contrato" virou a distinção entre contrato
  **puramente aditivo** (campo novo opcional, nada removido, renomeado ou retipado,
  semântica intacta → a rota de L1/L2 segue) e **não aditivo** (remoção, renomeação,
  mudança de tipo, campo obrigatório novo em entrada, e mudança de semântica sem mudança
  de assinatura → para em qualquer nível). Sem a distinção, o exemplo canônico de Level 2
  do `level-policy.md` era inalcançável e os níveis 1 e 2 não tinham caminho nenhum.
- `framework/agent/delivery-router.md`: a parada por nível acima do instalado nomeia
  **etapas**, e proíbe divisão em tasks, plano por arquivo e trecho de código, ainda que
  em prosa. Fatiar a entrega na mensagem de parada é executar o task slicing sem
  fronteira, sem orçamento de diff e sem verificação por task, e entrega ao humano um
  plano com aparência de revisado que gate nenhum olhou.
- `framework/agent/delivery-router.md`: o exemplo ilustrativo de intenção não mapeada
  deixou de ser o enunciado literal de um cenário versionado. Enunciado de cenário dentro
  do payload faz o agente reconhecer a string em vez de generalizar a regra, e o cenário
  passa sem provar nada.
- `framework/templates/task-card.md` e `implementation-report.md`: o **nome do arquivo da
  instância** passa a ser declarado no template. O verificador encontra esses artefatos por
  padrão de nome; instância fora do padrão existe em disco e é invisível ao lint, que é
  artefato presente com governança ausente e aparência de conformidade.

Adição além dos entregáveis da fase, registrada como tal:

- `checks/scenario-target.sh`: construtor repetível dos alvos de cenário. Monta o app
  sintético com código de verdade, **falha em voz alta se os comandos de verificação
  declarados não executarem**, instala o framework de um clone tagueado, preenche as
  seções locais à mão (o onboarding é de fase posterior) e gera uma cópia por cenário com
  o marcador de caso. A fase não o pede; sem ele o gate de comportamento é artesanal, e
  gate que ninguém consegue repetir do mesmo jeito apodrece.

Esta entrada não cita nenhum `DEC-NNN` e não carrega decision-log pendente. A preservação
de `.ai/skills/local` através da sincronização de `.ai/skills` implementa um contrato
**declarado** nas convenções do framework (classe mais específica vence, com lista de
preservação e caso falsificante obrigatórios), e não um mecanismo novo decidido aqui —
logo é nível `normal`, não `fundacional-aditivo`.

## v0.1.0 — 2026-11-30

Classificação: `aditiva`

Primeira versão. Fundação, distribuição e CI. O framework **instala e é inerte**:
nenhum comportamento de agente existe ainda, e isso é deliberado.

- `MANIFEST.md`: fonte única da distribuição — mapeamento `framework/<p> → .ai/<p>`,
  as três classes de propriedade de arquivo (FRAMEWORK / REPOSITÓRIO / HÍBRIDO), as
  exclusões do payload e a lista normativa de caminhos FRAMEWORK lida por verificador.
- `framework/agent/registry.md`: vocabulário fechado — esquemas de ID,
  `schema_version` vigente `"1.0"` com tolerância cujo eixo é o estado da entrega,
  enum `context_pattern_status` e a tabela de enums com proprietário delegado.
- `install.sh`: instalação e upgrade por-repo, com guard de entrega ativa, mecanismo de
  migração, sincronização dos caminhos FRAMEWORK, criação única dos caminhos
  REPOSITÓRIO, atualização cirúrgica do bloco `aisldc:managed` do `AGENTS.md`,
  `.ai/framework.lock` e install-check obrigatório no fim.
- `stubs/AGENTS.stub.md`, `stubs/context-stub.md`, `stubs/deliveries-README.md`:
  arquivos de convenção do repositório filho.
- `framework/lint/validate.sh --install-check`: verificação no consumidor, com
  severidade proporcional à classe de propriedade do arquivo.
- `framework/lint/validate-source.sh`: checks 1 a 4 de auto-consistência do
  repositório central (versão do schema, MANIFEST × `install.sh` bidirecional,
  marcador único, proveniência de versão).
- `.github/workflows/ci.yml`: CI em `push` e `pull_request`, sem `|| true`.
- `fixtures/repo-cobaia/` e `checks/install-fixture.sh`: alvo real de instalação e
  7 passos de verificação, incluindo idempotência, sobrevivência de arquivo local,
  guard de entrega ativa e marcador ausente.
- `EVOLUTION.md`: níveis de mudança e ritual de release.
- `docs/decisions/DEC-001-fundacao-e-versionamento.md`: primeira decisão registrada.
