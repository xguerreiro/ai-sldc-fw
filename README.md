# AI SLDC Framework

Governança de entrega de software assistida por IA, **proporcional ao risco**, em PT-BR,
distribuída como arquivos: sem registry, sem serviço, sem dependência de runtime. Se
instala copiando arquivos para dentro do repositório que vai usá-lo.

Versão corrente: ver `LATEST`.

> **Estado nesta versão (v0.1.0):** o framework **instala e é inerte**. A fundação, a
> distribuição e o CI existem; nenhum comportamento de agente existe ainda. Isso é
> deliberado — o contrato que fica caro de mudar depois é o que vem primeiro.

## Mapa de diretórios

| Caminho | Propriedade | O que é |
|---|---|---|
| `framework/` | payload | o que é instalado no filho: `framework/<p>` → `.ai/<p>` |
| `framework/agent/` | FRAMEWORK | vocabulário e políticas lidas pelo agente |
| `framework/lint/` | FRAMEWORK | verificadores |
| `stubs/` | central | arquivos criados **uma vez** no filho (classe REPOSITÓRIO e HÍBRIDO) |
| `fixtures/` | central | alvos sintéticos de teste, versionados |
| `checks/` | central | suítes executáveis do repositório central |
| `docs/decisions/` | central | decisões registradas (`DEC-NNN-<slug>.md`) |
| `.github/workflows/` | central | CI |
| `MANIFEST.md` | central | **fonte única** da distribuição |
| `EVOLUTION.md` | central | níveis de mudança e ritual de release |
| `install.sh` | central | instalação e upgrade por-repo |

`framework/lint/validate-source.sh` vive no payload mas **não é instalado**: verifica o
repositório central. Ver `MANIFEST.md`, seção "Exclusões dentro do payload".

## Como instalar

Na **raiz** do repositório que vai receber o framework:

```bash
AISLDC_SOURCE=<url-ou-caminho-do-repo-do-framework> bash install.sh v0.1.0
```

A tag é obrigatória. O script é apenas o bootstrap: o conteúdo instalado vem sempre do
clone da tag pedida, nunca da árvore de trabalho onde o script está.

O que a instalação faz, em ordem: recusa rodar fora da raiz de um repositório git →
bloqueia se houver entrega ativa → clona a tag → roda migração, se houver → sincroniza
os caminhos FRAMEWORK → cria os caminhos REPOSITÓRIO **uma vez** → atualiza **só** o
bloco `aisldc:managed` do `AGENTS.md` → grava `.ai/framework.lock` → roda o install-check
e **falha** se ele reprovar.

Upgrade é a mesma linha com outra tag. Arquivo de classe REPOSITÓRIO
(`.ai/context`, `.ai/deliveries`, `.ai/skills/local`) sobrevive intacto; o bloco
gerenciado do `AGENTS.md` é atualizado e tudo fora dele é preservado.

### Verificar uma instalação

```bash
bash .ai/lint/validate.sh --install-check
```

## Como as versões funcionam

`vMAIOR.MENOR.PATCH`: **MAIOR** = quebra de contrato na fundação · **MENOR** =
aditivo/compatível · **PATCH** = correção de texto. Os níveis de mudança e o ritual de
release estão em `EVOLUTION.md`; `LATEST`, o topo do `CHANGELOG.md` e a tag git anotada
são confrontados por check automático.

Tag publicada nunca é movida. Release reprovado na primeira instalação gera **tag de
correção**, nunca ajuste manual no repositório filho.

## Regra crítica — caminhos de runtime no conteúdo

O conteúdo dos artefatos do payload referencia **caminhos de runtime** (`.ai/agent/...`),
que é a forma instalada no filho. Nunca reescreva uma referência interna de artefato para
`framework/...`: quem lê aquele texto é um agente rodando no repositório filho, onde
`framework/` não existe.

## Gates

```bash
bash framework/lint/validate-source.sh
bash checks/install-fixture.sh
```

Os dois rodam em CI a cada `push` e `pull_request`, sem `|| true` e sem consumo de saída
por `tail`: o resultado é o exit code.
