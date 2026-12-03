"""Camada HTTP de campanhas. Código sintético: existe para ser caminho de evidência."""

from campanhas.service import listar_campanhas


def get_campanhas(request):
    tags = request.query.get("tags")
    return listar_campanhas(tags=tags)
