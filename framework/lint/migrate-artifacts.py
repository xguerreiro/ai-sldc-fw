#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Migrador do formato de artefato anterior à v2.0.0 para o formato consolidado.

    python3 .ai/lint/migrate-artifacts.py                 # relatório, NADA é escrito
    python3 .ai/lint/migrate-artifacts.py --apply          # escreve e remove o legado
    python3 .ai/lint/migrate-artifacts.py --apply --keep   # escreve e PRESERVA o legado

O resultado é o exit code: 0 quando não há nada a migrar ou a migração fechou, 1 quando
algo impediu — e nunca uma migração parcial em silêncio.

POR QUE ESTE SCRIPT EXISTE, E POR QUE ELE É PAYLOAD
A v2.0.0 consolidou 19 artefatos de uma entrega Level 5 em 9. O lint lê OS DOIS FORMATOS,
então nenhuma entrega antiga quebra — mas "não quebra" não é "migrou", e um repositório que
fica para sempre com dois formatos tem dois contratos. O migrador é o que torna a
compatibilidade uma PONTE em vez de um estado permanente.

Ele é payload (instalado como `.ai/lint/migrate-artifacts.py`) porque quem precisa rodá-lo é
o repositório FILHO, onde as entregas moram. Um migrador que só existisse no repositório
central seria um aviso cujo comando não existe na máquina de quem o recebe.

A TABELA DO PAR legado -> consolidado NÃO MORA AQUI.
Ela é `LEGADO_PARA_CONSOLIDADO`, em `check-artifacts.py`, e este script a IMPORTA. Duas
declarações da mesma substituição em dois executores é a trava que existe em dois lugares e
concorda em nenhum — e aqui o custo seria pior que o normal: o lint avisaria sobre um
destino e o migrador escreveria outro.

O QUE O MIGRADOR NÃO FAZ, e está declarado:
  * não reescreve CONTEÚDO de seção, exceto o único título que colide (abaixo);
  * não inventa seção ausente — bloco que não existia no legado continua não existindo, e
    quem o cobra é a regra que o lê;
  * não toca `delivery-state.json`. O schema não mudou na v2.0.0: as chaves de
    `artifacts{}` e os booleanos de `planning{}` são SEMÂNTICOS, não nomes de arquivo, e
    passaram a marcar seção em vez de arquivo. Um migrador que reescrevesse o estado
    reescreveria o único artefato estruturado da entrega para não mudar nada nele;
  * não mexe em `_archive/`. Arquivo morto é imutável depois do `closed_at`, e quem o
    verifica é a camada 3 de `.ai/metrics/verify.sh`.

A COLISÃO DE TÍTULO, e por que ela é tratada aqui
`ai-review-*.md` e `pr-review-*.md` tinham os DOIS uma seção `## Orçamento de diff`. No
arquivo consolidado elas conviveriam, e `secao_por_titulo` devolve a PRIMEIRA que casa — a
regra da triagem leria a seção da revisão humana, em silêncio. O título do lado da revisão
humana passa a ser `## Aderência ao orçamento de diff`, como no template, e esta é a única
reescrita de título que o migrador faz.
"""

import argparse
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

try:
    import importlib.util as _ilu

    _spec = _ilu.spec_from_file_location(
        "aisldc_check_artifacts", os.path.join(AQUI, "check-artifacts.py"))
    _motor = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_motor)
except Exception as exc:  # noqa: BLE001 — fail-closed deliberado
    sys.stderr.write(
        "erro: não foi possível carregar check-artifacts.py ao lado deste script (%s: %s).\n"
        "A tabela do par legado -> consolidado mora LÁ, e não há cópia aqui: sem ela o\n"
        "migrador não sabe para onde cada arquivo vai, e adivinhar seria pior que parar.\n"
        % (exc.__class__.__name__, exc))
    raise SystemExit(1)

LEGADO_PARA_CONSOLIDADO = _motor.LEGADO_PARA_CONSOLIDADO
PLANNING_NOME = _motor.PLANNING_NOME
SAFETY_NOME = _motor.SAFETY_NOME
INTAKE_NOME = _motor.INTAKE_NOME
APPROVALS_NOME = _motor.APPROVALS_NOME
CLOSEOUT_NOME = _motor.CLOSEOUT_NOME
PREFIXO_REVIEW_RECORD = _motor.PREFIXO_REVIEW_RECORD

DELIVERIES = ".ai/deliveries"

# A ORDEM DOS BLOCOS dentro de cada arquivo consolidado. Lista FECHADA e declarada, porque
# ordem de seção é o que um humano lê — e porque a ordem dos blocos de `review-record` é a
# ordem do processo: descrição, triagem, decisão humana.
ORDEM = {
    INTAKE_NOME: ("classification.md", "context-discovery.md"),
    PLANNING_NOME: ("spec.md", "contract-check.md", "design-doc.md",
                    "delivery-map.md", "pr-strategy.md"),
    SAFETY_NOME: ("risk-review.md", "rollback-plan.md"),
    CLOSEOUT_NOME: ("closeout.md", "learning-update.md"),
}

# Prefixos cujos arquivos são agrupados por ID em vez de somados num arquivo único.
ORDEM_REVIEW = ("pr-description-", "ai-review-", "pr-review-")

RE_SECAO = re.compile(r"^## ", re.M)
RE_ID_NO_NOME = re.compile(r"^(?:pr-description|ai-review|pr-review)-(.+)\.md$")

# A única reescrita de título do migrador. Ver o cabeçalho.
TITULO_COLIDENTE = "## Orçamento de diff"
TITULO_RESOLVIDO = "## Aderência ao orçamento de diff"


def secoes_brutas(texto):
    """O texto a partir da PRIMEIRA seção de nível 2, sem o cabeçalho do arquivo.

    O cabeçalho (título `#` e as notas em citação) é descartado de propósito: ele é a nota
    de uso do template antigo, e o arquivo consolidado tem a sua própria."""
    m = RE_SECAO.search(texto)
    if m is None:
        return ""
    return texto[m.start():].rstrip() + "\n"


def titulo_do_arquivo(texto):
    for linha in texto.splitlines():
        if linha.startswith("# "):
            return linha[2:].strip()
    return ""


def ler(caminho):
    with open(caminho, encoding="utf-8") as fh:
        return fh.read()


def diretorios_de_entrega(root):
    base = os.path.join(root, DELIVERIES)
    if not os.path.isdir(base):
        return []
    out = []
    for nome in sorted(os.listdir(base)):
        # A convenção do prefixo `_` é UMA e vale nos dois lados, lint e migrador:
        # diretório com prefixo `_` NÃO é entrega.
        if nome.startswith("_") or nome.startswith("."):
            continue
        if os.path.isdir(os.path.join(base, nome)):
            out.append(os.path.join(DELIVERIES, nome))
    return out


def legados_de(root, rel_dir):
    """{nome legado: caminho relativo} dos arquivos em formato anterior no diretório."""
    out = {}
    base = os.path.join(root, rel_dir)
    for nome in sorted(os.listdir(base)):
        if not nome.endswith(".md"):
            continue
        for legado, _destino in LEGADO_PARA_CONSOLIDADO:
            casa = nome.startswith(legado) if legado.endswith("-") else nome == legado
            if casa:
                out[nome] = rel_dir + "/" + nome
                break
    return out


def nota_de_procedencia(origens):
    linhas = [
        "> **Consolidado de artefatos do formato anterior à v2.0.0** por "
        "`.ai/lint/migrate-artifacts.py`:",
    ]
    for nome in origens:
        linhas.append("> `%s`" % nome)
    linhas.append(
        "> Nenhum conteúdo de seção foi reescrito. O que mudou é o arquivo em que cada")
    linhas.append(
        "> seção mora. Ver `.ai/templates/` para a forma do artefato consolidado.")
    return "\n".join(linhas) + "\n"


def planeja(root, rel_dir):
    """[(destino, conteúdo, [origens])] e [caminhos legados consumidos].

    `closeout.md` é ao mesmo tempo ORIGEM e DESTINO: ele absorveu o learning-update e
    manteve o nome. Por isso a lista de origens de cada escrita é devolvida com os NOMES,
    e quem decide se um destino existente é conflito ou merge no lugar é o chamador — um
    destino que está entre as próprias origens daquela escrita é merge, nunca conflito."""
    legados = legados_de(root, rel_dir)
    if not legados:
        return [], []
    escritas = []
    consumidos = []

    # ---- os quatro arquivos somados por ordem declarada
    for destino, ordem in ORDEM.items():
        partes = []
        origens = []
        legadas = 0
        for nome in ordem:
            # O DESTINO pode estar na própria ordem, e aí ele é a BASE do merge, não uma
            # origem legada. É o caso do closeout.md, que absorveu o learning-update e
            # manteve o nome: sem ler o que já está em disco, a migração escreveria um
            # closeout com o bloco de aprendizado e sem o closeout.
            if nome in legados:
                rel = legados[nome]
                legadas += 1
            elif nome == destino and os.path.isfile(
                    os.path.join(root, rel_dir, nome)):
                rel = rel_dir + "/" + nome
            else:
                continue
            texto = ler(os.path.join(root, rel))
            corpo = secoes_brutas(texto)
            if not corpo.strip():
                continue
            partes.append(corpo)
            origens.append(nome)
            if nome in legados:
                consumidos.append(rel)
        # Sem NENHUMA origem legada não há migração a fazer: reescrever um arquivo que já
        # está no formato novo só para acrescentar uma nota de procedência é mexer no
        # artefato de governança sem mudar nada nele.
        if not partes or not legadas:
            continue
        titulo = "# %s — %s" % (
            {INTAKE_NOME: "Intake", PLANNING_NOME: "Planejamento",
             SAFETY_NOME: "Segurança e reversibilidade",
             CLOSEOUT_NOME: "Closeout"}[destino],
            os.path.basename(rel_dir))
        conteudo = titulo + "\n\n" + nota_de_procedencia(origens) + "\n" \
            + "\n".join(partes)
        escritas.append((rel_dir + "/" + destino, conteudo, origens))

    # ---- os checkpoints, agrupados por GATE e não por id de arquivo
    chks = sorted(n for n in legados if n.startswith("human-checkpoint-"))
    if chks:
        partes = []
        for nome in chks:
            texto = ler(os.path.join(root, legados[nome]))
            titulo = titulo_do_arquivo(texto) or nome
            # A democao e por LINHA, com re.M. `secoes_brutas` devolve o texto COMECANDO
            # na primeira secao, entao ela nao tem `\n` antes: um replace de "\n## " a
            # deixaria em nivel 2, e as tres `## Identificacao` dos tres checkpoints
            # virariam tres secoes de MESMO TITULO no mesmo arquivo — e `secao_por_titulo`
            # devolve a PRIMEIRA que casa.
            partes.append("## %s\n\n%s" % (
                titulo, RE_SECAO.sub("### ", secoes_brutas(texto))))
            consumidos.append(legados[nome])
        conteudo = "# Aprovações humanas — %s\n\n%s\n%s" % (
            os.path.basename(rel_dir), nota_de_procedencia(chks),
            "\n".join(partes))
        escritas.append((rel_dir + "/" + APPROVALS_NOME, conteudo, chks))

    # ---- o registro de revisão, UM POR PR
    por_id = {}
    for nome in legados:
        m = RE_ID_NO_NOME.match(nome)
        if m is None:
            continue
        por_id.setdefault(m.group(1), {})[nome.split("-" + m.group(1))[0] + "-"] = nome
    for ident in sorted(por_id):
        partes = []
        origens = []
        for prefixo in ORDEM_REVIEW:
            nome = por_id[ident].get(prefixo)
            if nome is None:
                continue
            texto = ler(os.path.join(root, legados[nome]))
            corpo = secoes_brutas(texto)
            if prefixo == "pr-review-":
                # A única reescrita de título do migrador. Ver o cabeçalho do script.
                corpo = corpo.replace(TITULO_COLIDENTE + "\n",
                                      TITULO_RESOLVIDO + "\n")
                corpo = corpo.replace(TITULO_COLIDENTE + " (OBRIGATÓRIA)\n",
                                      TITULO_RESOLVIDO + " (OBRIGATÓRIA)\n")
                corpo = corpo.replace("## Escopo\n", "## Escopo revisado\n")
                corpo = corpo.replace("## Escopo (OBRIGATÓRIA)\n",
                                      "## Escopo revisado (OBRIGATÓRIA)\n")
            partes.append(corpo)
            origens.append(nome)
            consumidos.append(legados[nome])
        if not partes:
            continue
        conteudo = "# Registro de revisão — %s\n\n%s\n%s" % (
            ident, nota_de_procedencia(origens), "\n".join(partes))
        escritas.append((rel_dir + "/" + PREFIXO_REVIEW_RECORD + ident + ".md",
                         conteudo, origens))
    return escritas, consumidos


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Migra artefatos de entrega do formato anterior à v2.0.0 para o "
                    "formato consolidado. Sem --apply, NADA é escrito.")
    ap.add_argument("--root", default=".", help="raiz do repositório (default: .)")
    ap.add_argument("--apply", action="store_true",
                    help="escreve os arquivos consolidados")
    ap.add_argument("--keep", action="store_true",
                    help="com --apply, PRESERVA os arquivos legados em vez de removê-los")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)

    dirs = diretorios_de_entrega(root)
    if not dirs:
        print("nenhuma entrega em %s: nada a migrar" % DELIVERIES)
        return 0

    total_escritas = 0
    total_consumidos = 0
    conflitos = []
    for rel_dir in dirs:
        escritas, consumidos = planeja(root, rel_dir)
        if not escritas:
            continue
        print("%s" % rel_dir)
        for destino, conteudo, origens in escritas:
            abs_destino = os.path.join(root, destino)
            nome_destino = os.path.basename(destino)
            # Destino que é uma das PRÓPRIAS origens é MERGE NO LUGAR, não conflito: é o
            # caso do closeout.md, que absorveu o learning-update e manteve o nome. O
            # conteúdo da escrita já traz o dele.
            if os.path.exists(abs_destino) and nome_destino not in origens:
                # FAIL-CLOSED: sobrescrever um consolidado que já existe apagaria conteúdo
                # que o migrador não produziu. Quem resolve é quem sabe qual dos dois vale.
                conflitos.append(destino)
                print("    CONFLITO: %s já existe — não sobrescrito (origens: %s)"
                      % (nome_destino, ", ".join(origens)))
                continue
            print("    %s  <-  %s" % (nome_destino, ", ".join(origens)))
            total_escritas += 1
            if not args.apply:
                continue
            with open(abs_destino, "w", encoding="utf-8") as fh:
                fh.write(conteudo)
        if args.apply and not args.keep and not conflitos:
            # O DESTINO nunca entra na remoção, mesmo sendo origem de si mesmo: remover
            # closeout.md depois de escrevê-lo apagaria a migração que acabou de acontecer.
            destinos = set(os.path.basename(d) for d, _c, _o in escritas)
            removidos = [r for r in consumidos
                         if os.path.basename(r) not in destinos]
            for rel in removidos:
                os.remove(os.path.join(root, rel))
                total_consumidos += 1
            print("    legado removido: %d arquivo(s)" % len(removidos))

    if not total_escritas and not conflitos:
        print("nenhum artefato em formato anterior à v2.0.0: nada a migrar")
        return 0
    if conflitos:
        print("\nREPROVOU: %d destino(s) já existem em disco e nada foi sobrescrito."
              % len(conflitos))
        print("Sobrescrever apagaria conteúdo que o migrador não produziu. Resolva à mão —")
        print("o lint lê os dois formatos, então a entrega não está quebrada enquanto isso.")
        return 1
    if args.apply:
        print("\n%d arquivo(s) consolidado(s) escrito(s), %d legado(s) removido(s)."
              % (total_escritas, total_consumidos))
        print("Rode `bash .ai/lint/validate.sh` para confirmar que a entrega passa.")
    else:
        print("\n%d arquivo(s) seriam escritos. NADA foi escrito: rode com --apply."
              % total_escritas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
