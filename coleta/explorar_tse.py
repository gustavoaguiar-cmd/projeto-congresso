"""Exploração dos dados abertos do TSE (eleições de deputado federal 2018, 2022 e 2026).

Para o estudo do fundo eleitoral (FEFC) e dos votos: mostra, para cada arquivo,
o que vem dentro do zip, as colunas, um exemplo e os valores das colunas de
categoria que interessam (cargo, situação, fonte e origem da receita).

1. Candidatos (consulta_cand): quem concorreu, cargo, partido, resultado.
2. Votação por município e zona (votacao_candidato_munzona).
3. Prestação de contas dos candidatos: receitas, por fonte (fundo eleitoral,
   fundo partidário, outros recursos).

Como rodar (no GitHub Actions, pelo workflow "Explorar fonte"):
    uv run python -m coleta.explorar_tse
"""

import os
import sys
import tempfile
import zipfile
from pathlib import Path

import duckdb
import httpx

BASE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
ARQUIVOS = {
    "candidatos": "consulta_cand/consulta_cand_{ano}.zip",
    "votos": "votacao_candidato_munzona/votacao_candidato_munzona_{ano}.zip",
    "contas": "prestacao_contas/prestacao_de_contas_eleitorais_candidatos_{ano}.zip",
}
ANOS = [int(a) for a in os.environ.get("ANOS_TSE", "2018 2022 2026").split()]
PASTA = Path(os.environ.get("RUNNER_TEMP", tempfile.gettempdir())) / "tse"


def baixar(cliente: httpx.Client, url: str, destino: Path) -> bool:
    print(f"\n### {url}")
    try:
        with cliente.stream("GET", url) as r:
            print(f"status {r.status_code}, tamanho {int(r.headers.get('content-length', 0)):,} bytes")
            if r.status_code != 200:
                return False
            with destino.open("wb") as f:
                for bloco in r.iter_bytes(1 << 20):
                    f.write(bloco)
    except httpx.HTTPError as erro:
        print(f"FALHOU: {type(erro).__name__}: {erro}")
        return False
    return True


def arquivo_brasil(z: zipfile.ZipFile, prefixo: str) -> zipfile.ZipInfo | None:
    """O arquivo do Brasil inteiro; se não houver, o primeiro CSV com o prefixo."""
    csvs = [i for i in z.infolist() if i.filename.lower().endswith((".csv", ".txt"))
            and Path(i.filename).name.lower().startswith(prefixo)]
    brasil = [i for i in csvs if "brasil" in i.filename.lower()]
    return (brasil or csvs or [None])[0]


def mostrar(con: duckdb.DuckDBPyConnection, caminho: Path, categorias: list[str], filtro: str = "") -> None:
    tabela = f"read_csv('{caminho}', delim=';', quote='\"', header=true, encoding='latin-1', all_varchar=true, ignore_errors=true)"
    colunas = [c[0] for c in con.sql(f"DESCRIBE SELECT * FROM {tabela}").fetchall()]
    print(f"colunas ({len(colunas)}): {', '.join(colunas)}")
    print("exemplo:")
    for nome, valor in zip(colunas, con.sql(f"SELECT * FROM {tabela} LIMIT 1").fetchall()[0], strict=True):
        print(f"  {nome} = {valor}")
    print(f"linhas: {con.sql(f'SELECT count(*) FROM {tabela}').fetchall()[0][0]:,}")
    onde = f"WHERE {filtro}" if filtro else ""
    for coluna in categorias:
        if coluna not in colunas:
            print(f"(sem a coluna {coluna})")
            continue
        print(f"\nvalores de {coluna} {('(' + filtro + ')') if filtro else ''}:")
        con.sql(f"""
            SELECT "{coluna}" AS valor, count(*) AS linhas FROM {tabela} {onde}
            GROUP BY 1 ORDER BY 2 DESC LIMIT 25
        """).show(max_width=200)


def main() -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    federal = "\"DS_CARGO\" ILIKE 'DEPUTADO FEDERAL'"
    with httpx.Client(timeout=httpx.Timeout(60, read=300), follow_redirects=True) as cliente:
        for ano in ANOS:
            print(f"\n================ {ano} ================")
            for tipo, caminho in ARQUIVOS.items():
                url = f"{BASE}/{caminho.format(ano=ano)}"
                zip_local = PASTA / f"{tipo}_{ano}.zip"
                if not baixar(cliente, url, zip_local):
                    continue
                with zipfile.ZipFile(zip_local) as z:
                    nomes = z.infolist()
                    print(f"{len(nomes)} arquivos no zip, por exemplo:")
                    for info in nomes[:8]:
                        print(f"  {info.filename} ({info.file_size:,} bytes)")
                    prefixo = {"candidatos": "consulta_cand", "votos": "votacao_candidato",
                               "contas": "receitas_candidatos"}[tipo]
                    escolhido = arquivo_brasil(z, prefixo)
                    if escolhido is None:
                        print(f"nenhum arquivo começando com {prefixo}")
                        continue
                    print(f"lendo {escolhido.filename}")
                    extraido = Path(z.extract(escolhido, PASTA))
                if tipo == "candidatos":
                    mostrar(con, extraido, ["DS_CARGO", "DS_SIT_TOT_TURNO", "DS_SITUACAO_CANDIDATURA"])
                    mostrar(con, extraido, ["DS_SIT_TOT_TURNO", "ST_REELEICAO"], federal)
                elif tipo == "votos":
                    mostrar(con, extraido, ["DS_CARGO", "NR_TURNO"])
                else:
                    mostrar(con, extraido, ["DS_CARGO", "DS_FONTE_RECEITA", "DS_ORIGEM_RECEITA",
                                            "DS_NATUREZA_RECEITA", "DS_ESPECIE_RECEITA"])
                    mostrar(con, extraido, ["DS_FONTE_RECEITA", "DS_ORIGEM_RECEITA"], federal)
                extraido.unlink()
                zip_local.unlink()
    sys.stdout.flush()


if __name__ == "__main__":
    main()
