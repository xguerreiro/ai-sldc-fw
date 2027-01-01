#!/usr/bin/env bash
# AI SLDC Framework — suíte adversarial dos checks de FONTE.
#
# Uso: checks/selftest-source.sh [--root <caminho>]
#
# POR QUE ESTE EXECUTOR EXISTE. O `selftest-artifacts.py` é a suíte adversarial do MOTOR:
# ele monta artefatos num temp e confronta `check-artifacts.py`. Os checks do repositório
# CENTRAL — os 14 de `framework/lint/validate-source.sh`
, os de `check-examples.sh` e os
# passos de `sanity-central.sh` — nunca tiveram suíte nenhuma. A consequência foi medida:
# o achado nº 1 da F3 (catálogo lido com `json.load` puro, chave duplicada resolvida em
# silêncio) ficou ABERTO da F3 à v1.0.0 com a justificativa, escrita no HANDOFF, de que
# "a trava exigiria caso falsificante, e o check 5 não tem mecanismo de fixture de
# catálogo". O defeito sobreviveu seis versões por falta de aparato, não por falta de
# conserto: o conserto era de seis linhas.
#
# CONTRATO, herdado do `selftest-artifacts.py` e não renegociado aqui:
#
#   1. ASSERT POR FRAGMENTO DA MENSAGEM **E** POR EXIT CODE. Nunca pelo exit code
#      sozinho: um check qualquer reprovando por outro motivo faria o caso passar sem que
#      o defeito-alvo fosse detectado — a classe de falso resultado que custou SETE casos
#      na construção da suíte do motor.
#
#      Cada chamada ao `validate-source.sh` usa `--only` com o check sob teste. Isso
#      tira do caminho o check 4 (`LATEST` == topo do CHANGELOG == tag anotada), que
#      reprovaria em todo clone sem `.git`, e o check 6, que roda a suíte do motor inteira:
#      a metade "exit code" do `assert_reprova` passa a medir só o check sob teste.
#   2. DOIS TIPOS DE CASO, ambos obrigatórios: falsificante (o check TEM de reprovar) e
#      legítimo (a árvore conforme que ele NÃO pode reprovar — prova de ausência de
#      falso-positivo).
#   3. A ÁRVORE REAL NUNCA É MUTADA. Cada caso roda sobre um CLONE descartável, e o passo
#      final confronta a árvore real contra o clone de controle com `diff -r`. Na F2 as
#      sete provas de mutação deliberada foram feitas assim e `diff -r` confirmou; aqui o
#      confronto é parte do executor, não disciplina de quem roda. `.claude/` fica fora do
#      clone e do confronto: é onde os worktrees e o estado das sessões de agente vivem, e
#      uma sessão que trabalha ali enquanto a suíte roda não é mutação da árvore.
#
# LIMITE DECLARADO — cobertura. Esta suíte nasce cobrindo UM defeito-alvo: o leitor do
# catálogo (`checks/catalog-reader.py`) e os quatro sítios que o chamam. Ela NÃO cobre os
# outros checks de fonte, e não finge cobrir: o passo 5 imprime o que está e o que não
# está coberto. Quem acrescentar check de fonte com caso falsificante acrescenta aqui.
set -u

ROOT="$(pwd -P)"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$1"; shift ;;
    -h|--help) echo "uso: selftest-source.sh [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done
[ -d "$ROOT" ] || { echo "erro: --root não é diretório: $ROOT" >&2; exit 1; }
ROOT="$(cd "$ROOT" && pwd -P)"

echo "selftest-source.sh em $ROOT"
FALHAS=0
CASOS=0

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

LEITOR_REL="checks/catalog-reader.py"
CATALOGO_REL="framework/lint/rules.yaml"

# ------------------------------------------------------------------ util
falha() {
  echo "    FALHA: $*"
  FALHAS=$((FALHAS + 1))
}

ok() {
  echo "    ok: $*"
}

# Clona a árvore SEM .git (nenhum caso desta suíte depende de histórico, e copiar .git
# multiplica o tempo por caso sem comprar asserção nenhuma).
clonar() {
  local destino="$1"
  mkdir -p "$destino"
  (cd "$ROOT" && tar cf - --exclude='./.git' --exclude='./.claude' --exclude='./__pycache__' \
      --exclude='*/__pycache__' .) | (cd "$destino" && tar xf -)
}

# assert_reprova <rotulo> <fragmento> <comando...>
# Exige exit != 0 E o fragmento na saída. Os dois, sempre.
assert_reprova() {
  local rotulo="$1"; shift
  local fragmento="$1"; shift
  CASOS=$((CASOS + 1))
  local saida rc
  saida="$("$@" 2>&1)" && rc=0 || rc=$?
  if [ "$rc" -eq 0 ]; then
    falha "$rotulo: exit 0 — o check NÃO reprovou (esperado: reprovar)"
    return
  fi
  if ! printf '%s' "$saida" | grep -qF "$fragmento"; then
    falha "$rotulo: reprovou (exit $rc) mas SEM a mensagem esperada — outro check pode "\
"estar mascarando o defeito-alvo. Fragmento ausente: $fragmento"
    return
  fi
  ok "$rotulo: exit $rc e mensagem própria presente"
}

# assert_aprova <rotulo> <comando...>
assert_aprova() {
  local rotulo="$1"; shift
  CASOS=$((CASOS + 1))
  local saida rc
  saida="$("$@" 2>&1)" && rc=0 || rc=$?
  if [ "$rc" -ne 0 ]; then
    falha "$rotulo: exit $rc — falso-positivo sobre árvore conforme. Saída:
$(printf '%s' "$saida" | tail -15)"
    return
  fi
  ok "$rotulo: exit 0 sobre árvore conforme"
}

# assert_checks_passam <rotulo> <"check A — PASS,check B — PASS"> <comando...>
# Para o executor cujo veredito GLOBAL não é aferível sobre um clone: assere que os
# checks SOB TESTE passaram, e que a mensagem do defeito-alvo não aparece em lugar
# nenhum. Ver a nota do passo 4 para o motivo de o exit code global não servir aqui.
assert_checks_passam() {
  local rotulo="$1"; shift
  local esperados="$1"; shift
  CASOS=$((CASOS + 1))
  local saida
  saida="$("$@" 2>&1 || true)"
  local faltando=""
  local IFS=','
  for e in $esperados; do
    printf '%s' "$saida" | grep -qF "$e" || faltando="$faltando [$e]"
  done
  unset IFS
  if [ -n "$faltando" ]; then
    falha "$rotulo: check sob teste NÃO imprimiu PASS sobre árvore conforme:$faltando"
    return
  fi
  if printf '%s' "$saida" | grep -qF "chave duplicada no mesmo escopo"; then
    falha "$rotulo: falso-positivo — acusou chave duplicada em catálogo conforme"
    return
  fi
  ok "$rotulo: checks sob teste em PASS e nenhum achado de chave duplicada"
}

# muta_catalogo <clone> <modo>
# Aplica no CLONE a mutação nomeada. Nunca toca $ROOT.
muta_catalogo() {
  python3 - "$1/$CATALOGO_REL" "$2" <<'PY'
import sys
caminho, modo = sys.argv[1], sys.argv[2]
texto = open(caminho, encoding="utf-8").read()

if modo == "chave-duplicada":
    # Duplica `severity` DENTRO da primeira regra. json.load puro fica com a última em
    # silêncio: `aviso` vira `erro` e nada acusa. É a mutação EXATA que descobriu o
    # defeito na F3, por acidente.
    alvo = '"severity": "aviso"'
    i = texto.find(alvo)
    if i < 0:
        sys.exit("fixture: não achei %s no catálogo" % alvo)
    novo = texto[:i] + '"severity": "aviso", "severity": "erro"' + texto[i + len(alvo):]
else:
    # Os outros eixos fail-closed são exercitados no passo 1, direto contra o leitor,
    # onde não precisam de clone. Modo sem uso aqui é código morto no aparato.
    sys.exit("fixture: modo desconhecido: %s" % modo)

open(caminho, "w", encoding="utf-8").write(novo)
PY
}

# ------------------------------------------------------------------- passo 1
# O LEITOR, direto. Cinco eixos fail-closed, cada um com a sua mensagem própria.
echo "passo 1 — o leitor único, nos cinco eixos fail-closed"
if python3 - "$ROOT" "$TMP"; then
  ok "os cinco eixos do leitor devolvem problema com mensagem própria"
else
  falha "o leitor não é fail-closed em algum eixo (detalhe acima)"
fi <<'PY'
import importlib.util, os, sys

root, tmp = sys.argv[1], sys.argv[2]
lp = os.path.join(root, "checks", "catalog-reader.py")
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("aisldc_catalog_reader", lp)
leitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(leitor)

casos = [
    ("ausente", None, "ausente"),
    ("nao-utf8", b'{"regras": [], "x": "\xff\xfe"}', "não é UTF-8 válido"),
    ("json-invalido", b'{"regras": [,]}', "não é JSON válido"),
    ("literal-proibido", b'{"regras": [], "teto": NaN}', "nenhum schema deveria"),
    ("chave-duplicada",
     '{"regras": [{"id": "x", "severity": "aviso", "severity": "erro"}]}'.encode(),
     "chave duplicada no mesmo escopo"),
    ("topo-nao-objeto", b'[]', "topo do catálogo não é objeto"),
]

falhou = False
for nome, conteudo, fragmento in casos:
    alvo = os.path.join(tmp, "cat-%s.yaml" % nome)
    if conteudo is not None:
        open(alvo, "wb").write(conteudo)
    dados, problemas = leitor.ler_catalogo(alvo, "rules.yaml")
    if not any(fragmento in p for p in problemas):
        print("      eixo %s: NENHUM problema com o fragmento %r. Problemas: %r"
              % (nome, fragmento, problemas))
        falhou = True

# Caso LEGÍTIMO do leitor: catálogo conforme não produz problema nenhum.
alvo = os.path.join(tmp, "cat-legitimo.yaml")
open(alvo, "w", encoding="utf-8").write('{"regras": [{"id": "x", "severity": "aviso"}]}')
dados, problemas = leitor.ler_catalogo(alvo, "rules.yaml")
if problemas or not isinstance(dados, dict):
    print("      eixo legítimo: catálogo conforme produziu problema: %r" % (problemas,))
    falhou = True

sys.exit(1 if falhou else 0)
PY

# ------------------------------------------------------------------- passo 2
# CADA SÍTIO CHAMADOR alcança o leitor, provado por reprovação sobre clone mutado.
# Sem isto o passo 1 provaria só que o leitor funciona — não que alguém o usa.
echo "passo 2 — os sítios chamadores reprovam sobre catálogo com chave duplicada"
CLONE_DUP="$TMP/dup"
clonar "$CLONE_DUP"
muta_catalogo "$CLONE_DUP" "chave-duplicada" || falha "fixture de chave duplicada falhou"

# UMA ASSERÇÃO POR SÍTIO, com o fragmento PRÓPRIO de cada um. Isto não é zelo: a primeira
# versão desta suíte agrupava os checks 5 e 11b numa asserção só, com o fragmento genérico
# "chave duplicada no mesmo escopo". Revertendo o conserto do check 5 e deixando o do 11b,
# a asserção agrupada PASSOU — o sítio consertado mascarou o revertido, e quem pegou o
# defeito foi o passo 6 (grep estrutural), não a execução. É exatamente a classe de falso
# resultado do item 1 do contrato, encontrada ao falsificar a própria suíte.
assert_reprova "check 5 de validate-source.sh" \
  "check 5: framework/lint/rules.yaml: chave duplicada no mesmo escopo" \
  bash "$CLONE_DUP/framework/lint/validate-source.sh" --root "$CLONE_DUP" --only 5

assert_reprova "check 11b de validate-source.sh" \
  "11b: framework/lint/rules.yaml: chave duplicada no mesmo escopo" \
  bash "$CLONE_DUP/framework/lint/validate-source.sh" --root "$CLONE_DUP" --only 11

assert_reprova "check 3 de check-examples.sh" "chave duplicada no mesmo escopo" \
  bash "$CLONE_DUP/framework/lint/check-examples.sh" --root "$CLONE_DUP"

# ------------------------------------------------------------------- passo 3
# A PROPRIEDADE MAIS IMPORTANTE: na ausência do leitor NÃO há fallback para json.load.
# Um fallback silencioso reintroduziria a isenção inteira, e o gate ficaria verde.
echo "passo 3 — leitor ausente é FAIL, nunca fallback silencioso"
CLONE_SEM="$TMP/sem-leitor"
clonar "$CLONE_SEM"
rm -f "$CLONE_SEM/$LEITOR_REL"

# Um por sítio aqui também, pelo mesmo motivo do passo 2: fragmento genérico deixaria um
# sítio consertado mascarar o outro revertido.
assert_reprova "check 5 sem o leitor" \
  "check 5: checks/catalog-reader.py ausente" \
  bash "$CLONE_SEM/framework/lint/validate-source.sh" --root "$CLONE_SEM" --only 5

assert_reprova "check 11b sem o leitor" \
  "11b: checks/catalog-reader.py ausente" \
  bash "$CLONE_SEM/framework/lint/validate-source.sh" --root "$CLONE_SEM" --only 11

assert_reprova "check 3 de check-examples.sh sem o leitor" "catalog-reader.py ausente" \
  bash "$CLONE_SEM/framework/lint/check-examples.sh" --root "$CLONE_SEM"

# ------------------------------------------------------------------- passo 4
# CASO LEGÍTIMO: clone intocado não produz o achado. Prova de ausência de falso-positivo —
# sem ele, um executor que reprovasse SEMPRE passaria nos passos 2 e 3.
#
# O caso legítimo assere sobre os checks SOB TESTE (5 e 11), rodados com `--only`.
echo "passo 4 — clone intocado não produz o achado (ausência de falso-positivo)"
CLONE_OK="$TMP/controle"
clonar "$CLONE_OK"

assert_checks_passam "validate-source.sh sobre clone intocado" \
  "check 1 — PASS,check 5 — PASS,check 11 — PASS" \
  bash "$CLONE_OK/framework/lint/validate-source.sh" --root "$CLONE_OK" --only 1,5,11

assert_aprova "check-examples.sh sobre clone intocado" \
  bash "$CLONE_OK/framework/lint/check-examples.sh" --root "$CLONE_OK"

# ------------------------------------------------------------------- passo 4b
# O PROMPT FIXO DO REVISOR tem dois donos de texto — a constante do motor e o bloco da
# skill — e o check 1 os confronta. Uma palavra trocada no bloco da skill tem de reprovar:
# sem isso o lint cobraria um prompt que a skill não manda enviar. O caso legítimo é o
# clone de controle do passo 4, onde o check 1 passa.
echo "passo 4b — prompt fixo da skill divergente da constante do motor reprova o check 1"
CLONE_PROMPT="$TMP/prompt"
clonar "$CLONE_PROMPT"
python3 - "$CLONE_PROMPT/framework/skills/ai-review.md" <<'PY' || falha "fixture do prompt falhou"
import sys
caminho = sys.argv[1]
texto = open(caminho, encoding="utf-8").read()
alvo = "cuja saída mostra o defeito"
if texto.count(alvo) != 1:
    sys.exit("fixture: esperado 1 ocorrência de %r na skill" % alvo)
open(caminho, "w", encoding="utf-8").write(texto.replace(alvo, "cuja saída sugere o defeito"))
PY
assert_reprova "check 1 com o prompt da skill divergente" \
  "PROMPT_FIXO_REVISOR do motor driftou" \
  bash "$CLONE_PROMPT/framework/lint/validate-source.sh" --root "$CLONE_PROMPT" --only 1

# ------------------------------------------------------------------ passo 4c
# A FRONTEIRA ESQUERDA do prefixo no check 10.
#
# O check 10 proíbe caminho de SOURCE (`framework/...`) em artefato de payload. Sem
# fronteira esquerda o padrão casava o prefixo no MEIO de outro nome, e o caminho da
# instalação GLOBAL (`~/.ai-sldc-framework/init-project.sh`) era acusado — um comando
# CORRETO, cuja "correção" seria trocá-lo por um comando errado. As duas asserções abaixo
# são as duas metades que o contrato desta suíte exige, e a segunda é a que importa: ela
# impede que a fronteira seja alargada até reabrir o furo que o check existe para fechar.
echo "passo 4c — check 10: fronteira esquerda do prefixo de source"
CLONE_C10="$TMP/check10"
clonar "$CLONE_C10"

# Falsificante: referência de source REAL num artefato de payload tem de ser acusada.
printf '\nVeja framework/agent/registry.md para o vocabulario.\n' \
  >> "$CLONE_C10/framework/docs/PRIMEIROS-PASSOS.md"

assert_reprova "check 10 acusa caminho de source em payload" \
  "referencia o caminho de SOURCE 'framework/agent/registry.md'" \
  bash "$CLONE_C10/framework/lint/validate-source.sh" --root "$CLONE_C10" --only 10

# Legítimo: o caminho da instalação GLOBAL não é caminho de source, e não pode ser acusado.
# Sem esta metade, "consertar" o falso-positivo apagando o check inteiro passaria.
CLONE_C10_OK="$TMP/check10-global"
clonar "$CLONE_C10_OK"
printf '\nRode bash ~/.ai-sldc-framework/init-project.sh na raiz do projeto.\n' \
  >> "$CLONE_C10_OK/framework/docs/PRIMEIROS-PASSOS.md"

assert_checks_passam "check 10 não acusa o caminho da instalação global" \
  "check 10 — PASS" \
  bash "$CLONE_C10_OK/framework/lint/validate-source.sh" --root "$CLONE_C10_OK" --only 10

# ------------------------------------------------------------------ passo 4d
# CHECK 12: o núcleo (DEC-012, parte 1). Cada asserção do check tem caso falsificante, e o
# teto tem os dois lados da fronteira: 1.500 palavras passa, 1.501 reprova. Sem o caso de
# 1.500, um teto apertado para `>=` passaria na suíte e reprovaria o núcleo legítimo no limite.
echo "passo 4d — check 12: teto, tabela de níveis, ponteiros e paridade do núcleo"

# fixture12 <clone> <modo>: muta o clone. Modos:
#   teto-repo:N | teto-global:N  completa o bloco gerido do stub até N palavras
#   tabela-dona                  muda o orçamento do Level 2 só no level-policy.md
#   ponteiro                     troca um caminho do núcleo por inexistente, nos dois stubs
#   paridade                     muda uma linha de intenção só no stub global
#   secao                        tira o título da seção de carga completa do stub por-repo
#   secao-renomeada              renomeia o cabeçalho que o núcleo aponta, só no router
#   secao-inexistente            troca o título de um ponteiro de seção, nos dois stubs
#   secao-molde                  um ponteiro de molde com < que não é aferido, nos dois stubs
fixture12() {
  python3 - "$1" "$2" <<'PY'
import os, sys
raiz, modo = sys.argv[1], sys.argv[2]
REPO = os.path.join(raiz, "stubs/AGENTS.stub.md")
GLOBAL = os.path.join(raiz, "stubs/AGENTS.global.stub.md")
END = "<!-- aisldc" ":managed:end -->"
START = "<!-- aisldc" ":managed:start -->"

def ler(p):
    return open(p, encoding="utf-8").read()

def gravar(p, t):
    open(p, "w", encoding="utf-8").write(t)

def trocar(p, a, b):
    t = ler(p)
    if t.count(a) != 1:
        sys.exit("fixture12: esperado 1 ocorrência de %r em %s" % (a, p))
    gravar(p, t.replace(a, b))

if modo.startswith("teto-"):
    alvo, n = modo[len("teto-"):].split(":")
    p = REPO if alvo == "repo" else GLOBAL
    t = ler(p)
    s_i, e_i = t.find(START), t.find(END)
    falta = int(n) - len(t[s_i + len(START):e_i].split())
    if falta <= 0:
        sys.exit("fixture12: o núcleo já tem %s palavras ou mais" % n)
    gravar(p, t[:e_i] + " ".join(["enchimento"] * falta) + "\n" + t[e_i:])
elif modo == "tabela-dona":
    trocar(os.path.join(raiz, "framework/agent/level-policy.md"),
           "| 2 | pequeno, uma camada, com teste da mudança; sem schema, auth, dado sensível nem contrato não aditivo | até 5 |",
           "| 2 | pequeno, uma camada, com teste da mudança; sem schema, auth, dado sensível nem contrato não aditivo | até 6 |")
elif modo == "ponteiro":
    for p in (REPO, GLOBAL):
        trocar(p, "`skills/resume-delivery.md`", "`skills/resume-delivry.md`")
elif modo == "paridade":
    trocar(GLOBAL, "a linha de fatia corrente |", "a linha de fatia corrente e o diff |")
elif modo == "secao":
    trocar(REPO, "## Carga completa: quando ler o roteador e as políticas\n",
           "## Carga completa\n")
elif modo == "secao-renomeada":
    trocar(os.path.join(raiz, "framework/agent/delivery-router.md"),
           "## Parada por gate pendente\n", "## Parada por gate aberto\n")
elif modo == "secao-inexistente":
    for p in (REPO, GLOBAL):
        trocar(p, "`agent/level-policy.md#Escalada por operação`",
               "`agent/level-policy.md#Escalada operacional`")
elif modo == "secao-molde":
    for p in (REPO, GLOBAL):
        trocar(p, "`agent/level-policy.md#Escalada por operação`",
               "`agent/level-policy.md#Escalada por <gatilho>`")
else:
    sys.exit("fixture12: modo desconhecido: %s" % modo)
PY
}

caso12() {
  local nome="$1" modo="$2"
  local clone="$TMP/check12-$nome"
  clonar "$clone"
  fixture12 "$clone" "$modo" || falha "fixture12 $modo falhou"
  CLONE12="$clone"
}

caso12 teto-limite "teto-repo:1500"
assert_checks_passam "check 12 aceita o núcleo com exatamente 1500 palavras" \
  "check 12 — PASS" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 teto-repo "teto-repo:1501"
assert_reprova "check 12 reprova o núcleo por-repo com 1501 palavras" \
  "stubs/AGENTS.stub.md: núcleo com 1501 palavras, acima do teto de 1500" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 teto-global "teto-global:1501"
assert_reprova "check 12 reprova o núcleo global com 1501 palavras" \
  "stubs/AGENTS.global.stub.md: núcleo com 1501 palavras, acima do teto de 1500" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 tabela "tabela-dona"
assert_reprova "check 12 reprova a cópia da tabela de níveis divergente da dona" \
  "tabela de níveis diverge de framework/agent/level-policy.md" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 ponteiro "ponteiro"
assert_reprova "check 12 reprova o núcleo que aponta para arquivo inexistente" \
  "núcleo aponta para arquivo inexistente: skills/resume-delivry.md" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 paridade "paridade"
assert_reprova "check 12 reprova intenções diferentes entre os dois modos" \
  "difere entre os dois modos de instalação" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 secao "secao"
assert_reprova "check 12 reprova o núcleo sem a seção de carga completa" \
  "núcleo sem a seção '## Carga completa: quando ler o roteador e as políticas'" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 secao-renomeada "secao-renomeada"
assert_reprova "check 12 reprova o ponteiro de seção cujo cabeçalho foi renomeado" \
  "núcleo aponta seção que não existe: agent/delivery-router.md#Parada por gate pendente" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 secao-inexistente "secao-inexistente"
assert_reprova "check 12 reprova o ponteiro para seção que não existe" \
  "núcleo aponta seção que não existe: agent/level-policy.md#Escalada operacional" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

caso12 secao-molde "secao-molde"
assert_checks_passam "check 12 não afere o ponteiro de molde com <" \
  "check 12 — PASS" \
  bash "$CLONE12/framework/lint/validate-source.sh" --root "$CLONE12" --only 12

# ------------------------------------------------------------------ passo 4e
# CHECK 13: nenhuma citação de versão em framework/agent/ e framework/skills/ (DEC-012,
# parte 2). Um falsificante por diretório-alvo, para que encolher o alvo a um só deles
# reprove a suíte; um legítimo fora do alvo (templates/), para que alargar o alvo também
# reprove; e um legítimo de fronteira, `schema_version` sem prefixo `v`, que não é versão
# do framework.
echo "passo 4e — check 13: citação de versão no runtime"

caso13() {
  local nome="$1" arquivo="$2" linha="$3"
  CLONE13="$TMP/check13-$nome"
  clonar "$CLONE13"
  printf '\n%s\n' "$linha" >> "$CLONE13/$arquivo"
}

caso13 agent "framework/agent/registry.md" "Desde a v9.8.7 o registry tem esta regra."
assert_reprova "check 13 acusa versão em framework/agent/" \
  "framework/agent/registry.md:" \
  bash "$CLONE13/framework/lint/validate-source.sh" --root "$CLONE13" --only 13
assert_reprova "check 13 nomeia a versão acusada" \
  "cita a versão 'v9.8.7'" \
  bash "$CLONE13/framework/lint/validate-source.sh" --root "$CLONE13" --only 13

caso13 skills "framework/skills/verification.md" "O passo 3 entrou na v10.0.12."
assert_reprova "check 13 acusa versão em framework/skills/" \
  "framework/skills/verification.md:" \
  bash "$CLONE13/framework/lint/validate-source.sh" --root "$CLONE13" --only 13

caso13 template "framework/templates/intake.md" "Template revisto na v9.8.7."
assert_checks_passam "check 13 não acusa versão fora do alvo (templates/)" \
  "check 13 — PASS" \
  bash "$CLONE13/framework/lint/validate-source.sh" --root "$CLONE13" --only 13

caso13 schema "framework/agent/registry.md" 'O estado declara `schema_version` "2.0.1" e o id Nv1.2.3.'
assert_checks_passam "check 13 não acusa número sem o prefixo v em fronteira" \
  "check 13 — PASS" \
  bash "$CLONE13/framework/lint/validate-source.sh" --root "$CLONE13" --only 13

# ------------------------------------------------------------------ passo 4f
# CHECK 14: todo ponteiro `arquivo#Título` em framework/ resolve para um cabeçalho que existe
# (DEC-013, S3). Falsificantes: a seção apontada renomeada no arquivo dono, um ponteiro para
# seção que nunca existiu, um ponteiro para arquivo inexistente, e um título que só aparece
# dentro de cerca ``` (não é cabeçalho), um título que só começa igual ao cabeçalho, e um
# parêntese final que não é marca `(OBRIGATÓRIA…)`/`(OPCIONAL…)`. Legítimos: a árvore real, o
# molde com `<`, que o check declara não aferir, e o título sem a marca do cabeçalho (S4).
echo "passo 4f — check 14: ponteiro de seção resolve"

caso14() {
  local nome="$1" modo="$2"
  CLONE14="$TMP/check14-$nome"
  clonar "$CLONE14"
  python3 - "$CLONE14" "$modo" <<'PY'
import sys
root, modo = sys.argv[1], sys.argv[2]
def anexar(rel, texto):
    with open(root + "/" + rel, "a", encoding="utf-8") as f:
        f.write("\n" + texto + "\n")
if modo == "renomeada":
    p = root + "/framework/agent/registry.md"
    t = open(p, encoding="utf-8").read()
    assert t.count("\n## Esquemas de ID\n") == 1
    open(p, "w", encoding="utf-8").write(t.replace("\n## Esquemas de ID\n",
                                                   "\n## Esquemas de identificador\n"))
elif modo == "inexistente":
    anexar("framework/skills/verification.md", "Ver `.ai/agent/human-gates.md#Gate 5 — Inventado`.")
elif modo == "arquivo":
    anexar("framework/skills/verification.md", "Ver `.ai/agent/registri.md#Esquemas de ID`.")
elif modo == "cerca":
    anexar("framework/agent/registry.md", "```text\n## Só na cerca\n```")
    anexar("framework/skills/verification.md", "Ver `.ai/agent/registry.md#Só na cerca`.")
elif modo == "molde":
    anexar("framework/skills/verification.md", "Ver `.ai/agent/human-gates.md#Gate <N>`.")
elif modo == "sem-marca":
    anexar("framework/skills/verification.md", "Ver `.ai/templates/planning.md#Riscos da entrega`.")
elif modo == "prefixo":
    anexar("framework/skills/verification.md", "Ver `.ai/templates/planning.md#Compatibilidade entre`.")
elif modo == "parentese":
    anexar("framework/agent/registry.md", "## Seção de teste (nota)")
    anexar("framework/skills/verification.md", "Ver `.ai/agent/registry.md#Seção de teste`.")
elif modo != "conforme":
    sys.exit("caso14: modo desconhecido: %s" % modo)
PY
}

caso14 conforme "conforme"
assert_checks_passam "check 14 aceita a árvore real" \
  "check 14 — PASS" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 renomeada "renomeada"
assert_reprova "check 14 reprova o ponteiro cuja seção foi renomeada" \
  "aponta para seção inexistente: .ai/agent/registry.md#Esquemas de ID" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 inexistente "inexistente"
assert_reprova "check 14 reprova o ponteiro para seção que não existe" \
  "framework/skills/verification.md:" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14
assert_reprova "check 14 nomeia a seção inexistente" \
  "seção inexistente: .ai/agent/human-gates.md#Gate 5 — Inventado" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 arquivo "arquivo"
assert_reprova "check 14 reprova o ponteiro para arquivo inexistente" \
  "aponta para arquivo inexistente ou ilegível: .ai/agent/registri.md" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 cerca "cerca"
assert_reprova "check 14 não aceita título que só existe dentro de cerca" \
  "seção inexistente: .ai/agent/registry.md#Só na cerca" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 molde "molde"
assert_checks_passam "check 14 não afere o molde com <" \
  "check 14 — PASS" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 sem-marca "sem-marca"
assert_checks_passam "check 14 aceita o título sem a marca (OPCIONAL…) do cabeçalho" \
  "check 14 — PASS" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 prefixo "prefixo"
assert_reprova "check 14 reprova o título que só começa igual ao cabeçalho" \
  "seção inexistente: .ai/templates/planning.md#Compatibilidade entre" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

caso14 parentese "parentese"
assert_reprova "check 14 só tira do cabeçalho a marca (OBRIGATÓRIA…)/(OPCIONAL…)" \
  "seção inexistente: .ai/agent/registry.md#Seção de teste" \
  bash "$CLONE14/framework/lint/validate-source.sh" --root "$CLONE14" --only 14

# ------------------------------------------------------------------- passo 5
# A ÁRVORE REAL NÃO FOI TOCADA, e o que esta suíte NÃO cobre é dito em voz alta.
echo "passo 5 — a árvore real está intocada, e a cobertura é declarada"
if diff -r -q -x '.git' -x '.claude' -x '__pycache__' "$ROOT" "$CLONE_OK" >/dev/null 2>&1; then
  ok "diff -r contra o clone de controle: a árvore real não foi mutada"
else
  falha "diff -r acusou diferença entre a árvore real e o clone de controle: "\
"alguma mutação escapou para \$ROOT"
fi

echo "    COBERTURA DECLARADA desta suíte:"
echo "      coberto: checks/catalog-reader.py (6 eixos) · check 5 e 11b de"
echo "               validate-source.sh · check 3 de check-examples.sh · o confronto do prompt fixo no check 1 ·"
echo "               a fronteira esquerda do prefixo de source no check 10 (passo 4c), nas duas"
echo "               metades: caminho de source acusado e instalação global não acusada ·"
echo "               o check 12 inteiro (passo 4d): teto nos dois lados da fronteira, tabela de"
echo "               níveis, ponteiros de arquivo e de seção (renomeada e inexistente acusadas,"
echo "               molde aceito), paridade entre os modos e seção ausente ·"
echo "               o check 13 inteiro (passo 4e): versão em agent/ e em skills/ acusada,"
echo "               versão em templates/ e número sem prefixo v não acusados ·"
echo "               o check 14 inteiro (passo 4f): seção renomeada, seção inexistente, arquivo"
echo "               inexistente, título só em cerca, prefixo e parêntese que não é marca"
echo "               acusados; árvore real, molde com < e título sem a marca do cabeçalho aceitos"
echo "      NÃO coberto por execução: o passo 2a de sanity-central.sh, que chama o mesmo"
echo "               leitor. Ele é confrontado estruturalmente abaixo, porque invocar"
echo "               sanity-central por caso arrastaria os gates inteiros para dentro"
echo "               desta suíte. Confronto estrutural é piso, não contrato completo."
echo "      NÃO coberto: o resto dos checks 1 e 10 e os outros 7 checks de validate-source.sh (2, 3, 4, 6, 7, 8, 9), os passos 1 e 3-6 de"
echo "               sanity-central.sh, walking-skeleton.sh, install-fixture.sh,"
echo "               anti-ceremony.sh e mutation.sh."

# Confronto estrutural do quarto sítio: nenhum leitor fraco sobreviveu em lugar nenhum.
echo "passo 6 — nenhum leitor fraco do catálogo sobreviveu"
CASOS=$((CASOS + 1))
FRACOS="$(grep -rn 'json\.load' \
  "$ROOT/framework/lint/validate-source.sh" \
  "$ROOT/framework/lint/check-examples.sh" \
  "$ROOT/checks/sanity-central.sh" 2>/dev/null \
  | grep -i 'catalogo\|rules\.yaml' || true)"
if [ -n "$FRACOS" ]; then
  falha "ainda há json.load puro sobre o catálogo:
$FRACOS"
else
  ok "nenhum json.load puro sobre o catálogo nos três executores"
fi

CASOS=$((CASOS + 1))
if grep -q 'ler_catalogo' "$ROOT/checks/sanity-central.sh" &&
   grep -q 'catalog-reader.py ausente' "$ROOT/checks/sanity-central.sh"; then
  ok "sanity-central.sh chama ler_catalogo e é fail-closed na ausência do leitor"
else
  falha "sanity-central.sh não chama ler_catalogo, ou não é fail-closed na ausência dele"
fi

echo
echo "selftest-source: $CASOS asserção(ões) · falhas: $FALHAS"
if [ "$FALHAS" -eq 0 ]; then
  echo "selftest-source: PASS"
  exit 0
fi
echo "selftest-source: FAIL"
exit 1
