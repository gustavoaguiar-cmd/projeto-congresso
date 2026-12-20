"""Emendas de cada parlamentar (totais por governo e destinos), para as páginas individuais."""

from collections import defaultdict

import duckdb
from _base import GOVERNOS, PAINEL, RAIZ

# Mesma ligação de nomes de transform/municipios.py: liga o destino à página do município.
CHAVE = "regexp_replace(upper(strip_accents({})), '[^A-Z]', '', 'g')"


def emendas_de(casa: str) -> dict:
    """{id: {"por_governo": [...], "destinos": [[governo, uf, município, pix, finalidade, total, quem recebeu, página], ...]}}.

    "página" é o endereço da página do município ("es/vitoria"), ou "" quando não há.

    Valores em R$, arredondados ao real. Se as emendas ainda não foram processadas, devolve vazio.
    """
    totais, destinos = PAINEL / "emendas_parlamentar.parquet", PAINEL / "emendas_destinos.parquet"
    if not totais.exists():
        return {}
    saida: dict = defaultdict(lambda: {"por_governo": [], "destinos": []})
    for pid, governo, total, pix, fin, municipios in duckdb.sql(f"""
        SELECT parlamentar_id, governo, round(total_pago), round(coalesce(pago_transferencia_especial, 0)),
               round(coalesce(pago_finalidade_definida, 0)), municipios_atendidos
        FROM '{totais}' WHERE casa = '{casa}'
    """).fetchall():
        saida[pid]["por_governo"].append({"governo": governo, "total": total, "pix": pix,
                                          "finalidade": fin, "municipios": municipios})
    # Períodos em ordem cronológica (o mais antigo primeiro).
    ordem = {p: i for i, (p,) in enumerate(duckdb.sql(
        f"SELECT mandato FROM read_csv('{GOVERNOS}') ORDER BY inicio").fetchall())}
    for item in saida.values():
        item["por_governo"].sort(key=lambda g: ordem.get(g["governo"], 99))
    if destinos.exists():
        municipios = PAINEL / "municipios.parquet"
        nomes = RAIZ / "seeds" / "municipios_nomes.csv"
        if municipios.exists():
            ligados = f"""
                SELECT d.*, coalesce(lower(m.uf) || '/' || m.slug, '') AS endereco
                FROM d
                LEFT JOIN read_csv('{nomes}', all_varchar = true) a
                       ON a.uf = d.uf AND {CHAVE.format('a.nome_portal')} = {CHAVE.format('d.municipio')}
                LEFT JOIN '{municipios}' m
                       ON m.uf = d.uf AND {CHAVE.format('m.nome')} = {CHAVE.format('coalesce(a.nome_ibge, d.municipio)')}
            """
        else:
            ligados = "SELECT d.*, '' AS endereco FROM d"
        for pid, lista in duckdb.sql(f"""
            WITH d AS (SELECT * FROM '{destinos}' WHERE casa = '{casa}'),
            ligados AS ({ligados})
            SELECT parlamentar_id,
                   list([governo, uf, municipio, round(pix)::VARCHAR, round(finalidade)::VARCHAR,
                         round(total)::VARCHAR, coalesce(favorecidos, ''), endereco] ORDER BY total DESC)
            FROM ligados
            GROUP BY 1
        """).fetchall():
            # Números voltam a ser números (a lista do DuckDB precisa de um tipo só).
            saida[pid]["destinos"] = [[g, u, mu, float(a), float(b), float(c), f, e]
                                      for g, u, mu, a, b, c, f, e in lista]
    return dict(saida)
