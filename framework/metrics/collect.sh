#!/usr/bin/env bash
# AI SLDC Framework — coletor DETERMINÍSTICO de métricas de entrega.
#
# Uso: collect.sh <PR> [<PR>…]
#      collect.sh --gh ausente <PR>      força o ramo sem `gh` (prova do ramo degradado)
#
# Saída: fragmento JSON em stdout, pronto para entrar no bloco `metrics` de
# .ai/deliveries/_archive/<delivery-id>-audit.json.
#
# ============================================================== ESTE SCRIPT NUNCA ESTIMA
# Nenhum número sai daqui sem ter sido LIDO de uma fonte. Campo que não pôde ser medido sai
# `null`, e `null` significa exatamente "sem fonte" — nunca "zero", nunca "provavelmente
# isso", nunca a média de outra entrega.
#
# A regra não é estilística. Métrica estimada é fabricação, e é a forma de fabricação mais
# difícil de desfazer: ela entra num relatório, o relatório é citado numa decisão, e ninguém
# volta para perguntar de onde veio o número. `null` num relatório aparece como "sem fonte"
# e produz a pergunta certa.
#
# ===================================================================== SEM `gh`, TUDO NULL
# Sem `gh` no PATH, ou com `gh` não autenticado, TODO campo que dependeria dele sai `null`
# — e o motivo vai DECLARADO na própria saída, em `_nao_coletado`. O coletor não adivinha o
# que o GitHub teria respondido, e não omite o fato de não ter perguntado.
#
# ================================================================== O QUE NÃO É COLETÁVEL
# `ci_green_first_try` sai `null` SEMPRE que não houver fonte. Ele não é inferido de
# "nenhuma falha visível" nem do estado final da última execução: "verde de primeira" é uma
# afirmação sobre a PRIMEIRA execução, e a primeira execução de um PR não é derivável da
# última.
#
# `lead_time_*` e `human_wait_hours` NÃO saem daqui: eles são derivados das `transitions` do
# estado da entrega, que é offline, e quem os deriva é .ai/skills/delivery-metrics.md. Um
# coletor que também os calculasse seria um segundo lugar derivando o mesmo número.
set -u

GH_MODO="auto"
PRS=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --gh)
      shift
      [ "$#" -gt 0 ] || { echo "erro: --gh exige auto, presente ou ausente" >&2; exit 1; }
      case "$1" in
        auto|presente|ausente) GH_MODO="$1" ;;
        *) echo "erro: --gh aceita auto, presente ou ausente" >&2; exit 1 ;;
      esac
      shift ;;
    -h|--help)
      echo "uso: collect.sh <PR> [<PR>…] [--gh auto|presente|ausente]"; exit 0 ;;
    -*) echo "erro: argumento desconhecido: $1" >&2; exit 1 ;;
    *) PRS="$PRS
$1"; shift ;;
  esac
done

if [ -z "$(printf '%s' "$PRS" | tr -d '[:space:]')" ]; then
  echo "erro: informe ao menos um número de PR" >&2
  exit 1
fi

# Detecção de `gh`: existência no PATH E autenticação. O comando é `gh auth token`, que é
# LOCAL — `gh auth status` valida o token contra a API em algumas versões. A saída é
# descartada sem ser lida: o que interessa é o exit code, e o stdout daquele comando é um
# segredo.
GH_OK="0"
GH_MOTIVO=""
case "$GH_MODO" in
  presente) GH_OK="1" ;;
  ausente)  GH_MOTIVO="detecção de \`gh\` desligada por --gh ausente" ;;
  auto)
    if ! command -v gh >/dev/null 2>&1; then
      GH_MOTIVO="\`gh\` não está no PATH"
    elif ! gh auth token >/dev/null 2>&1; then
      GH_MOTIVO="\`gh\` está no PATH e NÃO está autenticado"
    else
      GH_OK="1"
    fi ;;
esac

exec python3 - "$GH_OK" "$GH_MOTIVO" "$PRS" <<'PY'
import json
import subprocess
import sys

gh_ok, gh_motivo, prs_bruto = sys.argv[1] == "1", sys.argv[2], sys.argv[3]
prs = [p.strip() for p in prs_bruto.splitlines() if p.strip()]

# Campos que DEPENDEM de `gh`. A lista é explícita para que a saída degradada nomeie
# exatamente o que não foi coletado, em vez de dizer "faltam dados".
CAMPOS_DEPENDENTES = ("prs_total", "request_changes_total")

# Campos que este coletor NÃO coleta, com o motivo de cada um. Eles aparecem na saída como
# `null` e com o motivo declarado: campo ausente da saída seria indistinguível de campo que
# o consumidor esqueceu de preencher.
NAO_COLETAVEIS = {
    "ci_green_first_try":
        "não há fonte determinística para 'a PRIMEIRA execução foi verde'. Derivar do "
        "estado da última execução responderia outra pergunta",
    "regressions_detected":
        "vive em regressions_detected[] do estado da entrega, escrito pela verificação",
    "followups_required_created":
        "vive em follow_ups{} do estado da entrega",
    "followups_required_closed":
        "vive em follow_ups{} do estado da entrega",
    "lead_time_total_hours":
        "derivado das transitions do estado da entrega, offline, por "
        ".ai/skills/delivery-metrics.md",
    "lead_time_by_phase_hours":
        "derivado das transitions do estado da entrega, offline",
    "human_wait_hours":
        "derivado das transitions do estado da entrega, offline",
    "tokens_by_model":
        "vive em usage_log do estado, e aceita somente números REPORTADOS pelo harness, "
        "com o campo source. Token estimado é fabricação",
}


def gh_json(args):
    """(dados, erro). Erro é texto; dados é None quando a consulta não produziu resposta
    compreensível. Fail-closed: resposta que este leitor não entende NÃO vira número."""
    try:
        proc = subprocess.run(["gh"] + args, capture_output=True, text=True, timeout=60)
    except Exception as exc:  # noqa: BLE001
        return None, "chamada ao gh falhou: %s" % exc.__class__.__name__
    if proc.returncode != 0:
        return None, "gh %s respondeu exit %d" % (" ".join(args[:3]), proc.returncode)
    try:
        return json.loads(proc.stdout), None
    except ValueError:
        return None, "gh %s não devolveu JSON" % " ".join(args[:3])


por_pr = []
erros = []
fontes = {}

if gh_ok:
    for numero in prs:
        dados, erro = gh_json(["pr", "view", numero, "--json",
                               "number,createdAt,mergedAt,state,reviews"])
        if erro is not None or not isinstance(dados, dict):
            erros.append("PR %s: %s" % (numero, erro or "resposta em forma inesperada"))
            # NÃO entra na lista com campos zerados: PR que não foi lido não é PR com
            # zero review. Entrar aqui com zeros faria a soma mentir para baixo.
            continue
        revisoes = dados.get("reviews")
        if isinstance(revisoes, list):
            pedidos = len([r for r in revisoes
                           if isinstance(r, dict) and r.get("state") == "CHANGES_REQUESTED"])
        else:
            pedidos = None
            erros.append("PR %s: campo reviews em forma inesperada; "
                         "request_changes fica null para este PR" % numero)
        por_pr.append({
            "pr": dados.get("number"),
            "created_at": dados.get("createdAt"),
            "merged_at": dados.get("mergedAt"),
            "state": dados.get("state"),
            "request_changes": pedidos,
        })

metricas = {}
if gh_ok and por_pr:
    metricas["prs_total"] = len(por_pr)
    fontes["prs"] = "collect.sh"
    pedidos = [p["request_changes"] for p in por_pr if isinstance(p["request_changes"], int)]
    if len(pedidos) == len(por_pr):
        metricas["request_changes_total"] = sum(pedidos)
        fontes["request_changes"] = "collect.sh"
    else:
        # Soma PARCIAL é pior que null: ela tem a aparência de um total.
        metricas["request_changes_total"] = None
else:
    for campo in CAMPOS_DEPENDENTES:
        metricas[campo] = None

for campo in sorted(NAO_COLETAVEIS):
    metricas.setdefault(campo, None)

metricas["sources"] = fontes

saida = {
    "_coletor": "framework/metrics/collect.sh",
    "_prs_pedidos": prs,
    "_gh": "disponível e autenticado" if gh_ok else "INDISPONÍVEL: " + (
        gh_motivo or "motivo não determinado"),
    "_nao_coletado": dict(
        [(c, NAO_COLETAVEIS[c]) for c in sorted(NAO_COLETAVEIS)]
        + ([] if gh_ok else [(c, "sem `gh`: " + (gh_motivo or "motivo não determinado"))
                             for c in CAMPOS_DEPENDENTES])),
    "_erros": erros,
    "por_pr": por_pr,
    "metrics": metricas,
}

sys.stdout.write(json.dumps(saida, ensure_ascii=False, indent=2) + "\n")

# Exit code: 0 quando a coleta terminou, 1 quando alguma consulta pedida FALHOU. Coleta
# degradada por ausência de `gh` NÃO é falha — é o ramo declarado, e ele sai 0 com todo
# campo dependente em null. Consulta pedida e quebrada é falha: `null` por não ter
# perguntado e `null` por a pergunta ter dado erro são coisas diferentes.
raise SystemExit(1 if erros else 0)
PY
