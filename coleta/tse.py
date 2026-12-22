"""Eleições de deputado federal e senador (TSE): candidatos, votos por município e receitas de campanha.

Fonte: dados abertos do TSE (cdn.tse.jus.br). Para cada eleição baixa três arquivos:
1. consulta_cand: quem concorreu, partido, CPF e resultado;
2. votacao_candidato_munzona: votos de cada candidato por município e zona;
3. prestacao_de_contas_eleitorais_candidatos: receitas, com a fonte (fundo
   eleitoral, que o TSE chama de "Fundo Especial", fundo partidário, outros recursos).

Guarda só o que é de deputado federal (candidatos, votos e receitas) e de senador
(candidatos e votos), já resumido, em data/raw/tse/{ano}/ (fica no cache do
GitHub Actions); os arquivos de senador começam com "senado_". Eleições fechadas não são baixadas de novo;
a mais recente é baixada de novo depois de uma semana, porque a prestação de
contas ainda pode mudar.

Os arquivos do TSE vêm em latin-1 ou em UTF-8, dependendo do ano: a codificação
é conferida no começo de cada arquivo.

Como rodar:
    uv run python -m coleta.tse              # 2018, 2022 e 2026
    uv run python -m coleta.tse 2022
"""

import codecs
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import duckdb
import httpx

BASE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
ZIPS = {
    "candidatos": ("consulta_cand/consulta_cand_{ano}.zip", "consulta_cand_{ano}_BRASIL.csv"),
    "votos": ("votacao_candidato_munzona/votacao_candidato_munzona_{ano}.zip",
              "votacao_candidato_munzona_{ano}_BRASIL.csv"),
    "receitas": ("prestacao_contas/prestacao_de_contas_eleitorais_candidatos_{ano}.zip",
                 "receitas_candidatos_{ano}_BRASIL.csv"),
}
ELEICOES = [2018, 2022, 2026]
SENADO = ("candidatos", "votos")  # de senador, só quem concorreu e os votos (sem receitas)
PASTA = Path("data/raw/tse")
UMA_SEMANA = 7 * 24 * 3600


def codificacao(caminho_zip: Path, membro: str) -> str:
    """'utf-8' se o começo do arquivo é UTF-8 válido com acentos; senão 'latin-1'."""
    with zipfile.ZipFile(caminho_zip) as z, z.open(membro) as f:
        inicio = f.read(8 << 20)
    try:
        codecs.getincrementaldecoder("utf-8")().decode(inicio, final=False)
    except UnicodeDecodeError:
        return "latin-1"
    return "utf-8"


def para_utf8(caminho_zip: Path, membro: str, destino: Path, filtro: tuple[str, ...] = ()) -> int:
    """Copia o CSV do zip em UTF-8; com filtro, só o cabeçalho e as linhas que têm um dos textos."""
    origem = codificacao(caminho_zip, membro)
    linhas = 0
    with zipfile.ZipFile(caminho_zip) as z, z.open(membro) as bruto, destino.open("w", encoding="utf-8") as saida:
        texto = codecs.getreader(origem)(bruto, errors="replace")
        saida.write(texto.readline())
        for linha in texto:
            if not filtro or any(f in linha for f in filtro):
                saida.write(linha)
                linhas += 1
    print(f"  {membro}: {origem}, {linhas:,} linhas copiadas")
    return linhas


def baixar(cliente: httpx.Client, url: str, destino: Path) -> None:
    for tentativa in range(3):
        try:
            with cliente.stream("GET", url) as r:
                r.raise_for_status()
                with destino.open("wb") as f:
                    for bloco in r.iter_bytes(1 << 20):
                        f.write(bloco)
            print(f"  baixado {url} ({destino.stat().st_size:,} bytes)")
            return
        except httpx.HTTPError as erro:
            print(f"  tentativa {tentativa + 1} falhou: {type(erro).__name__}: {erro}")
            time.sleep(30)
    raise SystemExit(f"Não foi possível baixar {url}")


def ler(con: duckdb.DuckDBPyConnection, csv: Path) -> str:
    return f"read_csv('{csv}', delim=';', quote='\"', header=true, all_varchar=true)"


def gravar_candidatos(con: duckdb.DuckDBPyConnection, tabela: str, colunas: set, cargo: str, destino: Path) -> None:
    reeleicao = "\"ST_REELEICAO\"" if "ST_REELEICAO" in colunas else "NULL"
    con.sql(f"""
        COPY (
            SELECT DISTINCT ON ("SQ_CANDIDATO")
                   "SQ_CANDIDATO" AS sq_candidato, "SG_UF" AS uf, "NM_CANDIDATO" AS nome,
                   "NM_URNA_CANDIDATO" AS nome_urna, "NR_CPF_CANDIDATO" AS cpf,
                   "SG_PARTIDO" AS partido, "DS_SITUACAO_CANDIDATURA" AS situacao_candidatura,
                   "DS_SIT_TOT_TURNO" AS resultado, {reeleicao} AS reeleicao
            FROM {tabela}
            WHERE "DS_CARGO" ILIKE '{cargo}'
            ORDER BY "SQ_CANDIDATO", "NR_TURNO" DESC
        ) TO '{destino}' (FORMAT parquet)
    """)


def gravar_votos(con: duckdb.DuckDBPyConnection, tabela: str, colunas: set, cargo: str, destino: Path) -> None:
    # Votos nominais válidos; nos anos em que a coluna não existe, os nominais.
    votos = "QT_VOTOS_NOMINAIS_VALIDOS" if "QT_VOTOS_NOMINAIS_VALIDOS" in colunas else "QT_VOTOS_NOMINAIS"
    con.sql(f"""
        COPY (
            SELECT "SQ_CANDIDATO" AS sq_candidato, "SG_UF" AS uf,
                   "CD_MUNICIPIO" AS codigo_tse, "NM_MUNICIPIO" AS municipio,
                   sum(try_cast("{votos}" AS BIGINT)) AS votos
            FROM {tabela}
            WHERE "DS_CARGO" ILIKE '{cargo}'
            GROUP BY 1, 2, 3, 4
        ) TO '{destino}' (FORMAT parquet)
    """)


def coletar(ano: int, cliente: httpx.Client, temp: Path) -> None:
    pasta = PASTA / str(ano)
    saidas = [pasta / f"{t}.parquet" for t in ZIPS] + [pasta / f"senado_{t}.parquet" for t in SENADO]
    mais_recente = ano == max(ELEICOES)
    if all(s.exists() for s in saidas) and not (
        mais_recente and time.time() - min(s.stat().st_mtime for s in saidas) > UMA_SEMANA
    ):
        print(f"{ano}: já coletado")
        return
    pasta.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    federal = ("Deputado Federal", "DEPUTADO FEDERAL")
    senado = ("Senador", "SENADOR")
    for tipo, (caminho, membro) in ZIPS.items():
        zip_local = temp / f"{tipo}_{ano}.zip"
        baixar(cliente, f"{BASE}/{caminho.format(ano=ano)}", zip_local)
        csv = temp / f"{tipo}_{ano}.csv"
        filtro = federal + senado if tipo in SENADO else federal
        if para_utf8(zip_local, membro.format(ano=ano), csv, filtro) == 0:
            raise SystemExit(f"{ano} {tipo}: nenhuma linha de deputado federal")
        zip_local.unlink()
        tabela = ler(con, csv)
        colunas = {c[0] for c in con.sql(f"DESCRIBE SELECT * FROM {tabela}").fetchall()}
        destino = pasta / f"{tipo}.parquet"
        if tipo == "candidatos":
            gravar_candidatos(con, tabela, colunas, "DEPUTADO FEDERAL", destino)
            gravar_candidatos(con, tabela, colunas, "SENADOR", pasta / "senado_candidatos.parquet")
        elif tipo == "votos":
            gravar_votos(con, tabela, colunas, "DEPUTADO FEDERAL", destino)
            gravar_votos(con, tabela, colunas, "SENADOR", pasta / "senado_votos.parquet")
        else:
            con.sql(f"""
                COPY (
                    SELECT "SQ_CANDIDATO" AS sq_candidato, "DS_FONTE_RECEITA" AS fonte,
                           "DS_ORIGEM_RECEITA" AS origem, "DS_NATUREZA_RECEITA" AS natureza,
                           sum(try_cast(replace(replace("VR_RECEITA", '.', ''), ',', '.') AS DOUBLE)) AS valor,
                           count(*) AS lancamentos
                    FROM {tabela}
                    WHERE "DS_CARGO" ILIKE 'DEPUTADO FEDERAL'
                    GROUP BY 1, 2, 3, 4
                ) TO '{destino}' (FORMAT parquet)
            """)
        csv.unlink()
        if tipo in SENADO:
            n = con.sql(f"SELECT count(*) FROM '{pasta}/senado_{tipo}.parquet'").fetchall()[0][0]
            print(f"  {pasta}/senado_{tipo}.parquet: {n:,} linhas")
        print(f"  {destino}: {con.sql(f'SELECT count(*) FROM {chr(39)}{destino}{chr(39)}').fetchall()[0][0]:,} linhas")


def main() -> None:
    anos = [int(a) for a in sys.argv[1:]] or ELEICOES
    temp = Path(tempfile.mkdtemp(prefix="tse_"))
    with httpx.Client(timeout=httpx.Timeout(60, read=300), follow_redirects=True) as cliente:
        for ano in anos:
            print(f"=== Eleição de {ano} ===")
            # Uma falha do TSE não derruba a atualização do site: fica a cópia anterior, se houver.
            try:
                coletar(ano, cliente, temp)
            except (SystemExit, httpx.HTTPError, zipfile.BadZipFile, duckdb.Error) as erro:
                print(f"{ano}: FALHOU ({erro}); fica a cópia anterior, se houver")


if __name__ == "__main__":
    main()
