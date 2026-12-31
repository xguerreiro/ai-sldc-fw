#!/usr/bin/env bash
# AI SLDC Framework — suíte de instalação contra repositório cobaia real.
#
# Uso: checks/install-fixture.sh [--root <caminho-do-framework>]
#
# 8 passos. O resultado é o exit code: 0 todos verdes, 1 com a lista do que falhou.
# Nada aqui é avaliado por inspeção visual de saída.
#
# O passo 6 é o único jeito de evitar um defeito real de framework anterior: o
# instalador bloqueava por um arquivo de auditoria em _archive/, tornando o
# repositório permanentemente não-atualizável.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$(cd "$1" && pwd -P)"; shift ;;
    -h|--help) echo "uso: install-fixture.sh [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

TAG="v0.0.0-test"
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
GIT="git -c gc.auto=0 -c maintenance.auto=false -c user.name=aisldc-fixture -c user.email=fixture@aisldc.invalid -c commit.gpgsign=false -c tag.gpgsign=false -c init.defaultBranch=main -c advice.detachedHead=false"

TMPROOT="$(mktemp -d 2>/dev/null)" || { echo "erro: mktemp falhou" >&2; exit 1; }
SRC="$TMPROOT/source"
TGT="$TMPROOT/target"
LOG="$TMPROOT/install.log"

cleanup() { [ -n "${TMPROOT:-}" ] && [ -d "$TMPROOT" ] && rm -rf "$TMPROOT"; return 0; }
trap cleanup EXIT

FAILS=0
ok()   { echo "    ok: $1"; }
fail() { echo "    FALHOU: $1"; FAILS=$((FAILS + 1)); }
check() { if [ "$1" = "0" ]; then ok "$2"; else fail "$2"; fi; }

assert_file()    { if [ -f "$TGT/$1" ]; then ok "existe: $1"; else fail "ausente: $1"; fi; }
assert_dir()     { if [ -d "$TGT/$1" ]; then ok "existe: $1/"; else fail "ausente: $1/"; fi; }
assert_absent()  { if [ -e "$TGT/$1" ]; then fail "deveria estar ausente: $1"; else ok "ausente como esperado: $1"; fi; }
assert_grep()    { if grep -qF "$2" "$TGT/$1" 2>/dev/null; then ok "$3"; else fail "$3"; fi; }
assert_nogrep()  { if grep -qF "$2" "$TGT/$1" 2>/dev/null; then fail "$3"; else ok "$3"; fi; }
assert_log()     { if grep -qF "$1" "$LOG"; then ok "$2"; else fail "$2 (saída do instalador não contém: $1)"; fi; }

INSTALL_RC=0
run_install() {
  ( cd "$TGT" && AISLDC_SOURCE="$SRC" bash "$ROOT/install.sh" "$TAG" ) >"$LOG" 2>&1
  INSTALL_RC=$?
}
assert_rc() {
  if [ "$INSTALL_RC" = "$1" ]; then
    ok "install.sh exit $1"
  else
    fail "install.sh exit esperado $1, obtido $INSTALL_RC"
    echo "----- saída do instalador -----"; cat "$LOG"; echo "-------------------------------"
  fi
}

commit_tudo() {
  $GIT -C "$TGT" add -A >/dev/null 2>&1
  $GIT -C "$TGT" commit -q -m "$1" >/dev/null 2>&1 || true
}

SENT_CTX="SENTINELA-CONTEXTO-LOCAL"
SENT_LOCAL="SENTINELA-SECAO-LOCAL-AGENTS"
SENT_BLOCO="SENTINELA-DENTRO-DO-BLOCO-GERENCIADO"
SENT_SKILL="SENTINELA-SKILL-LOCAL-DO-REPOSITORIO"

echo "install-fixture — framework em $ROOT"
echo ""

# ---------------------------------------------------------------- passo 1
echo "passo 1 — repositório de origem com tag e cobaia em diretório temporário"
mkdir -p "$SRC" "$TGT" || exit 1

( cd "$ROOT" && tar -cf - --exclude=./.git . ) | ( cd "$SRC" && tar -xf - )
if [ -d "$SRC/.git" ]; then rm -rf "$SRC/.git"; fi
check $([ -f "$SRC/install.sh" ] && echo 0 || echo 1) "árvore do framework copiada para origem temporária"
$GIT -C "$SRC" init -q >/dev/null 2>&1
$GIT -C "$SRC" add -A >/dev/null 2>&1
$GIT -C "$SRC" commit -q -m "origem sintética do fixture" >/dev/null 2>&1
$GIT -C "$SRC" tag -a "$TAG" -m "tag sintética do fixture" >/dev/null 2>&1
tipo="$(git -C "$SRC" cat-file -t "refs/tags/$TAG" 2>/dev/null)"
check $([ "$tipo" = "tag" ] && echo 0 || echo 1) "origem tem a tag anotada $TAG"

cp -R "$ROOT/fixtures/repo-cobaia/." "$TGT/"
$GIT -C "$TGT" init -q >/dev/null 2>&1
commit_tudo "repo-cobaia inicial"
check $([ -d "$TGT/.git" ] && echo 0 || echo 1) "cobaia inicializada como repositório git"
assert_absent ".ai"
assert_absent "AGENTS.md"
echo ""

# ---------------------------------------------------------------- passo 2
echo "passo 2 — primeira instalação"
run_install
assert_rc 0
echo ""

# ---------------------------------------------------------------- passo 3
echo "passo 3 — verificação da primeira instalação"
assert_dir  ".ai/agent"
assert_dir  ".ai/commands"
assert_dir  ".ai/lint"
assert_dir  ".ai/skills"
assert_dir  ".ai/templates"
assert_dir  ".ai/context"
assert_dir  ".ai/deliveries"
assert_dir  ".ai/skills/local"
assert_dir  ".ai/docs"
assert_file ".ai/agent/registry.md"
assert_file ".ai/agent/delivery-router.md"
assert_file ".ai/agent/level-policy.md"
assert_file ".ai/agent/context-loading-policy.md"
assert_file ".ai/skills/delivery-router.md"
assert_file ".ai/commands/start-change.md"
assert_file ".ai/lint/validate.sh"
assert_file ".ai/context/README.md"
assert_file ".ai/deliveries/README.md"
# O índice do slot de skills do time. As três peças do mecanismo são indivisíveis: o
# MANIFEST o declara classe REPOSITÓRIO, o instalador o cria do stub, e a política de
# carregamento manda verificá-lo em cada etapa. Sem esta asserção a terceira peça aponta
# para um arquivo que pode nunca ter sido criado, e a verificação da política fica sempre
# negativa sem nada acusar.
assert_file ".ai/skills/local/INDEX.md"
assert_grep ".ai/skills/local/INDEX.md" "nem sobrepõem gate" \
            "INDEX.md do slot local traz a regra anti-sobreposição"
# Documentação de FUNCIONAMENTO, classe FRAMEWORK. Ela não é carregada por padrão em
# nenhuma intenção — e é por isso que a ausência dela passaria desapercebida
# indefinidamente se nada a olhasse.
assert_file ".ai/docs/GUIA.md"
assert_file ".ai/docs/REFERENCIA.md"
assert_file ".ai/docs/PROBLEMAS.md"
assert_file ".ai/framework.lock"
assert_absent ".ai/lint/validate-source.sh"
assert_file "AGENTS.md"
assert_grep "AGENTS.md" "<!-- aisldc:managed:start -->" "AGENTS.md tem o marcador de abertura"
assert_grep "AGENTS.md" "<!-- aisldc:managed:end -->"   "AGENTS.md tem o marcador de fechamento"
assert_grep "AGENTS.md" "Hierarquia de autoridade"      "AGENTS.md criado a partir do stub"
assert_grep "AGENTS.md" "## Intenção → arquivo a carregar" "AGENTS.md traz o núcleo (DEC-012, parte 1)"
assert_nogrep "AGENTS.md" "<nome-do-repositorio>"       "placeholder do nome do repositório substituído"
assert_grep "AGENTS.md" "<3 frases:"                    "placeholders das seções locais preservados"

if python3 - "$TGT/.ai/framework.lock" "$TAG" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as fh:
    lock = json.load(fh)
faltando = [k for k in ("version", "installed_at", "source", "previous_version") if k not in lock]
if faltando:
    raise SystemExit("lock sem campos: %s" % ", ".join(faltando))
if lock["version"] != sys.argv[2]:
    raise SystemExit("lock.version = %r, esperado %r" % (lock["version"], sys.argv[2]))
if lock["previous_version"] != "none":
    raise SystemExit("lock.previous_version = %r na primeira instalação" % lock["previous_version"])
import re
if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", lock["installed_at"]):
    raise SystemExit("installed_at fora de ISO 8601 UTC: %r" % lock["installed_at"])
PY
then ok "lock com version, installed_at (ISO 8601 UTC), source e previous_version"
else fail "lock malformado"
fi

if ( cd "$TGT" && bash .ai/lint/validate.sh --install-check ) >"$TMPROOT/ic.log" 2>&1
then ok "install-check verde no alvo instalado"
else fail "install-check reprovou"; cat "$TMPROOT/ic.log"
fi
echo ""

# ---------------------------------------------------------------- passo 4
echo "passo 4 — escrita local: arquivo em .ai/context/, skill local e seção local do AGENTS.md"
printf '# Padrão local\n\n%s\n' "$SENT_CTX" > "$TGT/.ai/context/padrao-local.md"
# .ai/skills/local é classe REPOSITÓRIO morando DENTRO de .ai/skills, que é classe
# FRAMEWORK e é sobrescrito por rm -rf + cp. Esta é a sentinela que falsifica a
# preservação: sem a lista FRAMEWORK_PRESERVE do install.sh, o upgrade apaga este arquivo
# e o passo 5 reprova.
printf '# Skill local\n\n%s\n' "$SENT_SKILL" > "$TGT/.ai/skills/local/skill-local.md"
# O INDEX.md é criado do stub pelo instalador E É DO TIME a partir daí: a linha que o time
# escreve nele tem de sobreviver ao upgrade como qualquer outro conteúdo local. Sem esta
# sentinela, um instalador que recriasse o índice "para atualizar o formato" apagaria o
# índice de skills do time e nada acusaria.
printf '\n| `deploy-da-casa` | `deploy.md` | `%s` |\n' "$SENT_SKILL" \
  >> "$TGT/.ai/skills/local/INDEX.md"
python3 - "$TGT/AGENTS.md" "$SENT_LOCAL" <<'PY'
import sys
path, sentinela = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as fh:
    texto = fh.read()
alvo = "## Sobre este repositório\n"
i = texto.index(alvo) + len(alvo)
texto = texto[:i] + "\n" + sentinela + "\n" + texto[i:]
with open(path, "w", encoding="utf-8") as fh:
    fh.write(texto)
PY
check $? "seção local do AGENTS.md editada"
assert_grep ".ai/context/padrao-local.md" "$SENT_CTX" "arquivo de contexto local escrito"
assert_grep ".ai/skills/local/skill-local.md" "$SENT_SKILL" "skill local escrita"
assert_grep ".ai/skills/local/INDEX.md" "$SENT_SKILL" "linha do time escrita no INDEX.md"
commit_tudo "conteúdo local do repositório filho"
echo ""

# ---------------------------------------------------------------- passo 5
echo "passo 5 — idempotência e atualização cirúrgica do bloco gerenciado"
run_install
assert_rc 0
assert_grep ".ai/context/padrao-local.md" "$SENT_CTX" "arquivo de contexto sobreviveu ao upgrade"
assert_grep ".ai/skills/local/skill-local.md" "$SENT_SKILL" "skill local sobreviveu à sobrescrita de .ai/skills"
assert_grep ".ai/skills/local/INDEX.md" "$SENT_SKILL" "linha do time no INDEX.md sobreviveu ao upgrade"
assert_grep "AGENTS.md" "$SENT_LOCAL" "seção local do AGENTS.md sobreviveu ao upgrade"
assert_log "skip (repositório): .ai/context/README.md" "caminho REPOSITÓRIO reportado como skip"
assert_log "skip (repositório): .ai/skills/local/INDEX.md" "INDEX.md do slot local reportado como skip no upgrade"
assert_log "preservado (repositório): .ai/skills/local" "instalador reportou a preservação de .ai/skills/local"

sujos="$( $GIT -C "$TGT" status --porcelain )"
inesperados="$(printf '%s\n' "$sujos" | sed 's/^...//' | grep -v '^\.ai/framework\.lock$' | grep -v '^$' || true)"
if [ -z "$inesperados" ]; then
  ok "segunda execução não produz diff além de .ai/framework.lock"
else
  fail "segunda execução alterou mais que o lock: $(printf '%s' "$inesperados" | tr '\n' ' ')"
fi
commit_tudo "lock da segunda instalação"

python3 - "$TGT/AGENTS.md" "$SENT_BLOCO" <<'PY'
import sys
path, sentinela = sys.argv[1], sys.argv[2]
START = "<!-- aisldc:managed:start -->"
with open(path, encoding="utf-8") as fh:
    texto = fh.read()
i = texto.index(START) + len(START)
texto = texto[:i] + "\n" + sentinela + "\n" + texto[i:]
with open(path, "w", encoding="utf-8") as fh:
    fh.write(texto)
PY
check $? "linha estranha injetada dentro do bloco gerenciado"
commit_tudo "bloco gerenciado adulterado"
run_install
assert_rc 0
assert_nogrep "AGENTS.md" "$SENT_BLOCO" "bloco gerenciado foi atualizado (linha estranha removida)"
assert_grep   "AGENTS.md" "$SENT_LOCAL" "seção local intacta após atualização do bloco"
assert_grep   ".ai/context/padrao-local.md" "$SENT_CTX" "arquivo de contexto intacto após atualização do bloco"
assert_log "bloco gerenciado atualizado: AGENTS.md" "instalador reportou atualização do bloco"
commit_tudo "bloco gerenciado restaurado"
echo ""

# ---------------------------------------------------------------- passo 6
echo "passo 6 — guard de entrega ativa, e _archive como não-entrega"
mkdir -p "$TGT/.ai/deliveries/FEATURE-001"
cat > "$TGT/.ai/deliveries/FEATURE-001/delivery-state.json" <<'JSON'
{
  "schema_version": "2.0",
  "delivery_id": "FEATURE-001",
  "final_status": null
}
JSON
commit_tudo "entrega ativa"
run_install
assert_rc 1
assert_log ".ai/deliveries/FEATURE-001/delivery-state.json" "mensagem de bloqueio nomeia o arquivo de estado"
assert_log "bloqueado por entrega ativa" "mensagem de bloqueio é explícita"

mkdir -p "$TGT/.ai/deliveries/_archive"
mv "$TGT/.ai/deliveries/FEATURE-001" "$TGT/.ai/deliveries/_archive/FEATURE-001"
commit_tudo "entrega arquivada"
run_install
assert_rc 0
assert_file ".ai/deliveries/_archive/FEATURE-001/delivery-state.json"
commit_tudo "lock pos-arquivamento"
echo ""

# ---------------------------------------------------------------- passo 7
echo "passo 7 — estado em formato não-JSON bloqueia NOS DOIS LADOS"
# Na origem isto era AVISO no instalador e SILÊNCIO no lint: uma entrega que o lint não lia
# e sobre a qual dizia OK. Aqui o instalador recusa E a regra state-canonical-location
# emite erro, e as duas metades são aferidas por exit code.
mkdir -p "$TGT/.ai/deliveries/FEATURE-002"
cat > "$TGT/.ai/deliveries/FEATURE-002/delivery-state.md" <<'MD'
# Estado da entrega FEATURE-002

- status: IMPLEMENTING_TASK
- level: 3

Formato ERRADO: a instância do estado é delivery-state.json.
MD
commit_tudo "estado em markdown"
run_install
assert_rc 1
assert_log ".ai/deliveries/FEATURE-002/delivery-state.md" "instalador nomeia o estado em formato errado"
assert_log "estado em formato não-JSON" "instalador diz por que bloqueou"

if ( cd "$TGT" && python3 .ai/lint/check-artifacts.py --root "$TGT" --severity erro ) \
     >"$TMPROOT/md.log" 2>&1
then
  fail "lint aceitou estado em formato não-JSON (na origem era silêncio no lint)"
else
  if grep -qF "state-canonical-location" "$TMPROOT/md.log" \
     && grep -qF "estado em formato não-JSON" "$TMPROOT/md.log"
  then ok "lint emite state-canonical-location nomeando o formato errado"
  else fail "lint reprovou, mas NÃO por state-canonical-location"; cat "$TMPROOT/md.log"
  fi
fi

rm -rf "$TGT/.ai/deliveries/FEATURE-002"
commit_tudo "estado em markdown removido"
run_install
assert_rc 0
commit_tudo "lock pos-remocao do estado em markdown"
echo ""

# ---------------------------------------------------------------- passo 8
echo "passo 8 — marcador ausente: aviso explícito, sem sobrescrita"
python3 - "$TGT/AGENTS.md" <<'PY'
import sys
path = sys.argv[1]
with open(path, encoding="utf-8") as fh:
    linhas = fh.read().splitlines(True)
alvo = ("aisldc" ":managed:start", "aisldc" ":managed:end")
linhas = [l for l in linhas if not any(a in l for a in alvo)]
with open(path, "w", encoding="utf-8") as fh:
    fh.write("".join(linhas))
PY
check $? "marcadores removidos do AGENTS.md do alvo"
commit_tudo "AGENTS.md sem marcadores"
run_install
assert_log "aviso: AGENTS.md existe mas o bloco gerenciado não foi encontrado" "aviso explícito de marcador ausente"
assert_log "aviso: AGENTS.md NÃO foi alterado" "aviso diz que o arquivo foi preservado"
assert_grep   "AGENTS.md" "$SENT_LOCAL" "seção local do AGENTS.md preservada (sem sobrescrita)"
assert_nogrep "AGENTS.md" "<!-- aisldc:managed:start -->" "instalador não reinseriu o bloco por conta própria"
# Com AGENTS.md sem bloco gerenciado o repositório filho fica sem governança: o
# install-check trata isso como ERRO (classe HÍBRIDO, não REPOSITÓRIO) e a instalação
# falha. Aviso no tratamento do arquivo, erro no veredito — fail-closed.
assert_rc 1
assert_log "AGENTS.md sem o marcador de abertura" "install-check acusa o marcador ausente como erro"
echo ""

# ---------------------------------------------------------------- veredito
echo "install-fixture: 8 passos executados · falhas: $FAILS"
if [ "$FAILS" -eq 0 ]; then
  echo "install-fixture: PASS"
  exit 0
fi
echo "install-fixture: FAIL"
exit 1
