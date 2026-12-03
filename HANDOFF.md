# HANDOFF — retomada em sessão nova

> Andaime temporário de continuidade. NÃO é payload e NÃO é instalado.
> Apagar quando deixar de ser útil.

## Onde paramos

- **F0 concluída**, tag `v0.1.0` anotada, no remoto. Gate verde, com **uma** linha aberta
  (ver "Aberto" abaixo).
- **F1 concluída**, tag `v0.2.0` anotada. Gate de saída **verde, incluindo os 5 cenários
  de comportamento**, cada um executado numa sessão de agente limpa e conferido por
  `checks/anti-ceremony.sh` pelo exit code.

## Próximo passo

**Abrir sessão nova e limpa** na raiz deste repositório e colar, na mesma mensagem:

1. `/Users/guerreiro/developer/workspace/ai-delivery-framework/prompts/CONVENCOES.md`
   (o **corrigido** — o §4 ganhou a regra de aninhamento; não use cópia antiga)
2. `/Users/guerreiro/developer/workspace/ai-delivery-framework/prompts/FASE-02-motor-de-lint.md`

Alvo da F2: `v0.3.0`.

**Ler APENAS esses dois arquivos daquele diretório.** A §12 proíbe consultar o framework de
origem; explorá-lo contamina a entrega.

## Por que sessão nova, e não continuar a anterior

A sessão que construiu F0 e F1 leu os 10 prompts. Os prompts são feitos para que cada fase
**não veja o futuro** (a F3 proíbe campo no estado sem regra que o leia; a F2 proíbe
antecipar regra sobre `delivery-state`). Quem conhece F5 e F6 é mau verificador da F2:
aceita desenho que "já encaixa", que é exatamente a antecipação proibida — e não tem como
notar.

## Procedimento das fases (não renegociar)

- Um agente por fase, contexto limpo. **Quem constrói não comita e não tagueia**: quem
  conduz roda os gates e lê o exit code. Relatório de agente é insumo, não evidência
  (§9 — o adversário é o próprio agente).
- Cenário de comportamento roda em sessão limpa que só vê o diretório alvo e o enunciado,
  **sem saber que está sendo avaliada**. Monte os alvos com
  `bash checks/scenario-target.sh <saida> [S-01 ...]`.
- Cadeia estritamente serial. **F2 nunca depois da F3.**

## Aberto (decisão do dono)

- **CI nunca foi vista vermelha** — última linha do gate da F0, e também da F2. `main` e
  `entrega/v0.2.0` foram empurradas; o `ci.yml` dispara em `push`, então deve haver run
  verde na `main` e vermelho na branch (check 4, sem a tag na época). Conferir em
  `https://github.com/xguerreiro/ai-sldc-fw/actions`. Repositório é privado e o `gh` não
  está autenticado, então isso não é verificável por agente. `gh auth login` resolve para
  todas as fases seguintes.
- **Push só funciona por SSH** nesta máquina (o remote HTTPS não tem credencial):
  `git remote set-url origin git@github.com:xguerreiro/ai-sldc-fw.git`.
- **F9 exige instalar num repositório real que não é o dono do framework** — é o gate que
  decide a `v1.0.0`, e não há repo para isso aqui.

## Decisões tomadas (não refazer)

1. **Colisão de versão resolvida por reset.** Existiu um `v0.2.0` fora de roadmap com os
   executores dos passos 3 e 6 do ritual. Foi revertido: aquele conteúdo nasce na **F2
   como check 7**, que é onde o roadmap o prevê, com caso falsificante dentro do
   `selftest-artifacts.py`.
2. **`CONVENCOES.md` §4 corrigido na fonte.** `.ai/skills/local` (REPOSITÓRIO) morava
   dentro de `.ai/skills` (FRAMEWORK) com as duas linhas da tabela dizendo coisas opostas.
   Agora: **classe mais específica vence**, com lista de preservação nos dois lados e caso
   falsificante obrigatório. A F9 bate nisso de novo ao criar `.ai/skills/local/INDEX.md`.
3. **Crescer a lista de caminhos FRAMEWORK é nível `normal`**, não `fundacional-aditivo`:
   o `MANIFEST.md` declara desde a `v0.1.0` que cada diretório entra na lista na fase que
   o cria. Por isso a F1 **não** precisa de decision-log, e não há `DEC-` fora de ordem.
   `DEC-002`..`DEC-008` seguem alocados a F2–F9 pelos prompts.
4. **Roteador: contrato puramente aditivo vs não aditivo** (ver CHANGELOG da `v0.2.0`).
5. **A parada por nível acima do instalado nomeia etapas, não tasks.**
6. **Enunciado de cenário não vive no payload.**
