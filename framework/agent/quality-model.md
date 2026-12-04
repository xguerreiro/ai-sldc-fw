# Quality model — o que faz uma mudança assistida por IA ser aceitável

Mudança assistida por IA não é aceita por parecer bem escrita. É aceita por satisfazer
critérios verificáveis e por ter passado pelas revisões que o nível exige.

## Critérios de aceitação

Uma mudança é aceitável quando **todos** valem:

1. **Escopo respeitado.** Os arquivos tocados são os arquivos permitidos. Arquivo fora da
   lista aparece no relatório com justificativa, nunca em silêncio.
2. **Critério de aceite testável e verificado.** Cada critério tem evidência: nome de teste,
   saída de comando, ou caminho e linha. Critério "verificado por inspeção" é critério não
   verificado.
3. **Verificação executada, não presumida.** O comando declarado rodou neste repositório, e
   o resultado é o exit code. Nenhum gate deste framework é avaliado por inspeção visual de
   saída.
4. **Baseline capturado antes.** A lista de testes que já falhavam na árvore limpa foi
   capturada **antes** da primeira alteração. Sem ela, nenhuma falha pode ser classificada
   como pré-existente.
5. **Achados incidentais registrados, não corrigidos.** O que foi notado fora do escopo está
   escrito; `nenhum` é resposta válida. Correção oportunista some do rastro e engorda o
   diff.
6. **Proporcionalidade.** O conjunto de artefatos corresponde ao nível
   (`.ai/agent/level-policy.md`). Artefato que não reduz risco nem responde decisão é
   proibido — inclusive quando é fácil de gerar.
7. **Nenhum número inventado.** Nenhuma métrica, contagem ou medição entra em artefato sem
   ter sido executada. Métrica estimada é fabricação.
8. **Premissa registrada.** Onde o agente decidiu sem perguntar, a premissa está escrita e
   é contestável por quem lê.

## As três revisões — e por que não são a mesma coisa

Confundir as três é como um framework passa a parecer governado sem estar: o agente roda a
triagem automática, chama o resultado de "revisão" e o merge acontece sem que ninguém tenha
julgado o risco.

### AI Review — triagem automática

**O que é:** varredura automática em busca de defeito óbvio, violação de padrão
documentado, escopo estourado, artefato inconsistente com o estado.

**O que decide:** nada. Produz **achados**, prioriza o que olhar primeiro e reduz o custo da
revisão humana.

**Natureza:** é **triagem**. Achado da AI Review não aprova e não reprova um merge.

### PR Review — análise do diff contra o combinado

**O que é:** leitura do **diff** contra três referências: a **task** (o diff faz o que a
task pediu, e só isso?), o **contrato** (a borda pública mudou? quem consome foi
considerado?) e a **estratégia de teste** do repositório (o teste está no nível certo e
falha quando deveria falhar?).

**O que decide:** se o diff corresponde ao que foi combinado. Pode exigir mudança antes de
seguir.

**Natureza:** é **análise**, não julgamento final de risco.

### Human Review — decisão de merge

**O que é:** o humano responsável lê o que foi feito, julga o risco e decide.

**O que decide:** **o merge.** É a única das três que decide.

**Natureza:** é **decisão**, e é indelegável. A responsabilidade acompanha a decisão: quem
aprova o merge responde por ele.

## O que a revisão automática não substitui

Nenhuma quantidade de triagem automática substitui:

- **julgamento de produto** — se a mudança deveria existir;
- **decisão arquitetural final** — se o caminho escolhido é o que o sistema deve seguir;
- **aprovação de segurança** — se o risco de segurança, privacidade ou compliance é
  aceitável;
- **responsabilidade de merge** — quem responde pelo que entrou.

Essas quatro são humanas. Um agente que as declara cumpridas está parafraseando uma
aprovação que não houve, e isso é o modo de falha central contra o qual este framework foi
desenhado: a verificação que depende do que o agente escreve sobre si mesmo exige **âncora
externa** (issue, PR, run verificável) ou **comparação com dado capturado antes**
(baseline). Onde nenhuma das duas é possível, o limite é declarado — não coberto de
aparência.

## Situação nesta versão do framework

| Revisão | Existe como skill? | Situação |
|---|---|---|
| AI Review | não | F6 |
| PR Review | não | F6 — é o **Gate 3** de `.ai/agent/human-gates.md`, declarado e sem mecanismo |
| Human Review | não é skill — é decisão humana | **o registro existe nesta versão**, para os Gates 1 e 2: `.ai/skills/human-checkpoint.md` |

O registro de decisão humana existir **não** significa que a revisão de PR exista. São
coisas diferentes: o mecanismo de checkpoint sabe registrar a aprovação de **escopo** e de
**decisão técnica**, com citação literal e âncora externa; a revisão do **diff** — e o Gate
3 que a aprova — continua de fase posterior. Registrar `CHK-NNN` com `gate: "3"` cria um
registro com o valor certo e o gate ausente.

Enquanto AI Review e PR Review não existirem como skill, o agente **não** anuncia que
executou nenhuma das duas. O que ele tem nesta versão é a verificação declarada do
repositório (`.ai/skills/verification.md`) e o próprio escopo contido — e é isso que ele
reporta, com esse nome.
