"""Coletor de emendas parlamentares (Portal da Transparência, CGU).

Usa o arquivo em lote "Emendas parlamentares", que não precisa de chave e traz,
entre outros, dois arquivos:

    EmendasParlamentares.csv               uma linha por emenda: autor, tipo, destino e valores
    EmendasParlamentares_PorFavorecido.csv quanto cada favorecido recebeu, mês a mês, em cada emenda

O segundo é o que permite ver QUANDO o dinheiro saiu, e cruzar com as votações.

Como rodar:
    uv run python -m coleta.emendas
"""

import sys
import time
import zipfile
from pathlib import Path

import duckdb
import httpx

from coleta.comum import REPETIR

URL_LOTE = "https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO"
PASTA_BRUTO = Path("data/raw/emendas")
PASTA_PARQUET = Path("data/parquet/emendas")
LIMITE_DOWNLOAD = 15 * 60

# Arquivo dentro do .zip -> nome da tabela em Parquet.
ARQUIVOS = {
    "EmendasParlamentares.csv": "emendas",
    "EmendasParlamentares_PorFavorecido.csv": "pagamentos_favorecido",
    "EmendasParlamentares_Convenios.csv": "convenios",
}


@REPETIR
def baixar(cliente: httpx.Client, url: str, destino: Path) -> None:
    """Baixa para um arquivo temporário e só troca quando o download termina."""
    inicio = time.monotonic()
    temporario = destino.with_suffix(".parcial")
    with cliente.stream("GET", url) as resposta:
        resposta.raise_for_status()
        with temporario.open("wb") as arquivo:
            for pedaco in resposta.iter_bytes():
                arquivo.write(pedaco)
                if time.monotonic() - inicio > LIMITE_DOWNLOAD:
                    raise httpx.ReadTimeout(f"download passou de {LIMITE_DOWNLOAD}s")
    temporario.replace(destino)


def converter(csv: Path, parquet: Path) -> tuple[int, list[str]]:
    """CSV do Portal (latin-1, separador ;, valores com vírgula) para Parquet.

    Tudo é lido como texto (all_varchar) para não perder zeros à esquerda de
    códigos; os valores em reais são convertidos depois, na transformação.
    """
    leitura = f"read_csv('{csv}', delim=';', header=true, encoding='latin-1', all_varchar=true)"
    duckdb.sql(f"COPY (SELECT * FROM {leitura}) TO '{parquet}' (FORMAT parquet)")
    linhas = duckdb.sql(f"SELECT count(*) FROM '{parquet}'").fetchall()[0][0]
    colunas = [c[0] for c in duckdb.sql(f"DESCRIBE SELECT * FROM '{parquet}'").fetchall()]
    return linhas, colunas


def main() -> None:
    PASTA_BRUTO.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    arquivo_zip = PASTA_BRUTO / "emendas.zip"

    with httpx.Client(timeout=httpx.Timeout(300, connect=30), follow_redirects=True) as cliente:
        try:
            baixar(cliente, URL_LOTE, arquivo_zip)
        except httpx.HTTPError as erro:
            if not arquivo_zip.exists():
                print(f"Download das emendas falhou e não há cópia anterior: {erro}")
                sys.exit(1)
            print(f"Download falhou ({type(erro).__name__}); usando a cópia anterior")

    with zipfile.ZipFile(arquivo_zip) as z:
        for nome_csv, tabela in ARQUIVOS.items():
            z.extract(nome_csv, PASTA_BRUTO)
            linhas, colunas = converter(PASTA_BRUTO / nome_csv, PASTA_PARQUET / f"{tabela}.parquet")
            print(f"{tabela}: {linhas:,} linhas".replace(",", "."))
            print(f"    colunas: {', '.join(colunas)}")


if __name__ == "__main__":
    main()
