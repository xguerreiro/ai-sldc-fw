# Intake — scheduler de disparo de campanhas

## Nível e risco

- nível: 4
- risco: high
- orçamento de diff aplicável: até 10 arquivos por task

## Critérios decisivos

- escopo: módulo novo de scheduler, mais o claim de idempotência no repositório existente
- camadas atravessadas: scheduler, service e persistência
- contrato: nenhuma borda pública muda; a tabela `disparo_claim` é nova e interna
- schema: tabela nova, com restrição de unicidade na chave do claim
- segurança / dado sensível: o disparo manual decide autorização no service, e o endereço
  de destino é mascarado em log
- migração: a migração que cria `disparo_claim` roda antes do deploy
- assincronia: ciclo de 60 segundos, com retentativa — é o gatilho que trouxe o Level 4
- incerteza: o comportamento do provedor sob retentativa não é documentado, e por isso a
  idempotência é resolvida deste lado

## Gatilhos de escalada avaliados

| Gatilho | Avaliação |
|---|---|
| scheduler novo | presente |
| claim / lock / idempotência | presente |
| evento assíncrono | ausente |
| risco de duplicidade | presente |
| entidade presa em estado intermediário | presente |
| migração sensível | ausente |
| necessidade de rollback operacional | presente |

## O que faria o nível subir

- o disparo passar a tocar dado de pagamento ou credencial de cliente
- a entrega precisar de migração com reescrita de linha já existente em produção

## Estrutura e áreas afetadas

| Caminho | Responsabilidade | O que muda |
|---|---|---|
| `src/campanhas/scheduler.py` | ciclo de disparo | módulo novo: lê vencidas, grava claim, dispara |
| `src/campanhas/repository.py` | persistência de campanha | passa a registrar e consultar o claim |
| `src/campanhas/service.py` | regra de disparo e autorização | passa a ser chamado pelo ciclo |
| `tests/test_scheduler.py` | suíte do ciclo | arquivo novo: ciclo e deduplicação |

## Padrões aplicáveis com evidência

| Padrão | Evidência | Status | Alternativa (se débito) |
|---|---|---|---|
| claim por chave de idempotência antes do efeito | `.ai/context/arquitetura.md:12` | established | — |
| autorização decidida em um lugar só | `.ai/context/arquitetura.md:24` | established | — |
| filtro concatenado na string de SQL | `src/campanhas/repository_legado.py:7` | acknowledged_debt | `src/campanhas/repository.py` |

## Comandos de build, teste e lint — executados

| Comando | Exit code | Observação |
|---|---|---|
| `python3 -m pytest tests -q` | 0 | 1 teste passou na árvore limpa, antes da primeira task |

## Riscos

- disparo duplicado chega ao cliente final e não se desfaz — evidência: `src/campanhas/service.py:19`
- perda de disparo numa janela, por falha entre claim e efeito — evidência: a execução do
  ciclo em homologação, registrada na validação do rollback em `safety.md`

## Desconhecidos

- o provedor de envio não documenta idempotência por chave de cliente — procurado na
  biblioteca do provedor em `src/campanhas/service.py` e na documentação pública dele

## Premissas

- a tabela de claim aceita escrita concorrente com restrição de unicidade na chave — se
  falsa, impacto: dois workers registram o mesmo claim e o disparo duplica

## Artefatos não gerados

| Seção ou artefato | Motivo da omissão (uma linha) |
|---|---|
| Versionamento e convivência (em `planning.md`) | a classificação de compatibilidade é `aditiva`: nada do que já era devolvido muda |
| Dependência externa (em `planning.md`) | a entrega tem um PR só, e a migração é pré-requisito de deploy, não de outro PR |

## Consumidores externos

- `src/campanhas/` — a busca `rg -n "disparar|disparo_claim" --type py` não encontrou
  chamador fora do próprio pacote — evidência: `src/campanhas/service.py:19`
- o painel interno não chama o scheduler e nenhuma rota muda nesta entrega: ausência de
  chamador local **não** é prova de ausência de consumidor, e é por isso que a linha acima
  nomeia a busca executada

## Decisões arquiteturais relacionadas

- `DEC-001` — a autorização do disparo é decidida no service, e esta entrega a respeita no
  caminho manual — `docs/decisions/DEC-001-autorizacao-decidida-no-service.md`
