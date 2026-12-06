# examples — exemplares conformes

Este diretório **não é instalado** nos repositórios filhos (ver `MANIFEST.md`, seção
"Exclusões dentro do payload"). Ele existe por causa da regra de ouro do framework:
toda trava só está completa com **executor real**, **caso falsificante** e **exemplar
conforme** — e o exemplar é a terceira peça.

## `exemplar-conforme/`

Fragmento de repositório filho que **passa** o motor de lint sem nenhum achado:

```bash
python3 framework/lint/check-artifacts.py --root framework/examples/exemplar-conforme --severity erro
```

A partir da `v0.4.0` o fragmento também carrega o **estado da entrega**
(`.ai/deliveries/FEATURE-001/delivery-state.json`), e ele passa limpo nos **dois**
verificadores do estado:

```bash
bash framework/metrics/verify.sh --root framework/examples/exemplar-conforme
```

O estado é **opcional** em Level 2 (ver `framework/agent/level-policy.md`); ele está aqui
porque é a terceira peça da regra de ouro das dez regras `state-*` — o artefato legítimo
que se mostra a um agente antes de ele preencher o seu. Template vazio ensina a forma;
exemplar conforme ensina o preenchimento.

Zero achados é exigência verificada pelo check 6 de `framework/lint/validate-source.sh`.
Serve a dois propósitos:

1. **Few-shot.** É o artefato legítimo que se mostra a um agente antes de ele preencher
   o seu. Ensinar por template vazio ensina a forma; ensinar por exemplar conforme ensina
   o preenchimento.
2. **Prova de ausência de falso-positivo em alvo real.** A suíte adversarial monta
   artefatos em diretório temporário; este fragmento é um artefato que fica em disco,
   versionado, e que qualquer regra nova tem de continuar deixando passar. Regra que
   começa a reprovar o exemplar reprova o check 6 no mesmo commit.

## `exemplar-l4-completo/`

Uma entrega Level 4 **inteira**, de `NEW` a `DONE`, com os 21 artefatos que os guards ativos
exigem — incluindo o fechamento: `closeout.md`, `learning-update.md` e o registro de
auditoria em `.ai/deliveries/_archive/`. A narrativa está no `README.md` dele.

Ele nasceu na `v0.9.0` e **substituiu o esqueleto ambulante**, `fixtures/walking-skeleton/`,
que foi deletado. O esqueleto existia porque a decomposição do roteiro era horizontal no
eixo do ciclo de entrega: nenhuma entrega alcançaria `DONE` antes desta versão, e a
composição da máquina de estados só seria exercitada no fim. Ele atravessava a cadeia com
**stand-ins** — artefatos com o prefixo literal `stub-`, sem trava — nos estágios que ainda
não existiam.

O fechamento era o último estágio. Com ele, o esqueleto cumpriu a função e **tinha de
morrer**: esqueleto que sobrevive ao exemplar real vira **segunda fonte de verdade** sobre o
mesmo contrato, e duas fontes driftam. `checks/walking-skeleton.sh` continua existindo e
passou a apontar para este exemplar — a pergunta dele é a **composição**, que o lint não
responde.

## Quem verifica o quê

| Executor | Pergunta |
|---|---|
| check 6 de `framework/lint/validate-source.sh` | a suíte adversarial do motor passa, e o `exemplar-conforme` passa limpo? |
| `framework/lint/check-examples.sh` | **todo** exemplar é conforme em severidade `erro`? Todo template de artefato de guard tem exemplar? As regras de contexto valem? As camadas 2b e 3 do `verify.sh` mordem? |
| `checks/walking-skeleton.sh` | a máquina de estados se sustenta ao longo da cadeia do `exemplar-l4-completo`? |

Os três estão na CI. O motivo de `check-examples.sh` ter entrado: **exemplar não-conforme
ensina o erro por few-shot**, e o exemplar é a única das três peças da regra de ouro que
apodrece em silêncio — porque ninguém a executa.

`framework/lint/check-examples.sh` **não é instalado no filho** (ver `MANIFEST.md`,
"Exclusões dentro do payload"): no repositório filho ele leria `framework/examples/`, que
não existe lá, e executor que abre caminho inexistente devolve "nada encontrado" em vez de
falhar.

O fragmento **não** é um repositório filho completo: ele não tem os diretórios de classe
FRAMEWORK (`.ai/agent`, `.ai/lint`, `.ai/skills`, `.ai/templates`, `.ai/commands`), nem
`.ai/framework.lock`. Duplicar payload aqui criaria uma segunda cópia de arquivo
`fundacional` — exatamente o drift que o `MANIFEST.md` proíbe. Quem verifica o layout
instalado é `framework/lint/validate.sh`, contra uma instalação de verdade.
