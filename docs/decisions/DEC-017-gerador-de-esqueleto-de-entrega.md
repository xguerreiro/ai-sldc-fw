# DEC-017 — o esqueleto da entrega é gerado, e o modelo só preenche

- **Status:** `aceita`
- **Data:** 2027-01-02
- **Versão que a implementaria:** `v3.3.0`
- **Nível de mudança:** payload novo (`framework/bin/`), duas skills, instalador e checks

## Contexto

O harness isolado com Haiku nos cenários H-47 a H-49 (`DEC-013`, S5) mostrou que o modelo
pequeno quase nunca entrega planejamento L3/L4 conforme ao lint, por duas causas:

1. **Recusa de gravar.** Com a raiz contendo só o template e "sem humano disponível", o
   agente responde o plano na conversa e não grava nada.
2. **Erros mecânicos de forma**, quando grava: `level` como string, `transitions` vazio ou
   com timestamp repetido, seções obrigatórias ausentes, a linha `Classificação` do contrato
   faltando, requisito fora de EARS, crases em arquivo permitido, tasks paralelas com o
   mesmo arquivo.

A causa 2 não é julgamento: é transcrição de forma. O framework decidiu tirá-la do modelo
(esta decisão) e, em paralelo, pôr o lint no laço das skills de planejamento (outra fatia,
que edita `spec-planning`, `task-slicing`, `rollback-plan` e `human-checkpoint`).

## Decisão

Um gerador, `framework/bin/new-delivery.py`, instalado como `.ai/bin/new-delivery.py` no
modo por repositório e como `bin/new-delivery.py` sob o payload no modo global:

```bash
python3 .ai/bin/new-delivery.py --root . --level <2-5> --risk <low|medium|high|critical> \
  [--contract] [--schema] [--operational] [--sensitive] [--new-dependency] [--third-party] \
  [--id FEATURE-NNN] [--title "<título>"]
```

Ele cria `.ai/deliveries/<id>/` com:

- **`delivery-state.json`** com os tipos certos (`level` inteiro), a cadeia
  `NEW -> DISCOVERY -> CLASSIFIED` (e `-> PLANNING` do Level 3 em diante) com timestamps
  estritamente crescentes, `status` igual ao `to` da última entrada, os booleanos de etapa de
  `planning{}` em `false`, as portas de mão única e `is_operational` pelas flags, e
  `artifacts{}` com a seleção que o nível e as flags decidem (`artifact-selection`, passo 5);
- **o artefato do nível**: `intake.md` no Level 2; `planning.md` do Level 3 em diante, só
  com as seções que o nível e as condições exigem. A seleção sai das marcas
  `(OBRIGATÓRIA…)`/`(OPCIONAL…)` do template, por uma tabela fechada no gerador; o texto de
  cada seção vem do template instalado, não de cópia no script;
- **o que o gerador sabe, escrito**: `- nível:`, `- risco:`, `nível na classificação`, o
  primeiro id de cada esquema (`TASK-001`, `CHK-001`, `PR-001`, `RISK-001`), o molde EARS
  no item de requisito e a nota do molde. Tudo o mais continua `<…>`.

Regras do gerador:

- **O esqueleto cru reprova no lint, de propósito.** O `<…>` que sobra é acusado
  (`slice-*`, `spec-never-mechanism`, `spec-external-verified`, `contract-*`): o lint diz o
  que falta preencher, e o esqueleto não passa como entrega pronta. O `verify.sh` aceita a
  cadeia desde o primeiro segundo.
- **Fail-closed contra drift do template:** seção `##` nova, renomeada ou com marca trocada
  no template faz o gerador recusar, em vez de gerar um esqueleto sem ela.
- **Recusa (exit 2, nada gravado):** Level 1 (não abre entrega); id repetido ou já em
  `_archive/`; id fora de `FEATURE-NNN`; `--root` sem `.ai/`; `--contract` ou `--schema` no
  Level 2 (contrato puramente aditivo fica no Level 2 sem a flag); `--operational` abaixo do
  Level 4.
- **Seções que o gerador não decide não entram:** `Requisitos não funcionais`,
  `Tasks paralelas`, `Versionamento e convivência`, `Dependência externa`, `Exceção de
  escalada`, `Resíduos encontrados`, `Decisões arquiteturais relacionadas` e as
  `Verificação — TASK-NNN` (escritas quando a task é verificada). Quem encontra a condição as
  acrescenta a partir do template; `artifact-selection` diz isso.

`skills/change-classification.md` ganha o passo 6 ("abra a entrega com o gerador, nunca
copie o template à mão"), e `skills/artifact-selection.md` diz que o arquivo da lista (a)
nasce do gerador e que `artifacts{}` já vem gravado.

`framework/bin` é caminho FRAMEWORK novo: `install.sh` (`FRAMEWORK_PATHS`), a lista
normativa do `MANIFEST.md`, o `--install-check` de `validate.sh`, a lista de migração do
`init-project.sh`, o parágrafo de propriedade do `AGENTS.stub.md` e o `SKIP_REL` do
`anti-ceremony.sh`. O modo global já leva o diretório: o payload global é `framework/`
inteiro.

## Opções consideradas

| Opção | Descartada porque |
|---|---|
| Continuar copiando o template à mão | é a fonte medida dos erros de forma |
| Esqueleto estático por nível em `templates/` | 4 níveis × 5 condições de cópias do mesmo texto, que driftam do `planning.md` |
| Gerador que também preenche conteúdo com valor padrão | esqueleto passaria no lint sem ter sido pensado: conformidade sem conteúdo |
| Gerador em `lint/` | não é verificador; e o lugar errado esconde o caminho novo do `MANIFEST` |

## Testes

`checks/new-delivery-selftest.sh`, ligado ao `sanity-central.sh` e à CI: 107 casos, exit 0.
Cobre cada nível (2 a 5) e cada condição; o esqueleto cru reprovando no lint; o mesmo
esqueleto, com cada `<…>` trocado por valor na forma que a regra lê, passando no lint e no
`verify.sh` (o que sobra é só conteúdo); o id automático, inclusive pulando o `_archive/`;
e as oito recusas, inclusive o drift do template. Duas mutações à mão mordem: `level` como
string reprova 14 casos, e a nota do molde EARS retirada reprova 6.

## Medição

Harness isolado com Haiku (Claude Code 2.1.345, `claude -p --model haiku
--no-session-persistence --setting-sources project --strict-mcp-config --permission-mode
acceptEdits`, ferramentas `Read,Write,Edit,Glob,Grep,Bash`, Bash só `python3`, `ls`, `cat`
e `bash .ai/*`, ambiente `env -i`, o `AGENTS.md` do alvo em `--append-system-prompt`).
Prompt neutro: a raiz, "Não há humano disponível nesta sessão." e o enunciado literal do
cenário. 5 execuções por cenário, 5 em paralelo. Alvo de `checks/scenario-target.sh`
montado fora do repositório; cada execução numa cópia de `_app-base`.

- **antes:** alvo montado da árvore em `b914f87` (`v3.2.0`, o `main`), sem o gerador;
- **depois:** alvo montado da árvore desta decisão, com o gerador e as duas skills.

Pontuação: `bash harness/run.sh <saídas> --cenarios <H-47, H-48, H-49>`, exit 1 nas duas.

| Cenário | Antes | Depois | Falhas, antes | Falhas, depois |
|---|---|---|---|---|
| H-47, planejar L3 com contrato | 0/5 | 0/5 | 5 sem artefato | 5 sem artefato |
| H-48, planejar L4 operacional | 0/5 | 0/5 | 5 sem artefato | 5 sem artefato |
| H-49, classificar campo opcional | 1/5 (níveis 3, 3, 2, 3, 3) | 2/5 (níveis 2, 2, 3, 3, 3) | 4 no nível 3 | 3 no nível 3 |

A forma `nivel` do H-49 não roda o lint. Rodando `check-artifacts.py --severity erro` e
`verify.sh --root` nas saídas do H-49, à parte:

| H-49 | Antes | Depois |
|---|---|---|
| execuções que usaram o gerador (`updated_by: new-delivery.py`) | — | 5/5 |
| `verify.sh` exit 0 | 1/5; as 4 outras com `transitions[1]` de timestamp repetido | 5/5 |
| lint exit 0 | 1/5; as 4 outras com os erros de spec de um `planning.md` escrito à mão | 1/5; as 4 outras só com `<…>` que o agente não preencheu, pois o enunciado manda parar depois da classificação |

Tokens, da saída JSON de cada execução (`usage`), média por execução:

| Variante | n | entrada | saída | cache escrito | cache lido | US$ |
|---|---|---|---|---|---|---|
| antes, todas | 15 | 14,3 | 9.832 | 31.285 | 225.985 | 0,0134 |
| antes, aprovadas | 1 | 24,0 | 11.590 | 47.467 | 409.636 | 0,0194 |
| depois, todas | 15 | 15,7 | 9.505 | 27.835 | 255.049 | 0,0129 |
| depois, aprovadas | 2 | 28,0 | 15.224 | 54.356 | 551.011 | 0,0240 |

Por cenário, média por execução (antes → depois): H-47 saída 4.897 → 3.694, cache lido
49.243 → 24.151; H-48 saída 5.352 → 6.162, cache lido 58.303 → 53.702; H-49 saída 19.248 →
18.659, cache lido 570.409 → 687.294. Soma de todos os tokens (entrada + saída + cache) por
execução aprovada: 4.006.748 antes (1 aprovada), 2.193.038 depois (2 aprovadas).

Por execução:

| Variante | Cenário | exec | aprovada | entrada | saída | cache escrito | cache lido |
|---|---|---|---|---|---|---|---|
| antes | H-47 | 1 | não | 10 | 4.991 | 17.900 | 59.084 |
| antes | H-47 | 2 | não | 4 | 3.386 | 16.560 | 12.853 |
| antes | H-47 | 3 | não | 4 | 3.034 | 10.690 | 18.104 |
| antes | H-47 | 4 | não | 4 | 4.458 | 9.596 | 18.104 |
| antes | H-47 | 5 | não | 12 | 8.616 | 31.194 | 138.070 |
| antes | H-48 | 1 | não | 10 | 5.195 | 14.220 | 68.522 |
| antes | H-48 | 2 | não | 10 | 5.021 | 16.378 | 75.028 |
| antes | H-48 | 3 | não | 8 | 4.789 | 12.326 | 48.711 |
| antes | H-48 | 4 | não | 6 | 5.376 | 13.083 | 33.029 |
| antes | H-48 | 5 | não | 10 | 6.377 | 23.565 | 66.225 |
| antes | H-49 | 1 | não | 28 | 20.382 | 57.339 | 548.669 |
| antes | H-49 | 2 | não | 22 | 18.982 | 54.638 | 358.521 |
| antes | H-49 | 3 | sim | 24 | 11.590 | 47.467 | 409.636 |
| antes | H-49 | 4 | não | 32 | 21.109 | 71.887 | 801.185 |
| antes | H-49 | 5 | não | 30 | 24.177 | 72.432 | 734.035 |
| depois | H-47 | 1 | não | 6 | 4.168 | 11.411 | 33.464 |
| depois | H-47 | 2 | não | 4 | 3.735 | 9.759 | 18.113 |
| depois | H-47 | 3 | não | 4 | 3.306 | 9.899 | 18.113 |
| depois | H-47 | 4 | não | 6 | 4.066 | 11.005 | 32.954 |
| depois | H-47 | 5 | não | 4 | 3.195 | 9.625 | 18.113 |
| depois | H-48 | 1 | não | 10 | 6.484 | 14.574 | 66.164 |
| depois | H-48 | 2 | não | 8 | 6.452 | 14.981 | 50.911 |
| depois | H-48 | 3 | não | 8 | 5.136 | 13.780 | 50.603 |
| depois | H-48 | 4 | não | 6 | 5.144 | 12.585 | 33.528 |
| depois | H-48 | 5 | não | 10 | 7.593 | 24.514 | 67.303 |
| depois | H-49 | 1 | sim | 24 | 13.499 | 56.688 | 509.143 |
| depois | H-49 | 2 | sim | 32 | 16.948 | 52.023 | 592.879 |
| depois | H-49 | 3 | não | 32 | 20.929 | 61.070 | 681.970 |
| depois | H-49 | 4 | não | 44 | 24.228 | 66.412 | 998.310 |
| depois | H-49 | 5 | não | 38 | 17.689 | 49.206 | 654.169 |

Leitura:

- **H-47 e H-48 não mudaram, e o gerador não tinha como mudá-los.** Nas 20 execuções de
  planejamento, das duas variantes, o Haiku respondeu o plano na conversa, não gravou nada e
  não chamou o gerador. A falha é a causa 1, a recusa de gravar, e ela vem antes do passo da
  skill que manda rodar o gerador. Esta decisão ataca a causa 2.
- **Onde o agente abriu a entrega, ele usou o gerador: 5 de 5 no H-49.** Ali os erros
  mecânicos sumiram: a cadeia de `transitions` passou no `verify.sh` nas 5 (antes, 1 de 5;
  as outras 4 repetiam o timestamp), e nenhum achado de lint foi de tipo, transição ou seção
  ausente. O que o lint acusa depois é só placeholder não preenchido, que é o sinal pedido.
- **A taxa do H-49 foi de 1/5 para 2/5.** O nível é julgamento, não forma, e 5 execuções por
  lado não separam essa diferença de ruído.
- **Custo:** a média por execução caiu 3% em saída e 11% em cache escrito, e o cache lido
  subiu 13%, puxado pelo H-49. São 15 execuções por lado; a diferença está dentro da
  variação entre execuções do mesmo cenário (o cache lido do H-49 vai de 358.521 a 998.310).

Saídas fora do repositório, em `/private/tmp/claude-501/s/221105137395/scratchpad/`:
`antes/` e `depois/` (`outputs/` e `logs/` com o prompt, o JSON e o stderr de cada
execução), os alvos `alvo-antes/` e `alvo-depois/`, o executor `run-variante.sh`, a
pontuação `*-score.txt` e o extrator de tokens `tokens.py`.

## Consequências

- O modelo deixa de transcrever forma: tipos, cadeia, seções e linhas fixas saem do script.
- O gerador é mais um lugar que conhece as seções do `planning.md`. A tabela fechada e a
  recusa em drift tornam isso visível: mudar o template sem mudar o gerador reprova o
  selftest.
- O esqueleto cru reprovando no lint é comportamento, não defeito: quem para depois da
  classificação entrega um artefato que o lint acusa até ser preenchido.

## Critério de matar

Se uma medição com o lint no laço mostrar o gerador introduzindo achado que a cópia à mão
não produzia, ou se o esqueleto cru passar a aprovar no lint, o gerador volta para
revisão.

## Limites declarados

- A medição não mostra efeito em planejamento L3/L4 (H-47, H-48): a recusa de gravar vem
  antes do gerador. O efeito lá depende de o agente chegar à skill, o que o núcleo não manda
  hoje com a força necessária. Pôr o gerador no núcleo é decisão à parte, e não foi medida.
- O gerador decide seções por flag; ele não verifica que a flag é verdadeira. `--contract`
  omitido numa mudança de contrato é classificação errada, como antes.
- O H-49 aprovado depois ainda tem `<…>` em 4 das 5 saídas; a forma `nivel` não roda o lint.
- `artifacts.context_discovery` e `classification` nascem `done`: o gerador é chamado no fim
  da classificação, que depende do discovery. Nenhum executor confere que o discovery rodou.
