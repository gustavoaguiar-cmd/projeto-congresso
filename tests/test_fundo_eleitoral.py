"""Fundo eleitoral: leitura dos arquivos do TSE e ligação de quem era deputado."""

import zipfile

import duckdb

import coleta.tse as ct
import transform.fundo_eleitoral as fe


def test_para_utf8_le_latin1_e_utf8_e_filtra(tmp_path):
    texto = '"DS_CARGO";"NM"\n"Deputado Federal";"JOSÉ"\n"Senador";"JOÃO"\n'
    for codificacao in ("latin-1", "utf-8"):
        caminho = tmp_path / f"{codificacao}.zip"
        with zipfile.ZipFile(caminho, "w") as z:
            z.writestr("a.csv", texto.encode(codificacao))
        destino = tmp_path / f"{codificacao}.csv"
        assert ct.para_utf8(caminho, "a.csv", destino, ("Deputado Federal",)) == 1
        assert destino.read_text(encoding="utf-8") == '"DS_CARGO";"NM"\n"Deputado Federal";"JOSÉ"\n'


def test_soma_fundo_e_liga_deputado_pelo_cpf(tmp_path, monkeypatch):
    tse, camara, painel = tmp_path / "tse", tmp_path / "camara", tmp_path / "painel"
    for pasta in (tse / "2022", camara, painel):
        pasta.mkdir(parents=True)
    monkeypatch.setattr(fe, "TSE", tse)
    monkeypatch.setattr(fe, "CAMARA", camara)
    monkeypatch.setattr(fe, "PAINEL", painel)
    q = duckdb.sql
    q("""SELECT * FROM (VALUES
            ('1', 'ES', 'TESTE UM', 'UM', '00012345678', 'AAA', 'APTO', 'ELEITO POR QP', NULL),
            ('2', 'ES', 'TESTE DOIS', 'DOIS', '99999999999', 'BBB', 'APTO', 'NÃO ELEITO', NULL)
         ) t(sq_candidato, uf, nome, nome_urna, cpf, partido, situacao_candidatura, resultado, reeleicao)
      """).to_parquet(str(tse / "2022" / "candidatos.parquet"))
    q("""SELECT * FROM (VALUES ('1', 'ES', '1', 'VITÓRIA', 100::BIGINT), ('1', 'ES', '2', 'SERRA', 50::BIGINT),
                              ('2', 'ES', '1', 'VITÓRIA', 30::BIGINT))
         t(sq_candidato, uf, codigo_tse, municipio, votos)""").to_parquet(str(tse / "2022" / "votos.parquet"))
    q("""SELECT * FROM (VALUES
            ('1', 'FUNDO ESPECIAL', 'Recursos de partido político', 'FINANCEIRO', 1000.0, 1::BIGINT),
            ('1', 'OUTROS RECURSOS', 'Recursos de pessoas físicas', 'FINANCEIRO', 500.0, 3::BIGINT),
            ('2', 'FUNDO PARTIDARIO', 'Recursos de partido político', 'FINANCEIRO', 200.0, 1::BIGINT)
         ) t(sq_candidato, fonte, origem, natureza, valor, lancamentos)
      """).to_parquet(str(tse / "2022" / "receitas.parquet"))
    # 77 se liga pelo CPF; 88 (sem CPF publicado) pelo nome civil no mesmo estado; 99 é de outro estado.
    q("""SELECT * FROM (VALUES (77, 'Um', 'ES', 56), (88, 'Dois', 'ES', 56), (99, 'Dois', 'RJ', 56))
         t(id, nome, siglaUf, idLegislatura)""").to_parquet(str(camara / "deputados_legislaturas.parquet"))
    q("""SELECT * FROM (VALUES ('https://x.invalid/deputados/77', 12345678::BIGINT, 'Outro Nome'),
                              ('https://x.invalid/deputados/88', NULL, 'Teste Dois'),
                              ('https://x.invalid/deputados/99', NULL, 'Teste Dois'))
         t(uri, cpf, nomeCivil)""").to_parquet(str(camara / "deputados_cadastro.parquet"))
    # Emendas de 77: só entra o que foi pago entre fevereiro de 2019 e setembro de 2022.
    q("""SELECT * FROM (VALUES
            ('camara', 77::BIGINT, DATE '2019-01-01', 'ES', 'VITÓRIA', TRUE, 5e6),
            ('camara', 77::BIGINT, DATE '2020-05-01', 'ES', 'VITÓRIA', TRUE, 1.5e6),
            ('camara', 77::BIGINT, DATE '2022-09-01', 'ES', 'SERRA', TRUE, 0.5e6),
            ('camara', 77::BIGINT, DATE '2022-11-01', 'ES', 'SERRA', TRUE, 9e6)
         ) t(casa, parlamentar_id, mes, uf, municipio, municipal, valor)""").to_parquet(
        str(painel / "emendas_parlamentar_mes.parquet"))
    con = duckdb.connect()
    assert fe.carregar(con) == [2022]
    linhas = con.sql("""
        SELECT sq_candidato, votos, fefc, fundo_partidario, receita, eleito, deputado_id, emendas_mandato
        FROM cand ORDER BY 1
    """).fetchall()
    assert linhas == [
        ("1", 150, 1000.0, 0.0, 1500.0, True, 77, 2e6),
        ("2", 30, 0.0, 200.0, 200.0, False, 88, 0.0),
    ]
