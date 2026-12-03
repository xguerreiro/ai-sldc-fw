"""Acesso a dados por consulta parametrizada. Alternativa ao repositório legado."""


def buscar(conexao, filtro):
    return conexao.execute("SELECT * FROM campanhas WHERE nome = ?", (filtro,))
