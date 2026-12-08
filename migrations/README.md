# migrations — como escrever uma migração, e por que ela falha em voz alta

O `install.sh` executa `migrations/<versao-atual>_to_<versao-alvo>.sh` quando esse arquivo
existe **e é executável**, antes de sincronizar os caminhos FRAMEWORK. A versão atual vem do
`.ai/framework.lock` do repositório filho; a alvo é a tag pedida.

Arquivo presente e **não** executável é erro, não "pular a migração": uma migração que o
instalador ignora em silêncio é pior que nenhuma.

## Nenhuma migração de INSTALADOR existe nesta versão, e a da `v2.0.0` é deliberadamente de operador

A `v1.0.0` é o **piso**: não há versão anterior a migrar por este mecanismo. Este diretório
é o gancho do **instalador**, e o contrato abaixo precisa estar escrito antes de a primeira
migração existir — depois dela, o contrato já estará sendo lido do exemplo errado.

**A `v2.0.0` consolidou 19 artefatos de uma entrega Level 5 em 9, e NÃO trouxe
`v1.1.0_to_v2.0.0.sh`.** A ausência é decisão, não esquecimento, e tem dois motivos:

1. **O upgrade não quebra nada sem ela.** O lint lê os dois formatos, com as mesmas regras
   sobre as mesmas seções, e um artefato em nome antigo recebe o aviso
   `artifacts-legacy-layout` nomeando o destino. Migração de instalador existe para o caso
   em que **não migrar quebra**, e esse caso não é este.
2. **A migração remove arquivo, e remoção é irreversível.** O contrato abaixo exige
   `<nome>.bak` justamente por isso, e uma consolidação de 15 arquivos em 6 deixaria 15
   `.bak` num diretório de classe REPOSITÓRIO que o instalador promete nunca tocar. Quem
   decide quando pagar esse custo é quem opera o repositório, não o instalador.

A migração existe, é **payload**, e quem a roda é o operador:

```bash
python3 .ai/lint/migrate-artifacts.py          # relatório, NADA é escrito
python3 .ai/lint/migrate-artifacts.py --apply  # escreve e remove o legado
python3 .ai/lint/migrate-artifacts.py --apply --keep   # escreve e PRESERVA o legado
```

Ela é fail-closed nas duas pontas que importam: destino que já existe e não é origem de si
mesmo **não é sobrescrito** (e nenhum legado é removido naquela entrega), e sem
`check-artifacts.py` ao lado — onde mora a tabela do par legado → consolidado — ela **para
em vez de adivinhar**. Os dois comportamentos têm caso falsificante em
`checks/migration.sh`, passos 4 e 5.

## Contrato de uma migração

### 1. Nunca apaga o original

O original é **renomeado** para `<nome>.bak`, no mesmo diretório, e o arquivo convertido
toma o lugar dele. Nunca `rm`, nunca `>` sobre o original, nunca "converte no lugar e
confia no git" — o repositório filho pode ter a mudança não comitada, e o `git status` não
acusa um arquivo que voltou com o mesmo nome e conteúdo plausível.

Havendo `<nome>.bak` de uma migração anterior: **falhe**, nomeando o arquivo. Sobrescrever
um `.bak` é apagar o original de duas versões atrás.

### 2. Recusa o que não consegue converter fielmente

Encontrando construto que ela não sabe converter, a migração **para**, e a mensagem nomeia
**a linha** e **o motivo**. Não converte "o mais próximo possível", não deixa placeholder,
não anota TODO no arquivo convertido.

A razão: o arquivo convertido passa a ser lido como verdade pelo agente na entrega seguinte.
Conversão aproximada de um campo de estado é um estado que mente, e o lint não tem como
saber que aquele valor foi inventado por uma migração — para ele, é o que o repositório
afirma sobre si mesmo.

### 3. Falha em voz alta: exit diferente de zero

Nenhum caminho de erro sai `0`. Nenhum `|| true`. Nenhum achado consumido por `tail` ou por
inspeção visual de saída. O instalador lê o **exit code** e aborta a instalação inteira:

```sh
"$MIGRATION" "$TARGET" || die "migração ${PREV_VERSION}_to_${TAG}.sh falhou"
```

### 4. Idempotente, ou recusa rodar duas vezes

Rodar a mesma migração duas vezes não pode produzir resultado diferente de rodá-la uma. Se
a conversão não é naturalmente idempotente, detecte o estado já convertido e **saia 0 sem
fazer nada**, dizendo que não havia o que converter.

### 5. Só toca o que é do repositório filho

Caminhos de classe **REPOSITÓRIO** (`.ai/context`, `.ai/deliveries`, `.ai/skills/local`) e
**HÍBRIDO** (`AGENTS.md`, fora do bloco gerenciado). Nunca os de classe FRAMEWORK: eles são
substituídos pela cópia da tag nova logo depois, e qualquer coisa que a migração escrever
neles é apagada no mesmo segundo.

### 6. Reporta o que fez, por arquivo

Uma linha por arquivo convertido, com o caminho relativo e o nome do `.bak`. Migração
silenciosa que "deu certo" é indistinguível de migração que não rodou.

## O defeito que esta página existe para não repetir

Na linhagem de origem deste framework, uma migração **convertia errado e saía 0** em sete
construtos — **apagando o original**. O lint rodava depois e dizia OK, porque o que ele lia
era um arquivo bem formado com conteúdo errado.

O pior caso aceitável é **"há um backup para conferir"**. O pior caso inaceitável é **"o
estado foi destruído e o lint disse OK"**.

## Esqueleto

```sh
#!/usr/bin/env bash
# migrations/<atual>_to_<alvo>.sh — <uma frase: o que converte>
#
# Uso: <atual>_to_<alvo>.sh <raiz-do-repositorio-filho>
set -u

TARGET="${1:-}"
[ -n "$TARGET" ] || { echo "erro: uso: $0 <raiz-do-repositorio-filho>" >&2; exit 1; }
[ -d "$TARGET" ] || { echo "erro: não é diretório: $TARGET" >&2; exit 1; }

die() { echo "erro: migração: $*" >&2; exit 1; }

convertidos=0
# ... para cada arquivo do escopo:
#   1. decida se ele já está convertido  -> siga, sem tocar
#   2. decida se sabe convertê-lo        -> NÃO sabendo: die "<caminho>:<linha>: <motivo>"
#   3. [ -e "$f.bak" ] && die "$f.bak já existe: migração anterior não foi conferida"
#   4. mv "$f" "$f.bak" || die "não foi possível preservar $f"
#   5. escreva o convertido em "$f"      -> falhando: die, e o .bak está lá
#   6. echo "  convertido: ${f#$TARGET/} (original em ${f#$TARGET/}.bak)"
#      convertidos=$((convertidos + 1))

if [ "$convertidos" -eq 0 ]; then
  echo "  nada a converter"
fi
exit 0
```
