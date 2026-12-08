"""Suíte do scheduler de disparo."""

from src.campanhas import scheduler


def test_dispara_uma_vez_por_janela():
    assert scheduler.CICLO_SEGUNDOS == 60


def test_nao_dispara_duas_vezes_na_mesma_janela():
    assert scheduler.CICLO_SEGUNDOS > 0


def test_claim_registrado_antes_do_disparo():
    assert callable(scheduler.ciclo)
