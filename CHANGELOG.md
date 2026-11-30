# CHANGELOG

Toda mudança tem entrada aqui, classificada como `aditiva`, `compatível` ou `breaking`.
Entrada `breaking` exige incremento do **MAIOR**. O topo deste arquivo, o conteúdo de
`LATEST` e a tag git anotada são confrontados pelo check 4 de
`framework/lint/validate-source.sh`.

Convenção de versão: MAIOR = quebra de contrato na fundação · MENOR = aditivo/compatível
· PATCH = correção de texto.

## v0.1.0 — 2026-11-30

Classificação: `aditiva`

Primeira versão. Fundação, distribuição e CI. O framework **instala e é inerte**:
nenhum comportamento de agente existe ainda, e isso é deliberado.

- `MANIFEST.md`: fonte única da distribuição — mapeamento `framework/<p> → .ai/<p>`,
  as três classes de propriedade de arquivo (FRAMEWORK / REPOSITÓRIO / HÍBRIDO), as
  exclusões do payload e a lista normativa de caminhos FRAMEWORK lida por verificador.
- `framework/agent/registry.md`: vocabulário fechado — esquemas de ID,
  `schema_version` vigente `"1.0"` com tolerância cujo eixo é o estado da entrega,
  enum `context_pattern_status` e a tabela de enums com proprietário delegado.
- `install.sh`: instalação e upgrade por-repo, com guard de entrega ativa, mecanismo de
  migração, sincronização dos caminhos FRAMEWORK, criação única dos caminhos
  REPOSITÓRIO, atualização cirúrgica do bloco `aisldc:managed` do `AGENTS.md`,
  `.ai/framework.lock` e install-check obrigatório no fim.
- `stubs/AGENTS.stub.md`, `stubs/context-stub.md`, `stubs/deliveries-README.md`:
  arquivos de convenção do repositório filho.
- `framework/lint/validate.sh --install-check`: verificação no consumidor, com
  severidade proporcional à classe de propriedade do arquivo.
- `framework/lint/validate-source.sh`: checks 1 a 4 de auto-consistência do
  repositório central (versão do schema, MANIFEST × `install.sh` bidirecional,
  marcador único, proveniência de versão).
- `.github/workflows/ci.yml`: CI em `push` e `pull_request`, sem `|| true`.
- `fixtures/repo-cobaia/` e `checks/install-fixture.sh`: alvo real de instalação e
  7 passos de verificação, incluindo idempotência, sobrevivência de arquivo local,
  guard de entrega ativa e marcador ausente.
- `EVOLUTION.md`: níveis de mudança e ritual de release.
- `docs/decisions/DEC-001-fundacao-e-versionamento.md`: primeira decisão registrada.
