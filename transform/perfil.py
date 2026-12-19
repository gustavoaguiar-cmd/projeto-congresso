"""Perfil dos dados: mostra os valores que aparecem nas colunas-chave.

Antes de escrever os cruzamentos, olhamos como a fonte escreve as coisas:
"Sim" ou "SIM"? A bancada do governo se chama "Governo" ou "GOV."?
Errar um desses textos faria o cruzamento devolver zero linhas, sem erro.

Como rodar:
    uv run python -m transform.perfil
"""

import duckdb

PASTA = "data/parquet/camara"


def tabela(tema: str) -> str:
    """Junta todos os anos de um tema numa leitura só (o * pega todos os arquivos)."""
    return f"read_parquet('{PASTA}/{tema}-*.parquet', union_by_name=true)"


# Cada consulta mostra os valores mais frequentes de uma coluna.
CONSULTAS = {
    "Votos registrados": f"SELECT voto, count(*) n FROM {tabela('votacoesVotos')} GROUP BY 1 ORDER BY 2 DESC",
    "Orientações possíveis": f"SELECT orientacao, count(*) n FROM {tabela('votacoesOrientacoes')} GROUP BY 1 ORDER BY 2 DESC",
    "Bancadas que orientam (30 mais comuns)": f"SELECT siglaBancada, count(*) n FROM {tabela('votacoesOrientacoes')} GROUP BY 1 ORDER BY 2 DESC LIMIT 30",
    "Órgãos com votação nominal": f"""
        SELECT v.siglaOrgao, count(DISTINCT v.id) votacoes
        FROM {tabela('votacoes')} v
        WHERE v.id IN (SELECT DISTINCT idVotacao FROM {tabela('votacoesVotos')})
        GROUP BY 1 ORDER BY 2 DESC""",
    "Colunas de votacoesProposicoes": f"DESCRIBE SELECT * FROM {tabela('votacoesProposicoes')}",
    "Exemplo de votacoesProposicoes": f"SELECT * FROM {tabela('votacoesProposicoes')} LIMIT 3",
    "Tipos de proposição votadas no plenário": f"""
        SELECT p.proposicao_siglaTipo tipo, count(DISTINCT p.idVotacao) votacoes
        FROM {tabela('votacoesProposicoes')} p
        WHERE p.idVotacao IN (SELECT DISTINCT idVotacao FROM {tabela('votacoesVotos')})
        GROUP BY 1 ORDER BY 2 DESC""",
    "Cobertura da orientação do governo por ano (plenário, nominais)": f"""
        WITH nominais AS (SELECT DISTINCT idVotacao FROM {tabela('votacoesVotos')}),
        plen AS (
            SELECT v.id, year(v.data) ano FROM {tabela('votacoes')} v
            JOIN nominais n ON n.idVotacao = v.id WHERE v.siglaOrgao = 'PLEN'
        ),
        ori AS (SELECT idVotacao, bool_or(siglaBancada = 'Governo') tem_gov, count(*) n
                FROM {tabela('votacoesOrientacoes')} GROUP BY 1)
        SELECT ano, count(*) nominais,
               count(ori.idVotacao) com_alguma_orientacao,
               count(*) FILTER (WHERE tem_gov) com_governo
        FROM plen LEFT JOIN ori ON ori.idVotacao = plen.id
        GROUP BY 1 ORDER BY 1""",
    "Bancadas com nome parecido com governo/líder": f"""
        SELECT siglaBancada, min(year(v.data)) de, max(year(v.data)) ate, count(*) n
        FROM {tabela('votacoesOrientacoes')} o JOIN {tabela('votacoes')} v ON v.id = o.idVotacao
        WHERE siglaBancada ILIKE '%gov%' OR siglaBancada ILIKE '%lid%' OR siglaBancada ILIKE '%maioria%'
        GROUP BY 1 ORDER BY 4 DESC""",
    "Colunas de lideres": "DESCRIBE SELECT * FROM read_parquet('data/parquet/camara/lideres.parquet')",
    "Líderes do Governo": """
        SELECT * FROM read_parquet('data/parquet/camara/lideres.parquet') t
        WHERE lower(t::VARCHAR) LIKE '%governo%' LIMIT 20""",
}


def main() -> None:
    for titulo, sql in CONSULTAS.items():
        print(f"\n=== {titulo} ===")
        try:
            duckdb.sql(sql).show(max_width=250)  # show() imprime como tabela
        except duckdb.Error as erro:
            # Se uma coluna tiver outro nome, o erro mostra quais existem.
            print(f"(consulta falhou: {erro})")


if __name__ == "__main__":
    main()
