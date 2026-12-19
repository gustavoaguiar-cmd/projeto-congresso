"""Números gerais, governos e data da última votação, para as páginas."""

import datetime
import json

import duckdb
from _base import GOVERNOS, PAINEL


def um(sql: str):
    return duckdb.sql(sql).fetchall()[0][0]


resumo = {
    "camara_votacoes": um(f"SELECT count(*) FROM '{PAINEL}/votacoes_plenario.parquet'"),
    "camara_votos": um(f"SELECT count(*) FROM '{PAINEL}/votos_deputados.parquet'"),
    "senado_votacoes": um(f"SELECT count(*) FROM '{PAINEL}/senado_votacoes.parquet'"),
    "senado_votos": um(f"SELECT count(*) FROM '{PAINEL}/senado_votos.parquet'"),
    "ultima_votacao": str(um(f"SELECT max(data) FROM '{PAINEL}/votacoes_plenario.parquet'")),
    "gerado_em": datetime.datetime.now(datetime.UTC).strftime("%d/%m/%Y %H:%M UTC"),
    "governos": [
        {"presidente": p, "nome_curto": n, "partido": pa, "inicio": str(i), "fim": None if f is None else str(f)}
        for p, n, pa, i, f in duckdb.sql(
            f"SELECT presidente, nome_curto, partido_na_posse, inicio, fim FROM read_csv('{GOVERNOS}')"
        ).fetchall()
    ],
}
print(json.dumps(resumo, ensure_ascii=False))
