---
skill: "framework-upgrade"
use_when: "O usuário pede para atualizar, instalar ou trocar a versão do framework — 'atualiza o framework', 'upgrade', 'instala a versão X'. Vale nos dois modos de instalação, por-repo e global."
loads: [".ai/framework.lock", "CHANGELOG.md da origem do framework", ".ai/deliveries/*/delivery-state.json"]
avoid_loading: ["código fonte", "artefatos de entrega além do estado", ".ai/context/", "templates"]
---

# Skill: upgrade do framework

## Objetivo

Preparar o upgrade e **apresentá-lo ao humano para que ele o execute**.

**O agente NUNCA executa o instalador.** Essa é a primeira linha desta skill porque é a
única que não admite exceção.

O motivo é concreto: `install.sh` e `install-global.sh` **sobrescrevem arquivos do framework
dentro do repositório de alguém**. A sobrescrita é implementada por remoção do destino
seguida de cópia; ela apaga conteúdo de classe FRAMEWORK sem perguntar, e o que a torna
segura é a lista de preservação — não o cuidado de quem chama. Um agente que roda o
instalador por conta própria está tomando, em nome do dono do repositório, uma decisão
irreversível sobre arquivos que não são dele.

**Se o humano pedir "roda o upgrade", a resposta é apresentar o comando e explicar por quê.**
Não é recusa de fazer o trabalho: o trabalho desta skill é todo o resto — descobrir a versão,
classificar o que muda, achar o que vai bloquear, e entregar a linha pronta.

## Entrada mínima

- O **lock de instalação**, para a versão atual:
  - modo por-repo: `.ai/framework.lock`;
  - modo global: o lock global, cujo caminho está no bloco gerenciado do `AGENTS.md`.
- O **`CHANGELOG.md` da origem do framework**, para a versão alvo e as entradas entre as
  duas.
- Todo `.ai/deliveries/*/delivery-state.json` do repositório, para as entregas abertas.

**Não** carregue código fonte, templates nem `.ai/context/`. Upgrade não é mudança de
código: nada nesta skill decide implementação.

## Protocolo

1. **Reporte a versão atual, lida do lock.** Nunca de memória, nunca da conversa.

   ```bash
   python3 -c 'import json;print(json.load(open(".ai/framework.lock"))["version"])'
   ```

   **Lock ilegível ou sem `version` é parada, não suposição.** O instalador recusa rodar com
   lock quebrado, e adivinhar a versão atual aqui produziria um relatório de mudanças sobre
   um intervalo inventado. Reporte o arquivo e o motivo.

   Modo global: o lock é o do diretório global, e o campo `mode` dele diz `global`. Os dois
   locks presentes no mesmo repositório são **uso misto**: pare e reporte, nomeando os dois
   caminhos.

2. **Reporte a versão alvo e as entradas do `CHANGELOG.md` entre as duas, CLASSIFICADAS.**

   Cada entrada carrega a classificação no próprio changelog: `aditiva`, `compatível` ou
   `breaking`. Reproduza a classificação que está escrita — **não** a deduza do texto.

   | Classificação | O que significa para este repositório |
   |---|---|
   | `aditiva` | há coisa nova; nada que você usa hoje muda de forma |
   | `compatível` | algo mudou e o que existe continua valendo |
   | `breaking` | contrato da fundação mudou; artefato ou campo existente pode deixar de ser aceito |

   **Entrada `breaking` é o conteúdo central do relatório**, e exige incremento do MAIOR na
   versão — se a versão alvo não incrementa o MAIOR e há entrada `breaking`, há algo errado
   com a release: reporte em vez de prosseguir.

   **Entrada sem classificação é achado**, nunca "não é breaking": ausência de classificação
   é informação faltando, e tratá-la como benigna é exatamente o caminho que ela abre.

3. **Verifique as entregas abertas, e diga o que vai acontecer.**

   Entrega aberta é `delivery-state.json` com `final_status` **nulo** ou ausente. Diretório
   com prefixo `_` (por exemplo `_archive`) **não** é entrega e nunca bloqueia.

   Havendo pelo menos uma, diga que **o upgrade será bloqueado pelo instalador** — ele é
   fail-closed, e nomeia o arquivo — e apresente **as duas saídas**:

   - **concluir a entrega**: gravar o `final_status` que a situação pede (`closed`,
     `closed_with_required_follow_up_tracked` ou `blocked_by_required_follow_up`), pelo
     caminho normal do closeout;
   - **congelar**: `final_status: frozen` — entrega encerrada sem conclusão, guardada por
     auditoria.

   **Nenhuma das duas é escolha do agente.** Congelar uma entrega é decidir que o trabalho
   nela não vai ser concluído, e isso não é decisão de quem está preparando um upgrade.

   Estado em formato não-JSON (`delivery-state.md`) também bloqueia, nos dois lados: o
   instalador recusa e a regra `state-canonical-location` emite erro. A saída é converter
   para `delivery-state.json`.

4. **Apresente o comando. Não execute.**

   Modo por-repo, na **raiz** do repositório que recebe o framework:

   ```bash
   AISLDC_SOURCE=<url-ou-caminho-do-repo-do-framework> bash install.sh <tag>
   ```

   Modo global:

   ```bash
   bash install-global.sh <tag>
   ```

   A tag é **obrigatória** nos dois. Tag inexistente falha em voz alta, e isso é projeto:
   instalação a partir de branch não é reproduzível, e o conteúdo instalado vem sempre do
   clone da tag pedida — nunca da árvore de trabalho onde o script está.

5. **Oriente a rodar o install-check e o lint completo depois do upgrade.**

   ```bash
   bash .ai/lint/validate.sh --install-check    # já roda ao final do instalador
   bash .ai/lint/validate.sh                    # modo completo: o que o install-check não cobra
   ```

   Os dois são necessários e medem coisas diferentes: o install-check trata achado de classe
   REPOSITÓRIO como **aviso** — conteúdo que o framework não governa não bloqueia instalação
   —, e o modo completo o trata como **erro**. Um upgrade cujo install-check passou pode ter
   deixado `.ai/context/` não-conforme, e só o modo completo acusa.

   **Release reprovado na primeira instalação gera tag de correção no framework**, nunca
   ajuste manual no repositório filho. Ajuste manual produz divergência que o próximo
   instalador apaga sem avisar, e deixa o defeito vivo para todos os outros consumidores.

## Saída esperada

Uma mensagem, com estas partes e nesta ordem:

- **versão atual** — o valor, e o caminho do lock de onde ele foi lido;
- **versão alvo** — a tag;
- **o que muda** — as entradas do changelog entre as duas, cada uma com a classificação que
  está escrita nela, e as `breaking` em primeiro lugar;
- **o que vai bloquear** — as entregas abertas pelo caminho do arquivo, com as duas saídas,
  ou a afirmação de que não há nenhuma;
- **o comando**, numa linha, pronto para copiar;
- **o que rodar depois** — install-check e lint completo.

## Limites

- **O agente não executa o instalador, não escreve `final_status` para destravar e não
  congela entrega.** As três são decisões do dono do repositório.
- **O agente não move nem recria tag.** Tag publicada nunca é movida; erro gera tag de
  correção nova.
- **Esta skill não decide se o upgrade vale a pena.** Ela informa o que muda e o que
  bloqueia. "Vale a pena agora?" depende de contexto de produto que não está em disco.
- **A classificação das entradas do changelog é reproduzida, não julgada.** Reclassificar
  uma entrada aqui seria o agente opinando sobre o contrato de outra pessoa.
- **Migração não é assunto desta skill.** O instalador executa a migração da versão atual
  para a alvo quando ela existe; o protocolo dela — nunca apagar o original, recusar o que
  não consegue converter fielmente, falhar em voz alta — é do repositório do framework.
