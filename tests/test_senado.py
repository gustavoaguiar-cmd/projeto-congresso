"""Testes do coletor do Senado. Rodam sem internet."""

from coleta.senado import achatar, meses


def test_meses_ano_bissexto():
    intervalos = meses(2024)
    assert len(intervalos) == 12
    assert intervalos[1] == ("2024-02-01", "2024-02-29")  # 2024 é bissexto
    assert intervalos[-1] == ("2024-12-01", "2024-12-31")


def test_achatar():
    # Um pedaço do formato real da API, reduzido.
    votacoes = [{
        "sequencialVotacao": 4235, "dataSessao": "2025-03-11", "identificacao": "PEC 18/2024",
        "sigla": "PEC", "ementa": "Dá nova redação...", "descricaoVotacao": "Votação nominal...",
        "resultadoVotacao": "A", "votacaoSecreta": "N", "codigoMateria": 163663,
        "votos": [
            {"codigoParlamentar": 5672, "nomeParlamentar": "Alan Rick", "siglaPartidoParlamentar": "UNIÃO",
             "siglaUFParlamentar": "AC", "siglaVotoParlamentar": "Sim"},
        ],
    }]
    orientacoes = [{"sequencialVotacao": 4235, "orientacoesLideranca": [{"partido": "PSB", "voto": "SIM"}]}]

    v, votos, ori = achatar(votacoes, orientacoes)

    assert v[0]["projeto"] == "PEC 18/2024"
    assert votos == [{"idVotacao": 4235, "senador_id": 5672, "nome": "Alan Rick",
                      "partido": "UNIÃO", "uf": "AC", "voto": "Sim"}]
    assert ori == [{"idVotacao": 4235, "bancada": "PSB", "orientacao": "SIM"}]


def test_achatar_mes_vazio():
    # Mês sem votação (recesso): nada quebra, só volta tudo vazio.
    assert achatar([], []) == ([], [], [])
