"""Um arquivo por senador, dentro de um .zip: resumo, votos e emendas."""

import io
import json
import sys
import zipfile

import duckdb
from _base import GOVERNOS, PAINEL
from _base_eleitoral import base_de
from _emendas import emendas_de

ordem = {p: i for i, (p,) in enumerate(duckdb.sql(
    f"SELECT mandato FROM read_csv('{GOVERNOS}') ORDER BY inicio").fetchall())}

senadores: dict = {}
for (sid, governo, nome, partido, uf, pct, comparaveis, ausencias, secretos, pequena) in duckdb.sql(f"""
    SELECT senador_id, governo, nome, partido, uf, pct_com_governo, votos_comparaveis,
           ausencias, votos_secretos, amostra_pequena
    FROM '{PAINEL}/senado_governismo.parquet' WHERE governo IS NOT NULL
""").fetchall():
    s = senadores.setdefault(sid, {"id": sid, "nome": nome, "uf": uf, "por_governo": [], "votos": []})
    s["por_governo"].append({"governo": governo, "partido": partido, "pct_com_governo": pct,
                             "votos_comparaveis": comparaveis, "ausencias": ausencias,
                             "votos_secretos": secretos, "amostra_pequena": pequena})
for s in senadores.values():
    s["por_governo"].sort(key=lambda g: ordem.get(g["governo"], 99))
for sid, lista in duckdb.sql(f"""
    SELECT senador_id, list([idVotacao::VARCHAR, voto, alinhamento] ORDER BY data DESC)
    FROM '{PAINEL}/senado_votos.parquet' GROUP BY 1
""").fetchall():
    if sid in senadores:
        senadores[sid]["votos"] = lista
for sid, emendas in emendas_de("senado").items():
    if sid in senadores:
        senadores[sid]["emendas"] = emendas
for sid, base in base_de("senado").items():
    if sid in senadores:
        senadores[sid]["base"] = base

saida = io.BytesIO()
with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as arquivo:
    for sid, dados in senadores.items():
        arquivo.writestr(f"{sid}.json", json.dumps(dados, ensure_ascii=False))
sys.stdout.buffer.write(saida.getvalue())
