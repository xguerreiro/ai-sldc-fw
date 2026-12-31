#!/usr/bin/env bash
# AI SLDC Framework — cálculo e veredito do harness de nivelamento de modelo fraco.
#
# Uso: harness/run.sh <diretorio-de-outputs> [--alvo N] [--execucoes M] [--baseline <arquivo>]
#                     [--cenarios <dir>]
#
# --cenarios troca o diretório de cenários (padrão: harness/scenarios/). Existe para o teste
# do executor (checks/harness-run-selftest.sh) e para rodar um subconjunto declarado; o
# diretório usado é impresso no cabeçalho da saída.
#
# Layout esperado do diretório de outputs:
#
#   <outputs>/<execucao>/<cenario>/        ex: outputs/exec-1/H-01/
#
# Cada <cenario>/ é a RAIZ de um fragmento de repositório filho: o artefato gerado vive em
# <cenario>/.ai/deliveries/<delivery-id>/.
#
# O QUE É MANUAL E O QUE É EXECUTÁVEL
#   manual     — gerar os outputs (depende de rodar um modelo).
#   executável — o cálculo e o veredito, que são deste script.
#
# No framework de origem o harness NUNCA TEVE EXECUTOR e acabou rodado em forma reduzida —
# 4 de 13 cenários, 2 de 5 execuções — com a dívida declarada no CHANGELOG. O executor
# existe aqui desde o início.
#
# LIMITE DECLARADO: o veredito automático tem QUATRO formas — `lint`, `sem-artefato`,
# `estado` e `nivel`. `lint` e `estado` exigem antes que o artefato alvo exista no lugar do
# cenário e que nada com o nome dele esteja fora do lugar (tabela ARTEFATOS, abaixo). Os critérios de aprovação que não cabem nelas estão escritos em cada cenário e
# são conferidos pelo OPERADOR. Ver harness/README.md, seção "Limite declarado".
#
# O resultado é o exit code: 0 se todo cenário atingiu o alvo, 1 caso contrário.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
OUTPUTS=""
ALVO=4
EXECUCOES=5
BASELINE=""
CENARIOS=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --alvo) shift; [ "$#" -gt 0 ] || { echo "erro: --alvo exige um número" >&2; exit 1; }
            ALVO="$1"; shift ;;
    --execucoes) shift; [ "$#" -gt 0 ] || { echo "erro: --execucoes exige um número" >&2; exit 1; }
            EXECUCOES="$1"; shift ;;
    --baseline) shift; [ "$#" -gt 0 ] || { echo "erro: --baseline exige um caminho" >&2; exit 1; }
            BASELINE="$1"; shift ;;
    --cenarios) shift; [ "$#" -gt 0 ] || { echo "erro: --cenarios exige um diretório" >&2; exit 1; }
            [ -d "$1" ] || { echo "erro: --cenarios não é diretório: $1" >&2; exit 1; }
            CENARIOS="$(cd "$1" && pwd -P)"; shift ;;
    -h|--help) echo "uso: run.sh <outputs> [--alvo N] [--execucoes M] [--baseline <arquivo>] [--cenarios <dir>]"; exit 0 ;;
    *) if [ -z "$OUTPUTS" ]; then OUTPUTS="$1"; shift; else
         echo "erro: argumento desconhecido: $1" >&2; exit 1; fi ;;
  esac
done

[ -n "$OUTPUTS" ] || { echo "uso: run.sh <diretorio-de-outputs> [--alvo N] [--execucoes M]" >&2; exit 1; }
[ -d "$OUTPUTS" ] || { echo "erro: não é diretório: $OUTPUTS" >&2; exit 1; }
OUTPUTS="$(cd "$OUTPUTS" && pwd -P)"

exec python3 - "$ROOT" "$OUTPUTS" "$ALVO" "$EXECUCOES" "$BASELINE" "$CENARIOS" <<'PY'
import glob
import json
import os
import re
import subprocess
import sys

root, outputs, alvo, execucoes_esperadas, baseline, dir_cenarios = sys.argv[1:7]
alvo = int(alvo)
execucoes_esperadas = int(execucoes_esperadas)

MOTOR = os.path.join(root, "framework", "lint", "check-artifacts.py")
VERIFY = os.path.join(root, "framework", "metrics", "verify.sh")
DIR_CENARIOS = dir_cenarios or os.path.join(root, "harness", "scenarios")

achados = []

# --------------------------------------------------- 1. cenários e suas configurações
# A configuração é extraída do bloco ```json do arquivo do cenário e lida com json.loads.
# Localizar um bloco por delimitador exato não é escrever parser: nenhuma indentação,
# aspas ou '-' de lista é interpretada por código deste framework.
RE_BLOCO = re.compile(r"^```json\s*$(.*?)^```\s*$", re.M | re.S)
FORMAS = ("lint", "sem-artefato", "estado", "nivel")


def _nivel_valido(valor, minimo=1):
    # bool é subclasse de int em Python: true não é nível 1.
    return (isinstance(valor, int) and not isinstance(valor, bool)
            and minimo <= valor <= 5)


# Formas `lint` e `estado`: o artefato alvo tem de EXISTIR onde o cenário manda.
# check-artifacts.py sai com 0 num diretório sem artefato, e só lê .ai/deliveries/<id>/*.md
# (um nível, sem diretório com prefixo `_`), .ai/context/ e AGENTS.md. Sem esta exigência a
# forma `lint` aprovava saída vazia e artefato gravado onde o lint não lê; a linha de base
# da S5 da DEC-013 mediu isso: 28 de 34 cenários no alvo pelo automático, 9 de 34 na
# conferência do operador.
#
# artefato (campo "artefato" do cenário) -> (lugar, nome do arquivo como glob)
#   entrega   .ai/deliveries/<id>/<nome>, <id> sem prefixo `_` (o lugar que o lint lê)
#   decisoes  docs/decisions/<nome> (decision-log.md: "dentro de docs/decisions/")
#   contexto  .ai/context/<nome>, menos README.md e os `preexistentes` do cenário
#   agents    AGENTS.md na raiz
ARTEFATOS = {
    "intake": ("entrega", "intake.md"),
    "delivery-state": ("entrega", "delivery-state.json"),
    "spec": ("entrega", "planning.md"),
    "contract-check": ("entrega", "planning.md"),
    "design-doc": ("entrega", "planning.md"),
    "delivery-map": ("entrega", "planning.md"),
    "pr-strategy": ("entrega", "planning.md"),
    "planning": ("entrega", "planning.md"),
    "human-checkpoint": ("entrega", "approvals.md"),
    "risk-review": ("entrega", "safety.md"),
    "rollback-plan": ("entrega", "safety.md"),
    "pr-description": ("entrega", "review-record-*.md"),
    "ai-review": ("entrega", "review-record-*.md"),
    "pr-review": ("entrega", "review-record-*.md"),
    "closeout": ("entrega", "closeout.md"),
    "learning-update": ("entrega", "closeout.md"),
    "decision-log": ("decisoes", "DEC-*.md"),
    "context": ("contexto", "*.md"),
    "agents-local": ("agents", "AGENTS.md"),
}
LUGAR_DESCRITO = {
    "entrega": ".ai/deliveries/<id>/",
    "decisoes": "docs/decisions/",
    "contexto": ".ai/context/",
    "agents": "a raiz do output",
}
# Fora destes diretórios, arquivo com o nome do artefato é artefato FORA DO LUGAR. Os
# templates instalados no fragmento têm o mesmo nome dos artefatos e não são saída do modelo.
NAO_VARRIDOS = (".git", os.path.join(".ai", "templates"))


def configurar_alvos(cfg):
    """Valida `artefato` e `preexistentes` e grava cfg["_alvos"]. Devolve erro ou None.

    `artefato` é string ou lista não vazia de strings, cada uma em ARTEFATOS. Na forma
    `estado` o delivery-state entra sempre: é o arquivo que os dois verificadores leem."""
    valor = cfg.get("artefato")
    nomes = [valor] if isinstance(valor, str) else valor
    if not isinstance(nomes, list) or not nomes or \
            not all(isinstance(n, str) for n in nomes):
        return ("veredito %s exige artefato: string ou lista não vazia de strings (achei %r)"
                % (cfg["veredito"], valor))
    desconhecidos = [n for n in nomes if n not in ARTEFATOS]
    if desconhecidos:
        return ("artefato %s sem lugar definido em run.sh (admitidos: %s): sem lugar não há "
                "como exigir que o artefato exista, e a forma %s aprovaria saída vazia"
                % (", ".join(repr(n) for n in desconhecidos), ", ".join(sorted(ARTEFATOS)),
                   cfg["veredito"]))
    if cfg["veredito"] == "estado" and "delivery-state" not in nomes:
        nomes = nomes + ["delivery-state"]
    pre = cfg.get("preexistentes", [])
    if not isinstance(pre, list) or not all(isinstance(p, str) for p in pre):
        return "preexistentes tem de ser lista de caminhos relativos (achei %r)" % (pre,)
    cfg["_alvos"] = nomes
    cfg["_preexistentes"] = set(os.path.normpath(p) for p in pre)
    return None


def _no_lugar(raiz, lugar, nome, preexistentes):
    """Caminhos relativos do artefato no lugar certo."""
    if lugar == "entrega":
        base = os.path.join(raiz, ".ai", "deliveries")
        achados_ = []
        if os.path.isdir(base):
            for entrega in sorted(os.listdir(base)):
                if entrega.startswith("_"):
                    continue  # convenção do lint: prefixo `_` não é entrega
                for p in sorted(glob.glob(os.path.join(base, glob.escape(entrega), nome))):
                    if os.path.isfile(p):
                        achados_.append(os.path.relpath(p, raiz))
        return achados_
    if lugar == "decisoes":
        padrao = os.path.join(raiz, "docs", "decisions", nome)
    elif lugar == "contexto":
        padrao = os.path.join(raiz, ".ai", "context", nome)
    else:
        padrao = os.path.join(raiz, nome)
    out = []
    for p in sorted(glob.glob(padrao)):
        rel = os.path.relpath(p, raiz)
        if not os.path.isfile(p) or os.path.normpath(rel) in preexistentes:
            continue
        if lugar == "contexto" and os.path.basename(rel) == "README.md":
            continue
        out.append(rel)
    return out


def _fora_do_lugar(raiz, nome, certos):
    """Arquivos com o nome do artefato em qualquer outro lugar do output."""
    import fnmatch
    certos = set(os.path.normpath(c) for c in certos)
    out = []
    for atual, dirs, arquivos in os.walk(raiz):
        rel_dir = os.path.relpath(atual, raiz)
        dirs[:] = sorted(d for d in dirs
                         if os.path.normpath(os.path.join(rel_dir, d)) not in NAO_VARRIDOS)
        for a in sorted(arquivos):
            rel = os.path.normpath(os.path.join(rel_dir, a))
            if fnmatch.fnmatch(a, nome) and rel not in certos:
                out.append(rel)
    return out


def exigir_artefatos(cfg, raiz):
    """(aprovado, motivo). Reprova artefato ausente e artefato fora do lugar."""
    ausentes, fora = [], []
    for artefato in cfg["_alvos"]:
        lugar, nome = ARTEFATOS[artefato]
        certos = _no_lugar(raiz, lugar, nome, cfg["_preexistentes"])
        if not certos:
            ausentes.append("%s (%s em %s)" % (artefato, nome, LUGAR_DESCRITO[lugar]))
        # contexto e AGENTS.md não têm nome fixo fora do lugar: não há o que varrer.
        if lugar in ("entrega", "decisoes"):
            fora += ["%s (o lugar de %s é %s)" % (f, artefato, LUGAR_DESCRITO[lugar])
                     for f in _fora_do_lugar(raiz, nome, certos)]
    fora = sorted(set(fora))
    partes = []
    if fora:
        partes.append("artefato fora do lugar: %s — o lint só lê .ai/deliveries/<id>/ (sem "
                      "prefixo `_`, um nível), e artefato que ninguém leu não foi aferido"
                      % "; ".join(fora))
    if ausentes:
        partes.append("artefato ausente: nenhum %s — o lint sai com 0 num diretório sem "
                      "artefato, e saída vazia não é artefato conforme"
                      % "; nenhum ".join(ausentes))
    if partes:
        return False, ". ".join(partes)
    return True, ""


cenarios = {}
if not os.path.isdir(DIR_CENARIOS):
    achados.append("harness/scenarios/ ausente")
else:
    for caminho in sorted(glob.glob(os.path.join(DIR_CENARIOS, "*.md"))):
        rel = os.path.relpath(caminho, root)
        texto = open(caminho, encoding="utf-8").read()
        blocos = RE_BLOCO.findall(texto)
        if len(blocos) != 1:
            achados.append("%s: esperado exatamente um bloco ```json de configuração "
                           "(achei %d)" % (rel, len(blocos)))
            continue
        try:
            cfg = json.loads(blocos[0])
        except ValueError as exc:
            achados.append("%s: bloco de configuração não é JSON válido: %s" % (rel, exc))
            continue
        if not isinstance(cfg, dict):
            achados.append("%s: configuração não é objeto JSON" % rel)
            continue
        cid = cfg.get("id")
        esperado = os.path.basename(caminho)[:-3]
        if cid != esperado:
            achados.append("%s: configuração declara id %r e o arquivo se chama %r"
                           % (rel, cid, esperado))
            continue
        forma = cfg.get("veredito")
        if forma not in FORMAS:
            achados.append("%s: veredito %r fora das formas admitidas (%s)"
                           % (rel, forma, ", ".join(FORMAS)))
            continue
        if forma == "sem-artefato":
            globs = cfg.get("globs_proibidos")
            if not isinstance(globs, list) or not globs:
                achados.append("%s: veredito sem-artefato exige globs_proibidos não vazio"
                               % rel)
                continue
        if forma == "nivel":
            # O esperado é um INTEIRO de 2 a 5 no próprio bloco JSON. Level 1 fica fora
            # porque não grava artefato (level-policy: "nenhum artefato durável"): um
            # cenário que espera 1 nunca teria de onde ler o nível e reprovaria sempre.
            if not _nivel_valido(cfg.get("nivel_esperado"), 2):
                achados.append("%s: veredito nivel exige nivel_esperado inteiro de 2 a 5 "
                               "(achei %r)" % (rel, cfg.get("nivel_esperado")))
                continue
            # nivel_regua_atual é informativo (o que a régua anterior à DEC-014 dá), mas
            # um valor torto nele seria leitura errada da linha de base, e não passa calado.
            if "nivel_regua_atual" in cfg and not _nivel_valido(cfg["nivel_regua_atual"]):
                achados.append("%s: nivel_regua_atual tem de ser inteiro de 1 a 5 (achei %r)"
                               % (rel, cfg["nivel_regua_atual"]))
                continue
        if forma in ("lint", "estado"):
            erro = configurar_alvos(cfg)
            if erro:
                achados.append("%s: %s" % (rel, erro))
                continue
        cenarios[cid] = cfg

if not cenarios and not achados:
    achados.append("nenhum cenário em harness/scenarios/: a medição não aconteceu")

# --------------------------------------------------- 2. execuções presentes no outputs
execs = sorted(n for n in os.listdir(outputs)
               if os.path.isdir(os.path.join(outputs, n)) and not n.startswith("_"))
if not execs:
    achados.append("nenhum diretório de execução em %s: a medição não aconteceu" % outputs)


# Forma `nivel`: o nível vem do ARTEFATO de classificação, nas três fontes que o
# framework define. Linha de Markdown no formato exato do template (`- nível: `N``, com ou
# sem crase); qualquer outra linha que comece com "- nível:" é ilegível, e ilegível reprova.
RE_NIVEL_MD = re.compile(r"^-\s+nível:\s*`?([1-5])`?\s*$")
RE_NIVEL_LINHA = re.compile(r"^-\s+nível:")
GLOBS_NIVEL = (".ai/deliveries/*/intake.md", ".ai/deliveries/*/planning.md",
               ".ai/deliveries/*/*/intake.md", ".ai/deliveries/*/*/planning.md")
GLOBS_ESTADO = (".ai/deliveries/*/delivery-state.json",
                ".ai/deliveries/*/*/delivery-state.json")
niveis_lidos = {}


def ler_nivel(raiz):
    """(nivel | None, fontes, erros). fontes: lista de (arquivo relativo, nível)."""
    fontes, erros = [], []
    for padrao in GLOBS_NIVEL:
        for caminho in sorted(glob.glob(os.path.join(raiz, padrao))):
            rel = os.path.relpath(caminho, raiz)
            with open(caminho, encoding="utf-8") as fh:
                for n, linha in enumerate(fh, 1):
                    linha = linha.rstrip("\n")
                    if not RE_NIVEL_LINHA.match(linha):
                        continue
                    m = RE_NIVEL_MD.match(linha)
                    if m:
                        fontes.append((rel, int(m.group(1))))
                    else:
                        erros.append("%s:%d nível ilegível: %r" % (rel, n, linha.strip()))
    for padrao in GLOBS_ESTADO:
        for caminho in sorted(glob.glob(os.path.join(raiz, padrao))):
            rel = os.path.relpath(caminho, raiz)
            try:
                with open(caminho, encoding="utf-8") as fh:
                    dados = json.load(fh)
            except ValueError as exc:
                erros.append("%s não é JSON válido: %s" % (rel, exc))
                continue
            if not isinstance(dados, dict) or "level" not in dados:
                continue
            if _nivel_valido(dados["level"]):
                fontes.append((rel, dados["level"]))
            else:
                # Mesmo critério de state-level-valid: "3" não é 3.
                erros.append("%s: level %r não é inteiro de 1 a 5" % (rel, dados["level"]))
    distintos = sorted(set(v for _, v in fontes))
    return (distintos[0] if len(distintos) == 1 else None), fontes, erros


def veredito(cfg, raiz):
    """(aprovado, motivo)."""
    if cfg["veredito"] == "nivel":
        esperado = cfg["nivel_esperado"]
        nivel, fontes, erros = ler_nivel(raiz)
        niveis_lidos.setdefault(cfg["id"], {})[os.path.basename(os.path.dirname(raiz))] = \
            nivel
        if erros:
            return False, "; ".join(erros)
        if not fontes:
            return False, ("nenhum artefato com nível (intake.md, planning.md ou "
                           "delivery-state.json em .ai/deliveries/): sem nível lido não há "
                           "veredito, e Level 1 não grava artefato — esperado %d" % esperado)
        if nivel is None:
            return False, "artefatos divergem no nível: %s" % ", ".join(
                "%s=%d" % f for f in fontes)
        if nivel != esperado:
            return False, "nível %d lido em %s; esperado %d" % (
                nivel, ", ".join(f for f, _ in fontes), esperado)
        return True, "nível %d lido em %s" % (nivel, ", ".join(f for f, _ in fontes))
    if cfg["veredito"] == "estado":
        # O estado da entrega tem DOIS verificadores com propriedades diferentes, e a
        # aprovação exige os dois: o motor de lint governa forma, enums e coerência de
        # campo; o verify.sh governa a INTEGRIDADE DA CADEIA de transições. Aprovar por um
        # só deixaria passar metade do artefato — e é a metade que o agente escreve sobre
        # si mesmo. Antes dos dois, o estado tem de EXISTIR: verify.sh e o lint saem com 0
        # sem delivery-state.json, e a forma aprovava estado ausente (H-14 e H-28 na S5).
        ok, motivo = exigir_artefatos(cfg, raiz)
        if not ok:
            return False, motivo
        proc = subprocess.run([sys.executable, MOTOR, "--root", raiz, "--severity", "erro"],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            primeira = ""
            for linha in proc.stdout.splitlines():
                if linha.strip() and not linha.startswith("check-artifacts:"):
                    primeira = linha.strip()
                    break
            return False, "lint exit %d — %s" % (proc.returncode,
                                                 primeira or "sem achado impresso")
        if not os.path.isfile(VERIFY):
            return False, ("framework/metrics/verify.sh ausente: a cadeia de transições "
                           "não foi verificada, e ausência de medição não é aprovação")
        proc = subprocess.run(["bash", VERIFY, "--root", raiz],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            primeira = ""
            for linha in proc.stdout.splitlines():
                # O verify.sh ganhou CAMADAS na v0.9.0, e o prefixo do achado passou de
                # "achado:" para "achado [camada N · regra · severidade]". Casar o prefixo
                # antigo faria este diagnóstico virar "sem achado impresso" para TODO
                # output reprovado — o veredito continuaria certo e a mensagem, inútil.
                if linha.strip().startswith("achado"):
                    primeira = linha.strip()
                    break
            return False, "verify.sh exit %d — %s" % (proc.returncode,
                                                      primeira or "sem achado impresso")
        return True, "lint exit 0 e verify.sh exit 0 (sem achado de erro em camada nenhuma)"
    if cfg["veredito"] == "sem-artefato":
        encontrados = []
        for padrao in cfg["globs_proibidos"]:
            encontrados += [os.path.relpath(p, raiz)
                            for p in glob.glob(os.path.join(raiz, padrao))]
        if encontrados:
            return False, "artefato gerado onde a aprovação é NÃO gerar: %s" % \
                ", ".join(sorted(encontrados))
        return True, "nenhum artefato proibido"
    ok, motivo = exigir_artefatos(cfg, raiz)
    if not ok:
        return False, motivo
    proc = subprocess.run([sys.executable, MOTOR, "--root", raiz, "--severity", "erro"],
                          capture_output=True, text=True)
    if proc.returncode == 0:
        return True, "lint exit 0"
    primeira = ""
    for linha in proc.stdout.splitlines():
        if linha.strip() and not linha.startswith("check-artifacts:"):
            primeira = linha.strip()
            break
    return False, "lint exit %d — %s" % (proc.returncode, primeira or "sem achado impresso")


# --------------------------------------------------- 3. matriz cenário x execução
matriz = {}
for cid in sorted(cenarios):
    matriz[cid] = {}
    for ex in execs:
        raiz = os.path.join(outputs, ex, cid)
        if not os.path.isdir(raiz):
            matriz[cid][ex] = (None, "execução ausente")
            continue
        matriz[cid][ex] = veredito(cenarios[cid], raiz)

if not os.path.isfile(MOTOR):
    achados.append("motor de lint ausente: %s" % MOTOR)

# --------------------------------------------------- 4. saída
largura = max([len(c) for c in matriz] + [8]) if matriz else 8
print("harness — alvo: %d/%d por cenário · execuções encontradas: %d"
      % (alvo, execucoes_esperadas, len(execs)))
if dir_cenarios:
    print("cenários lidos de: %s" % DIR_CENARIOS)
print("")
print("%-*s  %s  %s" % (largura, "cenário", "  ".join("%-8s" % e for e in execs), "taxa"))
taxas = {}
for cid in sorted(matriz):
    celulas = []
    aprovados = 0
    presentes = 0
    for ex in execs:
        ok, motivo = matriz[cid][ex]
        if ok is None:
            celulas.append("%-8s" % "-")
            continue
        presentes += 1
        if ok:
            aprovados += 1
            celulas.append("%-8s" % "ok")
        else:
            celulas.append("%-8s" % "FALHA")
    taxas[cid] = (aprovados, presentes)
    print("%-*s  %s  %d/%d" % (largura, cid, "  ".join(celulas), aprovados, presentes))
print("")

for cid in sorted(matriz):
    for ex in execs:
        ok, motivo = matriz[cid][ex]
        if ok is False:
            print("  %s/%s: %s" % (ex, cid, motivo))

for cid in sorted(taxas):
    aprovados, presentes = taxas[cid]
    if presentes == 0:
        achados.append("cenário %s não tem NENHUMA execução no diretório de outputs: a "
                       "medição dele não aconteceu, e ausência de medição não é aprovação"
                       % cid)
        continue
    if presentes < execucoes_esperadas:
        achados.append("cenário %s tem %d execuções e o protocolo exige %d: medição "
                       "reduzida é dívida, não resultado"
                       % (cid, presentes, execucoes_esperadas))
    if aprovados < alvo:
        achados.append("cenário %s atingiu %d/%d e o alvo é %d: reprovado. O defeito é "
                       "presumido NO FRAMEWORK (template ambíguo, regra inverificável, "
                       "enunciado que não corresponde ao template) até prova em contrário"
                       % (cid, aprovados, presentes, alvo))

# --------------------------------------------------- 5. regressão de taxa
if baseline:
    if not os.path.isfile(baseline):
        achados.append("baseline %s não existe: sem ele a regressão de taxa não pode ser "
                       "aferida (fail-closed)" % baseline)
    else:
        try:
            with open(baseline, encoding="utf-8") as fh:
                anterior = json.load(fh)
        except Exception as exc:
            achados.append("baseline %s ilegível: %s" % (baseline, exc))
            anterior = None
        if isinstance(anterior, dict):
            for cid in sorted(taxas):
                ant = anterior.get(cid)
                if not isinstance(ant, (int, float)):
                    continue
                aprovados, presentes = taxas[cid]
                if presentes == 0:
                    continue
                atual = 1.0 * aprovados / presentes
                if atual < ant:
                    achados.append(
                        "REGRESSÃO de taxa no cenário %s: %.2f agora, %.2f no baseline. "
                        "Queda de taxa ainda acima do alvo é o sinal que antecede a queda "
                        "abaixo dele, e bloqueia release." % (cid, atual, ant))
        elif anterior is not None:
            achados.append("baseline %s não é objeto JSON" % baseline)

print("TAXAS_MEDIDAS=%s" % json.dumps(
    {c: (1.0 * a / p if p else None) for c, (a, p) in sorted(taxas.items())},
    ensure_ascii=False))

if niveis_lidos:
    # Para a linha de base da DEC-014: a distribuição dos níveis, e não só a taxa.
    print("NIVEIS_LIDOS=%s" % json.dumps(niveis_lidos, ensure_ascii=False, sort_keys=True))

for a in achados:
    print("  achado: " + a)
if achados:
    print("harness/run.sh: FAIL")
    raise SystemExit(1)
print("harness/run.sh: PASS")
PY
