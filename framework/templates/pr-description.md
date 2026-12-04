# PR — <título>

> Perfil proporcional: em Level 1/2, as seções de requisitos e de garantias operacionais
> normalmente são deletadas. Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## O que muda (OBRIGATÓRIA)

<uma frase. Não é o changelog do diff.>

## Tasks incluídas (OBRIGATÓRIA)

- TASK-<NNN> — `<caminho do task card>`

## Requisitos atendidos (OPCIONAL — obrigatória em Level 3 ou acima)

- REQ-<NNN>

## O que este PR garante (OBRIGATÓRIA)

- <garantia verificável>

## O que este PR NÃO garante (OBRIGATÓRIA)

> Vazia é reprovação. Todo PR deixa algo de fora.

- <limite explícito>

## Breaking change (OBRIGATÓRIA)

> "nenhum" só vale com menção aos consumidores verificados.

- Classificação: <nenhum | sim>
- Consumidores verificados: <lista, ou referência à tabela do contract-check>

## Garantias operacionais (OPCIONAL — obrigatória se a mudança toca scheduler, fila, migração ou integração externa)

- Idempotência: <como está garantida>
- Reprocessamento: <o que acontece ao reexecutar>
- Rollback: <referência ao rollback-plan>

## Como verificar (OBRIGATÓRIA)

```bash
<comandos executáveis. Não "rodar os testes".>
```

## Checklist (OBRIGATÓRIA)

- [ ] diff dentro dos arquivos permitidos da task
- [ ] critérios de aceite cobertos por teste
- [ ] orçamento de diff respeitado ou excesso justificado
- [ ] contrato conferido contra o contract-check
- [ ] achados incidentais registrados, não corrigidos aqui
