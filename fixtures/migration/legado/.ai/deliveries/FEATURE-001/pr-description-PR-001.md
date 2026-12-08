# PR — ciclo de disparo de campanhas com claim de idempotência

## O que muda

O disparo das campanhas agendadas passa a acontecer num ciclo de 60 segundos, com claim de
idempotência gravado antes do efeito. Entra atrás da flag `scheduler_campanhas`, desligada.

## Tasks incluídas

- TASK-001 — `.ai/deliveries/FEATURE-001/task-card-TASK-001.md`

## Requisitos atendidos

- REQ-001
- REQ-002
- REQ-003
- REQ-101

## O que este PR garante

- o disparo acontece uma vez por janela de minuto, com o claim gravado antes do efeito
- o pedido manual de disparo é recusado para quem não é operador

## O que este PR NÃO garante

- não garante que nenhuma janela seja perdida: um ciclo interrompido entre o claim e o
  efeito perde aquele disparo, e a escolha está declarada no design
- não reagenda campanha cujo disparo falhou no provedor

## Breaking change

- Classificação: nenhum
- Consumidores verificados: nenhum consumidor externo, pela tabela de `contract-check.md`

## Como verificar

```bash
python3 -m pytest tests -q
```

## Checklist

- [x] diff dentro dos arquivos permitidos da task
- [x] critérios de aceite cobertos por teste
- [x] orçamento de diff respeitado ou excesso justificado
- [x] contrato conferido contra o contract-check
- [x] achados incidentais registrados, não corrigidos aqui
