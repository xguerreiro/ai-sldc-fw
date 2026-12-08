"""Scheduler de disparo de campanhas, com claim por chave de idempotência."""

CICLO_SEGUNDOS = 60


def ciclo(repositorio, servico, agora):
    """Dispara as campanhas vencidas UMA vez por chave de idempotência."""
    for campanha in repositorio.vencidas(agora):
        chave = chave_de_idempotencia(campanha, agora)
        if repositorio.ja_disparada(chave):
            continue
        repositorio.registrar_claim(chave)
        servico.disparar(campanha)


def chave_de_idempotencia(campanha, agora):
    """A chave é (campanha, janela), e a janela é o minuto do ciclo."""
    return "%s:%s" % (campanha.id, agora.strftime("%Y%m%dT%H%M"))
