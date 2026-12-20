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


def test_entidade_de_outro_estado_nao_conta_na_cidade_dela(tmp_path, monkeypatch):
    """Fundação ou associação com sede em outro estado que não o do parlamentar não é destino final."""
    monkeypatch.setattr(te, "EMENDAS", tmp_path)
    duckdb.sql("SELECT 'X' AS \"Código da Emenda\", 'X' AS \"Localidade do gasto\", '0' AS \"Valor Convênio\""
               ).to_parquet(str(tmp_path / "convenios.parquet"))
    duckdb.sql("""
        SELECT * FROM (VALUES
            ('E1', 'MATO GROSSO DO SUL (UF)', NULL),
            ('E2', 'Nacional', NULL),
            ('E3', 'Nacional', NULL),
            ('E4', 'DISTRITO FEDERAL (UF)', '53.0'),
            ('E5', 'MÚLTIPLO', NULL)
        ) t("Código da Emenda", "Localidade de aplicação do recurso", "Código UF IBGE")
    """).to_parquet(str(tmp_path / "emendas.parquet"))
    con = duckdb.connect()
    con.sql("""
        CREATE TABLE pagamentos AS SELECT * FROM (VALUES
            ('E1', 'RJ', 'RIO DE JANEIRO', 'ASSOCIACAO TESTE', 'Associação Privada', 10.0),
            ('E2', 'ES', 'VITORIA', 'FUNDACAO DE APOIO TESTE', 'Fundação Privada', 20.0),
            ('E3', 'ES', 'VITORIA', 'ASSOCIACAO TESTE ES', 'Associação Privada', 30.0),
            ('E4', 'GO', 'AGUAS LINDAS DE GOIAS', 'FUNDO MUNICIPAL DE SAUDE TESTE',
             'Fundo Público da Administração Direta Municipal', 40.0),
            ('E5', 'RJ', 'RIO DE JANEIRO', 'FUNDACAO TESTE RJ', 'Fundação Privada', 50.0)
        ) t(codigo_emenda, uf_destino, municipio_destino, favorecido, natureza, valor)
    """)
    # Autores: E2 e E5 de parlamentares do AP; E3 de parlamentar do ES.
    con.sql("""
        CREATE TABLE uf_autor_emenda AS SELECT * FROM (VALUES
            ('E1', 'MS'), ('E2', 'AP'), ('E3', 'ES'), ('E4', 'DF'), ('E5', 'AP')
        ) t(codigo_emenda, uf)
    """)
    te.localizar_pagamentos(con)
    linhas = sorted(con.sql(
        "SELECT codigo_emenda, uf_aplicacao, municipio_aplicacao, valor, origem_local FROM pagamentos_local"
    ).fetchall())
    assert linhas == [
        # Emenda para o MS (sem código de UF), paga a entidade no RJ: conta no MS.
        ("E1", "MS", "(estado, sem município)", 10.0, "local da emenda"),
        # Emenda nacional de parlamentar do AP paga a fundação em Vitória: sem local definido.
        ("E2", None, "(nacional, sem local definido)", 20.0, "local da emenda"),
        # Emenda nacional de parlamentar do ES a entidade de Vitória: fica em Vitória.
        ("E3", "ES", "VITORIA", 30.0, "favorecido"),
        # Fundo municipal do Entorno do DF: o dinheiro é aplicado onde ele está.
        ("E4", "GO", "AGUAS LINDAS DE GOIAS", 40.0, "favorecido"),
        # Vários locais, entidade de outro estado: sem local definido.
        ("E5", None, "(nacional, sem local definido)", 50.0, "local da emenda"),
    ]
