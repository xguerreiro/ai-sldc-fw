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
`LATEST`, `MANIFEST.md`, `install.sh`, `stubs/`, `fixtures/`, `checks/` e
`docs/` pertencem ao repositório central e nunca são copiados para o filho.

## Lista normativa dos caminhos FRAMEWORK

Esta é a lista lida por verificador. Alterar aqui obriga alterar `install.sh`, e
vice-versa.

<!-- aisldc:framework-paths:start -->
framework/agent
framework/lint
<!-- aisldc:framework-paths:end -->

Os demais diretórios previstos pelo layout — `framework/skills`, `framework/templates`,
`framework/commands`, `framework/metrics`, `framework/docs` — **ainda não existem** nesta
versão. Cada um entra na lista normativa acima na fase que o cria, e não antes: caminho
declarado aqui sem existir em disco reprova o check 2.

## Classes de propriedade de arquivo

| Classe | Caminhos | Comportamento no upgrade |
|---|---|---|
| FRAMEWORK | `framework/agent` `framework/skills` `framework/templates` `framework/commands` `framework/lint` `framework/metrics` `framework/docs` | **sobrescritos** |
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
| `AGENTS.md` | `stubs/AGENTS.stub.md` |

## Exclusões dentro do payload

Caminho que vive sob `framework/` e **não** é instalado no filho:

| Caminho | Motivo |
|---|---|
| `framework/examples/` | exemplares para few-shot e leitura humana no repositório central |
| `framework/lint/validate-source.sh` | verifica a auto-consistência do repositório **central**; não tem alvo no filho |

Exclusão não é caminho: a lista normativa continua sendo `framework/agent` e
`framework/lint`. O instalador sincroniza o caminho inteiro e então remove as exclusões
do destino.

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
