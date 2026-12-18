"""Coletor da Câmara: votações nominais, votos e orientações de bancada.

Em vez de chamar a API página por página (milhares de requisições), usamos
os arquivos anuais que a Câmara publica prontos, um por tema e por ano.
Cada arquivo CSV é baixado e convertido para Parquet.

Como rodar:
    uv run python -m coleta.camara --anos 2025 2026
"""

import argparse
from pathlib import Path

import duckdb
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

# Endereço dos arquivos anuais. {tema} e {ano} são preenchidos depois.
URL_ARQUIVO = "https://dadosabertos.camara.leg.br/arquivos/{tema}/csv/{tema}-{ano}.csv"

# Os três temas que precisamos, com o nome que a Câmara usa nos arquivos.
TEMAS = ["votacoes", "votacoesVotos", "votacoesOrientacoes"]

# Onde os arquivos ficam no computador. data/ está no .gitignore.
PASTA_CSV = Path("data/raw/camara")
PASTA_PARQUET = Path("data/parquet/camara")


def montar_url(tema: str, ano: int) -> str:
    """Devolve o endereço do arquivo de um tema num ano."""
    return URL_ARQUIVO.format(tema=tema, ano=ano)


# O decorador @retry envolve a função: se ela der erro, tenta de novo.
# Até 4 tentativas, esperando 2s, 4s, 8s... entre elas (espera exponencial).
@retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=2, max=30), reraise=True)
def baixar(cliente: httpx.Client, url: str, destino: Path) -> None:
    """Baixa um arquivo em pedaços, sem carregar tudo na memória de uma vez."""
    with cliente.stream("GET", url) as resposta:
        resposta.raise_for_status()
        with destino.open("wb") as arquivo:  # "wb" = escrever em modo binário
            for pedaco in resposta.iter_bytes():
                arquivo.write(pedaco)


def converter_para_parquet(csv: Path, parquet: Path) -> tuple[int, list[str]]:
    """Lê o CSV com o DuckDB, grava em Parquet e devolve linhas e colunas."""
    # Os arquivos da Câmara usam ponto e vírgula como separador.
    leitura = f"read_csv('{csv}', delim=';', header=true)"
    duckdb.sql(f"COPY (SELECT * FROM {leitura}) TO '{parquet}' (FORMAT parquet)")
    # Lemos de volta o Parquet para conferir o que foi gravado.
    # fetchall() devolve uma lista de linhas; [0][0] pega a 1ª coluna da 1ª linha.
    linhas = duckdb.sql(f"SELECT count(*) FROM '{parquet}'").fetchall()[0][0]
    colunas = [c[0] for c in duckdb.sql(f"DESCRIBE SELECT * FROM '{parquet}'").fetchall()]
    return linhas, colunas


def coletar(anos: list[int]) -> None:
    """Baixa e converte todos os temas para cada ano pedido."""
    PASTA_CSV.mkdir(parents=True, exist_ok=True)  # cria a pasta se não existir
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=120, follow_redirects=True) as cliente:
        for ano in anos:
            for tema in TEMAS:
                csv = PASTA_CSV / f"{tema}-{ano}.csv"  # a barra junta caminhos
                parquet = PASTA_PARQUET / f"{tema}-{ano}.parquet"

                baixar(cliente, montar_url(tema, ano), csv)
                linhas, colunas = converter_para_parquet(csv, parquet)

                print(f"{tema}-{ano}: {linhas:,} linhas".replace(",", "."))
                print(f"    colunas: {', '.join(colunas)}")


def main() -> None:
    # argparse lê o que foi digitado depois do comando, como --anos 2025 2026.
    parser = argparse.ArgumentParser(description="Coleta votações da Câmara.")
    parser.add_argument("--anos", type=int, nargs="+", required=True, help="Ex.: 2025 2026")
    args = parser.parse_args()
    coletar(args.anos)


if __name__ == "__main__":
    main()
