"""Testa o painel do Senado com dados inventados."""

import duckdb

from transform import painel_senado


def test_painel_senado(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pasta = tmp_path / "data/parquet/senado"
    pasta.mkdir(parents=True)
    (tmp_path / "seeds").mkdir()
    (tmp_path / "seeds/governos.csv").write_text(
        "mandato,presidente,nome_curto,partido_na_posse,inicio,fim\ngoverno-a,Governo A,A,AAA,2023-01-01,\n", encoding="utf-8"
    )

    def gravar(sql: str, nome: str) -> None:
        duckdb.sql(f"COPY ({sql}) TO '{pasta}/{nome}-2025.parquet' (FORMAT parquet)")

    # S1 aberta com orientação SIM; S2 secreta; S3 aberta com governo LIVRE.
    gravar("""SELECT * FROM (VALUES
        (1, '2025-03-11', 'PL 1/2025', 'PL', 'Ementa 1', 'Votação nominal', 'A', 'N', 10),
        (2, '2025-03-12', 'OFS 2/2025', 'OFS', 'Autoridade', 'Votação secreta', 'A', 'S', 11),
        (3, '2025-03-13', 'PL 3/2025', 'PL', 'Ementa 3', 'Votação nominal', 'A', 'N', 12)
    ) t(idVotacao, data, projeto, tipo_projeto, ementa, descricao, resultado, secreta, codigoMateria)""",
           "votacoes")
    gravar("""SELECT * FROM (VALUES
        (1, 100, 'Rui', 'AAA', 'SP', 'Sim'),
        (1, 200, 'Lia', 'BBB', 'RJ', 'Não'),
        (1, 300, 'Edu', 'CCC', 'MG', 'LS'),
        (2, 100, 'Rui', 'AAA', 'SP', 'Votou'),
        (3, 100, 'Rui', 'AAA', 'SP', 'Sim')
    ) t(idVotacao, senador_id, nome, partido, uf, voto)""", "votos")
    gravar("""SELECT * FROM (VALUES (1, 'Governo', 'SIM'), (3, 'Governo', 'LIVRE'), (1, 'PT', 'SIM'))
              t(idVotacao, bancada, orientacao)""", "orientacoes")

    painel_senado.main()

    rotulos = duckdb.sql("""
        SELECT idVotacao, nome, alinhamento, governo
        FROM 'data/parquet/painel/senado_votos.parquet' ORDER BY 1, 2
    """).fetchall()
    assert rotulos == [
        (1, "Edu", "ausente ou licenciado", "governo-a"),
        (1, "Lia", "contrariou", "governo-a"),
        (1, "Rui", "seguiu", "governo-a"),   # "Sim" bate com "SIM" (maiúsculas ignoradas)
        (2, "Rui", "voto secreto", "governo-a"),
        (3, "Rui", "governo liberou", "governo-a"),
    ]
