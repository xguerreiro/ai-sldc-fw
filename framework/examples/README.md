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

O fragmento **não** é um repositório filho completo: ele não tem os diretórios de classe
FRAMEWORK (`.ai/agent`, `.ai/lint`, `.ai/skills`, `.ai/templates`, `.ai/commands`), nem
`.ai/framework.lock`. Duplicar payload aqui criaria uma segunda cópia de arquivo
`fundacional` — exatamente o drift que o `MANIFEST.md` proíbe. Quem verifica o layout
instalado é `framework/lint/validate.sh`, contra uma instalação de verdade.
