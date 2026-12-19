"""Peças usadas por todos os coletores: tempo limite, novas tentativas e cache."""

import datetime

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

# Tempo para abrir a conexão (connect) separado do tempo para receber os dados.
TEMPO = httpx.Timeout(120, connect=20)

# Até 5 tentativas, esperando 5s, 10s, 20s, 40s entre elas.
REPETIR = retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=5, max=120), reraise=True)


def ano_fechado(ano: int, hoje: datetime.date | None = None) -> bool:
    """Um ano está "fechado" quando já passou e não estamos em janeiro do ano seguinte.

    Dados de anos fechados não mudam mais (salvo correções raras), então
    não precisamos baixá-los de novo a cada execução.
    """
    hoje = hoje or datetime.date.today()
    if ano < hoje.year - 1:
        return True
    return ano == hoje.year - 1 and hoje.month > 1


@REPETIR
def pedir_json(cliente: httpx.Client, url: str, params: dict | None = None):
    """Faz um GET na API e devolve a resposta já convertida de JSON."""
    resposta = cliente.get(url, params=params, headers={"Accept": "application/json"})
    resposta.raise_for_status()
    return resposta.json()
