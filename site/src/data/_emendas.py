"""Emendas de cada parlamentar (totais por governo e destinos), para as páginas individuais."""

from collections import defaultdict

import duckdb
from _base import GOVERNOS, PAINEL


def emendas_de(casa: str) -> dict:
    """{id: {"por_governo": [...], "destinos": [[governo, uf, município, pix, finalidade, total, quem recebeu], ...]}}.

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
        f"SELECT presidente FROM read_csv('{GOVERNOS}') ORDER BY inicio").fetchall())}
    for item in saida.values():
        item["por_governo"].sort(key=lambda g: ordem.get(g["governo"], 99))
    if destinos.exists():
        for pid, lista in duckdb.sql(f"""
            SELECT parlamentar_id,
                   list([governo, uf, municipio, round(pix)::VARCHAR, round(finalidade)::VARCHAR,
                         round(total)::VARCHAR, coalesce(favorecidos, '')] ORDER BY total DESC)
            FROM '{destinos}' WHERE casa = '{casa}'
            GROUP BY 1
        """).fetchall():
            # Números voltam a ser números (a lista do DuckDB precisa de um tipo só).
            saida[pid]["destinos"] = [[g, u, m, float(a), float(b), float(c), f] for g, u, m, a, b, c, f in lista]
    return dict(saida)
