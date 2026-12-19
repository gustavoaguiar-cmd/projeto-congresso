"""Governismo de cada deputado, por governo, com a marca de quem está em exercício hoje."""

import duckdb
from _base import CAMARA, PAINEL

# Se a lista de hoje ainda não foi coletada, ninguém fica marcado (o site mostra todos).
hoje = CAMARA / "deputados_em_exercicio.parquet"
em_exercicio = f"g.deputado_id IN (SELECT id FROM '{hoje}')" if hoje.exists() else "false"

duckdb.sql(f"""
    SELECT g.nome, g.partido, g.uf, g.governo, g.legislatura,
           g.pct_com_governo, g.votos_comparaveis, g.pct_presenca,
           g.mandatos_desde_1983 AS mandatos, g.amostra_pequena, g.deputado_id,
           {em_exercicio} AS em_exercicio
    FROM '{PAINEL}/governismo.parquet' g
    ORDER BY g.governo, g.pct_com_governo DESC
""").to_csv("/dev/stdout")
