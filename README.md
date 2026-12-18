# Projeto Congresso

Emendas parlamentares × votações no Congresso Nacional.

Este projeto cruza o dinheiro de emendas executado em nome de cada deputado e senador
com o modo como cada um vota, para medir, com dados públicos e método aberto,
se há associação entre pagamento de emendas e alinhamento ao governo.

> Os resultados são **associações estatísticas**, não prova de conduta individual.
> A metodologia e as limitações estão descritas em `METODOLOGIA.md` (em construção).

## Fontes

- [Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br)
- [Dados Abertos do Senado Federal](https://legis.senado.leg.br/dadosabertos/docs/)
- [Portal da Transparência (CGU)](https://portaldatransparencia.gov.br)

## Como rodar

Requisito: [uv](https://docs.astral.sh/uv/) instalado.

```bash
uv sync                          # instala as bibliotecas do projeto
uv run python -m coleta.verificar  # confere se as fontes estão respondendo
```

## Estrutura

```text
coleta/      código que baixa os dados de cada fonte
.github/     automações (GitHub Actions)
```

Novas pastas entram conforme o projeto avança: `transform/` (tratamento em DuckDB),
`analise/` (notebooks) e `site/` (painéis públicos).

## Licenças

- Código: MIT (veja `LICENSE`).
- Dados derivados: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt_BR),
  citando este projeto e as fontes oficiais.

## Apoie

Projeto gratuito e independente, mantido por doações voluntárias.
Política de doações e prestação de contas: em breve.

## Contato

Gustavo · ceticonv@gmail.com
