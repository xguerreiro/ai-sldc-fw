"""Repositório legado. Padrão com débito reconhecido: SQL concatenado."""


def por_filtro(conexao, filtro):
    sql = "SELECT id FROM campanha WHERE nome LIKE '%" + filtro + "%'"
    return conexao.execute(sql).fetchall()
