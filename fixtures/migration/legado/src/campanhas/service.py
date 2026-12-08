"""Regra de negócio de campanha. Nenhum acesso a dados mora aqui."""


def disparar(campanha):
    if not campanha.ativa:
        return False
    return True


def pode_disparar(campanha, papel):
    """Autorização do disparo manual: decidida AQUI, em um lugar só."""
    return papel == "operador" and campanha.ativa
