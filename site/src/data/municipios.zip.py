"""Um arquivo por estado (es.json, sp.json...) com os municípios e as emendas de cada um.

A página de um município abre só o arquivo do estado dele. Cada município:
  {"nome", "uf", "populacao", "ano_populacao", "total", "por_habitante", "posicao_uf", "municipios_uf",
   "por_tipo": [[governo, tipo, total], ...],
   "parlamentares": [[casa, id, nome, partido, uf, governo, total, pix, finalidade], ...],
   "votos_emendas": [[casa, id, nome, ano_eleicao, votos, emendas, tem_pagina], ...]}  (mandato em curso)
Valores em R$, arredondados ao real.
"""

import io
import json
import sys
import zipfile
from collections import defaultdict

import duckdb
from _base import GOVERNOS, PAINEL
from _base_eleitoral import atuais_por_municipio

saida = io.BytesIO()
estados: dict = defaultdict(dict)
if (PAINEL / "municipios.parquet").exists():
    for cod, uf, nome, slug, pop, ano, total, por_hab, pos, n_uf in duckdb.sql(f"""
        SELECT codigo_ibge, uf, nome, slug, populacao, ano_populacao, round(total)::DOUBLE,
               round(por_habitante, 2)::DOUBLE, posicao_uf, municipios_uf
        FROM '{PAINEL}/municipios.parquet'
    """).fetchall():
        estados[uf][cod] = {"slug": slug, "nome": nome, "uf": uf, "populacao": pop, "ano_populacao": ano,
                            "total": total, "por_habitante": por_hab, "posicao_uf": pos,
                            "municipios_uf": n_uf, "por_tipo": [], "parlamentares": []}
    por_codigo = {cod: m for municipios in estados.values() for cod, m in municipios.items()}
    for cod, governo, tipo, total in duckdb.sql(f"""
        SELECT codigo_ibge, governo, tipo, round(total)::DOUBLE FROM '{PAINEL}/emendas_municipio.parquet'
        ORDER BY total DESC
    """).fetchall():
        por_codigo[cod]["por_tipo"].append([governo, tipo, total])
    # Nome e partido de cada parlamentar no período (Câmara e Senado). Quem já tinha saído
    # quando a emenda foi paga (restos a pagar) fica com o nome e o partido do último período.
    for row in duckdb.sql(f"""
        WITH nomes AS (
            SELECT 'camara' AS casa, deputado_id AS id, governo, any_value(nome) AS nome,
                   any_value(partido) AS partido, any_value(uf) AS uf
            FROM '{PAINEL}/governismo.parquet' GROUP BY 1, 2, 3
            UNION ALL
            SELECT 'senado', senador_id, governo, any_value(nome), any_value(partido), any_value(uf)
            FROM '{PAINEL}/senado_governismo.parquet' WHERE governo IS NOT NULL GROUP BY 1, 2, 3
        ),
        ultimo AS (
            SELECT DISTINCT ON (n.casa, n.id) n.casa, n.id, n.nome, n.partido, n.uf
            FROM nomes n JOIN read_csv('{GOVERNOS}') g ON g.mandato = n.governo
            ORDER BY n.casa, n.id, g.inicio DESC
        )
        SELECT p.codigo_ibge, p.casa, p.parlamentar_id,
               coalesce(n.nome, u.nome), coalesce(n.partido, u.partido), coalesce(n.uf, u.uf), p.governo,
               round(p.total)::DOUBLE, round(p.pix)::DOUBLE, round(p.finalidade)::DOUBLE
        FROM '{PAINEL}/emendas_municipio_parlamentar.parquet' p
        LEFT JOIN nomes n ON n.casa = p.casa AND n.id = p.parlamentar_id AND n.governo = p.governo
        LEFT JOIN ultimo u ON u.casa = p.casa AND u.id = p.parlamentar_id
        ORDER BY p.total DESC
    """).fetchall():
        por_codigo[row[0]]["parlamentares"].append(list(row[1:]))
    # Votos e emendas de quem tem mandato em curso (deputados e senadores).
    for cod, lista in atuais_por_municipio().items():
        if cod in por_codigo:
            por_codigo[cod]["votos_emendas"] = lista

with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as arquivo:
    for uf, municipios in estados.items():
        dados = {m.pop("slug"): m for m in municipios.values()}
        arquivo.writestr(f"{uf.lower()}.json", json.dumps(dados, ensure_ascii=False, separators=(",", ":")))
sys.stdout.buffer.write(saida.getvalue())
