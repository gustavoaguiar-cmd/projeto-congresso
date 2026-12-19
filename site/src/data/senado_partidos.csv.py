"""Média de governismo por partido no Senado, por governo."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    SELECT governo, partido, count(*) AS parlamentares,
           round(avg(pct_com_governo), 1) AS pct_medio
    FROM '{PAINEL}/senado_governismo.parquet'
    WHERE governo IS NOT NULL AND NOT amostra_pequena
    GROUP BY 1, 2 HAVING count(*) >= 2
    ORDER BY 1, 4 DESC
""").to_csv("/dev/stdout")
