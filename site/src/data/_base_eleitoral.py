"""Base eleitoral e emendas no mandato (transform/base_eleitoral.py) para o site.

- `base_de(casa)`: para cada parlamentar, os mandatos com as medidas e os municípios
  onde teve mais votos ou recebeu mais emendas;
- `atuais_por_municipio()`: em cada município, os parlamentares com mandato em curso
  que tiveram votos ou mandaram emendas para lá;
- `resumo()`: medianas por Casa e eleição, para a página de eleições.

Sem os arquivos, tudo volta vazio e as páginas não mostram a seção.
"""

from datetime import date
from pathlib import Path

import duckdb
from _base import PAINEL

MEDIDAS = Path(PAINEL) / "base_eleitoral.parquet"
MUNICIPIOS = Path(PAINEL) / "base_eleitoral_municipio.parquet"
CADASTRO = Path(PAINEL) / "municipios.parquet"
MENSAL = Path(PAINEL) / "emendas_parlamentar_mes.parquet"
POR_LISTA = 12  # municípios com mais votos e com mais emendas, em cada mandato


def disponivel() -> bool:
    return MEDIDAS.exists() and MUNICIPIOS.exists() and CADASTRO.exists()


def linhas(sql: str) -> list[dict]:
    rel = duckdb.sql(sql)
    return [dict(zip(rel.columns, r, strict=True)) for r in rel.fetchall()]


def ultimo_mes() -> str | None:
    if not MENSAL.exists():
        return None
    mes = duckdb.sql(f"SELECT max(mes) FROM '{MENSAL}'").fetchall()[0][0]
    return str(mes)[:7] if mes else None


def base_de(casa: str) -> dict[int, list]:
    if not disponivel():
        return {}
    ate = ultimo_mes()
    medidas = linhas(f"""
        SELECT parlamentar_id, ano_eleicao, year(inicio) AS inicio, year(fim) AS fim, uf, votos,
               round(emendas)::DOUBLE AS emendas, municipios_com_voto, municipios_com_emenda, municipios_base,
               fracao_votos_onde_mandou, fracao_populacao_onde_mandou, fracao_emendas_base, fracao_populacao_base
        FROM '{MEDIDAS}' WHERE casa = '{casa}'
    """)
    municipios = linhas(f"""
        WITH b AS (
            SELECT b.*,
                   row_number() OVER (PARTITION BY parlamentar_id, ano_eleicao ORDER BY votos DESC) AS ordem_votos,
                   row_number() OVER (PARTITION BY parlamentar_id, ano_eleicao ORDER BY emendas DESC) AS ordem_emendas
            FROM '{MUNICIPIOS}' b WHERE casa = '{casa}'
        )
        SELECT b.parlamentar_id, b.ano_eleicao, coalesce(m.nome, '?') AS nome,
               CASE WHEN m.slug IS NULL THEN '' ELSE lower(b.uf) || '/' || m.slug END AS endereco,
               b.votos, round(b.emendas)::DOUBLE AS emendas
        FROM b LEFT JOIN '{CADASTRO}' m USING (codigo_ibge)
        WHERE (b.ordem_votos <= {POR_LISTA} AND b.votos > 0) OR (b.ordem_emendas <= {POR_LISTA} AND b.emendas > 0)
        ORDER BY b.votos DESC, b.emendas DESC
    """)
    lista: dict = {}
    for m in municipios:
        lista.setdefault((m["parlamentar_id"], m["ano_eleicao"]), []).append(
            [m["nome"], m["endereco"], m["votos"], m["emendas"]])
    saida: dict[int, list] = {}
    for d in sorted(medidas, key=lambda x: -x["ano_eleicao"]):
        pid = d.pop("parlamentar_id")
        saida.setdefault(pid, []).append({**d, "ate": ate, "municipios": lista.get((pid, d["ano_eleicao"]), [])})
    return saida


def atuais_por_municipio() -> dict[int, list]:
    """codigo_ibge -> [[casa, id, nome, ano_eleicao, votos, emendas, tem_pagina], ...], com mandato em curso."""
    if not disponivel():
        return {}
    hoje = date.today().isoformat()
    linhas_mun = duckdb.sql(f"""
        WITH nomes AS (
            SELECT 'camara' AS casa, deputado_id AS id, arg_max(nome, governo) AS nome FROM '{PAINEL}/governismo.parquet' GROUP BY 2
            UNION ALL
            SELECT 'senado', senador_id, arg_max(nome, governo) FROM '{PAINEL}/senado_governismo.parquet' GROUP BY 2
        ),
        atuais AS (
            SELECT b.*,
                   row_number() OVER (PARTITION BY b.casa, b.codigo_ibge ORDER BY b.votos DESC) AS ordem_votos
            FROM '{MUNICIPIOS}' b WHERE b.inicio <= DATE '{hoje}' AND DATE '{hoje}' < b.fim
        )
        SELECT a.codigo_ibge, a.casa, a.parlamentar_id, n.nome, a.ano_eleicao, a.votos,
               round(a.emendas)::DOUBLE, n.nome IS NOT NULL
        FROM atuais a LEFT JOIN nomes n ON n.casa = a.casa AND n.id = a.parlamentar_id
        -- Quem mandou emenda para cá e, na Casa, os 10 que tiveram mais votos aqui.
        WHERE a.emendas > 0 OR (a.ordem_votos <= 10 AND a.votos > 0)
        ORDER BY a.emendas DESC, a.votos DESC
    """).fetchall()
    saida: dict[int, list] = {}
    for cod, *resto in linhas_mun:
        saida.setdefault(cod, []).append(resto)
    return saida


def resumo() -> dict:
    if not disponivel():
        return {}
    ate = ultimo_mes()
    return {"ate": f"{ate[5:7]}/{ate[:4]}" if ate else None, "medianas": linhas(f"""
        SELECT casa, ano_eleicao, year(inicio) AS inicio, year(fim) AS fim, count(*) AS parlamentares,
               median(fracao_votos_onde_mandou)::DOUBLE AS votos_onde_mandou,
               median(fracao_populacao_onde_mandou)::DOUBLE AS populacao_onde_mandou,
               median(municipios_base)::DOUBLE AS municipios_base,
               median(fracao_populacao_base)::DOUBLE AS populacao_base,
               median(fracao_emendas_base)::DOUBLE AS emendas_base
        FROM '{MEDIDAS}' WHERE uf <> 'DF' AND emendas > 0
        GROUP BY ALL ORDER BY casa, ano_eleicao
    """)}
