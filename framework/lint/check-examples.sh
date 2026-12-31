#!/usr/bin/env bash
# AI SLDC Framework — verificador dos EXEMPLARES.
#
# Uso: check-examples.sh [--root <caminho-do-framework>]
#
# ===================================================================== POR QUE ELE EXISTE
# O exemplar é a TERCEIRA peça da regra de ouro: executor real, caso falsificante e
# exemplar conforme. E é a peça que apodrece em silêncio, porque ninguém a executa —
# **exemplar não-conforme ensina o erro por few-shot**. Um artefato legítimo com uma seção
# errada é mostrado a cada agente que vai preencher o seu, e o erro se replica com a
# autoridade de um exemplo oficial.
#
# ============================================================== DIVISÃO COM OS OUTROS GATES
#   check 6 de validate-source.sh  — a SUÍTE adversarial do motor, mais o exemplar de
#                                    `exemplar-conforme` passando limpo.
#   checks/walking-skeleton.sh     — a COMPOSIÇÃO da máquina de estados: os guards ativos,
#                                    exercitados ao longo da cadeia do exemplar.
#   este script                    — a CONFORMIDADE do exemplar como alvo de few-shot:
#                                    severidade `erro` sem tolerância, cobertura
#                                    template ↔ exemplar, regras de contexto, e as camadas
#                                    2b, 3 e 4 do verify.sh com caso falsificante.
#
# Os três rodam o mesmo motor sobre o mesmo exemplar em dois deles, e isso é deliberado:
# não é a mesma REGRA em dois lugares (o que drifta), é o mesmo EXECUTOR consumido por
# gates que respondem perguntas diferentes.
#
# ===================================================== CINCO PASSOS, MAIS AS DUAS CAMADAS
#   passo 1  monta cada exemplar e roda check-artifacts.py --severity erro (SEM tolerância)
#   passo 2  roda metrics/verify.sh sobre o estado de cada exemplar
#   passo 3  todo template de artefato de GUARD tem exemplar correspondente — a lista é
#            DERIVADA de framework/templates/ e de framework/lint/rules.yaml, nunca escrita
#            à mão: template novo sem exemplar é FAIL no mesmo commit
#   passo 4  os exemplos de .ai/context/ contra as regras de contexto, incluindo o teto de
#            linhas, que NÃO é regra do motor
#   passo 5  as camadas 2b, 3 e 4 de metrics/verify.sh contra fixtures/metrics-layers/ —
#            herdado do passo 0 do esqueleto ambulante, e é o que dá caso falsificante a
#            backlog-ref-verifiable, a archive-immutable e a slice-commit-evidence
#
# TODOS os passos correm SEMPRE; o exit code agrega. Nenhum passo fica atrás de
# "if falhou_antes".
#
# O resultado é o exit code: 0 conforme, 1 com os achados nomeados.
set -u

ROOT="$(cd "$(dirname "$0")/../.." && pwd -P)"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --root exige um caminho" >&2; exit 1; }
      ROOT="$(cd "$1" && pwd -P)"; shift ;;
    -h|--help) echo "uso: check-examples.sh [--root <caminho>]"; exit 0 ;;
    *) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done

exec python3 - "$ROOT" <<'PY'
import fnmatch
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

root = sys.argv[1]

EXEMPLOS = os.path.join(root, "framework", "examples")
TEMPLATES = os.path.join(root, "framework", "templates")
CATALOGO = os.path.join(root, "framework", "lint", "rules.yaml")
MOTOR = os.path.join(root, "framework", "lint", "check-artifacts.py")
VERIFY = os.path.join(root, "framework", "metrics", "verify.sh")
ORACULO = os.path.join(root, "fixtures", "oracles", "issue-oracle.sh")
CAMADAS = os.path.join(root, "fixtures", "metrics-layers")

TEMPLATE_DO_ESTADO = "delivery-state.md"


def _teto_de_contexto(caminho_do_motor):
    """O teto NÃO é redeclarado aqui: é LIDO da constante do motor.

    Antes da v1.0.0 o teto era um gate só deste script, com o número escrito nele. Ele agora
    é a regra context-line-budget, cujo dono é o motor — e duas declarações do mesmo teto em
    dois executores é a trava que existe em dois lugares e concorda em nenhum. Fail-closed:
    constante que não se acha é achado, nunca um padrão silencioso."""
    try:
        with open(caminho_do_motor, encoding="utf-8") as fh:
            fonte = fh.read()
    except OSError:
        return None
    m = re.search(r"^CONTEXT_TETO_LINHAS\s*=\s*(\d+)\s*$", fonte, re.M)
    return int(m.group(1)) if m is not None else None


CONTEXT_TETO_LINHAS = _teto_de_contexto(MOTOR)

falhas = []


def falha(passo, texto):
    falhas.append("passo %s: %s" % (passo, texto))


def ok(texto):
    sys.stdout.write("    ok: %s\n" % texto)


def exemplos():
    if not os.path.isdir(EXEMPLOS):
        return []
    return [n for n in sorted(os.listdir(EXEMPLOS))
            if os.path.isdir(os.path.join(EXEMPLOS, n))]


nomes_de_exemplo = exemplos()
if not nomes_de_exemplo:
    falha("0", "framework/examples/ não tem nenhum exemplar: a terceira peça da regra de "
               "ouro não existe, e ausência de medição não é aprovação")

# ============================================================================== passo 1
# Severidade `erro`, SEM a tolerância que uma entrega em voo tem. O exemplar é o alvo que
# os filhos imitam: aceitar nele o que se aceita numa entrega em andamento é ensinar a
# tolerância como se fosse o padrão.
sys.stdout.write("passo 1 — cada exemplar passa limpo em --severity erro\n")
if not os.path.isfile(MOTOR):
    falha("1", "framework/lint/check-artifacts.py ausente")
else:
    for nome in nomes_de_exemplo:
        origem = os.path.join(EXEMPLOS, nome)
        tmp = tempfile.mkdtemp(prefix="aisldc-examples-")
        try:
            # O exemplar é montado numa árvore temporária, e o TEMPLATE DO ESTADO vai com
            # ele para .ai/templates/. Nesta implementação o motor lê os enums de
            # constantes próprias — confrontadas com o esqueleto do template pelo check 1
            # de validate-source.sh —, então a cópia não muda a resolução do enum: ela
            # existe para que a árvore avaliada seja um fragmento FIEL de repositório
            # filho, que é o que o exemplar afirma ser. Dizer que ela resolve o enum seria
            # repetir uma justificativa que não vale aqui.
            destino = os.path.join(tmp, nome)
            shutil.copytree(origem, destino)
            tpl = os.path.join(root, "framework", "templates", TEMPLATE_DO_ESTADO)
            if os.path.isfile(tpl):
                alvo_tpl = os.path.join(destino, ".ai", "templates")
                os.makedirs(alvo_tpl, exist_ok=True)
                shutil.copy(tpl, os.path.join(alvo_tpl, TEMPLATE_DO_ESTADO))
            else:
                falha("1", "framework/templates/%s ausente: o exemplar seria avaliado num "
                           "fragmento que não corresponde a instalação nenhuma"
                           % TEMPLATE_DO_ESTADO)
            proc = subprocess.run(
                [sys.executable, MOTOR, "--root", destino, "--severity", "erro",
                 "--gh", "ausente", "--json"],
                capture_output=True, text=True)
            try:
                achados = json.loads(proc.stdout) if proc.stdout.strip() else []
            except ValueError:
                achados = None
            if achados is None:
                falha("1", "o motor não emitiu JSON ao avaliar o exemplar %s (exit %d)"
                           % (nome, proc.returncode))
            elif achados:
                falha("1", "o exemplar %s produziu %d achado(s) em severidade erro. "
                           "Exemplar não-conforme ensina o erro por few-shot:"
                           % (nome, len(achados)))
                for a in achados:
                    falha("1", "  %s em %s: %s"
                               % (a.get("regra"), a.get("caminho"),
                                  str(a.get("mensagem"))[:160]))
            elif proc.returncode != 0:
                falha("1", "o exemplar %s não produziu achado e o motor devolveu exit %d"
                           % (nome, proc.returncode))
            else:
                ok("%s: zero achados em --severity erro" % nome)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

# ============================================================================== passo 2
sys.stdout.write("passo 2 — metrics/verify.sh sobre o estado de cada exemplar\n")
if not os.path.isfile(VERIFY):
    falha("2", "framework/metrics/verify.sh ausente")
elif not os.path.isfile(ORACULO):
    falha("2", "fixtures/oracles/issue-oracle.sh ausente: sem o oráculo declarado, a "
               "camada 2b sobre o exemplar dependeria de rede e de uma issue de verdade")
else:
    for nome in nomes_de_exemplo:
        origem = os.path.join(EXEMPLOS, nome)
        if not os.path.isdir(os.path.join(origem, ".ai", "deliveries")):
            ok("%s: sem .ai/deliveries/ — nada a verificar" % nome)
            continue
        proc = subprocess.run(
            ["bash", VERIFY, "--root", origem, "--gh", "presente",
             "--issue-oracle", "bash " + ORACULO, "--json"],
            capture_output=True, text=True)
        try:
            saida = json.loads(proc.stdout) if proc.stdout.strip() else None
        except ValueError:
            saida = None
        if saida is None:
            falha("2", "verify.sh não emitiu JSON sobre o exemplar %s (exit %d): %s"
                       % (nome, proc.returncode,
                          (proc.stderr or proc.stdout).strip()[:200]))
            continue
        erros = [a for a in saida.get("achados", [])
                 if isinstance(a, dict) and a.get("severidade") == "erro"]
        if erros or proc.returncode != 0:
            falha("2", "verify.sh reprovou o exemplar %s (exit %d):"
                       % (nome, proc.returncode))
            for a in erros:
                falha("2", "  camada %s · %s: %s"
                           % (a.get("camada"), a.get("regra"),
                              str(a.get("mensagem"))[:160]))
            continue
        executadas = [c.get("numero") for c in saida.get("camadas", [])
                      if isinstance(c, dict) and c.get("executada")]
        ok("%s: verify.sh verde · camadas executadas: %s"
           % (nome, ", ".join(str(c) for c in executadas) or "nenhuma"))

# ============================================================================== passo 3
# A LISTA É DERIVADA, NUNCA ESCRITA À MÃO. Lista escrita à mão é lista que a próxima fase
# esquece de atualizar: o template novo entra, ninguém acrescenta a linha, e a cobertura
# cai sem nada acusar.
sys.stdout.write("passo 3 — todo template de artefato de GUARD tem exemplar\n")


def padroes_do_template(caminho, stem):
    """Padrões de nome de instância do template.

    Primeiro a declaração explícita do próprio template ('Nome do arquivo da instância:
    `x`'), que é onde três deles já a traziam. Sem declaração, as duas formas usuais: o
    nome do template e o nome do template com sufixo de id."""
    try:
        texto = open(caminho, encoding="utf-8").read()
    except OSError:
        return [stem + ".md"]
    m = re.search(r"Nome do arquivo da inst[âa]ncia:\s*\**`([^`]+)`", texto)
    if m is not None:
        return [generaliza(m.group(1))]
    return [stem + ".md", stem + "-*.md"]


def generaliza(nome):
    """Converte um nome de instância declarado em GLOB: NNN e <...> viram curinga."""
    t = re.sub(r"<[^>]*>", "*", nome)
    t = re.sub(r"NNN+", "*", t)
    return t


def probe(padrao):
    """Nome concreto que casa com o padrão, para confronto nos dois sentidos."""
    return padrao.replace("*", "x")


# ---- alvos específicos do catálogo, dentro de .ai/deliveries/
# Lido pelo leitor ÚNICO (checks/catalog-reader.py), nunca com json.load puro — ver a
# docstring dele. FAIL-CLOSED na ausência do leitor: sem fallback, de propósito.
alvos = set()
catalogo = None
_lp = os.path.join(root, "checks", "catalog-reader.py")
if not os.path.isfile(_lp):
    falha("3", "checks/catalog-reader.py ausente: o catálogo não pode ser lido com a "
               "trava de chave duplicada, e não há fallback (fail-closed)")
else:
    sys.dont_write_bytecode = True
    try:
        _spec = importlib.util.spec_from_file_location("aisldc_catalog_reader", _lp)
        _leitor = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_leitor)
    except Exception as exc:
        falha("3", "checks/catalog-reader.py não pôde ser importado: %s: %s"
                   % (exc.__class__.__name__, exc))
    else:
        catalogo, _problemas = _leitor.ler_catalogo(CATALOGO, "framework/lint/rules.yaml")
        for _p in _problemas:
            falha("3", _p)
if isinstance(catalogo, dict) and isinstance(catalogo.get("regras"), list):
    for r in catalogo["regras"]:
        if not isinstance(r, dict):
            continue
        bruto = r.get("target")
        if not isinstance(bruto, str):
            continue
        # Target composto: `A + B`. Tokeniza por espaço e `+`.
        for token in re.split(r"[\s+]+", bruto):
            if not token.startswith(".ai/deliveries/"):
                continue
            base = token.rstrip("/").split("/")[-1]
            if not base or base in ("*", "*.md", "*.json"):
                continue   # catch-all: não nomeia artefato nenhum
            alvos.add(base)

if alvos:
    ok("%d alvo(s) específico(s) derivado(s) do catálogo: %s"
       % (len(alvos), ", ".join(sorted(alvos))))

# ---- exemplares em disco, por nome de arquivo
arquivos_de_exemplo = {}
for nome in nomes_de_exemplo:
    base = os.path.join(EXEMPLOS, nome)
    for atual, dirs, nomes in os.walk(base):
        dirs[:] = sorted(dirs)
        for arq in sorted(nomes):
            arquivos_de_exemplo.setdefault(arq, []).append(
                os.path.relpath(os.path.join(atual, arq), root))

templates = []
if not os.path.isdir(TEMPLATES):
    falha("3", "framework/templates/ ausente")
else:
    templates = [n for n in sorted(os.listdir(TEMPLATES)) if n.endswith(".md")]

de_guard = []
cobertos_por_template = set()
for nome_tpl in templates:
    stem = nome_tpl[:-len(".md")]
    padroes = padroes_do_template(os.path.join(TEMPLATES, nome_tpl), stem)
    casados = []
    for p in padroes:
        for alvo in sorted(alvos):
            if fnmatch.fnmatch(probe(p), alvo) or fnmatch.fnmatch(probe(alvo), p):
                casados.append((p, alvo))
    if not casados:
        continue
    de_guard.append(nome_tpl)
    for _p, alvo in casados:
        cobertos_por_template.add(alvo)
    encontrados = []
    for p, _alvo in casados:
        for arq in sorted(arquivos_de_exemplo):
            if fnmatch.fnmatch(arq, p):
                encontrados.extend(arquivos_de_exemplo[arq])
    if not encontrados:
        falha("3", "o template %s é artefato de GUARD (alvo do catálogo: %s) e NÃO tem "
                   "exemplar correspondente em framework/examples/. Exemplar ausente é a "
                   "terceira peça da regra de ouro faltando, e template sem exemplar "
                   "ensina a forma sem ensinar o preenchimento"
                   % (nome_tpl, ", ".join(sorted(set(a for _p, a in casados)))))
    else:
        ok("%s -> %s" % (nome_tpl, ", ".join(sorted(set(encontrados)))))

# Confronto no SENTIDO INVERSO: alvo específico do catálogo que nenhum template cobre é
# regra que avalia artefato de que ninguém conhece a forma.
for alvo in sorted(alvos - cobertos_por_template):
    falha("3", "o catálogo tem regra com alvo específico %r e NENHUM template de "
               "framework/templates/ descreve esse artefato: regra que avalia artefato "
               "sem template cobra uma forma que o framework não ensina" % alvo)

if de_guard:
    ok("%d template(s) de artefato de guard, de %d templates no total"
       % (len(de_guard), len(templates)))

# ============================================================================== passo 4
# As CINCO regras de conteúdo de .ai/context/ são do motor (context-summary-section,
# context-pattern-evidence, context-debt-alternative, context-format-stub e
# context-line-budget) e já correram no passo 1, com severidade `erro`.
#
# O QUE ESTE PASSO AINDA FAZ, e por que não é duplicação: ele CONFRONTA a contagem. O motor
# diz "este arquivo está conforme"; este passo conta os blocos de padrão, as linhas de
# evidência e as linhas do arquivo, e reprova quando a contagem não fecha. Um bloco sem
# evidência que o motor não tenha visto significaria que a regra e este passo discordam
# sobre o que é um bloco — e é exatamente o tipo de divergência que nenhum dos dois acusa
# sozinho.
#
# O TETO é lido da constante do motor, nunca redeclarado aqui.
sys.stdout.write("passo 4 — exemplos de .ai/context/ contra as regras de contexto\n")
if CONTEXT_TETO_LINHAS is None:
    falha("4", "não encontrei a constante CONTEXT_TETO_LINHAS em %s: o teto de "
               "context-line-budget tem UM dono, e sem ler a constante este passo "
               "redeclararia o número — fail-closed" % os.path.relpath(MOTOR, root))
RE_PADRAO = re.compile(r"^##\s+Padr[ãa]o:\s*(.+?)\s*$")
contextos = 0
for nome in nomes_de_exemplo:
    base = os.path.join(EXEMPLOS, nome, ".ai", "context")
    if not os.path.isdir(base):
        continue
    for arq in sorted(os.listdir(base)):
        if not arq.endswith(".md") or arq == "README.md":
            continue
        rel = os.path.relpath(os.path.join(base, arq), root)
        try:
            texto = open(os.path.join(base, arq), encoding="utf-8").read()
        except OSError as exc:
            falha("4", "%s ilegível: %s" % (rel, exc.__class__.__name__))
            continue
        contextos += 1
        linhas = texto.splitlines()
        if not any(l.strip().lower().startswith("## resumo") for l in linhas):
            falha("4", "%s sem a seção '## Resumo': a regra de leitura em dois tempos "
                       "começa por ela, e sem ela o arquivo é lido inteiro sempre" % rel)
        blocos = [m.group(1) for m in (RE_PADRAO.match(l) for l in linhas) if m]
        if not blocos:
            falha("4", "%s sem nenhum bloco '## Padrão: <nome>': arquivo de contexto com "
                       "resumo e nada mais passa no motor e não ensina padrão nenhum" % rel)
        # Evidência POR PADRÃO: o motor já cobra isso (context-pattern-evidence), e aqui o
        # confronto é de CONTAGEM — um bloco sem evidência que o motor não tenha visto
        # significaria que a regra e este passo discordam sobre o que é um bloco.
        evidencias = len([l for l in linhas
                          if l.strip().lower().startswith(("- evidência:", "- evidencia:"))])
        if evidencias < len(blocos):
            falha("4", "%s tem %d bloco(s) de padrão e %d linha(s) de evidência: cada "
                       "padrão cita o arquivo que o exemplifica"
                       % (rel, len(blocos), evidencias))
        if CONTEXT_TETO_LINHAS is not None and len(linhas) > CONTEXT_TETO_LINHAS:
            falha("4", "%s tem %d linhas e o teto é %d: arquivo de contexto acima do teto "
                       "deixa de ser lido, e o que não é lido não governa nada"
                       % (rel, len(linhas), CONTEXT_TETO_LINHAS))
        else:
            ok("%s: %d linha(s) (teto %s, lido do motor), %d padrão(ões), resumo presente"
               % (rel, len(linhas), CONTEXT_TETO_LINHAS, len(blocos)))
if contextos == 0:
    falha("4", "nenhum arquivo de .ai/context/ em nenhum exemplar: as cinco regras de "
               "contexto ficaram sem exemplar conforme")

# ============================================================================== passo 5
# AS CAMADAS 2b E 3 COM CASO FALSIFICANTE. Herdado do passo 0 do esqueleto ambulante, que
# fazia o mesmo pela camada 1 — e é o que torna `backlog-ref-verifiable` uma regra que
# EXECUTA, em vez de uma regra declarada com executor nomeado que não roda.
sys.stdout.write("passo 5 — camadas 2b, 3 e 4 do verify.sh contra os fixtures\n")
manifesto = os.path.join(CAMADAS, "MANIFEST.json")
if not os.path.isfile(VERIFY):
    pass  # já acusado no passo 2
elif not os.path.isfile(manifesto):
    falha("5", "fixtures/metrics-layers/MANIFEST.json ausente: sem falsificante, as "
               "camadas 2b e 3 não têm prova de que mordem (ausência de medição não é "
               "aprovação)")
else:
    try:
        with open(manifesto, encoding="utf-8") as fh:
            cfg = json.load(fh)
    except Exception as exc:
        cfg = None
        falha("5", "MANIFEST.json de fixtures/metrics-layers não é legível: %s: %s"
                   % (exc.__class__.__name__, exc))

    def confere(nome_caso, saida, codigo, caso):
        problemas = []
        achados = saida.get("achados", []) if isinstance(saida, dict) else []
        for par in caso.get("espera", []) or []:
            regra, fragmento = par[0], par[1]
            casados = [a for a in achados
                       if isinstance(a, dict) and a.get("regra") == regra]
            if not casados:
                problemas.append(
                    "a regra %s NÃO reprovou. Regras que reprovaram: %s"
                    % (regra, ", ".join(sorted(set(
                        str(a.get("regra")) for a in achados))) or "nenhuma"))
                continue
            if not any(fragmento in str(a.get("mensagem", "")) for a in casados):
                problemas.append(
                    "a regra %s reprovou por OUTRO motivo: nenhuma mensagem contém %r"
                    % (regra, fragmento))
            esperada = caso.get("severidade_esperada")
            if esperada is not None:
                obtidas = set(a.get("severidade") for a in casados)
                if obtidas != {esperada}:
                    problemas.append("severidade de %s era %s e deveria ser %r"
                                     % (regra, sorted(str(o) for o in obtidas), esperada))
        if caso.get("tipo") == "legitimo":
            indevidos = [a for a in achados
                         if isinstance(a, dict) and a.get("regra") == caso.get("regra")]
            if indevidos:
                problemas.append(
                    "falso-positivo: a regra %s reprovou fixture legítimo: %s"
                    % (caso.get("regra"),
                       " | ".join(str(a.get("mensagem"))[:140] for a in indevidos)))
        nao_executada = caso.get("camada_nao_executada")
        if nao_executada is not None:
            camadas = saida.get("camadas", []) if isinstance(saida, dict) else []
            achou = [c for c in camadas
                     if isinstance(c, dict) and str(c.get("numero")) == nao_executada]
            if not achou:
                problemas.append("a camada %s não apareceu no relatório de camadas"
                                 % nao_executada)
            elif achou[0].get("executada"):
                problemas.append(
                    "a camada %s se declarou EXECUTADA, e o caso exige que ela se declare "
                    "NÃO EXECUTADA — silêncio e falsa execução são a mesma doença"
                    % nao_executada)
        esperado = caso.get("exit")
        if esperado is not None and codigo != esperado:
            problemas.append("exit code era %d e deveria ser %d" % (codigo, esperado))
        return problemas

    # ---- camada 2b
    for caso in (cfg or {}).get("camada_2b", []) or []:
        nome_caso = caso.get("nome", "(sem nome)")
        estado = os.path.join(CAMADAS, caso.get("estado", ""))
        if not os.path.isfile(estado):
            falha("5", "caso %s cita o estado %r, que NÃO existe em disco"
                       % (nome_caso, caso.get("estado")))
            continue
        cmd = ["bash", VERIFY, estado, "--gh", caso.get("gh", "auto"), "--json"]
        if caso.get("oraculo"):
            if not os.path.isfile(ORACULO):
                falha("5", "caso %s pede o oráculo e fixtures/oracles/issue-oracle.sh não "
                           "existe" % nome_caso)
                continue
            cmd += ["--issue-oracle", "bash " + ORACULO]
        if caso.get("merge_gate"):
            cmd += ["--merge-gate"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        try:
            saida = json.loads(proc.stdout) if proc.stdout.strip() else None
        except ValueError:
            saida = None
        if saida is None:
            falha("5", "caso %s: verify.sh não emitiu JSON (exit %d): %s"
                       % (nome_caso, proc.returncode,
                          (proc.stderr or proc.stdout).strip()[:200]))
            continue
        problemas = confere(nome_caso, saida, proc.returncode, caso)
        if problemas:
            falha("5", "caso %s REPROVOU:" % nome_caso)
            for p in problemas:
                falha("5", "  " + p)
        else:
            ok("camada 2b · %s" % nome_caso)

    # ---- camada 3: precisa de um repositório git de verdade, porque a camada compara o
    # instante do último COMMIT com o closed_at declarado dentro do arquivo.
    for caso in (cfg or {}).get("camada_3", []) or []:
        nome_caso = caso.get("nome", "(sem nome)")
        fonte = os.path.join(CAMADAS, caso.get("audit", ""))
        if not os.path.isfile(fonte):
            falha("5", "caso %s cita o registro %r, que NÃO existe em disco"
                       % (nome_caso, caso.get("audit")))
            continue
        tmp = tempfile.mkdtemp(prefix="aisldc-camada3-")
        try:
            destino = os.path.join(tmp, ".ai", "deliveries", "_archive")
            os.makedirs(destino, exist_ok=True)
            shutil.copy(fonte, os.path.join(destino, "FEATURE-001-audit.json"))
            ambiente = dict(os.environ)
            ambiente.update({
                "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@local",
                "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@local",
            })
            git_ok = True
            for args in (["init", "-q"], ["add", "-A"],
                         ["commit", "-q", "-m", "fixture da camada 3"]):
                p = subprocess.run(["git", "-C", tmp] + args, capture_output=True,
                                   text=True, env=ambiente)
                if p.returncode != 0:
                    falha("5", "caso %s: git %s falhou (exit %d): %s"
                               % (nome_caso, args[0], p.returncode,
                                  (p.stderr or p.stdout).strip()[:160]))
                    git_ok = False
                    break
            if git_ok:
                proc = subprocess.run(
                    ["bash", VERIFY, "--root", tmp, "--gh", "ausente", "--json"],
                    capture_output=True, text=True)
                try:
                    saida = json.loads(proc.stdout) if proc.stdout.strip() else None
                except ValueError:
                    saida = None
                if saida is None:
                    falha("5", "caso %s: verify.sh não emitiu JSON (exit %d)"
                               % (nome_caso, proc.returncode))
                else:
                    problemas = confere(nome_caso, saida, proc.returncode, caso)
                    if problemas:
                        falha("5", "caso %s REPROVOU:" % nome_caso)
                        for p in problemas:
                            falha("5", "  " + p)
                    else:
                        ok("camada 3 · %s" % nome_caso)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # ---- camada 4: um repositório git por caso, com um commit por mensagem declarada.
    # O commit é a evidência que a camada confronta com o status de cada task do estado.
    for caso in (cfg or {}).get("camada_4", []) or []:
        nome_caso = caso.get("nome", "(sem nome)")
        fonte_estado = os.path.join(CAMADAS, caso.get("estado", ""))
        fonte_fatias = os.path.join(CAMADAS, caso.get("fatias", ""))
        if not os.path.isfile(fonte_estado) or not os.path.isfile(fonte_fatias):
            falha("5", "caso %s cita estado %r ou fatias %r que NÃO existem em disco"
                       % (nome_caso, caso.get("estado"), caso.get("fatias")))
            continue
        tmp = tempfile.mkdtemp(prefix="aisldc-camada4-")
        try:
            destino = os.path.join(tmp, ".ai", "deliveries", "FEATURE-001")
            os.makedirs(destino, exist_ok=True)
            shutil.copy(fonte_estado, os.path.join(destino, "delivery-state.json"))
            shutil.copy(fonte_fatias, os.path.join(destino, "intake.md"))
            ambiente = dict(os.environ)
            ambiente.update({
                "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@local",
                "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@local",
                "GIT_CEILING_DIRECTORIES": os.path.dirname(tmp),
            })
            passos = [] if caso.get("sem_git") else (
                [["init", "-q"]]
                + [["commit", "-q", "--allow-empty", "-m", msg]
                   for msg in caso.get("commits", [])])
            git_ok = True
            for args in passos:
                p = subprocess.run(["git", "-C", tmp] + args, capture_output=True,
                                   text=True, env=ambiente)
                if p.returncode != 0:
                    falha("5", "caso %s: git %s falhou (exit %d): %s"
                               % (nome_caso, args[0], p.returncode,
                                  (p.stderr or p.stdout).strip()[:160]))
                    git_ok = False
                    break
            if git_ok:
                cmd = ["bash", VERIFY, "--root", tmp, "--gh", "ausente", "--json"]
                if caso.get("severity"):
                    cmd += ["--severity", caso["severity"]]
                proc = subprocess.run(cmd, capture_output=True, text=True, env=ambiente)
                try:
                    saida = json.loads(proc.stdout) if proc.stdout.strip() else None
                except ValueError:
                    saida = None
                if saida is None:
                    falha("5", "caso %s: verify.sh não emitiu JSON (exit %d)"
                               % (nome_caso, proc.returncode))
                else:
                    problemas = confere(nome_caso, saida, proc.returncode, caso)
                    if problemas:
                        falha("5", "caso %s REPROVOU:" % nome_caso)
                        for p in problemas:
                            falha("5", "  " + p)
                    else:
                        ok("camada 4 · %s" % nome_caso)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

sys.stdout.write("\ncheck-examples: 5 passos executados · exemplares: %d · falhas: %d\n"
                 % (len(nomes_de_exemplo), len(falhas)))
for f in falhas:
    sys.stdout.write("  FALHOU %s\n" % f)
if falhas:
    sys.stdout.write("check-examples: FAIL\n")
    raise SystemExit(1)
sys.stdout.write("check-examples: PASS\n")
raise SystemExit(0)
PY
