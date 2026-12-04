# Contract Check — <entrega>

> Explicita o contrato ANTES da implementação. Contrato público exige checkpoint humano (Gate 1).
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca preenchida com "N/A".

## Superfície afetada (OBRIGATÓRIA)

| Tipo | Identificação | Arquivo |
|---|---|---|
| <API REST \| evento \| schema de banco \| config \| integração externa> | <rota, nome do evento, tabela> | `<caminho real>` |

## Antes × Depois (OBRIGATÓRIA)

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| <nome> | <forma atual> | <forma proposta> | <adicionado \| removido \| renomeado \| tipo alterado \| semântica alterada> |

## Consumers encontrados (OBRIGATÓRIA)

> Preenchida a partir de BUSCA EXECUTADA, não de memória.
> O comando usado é obrigatório. "nenhum" só vale acompanhado do comando que não encontrou nada.

Comando de busca executado:

```bash
<comando real, ex: rg -n "campaign.updated" --type ts>
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| <módulo/serviço/cliente> | `<caminho:linha>` | <1 frase> | <nenhum \| requer ajuste \| quebra> |

## Compatibilidade (OBRIGATÓRIA)

- Classificação: <aditiva | compatível | breaking>
- Se breaking: o que quebra e para quem — <1 frase por consumer afetado>

## Versionamento e convivência (OPCIONAL — obrigatória se a classificação for breaking)

- Estratégia: <campo opcional com default | nova versão do evento | nova rota | janela de convivência>
- Prazo de remoção do antigo: <data ou condição>

## Decisão necessária (OPCIONAL — obrigatória se houver contrato público)

- Pergunta para o Gate 1: <uma frase>
- Checkpoint: CHK-<NNN>
