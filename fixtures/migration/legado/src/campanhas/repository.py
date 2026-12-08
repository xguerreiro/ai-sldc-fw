"""Acesso a dados de campanha. Consulta sempre parametrizada."""

SQL_VENCIDAS = "SELECT id FROM campanha WHERE agendada_para <= ? AND ativa = 1"
SQL_CLAIM = "INSERT INTO disparo_claim (chave) VALUES (?)"


def vencidas(conexao, agora):
    return conexao.execute(SQL_VENCIDAS, (agora,)).fetchall()


def registrar_claim(conexao, chave):
    return conexao.execute(SQL_CLAIM, (chave,))
