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
import json
import sys
import time
from pathlib import Path

import duckdb
import httpx

from coleta.comum import REPETIR, TEMPO, ano_fechado, pedir_json

URL_ARQUIVO = "https://dadosabertos.camara.leg.br/arquivos/{tema}/csv/{tema}-{ano}.csv"
URL_API = "https://dadosabertos.camara.leg.br/api/v2"

# votacoesProposicoes liga cada votação ao projeto (PL, PEC, MPV, REQ...) votado.
TEMAS = ["votacoes", "votacoesVotos", "votacoesOrientacoes", "votacoesProposicoes"]

PASTA_CSV = Path("data/raw/camara")
PASTA_PARQUET = Path("data/parquet/camara")

# Tempo máximo para um download inteiro. O timeout do httpx vale por pedaço:
# um servidor que manda bytes a conta-gotas nunca estoura esse limite e
# poderia travar a coleta por uma hora. Este limite vale para o arquivo todo.
LIMITE_DOWNLOAD = 5 * 60  # 5 minutos

def montar_url(tema: str, ano: int) -> str:
    """Devolve o endereço do arquivo de um tema num ano."""
    return URL_ARQUIVO.format(tema=tema, ano=ano)


@REPETIR
def baixar(cliente: httpx.Client, url: str, destino: Path) -> None:
    """Baixa um arquivo em pedaços, sem carregar tudo na memória de uma vez."""
    inicio = time.monotonic()  # relógio que só anda para frente
    # Baixa para um arquivo temporário e só troca no fim: se o download falhar
    # no meio, a cópia anterior (do cache) continua inteira.
    temporario = destino.with_suffix(destino.suffix + ".parcial")
    with cliente.stream("GET", url) as resposta:
        resposta.raise_for_status()
        with temporario.open("wb") as arquivo:
            for pedaco in resposta.iter_bytes():
                arquivo.write(pedaco)
                if time.monotonic() - inicio > LIMITE_DOWNLOAD:
                    # Lança um erro de timeout: o @REPETIR tenta de novo.
                    raise httpx.ReadTimeout(f"download passou de {LIMITE_DOWNLOAD}s")
    temporario.replace(destino)  # troca atômica: o arquivo antigo só sai quando o novo está completo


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
                        if csv.exists():
                            # A Câmara não respondeu, mas temos a cópia da última execução.
                            print(f"{nome}: download falhou ({type(erro).__name__}); usando a cópia anterior")
                        else:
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


def paginas(cliente: httpx.Client, url: str, params: dict | None):
    """Percorre todas as páginas de uma lista da API, devolvendo item por item."""
    while url:
        resposta = pedir_json(cliente, url, params)
        yield from resposta["dados"]
        url, params = proxima_pagina(resposta), None  # o link "next" já traz os parâmetros


def contar(parquet: Path) -> int:
    return duckdb.sql(f"SELECT count(*) FROM '{parquet}'").fetchall()[0][0]


def gravar_jsonl(bruto: Path, escrever) -> bool:
    """Grava a resposta da API num arquivo novo e só troca o antigo se tudo deu certo.

    `escrever(saida)` faz os pedidos e escreve as linhas. Se a API falhar no meio
    (a da Câmara às vezes não responde), a cópia do dia anterior continua valendo.
    Devolve False só se falhou e não havia cópia anterior.
    """
    parcial = bruto.with_suffix(".parcial")
    try:
        with parcial.open("w") as saida:
            escrever(saida)
    except httpx.HTTPError as erro:
        parcial.unlink(missing_ok=True)
        if not bruto.exists():
            print(f"{bruto.name}: FALHOU e não há cópia anterior. {erro!r}")
            return False
        print(f"{bruto.name}: a API falhou ({erro!r}); usando a cópia anterior")
        return True
    parcial.replace(bruto)
    return True


def proxima_pagina(resposta: dict) -> str | None:
    """A API indica a próxima página num link com rel='next'. Sem ele, acabou."""
    for link in resposta.get("links", []):
        if link["rel"] == "next":
            return link["href"]
    return None


# Legislatura em curso. As anteriores não mudam mais: baixamos uma vez e guardamos.
LEGISLATURA_ATUAL = 57


def coletar_deputados(desde: int, ate: int) -> list[str]:
    """Lista quem exerceu mandato em cada legislatura, seguindo a paginação.

    Cada legislatura fica num arquivo próprio. As já encerradas são reaproveitadas
    do cache; só a atual é pedida de novo todo dia (a API da Câmara é lenta).
    """
    PASTA_CSV.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    falhas = []
    arquivos = []
    antigo = PASTA_CSV / "deputados_legislaturas.jsonl"  # formato anterior: tudo num arquivo só
    for legislatura in range(desde, ate + 1):
        bruto = PASTA_CSV / f"deputados_legislatura_{legislatura}.jsonl"
        if legislatura < LEGISLATURA_ATUAL and not bruto.exists() and antigo.exists():
            # Aproveita o arquivo antigo do cache em vez de pedir tudo de novo à API.
            with antigo.open() as entrada, bruto.open("w") as saida:
                for linha in entrada:
                    if json.loads(linha).get("idLegislatura") == legislatura:
                        saida.write(linha)
        if legislatura < LEGISLATURA_ATUAL and bruto.exists() and bruto.stat().st_size > 0:
            arquivos.append(bruto)
            continue

        def escrever(saida, legislatura=legislatura) -> None:
            params = {"idLegislatura": legislatura, "itens": 100, "ordem": "ASC", "ordenarPor": "nome"}
            quantos = 0
            with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
                for deputado in paginas(cliente, f"{URL_API}/deputados", params):
                    saida.write(json.dumps(deputado, ensure_ascii=False) + "\n")
                    quantos += 1
            print(f"legislatura {legislatura}: {quantos} deputados")

        if gravar_jsonl(bruto, escrever):
            arquivos.append(bruto)
        else:
            falhas.append(f"deputados {legislatura}")

    if arquivos:
        lista = ", ".join(f"'{a}'" for a in arquivos)
        parquet = PASTA_PARQUET / "deputados_legislaturas.parquet"
        duckdb.sql(f"COPY (SELECT * FROM read_json([{lista}], union_by_name=true)) TO '{parquet}' (FORMAT parquet)")
        print(f"deputados_legislaturas: {contar(parquet)} linhas")
    # Sem a lista de hoje o site ainda funciona (mostra todos), então essa falha não para o resto.
    coletar_em_exercicio()
    return falhas


def coletar_em_exercicio() -> bool:
    """Quem ocupa as 513 cadeiras hoje.

    Sem o filtro de legislatura, a API devolve só os deputados em exercício:
    os titulares e os suplentes que estão no lugar de um titular afastado.
    Ao longo de quatro anos, bem mais de 513 pessoas passam pelas cadeiras.
    """
    bruto = PASTA_CSV / "deputados_em_exercicio.jsonl"

    def escrever(saida) -> None:
        with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
            for deputado in paginas(cliente, f"{URL_API}/deputados", {"itens": 100}):
                saida.write(json.dumps(deputado, ensure_ascii=False) + "\n")

    if not gravar_jsonl(bruto, escrever):
        return False
    parquet = PASTA_PARQUET / "deputados_em_exercicio.parquet"
    duckdb.sql(f"COPY (SELECT id, nome, siglaPartido, siglaUf FROM read_json('{bruto}')) TO '{parquet}' (FORMAT parquet)")
    print(f"deputados em exercício hoje: {contar(parquet)}")
    return True


def coletar_temas() -> list[str]:
    """Assunto (tema) dos projetos votados, pela classificação da própria Câmara.

    O arquivo de temas é organizado pelo ano em que o projeto foi apresentado,
    e um projeto votado em 2025 pode ser de 2014. Por isso baixamos os anos de
    todos os projetos que aparecem nas votações.
    """
    anos = sorted(
        ano for (ano,) in duckdb.sql(f"""
            SELECT DISTINCT proposicao_ano
            FROM read_parquet('{PASTA_PARQUET}/votacoesProposicoes-*.parquet', union_by_name=true)
            WHERE proposicao_ano IS NOT NULL
        """).fetchall()
    )
    print(f"Anos de apresentação dos projetos votados: {anos[0]} a {anos[-1]} ({len(anos)} anos)")
    falhas = []
    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
        for ano in anos:
            csv = PASTA_CSV / f"temas-{ano}.csv"
            if not (csv.exists() and ano_fechado(ano)):
                try:
                    baixar(cliente, montar_url("proposicoesTemas", ano), csv)
                except httpx.HTTPError as erro:
                    falhas.append(f"temas-{ano}")
                    if not csv.exists():
                        print(f"temas-{ano}: FALHOU. {type(erro).__name__}: {erro}")
                        continue
                    print(f"temas-{ano}: download falhou; usando a cópia anterior")
            try:
                converter_para_parquet(csv, PASTA_PARQUET / f"temas-{ano}.parquet")
            except duckdb.Error as erro:
                print(f"temas-{ano}: conversão falhou: {erro}")
                falhas.append(f"temas-{ano}")
    colunas = duckdb.sql(
        f"DESCRIBE SELECT * FROM read_parquet('{PASTA_PARQUET}/temas-*.parquet', union_by_name=true)"
    ).fetchall()
    print(f"temas: colunas {', '.join(c[0] for c in colunas)}")
    # Falta de tema não deve parar a atualização: o voto continua valendo sem o assunto.
    if falhas:
        print(f"Aviso: anos de temas com falha: {', '.join(falhas)}")
    return []


def coletar_cadastro() -> list[str]:
    """Cadastro de todos os deputados, com o nome civil.

    O Portal da Transparência identifica o autor da emenda pelo nome, que às
    vezes é o nome civil ("JOAO CARLOS BACELAR") e não o parlamentar ("Bacelar").
    """
    PASTA_CSV.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    csv = PASTA_CSV / "deputados_cadastro.csv"
    url = "https://dadosabertos.camara.leg.br/arquivos/deputados/csv/deputados.csv"
    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
        try:
            baixar(cliente, url, csv)
        except httpx.HTTPError as erro:
            if not csv.exists():
                print(f"cadastro: FALHOU. {erro}")
                return ["cadastro"]
            print("cadastro: download falhou; usando a cópia anterior")
    linhas, colunas = converter_para_parquet(csv, PASTA_PARQUET / "deputados_cadastro.parquet")
    print(f"deputados_cadastro: {linhas} linhas; colunas: {', '.join(colunas)}")
    return []


def coletar_lideres(legislaturas: list[int]) -> list[str]:
    """Líderes e vice-líderes de cada bancada (inclusive Governo) por legislatura.

    Como na lista de deputados, legislatura encerrada é baixada uma vez só.
    """
    PASTA_CSV.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    falhas, arquivos = [], []
    for legislatura in legislaturas:
        bruto = PASTA_CSV / f"lideres_{legislatura}.jsonl"
        if legislatura < LEGISLATURA_ATUAL and bruto.exists() and bruto.stat().st_size > 0:
            arquivos.append(bruto)
            continue

        def escrever(saida, legislatura=legislatura) -> None:
            quantos = 0
            with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
                for lider in paginas(cliente, f"{URL_API}/legislaturas/{legislatura}/lideres", {"itens": 100}):
                    lider["idLegislatura"] = legislatura  # anotamos de qual legislatura veio
                    saida.write(json.dumps(lider, ensure_ascii=False) + "\n")
                    quantos += 1
            print(f"líderes legislatura {legislatura}: {quantos} registros")

        if gravar_jsonl(bruto, escrever):
            arquivos.append(bruto)
        else:
            falhas.append(f"lideres {legislatura}")
    if arquivos:
        lista = ", ".join(f"'{a}'" for a in arquivos)
        parquet = PASTA_PARQUET / "lideres.parquet"
        duckdb.sql(f"COPY (SELECT * FROM read_json([{lista}], union_by_name=true)) TO '{parquet}' (FORMAT parquet)")
    return falhas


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

    sub.add_parser("temas", help="assunto dos projetos votados (arquivos anuais)")
    sub.add_parser("cadastro", help="cadastro de deputados com nome civil")

    args = parser.parse_args()
    if args.comando == "temas":
        falhas = coletar_temas()
    elif args.comando == "cadastro":
        falhas = coletar_cadastro()
    elif args.comando == "votacoes":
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
