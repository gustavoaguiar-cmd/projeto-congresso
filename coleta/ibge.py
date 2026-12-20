"""População dos estados e municípios (IBGE), para calcular valores por habitante.

Fonte: SIDRA, tabela 6579 (estimativas de população residente), variável 9324,
último ano disponível. A API devolve uma lista de linhas; a primeira traz os
nomes das colunas.

Como rodar:
    uv run python -m coleta.ibge
"""

import json
import sys
from pathlib import Path

import duckdb
import httpx

from coleta.comum import TEMPO, pedir_json

PASTA_BRUTO = Path("data/raw/ibge")
PASTA_PARQUET = Path("data/parquet/ibge")
URL = "https://apisidra.ibge.gov.br/values/t/6579/{nivel}/all/v/9324/p/last"


def baixar(cliente: httpx.Client, nivel: str, nome: str) -> Path | None:
    """Baixa um nível territorial (n3 = estados, n6 = municípios); falha usa a cópia anterior."""
    destino = PASTA_BRUTO / f"{nome}.json"
    try:
        linhas = pedir_json(cliente, URL.format(nivel=nivel))
        destino.write_text(json.dumps(linhas, ensure_ascii=False))
    except httpx.HTTPError as erro:
        if not destino.exists():
            print(f"{nome}: FALHOU e não há cópia anterior. {erro!r}")
            return None
        print(f"{nome}: a API falhou ({erro!r}); usando a cópia anterior")
    return destino


def converter(bruto: Path, parquet: Path) -> int:
    """Linhas do SIDRA -> parquet com código IBGE, nome, ano e população."""
    linhas = json.loads(bruto.read_text())
    cabecalho, dados = linhas[0], linhas[1:]
    # Acha as colunas pelo nome do cabeçalho, não pela posição.
    # As colunas de dimensão são D1C, D2C...; "NC" é o nível territorial (o mesmo número em
    # todas as linhas) e "MC" a unidade de medida: não servem.
    col_local = next(
        k for k, v in cabecalho.items()
        if k.startswith("D") and k.endswith("C") and "(Código)" in v
        and not v.startswith(("Variável", "Ano", "Unidade de Medida", "Nível"))
    )
    col_nome = col_local[:-1] + "N"
    col_ano = next(k for k, v in cabecalho.items() if k.endswith("N") and v == "Ano")
    if len({d[col_local] for d in dados}) < len(dados) / 2:
        raise SystemExit(f"{bruto.name}: a coluna {col_local} não identifica os lugares; o SIDRA mudou o formato?")
    registros = [
        {"codigo_ibge": int(d[col_local]), "nome": d[col_nome], "ano": int(d[col_ano]), "populacao": int(d["V"])}
        for d in dados if d.get("V", "").isdigit()
    ]
    (PASTA_BRUTO / f"{parquet.stem}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in registros))
    duckdb.sql(f"COPY (SELECT * FROM read_json('{PASTA_BRUTO / parquet.stem}.jsonl')) TO '{parquet}' (FORMAT parquet)")
    return len(registros)


def main() -> None:
    PASTA_BRUTO.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    falhas = []
    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
        for nivel, nome in (("n3", "populacao_uf"), ("n6", "populacao_municipio")):
            bruto = baixar(cliente, nivel, nome)
            if bruto is None:
                falhas.append(nome)
                continue
            n = converter(bruto, PASTA_PARQUET / f"{nome}.parquet")
            print(f"{nome}: {n} linhas")
    # Sem população o site só não mostra o valor por habitante: não para a atualização.
    if falhas:
        print(f"Aviso: falhou {', '.join(falhas)}", file=sys.stderr)


if __name__ == "__main__":
    main()
