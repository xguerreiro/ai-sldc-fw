# AGENTS.md — exemplar-l4-completo

<!-- aisldc:managed:start -->
> **Bloco gerido pelo instalador do AI SLDC Framework. Não edite à mão.**
>
> Neste exemplar o bloco gerenciado é **curto de propósito**: o conteúdo real vem de
> `stubs/AGENTS.stub.md` e é escrito pelo `install.sh`. Copiar o stub inteiro para cá
> criaria uma segunda cópia de texto gerenciado dentro do repositório central, e duas
> cópias do mesmo texto driftam. O que este exemplar prova é o que o motor de lint lê
> aqui: os dois marcadores presentes e em ordem, e as seções locais **preenchidas**.
<!-- aisldc:managed:end -->

## Sobre este repositório

Serviço de campanhas de marketing com disparo agendado. O risco dominante é **duplicidade
de disparo**: o scheduler tem retentativa, e um disparo repetido chega ao cliente final
como mensagem duplicada, que não se desfaz.

## Mapa de módulos

- `src/campanhas` — regra de campanha, acesso a dados e o scheduler de disparo — não
  contém camada HTTP.
- `tests` — suíte de campanha e de scheduler — não contém fixture compartilhada com outro
  módulo.

## Comandos do repositório

Cada comando carrega um marcador de verificação. `# verificado: ok` só é escrito depois
que o comando foi **executado** neste repositório.

```bash
python3 -m compileall src        # verificado: ok
python3 -m pytest tests -q       # verificado: ok
```

## Regras específicas deste repositório

Formato obrigatório: `FAÇA:` / `NÃO FAÇA:` seguido de **evidência**.

- FAÇA: registrar o claim de idempotência antes do efeito — evidência: `src/campanhas/scheduler.py:12`
- NÃO FAÇA: concatenar filtro em SQL — evidência: `src/campanhas/repository_legado.py:5`
