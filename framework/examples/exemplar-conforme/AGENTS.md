# AGENTS.md — exemplar-conforme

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

Serviço de campanhas de marketing, consumido pelo painel interno e por dois parceiros via
API pública. O risco dominante é contrato: mudança em resposta de campanha quebra
integração de parceiro sem aviso, e o parceiro descobre em produção.

## Mapa de módulos

- `src/campanhas` — camada HTTP, DTO e regras de campanha — não acessa banco direto, isso
  é do repositório.
- `tests` — suíte de campanha — não contém fixture compartilhada com outro módulo.

## Comandos do repositório

Cada comando carrega um marcador de verificação. `# verificado: ok` só é escrito depois
que o comando foi **executado** neste repositório.

```bash
python3 -m compileall src        # verificado: ok
python3 -m pytest tests -q       # verificado: ok
python3 -m py_compile src/campanhas/controller.py   # verificado: ok
```

## Regras específicas deste repositório

Formato obrigatório: `FAÇA:` / `NÃO FAÇA:` seguido de **evidência**.

- FAÇA: consulta parametrizada no acesso a dados — evidência: `src/campanhas/repository.py:4`
- NÃO FAÇA: concatenar filtro em SQL — evidência: `src/campanhas/repository_legado.py:4`
