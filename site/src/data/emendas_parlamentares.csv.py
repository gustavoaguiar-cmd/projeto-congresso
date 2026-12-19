"""Emendas individuais pagas a cada parlamentar, por governo, ao lado do governismo dele."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    WITH gov AS (
        SELECT 'camara' AS casa, deputado_id AS id, governo, nome, partido, uf,
               pct_com_governo, amostra_pequena
        FROM '{PAINEL}/governismo.parquet'
        UNION ALL
        SELECT 'senado', senador_id, governo, nome, partido, uf, pct_com_governo, amostra_pequena
        FROM '{PAINEL}/senado_governismo.parquet'
    )
    SELECT e.casa, e.parlamentar_id AS id, e.governo, g.nome, g.partido, g.uf,
           g.pct_com_governo, coalesce(g.amostra_pequena, true) AS amostra_pequena,
           round(e.total_pago / 1e6, 2)                                AS pago_mi,
           round(coalesce(e.pago_transferencia_especial, 0) / 1e6, 2) AS pix_mi,
           round(coalesce(e.pago_finalidade_definida, 0) / 1e6, 2)    AS finalidade_mi,
           e.municipios_atendidos
    FROM '{PAINEL}/emendas_parlamentar.parquet' e
    -- Só quem votou no período (tem nome, partido e governismo); ex-parlamentares ficam no total geral.
    JOIN gov g ON g.casa = e.casa AND g.id = e.parlamentar_id AND g.governo = e.governo
    ORDER BY e.governo, e.total_pago DESC
""").to_csv("/dev/stdout")
