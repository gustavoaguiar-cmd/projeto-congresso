"""O pagamento à Caixa em Brasília vai para o município do convênio (ou da emenda)."""

import duckdb

import transform.emendas as te


def test_intermediario_vai_para_o_local_do_convenio(tmp_path, monkeypatch):
    monkeypatch.setattr(te, "EMENDAS", tmp_path)
    duckdb.sql("""
        SELECT * FROM (VALUES
            ('E1', 'CAMPINAS - SP', '300000,00'),
            ('E1', 'SOROCABA - SP', '100000,00'),
            ('E1', 'SÃO PAULO (UF)', '999,00')
        ) t("Código da Emenda", "Localidade do gasto", "Valor Convênio")
    """).to_parquet(str(tmp_path / "convenios.parquet"))
    duckdb.sql("""
        SELECT * FROM (VALUES
            ('E1', 'SÃO PAULO (UF)', '35'),
            ('E2', 'RECIFE - PE', '26'),
            ('E3', 'PERNAMBUCO (UF)', '26'),
            ('E5', 'VITÓRIA - ES', '32'),
            ('E6', 'Nacional', NULL),
            ('E7', 'ESPÍRITO SANTO (UF)', '32'),
            ('E8', 'ESPÍRITO SANTO (UF)', '32')
        ) t("Código da Emenda", "Localidade de aplicação do recurso", "Código UF IBGE")
    """).to_parquet(str(tmp_path / "emendas.parquet"))
    con = duckdb.connect()
    con.sql("""
        CREATE TABLE pagamentos_base AS SELECT * FROM (VALUES
            ('E1', 'DF', 'BRASÍLIA', 'CAIXA ECONOMICA FEDERAL', 400.0),
            ('E2', 'DF', 'BRASÍLIA', 'EMPRESA TESTE LTDA', 50.0),
            ('E3', 'DF', 'BRASÍLIA', 'BANCO DO BRASIL SA', 10.0),
            ('E4', 'PE', 'CARUARU', 'MUNICIPIO DE CARUARU', 70.0),
            ('E5', 'MG', 'FORMIGA', 'FABRICA TESTE LTDA', 30.0),
            ('E6', 'MS', 'CORUMBA', 'FORNECEDOR TESTE LTDA', 20.0),
            ('E7', 'PI', 'TERESINA', 'FUNDACAO TESTE', 15.0),
            ('E8', 'ES', 'COLATINA', 'ASSOCIACAO TESTE', 5.0)
        ) t(codigo_emenda, uf_destino, municipio_destino, favorecido, valor)
    """)
    # Natureza jurídica: as empresas são fornecedoras; o município é entidade do lugar.
    con.sql("""
        CREATE TABLE pagamentos AS
        SELECT * EXCLUDE (valor), valor::DOUBLE AS valor,
               CASE WHEN favorecido LIKE '%LTDA' THEN 'Sociedade Empresária Limitada'
                       WHEN favorecido LIKE 'FUNDACAO%' THEN 'Fundação Privada'
                    WHEN favorecido LIKE 'ASSOCIACAO%' THEN 'Associação Privada'
                    ELSE 'Município' END AS natureza
        FROM pagamentos_base
    """)
    te.localizar_pagamentos(con)
    linhas = sorted(con.sql(
        "SELECT codigo_emenda, uf_aplicacao, municipio_aplicacao, round(valor, 2), origem_local FROM pagamentos_local"
    ).fetchall())
    assert linhas == [
        ("E1", "SP", "CAMPINAS", 300.0, "convênio"),
        ("E1", "SP", "SOROCABA", 100.0, "convênio"),
        ("E2", "PE", "RECIFE", 50.0, "local da emenda"),
        ("E3", "PE", "(estado, sem município)", 10.0, "local da emenda"),
        ("E4", "PE", "CARUARU", 70.0, "favorecido"),
        # Fábrica em MG que vendeu para uma emenda de Vitória: o dinheiro conta em Vitória.
        ("E5", "ES", "VITÓRIA", 30.0, "local da emenda"),
        # Emenda nacional executada por órgão federal: não vai para a cidade do fornecedor.
        ("E6", None, "(nacional, sem local definido)", 20.0, "local da emenda"),
        # Fundação de outro estado executando emenda do ES: conta no ES.
        ("E7", "ES", "(estado, sem município)", 15.0, "local da emenda"),
        # Entidade do próprio estado da emenda: fica na cidade dela.
        ("E8", "ES", "COLATINA", 5.0, "favorecido"),
    ]
