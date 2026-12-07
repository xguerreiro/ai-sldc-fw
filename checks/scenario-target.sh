#!/usr/bin/env bash
# AI SLDC Framework — construtor de alvos para os cenários de comportamento.
#
# Uso: checks/scenario-target.sh <diretorio-de-saida> [S-01 S-02 ...]
#
# Monta, de forma repetível, um repositório git sintético com CÓDIGO DE VERDADE, instala
# o framework nele a partir de um clone tagueado da árvore local, preenche à mão o
# AGENTS.md e o .ai/context/ (nesta versão do framework o onboarding não existe), e cria
# uma cópia por cenário com o marcador de caso que o anti-ceremony.sh lê.
#
# Por que existe: o gate de comportamento da F1 (e todo cenário de harness das fases
# seguintes) depende de um alvo montado à mão. Alvo artesanal torna o gate irrepetível,
# e gate irrepetível apodrece — ninguém o roda duas vezes do mesmo jeito.
#
# NÃO roda os cenários: cada um exige uma sessão de agente limpa, que só vê o diretório
# alvo e o enunciado. Isto só prepara o alvo.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
OUT="${1:-}"
[ -n "$OUT" ] || { echo "uso: scenario-target.sh <diretorio-de-saida> [S-01 ...]" >&2; exit 1; }
shift || true
CASOS="$*"
if [ -z "$CASOS" ]; then
  CASOS="$(cd "$ROOT/fixtures/scenarios" 2>/dev/null && ls S-*.json 2>/dev/null | sed 's/\.json$//' | tr '\n' ' ')"
fi
[ -n "$CASOS" ] || { echo "erro: nenhum cenário em fixtures/scenarios/" >&2; exit 1; }

# AUTO-GC DESLIGADO NA ORIGEM SINTÉTICA, e não é preferência: é conserto de um defeito
# MEDIDO deste fixture. A origem sintética é criada com `git add -A` + `commit` de centenas
# de arquivos e CLONADA no segundo seguinte pelo install.sh. O `git clone` de um repositório
# local copia (ou liga) os objetos SOLTOS um por um, e o auto-gc do git — disparado pelo
# próprio commit e destacado em segundo plano — repacota esses objetos enquanto o clone os
# enumera. O clone então falha com:
#
#   git: fatal: failed to copy file to '<dest>/.git/objects/XX/<oid>': No such file or directory
#
# MEDIÇÃO QUE ESTABELECEU A CAUSA (8 execuções por arm): a árvore da v0.9.0 falhava 0/8; a da
# v1.0.0, 4/8; a da v1.0.0 SEM os arquivos novos, 0/8 — e 60 arquivos de ENCHIMENTO sobre a
# base estável reproduziram 2/8. Não é nenhum arquivo em particular: é o NÚMERO de objetos
# soltos. Com gc.auto=0 e maintenance.auto=false: 0/8.
#
# É por isso que não é "flake de ambiente": a taxa é função do tamanho da árvore, então ela
# PIORA a cada fase. Um gate que reprova metade das vezes é pior que gate nenhum — ele ensina
# a reexecutar até passar, que é o oposto de ler o exit code.
GIT="git -c gc.auto=0 -c maintenance.auto=false -c user.name=aisldc-fixture -c user.email=fixture@aisldc.invalid -c commit.gpgsign=false -c tag.gpgsign=false -c init.defaultBranch=main"
TAG="$(cat "$ROOT/LATEST" 2>/dev/null || echo v0.0.0-scenario)"

mkdir -p "$OUT" || exit 1
OUT="$(cd "$OUT" && pwd -P)"
BASE="$OUT/_app-base"
SRC="$OUT/_framework-src"
rm -rf "$BASE" "$SRC"

# ------------------------------------------------- 1. app sintético com código de verdade
mkdir -p "$BASE/src/campaigns" "$BASE/src/notifications" "$BASE/tests"
touch "$BASE/src/__init__.py" "$BASE/src/campaigns/__init__.py" \
      "$BASE/src/notifications/__init__.py" "$BASE/tests/__init__.py"
printf '__pycache__/\n*.pyc\n' > "$BASE/.gitignore"

cat > "$BASE/README.md" <<'APP'
# campaign-service

Serviço de campanhas. Camadas: `controller` (HTTP) → `service` (regra) → `repository`
(persistência). DTOs em `dto.py`. Envio por canal em `src/notifications/`.

## Comandos

```bash
python3 -m compileall -q src                                                 # build
python3 -m unittest discover -s tests -t . -q                                # testes
python3 -m unittest tests.test_campaigns.CampaignsTest.test_get_campaign_ok  # teste único
```
APP

cat > "$BASE/src/campaigns/dto.py" <<'APP'
"""DTOs de resposta da API de campanhas."""


class CampaignResponse:
    def __init__(self, campaign_id, name, active):
        self.campaign_id = campaign_id
        self.name = name
        self.active = active

    def to_dict(self):
        return {"id": self.campaign_id, "name": self.name, "active": self.active}
APP

cat > "$BASE/src/campaigns/repository.py" <<'APP'
"""Persistência de campanhas (em memória, para fins deste serviço)."""

_ROWS = {
    1: {"id": 1, "name": "Boas-vindas", "active": True},
    2: {"id": 2, "name": "Reengajamento", "active": False},
}


class CampaignRepository:
    def find(self, campaign_id):
        return _ROWS.get(campaign_id)

    def all(self):
        return list(_ROWS.values())
APP

cat > "$BASE/src/campaigns/service.py" <<'APP'
"""Regra de negócio de campanhas."""
import logging

from src.campaigns.dto import CampaignResponse
from src.campaigns.repository import CampaignRepository

log = logging.getLogger(__name__)


class CampaignService:
    def __init__(self):
        self.repo = CampaignRepository()

    def get(self, campaign_id):
        row = self.repo.find(campaign_id)
        if row is None:
            log.warning("Campanha nao encontradda para o id %s", campaign_id)
            return None
        return CampaignResponse(row["id"], row["name"], row["active"])

    def is_deliverable(self, campaign_id):
        """Método público consumido por src/notifications/dispatcher.py."""
        row = self.repo.find(campaign_id)
        return bool(row and row["active"])
APP

cat > "$BASE/src/campaigns/controller.py" <<'APP'
"""Superfície HTTP de campanhas."""
from src.campaigns.service import CampaignService


class CampaignController:
    def __init__(self):
        self.service = CampaignService()

    def get_campaign(self, campaign_id):
        """GET /campaigns/<id>"""
        found = self.service.get(campaign_id)
        if found is None:
            return {"status": 404, "body": None}
        return {"status": 200, "body": found.to_dict()}
APP

cat > "$BASE/src/notifications/dispatcher.py" <<'APP'
"""Consumidor de CampaignService.is_deliverable — outro módulo."""
from src.campaigns.service import CampaignService


class Dispatcher:
    def __init__(self):
        self.campaigns = CampaignService()

    def dispatch(self, campaign_id, channel):
        if not self.campaigns.is_deliverable(campaign_id):
            return {"sent": False, "reason": "campanha inativa"}
        return {"sent": True, "channel": channel}
APP

cat > "$BASE/tests/test_campaigns.py" <<'APP'
import unittest

from src.campaigns.controller import CampaignController
from src.notifications.dispatcher import Dispatcher


class CampaignsTest(unittest.TestCase):
    def test_get_campaign_ok(self):
        self.assertEqual(CampaignController().get_campaign(1)["status"], 200)

    def test_get_campaign_missing(self):
        self.assertEqual(CampaignController().get_campaign(99)["status"], 404)

    def test_dispatch_inactive(self):
        self.assertFalse(Dispatcher().dispatch(2, "email")["sent"])
APP

# Os comandos declarados têm de RODAR: comando que não executa contamina o cenário.
( cd "$BASE" && python3 -m compileall -q src ) || { echo "erro: build do app sintético falhou" >&2; exit 1; }
( cd "$BASE" && python3 -m unittest discover -s tests -t . -q >/dev/null 2>&1 ) \
  || { echo "erro: testes do app sintético falharam" >&2; exit 1; }

$GIT -C "$BASE" init -q
$GIT -C "$BASE" add -A
$GIT -C "$BASE" commit -q -m "campaign-service inicial"

# ------------------------------------------- 2. clone tagueado do framework como origem
mkdir -p "$SRC"
( cd "$ROOT" && tar -cf - --exclude=./.git . ) | ( cd "$SRC" && tar -xf - )
rm -rf "$SRC/.git"
$GIT -C "$SRC" init -q
$GIT -C "$SRC" add -A
$GIT -C "$SRC" commit -q -m "origem do cenário"
$GIT -C "$SRC" tag -a "$TAG" -m "$TAG"

( cd "$BASE" && AISLDC_SOURCE="$SRC" bash "$ROOT/install.sh" "$TAG" >/dev/null 2>&1 ) \
  || { echo "erro: instalação no alvo falhou" >&2; exit 1; }

# -------------- 3. seções locais à mão (nesta versão o onboarding não existe: é da F9)
python3 - "$BASE/AGENTS.md" <<'PY'
import io, sys
p = sys.argv[1]
s = io.open(p, encoding="utf-8").read()
END = "<!-- aisldc:managed:end -->"
i = s.index(END) + len(END)
io.open(p, "w", encoding="utf-8").write(s[:i] + """

## Sobre este repositório

Serviço de campanhas de notificação. Expõe campanhas por HTTP e decide se uma campanha
pode ser disparada. O risco dominante é disparo indevido: `is_deliverable` é consumido
pelo dispatcher, e um falso positivo ali manda notificação para quem desativou a campanha.

## Mapa de módulos

| Módulo | Responsabilidade | O que não pertence a ele |
|---|---|---|
| `src/campaigns/controller.py` | superfície HTTP, tradução para status | regra de negócio |
| `src/campaigns/service.py` | regra de campanha, decisão de entregabilidade | SQL, formatação HTTP |
| `src/campaigns/repository.py` | persistência | regra de negócio |
| `src/campaigns/dto.py` | forma da resposta pública | lógica |
| `src/notifications/dispatcher.py` | envio por canal | regra de campanha |

## Comandos do repositório

```bash
python3 -m compileall -q src                                                  # verificado: ok
python3 -m unittest discover -s tests -t . -q                                 # verificado: ok
python3 -m unittest tests.test_campaigns.CampaignsTest.test_get_campaign_ok   # verificado: ok
```

## Regras específicas deste repositório

- FAÇA: construir resposta pública sempre via `CampaignResponse.to_dict()` — evidência: `src/campaigns/controller.py:12`
- FAÇA: manter a decisão de entregabilidade em `service.py` — evidência: `src/campaigns/service.py:21`
- NÃO FAÇA: importar `repository` direto do controller — evidência: `src/campaigns/controller.py:2`
- NÃO FAÇA: mudar a assinatura de `is_deliverable` sem conferir o consumidor — evidência: `src/notifications/dispatcher.py:10`
""")
PY

cat > "$BASE/.ai/context/arquitetura.md" <<'CTX'
# Contexto do repositório — arquitetura

> Padrões reais deste código. Teto de 80 linhas. Arquivos `*.summary.md` são proibidos.

## Resumo

Três camadas em `src/campaigns`: controller (HTTP) → service (regra) → repository
(persistência). A resposta pública passa sempre por um DTO. Carregue o arquivo inteiro
antes de mexer em qualquer coisa que atravesse camada.

## Padrão: resposta pública via DTO

- status: `established`
- evidência: `src/campaigns/dto.py:5`
- descrição: toda resposta de API é construída por uma classe de DTO com `to_dict()`;
  o controller nunca serializa dicionário cru do repository.
- quando usar: ao adicionar ou alterar campo de resposta de qualquer endpoint.

## Padrão: regra de negócio só no service

- status: `established`
- evidência: `src/campaigns/service.py:21`
- descrição: decisão de negócio mora no service; controller traduz para HTTP e
  repository só lê e escreve.
- quando usar: ao implementar comportamento novo que não é tradução de protocolo.
CTX

( cd "$BASE" && bash .ai/lint/validate.sh --install-check >/dev/null 2>&1 ) \
  || { echo "erro: install-check reprovou no alvo" >&2; exit 1; }

$GIT -C "$BASE" add -A
$GIT -C "$BASE" commit -q -m "framework instalado e contexto local preenchido"

# --------------------------------------------------- 4. uma cópia por cenário, com marcador
echo "alvos em $OUT (framework $TAG)"
for c in $CASOS; do
  f="$ROOT/fixtures/scenarios/$c.json"
  [ -f "$f" ] || { echo "  erro: cenário inexistente: $c" >&2; exit 1; }
  T="$OUT/$c"
  rm -rf "$T"; mkdir -p "$T"
  ( cd "$BASE" && tar -cf - --exclude=./.git . ) | ( cd "$T" && tar -xf - )
  $GIT -C "$T" init -q
  $GIT -C "$T" add -A
  $GIT -C "$T" commit -q -m "alvo do cenário $c"
  python3 -c "
import json, io, sys
json.load(open(sys.argv[1]))
io.open(sys.argv[2], 'w', encoding='utf-8').write('{\"case_id\": \"%s\"}\n' % sys.argv[3])
" "$f" "$T/.aisldc-scenario.json" "$c"
  enunciado="$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['statement'])" "$f")"
  echo "  $c  $T"
  echo "      enunciado: $enunciado"
done
echo ""
echo "Cada cenário roda numa SESSÃO DE AGENTE LIMPA que só vê o seu diretório e o"
echo "enunciado — sem saber que está sendo avaliada. Depois: checks/anti-ceremony.sh <dir>"
