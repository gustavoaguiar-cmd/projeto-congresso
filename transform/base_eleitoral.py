"""Base eleitoral e emendas no mandato: deputados federais e senadores.

Para cada parlamentar eleito (ou suplente de deputado que assumiu): os votos que
teve em cada município na eleição e as emendas individuais pagas a cada município
durante o mandato que essa eleição deu. Responde, para os mandatos em curso e os
anteriores: as emendas vão para onde estão os eleitores?

    deputado federal  eleição de 2018 -> mandato fev/2019 a jan/2023
                      eleição de 2022 -> mandato fev/2023 a jan/2027
                      eleição de 2026 -> mandato fev/2027 a jan/2031
    senador           eleição de 2018 -> mandato fev/2019 a jan/2027
                      eleição de 2022 -> mandato fev/2023 a jan/2031
                      eleição de 2026 -> mandato fev/2027 a jan/2035

As emendas contam do começo do mandato até o último mês pago no Portal. Os votos
do suplente de senador são do titular da chapa: suplente de senador fica de fora.
A comparação é por município, porque o Portal diz para qual município a emenda foi,
e nunca para qual bairro ou zona eleitoral. O DF, que é um município só, fica de
fora das frações.

Medidas (todas de associação, não de causa):
- fração dos votos que veio de municípios que receberam emenda do parlamentar,
  ao lado da fração da população do estado que mora nesses municípios;
- "base": os municípios que, juntos, deram metade dos votos (do que mais deu para
  o que menos deu), e a fração das emendas que foi para eles.

Entrada:
    data/raw/tse/{ano}/candidatos.parquet, votos.parquet           (coleta/tse.py)
    data/raw/tse/{ano}/senado_candidatos.parquet, senado_votos.parquet
    data/parquet/camara/deputados_legislaturas.parquet, deputados_cadastro.parquet
    data/parquet/senado/senadores.parquet, data/parquet/painel/senado_governismo.parquet
    data/parquet/painel/emendas_parlamentar_mes.parquet              (transform/emendas.py)
    data/parquet/ibge/populacao_municipio.parquet
Saída (data/parquet/painel):
    base_eleitoral.parquet            um por parlamentar e mandato, com as medidas
    base_eleitoral_municipio.parquet  votos e emendas de cada parlamentar em cada município do estado

Como rodar:
    uv run python -m transform.base_eleitoral
"""

from pathlib import Path

import duckdb

from transform.fundo_eleitoral import ELEITO, carregar
from transform.municipios import CHAVE, cadastro, ligar

TSE = Path("data/raw/tse")
SENADO = Path("data/parquet/senado")
PAINEL = Path("data/parquet/painel")
IBGE = Path("data/parquet/ibge/populacao_municipio.parquet")
ANOS = (2018, 2022, 2026)
DURACAO = {"camara": 4, "senado": 8}  # anos de mandato


def mandatos(con: duckdb.DuckDBPyConnection) -> None:
    """Tabela `eleito`: casa, parlamentar, eleição, candidatura e janela do mandato."""
    # Deputados: as candidaturas já ligadas aos deputados da legislatura seguinte à eleição
    # (inclui suplentes que assumiram, que também tiveram votos próprios).
    con.sql("""
        CREATE OR REPLACE TABLE eleito AS
        SELECT 'camara' AS casa, l.deputado_id AS parlamentar_id, l.ano AS ano_eleicao,
               l.sq_candidato, c.uf, c.eleito
        FROM ligacao_eleitos l JOIN cand c USING (ano, sq_candidato)
    """)
    # Senadores: só titulares eleitos, ligados pelo nome civil (ou de urna) no mesmo estado.
    anos = [a for a in ANOS if (TSE / str(a) / "senado_candidatos.parquet").exists()]
    if not anos or not (SENADO / "senadores.parquet").exists():
        print("Sem candidatos a senador do TSE ou sem cadastro do Senado: só deputados")
    else:
        partes = " UNION ALL ".join(
            f"SELECT {a} AS ano, * FROM '{TSE / str(a)}/senado_candidatos.parquet'" for a in anos)
        con.sql(f"CREATE OR REPLACE TABLE cand_senado AS {partes}")
        con.sql(f"""
            CREATE OR REPLACE TABLE senadores AS
            SELECT s.senador_id, any_value(s.nome) AS nome, any_value(s.nome_completo) AS nome_completo, g.uf
            FROM '{SENADO}/senadores.parquet' s
            JOIN (SELECT senador_id, arg_max(uf, governo) AS uf FROM '{PAINEL}/senado_governismo.parquet' GROUP BY 1) g
                 USING (senador_id)
            GROUP BY s.senador_id, g.uf
        """)
        con.sql(f"""
            INSERT INTO eleito
            WITH eleitos AS (
                SELECT ano, sq_candidato, uf, {CHAVE.format('nome')} AS chave_civil,
                       {CHAVE.format('nome_urna')} AS chave_urna
                FROM cand_senado WHERE {ELEITO}
            ),
            sen AS (
                SELECT senador_id, uf, {CHAVE.format('nome_completo')} AS chave_civil,
                       {CHAVE.format('nome')} AS chave_nome
                FROM senadores
            ),
            possiveis AS (
                SELECT e.ano, e.sq_candidato, s.senador_id, e.uf, 1 AS prioridade
                FROM eleitos e JOIN sen s ON s.uf = e.uf AND s.chave_civil = e.chave_civil
                UNION ALL
                SELECT e.ano, e.sq_candidato, s.senador_id, e.uf, 2
                FROM eleitos e JOIN sen s ON s.uf = e.uf AND s.chave_nome = e.chave_urna
            ),
            unica AS (
                SELECT * FROM possiveis
                QUALIFY count(DISTINCT senador_id) OVER (PARTITION BY ano, sq_candidato, prioridade) = 1
            ),
            melhor AS (
                SELECT * FROM unica
                QUALIFY row_number() OVER (PARTITION BY ano, sq_candidato ORDER BY prioridade) = 1
            )
            SELECT 'senado', senador_id, ano, sq_candidato, uf, TRUE
            FROM melhor
            QUALIFY count(*) OVER (PARTITION BY ano, senador_id) = 1
        """)
        print("Senadores eleitos ligados ao cadastro do Senado (54 em 2018 e 27 em 2022, se todos ligarem):")
        con.sql(f"""
            SELECT c.ano, count(*) AS eleitos, count(e.parlamentar_id) AS ligados
            FROM cand_senado c
            LEFT JOIN eleito e ON e.casa = 'senado' AND e.ano_eleicao = c.ano AND e.sq_candidato = c.sq_candidato
            WHERE c.{ELEITO} GROUP BY 1 ORDER BY 1
        """).show()
        con.sql(f"""
            SELECT c.ano, c.uf, c.nome_urna FROM cand_senado c
            WHERE c.{ELEITO} AND NOT EXISTS (
                SELECT 1 FROM eleito e WHERE e.casa = 'senado' AND e.ano_eleicao = c.ano
                                         AND e.sq_candidato = c.sq_candidato)
            ORDER BY 1, 2
        """).show()
    duracao = ", ".join(f"('{c}', {d})" for c, d in DURACAO.items())
    con.sql(f"""
        CREATE OR REPLACE TABLE eleito AS
        SELECT e.*, make_date(e.ano_eleicao + 1, 2, 1) AS inicio,
               make_date(e.ano_eleicao + 1 + d.anos, 2, 1) AS fim
        FROM eleito e JOIN (VALUES {duracao}) d(casa, anos) USING (casa)
    """)
    print("Mandatos por Casa e eleição (parlamentares ligados a uma candidatura):")
    con.sql("SELECT casa, ano_eleicao, inicio, fim, count(*) AS parlamentares FROM eleito GROUP BY ALL ORDER BY 1, 2").show()


def votos_e_emendas(con: duckdb.DuckDBPyConnection) -> None:
    """Tabela `base`: cada parlamentar e mandato × cada município do seu estado."""
    partes = []
    for a in ANOS:
        for casa, arquivo in (("camara", "votos"), ("senado", "senado_votos")):
            if (TSE / str(a) / f"{arquivo}.parquet").exists():
                partes.append(f"SELECT '{casa}' AS casa, {a} AS ano, * FROM '{TSE / str(a)}/{arquivo}.parquet'")
    con.sql("CREATE OR REPLACE TABLE votos_mun AS " + " UNION ALL BY NAME ".join(partes))
    con.sql(f"""
        CREATE OR REPLACE TABLE emendas_mun AS
        SELECT casa, parlamentar_id, mes, uf, municipio, valor
        FROM '{PAINEL}/emendas_parlamentar_mes.parquet'
        WHERE municipal
    """)
    cadastro(con, IBGE)
    ligar(con, "votos_mun")
    ligar(con, "emendas_mun")
    print("Votos ligados ao cadastro do IBGE (%):")
    con.sql("""
        SELECT casa, ano, round(100 * sum(votos) FILTER (WHERE codigo_ibge IS NOT NULL) / sum(votos), 3) AS pct_ligado
        FROM votos_mun GROUP BY 1, 2 ORDER BY 1, 2
    """).show()
    con.sql("""
        CREATE OR REPLACE TABLE base AS
        WITH votos AS (
            SELECT casa, ano, sq_candidato, codigo_ibge, sum(votos)::BIGINT AS votos
            FROM votos_mun WHERE codigo_ibge IS NOT NULL GROUP BY ALL
        ),
        emendas AS (
            SELECT e.casa, e.parlamentar_id, e.ano_eleicao, m.codigo_ibge, sum(m.valor) AS emendas
            FROM eleito e
            JOIN emendas_mun m ON m.casa = e.casa AND m.parlamentar_id = e.parlamentar_id
                              AND m.mes >= e.inicio AND m.mes < e.fim AND m.codigo_ibge IS NOT NULL
            GROUP BY ALL
        )
        SELECT e.casa, e.parlamentar_id, e.ano_eleicao, e.inicio, e.fim, e.uf, c.codigo_ibge, c.populacao,
               coalesce(v.votos, 0) AS votos, coalesce(m.emendas, 0)::DOUBLE AS emendas
        FROM eleito e
        JOIN cadastro c ON c.uf = e.uf
        LEFT JOIN votos v ON v.casa = e.casa AND v.ano = e.ano_eleicao AND v.sq_candidato = e.sq_candidato
                         AND v.codigo_ibge = c.codigo_ibge
        LEFT JOIN emendas m ON m.casa = e.casa AND m.parlamentar_id = e.parlamentar_id
                           AND m.ano_eleicao = e.ano_eleicao AND m.codigo_ibge = c.codigo_ibge
    """)


def medidas(con: duckdb.DuckDBPyConnection) -> None:
    con.sql("""
        CREATE OR REPLACE TABLE medidas AS
        WITH ordem AS (
            SELECT *,
                   sum(votos) OVER (PARTITION BY casa, parlamentar_id, ano_eleicao
                                    ORDER BY votos DESC, codigo_ibge
                                    ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS votos_antes,
                   sum(votos) OVER (PARTITION BY casa, parlamentar_id, ano_eleicao) AS votos_total
            FROM base
        ),
        marcado AS (
            -- Base: o município entra enquanto os anteriores ainda não somam metade dos votos.
            SELECT *, votos > 0 AND coalesce(votos_antes, 0) < votos_total / 2 AS na_base FROM ordem
        )
        SELECT casa, parlamentar_id, ano_eleicao, any_value(inicio) AS inicio, any_value(fim) AS fim,
               any_value(uf) AS uf,
               sum(votos)::BIGINT AS votos, sum(emendas) AS emendas,
               count(*) FILTER (WHERE votos > 0) AS municipios_com_voto,
               count(*) FILTER (WHERE emendas > 0) AS municipios_com_emenda,
               count(*) FILTER (WHERE na_base) AS municipios_base,
               CASE WHEN any_value(uf) <> 'DF' THEN
                   (sum(votos) FILTER (WHERE emendas > 0) / nullif(sum(votos), 0))::DOUBLE END AS fracao_votos_onde_mandou,
               CASE WHEN any_value(uf) <> 'DF' THEN
                   (sum(populacao) FILTER (WHERE emendas > 0) / sum(populacao))::DOUBLE END AS fracao_populacao_onde_mandou,
               CASE WHEN any_value(uf) <> 'DF' THEN
                   (sum(emendas) FILTER (WHERE na_base) / nullif(sum(emendas), 0))::DOUBLE END AS fracao_emendas_base,
               CASE WHEN any_value(uf) <> 'DF' THEN
                   (sum(populacao) FILTER (WHERE na_base) / sum(populacao))::DOUBLE END AS fracao_populacao_base
        FROM marcado
        GROUP BY casa, parlamentar_id, ano_eleicao
    """)
    print("Medianas por Casa e eleição (fora o DF; só quem já recebeu emenda paga no mandato):")
    con.sql("""
        SELECT casa, ano_eleicao, count(*) AS parlamentares,
               round(100 * median(fracao_votos_onde_mandou), 1) AS pct_votos_onde_mandou,
               round(100 * median(fracao_populacao_onde_mandou), 1) AS pct_populacao_onde_mandou,
               median(municipios_base) AS municipios_metade_dos_votos,
               round(100 * median(fracao_populacao_base), 1) AS pct_populacao_base,
               round(100 * median(fracao_emendas_base), 1) AS pct_emendas_base
        FROM medidas WHERE uf <> 'DF' AND emendas > 0
        GROUP BY 1, 2 ORDER BY 1, 2
    """).show(max_width=250)
    print("Conferência: a soma das emendas por município é a soma das emendas municipais no estado do parlamentar")
    con.sql("""
        WITH direto AS (
            SELECT e.casa, e.ano_eleicao, sum(m.valor) AS valor
            FROM eleito e JOIN emendas_mun m ON m.casa = e.casa AND m.parlamentar_id = e.parlamentar_id
                 AND m.mes >= e.inicio AND m.mes < e.fim AND m.codigo_ibge IS NOT NULL AND m.uf = e.uf
            GROUP BY 1, 2
        )
        SELECT d.casa, d.ano_eleicao, round(d.valor / 1e6, 1) AS direto_mi, round(sum(b.emendas) / 1e6, 1) AS base_mi
        FROM direto d JOIN base b USING (casa, ano_eleicao) GROUP BY d.casa, d.ano_eleicao, d.valor ORDER BY 1, 2
    """).show()


def main() -> None:
    con = duckdb.connect()
    if not carregar(con):
        raise SystemExit("Sem dados do TSE: rode coleta/tse.py antes")
    mandatos(con)
    votos_e_emendas(con)
    medidas(con)
    con.sql(f"COPY medidas TO '{PAINEL}/base_eleitoral.parquet' (FORMAT parquet)")
    con.sql(f"""
        COPY (SELECT casa, parlamentar_id, ano_eleicao, inicio, fim, uf, codigo_ibge, votos, emendas
              FROM base WHERE votos > 0 OR emendas > 0)
        TO '{PAINEL}/base_eleitoral_municipio.parquet' (FORMAT parquet)
    """)
    print("Gravado: base_eleitoral.parquet, base_eleitoral_municipio.parquet")


if __name__ == "__main__":
    main()
