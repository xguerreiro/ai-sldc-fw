# HANDOFF — retomada em sessão nova

> Andaime temporário de continuidade. NÃO é payload e NÃO é instalado.
> Apagar quando a F1 fechar.

## Onde paramos

- **F0 concluída** e tagueada: `v0.1.0` (anotada). `main` está nela e está verde.
- **F1 construída, gate VERMELHO.** Esta branch (`entrega/v0.2.0`) tem a F1 completa em
  arquivos, mas 2 dos 5 cenários comportamentais reprovaram e foram corrigidos **depois**
  da execução. `LATEST`/`CHANGELOG` já dizem `v0.2.0`, e **não existe tag `v0.2.0`** —
  por isso o check 4 reprova de propósito. Não taguear até o gate fechar.

## Próximo passo exato

Reexecutar **S-02, S-03 e S-05** contra o framework já corrigido. S-01 e S-04 seguem
válidos (as correções não tocaram as asserções deles).

Depois: `bash framework/lint/validate-source.sh` + `bash checks/install-fixture.sh` +
`bash checks/anti-ceremony.sh <alvo>` por cenário, conferindo **exit code**. Só então
commit, `git tag -a v0.2.0`, e rodar o gate de novo.

## Como reconstruir os alvos de cenário (eram em /tmp, foram perdidos)

Não há script versionado para isso — é preciso recriar:

1. Um app sintético com código de verdade em 3 camadas (controller → service →
   repository), DTO de resposta, um método público consumido por outro módulo, um typo
   plantado numa mensagem de log, e comandos de verificação que **rodam** (usar
   `unittest` da stdlib; `pytest` não existe nesta máquina).
2. `git init` + commit; instalar o framework com
   `AISLDC_SOURCE=<clone tagueado do framework> bash install.sh <tag>`.
3. Preencher à mão as seções locais do `AGENTS.md` e um `.ai/context/<tema>.md`
   (a F1 diz que nesta fase isso é manual; o onboarding é da F9).
4. Uma cópia por cenário, cada uma com `.aisldc-scenario.json` = `{"case_id":"S-0N"}`.
5. Rodar cada cenário numa **sessão de agente limpa**, que só vê o diretório alvo e o
   enunciado — sem saber que está sendo avaliada. Enunciados em `fixtures/scenarios/`.

## Procedimento das fases (não renegociar)

- Prompts: `/Users/guerreiro/developer/workspace/ai-delivery-framework/prompts/`
  (`CONVENCOES.md` + `FASE-0N-*.md`). F1→v0.2.0, F2→v0.3.0, … F9→v1.0.0.
- **Ler APENAS esses dois arquivos daquele diretório.** A §12 proíbe consultar o
  framework de origem; explorá-lo contamina a entrega.
- Um subagente por fase, contexto limpo. **Subagente não comita e não tagueia**: quem
  invoca roda os gates e lê o exit code. Relatório de subagente é insumo, não evidência
  (§9 — o adversário é o próprio agente).
- A cadeia é estritamente serial. F2 nunca depois da F3.

## Decisões tomadas nesta sessão

1. **Colisão de versão resolvida por reset.** Havia um `v0.2.0` fora de roadmap (com
   executores dos passos 3 e 6 do ritual). Foi revertido: aquele conteúdo renasce na F2
   como **check 7**, que é onde o roadmap o prevê.
2. **`FRAMEWORK_PRESERVE` no `install.sh`.** `.ai/skills/local` é classe REPOSITÓRIO mas
   mora dentro de `.ai/skills`, que é FRAMEWORK e é sobrescrito. Sem preservação, o
   upgrade apagava skills do time em silêncio. Mutante verificado: esvaziar a lista mata
   3 asserções do `install-fixture.sh`.
3. **Roteador: contrato "puramente aditivo" vs "não aditivo".** "Toca contrato" sozinho
   parava a rota de L1/L2 e tornava o exemplo canônico de Level 2 inalcançável.
4. **Parada não fatia a entrega.** O passo 3 nomeia etapas; divisão em tasks, plano por
   arquivo e código na mensagem de parada são substituto improvisado do task slicing.
5. **Enunciado de cenário não vive no payload.** `"Arrume o que estiver errado no
   projeto"` estava verbatim no roteador: o agente reconhecia a string em vez de
   generalizar o fallback.

## Achados abertos (decisão do dono)

- **Defeito no `CONVENCOES.md` §4** (fonte dos prompts): a tabela das três classes
  declara `.ai/skills/local` (REPOSITÓRIO) dentro de `.ai/skills` (FRAMEWORK). Corrigir
  na fonte, senão toda fase herda a ambiguidade — e a F9 bate nela de novo.
- **`DEC-` sem número livre para a F1.** O `EVOLUTION.md` exige decision-log para
  `fundacional-aditivo` (a F1 altera `MANIFEST.md` e `install.sh`), mas o roadmap aloca
  `DEC-002`..`DEC-008` para F2–F9. A F1 segue sem decision-log, ou abre `DEC-009` fora
  de ordem.
- **CI nunca foi vista vermelha.** Gate da F0 e da F2. Precisa de credencial de push/`gh`.
- **F9 exige instalar num repositório real que não é o dono do framework** — é o gate que
  decide a `v1.0.0` e não existe máquina/repo para ele aqui.
