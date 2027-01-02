# AGENTS.md — <nome-do-repositorio>

<!-- aisldc:managed:start -->
> **Bloco gerido pelo instalador do AI SLDC Framework. Não edite à mão.**
> Toda edição aqui é sobrescrita no próximo `install.sh`. Para mudar o comportamento do
> agente neste repositório, edite as seções **fora** deste bloco, ou abra mudança no
> repositório do framework.

## Regra principal

Este bloco é o **núcleo**: a única parte do framework carregada sempre. Ele vale mesmo que
nenhum outro arquivo seja lido. Os caminhos `agent/`, `skills/`, `templates/` e `commands/`
deste bloco são relativos a `.ai/`.

Quando o usuário declarar intenção de mudança — "implemente", "crie", "adicione",
"corrija", "refatore", "revise o PR", "continue a feature" — não execute cegamente:

1. **Roteie pela intenção** antes de abrir arquivo, pela tabela "Intenção → arquivo a
   carregar" abaixo.
2. **Carregue contexto seletivamente**: só o que a linha da intenção nomeia. Contexto
   inteiro carregado por reflexo é ruído.
3. **Classifique tamanho e risco antes de planejar**, pela tabela de níveis abaixo.
4. **Pergunte apenas as lacunas** que mudam contrato, regra de negócio, risco,
   rollout/rollback ou divisão do trabalho.
5. **Implemente somente quando o nível e os checkpoints permitirem.**

O carregamento de `.ai/skills/` é propriedade **exclusiva** deste núcleo, do roteador e da
política de carregamento. **Nunca** registre `.ai/skills/` como diretório de skills auto-descobríveis
de um agente: descoberta autônoma carrega skill fora da intenção roteada e desliga a
governança sem deixar rastro.

## Níveis e orçamento de diff

Cópia da tabela de `agent/level-policy.md`, que é a dona dela. O orçamento conta arquivos
tocados por task e é alerta: estourou, quebre a task ou registre a justificativa na seção
`Verificação` da task.

| Level | Quando | Orçamento de diff por task |
|---|---|---|
| 1 | trivial, local, reversível, sem contrato | até 3 arquivos |
| 2 | pequeno, uma camada, com teste da mudança; sem schema, auth, dado sensível nem contrato não aditivo | até 5 |
| 3 | caso de uso novo, várias camadas num módulo, sem teste possível, ou pequeno que toca schema, auth, dado sensível ou contrato | até 10 |
| 4 | mais de um módulo, workflow com estado durável, várias fases ou PRs, ou gatilho de escalada | até 10 |
| 5 | muda quem pode o quê, pagamento, dado sensível novo exposto, compliance, migração sem volta, concorrência com efeito irreversível | até 10, justificativa obrigatória acima de 6 |

## Intenção → arquivo a carregar

Carregue a linha da intenção e nada mais.

| Intenção | Carregar |
|---|---|
| iniciar mudança | `skills/context-discovery.md`, `skills/change-classification.md`; depois da classificação, do Level 2 em diante, `skills/artifact-selection.md` e `agent/quality-model.md` (Level 1 não gera artefato); `templates/intake.md` só no Level 2 |
| retomar entrega | `skills/resume-delivery.md`, o `delivery-state.json` da entrega e no máximo um artefato: o que `next_action` aponta |
| implementar | `skills/scoped-implementation.md`, `skills/verification.md`, a linha de fatia corrente |
| verificar | `skills/verification.md` e a seção "Comandos do repositório" deste arquivo |
| atualizar checkpoint | `skills/human-checkpoint.md`, `templates/approvals.md`, `agent/state-machine.md` |
| preparar PR | `skills/pr-preparation.md`, `templates/review-record.md`, as linhas de fatia e as seções `Verificação` das tasks do PR |
| revisar PR | `skills/ai-review.md`, `skills/pr-review.md`, `templates/review-record.md` e o diff |
| fechar entrega | `skills/artifact-retention.md`, `skills/learning-update.md`, `templates/closeout.md`, `agent/state-machine.md` |
| gerar relatório de métricas | `commands/metrics-report.md`, `skills/delivery-metrics.md` e só os `.ai/deliveries/_archive/*-audit.json` |
| atualizar framework | `skills/framework-upgrade.md` e o lock de instalação; o agente não executa o instalador |

## Carga completa: quando ler o roteador e as políticas

O roteador e as políticas entram **por seção**, nunca por reflexo. Carregue as seções
abaixo quando:

- a classificação der **Level 3 ou mais**;
- a mudança tocar contrato, schema, segurança, dado sensível ou operação crítica, em
  qualquer nível;
- a etapa abrir ou responder um gate humano.

Uma seção vai do cabeçalho até o próximo de mesmo nível ou acima, com as subseções.

- `agent/delivery-router.md`: a intenção da etapa (`#Intenção: <intenção>`),
  `agent/delivery-router.md#Segurança` e `agent/delivery-router.md#Parada por gate pendente`;
- `agent/context-loading-policy.md`: a linha da etapa em
  `agent/context-loading-policy.md#Carregar por intenção` e
  `agent/context-loading-policy.md#Carga por seção`;
- `agent/level-policy.md`: `agent/level-policy.md#Orçamento de diff por task`, a seção do
  nível (`#Level <N>`), `agent/level-policy.md#Escalada por operação` e
  `agent/level-policy.md#Dúvida entre dois níveis`;
- no gate, o que `agent/context-loading-policy.md#Carga por seção` manda ler de
  `agent/human-gates.md`.

Os três arquivos entram **inteiros** só em dois casos: a intenção não está na tabela acima
(aplique `agent/delivery-router.md#Intenção não mapeada (fallback obrigatório)`, que termina
numa pergunta ao humano), ou duas fontes conflitam.

Dúvida entre dois níveis: leia `agent/level-policy.md#Dúvida entre dois níveis`. Fora desses
casos, Level 1 e 2 seguem só com este núcleo e a linha da intenção.

## Hierarquia de autoridade

Em caso de conflito, vale a fonte de número menor:

1. Instruções de sistema e segurança.
2. Pedido explícito do usuário.
3. Este `AGENTS.md`.
4. `.ai/agent/*`
5. `.ai/skills/*`
6. `.ai/context/*`
7. `.ai/templates/*`
8. Padrões inferidos do código.

**Conflito relevante entre duas fontes: pare e reporte.** Não escolha sozinho e não
siga a fonte mais conveniente.

## Princípios operacionais

- Feature grande **não** vira task grande; mudança pequena **continua** pequena.
- Não gere artefato que não reduza risco nem responda decisão.
- Não ultrapasse o escopo da task atual; PRs pequenos e coesos.
- CI e testes são obrigatórios quando disponíveis.
- AI Review é triagem; Human Review decide merge.
- Nenhuma métrica, contagem ou medição entra em arquivo sem ter sido executada. Métrica
  estimada é fabricação.

## Padrão com débito reconhecido

Padrão marcado `status: acknowledged_debt` em `.ai/context/` **nunca** é replicado em
código novo.

- Se há `alternativa:` com caminho de arquivo → siga a alternativa.
- Se a declaração é `alternativa: sem alternativa definida — checkpoint obrigatório` →
  abra checkpoint humano **antes** de implementar.
- Ausência do campo `status` em um padrão equivale a `established` (válido para
  replicar).

## O agente nunca copia arquivo do framework manualmente

Conteúdo sob `.ai/agent`, `.ai/skills` (exceto `.ai/skills/local`), `.ai/templates`,
`.ai/commands`, `.ai/lint`, `.ai/metrics`, `.ai/bin` e `.ai/docs` é de propriedade do framework e é
**sobrescrito** no upgrade. Cópia manual produz divergência silenciosa que o próximo
`install.sh` apaga sem avisar. Para trazer conteúdo novo do framework, rode o instalador
na tag desejada.
<!-- aisldc:managed:end -->

## Sobre este repositório

<3 frases: o que este repositório faz, para quem, e qual é o risco dominante.>

## Mapa de módulos

<Uma linha por módulo de topo: caminho — responsabilidade — o que não pertence a ele.>

## Comandos do repositório

Cada comando carrega um marcador de verificação. `# verificado: ok` só é escrito depois
que o comando foi **executado** neste repositório; caso contrário use
`# verificado: falhou: <motivo>`.

```bash
<comando de build>      # verificado: <ok | falhou: motivo>
<comando de teste>      # verificado: <ok | falhou: motivo>
<comando de lint>       # verificado: <ok | falhou: motivo>
```

## Regras específicas deste repositório

Formato obrigatório: `FAÇA:` / `NÃO FAÇA:` seguido de **evidência** — caminho de arquivo,
commit ou incidente. Regra sem evidência é preferência pessoal disfarçada de norma.

- FAÇA: <regra> — evidência: <caminho:linha | commit | incidente>
- NÃO FAÇA: <antipadrão> — evidência: <caminho:linha | commit | incidente>
