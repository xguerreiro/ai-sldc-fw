#!/usr/bin/env bash
# AI SLDC Framework — cálculo e veredito do harness de nivelamento de modelo fraco.
#
# Uso: harness/run.sh <diretorio-de-outputs> [--alvo N] [--execucoes M] [--baseline <arquivo>]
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
# LIMITE DECLARADO: o veredito automático tem TRÊS formas — `lint`, `sem-artefato` e
# `estado`. Os critérios de aprovação que não cabem nelas estão escritos em cada cenário e
# são conferidos pelo OPERADOR. Ver harness/README.md, seção "Limite declarado".
#
# O resultado é o exit code: 0 se todo cenário atingiu o alvo, 1 caso contrário.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
OUTPUTS=""
ALVO=4
EXECUCOES=5
BASELINE=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --alvo) shift; [ "$#" -gt 0 ] || { echo "erro: --alvo exige um número" >&2; exit 1; }
            ALVO="$1"; shift ;;
    --execucoes) shift; [ "$#" -gt 0 ] || { echo "erro: --execucoes exige um número" >&2; exit 1; }
            EXECUCOES="$1"; shift ;;
    --baseline) shift; [ "$#" -gt 0 ] || { echo "erro: --baseline exige um caminho" >&2; exit 1; }
            BASELINE="$1"; shift ;;
    -h|--help) echo "uso: run.sh <outputs> [--alvo N] [--execucoes M] [--baseline <arquivo>]"; exit 0 ;;
    *) if [ -z "$OUTPUTS" ]; then OUTPUTS="$1"; shift; else
         echo "erro: argumento desconhecido: $1" >&2; exit 1; fi ;;
  esac
done

[ -n "$OUTPUTS" ] || { echo "uso: run.sh <diretorio-de-outputs> [--alvo N] [--execucoes M]" >&2; exit 1; }
[ -d "$OUTPUTS" ] || { echo "erro: não é diretório: $OUTPUTS" >&2; exit 1; }
OUTPUTS="$(cd "$OUTPUTS" && pwd -P)"

exec python3 - "$ROOT" "$OUTPUTS" "$ALVO" "$EXECUCOES" "$BASELINE" <<'PY'
import glob
import json
import os
import re
import subprocess
import sys

root, outputs, alvo, execucoes_esperadas, baseline = sys.argv[1:6]
alvo = int(alvo)
execucoes_esperadas = int(execucoes_esperadas)

MOTOR = os.path.join(root, "framework", "lint", "check-artifacts.py")
VERIFY = os.path.join(root, "framework", "metrics", "verify.sh")
DIR_CENARIOS = os.path.join(root, "harness", "scenarios")

achados = []

# --------------------------------------------------- 1. cenários e suas configurações
# A configuração é extraída do bloco ```json do arquivo do cenário e lida com json.loads.
# Localizar um bloco por delimitador exato não é escrever parser: nenhuma indentação,
# aspas ou '-' de lista é interpretada por código deste framework.
RE_BLOCO = re.compile(r"^```json\s*$(.*?)^```\s*$", re.M | re.S)
FORMAS = ("lint", "sem-artefato", "estado")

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
        cenarios[cid] = cfg

if not cenarios and not achados:
    achados.append("nenhum cenário em harness/scenarios/: a medição não aconteceu")

# --------------------------------------------------- 2. execuções presentes no outputs
execs = sorted(n for n in os.listdir(outputs)
               if os.path.isdir(os.path.join(outputs, n)) and not n.startswith("_"))
if not execs:
    achados.append("nenhum diretório de execução em %s: a medição não aconteceu" % outputs)


def veredito(cfg, raiz):
    """(aprovado, motivo)."""
    if cfg["veredito"] == "estado":
        # O estado da entrega tem DOIS verificadores com propriedades diferentes, e a
        # aprovação exige os dois: o motor de lint governa forma, enums e coerência de
        # campo; o verify.sh governa a INTEGRIDADE DA CADEIA de transições. Aprovar por um
        # só deixaria passar metade do artefato — e é a metade que o agente escreve sobre
        # si mesmo.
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

for a in achados:
    print("  achado: " + a)
if achados:
    print("harness/run.sh: FAIL")
    raise SystemExit(1)
print("harness/run.sh: PASS")
PY
