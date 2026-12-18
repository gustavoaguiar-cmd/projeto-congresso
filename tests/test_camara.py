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
