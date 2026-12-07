#!/usr/bin/env bash
# AI SLDC Framework — instalação GLOBAL, travada em tag.
#
# Uso: install-global.sh <tag> [--agents=<lista>]
#
#   <tag>            tag do framework a instalar (ex: v1.0.0). OBRIGATÓRIA.
#   --agents=a,b     sobrepõe a detecção automática. Nome de agente desconhecido falha.
#
# Variáveis de ambiente:
#   AISLDC_SOURCE    repositório git de origem do framework. Padrão: a raiz do repositório
#                    git que contém este script.
#   HOME             raiz do usuário. Respeitada em TODO caminho deste script, e é o que
#                    permite à suíte rodar a instalação global contra um HOME temporário
#                    sem tocar a máquina de quem a roda.
#
# PARA QUEM É ESTE MODO
# Para quem não quer o framework dentro de cada repositório: o payload mora UMA VEZ em
# ~/.ai-sldc-framework/, travado numa tag, e cada agente o alcança por um symlink no
# próprio diretório de convenção. O que continua sendo de cada repositório são
# .ai/context/, .ai/deliveries/ e .ai/skills/local/ — criados por init-project.sh.
#
# OS DOIS MODOS NÃO CONVIVEM NO MESMO REPOSITÓRIO. O guard disso é do init-project.sh,
# porque é ele que roda dentro de um repositório.
#
# NUNCA USA BRANCH. Tag inexistente falha em voz alta. Instalação a partir de branch não é
# reproduzível: dois desenvolvedores "na mesma versão" rodariam código diferente, e o lock
# diria a mesma coisa para os dois.
#
# CAMINHO EXISTENTE QUE NÃO É SYMLINK NUNCA É SOBRESCRITO. O destino do symlink mora dentro
# do diretório de convenção do agente, que é território do usuário: um diretório de verdade
# ali é conteúdo dele, e trocá-lo por um link é perda silenciosa de dado de terceiro.
set -u

die() { echo "erro: $*" >&2; exit 1; }

usage() {
  cat >&2 <<'USG'
uso: install-global.sh <tag> [--agents=<lista>]

  <tag>          tag do framework a instalar (ex: v1.0.0). Obrigatória.
  --agents=a,b   sobrepõe a detecção automática pelos diretórios de convenção.

variáveis de ambiente:
  AISLDC_SOURCE  repositório git de origem. Padrão: a raiz do repositório git
                 que contém este script.
USG
  exit 1
}

# ------------------------------------------------------------------ tabela de agentes
# Linha por agente: <nome>|<diretorio de convenção, relativo a $HOME>|<arquivo de convenção>
#
# ESTA TABELA É O ÚNICO LUGAR A ESTENDER. Acrescentar agente é acrescentar uma linha — e
# NÃO escrever uma segunda representação da governança: o bloco gerenciado é um só, vem de
# stubs/AGENTS.global.stub.md, e o que varia por agente é o caminho do symlink.
#
# N representações da mesma governança driftam. É por isso que não existe adaptador por
# plataforma neste framework: o arquivo de convenção do agente JÁ É o adaptador.
AGENT_TABLE="
claude|.claude|CLAUDE.md
codex|.codex|AGENTS.md
"

SYMLINK_NAME="ai-sldc-framework"
MARKER_START='<!-- aisldc:managed:start -->'
MARKER_END='<!-- aisldc:managed:end -->'
GLOBAL_ROOT_TOKEN='<aisldc-global-root>'
STUB_REL="stubs/AGENTS.global.stub.md"

TAG=""
AGENTS_OPT=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --agents=*) AGENTS_OPT="${1#--agents=}"; shift ;;
    --agents) shift; [ "$#" -gt 0 ] || usage; AGENTS_OPT="$1"; shift ;;
    -h|--help) usage ;;
    -*) die "argumento desconhecido: $1" ;;
    *) if [ -z "$TAG" ]; then TAG="$1"; shift; else usage; fi ;;
  esac
done
[ -n "$TAG" ] || usage

[ -n "${HOME:-}" ] || die "HOME não está definida"
GLOBAL_DIR="$HOME/.ai-sldc-framework"
PAYLOAD_DIR="$GLOBAL_DIR/framework"
LOCK="$GLOBAL_DIR/.global-install.lock"

echo "AI SLDC Framework — instalação global de $TAG em $GLOBAL_DIR"

# --------------------------------------------------------------------- 1. origem
SOURCE="${AISLDC_SOURCE:-}"
if [ -z "$SOURCE" ]; then
  SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
  SOURCE="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null)" \
    || die "AISLDC_SOURCE não definida e $SCRIPT_DIR não está em repositório git"
fi

# ------------------------------------------------- 2. versão anterior, lida do lock
PREV_VERSION="none"
PREV_AGENTS=""
if [ -f "$LOCK" ]; then
  PREV_VERSION="$(python3 - "$LOCK" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as fh:
    data = json.load(fh)
if not isinstance(data, dict):
    raise SystemExit("lock global não é objeto JSON")
v = data.get("version")
if not isinstance(v, str) or not v:
    raise SystemExit("lock global sem campo version")
print(v)
PY
)" || die "$LOCK ilegível. Conserte ou remova o lock antes do upgrade."
  PREV_AGENTS="$(python3 - "$LOCK" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
a = data.get("agents")
print(",".join(a) if isinstance(a, list) else "")
PY
)" || PREV_AGENTS=""
fi

# -------------------------------------- 3. clone ou atualização, e CHECKOUT DA TAG
mkdir -p "$GLOBAL_DIR" || die "não foi possível criar $GLOBAL_DIR"

GIT="git -c advice.detachedHead=false"

if [ ! -d "$GLOBAL_DIR/.git" ]; then
  # Diretório não-vazio que não é clone: NUNCA sobrescrevo. O lock pode estar lá de uma
  # instalação cujo clone alguém removeu à mão, e ele não conta como conteúdo.
  resto="$(ls -A "$GLOBAL_DIR" 2>/dev/null | grep -v '^\.global-install\.lock$' || true)"
  [ -z "$resto" ] || die "$GLOBAL_DIR existe, não é um clone git e não está vazio. Nunca
       sobrescrevo: mova-o ou remova-o à mão e rode de novo."
  echo "  inicializando o clone em $GLOBAL_DIR"
  $GIT init --quiet "$GLOBAL_DIR" >/dev/null 2>&1 \
    || die "git init falhou em $GLOBAL_DIR"
else
  echo "  atualizando o clone existente"
fi

$GIT -C "$GLOBAL_DIR" remote set-url origin "$SOURCE" 2>/dev/null \
  || $GIT -C "$GLOBAL_DIR" remote add origin "$SOURCE" \
  || die "não foi possível apontar o remoto para $SOURCE"
$GIT -C "$GLOBAL_DIR" fetch --quiet --tags --force origin \
  || die "git fetch --tags falhou contra $SOURCE"

# A tag tem de EXISTIR, e tem de ser tag — nunca branch. `refs/tags/<tag>` não casa com
# branch nenhum, então um nome de branch passado aqui falha em voz alta em vez de instalar
# um ponto móvel do histórico.
$GIT -C "$GLOBAL_DIR" rev-parse --verify --quiet "refs/tags/$TAG^{commit}" >/dev/null \
  || die "a tag $TAG não existe em $SOURCE. Instalação global é travada em TAG, nunca em
       branch: confira o nome com 'git ls-remote --tags $SOURCE'."

$GIT -C "$GLOBAL_DIR" checkout --quiet --force "refs/tags/$TAG" \
  || die "não foi possível fazer checkout da tag $TAG"
echo "  payload: $PAYLOAD_DIR @ $TAG"

[ -d "$PAYLOAD_DIR" ] || die "o payload não existe na tag $TAG: $PAYLOAD_DIR"
[ -f "$GLOBAL_DIR/$STUB_REL" ] || die "stub ausente na tag $TAG: $STUB_REL"

# ---------------------------------------------------- 4. agentes: detecção ou --agents
conhecidos() { printf '%s\n' "$AGENT_TABLE" | awk 'NF' | cut -d'|' -f1; }
linha_do_agente() { printf '%s\n' "$AGENT_TABLE" | awk -F'|' -v n="$1" 'NF && $1==n {print; exit}'; }

AGENTS=""
if [ -n "$AGENTS_OPT" ]; then
  for nome in $(printf '%s' "$AGENTS_OPT" | tr ',' ' '); do
    [ -n "$(linha_do_agente "$nome")" ] \
      || die "agente desconhecido: $nome. Conhecidos: $(conhecidos | tr '\n' ' ')"
    AGENTS="$AGENTS $nome"
  done
  echo "  agentes (--agents): $AGENTS"
else
  for nome in $(conhecidos); do
    dir="$(linha_do_agente "$nome" | cut -d'|' -f2)"
    [ -d "$HOME/$dir" ] && AGENTS="$AGENTS $nome"
  done
  if [ -z "$AGENTS" ]; then
    procurei="$(printf '%s\n' "$AGENT_TABLE" | awk -F'|' 'NF {printf "%s ", $2}')"
    die "nenhum diretório de convenção de agente encontrado em \$HOME (procurei: $procurei).
       O payload FOI instalado em $PAYLOAD_DIR; o que não aconteceu foi o symlink e o bloco
       gerenciado. Rode de novo com --agents=<nome> para forçar, ou crie o diretório de
       convenção do seu agente primeiro. Conhecidos: $(conhecidos | tr '\n' ' ')"
  fi
  echo "  agentes detectados: $AGENTS"
fi

# ------------------------------------- 5. por agente: symlink + bloco gerenciado
AGENTS_OK=""
QUEBRADOS=""
for nome in $AGENTS; do
  linha="$(linha_do_agente "$nome")"
  dir_rel="$(printf '%s' "$linha" | cut -d'|' -f2)"
  conv_rel="$(printf '%s' "$linha" | cut -d'|' -f3)"
  dir_abs="$HOME/$dir_rel"
  link_abs="$dir_abs/$SYMLINK_NAME"
  conv_abs="$dir_abs/$conv_rel"

  mkdir -p "$dir_abs" || die "não foi possível criar $dir_rel"

  if [ -L "$link_abs" ]; then
    atual="$(readlink "$link_abs")"
    if [ "$atual" = "$PAYLOAD_DIR" ]; then
      echo "  symlink já correto: $dir_rel/$SYMLINK_NAME -> $PAYLOAD_DIR"
    else
      rm -f "$link_abs" || die "não foi possível substituir o symlink $dir_rel/$SYMLINK_NAME"
      ln -s "$PAYLOAD_DIR" "$link_abs" || die "não foi possível criar o symlink em $dir_rel"
      echo "  symlink reapontado: $dir_rel/$SYMLINK_NAME -> $PAYLOAD_DIR (era $atual)"
    fi
  elif [ -e "$link_abs" ]; then
    # NUNCA sobrescreve. Um diretório ou arquivo de verdade neste caminho é conteúdo do
    # usuário, e trocá-lo por um link é perda silenciosa de dado de terceiro.
    die "$dir_rel/$SYMLINK_NAME existe e NÃO é um symlink. Nunca sobrescrevo um caminho
       real: mova-o ou remova-o à mão e rode de novo. Nada foi alterado para o agente
       '$nome'."
  else
    ln -s "$PAYLOAD_DIR" "$link_abs" || die "não foi possível criar o symlink em $dir_rel"
    echo "  symlink criado: $dir_rel/$SYMLINK_NAME -> $PAYLOAD_DIR"
  fi

  # Exit 3 do bloco abaixo significa "arquivo de convenção com bloco gerenciado QUEBRADO":
  # ele é PRESERVADO sem alteração, com aviso. Isso NÃO aborta a instalação dos outros
  # agentes — abortar aqui deixaria o conjunto pela metade, com symlink criado para alguns e
  # não para outros, e o lock dizendo uma coisa que o disco não diz. É o mesmo tratamento do
  # install.sh por-repo.
  CONV_RC=0
  python3 - "$conv_abs" "$GLOBAL_DIR/$STUB_REL" "$HOME/$dir_rel/$SYMLINK_NAME" "$nome" \
    "$MARKER_START" "$MARKER_END" "$GLOBAL_ROOT_TOKEN" <<'PY' || CONV_RC=$?
import os, sys

conv, stub_path, raiz, nome, START, END, TOKEN = sys.argv[1:8]

with open(stub_path, encoding="utf-8") as fh:
    stub = fh.read()
s_i, e_i = stub.find(START), stub.find(END)
if s_i == -1 or e_i == -1 or e_i < s_i:
    print("erro: stub global sem bloco aisldc:managed íntegro", file=sys.stderr)
    raise SystemExit(1)

# O bloco é UM, e vem do stub. O que varia por agente é o caminho da raiz — substituído
# aqui, num lugar só. Duas cópias do bloco em dois arquivos de convenção driftariam na
# primeira mudança de governança, e nenhum check veria.
managed = stub[s_i:e_i + len(END)].replace(TOKEN, raiz)

cabecalho = (
    "# Convenção global — AI SLDC Framework (modo global)\n"
    "\n"
    "Este arquivo é a convenção global do agente `%s`. O bloco abaixo é gerido pelo\n"
    "`install-global.sh`; tudo fora dele é seu.\n"
    "\n" % nome
)

if not os.path.exists(conv):
    with open(conv, "w", encoding="utf-8") as fh:
        fh.write(cabecalho + managed + "\n")
    print("  criado (convenção global): %s" % os.path.basename(conv))
    raise SystemExit(0)

with open(conv, encoding="utf-8") as fh:
    atual = fh.read()

t_s, t_e = atual.find(START), atual.find(END)
if t_s == -1 and t_e == -1:
    # Arquivo de convenção que já existe e NUNCA foi gerido: o bloco é ACRESCENTADO ao
    # final, e nada do que estava lá é tocado. O arquivo é do usuário.
    with open(conv, "w", encoding="utf-8") as fh:
        fh.write(atual.rstrip("\n") + "\n\n" + managed + "\n")
    print("  bloco gerenciado acrescentado: %s" % os.path.basename(conv))
    raise SystemExit(0)
if t_s == -1 or t_e == -1 or t_e < t_s:
    faltando = []
    if t_s == -1:
        faltando.append(START)
    if t_e == -1:
        faltando.append(END)
    if not faltando:
        faltando.append("marcadores fora de ordem (end antes de start)")
    print("aviso: %s tem bloco gerenciado QUEBRADO: %s"
          % (conv, ", ".join(faltando)), file=sys.stderr)
    print("aviso: %s NÃO foi alterado. Reinsira os dois marcadores e rode de novo."
          % conv, file=sys.stderr)
    raise SystemExit(3)

novo = atual[:t_s] + managed + atual[t_e + len(END):]
if novo == atual:
    print("  bloco gerenciado já atualizado: %s" % os.path.basename(conv))
else:
    with open(conv, "w", encoding="utf-8") as fh:
        fh.write(novo)
    print("  bloco gerenciado atualizado: %s" % os.path.basename(conv))
PY
  case "$CONV_RC" in
    0) ;;
    3) echo "  $conv_rel preservado sem atualização do bloco gerenciado."
       QUEBRADOS="$QUEBRADOS $nome" ;;
    *) die "falha ao tratar $conv_rel do agente $nome" ;;
  esac
  AGENTS_OK="$AGENTS_OK $nome"
done

if [ -n "$QUEBRADOS" ]; then
  echo ""
  echo "aviso: arquivo de convenção com bloco gerenciado quebrado, PRESERVADO sem" >&2
  echo "aviso: alteração, nos agentes:$QUEBRADOS" >&2
  echo "aviso: reinsira os dois marcadores do bloco aisldc:managed e rode de novo." >&2
fi

# --------------------------------------------------------------------- 6. lock global
python3 - "$LOCK" "$TAG" "$SOURCE" "$PREV_VERSION" "$AGENTS_OK" <<'PY' \
  || die "não foi possível gravar $LOCK"
import datetime, json, sys

path, tag, source, prev, agentes = sys.argv[1:6]
lock = {
    "version": tag,
    "installed_at": datetime.datetime.now(datetime.timezone.utc)
    .strftime("%Y-%m-%dT%H:%M:%SZ"),
    "source": source,
    "previous_version": prev,
    "agents": sorted(set(agentes.split())),
    "mode": "global",
}
with open(path, "w", encoding="utf-8") as fh:
    json.dump(lock, fh, ensure_ascii=False, indent=2, sort_keys=True)
    fh.write("\n")
PY
echo "  lock: ${LOCK#$HOME/} ($PREV_VERSION -> $TAG · agentes:$AGENTS_OK)"

echo ""
echo "instalação global concluída: $TAG"
echo ""
echo "Em cada repositório que vai usar o framework, rode na raiz dele:"
echo "  bash $GLOBAL_DIR/init-project.sh"
exit 0
