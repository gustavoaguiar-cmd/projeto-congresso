# Projeto Congresso

**Como cada deputado e senador vota, quanto recebe em emendas parlamentares e o que isso tem a ver com a eleição.**

🌐 Site: **[projetocongresso.com.br](https://projetocongresso.com.br)** (português, inglês e espanhol) · 📊 Dados: [Hugging Face](https://huggingface.co/datasets/gustavoaguiar-cmd/projeto-congresso-dados) · 📖 [Estudo de caso](docs/estudo-de-caso.md) · 🇬🇧 [English](README.en.md)

Estudo aberto de ciência política que cruza três bases oficiais brasileiras:

- **todas as votações nominais** da Câmara e do Senado desde 2019, comparadas com a orientação do governo;
- **os pagamentos de emendas parlamentares** do Portal da Transparência, ligados a cada parlamentar e ao município onde o dinheiro foi aplicado;
- **as eleições de deputado federal e senador** de 2018, 2022 e 2026 (TSE): fundo eleitoral, votos por município e resultado, e a comparação entre os votos de cada parlamentar em cada município e as emendas que ele mandou para lá no mandato.

O site se atualiza sozinho todo dia e explica tudo em linguagem simples.

> Os resultados são **associações estatísticas**, não prova de conduta individual. Cada escolha de método está descrita
> na página [Como funciona](https://projetocongresso.com.br/metodologia), com as limitações.

## O que o site mostra

| Página | O que tem |
| --- | --- |
| [Câmara](https://projetocongresso.com.br/camara) e [Senado](https://projetocongresso.com.br/senado) | % de votos com o governo de cada parlamentar, por mandato presidencial; página própria para cada um, com voto a voto |
| [Votações](https://projetocongresso.com.br/votacoes) | Cada votação nominal, com o tipo (texto principal, urgência, destaque...) e o placar em relação ao governo |
| [Emendas e votos](https://projetocongresso.com.br/emendas) | Quanto foi pago a cada parlamentar e estado, por tipo de emenda, e um modelo estatístico que testa se o pagamento anda junto com o voto |
| [Cidades](https://projetocongresso.com.br/municipios) | Uma página para cada um dos ~5.500 municípios que receberam emendas: total, valor por habitante, quem mandou e, para os parlamentares atuais, votos e emendas lado a lado |
| [Eleições](https://projetocongresso.com.br/eleicoes) | Fundo eleitoral × chance de se eleger; emendas do mandato + fundo eleitoral de quem tentou a reeleição; votos × emendas por município, antes da eleição e durante o mandato |

## Como funciona

```text
  FONTES OFICIAIS          COLETA              TRANSFORMAÇÃO            ANÁLISE              PUBLICAÇÃO
  Câmara (API e CSV)  ->   coleta/*.py   ->    transform/*.py     ->    analise/*.py   ->    site/ (Observable Framework)
  Senado (API)             baixa, confere      DuckDB + SQL:            modelos com          Cloudflare Pages
  Portal da Transp.        e guarda            liga nomes, acha o       efeitos fixos        Hugging Face (dados)
  IBGE · TSE               (cache)             município, calcula       (pyfixest)           sitemap para o Google

  Tudo roda todo dia no GitHub Actions (.github/workflows/atualizar.yml), de graça.
```

Alguns problemas que o código resolve (detalhes no [estudo de caso](docs/estudo-de-caso.md)):

- **De quem é a emenda?** O Portal traz o *nome* do autor, não o cadastro. A ligação é feita em etapas, da mais segura
  para a menos segura; se mais de uma pessoa servir, o autor fica de fora. 99,9% do valor fica ligado.
- **Onde o dinheiro foi aplicado?** Quem recebe o pagamento nem sempre é o destino: a Caixa, órgãos federais,
  empresas fornecedoras e fundações de outro estado são tratados como intermediários, e vale o local do convênio
  ou da emenda.
- **Quem tentou a reeleição?** A Câmara não publica CPF; a candidatura do TSE é ligada ao deputado pelo nome civil
  no mesmo estado, com conferência diária (503 de 513 eleitos de 2018 ligados).
- **Emendas vão para onde estão os votos?** Para cada parlamentar, os votos de cada município na eleição que deu o
  mandato contra as emendas pagas a cada município no mandato. Senadores ligados ao TSE pelo nome civil no estado
  (81 de 81 eleitos em 2018 e 2022); suplentes de senador ficam de fora, porque não têm votos próprios.
- **Fonte fora do ar?** Cada coleta tem nova tentativa e cópia de segurança; se algo falhar, o site de ontem
  continua no ar e nenhum número sai pela metade.

## Ferramentas

Python 3.13 · [uv](https://docs.astral.sh/uv/) · DuckDB · Parquet · [pyfixest](https://github.com/py-econometrics/pyfixest) ·
pytest · ruff · [Observable Framework](https://observablehq.com/framework/) · GitHub Actions · Cloudflare Pages · Hugging Face

## Como rodar

Requisito: [uv](https://docs.astral.sh/uv/) instalado.

```bash
uv sync                                         # instala as bibliotecas nas versões travadas (uv.lock)
uv run pytest && uv run ruff check .            # testes e estilo

uv run python -m coleta.camara votacoes --anos 2025 2026
uv run python -m coleta.camara deputados
uv run python -m coleta.senado --anos 2025 2026
uv run python -m coleta.emendas                 # Portal da Transparência (arquivo em lote, sem chave)
uv run python -m coleta.ibge
uv run python -m coleta.tse                     # eleições de deputado federal e senador
uv run python -m transform.painel               # Câmara
uv run python -m transform.painel_senado        # Senado
uv run python -m transform.emendas              # emendas: autor e local de aplicação
uv run python -m transform.municipios           # páginas de município
uv run python -m transform.fundo_eleitoral      # eleições
uv run python -m analise.modelo_emendas         # modelo estatístico
```

A sequência completa, na ordem certa, está em [`.github/workflows/atualizar.yml`](.github/workflows/atualizar.yml).
As chaves de publicação (Hugging Face e Cloudflare) ficam nos segredos do repositório, nunca no código.

## Estrutura

```text
coleta/      baixa os dados de cada fonte (Câmara, Senado, Portal da Transparência, IBGE, TSE)
transform/   cruza os dados em DuckDB e gera as tabelas de análise
analise/     modelos estatísticos
publicar/    envio ao Hugging Face, sitemap, imagens de compartilhamento
seeds/       tabelas pequenas mantidas à mão, sempre com o motivo (governos, correções de nomes)
site/        o site: páginas em Markdown, carregadores de dados em Python, traduções
tests/       testes automatizados, com dados de teste
docs/        estudo de caso
```

## Licenças e financiamento

- Código: MIT (veja [`LICENSE`](LICENSE)).
- Dados derivados: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt_BR), citando o projeto e as fontes oficiais.
- Projeto gratuito, sem anúncios e independente, mantido por doações voluntárias. Política e prestação de contas em
  [`FINANCAS.md`](FINANCAS.md) e na página [Sobre](https://projetocongresso.com.br/sobre).

## Autor

Mantido por **Gustavo de Antonio Aguiar**, advogado, com atuação em licitações e contratos públicos.
Contato: [contato@projetocongresso.com.br](mailto:contato@projetocongresso.com.br).
