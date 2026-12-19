"""Governismo de cada deputado, por governo."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    SELECT nome, partido, uf, governo, legislatura,
           pct_com_governo, votos_comparaveis, pct_presenca,
           mandatos_desde_1983 AS mandatos, amostra_pequena, deputado_id
    FROM '{PAINEL}/governismo.parquet'
    ORDER BY governo, pct_com_governo DESC
""").to_csv("/dev/stdout")
