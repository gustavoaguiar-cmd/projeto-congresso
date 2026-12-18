"""Confere se as fontes oficiais estão no ar e respondendo como esperado.

É o primeiro teste do projeto: antes de coletar milhares de votos,
verificamos se conseguimos falar com cada API e entender a resposta.

Como rodar:
    uv run python -m coleta.verificar
"""

import sys

import httpx

# Endereços das APIs. Ficam em constantes (letras maiúsculas) no topo
# para serem fáceis de achar e trocar se a fonte mudar de endereço.
URL_CAMARA = "https://dadosabertos.camara.leg.br/api/v2/deputados"
URL_SENADO = "https://legis.senado.leg.br/dadosabertos/senador/lista/atual.json"

# Tempo máximo de espera por resposta, em segundos.
# Sem isso, uma API travada deixaria o programa esperando para sempre.
TEMPO_LIMITE = 30


def verificar_camara(cliente: httpx.Client) -> int:
    """Pede a lista de deputados em exercício e devolve quantos vieram."""
    resposta = cliente.get(
        URL_CAMARA,
        params={"itens": 100, "pagina": 1},  # até 100 deputados, primeira página
        headers={"Accept": "application/json"},  # pedimos a resposta em JSON
    )
    resposta.raise_for_status()  # se o servidor respondeu com erro, para aqui
    dados = resposta.json()["dados"]  # a Câmara guarda a lista na chave "dados"
    print(f"Câmara: OK. Primeira página com {len(dados)} deputados.")
    print(f"        Exemplo: {dados[0]['nome']} ({dados[0]['siglaPartido']}-{dados[0]['siglaUf']})")
    return len(dados)


def verificar_senado(cliente: httpx.Client) -> int:
    """Pede a lista de senadores em exercício e devolve quantos vieram."""
    resposta = cliente.get(URL_SENADO, headers={"Accept": "application/json"})
    resposta.raise_for_status()
    # O Senado aninha a lista em várias camadas. Descemos uma de cada vez.
    lista = resposta.json()["ListaParlamentarEmExercicio"]["Parlamentares"]["Parlamentar"]
    primeiro = lista[0]["IdentificacaoParlamentar"]
    print(f"Senado: OK. {len(lista)} senadores em exercício.")
    print(
        f"        Exemplo: {primeiro['NomeParlamentar']} "
        f"({primeiro['SiglaPartidoParlamentar']}-{primeiro['UfParlamentar']})"
    )
    return len(lista)


def main() -> None:
    """Roda todas as verificações e informa se alguma falhou."""
    falhas = []
    # "with" abre a conexão e garante que ela seja fechada no final.
    with httpx.Client(timeout=TEMPO_LIMITE, follow_redirects=True) as cliente:
        for nome, verificar in [("Câmara", verificar_camara), ("Senado", verificar_senado)]:
            try:
                verificar(cliente)
            # Erros esperados: falha de rede/HTTP, ou resposta num formato diferente.
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as erro:
                print(f"{nome}: FALHOU. {type(erro).__name__}: {erro}")
                falhas.append(nome)

    if falhas:
        print(f"\nFontes com problema: {', '.join(falhas)}")
        sys.exit(1)  # código 1 avisa ao GitHub Actions que algo deu errado
    print("\nTodas as fontes responderam.")


# Este bloco só roda quando o arquivo é executado diretamente,
# e não quando ele é importado por outro módulo.
if __name__ == "__main__":
    main()
