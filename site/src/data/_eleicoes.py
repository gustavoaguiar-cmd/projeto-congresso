"""Eleições de deputado federal (TSE) para o site: resumo da página e ficha de cada deputado.

Vem de transform/fundo_eleitoral.py. Sem os arquivos (TSE ainda não coletado),
tudo volta vazio e as páginas mostram um aviso.
"""

import json
from pathlib import Path

import duckdb
from _base import PAINEL

CANDIDATOS = Path(PAINEL) / "eleicoes_candidatos.parquet"
MUNICIPIOS = Path(PAINEL) / "eleicoes_municipio.parquet"
MODELOS = Path(PAINEL) / "eleicoes_modelos.json"
CADASTRO = Path(PAINEL) / "municipios.parquet"


def disponivel() -> bool:
    return CANDIDATOS.exists() and MUNICIPIOS.exists()


def linhas(sql: str) -> list[dict]:
    rel = duckdb.sql(sql)
    return [dict(zip(rel.columns, r, strict=True)) for r in rel.fetchall()]


def resumo_pagina() -> dict:
    """Números agregados da página /eleicoes."""
    if not disponivel():
        return {}
    c = f"'{CANDIDATOS}'"
    por_ano = linhas(f"""
        SELECT ano, count(*) AS candidatos, count(*) FILTER (WHERE votos > 0) AS com_votos,
               count(*) FILTER (WHERE eleito) AS eleitos,
               sum(fefc)::DOUBLE AS fefc_total,
               (sum(fefc) FILTER (WHERE eleito) / nullif(sum(fefc), 0))::DOUBLE AS fracao_fefc_eleitos,
               (sum(fefc) / nullif(sum(receita), 0))::DOUBLE AS fracao_fefc_receita,
               count(*) FILTER (WHERE eleito AND fefc = 0) AS eleitos_sem_fefc,
               median(fefc) FILTER (WHERE eleito)::DOUBLE AS fefc_mediano_eleitos,
               median(fefc) FILTER (WHERE NOT eleito AND votos > 0)::DOUBLE AS fefc_mediano_nao_eleitos,
               count(*) FILTER (WHERE deputado_no_mandato) AS tentaram_reeleicao,
               count(*) FILTER (WHERE deputado_no_mandato AND eleito) AS reeleitos
        FROM {c} GROUP BY 1 ORDER BY 1
    """)
    quintis = linhas(f"""
        WITH base AS (
            SELECT *, ntile(5) OVER (PARTITION BY ano, uf ORDER BY fefc, sq_candidato) AS faixa
            FROM {c} WHERE votos > 0
        )
        SELECT ano, faixa, count(*) AS candidatos, median(fefc)::DOUBLE AS fefc_mediano,
               avg(eleito::INT)::DOUBLE AS fracao_eleitos
        FROM base GROUP BY 1, 2 ORDER BY 1, 2
    """)
    quartis = linhas(f"""
        WITH base AS (
            SELECT *, ntile(4) OVER (PARTITION BY ano ORDER BY emendas_mandato + fefc, sq_candidato) AS faixa
            FROM {c} WHERE deputado_no_mandato
        )
        SELECT ano, faixa, count(*) AS deputados, median(emendas_mandato)::DOUBLE AS emendas_mediana,
               median(fefc)::DOUBLE AS fefc_mediana, median(emendas_mandato + fefc)::DOUBLE AS recursos_mediana,
               avg(eleito::INT)::DOUBLE AS fracao_reeleitos, avg(titular_eleito::INT)::DOUBLE AS fracao_titulares
        FROM base GROUP BY 1, 2 ORDER BY 1, 2
    """)
    deputados = linhas(f"""
        WITH reg AS (
            SELECT ano, sq_candidato,
                   (sum(votos) FILTER (WHERE emendas > 0) / nullif(sum(votos), 0))::DOUBLE AS fracao_votos_onde_mandou
            FROM '{MUNICIPIOS}' WHERE uf <> 'DF' GROUP BY 1, 2
        )
        SELECT c.ano, c.deputado_id, c.nome_urna AS nome, c.uf, c.partido, c.eleito, c.titular_eleito,
               c.votos, c.fefc::DOUBLE AS fefc, c.emendas_mandato::DOUBLE AS emendas,
               r.fracao_votos_onde_mandou,
               c.deputado_id IN (SELECT deputado_id FROM '{PAINEL}/governismo.parquet') AS tem_pagina
        FROM {c} c LEFT JOIN reg r USING (ano, sq_candidato)
        WHERE c.deputado_no_mandato
        ORDER BY c.ano DESC, c.emendas_mandato + c.fefc DESC
    """)
    modelos = json.loads(MODELOS.read_text()) if MODELOS.exists() else {}
    return {"por_ano": por_ano, "quintis": quintis, "quartis": quartis,
            "deputados": [[d["ano"], d["deputado_id"], d["nome"], d["uf"], d["partido"], d["eleito"],
                           d["titular_eleito"], d["votos"], d["fefc"], d["emendas"], d["fracao_votos_onde_mandou"], d["tem_pagina"]]
                          for d in deputados],
            "modelos": modelos}


def eleicoes_de() -> dict[int, list]:
    """Para cada deputado (id da Câmara): as eleições em que tentou a reeleição, com os municípios."""
    if not disponivel():
        return {}
    cand = linhas(f"""
        SELECT ano, sq_candidato, deputado_id, partido, resultado, eleito, votos,
               fefc::DOUBLE AS fefc, emendas_mandato::DOUBLE AS emendas
        FROM '{CANDIDATOS}' WHERE deputado_no_mandato
    """)
    municipios = linhas(f"""
        SELECT r.ano, r.sq_candidato, coalesce(m.nome, '?') AS nome, r.uf,
               CASE WHEN m.slug IS NULL THEN '' ELSE lower(r.uf) || '/' || m.slug END AS endereco,
               r.votos, r.emendas::DOUBLE AS emendas
        FROM '{MUNICIPIOS}' r LEFT JOIN '{CADASTRO}' m USING (codigo_ibge)
        QUALIFY row_number() OVER (PARTITION BY r.ano, r.sq_candidato ORDER BY r.votos DESC, r.emendas DESC) <= 15
    """)
    totais = {(r["ano"], r["sq_candidato"]): r for r in linhas(f"""
        SELECT ano, sq_candidato, sum(votos) AS votos,
               sum(votos) FILTER (WHERE emendas > 0) AS votos_onde_mandou,
               count(*) FILTER (WHERE emendas > 0) AS municipios_com_emenda,
               count(*) FILTER (WHERE votos > 0) AS municipios_com_voto
        FROM '{MUNICIPIOS}' GROUP BY 1, 2
    """)}
    lista_mun: dict = {}
    for m in municipios:
        lista_mun.setdefault((m["ano"], m["sq_candidato"]), []).append(
            [m["nome"], m["uf"], m["endereco"], m["votos"], m["emendas"]])
    saida: dict[int, list] = {}
    for c in sorted(cand, key=lambda x: x["ano"]):
        chave = (c["ano"], c["sq_candidato"])
        t = totais.get(chave, {})
        saida.setdefault(c["deputado_id"], []).append({
            "ano": c["ano"], "partido": c["partido"], "resultado": c["resultado"], "eleito": c["eleito"],
            "votos": c["votos"], "fefc": c["fefc"], "emendas": c["emendas"],
            "votos_onde_mandou": t.get("votos_onde_mandou") or 0,
            "municipios_com_emenda": t.get("municipios_com_emenda") or 0,
            "municipios_com_voto": t.get("municipios_com_voto") or 0,
            "municipios": lista_mun.get(chave, []),
        })
    return saida
