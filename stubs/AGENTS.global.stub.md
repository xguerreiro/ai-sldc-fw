# AGENTS.md — <nome-do-repositorio>

<!-- aisldc:managed:start -->
> **Bloco gerido pelo instalador do AI SLDC Framework (modo GLOBAL). Não edite à mão.**
> Toda edição aqui é sobrescrita no próximo `install-global.sh`. Para mudar o
> comportamento do agente neste repositório, edite as seções **fora** deste bloco, ou abra
> mudança no repositório do framework.
>
> **Modo global:** o payload do framework **não** vive dentro deste repositório. Ele mora em
> `<aisldc-global-root>`, travado na tag instalada. O que é deste repositório são
> `.ai/context/`, `.ai/deliveries/` e `.ai/skills/local/` — e só isso.
>
> **LIMITE DECLARADO — o caminho acima é ABSOLUTO e específico desta máquina.** Este arquivo
> é versionado com o repositório, então em outra máquina (outro usuário, outro `$HOME`) ele
> aponta para um caminho que não existe. A correção é rodar `init-project.sh` ali: ele
> reescreve **só** este bloco, e o resto do arquivo fica intacto. O caminho é absoluto, e
> não `~/…`, porque nem toda ferramenta que lê este arquivo expande o til — um caminho que
> não resolve em silêncio é pior que um caminho que resolve só numa máquina.

## Regra principal

Quando o usuário declarar intenção de mudança — "implemente", "crie", "adicione",
"corrija", "refatore", "revise o PR", "continue a feature" — não execute cegamente:

1. **Roteie pela intenção** antes de abrir arquivo:
   `<aisldc-global-root>/agent/delivery-router.md`.
2. **Carregue contexto seletivamente**:
   `<aisldc-global-root>/agent/context-loading-policy.md`. Contexto inteiro carregado por
   reflexo é ruído.
3. **Classifique tamanho e risco antes de planejar**:
   `<aisldc-global-root>/agent/level-policy.md` é a fonte única dos níveis e do orçamento
   de diff.
4. **Pergunte apenas as lacunas** que mudam contrato, regra de negócio, risco,
   rollout/rollback ou divisão do trabalho.
5. **Implemente somente quando o nível e os checkpoints permitirem.**

O carregamento de `<aisldc-global-root>/skills/` e de `.ai/skills/local/` é propriedade
**exclusiva** do roteador e da política de carregamento. **Nunca** registre nenhum dos dois
como diretório de skills auto-descobríveis de um agente: descoberta autônoma carrega skill
fora da intenção roteada e desliga a governança sem deixar rastro.

## Hierarquia de autoridade

Em caso de conflito, vale a fonte de número menor:

1. Instruções de sistema e segurança.
2. Pedido explícito do usuário.
3. Este `AGENTS.md`.
4. `<aisldc-global-root>/agent/*`
5. `<aisldc-global-root>/skills/*`
6. `.ai/skills/local/*`
7. `.ai/context/*`
8. `<aisldc-global-root>/templates/*`
9. Padrões inferidos do código.

**Conflito relevante entre duas fontes: pare e reporte.** Não escolha sozinho e não
siga a fonte mais conveniente. Skill local que contradiz regra do framework é conflito,
não precedência.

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

O payload sob `<aisldc-global-root>` é de propriedade do framework e é **substituído** no
upgrade. Cópia manual para dentro deste repositório produz divergência silenciosa, e cria
uma segunda cópia do framework numa versão diferente — a partir daí qual delas o agente lê
depende da ordem de leitura. Para trazer conteúdo novo, rode `install-global.sh` na tag
desejada.

**Os dois modos de instalação não convivem.** Este repositório está no modo global; a
existência de `.ai/agent/` ou de `.ai/framework.lock` aqui é sinal de instalação por-repo
sobreposta, e é motivo de parar e reportar.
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
