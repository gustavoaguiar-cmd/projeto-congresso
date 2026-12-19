"""Governismo de cada deputado, por legislatura (56 e 57)."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    SELECT nome, partido, uf, legislatura,
           pct_com_governo, votos_comparaveis, pct_presenca,
           mandatos_desde_1983 AS mandatos, amostra_pequena, deputado_id
    FROM '{PAINEL}/governismo.parquet'
    WHERE legislatura IN (56, 57)
    ORDER BY legislatura DESC, pct_com_governo DESC
""").to_csv("/dev/stdout")
