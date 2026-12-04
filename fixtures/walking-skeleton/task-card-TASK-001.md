# TASK-001 — atravessar a cadeia com um estágio de implementação real

## Objetivo (OBRIGATÓRIA)

Atravessar a cadeia inteira com um estágio de implementação que não é fingido.

## Arquivos permitidos (OBRIGATÓRIA)

- `fixtures/walking-skeleton/delivery-state.json`
- `fixtures/walking-skeleton/implementation-report-TASK-001.md`
- `fixtures/walking-skeleton/human-checkpoint-CHK-002.md`
- `fixtures/walking-skeleton/pr-description-PR-001.md`
- `fixtures/walking-skeleton/pr-review-PR-001.md`
- `fixtures/walking-skeleton/ai-review-PR-001.md`

## Fora de escopo (OBRIGATÓRIA)

- os ramos de bloqueio, justificados como não exercitados no README deste diretório
- o estágio de fechamento, que segue fingido em `stub-closeout.md`

## Critérios de aceite (OBRIGATÓRIA)

- último to igual ao status — observável por: `bash framework/metrics/verify.sh --root .`
- status inalterado com motivo registrado — observável por: `bash checks/walking-skeleton.sh`

## Comando de verificação (OBRIGATÓRIA)

```bash
bash checks/walking-skeleton.sh --check
```

## Orçamento de diff esperado (OBRIGATÓRIA)

- nível da mudança: `3`
- arquivos previstos: `8`
- orçamento do nível: conforme `.ai/agent/level-policy.md` (fonte única — este card não
  repete os números da tabela)

## Definition of Ready (OBRIGATÓRIA)

- [x] objetivo cabe em uma frase
- [x] lista de arquivos permitidos é fechada e cada caminho existe ou será criado por esta task
- [x] fora de escopo não está vazio
- [x] todo critério de aceite tem forma observável declarada
- [x] o comando de verificação foi executado na árvore limpa e o baseline está registrado
- [x] nenhuma pergunta aberta que mude contrato, regra de negócio, risco, rollout/rollback ou divisão
- [x] checkpoints obrigatórios aprovados

## Baseline da verificação (OBRIGATÓRIA)

- exit code na árvore limpa: `0`
- falhas já existentes: `nenhuma`
