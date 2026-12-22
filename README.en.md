# Projeto Congresso

**How each Brazilian deputy and senator votes, how much they get in budget amendments, and what that has to do with elections.**

🌐 Website: **[projetocongresso.com.br/en](https://projetocongresso.com.br/en/)** (Portuguese, English and Spanish) · 📊 Data: [Hugging Face](https://huggingface.co/datasets/gustavoaguiar-cmd/projeto-congresso-dados) · 📖 [Case study](docs/case-study.md) · 🇧🇷 [Português](README.md)

An open political science study that combines three official Brazilian sources:

- **every roll-call vote** in the Chamber of Deputies and the Senate since 2019, compared with the government's voting guidance;
- **every budget amendment payment** ("emendas parlamentares") from the federal Transparency Portal, linked to each legislator and to the municipality where the money was spent;
- **federal deputy and senator elections** in 2018, 2022 and 2026 (Superior Electoral Court, TSE): public campaign fund, votes by municipality and results, and each legislator's votes in each municipality compared with the amendments they sent there during the term.

The site updates itself every day and explains everything in plain language.

> The results are **statistical associations**, not proof of individual conduct. Every methodological choice is described,
> with its limitations, on the [How it works](https://projetocongresso.com.br/en/metodologia) page.

## What the site shows

| Page | Content |
| --- | --- |
| [Chamber](https://projetocongresso.com.br/en/camara) and [Senate](https://projetocongresso.com.br/en/senado) | Share of votes with the government for each legislator, by presidential term; one page per legislator with every vote |
| [Votes](https://projetocongresso.com.br/en/votacoes) | Every roll-call vote, its type (final passage, urgency, separate vote...) and the result relative to the government |
| [Amendments](https://projetocongresso.com.br/en/emendas) | How much was paid per legislator and state, by amendment type, plus a statistical model testing whether payments go hand in hand with votes |
| [Cities](https://projetocongresso.com.br/en/municipios) | All ~5,500 municipalities that received amendments: total, amount per inhabitant and who sent the money |
| [Elections](https://projetocongresso.com.br/en/eleicoes) | Campaign fund × chance of being elected; amendments during the term + campaign fund for incumbents; votes × amendments by municipality, before the election and during the term |

## How it works

```text
  OFFICIAL SOURCES         COLLECTION          TRANSFORMATION           ANALYSIS             PUBLISHING
  Chamber (API, CSV)  ->   coleta/*.py   ->    transform/*.py     ->    analise/*.py   ->    site/ (Observable Framework)
  Senate (API)             download, check     DuckDB + SQL:            fixed-effects        Cloudflare Pages
  Transparency Portal      and cache           match names, locate      models               Hugging Face (data)
  IBGE · TSE                                   spending, compute        (pyfixest)           sitemap for Google

  Everything runs daily on GitHub Actions (.github/workflows/atualizar.yml), at no cost.
```

Some of the problems the code solves (details in the [case study](docs/case-study.md)):

- **Whose amendment is it?** The Portal gives the author's *name*, not an ID. Names are matched in steps, from the safest
  to the least safe; if more than one person fits, the record is left out. 99.9% of the value is matched.
- **Where was the money spent?** The payee is not always the destination: the federal savings bank, federal agencies,
  suppliers and out-of-state foundations are treated as intermediaries, and the location of the agreement or of the
  amendment itself is used instead.
- **Who ran for re-election?** The Chamber does not publish tax IDs; TSE candidacies are matched to deputies by legal
  name within the same state, with a daily check (503 of the 513 deputies elected in 2018 matched).
- **Source down?** Every download retries and has a backup copy; if something fails, yesterday's site stays online and
  no partial numbers are ever published.

## Tools

Python 3.13 · [uv](https://docs.astral.sh/uv/) · DuckDB · Parquet · [pyfixest](https://github.com/py-econometrics/pyfixest) ·
pytest · ruff · [Observable Framework](https://observablehq.com/framework/) · GitHub Actions · Cloudflare Pages · Hugging Face

## Running it

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                  # installs the locked dependencies (uv.lock)
uv run pytest && uv run ruff check .     # tests and linting
```

The full sequence of collection, transformation and analysis steps, in order, is in
[`.github/workflows/atualizar.yml`](.github/workflows/atualizar.yml) and in the [Portuguese README](README.md#como-rodar).
Code, comments and data columns are in Portuguese.

## Licenses and funding

- Code: MIT (see [`LICENSE`](LICENSE)).
- Derived data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting the project and the official sources.
- Free, ad-free and independent, funded by voluntary donations ([`FINANCAS.md`](FINANCAS.md), in Portuguese).

## Author

Maintained by **Gustavo de Antonio Aguiar**, a Brazilian lawyer working in public procurement and public contracts.
Contact: [contato@projetocongresso.com.br](mailto:contato@projetocongresso.com.br).
