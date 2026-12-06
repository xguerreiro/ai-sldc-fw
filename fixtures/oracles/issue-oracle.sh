#!/usr/bin/env bash
# AI SLDC Framework — ORÁCULO DE ISSUE PARA FIXTURE. Não é payload e não é instalado.
#
# Uso: issue-oracle.sh <referência>
#
# Substitui a consulta ao GitHub da camada 2b de framework/metrics/verify.sh, via
# --issue-oracle. Responde pelo EXIT CODE: 0 a issue existe, 1 não existe.
#
# POR QUE ESTE ARQUIVO EXISTE
# `backlog-ref-verifiable` é a regra que a v0.9.0 existe para fazer FUNCIONAR, e regra sem
# caso falsificante é mutante vivo por construção. Testar contra o GitHub de verdade faria
# o gate depender de rede, de credencial e de uma issue que alguém pode fechar — e a
# alternativa (declarar a regra e não testá-la) é exatamente o defeito que esta versão
# corrige: na linhagem de origem a camada correspondente é código morto, e a regra que
# delega nela se apresenta como `severity: erro`.
#
# A LISTA É FECHADA E DECLARADA. As issues do exemplar e dos fixtures conformes existem; o
# resto não. O verify.sh IMPRIME a substituição do oráculo no veredito da camada, em toda
# execução, para que oráculo substituído nunca seja oráculo silencioso.
set -u

# Issues que ESTE oráculo considera existentes. 118 e 119 são as do exemplar
# (framework/examples/exemplar-l4-completo); 120 é a do fixture conforme de follow-up.
EXISTENTES="118 119 120"

[ "$#" -ge 1 ] || { echo "uso: issue-oracle.sh <referência>" >&2; exit 2; }

# Extrai o primeiro número da referência: aceita `#119`, `119` e uma URL de issue.
NUMERO="$(printf '%s' "$1" | tr -cd '0-9')"
[ -n "$NUMERO" ] || exit 1

for n in $EXISTENTES; do
  [ "$NUMERO" = "$n" ] && exit 0
done
exit 1
