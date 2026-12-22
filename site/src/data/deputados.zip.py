"""Um arquivo por deputado, dentro de um .zip: resumo e todos os votos.

O site abre só o arquivo do deputado da página, e não o milhão de votos.
"""

import io
import json
import sys
import zipfile

import duckdb
from _base import GOVERNOS, PAINEL
from _base_eleitoral import base_de
from _eleicoes import eleicoes_de
from _emendas import emendas_de

# Ordem cronológica dos governos, para o mais recente ficar por último.
ordem = {p: i for i, (p,) in enumerate(duckdb.sql(
    f"SELECT mandato FROM read_csv('{GOVERNOS}') ORDER BY inicio").fetchall())}

resumos = duckdb.sql(f"""
    SELECT deputado_id, governo, nome, partido, uf, pct_com_governo, votos_comparaveis,
           pct_presenca, mandatos_desde_1983, amostra_pequena
    FROM '{PAINEL}/governismo.parquet'
""").fetchall()
votos = duckdb.sql(f"""
    SELECT deputado_id, list([idVotacao, voto, alinhamento] ORDER BY data DESC)
    FROM '{PAINEL}/votos_deputados.parquet'
    GROUP BY 1
""").fetchall()

deputados: dict = {}
for (dep_id, governo, nome, partido, uf, pct, comparaveis, presenca, mandatos, pequena) in resumos:
    d = deputados.setdefault(dep_id, {"id": dep_id, "nome": nome, "uf": uf, "mandatos": mandatos,
                                      "por_governo": [], "votos": []})
    d["por_governo"].append({"governo": governo, "partido": partido, "pct_com_governo": pct,
                             "votos_comparaveis": comparaveis, "pct_presenca": presenca,
                             "amostra_pequena": pequena})
for d in deputados.values():
    d["por_governo"].sort(key=lambda g: ordem.get(g["governo"], 99))
for dep_id, lista in votos:
    if dep_id in deputados:
        deputados[dep_id]["votos"] = lista
for dep_id, emendas in emendas_de("camara").items():
    if dep_id in deputados:
        deputados[dep_id]["emendas"] = emendas
for dep_id, eleicoes in eleicoes_de().items():
    if dep_id in deputados:
        deputados[dep_id]["eleicoes"] = eleicoes
for dep_id, base in base_de("camara").items():
    if dep_id in deputados:
        deputados[dep_id]["base"] = base

saida = io.BytesIO()
with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as arquivo:
    for dep_id, dados in deputados.items():
        arquivo.writestr(f"{dep_id}.json", json.dumps(dados, ensure_ascii=False))
sys.stdout.buffer.write(saida.getvalue())
