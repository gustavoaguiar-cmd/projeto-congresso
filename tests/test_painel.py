"""Testa os cruzamentos com dados inventados e pequenos, sem internet."""

import duckdb

from transform import painel


def criar_parquet(sql_select: str, caminho: str) -> None:
    duckdb.sql(f"COPY ({sql_select}) TO '{caminho}' (FORMAT parquet)")


def test_painel(tmp_path, monkeypatch):
    # Rodamos dentro de uma pasta temporária, com a mesma estrutura do projeto.
    monkeypatch.chdir(tmp_path)
    pasta = tmp_path / "data/parquet/camara"
    pasta.mkdir(parents=True)

    # Duas votações no plenário (uma de urgência) e uma simbólica, sem votos.
    criar_parquet("""
        SELECT * FROM (VALUES
            ('V1', DATE '2025-03-10', 'Aprovado o Requerimento de urgência', 1, 2, 1, 'PLEN'),
            ('V2', DATE '2025-03-11', 'Aprovada a Proposição', 1, 1, 2, 'PLEN'),
            ('V3', DATE '2025-03-12', 'Aprovado (simbólica)', 1, 0, 0, 'PLEN')
        ) t(id, data, descricao, aprovacao, votosSim, votosNao, siglaOrgao)
    """, f"{pasta}/votacoes-2025.parquet")

    # Ana vota sempre como o governo orienta; Bia vota sempre ao contrário.
    criar_parquet("""
        SELECT * FROM (VALUES
            ('V1', 'Sim', 1, 'Ana', 'AAA', 'SP', 57),
            ('V1', 'Não', 2, 'Bia', 'BBB', 'RJ', 57),
            ('V2', 'Não', 1, 'Ana', 'AAA', 'SP', 57),
            ('V2', 'Sim', 2, 'Bia', 'BBB', 'RJ', 57)
        ) t(idVotacao, voto, deputado_id, deputado_nome, deputado_siglaPartido, deputado_siglaUf, deputado_idLegislatura)
    """, f"{pasta}/votacoesVotos-2025.parquet")

    criar_parquet("""
        SELECT * FROM (VALUES ('V1', 'Governo', 'Sim'), ('V2', 'Governo', 'Não'), ('V2', 'PT', 'Sim'))
        t(idVotacao, siglaBancada, orientacao)
    """, f"{pasta}/votacoesOrientacoes-2025.parquet")

    criar_parquet("""
        SELECT * FROM (VALUES ('V1', 'REQ 1/2025', 'Urgência para o PL 10', 'REQ'),
                              ('V2', 'PL 10/2025', 'Dispõe sobre X', 'PL'))
        t(idVotacao, proposicao_titulo, proposicao_ementa, proposicao_siglaTipo)
    """, f"{pasta}/votacoesProposicoes-2025.parquet")

    # Ana teve 3 mandatos; Bia, 1.
    criar_parquet("""
        SELECT * FROM (VALUES (1, 55), (1, 56), (1, 57), (2, 57), (2, 57)) t(id, idLegislatura)
    """, f"{pasta}/deputados_legislaturas.parquet")

    painel.main()

    saida = tmp_path / "data/parquet/painel"
    votacoes = duckdb.sql(f"SELECT idVotacao, tipo_votacao FROM '{saida}/votacoes_plenario.parquet' ORDER BY 1").fetchall()
    # A simbólica (V3) fica de fora; a V1 é classificada como urgência.
    assert votacoes == [("V1", "urgência"), ("V2", "mérito")]

    governismo = duckdb.sql(f"""
        SELECT nome, pct_com_governo, mandatos_desde_1983
        FROM '{saida}/governismo.parquet' ORDER BY nome
    """).fetchall()
    # Ana seguiu o governo nas 2 (100%); Bia em nenhuma (0%). Bia repetida conta 1 mandato.
    assert governismo == [("Ana", 100.0, 3), ("Bia", 0.0, 1)]
