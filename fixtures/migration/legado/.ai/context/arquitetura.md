# Contexto do repositório — arquitetura

## Resumo

Serviço HTTP de campanhas em três camadas — controller, service, repository — mais um
**scheduler** que roda fora de requisição e dispara as campanhas agendadas. A regra de
negócio mora em `src/campanhas/service.py` e em nenhum outro lugar. O território de maior
risco é o disparo: ele é assíncrono, tem retentativa, e duplicidade é visível para o
cliente final.

## Padrão: claim por chave de idempotência antes do efeito

- status: `established`
- evidência: `src/campanhas/scheduler.py:12`
- descrição: Todo efeito externo repetível registra o claim ANTES de acontecer, com uma
  chave derivada de (entidade, janela). A retentativa encontra o claim e desiste.
- quando usar: Em todo job, consumidor de fila ou scheduler novo.

## Padrão: autorização decidida em um lugar só

- status: `established`
- evidência: `src/campanhas/service.py:11`
- descrição: A decisão de quem pode executar mora no service, numa função própria, e o
  controller apenas a chama. Duas decisões de autorização divergem na primeira mudança.
- quando usar: Em todo caminho que um papel pode ou não executar.

## Padrão: SQL concatenado no repositório legado

- status: `acknowledged_debt`
- evidência: `src/campanhas/repository_legado.py:5`
- descrição: O repositório legado monta a consulta concatenando o filtro na string de SQL.
- quando usar: Nunca em código novo. Use a consulta parametrizada.
- alternativa: `src/campanhas/repository.py`
- motivo: Concatenação aceita entrada do usuário dentro do SQL; qualquer filtro com aspas
  muda a consulta executada.
