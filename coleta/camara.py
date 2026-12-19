"""Coletor da Câmara dos Deputados.

Dois tipos de coleta:

1. votacoes: arquivos anuais prontos (votações, votos, orientações e a
   ligação votação-proposição). Um download por tema e por ano.
2. deputados: quem exerceu mandato em cada legislatura, pela API, página
   por página. Serve para contar quantos mandatos cada deputado já teve.

Como rodar:
    uv run python -m coleta.camara votacoes --anos 2025 2026
    uv run python -m coleta.camara deputados --desde 47
"""

import argparse
import datetime
import json
import sys
import time
from pathlib import Path

import duckdb
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

URL_ARQUIVO = "https://dadosabertos.camara.leg.br/arquivos/{tema}/csv/{tema}-{ano}.csv"
URL_API = "https://dadosabertos.camara.leg.br/api/v2"

# votacoesProposicoes liga cada votação ao projeto (PL, PEC, MPV, REQ...) votado.
TEMAS = ["votacoes", "votacoesVotos", "votacoesOrientacoes", "votacoesProposicoes"]

PASTA_CSV = Path("data/raw/camara")
PASTA_PARQUET = Path("data/parquet/camara")

# Tempo para abrir a conexão (connect) separado do tempo para receber os dados.
# Um servidor fora do ar falha rápido; um arquivo grande ainda tem tempo de chegar.
TEMPO = httpx.Timeout(120, connect=20)

# Tempo máximo para um download inteiro. O timeout do httpx vale por pedaço:
# um servidor que manda bytes a conta-gotas nunca estoura esse limite e
# poderia travar a coleta por uma hora. Este limite vale para o arquivo todo.
LIMITE_DOWNLOAD = 10 * 60  # 10 minutos

# Até 5 tentativas, esperando 5s, 10s, 20s, 40s entre elas.
REPETIR = retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=5, max=120), reraise=True)


def montar_url(tema: str, ano: int) -> str:
    """Devolve o endereço do arquivo de um tema num ano."""
    return URL_ARQUIVO.format(tema=tema, ano=ano)


@REPETIR
def baixar(cliente: httpx.Client, url: str, destino: Path) -> None:
    """Baixa um arquivo em pedaços, sem carregar tudo na memória de uma vez."""
    inicio = time.monotonic()  # relógio que só anda para frente
    with cliente.stream("GET", url) as resposta:
        resposta.raise_for_status()
        with destino.open("wb") as arquivo:
            for pedaco in resposta.iter_bytes():
                arquivo.write(pedaco)
                if time.monotonic() - inicio > LIMITE_DOWNLOAD:
                    # Lança um erro de timeout: o @REPETIR tenta de novo.
                    raise httpx.ReadTimeout(f"download passou de {LIMITE_DOWNLOAD}s")


def converter_para_parquet(csv: Path, parquet: Path) -> tuple[int, list[str]]:
    """Lê o CSV com o DuckDB, grava em Parquet e devolve linhas e colunas."""
    leitura = f"read_csv('{csv}', delim=';', header=true)"
    duckdb.sql(f"COPY (SELECT * FROM {leitura}) TO '{parquet}' (FORMAT parquet)")
    linhas = duckdb.sql(f"SELECT count(*) FROM '{parquet}'").fetchall()[0][0]
    colunas = [c[0] for c in duckdb.sql(f"DESCRIBE SELECT * FROM '{parquet}'").fetchall()]
    return linhas, colunas


def data_mais_recente(parquet: Path) -> str:
    """Data da última votação do arquivo: mostra o atraso da fonte."""
    return str(duckdb.sql(f"SELECT max(data) FROM '{parquet}'").fetchall()[0][0])


def ano_fechado(ano: int, hoje: datetime.date | None = None) -> bool:
    """Um ano está "fechado" quando já passou e não estamos em janeiro do ano seguinte.

    Arquivos de anos fechados não mudam mais (salvo correções raras), então
    não precisamos baixá-los de novo a cada execução.
    """
    hoje = hoje or datetime.date.today()
    if ano < hoje.year - 1:
        return True
    return ano == hoje.year - 1 and hoje.month > 1


def coletar_votacoes(anos: list[int], forcar: bool = False) -> list[str]:
    """Baixa e converte os temas de cada ano. Devolve a lista do que falhou."""
    PASTA_CSV.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    falhas = []

    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
        for ano in anos:
            for tema in TEMAS:
                nome = f"{tema}-{ano}"
                csv = PASTA_CSV / f"{nome}.csv"
                parquet = PASTA_PARQUET / f"{nome}.parquet"
                # Ano fechado e já baixado antes (veio do cache): reaproveita.
                if csv.exists() and ano_fechado(ano) and not forcar:
                    print(f"{nome}: já baixado (ano fechado), reaproveitando")
                else:
                    # Um arquivo com problema não derruba os outros: anotamos e seguimos.
                    try:
                        baixar(cliente, montar_url(tema, ano), csv)
                    except httpx.HTTPError as erro:
                        print(f"{nome}: FALHOU. {type(erro).__name__}: {erro}")
                        falhas.append(nome)
                        continue
                try:
                    linhas, colunas = converter_para_parquet(csv, parquet)
                except duckdb.Error as erro:
                    print(f"{nome}: FALHOU. {type(erro).__name__}: {erro}")
                    falhas.append(nome)
                    continue  # pula para o próximo arquivo

                print(f"{nome}: {linhas:,} linhas".replace(",", "."))
                print(f"    colunas: {', '.join(colunas)}")
                if tema == "votacoes":
                    print(f"    votação mais recente: {data_mais_recente(parquet)}")
    return falhas


@REPETIR
def pedir_json(cliente: httpx.Client, url: str, params: dict | None = None) -> dict:
    """Faz um GET na API e devolve a resposta já convertida de JSON."""
    resposta = cliente.get(url, params=params, headers={"Accept": "application/json"})
    resposta.raise_for_status()
    return resposta.json()


def proxima_pagina(resposta: dict) -> str | None:
    """A API indica a próxima página num link com rel='next'. Sem ele, acabou."""
    for link in resposta.get("links", []):
        if link["rel"] == "next":
            return link["href"]
    return None


def coletar_deputados(desde: int, ate: int) -> list[str]:
    """Lista quem exerceu mandato em cada legislatura, seguindo a paginação."""
    PASTA_CSV.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    bruto = PASTA_CSV / "deputados_legislaturas.jsonl"
    total = 0

    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente, bruto.open("w") as saida:
        for legislatura in range(desde, ate + 1):
            url = f"{URL_API}/deputados"
            params = {"idLegislatura": legislatura, "itens": 100, "ordem": "ASC", "ordenarPor": "nome"}
            quantos = 0
            while url:  # repete enquanto houver próxima página
                resposta = pedir_json(cliente, url, params)
                for deputado in resposta["dados"]:
                    saida.write(json.dumps(deputado, ensure_ascii=False) + "\n")
                    quantos += 1
                url = proxima_pagina(resposta)
                params = None  # o link "next" já traz os parâmetros no endereço
            print(f"legislatura {legislatura}: {quantos} deputados")
            total += quantos

    parquet = PASTA_PARQUET / "deputados_legislaturas.parquet"
    duckdb.sql(f"COPY (SELECT * FROM read_json('{bruto}')) TO '{parquet}' (FORMAT parquet)")
    print(f"deputados_legislaturas: {total} linhas")
    return []


def coletar_lideres(legislaturas: list[int]) -> list[str]:
    """Líderes e vice-líderes de cada bancada (inclusive Governo) por legislatura."""
    PASTA_CSV.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    bruto = PASTA_CSV / "lideres.jsonl"
    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente, bruto.open("w") as saida:
        for legislatura in legislaturas:
            url = f"{URL_API}/legislaturas/{legislatura}/lideres"
            params = {"itens": 100}
            quantos = 0
            while url:
                resposta = pedir_json(cliente, url, params)
                for lider in resposta["dados"]:
                    lider["idLegislatura"] = legislatura  # anotamos de qual legislatura veio
                    saida.write(json.dumps(lider, ensure_ascii=False) + "\n")
                    quantos += 1
                url = proxima_pagina(resposta)
                params = None
            print(f"líderes legislatura {legislatura}: {quantos} registros")
    parquet = PASTA_PARQUET / "lideres.parquet"
    duckdb.sql(f"COPY (SELECT * FROM read_json('{bruto}')) TO '{parquet}' (FORMAT parquet)")
    return []


def main() -> None:
    parser = argparse.ArgumentParser(description="Coleta dados da Câmara.")
    # Subcomandos: cada tipo de coleta tem os seus próprios argumentos.
    sub = parser.add_subparsers(dest="comando", required=True)

    p_vot = sub.add_parser("votacoes", help="arquivos anuais de votações")
    p_vot.add_argument("--anos", type=int, nargs="+", required=True)
    p_vot.add_argument("--forcar", action="store_true", help="baixa de novo mesmo os anos fechados")

    p_dep = sub.add_parser("deputados", help="deputados por legislatura (API)")
    p_dep.add_argument("--desde", type=int, default=47, help="1ª legislatura (47 = 1983)")
    p_dep.add_argument("--ate", type=int, default=57, help="última legislatura (57 = 2023-2027)")

    p_lid = sub.add_parser("lideres", help="líderes de bancada por legislatura (API)")
    p_lid.add_argument("--legislaturas", type=int, nargs="+", default=[56, 57])

    args = parser.parse_args()
    if args.comando == "votacoes":
        falhas = coletar_votacoes(args.anos, args.forcar)
    elif args.comando == "deputados":
        falhas = coletar_deputados(args.desde, args.ate)
    else:
        falhas = coletar_lideres(args.legislaturas)

    if falhas:
        print(f"\nArquivos com falha: {', '.join(falhas)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
