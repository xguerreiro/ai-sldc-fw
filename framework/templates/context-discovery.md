# Context discovery — <objeto da mudança>

> **Como usar este template.** Toda seção está marcada `(OBRIGATÓRIA)` ou
> `(OPCIONAL — <condição que a torna obrigatória>)`. **Seção opcional não aplicável é
> deletada**, nunca preenchida com `N/A`.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido:** ela instrui quem preenche, não quem lê o resultado.
>
> **Regra absoluta deste artefato:** toda afirmação sobre o repositório cita **caminho de
> arquivo real**. Afirmação sem citação é proibida — sem ela o discovery descreve um
> repositório plausível em vez deste.
>
> Em Level 1 e 2 o discovery é leve e vive na conversa: este arquivo **não** é criado.

## Estrutura relevante (OBRIGATÓRIA)

Só o que a mudança toca. Um item por caminho.

- `<caminho/do/arquivo.ext>` — <responsabilidade, em uma frase>
- `<caminho/do/diretorio/>` — <responsabilidade, em uma frase>

## Padrões aplicáveis com evidência (OBRIGATÓRIA)

Cada padrão com `caminho:linha`. Padrão marcado `acknowledged_debt` em `.ai/context/`
**nunca** é replicado em código novo: registre a alternativa a seguir.

| Padrão | Evidência | Status | Alternativa (se débito) |
|---|---|---|---|
| <nome> | `<caminho:linha>` | `<established \| acknowledged_debt>` | `<caminho ou —>` |

## Comandos de build, teste e lint — executados (OBRIGATÓRIA)

Comando que não rodou neste repositório **não** entra aqui. Citação não é execução.

| Comando | Exit code | Observação |
|---|---|---|
| `<comando>` | `<0 \| n>` | <uma frase: o que a execução mostrou> |

## Áreas afetadas (OBRIGATÓRIA)

- `<caminho>` — <o que muda ali>

## Riscos (OBRIGATÓRIA)

- <risco> — evidência: `<caminho ou execução>`

## Desconhecidos (OBRIGATÓRIA)

O desconhecido é entregável. `nenhum` é resposta válida — e é uma afirmação forte, que só
cabe depois de procurar.

- <o que não foi possível determinar> — <o que foi procurado, e onde>

## Consumidores externos (OPCIONAL — obrigatória quando alguma borda pública aparece entre as áreas afetadas)

- `<caminho ou sistema consumidor>` — <como consome> — evidência: `<caminho:linha>`
- se nenhum chamador foi encontrado no repositório, **diga isso** e diga onde procurou:
  ausência de chamador local **não** é prova de ausência de consumidor.

## Decisões arquiteturais relacionadas (OPCIONAL — obrigatória quando a mudança depende de, ou contradiz, uma decisão registrada)

- `<DEC-NNN>` — <relação em uma frase> — `<caminho/do/arquivo.md>`

## Resíduos encontrados (OPCIONAL — obrigatória quando algo proibido foi encontrado, por exemplo um arquivo *.summary.md em .ai/context/)

- `<caminho>` — <por que é resíduo> — <reportado a quem>
