"""Emendas pagas por estado de destino, governo e tipo de emenda (todas as emendas)."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    SELECT uf, governo,
           CASE
             WHEN tipo_emenda ILIKE 'Emenda Individual%' THEN 'Individual'
             WHEN tipo_emenda ILIKE '%Bancada%' THEN 'Bancada estadual'
             WHEN tipo_emenda ILIKE '%Comiss%' THEN 'Comissão'
             WHEN tipo_emenda ILIKE '%Relator%' THEN 'Relator'
             ELSE 'Outras'
           END AS tipo,
           round(sum(total_pago) / 1e6, 1) AS pago_mi
    FROM '{PAINEL}/emendas_uf.parquet'
    WHERE uf IS NOT NULL AND length(uf) = 2
    GROUP BY 1, 2, 3
    ORDER BY 2, 4 DESC
""").to_csv("/dev/stdout")
