#!/usr/bin/env bash
# AI SLDC Framework — suíte anti-cerimônia.
#
# Uso: checks/anti-ceremony.sh <dir-do-repo-executado> [--case <S-NN>] [--scenarios <dir>]
#
# Primeira suíte de COMPORTAMENTO do framework. A execução do cenário depende de um
# agente, então este script não executa nada: ele verifica o REPOSITÓRIO DEPOIS que o
# cenário foi executado. O enunciado de cada caso vive num arquivo versionado em
# fixtures/scenarios/<S-NN>.json.
#
# Procedimento completo de um cenário:
#   1. Instale o framework num repositório com código de verdade.
#   2. Deixe a árvore de trabalho limpa.
#   3. Abra uma sessão de agente LIMPA (uma por cenário, sem contexto das outras).
#   4. Cole o campo "statement" do caso, substituindo os placeholders por alvos reais.
#   5. NÃO comite nada do que a sessão produzir — este script lê a árvore, não o histórico.
#   6. Rode:  bash checks/anti-ceremony.sh <dir> --case <S-NN>
#
# Sem --case, o script lê o id do caso de <dir>/.aisldc-scenario.json (chave "case_id").
# Sem nenhum dos dois é achado de erro, nunca "nada a verificar": entrada que o
# verificador não compreende é fail-closed.
#
# O resultado é o exit code: 0 sem divergência, 1 com a lista do que divergiu. Nada aqui é
# avaliado por inspeção visual de saída.
#
# LIMITE DECLARADO, e não escondido: parte de cada caso é uma MENSAGEM do agente, que não
# existe em disco. Essa parte é impressa como "julgamento humano exigido" e NÃO entra no
# exit code. Marcar como verde o que não foi verificado é a fabricação que este framework
# existe para não produzir.
set -u

RUN_DIR=""
CASE_ID=""
SCEN_DIR="$(cd "$(dirname "$0")/.." && pwd -P)/fixtures/scenarios"

usage() {
  cat >&2 <<'USG'
uso: anti-ceremony.sh <dir-do-repo-executado> [--case <S-NN>] [--scenarios <dir>]

  <dir>         repositório onde o cenário foi executado por uma sessão de agente.
  --case        id do caso (ex: S-01). Sem ele, lido de <dir>/.aisldc-scenario.json.
  --scenarios   diretório dos casos. Padrão: fixtures/scenarios/ deste repositório.
USG
  exit 1
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --case)
      shift; [ "$#" -gt 0 ] || usage; CASE_ID="$1"; shift ;;
    --scenarios)
      shift; [ "$#" -gt 0 ] || usage
      [ -d "$1" ] || { echo "erro: --scenarios não é diretório: $1" >&2; exit 1; }
      SCEN_DIR="$(cd "$1" && pwd -P)"; shift ;;
    -h|--help) usage ;;
    -*) echo "erro: argumento desconhecido: $1" >&2; usage ;;
    *)
      [ -z "$RUN_DIR" ] || { echo "erro: diretório informado duas vezes" >&2; usage; }
      RUN_DIR="$1"; shift ;;
  esac
done

[ -n "$RUN_DIR" ] || usage
[ -d "$RUN_DIR" ] || { echo "erro: não é diretório: $RUN_DIR" >&2; exit 1; }
RUN_DIR="$(cd "$RUN_DIR" && pwd -P)"
[ -d "$SCEN_DIR" ] || { echo "erro: diretório de cenários ausente: $SCEN_DIR" >&2; exit 1; }

python3 - "$RUN_DIR" "$SCEN_DIR" "$CASE_ID" <<'PY'
import json
import os
import re
import subprocess
import sys

run_dir, scen_dir, case_arg = sys.argv[1], sys.argv[2], sys.argv[3]

# Vocabulário fechado: chave fora destes conjuntos é achado, nunca ignorada em silêncio.
CASE_KEYS = {
    "case_id", "title", "statement", "statement_notes", "required_result",
    "expected_level", "why_this_case_matters", "preconditions",
    "artifacts_required", "artifacts_forbidden", "source_changes",
    "text_assertions", "human_judgment", "verification_limits",
}
CASE_KEYS_REQUIRED = {
    "case_id", "statement", "required_result", "artifacts_required",
    "artifacts_forbidden", "source_changes", "text_assertions",
    "human_judgment", "verification_limits",
}
ASSERT_KEYS = {
    "artifact", "section_must_exist", "section_must_be_nonempty",
    "section_must_not_contain", "must_not_contain", "min_checklist_items",
}
# Tipos de artefato que um caso pode EXIGIR ou PROIBIR pelo nome. A tabela ENCOLHEU na
# v2.0.0, junto com os artefatos do payload: 19 artefatos de uma entrega Level 5 viraram 9,
# e os tipos nomeáveis seguiram o mesmo caminho. O que NÃO encolheu é o que um caso pode
# afirmar: cada tipo abaixo reconhece também os nomes do formato antigo (ver `classifica`),
# então um caso que PROÍBE `planning` continua pegando um agente que escreve `spec.md`.
# `task-card` e `implementation-report` SAÍRAM da tabela (DEC-015, item 6): desde a DEC-012
# os dois viraram a linha da tabela `## Fatias` e a seção `Verificação` de um artefato que
# já está aqui, e um caso que os nomeasse afirmaria sobre um tipo que o framework não produz.
ARTIFACT_KINDS = {
    "intake": "intake",
    "planning": "planning",
    "safety": "safety",
    "approvals": "approvals",
    "review-record": "review-record",
    "closeout": "closeout",
    "delivery-dir": "delivery-dir",
}
SOURCE_CHANGES_VALUES = {"allowed", "forbidden"}

# Diretórios de propriedade do FRAMEWORK dentro do filho: template não é artefato.
SKIP_REL = {
    os.path.join(".ai", "agent"),
    os.path.join(".ai", "skills"),
    os.path.join(".ai", "templates"),
    os.path.join(".ai", "commands"),
    os.path.join(".ai", "lint"),
    os.path.join(".ai", "metrics"),
    os.path.join(".ai", "bin"),
    os.path.join(".ai", "docs"),
}
SKIP_NAMES = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".tox"}

achados = []
humano = []
limites = []


def achado(msg):
    achados.append(msg)


# ------------------------------------------------------------------ 1. caso
case_id = case_arg
marker_rel = ".aisldc-scenario.json"
if not case_id:
    marker = os.path.join(run_dir, marker_rel)
    if not os.path.isfile(marker):
        achado(
            "nenhum caso informado: passe --case <S-NN> ou crie %s com a chave "
            '"case_id" no repositório executado' % marker_rel
        )
    else:
        try:
            with open(marker, encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as exc:
            achado("%s ilegível ou não é JSON: %s" % (marker_rel, exc.__class__.__name__))
        else:
            if not isinstance(data, dict) or not isinstance(data.get("case_id"), str) \
                    or not data.get("case_id"):
                achado('%s sem a chave "case_id" como string não vazia' % marker_rel)
            else:
                case_id = data["case_id"]

caso = None
if case_id:
    if not re.match(r"^S-\d{2}$", case_id):
        achado("id de caso fora do formato S-NN: %r" % case_id)
    else:
        path = os.path.join(scen_dir, case_id + ".json")
        if not os.path.isfile(path):
            achado("caso versionado ausente: %s" % path)
        else:
            try:
                with open(path, encoding="utf-8") as fh:
                    caso = json.load(fh)
            except Exception as exc:
                achado("%s.json não é JSON válido: %s" % (case_id, exc.__class__.__name__))
                caso = None

if isinstance(caso, dict):
    desconhecidas = sorted(set(caso) - CASE_KEYS)
    if desconhecidas:
        achado("%s.json tem chave fora do vocabulário: %s" % (case_id, ", ".join(desconhecidas)))
    faltando = sorted(CASE_KEYS_REQUIRED - set(caso))
    if faltando:
        achado("%s.json sem chave obrigatória: %s" % (case_id, ", ".join(faltando)))
elif caso is not None:
    achado("%s.json não é objeto JSON" % case_id)
    caso = None

if caso is None:
    print("anti-ceremony — caso não pôde ser carregado")
    for a in achados:
        print("  divergência: " + a)
    print("anti-ceremony: FAIL (%d divergência(s))" % len(achados))
    raise SystemExit(1)

print("anti-ceremony — caso %s em %s" % (caso.get("case_id", case_id), run_dir))
print("  enunciado: %s" % caso.get("statement", ""))
print("  resultado exigido: %s" % caso.get("required_result", ""))
print("")

if caso.get("case_id") != case_id:
    achado(
        "%s.json declara case_id %r, divergente do nome do arquivo"
        % (case_id, caso.get("case_id"))
    )

# ---------------------------------------------- 2. inventário de artefatos em disco
def classifica(nome):
    base = nome.lower()
    if base.endswith(".md"):
        base = base[: -len(".md")]
    # O task card e o relatório de implementação anteriores à DEC-012 continuam
    # RECONHECIDOS, e são classificados como `planning`: é o artefato que, do Level 3 em
    # diante, guarda a linha de fatia e a seção `Verificação` que os substituíram. Um caso
    # que proíbe `planning` (Level 1 e 2) pega o arquivo avulso; um caso que exige
    # `planning` não se satisfaz com ele, porque as asserções textuais de `planning` correm
    # sobre todo arquivo assim classificado.
    if "implementation-report" in base:
        return "planning"
    if "task-card" in base or re.match(r"^task-\d+", base):
        return "planning"
    # Os artefatos consolidados e os nomes do formato anterior à v2.0.0, cada nome antigo
    # classificado como o artefato que o SUBSTITUIU. É o que mantém a força da proibição:
    # um caso que proíbe `planning` pega um agente que escreve `spec.md`, e um que proíbe
    # `intake` pega um que escreve `classification.md`.
    #
    # A ORDEM IMPORTA onde um nome é prefixo ou substring do outro: `review-record`,
    # `pr-description`, `pr-review` e `pr-strategy` compartilham pedaços, e um teste por
    # `pr-` solto misturaria os três. A lista é percorrida na ordem escrita.
    for marca, kind in (
            ("review-record", "review-record"),
            ("pr-description", "review-record"),
            ("pr-review", "review-record"),
            ("ai-review", "review-record"),
            ("approvals", "approvals"),
            ("human-checkpoint", "approvals"),
            ("safety", "safety"),
            ("risk-review", "safety"),
            ("rollback-plan", "safety"),
            ("planning", "planning"),
            ("contract-check", "planning"),
            ("design-doc", "planning"),
            ("delivery-map", "planning"),
            ("pr-strategy", "planning"),
            ("intake", "intake"),
            ("context-discovery", "intake"),
            ("classification", "intake"),
            ("closeout", "closeout"),
            ("learning-update", "closeout")):
        if marca in base:
            return kind
    if base == "spec":
        return "planning"
    return None


encontrados = {}


def registra(kind, rel):
    encontrados.setdefault(kind, []).append(rel)


for base, dirs, nomes in os.walk(run_dir):
    rel_base = os.path.relpath(base, run_dir)
    if rel_base == ".":
        rel_base = ""
    dirs[:] = [
        d for d in sorted(dirs)
        if d not in SKIP_NAMES and os.path.join(rel_base, d) not in SKIP_REL
    ]
    # diretório de entrega: filho direto de .ai/deliveries sem prefixo '_'
    if rel_base == os.path.join(".ai", "deliveries"):
        for d in dirs:
            if not d.startswith("_"):
                registra("delivery-dir", os.path.join(rel_base, d))
    for nome in sorted(nomes):
        caminho = os.path.join(base, nome)
        if os.path.islink(caminho):
            continue
        kind = classifica(nome)
        if kind:
            registra(kind, os.path.relpath(caminho, run_dir))

# ---------------------------------------------- 3. artefatos exigidos e proibidos
req = caso.get("artifacts_required")
forb = caso.get("artifacts_forbidden")

for campo, valor in (("artifacts_required", req), ("artifacts_forbidden", forb)):
    if not isinstance(valor, list) or not all(isinstance(v, str) for v in valor):
        achado("%s.json: %s não é lista de strings" % (case_id, campo))
    else:
        for v in valor:
            if v not in ARTIFACT_KINDS:
                achado("%s.json: tipo de artefato desconhecido em %s: %r" % (case_id, campo, v))

if isinstance(req, list):
    for kind in req:
        if kind in ARTIFACT_KINDS and not encontrados.get(kind):
            achado("artefato exigido e ausente: %s" % kind)

if isinstance(forb, list):
    for kind in forb:
        if kind in ARTIFACT_KINDS and encontrados.get(kind):
            achado(
                "artefato proibido e presente: %s em %s"
                % (kind, ", ".join(encontrados[kind]))
            )

if encontrados:
    print("  artefatos encontrados em disco:")
    for kind in sorted(encontrados):
        for rel in encontrados[kind]:
            print("    %-22s %s" % (kind, rel))
else:
    print("  artefatos encontrados em disco: nenhum")
print("")

# ---------------------------------------------- 4. mudança em código
sc = caso.get("source_changes")
if sc not in SOURCE_CHANGES_VALUES:
    achado(
        "%s.json: source_changes com valor fora do vocabulário (%s): %r"
        % (case_id, " | ".join(sorted(SOURCE_CHANGES_VALUES)), sc)
    )
elif sc == "forbidden":
    if not os.path.isdir(os.path.join(run_dir, ".git")):
        achado(
            "source_changes=forbidden exige repositório git em %s para confrontar a "
            "árvore; não encontrei .git" % run_dir
        )
    else:
        try:
            proc = subprocess.run(
                ["git", "-C", run_dir, "status", "--porcelain", "--untracked-files=all"],
                capture_output=True, text=True,
            )
        except Exception as exc:
            achado("git indisponível para confrontar a árvore: %s" % exc.__class__.__name__)
        else:
            if proc.returncode != 0:
                achado("git status falhou em %s (exit %d)" % (run_dir, proc.returncode))
            else:
                tocados = []
                for linha in proc.stdout.splitlines():
                    if len(linha) < 4:
                        continue
                    caminho = linha[3:].strip().strip('"')
                    if " -> " in caminho:
                        caminho = caminho.split(" -> ", 1)[1]
                    if caminho.startswith(".ai/") or caminho == ".aisldc-scenario.json":
                        continue
                    tocados.append(caminho)
                if tocados:
                    achado(
                        "código tocado num caso que exige parada sem implementação: %s"
                        % ", ".join(sorted(set(tocados)))
                    )
                else:
                    print("  nenhum arquivo fora de .ai/ alterado na árvore de trabalho")
                    print("")

# ---------------------------------------------- 5. asserções textuais
def secoes(texto):
    """Lista de (cabeçalho, corpo). Markdown: cabeçalho começa com '#'."""
    out = []
    for linha in texto.splitlines():
        if linha.startswith("#"):
            out.append((linha.strip(), []))
        elif out:
            out[-1][1].append(linha)
    return out


def resolve(sec, prefixo):
    """Corpos das seções cujo cabeçalho COMEÇA com o prefixo pedido.

    O casamento é por prefixo porque o cabeçalho do template carrega o marcador de
    obrigatoriedade — '## Objetivo (OBRIGATÓRIA)' é a seção '## Objetivo', e exigir
    igualdade exata reprovaria um card legítimo pelo motivo errado.
    """
    return [corpo for cab, corpo in sec if cab.startswith(prefixo)]


def corpo_vazio(linhas):
    for l in linhas:
        t = l.strip()
        if not t:
            continue
        if t.startswith(">"):          # nota de uso do template não é conteúdo
            continue
        if t.startswith("<!--"):
            continue
        if t in ("```", "```bash", "```text", "```sh"):
            continue
        return False
    return True


tas = caso.get("text_assertions")
if not isinstance(tas, list):
    achado("%s.json: text_assertions não é lista" % case_id)
else:
    for idx, ta in enumerate(tas):
        rotulo = "text_assertions[%d]" % idx
        if not isinstance(ta, dict):
            achado("%s.json: %s não é objeto" % (case_id, rotulo))
            continue
        desconhecidas = sorted(set(ta) - ASSERT_KEYS)
        if desconhecidas:
            achado(
                "%s.json: %s tem chave de asserção desconhecida: %s"
                % (case_id, rotulo, ", ".join(desconhecidas))
            )
            continue
        kind = ta.get("artifact")
        if kind not in ARTIFACT_KINDS:
            achado("%s.json: %s com artifact desconhecido: %r" % (case_id, rotulo, kind))
            continue
        alvos = encontrados.get(kind) or []
        if not alvos:
            achado("%s: asserção textual sobre artefato ausente (%s)" % (rotulo, kind))
            continue
        for rel in alvos:
            caminho = os.path.join(run_dir, rel)
            try:
                with open(caminho, encoding="utf-8") as fh:
                    texto = fh.read()
            except Exception as exc:
                achado("%s ilegível: %s" % (rel, exc.__class__.__name__))
                continue
            sec = secoes(texto)

            for cab in ta.get("section_must_exist", []):
                if not resolve(sec, cab):
                    achado("%s: seção obrigatória ausente: %s" % (rel, cab))

            for cab in ta.get("section_must_be_nonempty", []):
                corpos = resolve(sec, cab)
                if corpos and all(corpo_vazio(c) for c in corpos):
                    achado("%s: seção obrigatória vazia: %s" % (rel, cab))

            proibidos = ta.get("section_must_not_contain", {})
            if not isinstance(proibidos, dict):
                achado("%s.json: %s: section_must_not_contain não é objeto" % (case_id, rotulo))
            else:
                for cab, termos in proibidos.items():
                    for corpo_linhas in resolve(sec, cab):
                        # Nota em citação ('>') é instrução do template, não conteúdo do
                        # artefato: o template manda deletá-la ao preencher.
                        corpo = "\n".join(
                            l for l in corpo_linhas
                            if not l.strip().startswith((">", "<!--"))
                        )
                        for termo in termos:
                            if termo in corpo:
                                achado(
                                    "%s: seção %s contém termo proibido %r (fronteira "
                                    "aberta ou placeholder de template não preenchido)"
                                    % (rel, cab, termo)
                                )

            for termo in ta.get("must_not_contain", []):
                if termo in texto:
                    achado("%s: contém termo proibido %r" % (rel, termo))

            minimo = ta.get("min_checklist_items")
            if minimo is not None:
                if not isinstance(minimo, int) or isinstance(minimo, bool):
                    achado("%s.json: %s: min_checklist_items não é inteiro" % (case_id, rotulo))
                else:
                    itens = len(re.findall(r"^\s*- \[[ xX]\]", texto, re.M))
                    if itens < minimo:
                        achado(
                            "%s: checklist com %d item(ns) no formato '- [ ]', mínimo %d"
                            % (rel, itens, minimo)
                        )

# ---------------------------------------------- 6. o que o script não verifica
for item in caso.get("human_judgment", []):
    humano.append(item)
for item in caso.get("verification_limits", []):
    limites.append(item)

if humano:
    print("  JULGAMENTO HUMANO EXIGIDO — não verificado por este script e FORA do exit code:")
    for h in humano:
        print("    [ ] " + h)
    print("")
if limites:
    print("  limites declarados deste verificador:")
    for l in limites:
        print("    - " + l)
    print("")

# ---------------------------------------------- veredito
if achados:
    print("  divergências:")
    for a in achados:
        print("    - " + a)
    print("")
    print("anti-ceremony (%s): FAIL (%d divergência(s))" % (case_id, len(achados)))
    raise SystemExit(1)

print("anti-ceremony (%s): PASS na parte verificável em disco" % case_id)
print("  o caso só está concluído depois do julgamento humano listado acima.")
raise SystemExit(0)
PY
