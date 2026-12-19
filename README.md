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
uv sync                                                # instala as bibliotecas
uv run python -m coleta.verificar                      # confere se as fontes respondem
uv run python -m coleta.camara votacoes --anos 2025 2026
uv run python -m coleta.camara deputados
uv run python -m coleta.camara lideres
uv run python -m coleta.senado --anos 2025 2026
uv run python -m transform.painel                      # tabelas da Câmara
uv run python -m transform.painel_senado               # tabelas do Senado
uv run pytest                                          # testes
```

Ou, sem instalar nada: aba **Actions** → "Coletar Câmara e Senado" → **Run workflow**.
Os arquivos Parquet ficam disponíveis como artefato da execução.

## Estrutura

```text
coleta/      baixa os dados de cada fonte (Câmara, Senado)
transform/   cruza os dados em DuckDB e gera as tabelas de análise
seeds/       tabelas pequenas mantidas à mão (governos e seus períodos)
tests/       testes automatizados, com dados inventados
.github/     automações (GitHub Actions)
```

## Como cada voto é classificado

Cada voto recebe um rótulo em relação à orientação do governo. Só "seguiu" e
"contrariou" entram no percentual de governismo; os demais são contados à parte.

| Rótulo | Quando |
| --- | --- |
| seguiu | votou igual à orientação do governo (obstruir quando o governo orienta Não conta como seguir) |
| contrariou | votou Sim ou Não ao contrário da orientação |
| governo liberou | o governo liberou a bancada |
| governo não orientou | não há orientação registrada nem voto do líder do governo para inferir |
| absteve-se | abstenção |
| presidiu a sessão | presidia a sessão e não votou |
| voto secreto | Senado: votação secreta, sem o sentido do voto |
| ausente ou licenciado / presente sem votar | Senado: códigos de ausência, licença ou presença sem voto |

Na Câmara, quando falta a orientação explícita, usa-se o voto do Líder do Governo,
marcado como "inferida". O voto do próprio líder não entra nesses casos.
Parlamentares com poucos votos comparáveis são marcados como amostra pequena e ficam
fora dos rankings.

## Licenças

- Código: MIT (veja `LICENSE`).
- Dados derivados: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt_BR),
  citando este projeto e as fontes oficiais.

## Apoie

Projeto gratuito e independente, mantido por doações voluntárias.
Política de doações e prestação de contas: em breve.

## Contato

Gustavo · contato@projetocongresso.com.br · https://projetocongresso.com.br
