# Skills locais deste repositório

> Criado **uma vez** pelo instalador, a partir de `stubs/skills-local-INDEX.stub.md`.
> Classe **REPOSITÓRIO**: o upgrade do framework **nunca** toca este arquivo nem o
> diretório `.ai/skills/local/`. O time é o dono.

## O que entra aqui

Procedimento que vale **neste** repositório e que o framework não tem como saber: o passo
de deploy do time, a convenção de feature flag da casa, o jeito de gerar um fixture de
banco local. Uma linha por skill, com o **gatilho** que a torna aplicável.

Skill local é um arquivo `.md` ao lado deste, com objetivo, entrada, passos numerados,
saída e limites — o mesmo formato das skills do framework.

## Índice

| skill | arquivo | gatilho |
|---|---|---|
| `<nome-da-skill>` | `<arquivo.md>` | `<a situação em que ela se aplica>` |

Tabela com **só** a linha de exemplo acima significa "nenhuma skill local", e isso é um
resultado válido — a maioria dos repositórios não precisa de nenhuma.

## A regra, e ela não é negociável

Skills locais são **complementares** às do framework. Não substituem nem sobrepõem gate,
guard ou checkpoint obrigatório. Skill local que contradiz uma regra do framework é
conflito: pare e reporte.

"Pare e reporte" é literal: nomeie a skill local, a regra do framework que ela contradiz e
a etapa que estava em curso. Não escolha a mais conveniente e não siga a local porque ela é
mais específica.

## Quem carrega este arquivo

`.ai/agent/context-loading-policy.md`, e só ele — na seção "Skills locais do time". O
carregamento é propriedade do roteador e da política.

**Nunca** registre `.ai/skills/` (nem `.ai/skills/local/`) como diretório de skills
auto-descobríveis de um agente. Descoberta autônoma carregaria skill **fora da intenção
roteada**, trazendo o protocolo dela consigo sem passar pela classificação de nível, pelos
gates e pelos checkpoints — bypass silencioso, que não aparece em artefato nenhum porque
artefato nenhum foi criado.
