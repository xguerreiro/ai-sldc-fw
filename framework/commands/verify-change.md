# verify-change — verificar

> Documentação de superfície para o humano. A lógica está em
> `.ai/skills/verification.md`; este arquivo não decide nada.

## Quando usar

Quando você quer saber se está passando — antes de começar (para capturar o baseline),
depois de implementar, ou em qualquer momento solto.

## Exemplo de uso em linguagem natural

```text
Rode os testes.
```

```text
Verifique. E me diga o que já estava falhando antes.
```

O atalho `verifique` existe e é equivalente.

## Comportamento esperado

- Executa a **verificação declarada** do repositório — o comando da seção "Comandos do
  repositório" do `AGENTS.md`, ou o comando da task. Não inventa comando na hora.
- Na árvore limpa, isto é o **passo 0**: registra a lista de testes que **já** falham, nome
  por nome, com o exit code.
- Depois de uma alteração, roda o **mesmo** comando e compara as duas listas, teste por
  teste:
  - falha no baseline e ainda falhando → **pré-existente**;
  - falha ausente do baseline → **falha da mudança**, sempre;
  - falha do baseline que parou de falhar → **correção colateral**, registrada.
- **Não chama falha de pré-existente sem baseline capturado antes.** "Já estava falhando"
  sem baseline é autoavaliação, e aqui não passa.
- Reporta pelo **exit code**. Saída que "parece ok" com exit code diferente de zero é
  vermelho.
- **Não conserta** o teste que falhou: reporta, e a correção é outra passada pelo roteador.
