# Spec — <título da entrega>

> Teto: 40 linhas para Level 3. Spec que não cabe em 40 linhas é sinal de Level 4.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca preenchida com "N/A".

## Objetivo (OBRIGATÓRIA)

<o quê e por quê, em até 3 frases. Nunca o como.>

## Requisitos funcionais (OBRIGATÓRIA)

> Formato EARS. Um requisito por linha. ID único por entrega, nunca reutilizado.
> Ubíquo:    O sistema DEVE <comportamento>
> Evento:    QUANDO <gatilho>, o sistema DEVE <comportamento>
> Estado:    ENQUANTO <estado>, o sistema DEVE <comportamento>
> Condição:  SE <condição>, ENTÃO o sistema DEVE <comportamento>
> Indesejado: SE <falha>, ENTÃO o sistema DEVE <mitigação>

- REQ-001: <requisito em EARS>
- REQ-002: <requisito em EARS>

## Requisitos não funcionais (OPCIONAL — obrigatória se houver requisito de desempenho, volume, prazo, segurança ou disponibilidade)

- REQ-101: <requisito em EARS>

## Critérios de aceite (OBRIGATÓRIA)

> Um bloco por requisito. Testável: quem lê sabe qual teste escrever.

### REQ-001
- Dado <contexto>
- Quando <ação>
- Então <resultado observável>

## Premissas (OBRIGATÓRIA)

> O que foi assumido sem confirmação, porque não mudava contrato, regra, risco, rollout nem divisão.
> "nenhuma" é resposta válida.

- <premissa> — se falsa, impacto: <1 linha>

## Fora de escopo (OBRIGATÓRIA)

> Não vazio. Toda entrega deixa algo de fora.

- <item>

## Rastreabilidade (OBRIGATÓRIA)

> Sem REQ órfão (requisito sem task) e sem task fantasma (task sem requisito).

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | <referência ao critério> |
