# PR — esqueleto ambulante: a cadeia NEW → DONE com o estágio de PR real

## O que muda (OBRIGATÓRIA)

A travessia do esqueleto passa a atravessar o estágio de PR com artefatos reais em vez de
um stand-in.

## Tasks incluídas (OBRIGATÓRIA)

- TASK-001 — `task-card-TASK-001.md`

## Requisitos atendidos (OPCIONAL — obrigatória em Level 3 ou acima)

- REQ-001
- REQ-002

## O que este PR garante (OBRIGATÓRIA)

- a cadeia de `transitions` visita os quatro estados do estágio de PR com os guards `[ativo]`
- o PR-001 tem descrição, revisão de diff e triagem em disco, cada uma do seu template

## O que este PR NÃO garante (OBRIGATÓRIA)

- não fecha o estágio de **fechamento**: `stub-closeout.md` segue fingido, e a F8 o fecha
- não exercita o modo `independent` de AI Review: esta entrega é Level 3, onde o modo é
  opcional — declarar `independent` aqui exigiria inventar a âncora que o nível não pede

## Breaking change (OBRIGATÓRIA)

- Classificação: nenhum
- Consumidores verificados: nenhum consumidor externo — este diretório é fixture
  descartável, não é payload e não é instalado em repositório filho, conforme a tabela de
  `contract-check.md`

## Como verificar (OBRIGATÓRIA)

```bash
bash checks/walking-skeleton.sh --check
```

## Checklist (OBRIGATÓRIA)

- [x] diff dentro dos arquivos permitidos da task
- [x] critérios de aceite cobertos por teste
- [x] orçamento de diff respeitado ou excesso justificado
- [x] contrato conferido contra o contract-check
- [x] achados incidentais registrados, não corrigidos aqui
