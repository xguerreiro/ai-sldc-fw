# MANIFEST — distribuição do AI SLDC Framework

Este arquivo é a **fonte única da distribuição**: o que sai deste repositório central,
onde cada coisa aterrissa no repositório filho, e quem é dono de qual arquivo depois
que a instalação acontece.

Mudança neste arquivo é de nível **fundacional** (ver `EVOLUTION.md`).

## Mapeamento

O payload do framework vive em `framework/`. A regra é um-para-um:

```text
framework/<p>  →  .ai/<p>
```

Exemplos: `framework/agent/registry.md` é instalado como `.ai/agent/registry.md`;
`framework/lint/validate.sh` é instalado como `.ai/lint/validate.sh`.

Nada fora de `framework/` é instalado. `README.md`, `CHANGELOG.md`, `EVOLUTION.md`,
`LATEST`, `MANIFEST.md`, `install.sh`, `install-global.sh`, `init-project.sh`, `stubs/`,
`fixtures/`, `checks/`, `harness/`, `onboarding/`, `migrations/` e `docs/` pertencem ao
repositório central e nunca são copiados para o filho.

`framework/docs/` **é** payload e **é** instalado, como `.ai/docs/`: ele é a documentação
de **funcionamento** do framework, lida por quem opera o repositório filho. Não confundir
com `docs/`, na raiz, que é o decision log do repositório central.

A regra que decide é a primeira frase deste parágrafo; a enumeração é ilustrativa e existe
para que um diretório de topo novo não fique sem menção. Diretório de topo criado e não
citado aqui continua excluído pela regra geral — mas a omissão é o começo do drift que este
arquivo existe para impedir.

## Lista normativa dos caminhos FRAMEWORK

Esta é a lista lida por verificador. Alterar aqui obriga alterar `install.sh`, e
vice-versa.

<!-- aisldc:framework-paths:start -->
framework/agent
framework/bin
framework/commands
framework/docs
framework/lint
framework/metrics
framework/skills
framework/templates
<!-- aisldc:framework-paths:end -->

`framework/docs` entrou na lista normativa na `v1.0.0`, que é a versão que o criou — a
regra é a de sempre: caminho declarado aqui sem existir em disco reprova o check 2, e
diretório em disco fora desta lista reprova pelo sentido inverso. **Todos** os diretórios
previstos pelo layout existem a partir desta versão.

`framework/bin` entrou depois da `v3.2.0`, com o gerador de esqueleto de entrega
(`framework/bin/new-delivery.py`, instalado como `.ai/bin/new-delivery.py`): é executável de
runtime, lido pelo agente no repositório filho, e por isso é payload
(`docs/decisions/DEC-017-gerador-de-esqueleto-de-entrega.md`).

## Classes de propriedade de arquivo

| Classe | Caminhos | Comportamento no upgrade |
|---|---|---|
| FRAMEWORK | `framework/agent` `framework/bin` `framework/skills` `framework/templates` `framework/commands` `framework/lint` `framework/metrics` `framework/docs` | **sobrescritos** |
| REPOSITÓRIO | `.ai/context` `.ai/deliveries` `.ai/skills/local` | criados 1x do stub; **nunca tocados** |
| HÍBRIDO | `AGENTS.md` | só o bloco `aisldc:managed` é atualizado |

A coluna "Caminhos" da classe FRAMEWORK descreve o conjunto do layout completo; a lista
efetivamente sincronizada por esta versão é a **lista normativa** acima.

Consequência direta de "nunca tocados": não-conformidade em conteúdo de classe
REPOSITÓRIO **não bloqueia instalação**. No modo `--install-check` ela é **aviso**;
erro só no modo completo de `framework/lint/validate.sh`.

### Origem dos caminhos REPOSITÓRIO

| Caminho criado no filho | Stub de origem |
|---|---|
| `.ai/context/README.md` | `stubs/context-stub.md` |
| `.ai/deliveries/README.md` | `stubs/deliveries-README.md` |
| `.ai/skills/local/` | diretório vazio (marcador `.gitkeep`) |
| `.ai/skills/local/INDEX.md` | `stubs/skills-local-INDEX.stub.md` |
| `AGENTS.md` | `stubs/AGENTS.stub.md` |

### Caminho REPOSITÓRIO dentro de destino FRAMEWORK

Um caminho de classe REPOSITÓRIO mora **dentro** de um destino de classe FRAMEWORK:

| Caminho REPOSITÓRIO | Destino FRAMEWORK que o contém |
|---|---|
| `.ai/skills/local` | `.ai/skills` (de `framework/skills`) |

As duas classes se contradizem nesse ponto: `.ai/skills` é **sobrescrito** no upgrade e
`.ai/skills/local` é **nunca tocado**. A sobrescrita é implementada por remoção do destino
seguida de cópia, então, sem tratamento explícito, o upgrade apagaria o conteúdo local e o
recriaria vazio — perda silenciosa de dado do repositório filho, que nem o `git status`
acusaria, porque o marcador `.gitkeep` volta idêntico.

A regra vigente é a da classe REPOSITÓRIO: **`.ai/skills/local` é preservado através da
sincronização** (ver `docs/decisions/DEC-009-slot-de-skills-locais.md`). O `install.sh` guarda o caminho antes de remover o destino FRAMEWORK que o
contém e o restaura depois da cópia (lista `FRAMEWORK_PRESERVE`). O comportamento tem caso
falsificante no passo 5 de `checks/install-fixture.sh`.

## Exclusões dentro do payload

Caminho que vive sob `framework/` e **não** é instalado no filho:

| Caminho | Motivo |
|---|---|
| `framework/examples/` | exemplares para few-shot e leitura humana no repositório central |
| `framework/lint/validate-source.sh` | verifica a auto-consistência do repositório **central**; não tem alvo no filho |
| `framework/lint/check-examples.sh` | verifica os exemplares de `framework/examples/`, que não são instalados; no filho ele leria um diretório que não existe, e executor que abre caminho inexistente devolve "nada encontrado" em vez de falhar |

Exclusão não é caminho: a lista normativa continua sendo a do bloco acima. O instalador
sincroniza o caminho inteiro e então remove as exclusões do destino.

## Check automático, nos dois sentidos

A lista normativa de caminhos FRAMEWORK deste arquivo e a lista de caminhos do
`install.sh` são confrontadas por check automático **nos dois sentidos**:

- caminho presente no MANIFEST e ausente do `install.sh` → **FAIL**;
- caminho presente no `install.sh` e ausente do MANIFEST → **FAIL**.

O check é o número 2 de `framework/lint/validate-source.sh`, roda em CI a cada `push` e
`pull_request`, e é consumido pelo exit code.

## Regra crítica — caminhos de runtime no conteúdo

O conteúdo dos artefatos do payload referencia **caminhos de runtime** (`.ai/agent/...`),
que é a forma instalada no filho. Nunca reescreva uma referência interna de artefato para
`framework/...`: o leitor daquele texto é um agente rodando no repositório filho, onde
`framework/` não existe.
