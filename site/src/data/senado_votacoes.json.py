"""Detalhes de cada votação do Senado, usados pelas páginas dos senadores."""

import json

import duckdb
from _base import PAINEL

linhas = duckdb.sql(f"""
    SELECT idVotacao::VARCHAR, data::VARCHAR, projeto, tipo_projeto, left(ementa, 300),
           descricao, resultado, secreta, orient_governo
    FROM '{PAINEL}/senado_votacoes.parquet'
""").fetchall()
campos = ["id", "data", "projeto", "tipo_projeto", "ementa", "descricao", "resultado", "secreta", "orient_governo"]
print(json.dumps({linha[0]: dict(zip(campos, linha, strict=True)) for linha in linhas}, ensure_ascii=False))
