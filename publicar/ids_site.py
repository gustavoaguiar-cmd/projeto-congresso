"""Lista os deputados que ganham página própria no site.

O site gera uma página por deputado (/deputado/<id>). O gerador do site
precisa saber a lista antes de começar; este script a grava em site/ids.json.

Como rodar:
    uv run python -m publicar.ids_site
"""

import json
from pathlib import Path

import duckdb

ids = [
    i for (i,) in duckdb.sql(
        "SELECT DISTINCT deputado_id FROM 'data/parquet/painel/governismo.parquet' ORDER BY 1"
    ).fetchall()
]
senadores = [
    i for (i,) in duckdb.sql(
        "SELECT DISTINCT senador_id FROM 'data/parquet/painel/senado_governismo.parquet' "
        "WHERE governo IS NOT NULL ORDER BY 1"
    ).fetchall()
]
Path("site/ids.json").write_text(json.dumps({"deputados": ids, "senadores": senadores}))
print(f"{len(ids)} páginas de deputados, {len(senadores)} de senadores")
