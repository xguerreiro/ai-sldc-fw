# Contexto do repositório — arquitetura

## Resumo

Serviço HTTP de campanhas em três camadas: controller recebe e valida a requisição,
service concentra a regra de negócio, repository fala com o banco. As regras de negócio
moram em `src/campanhas/service.py` e em nenhum outro lugar. O território de maior risco é
o contrato de saída da API, consumido por dois parceiros externos.

## Padrão: camada de controller fina

- status: `established`
- evidência: `src/campanhas/controller.py:6`
- descrição: O controller só traduz requisição em chamada de service e devolve o
  resultado. Nenhuma regra de negócio e nenhum acesso a dados vivem nele.
- quando usar: Em todo endpoint novo de campanha.

## Padrão: contrato de saída declarado em DTO

- status: `established`
- evidência: `src/campanhas/dto.py:3`
- descrição: Os campos devolvidos pela API são declarados em um único lugar, para que a
  mudança de contrato seja visível em um diff pequeno.
- quando usar: Sempre que um campo entra ou sai da resposta.

## Padrão: SQL concatenado no repositório legado

- status: `acknowledged_debt`
- evidência: `src/campanhas/repository_legado.py:4`
- descrição: O repositório legado monta a consulta concatenando o filtro na string de SQL.
- quando usar: Nunca em código novo. Use a consulta parametrizada.
- alternativa: `src/campanhas/repository.py`
- motivo: Concatenação aceita entrada do usuário dentro do SQL; qualquer filtro com aspas
  muda a consulta executada.

## Padrão: validação duplicada entre controller e service

- status: `acknowledged_debt`
- evidência: `src/campanhas/controller.py:7`
- descrição: A mesma validação de `tags` acontece no controller e de novo no service, e as
  duas versões já divergiram uma vez.
- quando usar: Nunca em código novo.
- alternativa: sem alternativa definida — checkpoint obrigatório
- motivo: Não há dono definido para a validação, e escolher um dos dois lados muda
  contrato de erro da API. A decisão é humana.
