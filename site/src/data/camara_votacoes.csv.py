"""Votações nominais do plenário da Câmara, com o % que seguiu o governo."""

import duckdb
from _base import PAINEL

duckdb.sql(f"""
    WITH seguiu AS (
        SELECT idVotacao,
               round(100 * avg(seguiu_governo::INT), 1) AS pct_seguiu
        FROM '{PAINEL}/votos_deputados.parquet'
        GROUP BY 1
    )
    SELECT v.data, v.projetos, v.tipo_projeto, v.temas, left(v.ementa, 220) AS ementa,
           v.tipo_votacao, v.orient_governo, v.fonte_orientacao, v.votosSim, v.votosNao,
           s.pct_seguiu, v.governo, v.idVotacao
    FROM '{PAINEL}/votacoes_plenario.parquet' v
    LEFT JOIN seguiu s USING (idVotacao)
    ORDER BY v.data DESC
""").to_csv("/dev/stdout")
