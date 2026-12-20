"""Lista as páginas próprias do site: deputados, senadores e municípios.

O site gera uma página por deputado (/deputado/<id>), por senador (/senador/<id>)
e por município que recebeu emendas (/municipio/<uf>/<nome>). O gerador do site
precisa saber a lista antes de começar; este script a grava em site/ids.json,
junto com o nome de cada página (usado no título e na imagem de compartilhamento).

Como rodar:
    uv run python -m publicar.ids_site
"""

import json
from pathlib import Path

import duckdb

PAINEL = Path("data/parquet/painel")
GOVERNOS = "seeds/governos.csv"


def nomes_parlamentares(tabela: str, coluna_id: str, prefixo: str) -> dict[str, str]:
    """{"/deputado/123": "Fulano (PT-SP)"}, com o partido e o estado do período mais recente."""
    return {
        f"/{prefixo}/{i}": f"{nome} ({partido}-{uf})" if partido and uf else nome
        for i, nome, partido, uf in duckdb.sql(f"""
            SELECT DISTINCT ON (t.{coluna_id}) t.{coluna_id}, t.nome, t.partido, t.uf
            FROM '{PAINEL}/{tabela}.parquet' t
            JOIN read_csv('{GOVERNOS}') g ON g.mandato = t.governo
            ORDER BY t.{coluna_id}, g.inicio DESC
        """).fetchall()
    }


def main() -> None:
    deputados = nomes_parlamentares("governismo", "deputado_id", "deputado")
    senadores = nomes_parlamentares("senado_governismo", "senador_id", "senador")
    municipios: dict[str, str] = {}
    if (PAINEL / "municipios.parquet").exists():
        municipios = {
            f"/municipio/{caminho}": nome
            for caminho, nome in duckdb.sql(f"""
                SELECT lower(uf) || '/' || slug, nome || ' (' || uf || ')'
                FROM '{PAINEL}/municipios.parquet' WHERE total > 0 ORDER BY 1
            """).fetchall()
        }
    ids = {
        "deputados": sorted(int(k.rsplit("/", 1)[1]) for k in deputados),
        "senadores": sorted(int(k.rsplit("/", 1)[1]) for k in senadores),
        "municipios": [k.removeprefix("/municipio/") for k in municipios],
        "nomes": {**deputados, **senadores, **municipios},
    }
    Path("site/ids.json").write_text(json.dumps(ids, ensure_ascii=False))
    print(f"{len(ids['deputados'])} páginas de deputados, {len(ids['senadores'])} de senadores, "
          f"{len(ids['municipios'])} de municípios")


if __name__ == "__main__":
    main()
