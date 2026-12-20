"""Emendas por município: liga os nomes do Portal ao cadastro do IBGE e monta as tabelas das páginas.

O Portal da Transparência escreve o município por extenso ("SÃO JOSÉ DOS PINHAIS");
o IBGE dá o código, o nome oficial e a população. A ligação é pelo nome sem acento,
sem espaços e sem pontuação, dentro do mesmo estado. Nomes antigos ou com grafia
diferente vão em seeds/municipios_nomes.csv; os que não se ligam aparecem no log.

Entrada (de transform/emendas.py e coleta/ibge.py):
    data/parquet/painel/emendas_municipio_bruto.parquet
    data/parquet/painel/emendas_municipio_parlamentar_bruto.parquet
    data/parquet/ibge/populacao_municipio.parquet
Saída (data/parquet/painel):
    municipios.parquet                      um por município, com totais e posição no estado
    emendas_municipio.parquet               total por município, governo e tipo de emenda
    emendas_municipio_parlamentar.parquet   quem mandou emenda individual para cada município

Como rodar:
    uv run python -m transform.municipios
"""

import re
import sys
import unicodedata
from pathlib import Path

import duckdb

PAINEL = Path("data/parquet/painel")
IBGE = Path("data/parquet/ibge/populacao_municipio.parquet")
NOMES = "seeds/municipios_nomes.csv"
GOVERNOS = "seeds/governos.csv"

# Código IBGE do estado -> sigla.
UF_IBGE = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI",
           23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES",
           33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}

# O mesmo nome "achatado" dos dois lados: 'Santa Bárbara d'Oeste' e 'SANTA BARBARA D OESTE' -> 'SANTABARBARADOESTE'.
CHAVE = "regexp_replace(upper(strip_accents({})), '[^A-Z]', '', 'g')"

# Tipos de emenda do Portal -> categorias curtas usadas no site.
CATEGORIA = """CASE
    WHEN tipo_emenda ILIKE 'Emenda Individual%' AND tipo_emenda ILIKE '%Especiais%' THEN 'pix'
    WHEN tipo_emenda ILIKE 'Emenda Individual%' THEN 'individual'
    WHEN tipo_emenda ILIKE '%Bancada%' THEN 'bancada'
    WHEN tipo_emenda ILIKE '%Comiss%' THEN 'comissao'
    WHEN tipo_emenda ILIKE '%Relator%' THEN 'relator'
    ELSE 'outras' END"""


def slug(nome: str) -> str:
    """'Santa Bárbara d'Oeste' -> 'santa-barbara-doeste' (vira o endereço da página)."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    sem_acento = re.sub(r"['’`]", "", sem_acento)
    return re.sub(r"[^a-z0-9]+", "-", sem_acento).strip("-")


def cadastro(con: duckdb.DuckDBPyConnection, ibge: Path = IBGE) -> None:
    """Tabela `cadastro`: código, UF, nome oficial, endereço, população e a chave de ligação."""
    # O estado vem dos dois primeiros dígitos do código do IBGE (35 = SP). O nome pode vir
    # com o estado no fim ("Vitória - ES" ou "Vitória (ES)"): essa parte sai.
    siglas = ", ".join(f"({c}, '{u}')" for c, u in UF_IBGE.items())
    con.sql(f"""
        CREATE OR REPLACE TABLE cadastro AS
        SELECT p.codigo_ibge, u.sigla AS uf,
               trim(regexp_replace(p.nome, '\\s*(-\\s*[A-Z]{{2}}|\\([A-Z]{{2}}\\))\\s*$', '')) AS nome,
               p.populacao, p.ano AS ano_populacao
        FROM '{ibge}' p
        JOIN (VALUES {siglas}) u(codigo, sigla) ON u.codigo = p.codigo_ibge // 100000
    """)
    sem_uf = con.sql(f"SELECT (SELECT count(*) FROM '{ibge}') - count(*) FROM cadastro").fetchall()[0][0]
    if sem_uf:
        print(f"Aviso: {sem_uf} municípios do IBGE sem estado reconhecido pelo código", file=sys.stderr)
    con.create_function("slug", slug, ["VARCHAR"], "VARCHAR")
    con.sql(f"""
        ALTER TABLE cadastro ADD COLUMN slug VARCHAR;
        ALTER TABLE cadastro ADD COLUMN chave VARCHAR;
        UPDATE cadastro SET slug = slug(nome), chave = {CHAVE.format('nome')};
    """)
    repetidos = con.sql("SELECT uf, slug FROM cadastro GROUP BY 1, 2 HAVING count(*) > 1").fetchall()
    if repetidos:
        raise SystemExit(f"Endereços repetidos no mesmo estado: {repetidos}")
    # Nomes antigos ou grafias do Portal que diferem do IBGE.
    con.sql(f"""
        CREATE OR REPLACE TABLE apelidos AS
        SELECT a.uf, {CHAVE.format('a.nome_portal')} AS chave_portal, c.codigo_ibge
        FROM read_csv('{NOMES}', all_varchar = true) a
        JOIN cadastro c ON c.uf = a.uf AND c.chave = {CHAVE.format('a.nome_ibge')}
    """)


def ligar(con: duckdb.DuckDBPyConnection, tabela: str) -> None:
    """Acrescenta `codigo_ibge` à tabela, pelo nome dentro do estado (ou por um apelido)."""
    con.sql(f"""
        CREATE OR REPLACE TABLE {tabela} AS
        SELECT t.*, coalesce(c.codigo_ibge, a.codigo_ibge) AS codigo_ibge
        FROM {tabela} t
        LEFT JOIN cadastro c ON c.uf = t.uf AND c.chave = {CHAVE.format('t.municipio')}
        LEFT JOIN apelidos a ON a.uf = t.uf AND a.chave_portal = {CHAVE.format('t.municipio')}
    """)


def montar(con: duckdb.DuckDBPyConnection, painel: Path = PAINEL) -> None:
    """Lê as tabelas brutas, liga ao IBGE e grava as três tabelas do site."""
    con.sql(f"CREATE OR REPLACE TABLE todas AS SELECT * FROM '{painel}/emendas_municipio_bruto.parquet'")
    con.sql(f"CREATE OR REPLACE TABLE individuais AS SELECT * FROM '{painel}/emendas_municipio_parlamentar_bruto.parquet'")
    ligar(con, "todas")
    ligar(con, "individuais")

    print("=== Ligação dos municípios do Portal ao IBGE ===")
    con.sql("""
        SELECT round(100 * sum(total_pago) FILTER (WHERE codigo_ibge IS NOT NULL) / sum(total_pago), 2)
                   AS pct_valor_ligado,
               count(DISTINCT (uf, municipio)) FILTER (WHERE codigo_ibge IS NULL) AS nomes_sem_ligacao
        FROM todas
    """).show()
    print("Nomes sem ligação de maior valor (para pôr em seeds/municipios_nomes.csv, se for o caso):")
    con.sql("""
        SELECT uf, municipio, round(sum(total_pago) / 1e6, 2) AS milhoes
        FROM todas WHERE codigo_ibge IS NULL
        GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 20
    """).show(max_width=160)

    con.sql(f"""
        COPY (
            SELECT codigo_ibge, governo, {CATEGORIA} AS tipo, sum(total_pago) AS total
            FROM todas WHERE codigo_ibge IS NOT NULL
            GROUP BY 1, 2, 3
        ) TO '{painel}/emendas_municipio.parquet' (FORMAT parquet)
    """)
    con.sql(f"""
        COPY (
            SELECT codigo_ibge, casa, parlamentar_id, governo, sum(total) AS total, sum(pix) AS pix,
                   sum(total) - sum(pix) AS finalidade
            FROM individuais WHERE codigo_ibge IS NOT NULL
            GROUP BY 1, 2, 3, 4
        ) TO '{painel}/emendas_municipio_parlamentar.parquet' (FORMAT parquet)
    """)
    # Um por município do IBGE, mesmo os que não receberam nada (total zero).
    # Posição no estado: pelo valor por habitante desde 2019 (1 = quem mais recebeu por habitante).
    con.sql(f"""
        COPY (
            WITH totais AS (
                SELECT codigo_ibge, sum(total_pago) AS total FROM todas
                WHERE codigo_ibge IS NOT NULL GROUP BY 1
            ),
            base AS (
                SELECT c.codigo_ibge, c.uf, c.nome, c.slug, c.populacao, c.ano_populacao,
                       coalesce(t.total, 0) AS total,
                       coalesce(t.total, 0) / nullif(c.populacao, 0) AS por_habitante
                FROM cadastro c LEFT JOIN totais t USING (codigo_ibge)
            )
            SELECT *,
                   rank() OVER (PARTITION BY uf ORDER BY por_habitante DESC NULLS LAST) AS posicao_uf,
                   count(*) OVER (PARTITION BY uf) AS municipios_uf
            FROM base
        ) TO '{painel}/municipios.parquet' (FORMAT parquet)
    """)


def main() -> None:
    faltando = [p for p in (IBGE, PAINEL / "emendas_municipio_bruto.parquet") if not p.exists()]
    if faltando:
        # Sem esses arquivos o site só não mostra as páginas de município: não para a atualização.
        print(f"Aviso: faltam {', '.join(map(str, faltando))}; páginas de município ficam de fora.", file=sys.stderr)
        return
    con = duckdb.connect()
    cadastro(con)
    print("Exemplos do cadastro do IBGE:", con.sql("SELECT uf, nome, slug FROM cadastro ORDER BY codigo_ibge LIMIT 3").fetchall())
    montar(con)
    n = con.sql(f"SELECT count(*), count(*) FILTER (WHERE total > 0) FROM '{PAINEL}/municipios.parquet'").fetchall()[0]
    print(f"municipios.parquet: {n[0]} municípios, {n[1]} com emendas pagas")


if __name__ == "__main__":
    main()
