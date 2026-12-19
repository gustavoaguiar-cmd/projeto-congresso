"""Detalhes de cada votação, usados pelas páginas dos deputados.

Os votos de cada deputado guardam só o código da votação; o texto (projeto,
assunto, ementa) fica aqui uma vez só, em vez de repetido em cada voto.
"""

import json

import duckdb
from _base import PAINEL

linhas = duckdb.sql(f"""
    SELECT idVotacao, data::VARCHAR, projetos, tipo_projeto, temas,
           left(ementa, 300), tipo_votacao, orient_governo, aprovacao, governo
    FROM '{PAINEL}/votacoes_plenario.parquet'
""").fetchall()
campos = ["id", "data", "projetos", "tipo_projeto", "temas", "ementa",
          "tipo_votacao", "orient_governo", "aprovacao", "governo"]
print(json.dumps({linha[0]: dict(zip(campos, linha, strict=True)) for linha in linhas}, ensure_ascii=False))
