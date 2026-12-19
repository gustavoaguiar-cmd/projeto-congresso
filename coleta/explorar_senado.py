"""Exploração da API do Senado: testa endereços candidatos e mostra a estrutura.

Antes de escrever o coletor, descobrimos como o Senado organiza a resposta:
quais chaves existem, onde fica a lista de votos e como se chama cada campo.

Como rodar:
    uv run python -m coleta.explorar_senado
"""

import json

import httpx

BASE = "https://legis.senado.leg.br/dadosabertos"

# Endereços candidatos, todos para um período curto (março de 2025).
CANDIDATOS = {
    "votacoes por faixa (antigo)": f"{BASE}/plenario/lista/votacao/20250301/20250331.json",
    "votacoes (API nova)": f"{BASE}/votacao?dataInicio=2025-03-01&dataFim=2025-03-31",
    "orientacao de bancada": f"{BASE}/plenario/votacao/orientacaoBancada/20250301/20250331.json",
    "senadores da legislatura 57": f"{BASE}/senador/lista/legislatura/57.json",
}


def estrutura(dado, nivel: int = 0, max_nivel: int = 6) -> None:
    """Imprime as chaves do JSON em árvore, com o tipo e um exemplo de valor."""
    recuo = "  " * nivel
    if nivel > max_nivel:
        return
    if isinstance(dado, dict):
        for chave, valor in dado.items():
            tipo = type(valor).__name__
            exemplo = "" if isinstance(valor, (dict, list)) else f" = {str(valor)[:60]!r}"
            print(f"{recuo}{chave} ({tipo}){exemplo}")
            estrutura(valor, nivel + 1, max_nivel)
    elif isinstance(dado, list) and dado:
        print(f"{recuo}[{len(dado)} itens; estrutura do primeiro:]")
        estrutura(dado[0], nivel + 1, max_nivel)


def main() -> None:
    with httpx.Client(timeout=60, follow_redirects=True) as cliente:
        for nome, url in CANDIDATOS.items():
            print(f"\n=== {nome} ===\n{url}")
            try:
                resposta = cliente.get(url, headers={"Accept": "application/json"})
                print(f"status {resposta.status_code}, {len(resposta.content):,} bytes")
                estrutura(resposta.json())
            except (httpx.HTTPError, json.JSONDecodeError) as erro:
                print(f"falhou: {type(erro).__name__}: {erro}")


if __name__ == "__main__":
    main()
