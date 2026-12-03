# AGENTS.md — <nome-do-repositorio>

<!-- aisldc:managed:start -->
> **Bloco gerido pelo instalador do AI SLDC Framework. Não edite à mão.**
> Toda edição aqui é sobrescrita no próximo `install.sh`. Para mudar o comportamento do
> agente neste repositório, edite as seções **fora** deste bloco, ou abra mudança no
> repositório do framework.

## Regra principal

Quando o usuário declarar intenção de mudança — "implemente", "crie", "adicione",
"corrija", "refatore", "revise o PR", "continue a feature" — não execute cegamente:

1. **Roteie pela intenção** antes de abrir arquivo: `.ai/agent/delivery-router.md`.
2. **Carregue contexto seletivamente**: `.ai/agent/context-loading-policy.md`. Contexto
   inteiro carregado por reflexo é ruído.
3. **Classifique tamanho e risco antes de planejar**: `.ai/agent/level-policy.md` é a
   fonte única dos níveis e do orçamento de diff.
4. **Pergunte apenas as lacunas** que mudam contrato, regra de negócio, risco,
   rollout/rollback ou divisão do trabalho.
5. **Implemente somente quando o nível e os checkpoints permitirem.**

Classificação **Level 3 ou mais**, ou presença de contrato, schema, segurança, dado
sensível ou operação crítica: o agente **não planeja e não implementa**. Reporta o que
encontrou, qual seria o caminho — que ainda não existe no framework instalado — e o que
ficaria descoberto. Ver `.ai/agent/delivery-router.md`, seção "Nível acima do instalado".

O carregamento de `.ai/skills/` é propriedade **exclusiva** do roteador e da política de
carregamento. **Nunca** registre `.ai/skills/` como diretório de skills auto-descobríveis
de um agente: descoberta autônoma carrega skill fora da intenção roteada e desliga a
governança sem deixar rastro.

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
`.ai/commands`, `.ai/lint`, `.ai/metrics` e `.ai/docs` é de propriedade do framework e é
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
