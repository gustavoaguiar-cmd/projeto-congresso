"""Governismo de cada senador, por governo."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    SELECT nome, partido, uf, governo, pct_com_governo, votos_comparaveis,
           ausencias, votos_secretos, amostra_pequena, senador_id
    FROM '{PAINEL}/senado_governismo.parquet'
    WHERE governo IS NOT NULL
    ORDER BY governo, pct_com_governo DESC
""").to_csv("/dev/stdout")
