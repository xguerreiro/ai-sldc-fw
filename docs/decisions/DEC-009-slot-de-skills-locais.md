# DEC-009 — o slot de skills do time é classe REPOSITÓRIO, e as três peças são indivisíveis

> **Nota de numeração.** O roteiro da fase pedia este arquivo como `DEC-008`. `DEC-008` já
> existe (`DEC-008-metrica-mede-entrega.md`, da `v0.9.0`), e `DEC-` **nunca** é reutilizado —
> é regra da fundação, declarada no `framework/agent/registry.md` e no `EVOLUTION.md`. A
> contradição está declarada aqui em vez de resolvida pela reutilização do id.

## Status

aceita

## Contexto

O framework substitui `.ai/agent`, `.ai/skills`, `.ai/templates`, `.ai/commands`, `.ai/lint`,
`.ai/metrics` e `.ai/docs` a cada upgrade, por remoção do destino seguida de cópia. Um time
que adota o framework tem procedimento próprio que o framework não tem como saber — o passo
de deploy da casa, a convenção de feature flag, o jeito de gerar um fixture de banco local —
e, sem lugar para escrever isso, as duas saídas disponíveis eram ruins: escrever dentro de um
arquivo do framework (apagado no próximo upgrade, sem aviso) ou não escrever (e o
procedimento continua existindo só na cabeça de quem o conhece).

## Decisão

`.ai/skills/local/` é classe **REPOSITÓRIO** — criado uma vez do stub, **nunca** tocado no
upgrade — e o mecanismo só existe com **três peças na mesma entrega**: a declaração de classe
no `MANIFEST.md` com a lista de preservação, a criação do `INDEX.md` pelo `install.sh`, e a
seção de verificação por etapa em `framework/agent/context-loading-policy.md`.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| diretório livre, sem índice | carregar o diretório inteiro em cada etapa é o oposto da política de carregamento, e sem gatilho declarado a skill local é carregada por semelhança de texto — que é o bypass que a política existe para impedir |
| as skills do time dentro de `.ai/skills/` | é destino de classe FRAMEWORK: o upgrade apagaria o conteúdo e o recriaria vazio, e o `git status` do filho **não acusaria**, porque o marcador de diretório volta idêntico |
| as skills do time no `AGENTS.md` | o `AGENTS.md` tem teto de 80 linhas locais e é carregado em **toda** intenção; procedimento de deploy ali é custo pago em toda mudança trivial |
| só duas das três peças (classe + instalador, sem a política) | o arquivo existiria e **ninguém o leria**: slot declarado que nenhuma etapa consulta é slot que não existe, com a aparência de existir |

## Consequências

Positivas:
- o time tem um lugar durável para procedimento próprio, e o upgrade não o atropela;
- o carregamento continua sendo propriedade do roteador e da política: a skill local é
  carregada pelo **gatilho declarado no índice**, nunca por descoberta autônoma;
- o caso falsificante da preservação está no passo 5 de `checks/install-fixture.sh`, com
  sentinela no `INDEX.md` e numa skill local — esvaziar `FRAMEWORK_PRESERVE` reprova.

Negativas aceitas:
- **uma skill local pode contradizer o framework em silêncio se ninguém ler o conflito.** A
  skill local não passa por nenhuma trava do framework: não tem regra no catálogo, não tem
  caso falsificante e não tem exemplar conforme. O que a mantém dentro da governança é a
  regra "skill local que contradiz uma regra do framework é conflito: **pare e reporte**",
  escrita no stub do índice e na política — e essa regra é cumprida por quem lê, não por
  executor. É mitigação, não trava;
- `.ai/skills/local` é classe REPOSITÓRIO **dentro** de um destino FRAMEWORK, e as duas
  linhas da tabela de propriedade se contradizem lidas ao pé da letra. A resolução — classe
  mais específica vence, com lista de preservação nos dois lados — é uma exceção declarada,
  e toda exceção declarada é um lugar a mais onde o próximo aninhamento pode errar;
- o `INDEX.md` nasce com uma linha de exemplo, e tabela com só a linha de exemplo significa
  "nenhuma skill local". É ambíguo com "ninguém preencheu ainda", e o framework **não**
  distingue os dois: cobrar preenchimento aqui empurraria o time a inventar skill local para
  não deixar a tabela vazia, que é a cerimônia que o princípio anti-cerimônia proíbe.

## Aprovação

- Quem: @mantenedora
- Quando: 2026-12-06T00:00:00Z
- Citação literal: `o slot entra, e entra inteiro: classe, instalador e política na mesma entrega`
