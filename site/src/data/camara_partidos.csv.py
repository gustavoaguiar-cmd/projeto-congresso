"""Média de governismo por partido e governo (sem amostras pequenas)."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    SELECT governo, partido, count(*) AS parlamentares,
           round(avg(pct_com_governo), 1) AS pct_medio
    FROM '{PAINEL}/governismo.parquet'
    WHERE NOT amostra_pequena
    GROUP BY 1, 2 HAVING count(*) >= 3
    ORDER BY 1, 4 DESC
""").to_csv("/dev/stdout")
