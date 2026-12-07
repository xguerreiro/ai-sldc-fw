#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI SLDC Framework — leitor ÚNICO do catálogo de regras.

Vive em `checks/`, que é central-only por inteiro: este módulo NÃO é instalado no
repositório filho e não precisa de entrada na tabela de exclusões do MANIFEST.

POR QUE ELE EXISTE. Até aqui o catálogo tinha QUATRO leitores, cada um com o seu
`json.load` puro:

  - check 5 de `framework/lint/validate-source.sh`  (honestidade do catálogo)
  - check 11b de `framework/lint/validate-source.sh` (ASCII nos ids de regra)
  - check 3 de `framework/lint/check-examples.sh`    (artefatos de guard)
  - 2a de `checks/sanity-central.sh`                 (aptidão a publicar)

`json.load` sozinho resolve CHAVE DUPLICADA ficando com a última, em silêncio. Uma chave
repetida dentro de uma regra podia portanto virar a `severity` ou a `classe` dela sem nada
acusar — e isso **no gate que guarda a honestidade do catálogo**. O defeito foi descoberto
na F3 por acidente, numa prova de mutação deliberada que inseriu `"classe_isencao"` num
objeto que já tinha a chave: o check 5 PASSOU. Ficou aberto da F3 até aqui porque fechá-lo
exigia caso falsificante, e não havia mecanismo de fixture de catálogo. Agora há:
`checks/selftest-source.sh`.

É o mesmo argumento que a docstring de `ler_estado` faz no motor — "dois leitores do mesmo
artefato discordam, e o que discorda em silêncio é o que concede a isenção". Quatro
leitores discordam quatro vezes, e a superfície eram 81 regras.

LIMITE DECLARADO — duplicação deliberada de TÉCNICA, não de valor. O motor tem o seu
próprio `_hook_de_pares` para o estado da entrega, e este módulo reimplementa a técnica em
vez de importá-la. Os dois leem artefatos DIFERENTES (estado × catálogo), não compartilham
nenhum valor que possa divergir, e importar um nome privado do payload para dentro de
ferramenta central acoplaria o gate ao interno do motor. Se um TERCEIRO artefato precisar
da mesma trava, extraia — duas implementações de uma técnica de seis linhas é tolerável,
três é fonte dupla.

CONTRATO

    ler_catalogo(caminho, rotulo=None) -> (dados, problemas)

  - `dados` é o objeto do topo, ou None quando o documento não é compreensível;
  - `problemas` é lista de strings PRONTAS para o chamador anexar à lista de achados dele;
  - `rotulo` é como o caminho aparece nas mensagens. Existe porque os chamadores rodam com
    `--root` contra árvores temporárias, e achado que cita `/tmp/xxxx/framework/lint/...`
    não ajuda ninguém a encontrar o arquivo. Default: o próprio `caminho`.

Este leitor NÃO imprime, NÃO decide exit code e NÃO formata achado. Quem o usa são quatro
checks com formatos de achado diferentes (`achados.append`, `falha("3", ...)`,
`achado("2a: ...")`), e leitor que formata achado impõe o formato dele a todos.

Fail-closed em cinco eixos, cada um com caso em `checks/selftest-source.sh`:
ausência/ilegibilidade, não-UTF-8, JSON inválido, literal que nenhum schema deveria aceitar
(`NaN`, `Infinity`, `-Infinity`), e chave duplicada no mesmo escopo.
"""

import json
import os

__all__ = ["ler_catalogo", "CATALOGO_REL"]

# Caminho do catálogo relativo à raiz do repositório central. Fonte única do literal:
# antes disto cada um dos quatro leitores escrevia o caminho por conta própria.
CATALOGO_REL = os.path.join("framework", "lint", "rules.yaml")


class _ConstanteProibida(ValueError):
    """`json.load` aceita NaN, Infinity e -Infinity por padrão e nenhum schema deveria."""


def _constante_proibida(bruto):
    raise _ConstanteProibida(
        "literal %s no catálogo. json.load aceita NaN, Infinity e -Infinity por padrão "
        "e nenhum schema deveria: este leitor os recusa" % bruto)


def _hook_de_pares(duplicadas):
    """object_pairs_hook que ACUSA chave duplicada no mesmo escopo, com o caminho dela.

    Sem isto `json.load` fica com a última em silêncio, e a chave que o leitor usa não é a
    que o autor leu."""
    def hook(pares):
        vistas = {}
        for chave, valor in pares:
            if chave in vistas:
                duplicadas.append(chave)
            vistas[chave] = valor
        return vistas
    return hook


def ler_catalogo(caminho, rotulo=None):
    """Leitura ÚNICA do catálogo. Devolve (dados, problemas) — ver o contrato no módulo."""
    nome = rotulo if rotulo is not None else caminho
    problemas = []

    if not os.path.isfile(caminho):
        return None, ["%s ausente" % nome]

    try:
        with open(caminho, "rb") as fh:
            bruto = fh.read()
    except OSError as exc:
        return None, ["%s ilegível: %s: %s" % (nome, exc.__class__.__name__, exc)]

    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError as exc:
        return None, ["%s não é UTF-8 válido: byte inválido no offset %d"
                      % (nome, exc.start)]

    duplicadas = []
    try:
        dados = json.loads(texto, object_pairs_hook=_hook_de_pares(duplicadas),
                           parse_constant=_constante_proibida)
    except _ConstanteProibida as exc:
        return None, ["%s: forma não compreendida: %s" % (nome, exc)]
    except json.JSONDecodeError as exc:
        return None, ["%s não é legível com json.load: não é JSON válido: %s "
                      "(linha %d, coluna %d)"
                      % (nome, exc.msg, exc.lineno, exc.colno)]
    except ValueError as exc:
        return None, ["%s não é legível com json.load: %s: %s"
                      % (nome, exc.__class__.__name__, exc)]

    # Chave duplicada é ACHADO, nunca ausência de achado — e não impede a leitura seguir,
    # porque o chamador precisa do resto do catálogo para reportar os outros problemas
    # dele na mesma rodada. Quem agrega o exit code é o chamador.
    for chave in sorted(set(duplicadas)):
        problemas.append(
            "%s: chave duplicada no mesmo escopo: %r — json.load fica com a última em "
            "silêncio, e a chave que o leitor usa não é a que o autor leu"
            % (nome, chave))

    if not isinstance(dados, dict):
        problemas.append("%s: topo do catálogo não é objeto, e sim %s"
                         % (nome, type(dados).__name__))
        return None, problemas

    return dados, problemas
