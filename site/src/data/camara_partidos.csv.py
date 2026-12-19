"""Média de governismo por partido e legislatura (sem amostras pequenas)."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    SELECT legislatura, partido, count(*) AS parlamentares,
           round(avg(pct_com_governo), 1) AS pct_medio
    FROM '{PAINEL}/governismo.parquet'
    WHERE legislatura IN (56, 57) AND NOT amostra_pequena
    GROUP BY 1, 2 HAVING count(*) >= 3
    ORDER BY 1 DESC, 4 DESC
""").to_csv("/dev/stdout")
