"""Emendas pagas por estado de destino, governo e tipo de emenda (todas as emendas)."""

import duckdb
from _base import PAINEL, RAIZ

POP = RAIZ / "data" / "parquet" / "ibge" / "populacao_uf.parquet"
# Código IBGE da UF -> sigla.
UF_IBGE = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI",
           23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES",
           33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}
siglas = ", ".join(f"({c}, '{s}')" for c, s in UF_IBGE.items())
populacao = (
    f"SELECT s.sigla AS uf, p.populacao, p.ano AS ano_populacao FROM '{POP}' p "
    f"JOIN (VALUES {siglas}) s(codigo, sigla) ON s.codigo = p.codigo_ibge"
    if POP.exists() else "SELECT NULL::VARCHAR AS uf, NULL::BIGINT AS populacao, NULL::INT AS ano_populacao"
)

duckdb.sql(f"""
    WITH pop AS ({populacao}),
    base AS (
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
    )
    -- Por habitante: reais pagos no período ÷ população estimada do estado (IBGE).
    SELECT b.*, p.populacao, p.ano_populacao,
           round(b.pago_mi * 1e6 / p.populacao, 2) AS reais_por_habitante
    FROM base b LEFT JOIN pop p USING (uf)
    ORDER BY governo, pago_mi DESC
""").to_csv("/dev/stdout")
