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
    (tmp_path / "seeds").mkdir()
    (tmp_path / "seeds/governos.csv").write_text(
        "mandato,presidente,nome_curto,partido_na_posse,inicio,fim\ngoverno-a,Governo A,A,AAA,2025-01-01,\n", encoding="utf-8"
    )

    # Duas votações no plenário (uma de urgência) e uma simbólica, sem votos.
    criar_parquet("""
        SELECT * FROM (VALUES
            ('V1', DATE '2025-03-10', 'Aprovado o Requerimento de urgência', 1, 2, 1, 'PLEN'),
            ('V2', DATE '2025-03-11', 'Aprovada a Proposição', 1, 1, 2, 'PLEN'),
            ('V3', DATE '2025-03-12', 'Aprovado (simbólica)', 1, 0, 0, 'PLEN'),
            ('V4', DATE '2025-03-13', 'Aprovada a Proposição', 1, 1, 0, 'PLEN'),
            ('V5', DATE '2025-03-14', 'Aprovada a Proposição', 1, 0, 0, 'PLEN'),
            ('V6', DATE '2025-03-15', 'Aprovada a Proposição', 1, 1, 1, 'PLEN')
        ) t(id, data, descricao, aprovacao, votosSim, votosNao, siglaOrgao)
    """, f"{pasta}/votacoes-2025.parquet")

    # Ana vota sempre como o governo orienta; Bia vota sempre ao contrário.
    criar_parquet("""
        SELECT * FROM (VALUES
            ('V1', 'Sim', 1, 'Ana', 'AAA', 'SP', 57),
            ('V1', 'Não', 2, 'Bia', 'BBB', 'RJ', 57),
            ('V2', 'Não', 1, 'Ana', 'AAA', 'SP', 57),
            ('V2', 'Sim', 2, 'Bia', 'BBB', 'RJ', 57),
            ('V4', 'Sim', 1, 'Ana', 'AAA', 'SP', 57),
            ('V4', 'Abstenção', 2, 'Bia', 'BBB', 'RJ', 57),
            ('V5', 'Abstenção', 1, 'Ana', 'AAA', 'SP', 57),
            ('V5', 'Obstrução', 2, 'Bia', 'BBB', 'RJ', 57),
            ('V6', 'Sim', 1, 'Ana', 'AAA', 'SP', 57),
            ('V6', 'Não', 2, 'Bia', 'BBB', 'RJ', 57)
        ) t(idVotacao, voto, deputado_id, deputado_nome, deputado_siglaPartido, deputado_siglaUf, deputado_idLegislatura)
    """, f"{pasta}/votacoesVotos-2025.parquet")

    criar_parquet("""
        SELECT * FROM (VALUES ('V1', 'Governo', 'Sim'), ('V2', 'GOV.', 'Não'), ('V2', 'PT', 'Sim'),
                              ('V4', 'Governo', 'Liberado'), ('V5', 'Governo', 'Sim'))
        t(idVotacao, siglaBancada, orientacao)
    """, f"{pasta}/votacoesOrientacoes-2025.parquet")

    criar_parquet("""
        SELECT * FROM (VALUES ('V1', 'REQ 1/2025', 'Urgência para o PL 10', 'REQ', 'u/req1'),
                              ('V1', 'PL 10/2025', 'Dispõe sobre X', 'PL', 'u/pl10'),
                              ('V2', 'PL 10/2025', 'Dispõe sobre X', 'PL', 'u/pl10'))
        t(idVotacao, proposicao_titulo, proposicao_ementa, proposicao_siglaTipo, proposicao_uri)
    """, f"{pasta}/votacoesProposicoes-2025.parquet")

    # O PL 10 é classificado pela Câmara em dois temas.
    criar_parquet("""
        SELECT * FROM (VALUES ('u/pl10', 'Saúde'), ('u/pl10', 'Finanças Públicas')) t(uriProposicao, tema)
    """, f"{pasta}/temas-2025.parquet")

    # Ana é a líder do governo desde 2025. Na V6 não houve orientação registrada.
    duckdb.sql(f"""
        COPY (SELECT {{'id': 1}} AS parlamentar, 'Líder' AS titulo,
                     {{'tipo': 'Governo na CD', 'nome': 'Governo na CD'}} AS bancada,
                     DATE '2025-01-01' AS dataInicio, NULL::DATE AS dataFim)
        TO '{pasta}/lideres.parquet' (FORMAT parquet)
    """)

    # Ana teve 3 mandatos; Bia, 1.
    criar_parquet("""
        SELECT * FROM (VALUES (1, 55), (1, 56), (1, 57), (2, 57), (2, 57)) t(id, idLegislatura)
    """, f"{pasta}/deputados_legislaturas.parquet")

    painel.main()

    saida = tmp_path / "data/parquet/painel"
    votacoes = duckdb.sql(f"SELECT idVotacao, tipo_votacao FROM '{saida}/votacoes_plenario.parquet' ORDER BY 1").fetchall()
    # A simbólica (V3) fica de fora; a V1 é classificada como urgência.
    assert votacoes == [
        ("V1", "urgência"), ("V2", "mérito"), ("V4", "mérito"), ("V5", "mérito"), ("V6", "mérito"),
    ]

    temas = duckdb.sql(f"""
        SELECT idVotacao, temas FROM '{saida}/votacoes_plenario.parquet' WHERE idVotacao = 'V2'
    """).fetchall()
    assert temas == [("V2", "Finanças Públicas · Saúde")]

    rotulos = duckdb.sql(f"""
        SELECT idVotacao, nome, alinhamento FROM '{saida}/votos_deputados.parquet'
        WHERE idVotacao IN ('V4', 'V5', 'V6') ORDER BY 1, 2
    """).fetchall()
    # Liberado não conta; abstenção não conta; obstrução contra orientação Sim = contrariou.
    assert rotulos == [
        ("V4", "Ana", "governo liberou"),
        ("V4", "Bia", "governo liberou"),
        ("V5", "Ana", "absteve-se"),
        ("V5", "Bia", "contrariou"),
        # V6: orientação inferida do voto da líder (Ana). O voto dela vira referência.
        ("V6", "Ana", "líder do governo (referência)"),
        ("V6", "Bia", "contrariou"),
    ]

    governismo = duckdb.sql(f"""
        SELECT nome, pct_com_governo, mandatos_desde_1983
        FROM '{saida}/governismo.parquet' ORDER BY nome
    """).fetchall()
    # Ana: seguiu 2 de 2 comparáveis (100%). Bia: contrariou 4 de 4 (0%).
    # A V2 usa a grafia antiga "GOV." e precisa ser reconhecida.
    # Bia aparece duas vezes na legislatura 57 da lista, mas conta 1 mandato.
    assert governismo == [("Ana", 100.0, 3), ("Bia", 0.0, 1)]
