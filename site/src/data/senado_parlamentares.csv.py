"""Governismo de cada senador, por governo, com a marca de quem está em exercício hoje."""

import duckdb
from _base import PAINEL, SENADO

hoje = SENADO / "senadores_em_exercicio.parquet"
em_exercicio = f"g.senador_id IN (SELECT senador_id FROM '{hoje}')" if hoje.exists() else "false"

duckdb.sql(f"""
    SELECT g.nome, g.partido, g.uf, g.governo, g.pct_com_governo, g.votos_comparaveis,
           g.ausencias, g.votos_secretos, g.amostra_pequena, g.senador_id,
           {em_exercicio} AS em_exercicio
    FROM '{PAINEL}/senado_governismo.parquet' g
    WHERE g.governo IS NOT NULL
    ORDER BY g.governo, g.pct_com_governo DESC
""").to_csv("/dev/stdout")
