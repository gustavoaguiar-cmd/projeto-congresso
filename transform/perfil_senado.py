"""Perfil dos dados do Senado: como a fonte escreve votos e orientações.

Como rodar:
    uv run python -m transform.perfil_senado
"""

import duckdb

PASTA = "data/parquet/senado"


def tabela(nome: str) -> str:
    return f"read_parquet('{PASTA}/{nome}-*.parquet', union_by_name=true)"


CONSULTAS = {
    "Votações e votos por ano": f"""
        SELECT year(data::DATE) ano, count(DISTINCT v.idVotacao) votacoes,
               count(*) FILTER (WHERE vt.idVotacao IS NOT NULL) votos
        FROM {tabela('votacoes')} v LEFT JOIN {tabela('votos')} vt USING (idVotacao)
        GROUP BY 1 ORDER BY 1""",
    "Votos registrados": f"SELECT voto, count(*) n FROM {tabela('votos')} GROUP BY 1 ORDER BY 2 DESC",
    "Orientações possíveis": f"SELECT orientacao, count(*) n FROM {tabela('orientacoes')} GROUP BY 1 ORDER BY 2 DESC",
    "Bancadas que orientam (40 mais comuns)": f"""
        SELECT bancada, count(*) n FROM {tabela('orientacoes')} GROUP BY 1 ORDER BY 2 DESC LIMIT 40""",
    "Cobertura: votações com alguma orientação, por ano": f"""
        SELECT year(v.data::DATE) ano, count(*) votacoes,
               count(*) FILTER (WHERE v.idVotacao IN (SELECT idVotacao FROM {tabela('orientacoes')})) com_orientacao,
               count(*) FILTER (WHERE v.idVotacao IN (
                   SELECT idVotacao FROM {tabela('orientacoes')}
                   WHERE bancada ILIKE '%gov%')) com_governo
        FROM {tabela('votacoes')} v GROUP BY 1 ORDER BY 1""",
    "Votações secretas": f"SELECT secreta, count(*) FROM {tabela('votacoes')} GROUP BY 1",
}


def main() -> None:
    for titulo, sql in CONSULTAS.items():
        print(f"\n=== {titulo} ===")
        try:
            duckdb.sql(sql).show(max_width=200, max_rows=60)
        except duckdb.Error as erro:
            print(f"(consulta falhou: {erro})")


if __name__ == "__main__":
    main()
