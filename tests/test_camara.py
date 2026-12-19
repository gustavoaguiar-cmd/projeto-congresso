"""Testes do coletor da Câmara. Rodam sem internet."""

from pathlib import Path

from coleta.camara import converter_para_parquet, montar_url


def test_montar_url():
    # Confere se o endereço sai exatamente no formato que a Câmara usa.
    assert montar_url("votacoesVotos", 2025) == (
        "https://dadosabertos.camara.leg.br/arquivos/votacoesVotos/csv/votacoesVotos-2025.csv"
    )


def test_converter_para_parquet(tmp_path: Path):
    # tmp_path é uma pasta temporária que o pytest cria e apaga sozinho.
    csv = tmp_path / "exemplo.csv"
    csv.write_text('"idVotacao";"voto"\n"123-45";"Sim"\n"123-45";"Não"\n', encoding="utf-8")

    linhas, colunas = converter_para_parquet(csv, tmp_path / "exemplo.parquet")

    assert linhas == 2
    assert colunas == ["idVotacao", "voto"]


def test_proxima_pagina():
    from coleta.camara import proxima_pagina

    # Com link "next": devolve o endereço da próxima página.
    com_next = {"links": [{"rel": "self", "href": "a"}, {"rel": "next", "href": "b"}]}
    assert proxima_pagina(com_next) == "b"
    # Na última página não há "next": devolve None e o while para.
    assert proxima_pagina({"links": [{"rel": "self", "href": "a"}]}) is None


def test_ano_fechado():
    import datetime

    from coleta.camara import ano_fechado

    dezembro_2026 = datetime.date(2026, 12, 18)
    janeiro_2027 = datetime.date(2027, 1, 10)
    assert ano_fechado(2024, dezembro_2026)        # dois anos atrás: fechado
    assert ano_fechado(2025, dezembro_2026)        # ano passado, fora de janeiro: fechado
    assert not ano_fechado(2026, dezembro_2026)    # ano atual: aberto
    assert not ano_fechado(2026, janeiro_2027)     # em janeiro, o ano anterior ainda recebe correções


def test_falha_da_api_mantem_copia_anterior(tmp_path):
    import httpx

    from coleta.camara import gravar_jsonl

    bruto = tmp_path / "x.jsonl"
    bruto.write_text("velho\n")

    def falha(saida):
        saida.write("pela metade")
        raise httpx.ConnectTimeout("sem resposta")

    assert gravar_jsonl(bruto, falha) is True
    assert bruto.read_text() == "velho\n"  # a cópia anterior não foi estragada
    bruto.unlink()
    assert gravar_jsonl(bruto, falha) is False  # sem cópia anterior, a falha aparece


def test_codigo_pix_publicado_e_valido():
    from pathlib import Path

    from publicar.pix import crc16

    codigo = Path("seeds/pix.txt").read_text().strip()
    assert crc16(codigo[:-4]) == codigo[-4:]
    assert "contato@projetocongresso.com.br" in codigo
