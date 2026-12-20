"""Páginas de município: o nome do Portal liga ao IBGE e o dinheiro do estado não vai para a capital."""

import duckdb

import transform.municipios as tm


def test_slug():
    assert tm.slug("Santa Bárbara d'Oeste") == "santa-barbara-doeste"
    assert tm.slug("São João del-Rei") == "sao-joao-del-rei"
    assert tm.slug("Vitória") == "vitoria"


def test_liga_nomes_e_soma_por_municipio(tmp_path):
    painel = tmp_path / "painel"
    painel.mkdir()
    ibge = tmp_path / "pop.parquet"
    duckdb.sql("""
        SELECT * FROM (VALUES
            (3205309, 'Vitória - ES', 2024, 300000),
            (3201209, 'Cachoeiro de Itapemirim - ES', 2024, 200000),
            (3515004, 'Embu das Artes - SP', 2024, 250000),
            (3545803, 'Santa Bárbara d''Oeste - SP', 2024, 190000),
            (3550308, 'São Paulo - SP', 2024, 11000000)
        ) t(codigo_ibge, nome, ano, populacao)
    """).to_parquet(str(ibge))
    duckdb.sql("""
        SELECT * FROM (VALUES
            ('ES', 'VITÓRIA', 'lula-2023', 'Emenda Individual - Transferências Especiais', 1000.0),
            ('ES', 'VITORIA', 'lula-2023', 'Emenda de Bancada', 500.0),
            ('ES', 'CACHOEIRO DE ITAPEMIRIM', 'bolsonaro-2019', 'Emenda de Comissão', 300.0),
            ('SP', 'EMBU', 'lula-2023', 'Emenda de Relator', 50.0),
            ('SP', 'SANTA BARBARA D OESTE', 'lula-2023', 'Emenda Individual - Transferências com Finalidade Definida', 70.0),
            ('SP', 'CIDADE QUE NAO EXISTE', 'lula-2023', 'Emenda de Bancada', 9.0)
        ) t(uf, municipio, governo, tipo_emenda, total_pago)
    """).to_parquet(str(painel / "emendas_municipio_bruto.parquet"))
    duckdb.sql("""
        SELECT * FROM (VALUES
            ('ES', 'VITÓRIA', 'camara', 1, 'lula-2023', 600.0, 600.0),
            ('ES', 'VITORIA', 'camara', 1, 'lula-2023', 400.0, 400.0)
        ) t(uf, municipio, casa, parlamentar_id, governo, total, pix)
    """).to_parquet(str(painel / "emendas_municipio_parlamentar_bruto.parquet"))

    con = duckdb.connect()
    tm.cadastro(con, ibge)
    tm.montar(con, painel)

    m = {r[0]: r[1:] for r in duckdb.sql(f"""
        SELECT slug, uf, total, posicao_uf, municipios_uf FROM '{painel}/municipios.parquet'
    """).fetchall()}
    # Grafias diferentes do mesmo município somam juntas.
    assert m["vitoria"] == ("ES", 1500.0, 1, 2)
    # Por habitante: Vitória 1500/300 mil > Cachoeiro 300/200 mil.
    assert m["cachoeiro-de-itapemirim"][2] == 2
    # Nome antigo (seeds/municipios_nomes.csv) e apóstrofo.
    assert m["embu-das-artes"][1] == 50.0
    assert m["santa-barbara-doeste"][1] == 70.0
    # Município do IBGE sem emenda aparece com zero; nome desconhecido fica de fora.
    assert m["sao-paulo"][1] == 0.0
    assert len(m) == 5

    tipos = dict(duckdb.sql(f"""
        SELECT tipo, sum(total) FROM '{painel}/emendas_municipio.parquet' GROUP BY 1
    """).fetchall())
    assert tipos == {"pix": 1000.0, "bancada": 500.0, "comissao": 300.0, "relator": 50.0, "individual": 70.0}

    quem = duckdb.sql(f"SELECT * FROM '{painel}/emendas_municipio_parlamentar.parquet'").fetchall()
    assert quem == [(3205309, "camara", 1, "lula-2023", 1000.0, 1000.0, 0.0)]


def test_orgao_estadual_nao_conta_para_a_capital():
    """Pagamento ao governo do estado fica fora da capital; ao estado do DF, não."""
    from transform.emendas import LOCAL_DEFINIDO, SO_ESTADO

    linhas = duckdb.sql(f"""
        SELECT municipio_aplicacao FROM (VALUES
            ('ES', 'VITÓRIA', 'favorecido', 'Órgão Público do Poder Executivo Estadual ou do Distrito Federal'),
            ('ES', 'VITÓRIA', 'favorecido', 'Órgão Público do Poder Executivo Municipal'),
            ('ES', 'COLATINA', 'convênio', 'Órgão Público do Poder Executivo Estadual ou do Distrito Federal'),
            ('DF', 'BRASÍLIA', 'favorecido', 'Órgão Público do Poder Executivo Estadual ou do Distrito Federal'),
            ('ES', '(estado, sem município)', 'local da emenda', NULL)
        ) p(uf_aplicacao, municipio_aplicacao, origem_local, natureza)
        WHERE {LOCAL_DEFINIDO} AND NOT {SO_ESTADO}
    """).fetchall()
    assert [m for (m,) in linhas] == ["VITÓRIA", "COLATINA", "BRASÍLIA"]
