"""Testes da ligação entre autor de emenda e parlamentar."""

from transform.emendas import normalizar, palavras


def test_normalizar_tira_acentos_titulos_e_observacoes():
    assert normalizar("João Carlos Bacelar") == "JOAO CARLOS BACELAR"
    assert normalizar("RODRIGO DA ZAELI (EX-PARLAMENTAR ABILIO BRUNINI)") == "RODRIGO DA ZAELI"
    assert normalizar(None) == ""


def test_palavras_ignora_ligacoes():
    # "da", "de", "dos"... não ajudam a identificar a pessoa.
    assert palavras("MARIA DO ROSARIO") == {"MARIA", "ROSARIO"}


def test_nome_curto_dentro_do_nome_civil():
    # A segunda tentativa da ligação: todas as palavras do autor no nome civil.
    autor = palavras(normalizar("Joao Bacelar"))
    civil = palavras(normalizar("João Carlos Bacelar Batista"))
    assert autor <= civil


def test_titulos_saem_mas_podem_ficar():
    assert normalizar("Dr. Luiz Antonio Teixeira Jr.") == "LUIZ ANTONIO TEIXEIRA JUNIOR"
    assert normalizar("DEP. ROSEANA SARNEY") == "ROSEANA SARNEY"
    # 'PADRE JOAO' sem o título viraria só 'JOAO', que serve para dezenas de pessoas.
    assert normalizar("Padre João", com_titulos=True) == "PADRE JOAO"
