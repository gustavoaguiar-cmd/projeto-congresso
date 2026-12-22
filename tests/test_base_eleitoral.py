"""Base eleitoral: votos de cada parlamentar por município × emendas pagas no mandato."""

import duckdb
import pytest

import transform.base_eleitoral as be
import transform.fundo_eleitoral as fe


@pytest.fixture
def con(tmp_path, monkeypatch):
    tse, camara, senado, painel = (tmp_path / p for p in ("tse", "camara", "senado", "painel"))
    for pasta in (tse / "2022", camara, senado, painel):
        pasta.mkdir(parents=True)
    for modulo in (fe, be):
        monkeypatch.setattr(modulo, "TSE", tse)
        monkeypatch.setattr(modulo, "PAINEL", painel)
    monkeypatch.setattr(fe, "CAMARA", camara)
    monkeypatch.setattr(be, "SENADO", senado)
    monkeypatch.setattr(be, "IBGE", tmp_path / "populacao.parquet")
    q = duckdb.sql
    q("""SELECT * FROM (VALUES
            ('1', 'ES', 'TESTE UM', 'UM', '00012345678', 'AAA', 'APTO', 'ELEITO POR QP', NULL),
            ('2', 'ES', 'TESTE DOIS', 'DOIS', NULL, 'BBB', 'APTO', 'SUPLENTE', NULL)
         ) t(sq_candidato, uf, nome, nome_urna, cpf, partido, situacao_candidatura, resultado, reeleicao)
      """).to_parquet(str(tse / "2022" / "candidatos.parquet"))
    q("""SELECT * FROM (VALUES ('1', 'ES', '1', 'VITÓRIA', 100::BIGINT), ('1', 'ES', '2', 'SERRA', 50::BIGINT),
                              ('2', 'ES', '3', 'VILA VELHA', 40::BIGINT))
         t(sq_candidato, uf, codigo_tse, municipio, votos)""").to_parquet(str(tse / "2022" / "votos.parquet"))
    q("""SELECT * FROM (VALUES ('1', 'FUNDO ESPECIAL', 'x', 'x', 1000.0, 1::BIGINT))
         t(sq_candidato, fonte, origem, natureza, valor, lancamentos)""").to_parquet(str(tse / "2022" / "receitas.parquet"))
    q("""SELECT * FROM (VALUES
            ('S1', 'ES', 'FULANO SENADOR TESTE', 'FULANO', NULL, 'CCC', 'APTO', 'ELEITO', NULL),
            ('S2', 'ES', 'OUTRO CANDIDATO TESTE', 'OUTRO', NULL, 'DDD', 'APTO', 'NÃO ELEITO', NULL)
         ) t(sq_candidato, uf, nome, nome_urna, cpf, partido, situacao_candidatura, resultado, reeleicao)
      """).to_parquet(str(tse / "2022" / "senado_candidatos.parquet"))
    q("""SELECT * FROM (VALUES ('S1', 'ES', '1', 'VITÓRIA', 1000::BIGINT), ('S1', 'ES', '3', 'VILA VELHA', 3000::BIGINT))
         t(sq_candidato, uf, codigo_tse, municipio, votos)""").to_parquet(str(tse / "2022" / "senado_votos.parquet"))
    # 77 foi eleito; 88 era suplente e assumiu na mesma legislatura (57).
    q("""SELECT * FROM (VALUES (77, 'Um', 'ES', 57), (88, 'Dois', 'ES', 57)) t(id, nome, siglaUf, idLegislatura)
      """).to_parquet(str(camara / "deputados_legislaturas.parquet"))
    q("""SELECT * FROM (VALUES ('https://x.invalid/deputados/77', 12345678::BIGINT, 'Teste Um'),
                              ('https://x.invalid/deputados/88', NULL, 'Teste Dois'))
         t(uri, cpf, nomeCivil)""").to_parquet(str(camara / "deputados_cadastro.parquet"))
    q("""SELECT * FROM (VALUES (500, 'Fulano', 'Fulano Senador Teste', 57)) t(senador_id, nome, nome_completo, legislatura)
      """).to_parquet(str(senado / "senadores.parquet"))
    q("""SELECT * FROM (VALUES (500, 'ES', 'Lula 3')) t(senador_id, uf, governo)""").to_parquet(
        str(painel / "senado_governismo.parquet"))
    # Emendas de 77: a de janeiro de 2023 é de antes do mandato e não entra; a não municipal também não.
    q("""SELECT * FROM (VALUES
            ('camara', 77::BIGINT, DATE '2023-01-01', 'ES', 'SERRA', TRUE, 5e5),
            ('camara', 77::BIGINT, DATE '2023-03-01', 'ES', 'VITÓRIA', TRUE, 1e6),
            ('camara', 77::BIGINT, DATE '2024-06-01', 'ES', 'VILA VELHA', TRUE, 2e6),
            ('camara', 77::BIGINT, DATE '2024-07-01', 'ES', NULL, FALSE, 7e6),
            ('senado', 500::BIGINT, DATE '2025-01-01', 'ES', 'VILA VELHA', TRUE, 4e6)
         ) t(casa, parlamentar_id, mes, uf, municipio, municipal, valor)""").to_parquet(
        str(painel / "emendas_parlamentar_mes.parquet"))
    q("""SELECT * FROM (VALUES (3205309, 'Vitória', 300000, 2025), (3205002, 'Serra', 500000, 2025),
                              (3205200, 'Vila Velha', 450000, 2025))
         t(codigo_ibge, nome, populacao, ano)""").to_parquet(str(tmp_path / "populacao.parquet"))
    c = duckdb.connect()
    assert fe.carregar(c) == [2022]
    be.mandatos(c)
    be.votos_e_emendas(c)
    be.medidas(c)
    return c


def test_liga_deputados_suplente_e_senador(con):
    assert con.sql("""SELECT casa, parlamentar_id, ano_eleicao, inicio::VARCHAR, fim::VARCHAR
                      FROM eleito ORDER BY 1, 2""").fetchall() == [
        ("camara", 77, 2022, "2023-02-01", "2027-02-01"),
        ("camara", 88, 2022, "2023-02-01", "2027-02-01"),
        ("senado", 500, 2022, "2023-02-01", "2031-02-01"),
    ]


def test_medidas_do_deputado(con):
    d = con.sql("""SELECT votos, emendas, municipios_com_voto, municipios_com_emenda, municipios_base,
                          fracao_votos_onde_mandou, fracao_populacao_onde_mandou, fracao_emendas_base,
                          fracao_populacao_base
                   FROM medidas WHERE casa = 'camara' AND parlamentar_id = 77""").fetchall()[0]
    # Votos: Vitória 100 e Serra 50. Emendas no mandato: Vitória 1 mi e Vila Velha 2 mi.
    assert d[:5] == (150, 3e6, 2, 2, 1)
    assert d[5] == pytest.approx(100 / 150)
    assert d[6] == pytest.approx(750 / 1250)
    assert d[7] == pytest.approx(1 / 3)  # metade dos votos veio só de Vitória
    assert d[8] == pytest.approx(300 / 1250)


def test_suplente_sem_emenda_e_senador(con):
    sup = con.sql("SELECT votos, emendas, municipios_base FROM medidas WHERE parlamentar_id = 88").fetchall()[0]
    assert sup == (40, 0.0, 1)
    sen = con.sql("""SELECT votos, emendas, fracao_votos_onde_mandou, fracao_emendas_base
                     FROM medidas WHERE casa = 'senado'""").fetchall()[0]
    assert sen[:2] == (4000, 4e6)
    assert sen[2] == pytest.approx(3000 / 4000)
    assert sen[3] == pytest.approx(1.0)
