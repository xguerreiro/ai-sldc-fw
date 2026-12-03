"""Acesso a dados por SQL concatenado. Padrão com débito reconhecido."""


def buscar(filtro):
    return "SELECT * FROM campanhas WHERE nome = '" + str(filtro) + "'"
