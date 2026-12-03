# GAPS — lacunas atravessadas pelo esqueleto ambulante

> **GERADO** por `checks/walking-skeleton.sh`. Não edite à mão: a próxima execução sobrescreve.
>
> Este arquivo é **burndown**, não documentação. A partir da F4, o gate de saída de cada fase
> exige que as linhas daquela fase tenham **desaparecido** daqui: a fase que entrega o estágio
> tem de fazer este executor reclassificar a travessia de *fingida* para *coberta*. Lacuna que
> não some é fase que não terminou.
>
> A coluna `regra prevista` é **previsão do roteiro, não contrato**: a fase que fecha a lacuna
> declara o id definitivo no seu próprio catálogo.

## Lacunas abertas

- [ ] PLANNING -> WAITING_HUMAN_CHECKPOINT · fingido: a spec de planejamento não existe; nenhum stand-in foi produzido · fecha em: F4 · regra prevista: planning-spec-complete
- [ ] WAITING_HUMAN_CHECKPOINT -> TASKING · fingido: aprovação humana fingida em stub-checkpoint.md, sem âncora externa · fecha em: F5 · regra prevista: checkpoint-approval-anchored
- [ ] VERIFYING_TASK -> PREPARING_PR · fingido: estágio de PR fingido em stub-pr-description.md, sem evidência de independência · fecha em: F6 · regra prevista: pr-independence-evidence
- [ ] PREPARING_PR -> REVIEWING_PR · fingido: estágio de PR fingido em stub-pr-description.md, sem evidência de independência · fecha em: F6 · regra prevista: pr-independence-evidence
- [ ] REVIEWING_PR -> WAITING_HUMAN_REVIEW · fingido: estágio de PR fingido em stub-pr-description.md, sem evidência de independência · fecha em: F6 · regra prevista: pr-independence-evidence
- [ ] WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED · fingido: estágio de PR fingido em stub-pr-description.md, sem evidência de independência · fecha em: F6 · regra prevista: pr-independence-evidence
- [ ] MERGED_OR_ACCEPTED -> CLOSEOUT · fingido: fechamento fingido em stub-closeout.md, sem follow-up e sem retenção · fecha em: F8 · regra prevista: closeout-follow-ups-resolved
- [ ] CLOSEOUT -> DONE · fingido: fechamento fingido em stub-closeout.md, sem follow-up e sem retenção · fecha em: F8 · regra prevista: closeout-follow-ups-resolved

## Por fase

| Fase | Lacunas |
|---|---|
| F4 | 1 |
| F5 | 1 |
| F6 | 4 |
| F8 | 2 |
| **total** | **8** |
