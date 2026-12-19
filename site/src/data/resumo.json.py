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
    # Emendas: total pago desde a posse de 2019 (todas as emendas) e o mês mais recente na fonte.
    "emendas_pago_bi": round(um(f"SELECT sum(total_pago) FROM '{PAINEL}/emendas_uf.parquet'") / 1e9, 1),
    "emendas_pct_ligado": json.loads((PAINEL / "emendas_cobertura.json").read_text())["pct_valor_ligado"]
    if (PAINEL / "emendas_cobertura.json").exists() else None,
    "governos": [
        {"mandato": m, "presidente": p, "nome_curto": n, "partido": pa, "inicio": str(i),
         "fim": None if f is None else str(f), "atual": atual}
        # Só os mandatos já iniciados (um mandato futuro ainda não tem dados).
        for m, p, n, pa, i, f, atual in duckdb.sql(f"""
            SELECT mandato, presidente, nome_curto, partido_na_posse, inicio, fim,
                   current_date BETWEEN inicio::DATE AND coalesce(fim::DATE, DATE '2099-12-31')
            FROM read_csv('{GOVERNOS}')
            WHERE inicio::DATE <= current_date
            ORDER BY inicio
        """).fetchall()
    ],
}
print(json.dumps(resumo, ensure_ascii=False))
