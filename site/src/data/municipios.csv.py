"""Lista de todos os municípios com o total de emendas desde 2019, para a busca da página Municípios."""

import duckdb
from _base import PAINEL

arquivo = PAINEL / "municipios.parquet"
if arquivo.exists():
    duckdb.sql(f"""
        SELECT nome, uf, lower(uf) || '/' || slug AS endereco, populacao, round(total)::DOUBLE AS total,
               round(por_habitante, 2)::DOUBLE AS por_habitante, posicao_uf, municipios_uf
        FROM '{arquivo}'
        ORDER BY uf, nome
    """).to_csv("/dev/stdout")
else:
    print("nome,uf,endereco,populacao,total,por_habitante,posicao_uf,municipios_uf")
