"""Fundo eleitoral, emendas e votos: deputados federais nas eleições de 2018, 2022 e 2026.

Perguntas (todas de associação, não de causa):
1. Quem recebe mais fundo eleitoral (FEFC, o "Fundo Especial" do TSE) se elege mais?
2. Quem já era deputado e tentou a reeleição: quanto tinha entre emendas pagas no
   mandato e fundo eleitoral na campanha, e quanto isso se associa a ser reeleito?
3. Onde estão os votos: os municípios que receberam emendas do deputado deram
   mais votos a ele?

Entrada:
    data/raw/tse/{ano}/candidatos.parquet, votos.parquet, receitas.parquet  (coleta/tse.py)
    data/parquet/camara/deputados_cadastro.parquet, deputados_legislaturas.parquet
    data/parquet/painel/emendas_parlamentar.parquet, emendas_municipio_parlamentar.parquet
    data/parquet/ibge/populacao_municipio.parquet
Saída (data/parquet/painel):
    eleicoes_candidatos.parquet    um por candidato a deputado federal e eleição
    eleicoes_municipio.parquet     votos de quem tentou a reeleição, por município, com as emendas que mandou para lá

Como rodar:
    uv run python -m transform.fundo_eleitoral
"""

import json
import math
from pathlib import Path

import duckdb
import pyfixest as pf

from transform.municipios import CHAVE, cadastro, ligar

TSE = Path("data/raw/tse")
CAMARA = Path("data/parquet/camara")
PAINEL = Path("data/parquet/painel")
# Eleição -> legislatura que terminava e mandato presidencial em que as emendas foram pagas.
ELEICOES = {2018: (55, None), 2022: (56, "bolsonaro-2019"), 2026: (57, "lula-2023")}
ELEITO = "resultado IN ('ELEITO POR QP', 'ELEITO POR MÉDIA', 'ELEITO')"


def coeficientes(tabela) -> dict:
    """Tabela do pyfixest -> dicionário simples (NaN vira None, para o JSON)."""
    def numero(x: float) -> float | None:
        return None if math.isnan(x) else float(x)
    return {v: {"estimativa": numero(r["Estimate"]), "erro_padrao": numero(r["Std. Error"]),
                "p": numero(r["Pr(>|t|)"])} for v, r in tabela.iterrows()}


def carregar(con: duckdb.DuckDBPyConnection) -> list[int]:
    anos = [a for a in ELEICOES if (TSE / str(a) / "candidatos.parquet").exists()]
    partes = []
    for ano in anos:
        p = TSE / str(ano)
        partes.append(f"""
            SELECT {ano} AS ano, c.*,
                   coalesce(v.votos, 0) AS votos,
                   coalesce(r.fefc, 0) AS fefc,
                   coalesce(r.fundo_partidario, 0) AS fundo_partidario,
                   coalesce(r.receita, 0) AS receita
            FROM '{p}/candidatos.parquet' c
            LEFT JOIN (SELECT sq_candidato, sum(votos) AS votos FROM '{p}/votos.parquet' GROUP BY 1) v
                   USING (sq_candidato)
            LEFT JOIN (
                SELECT sq_candidato,
                       sum(valor) FILTER (WHERE fonte ILIKE 'FUNDO ESPECIAL') AS fefc,
                       sum(valor) FILTER (WHERE fonte ILIKE 'FUNDO PARTID%') AS fundo_partidario,
                       sum(valor) AS receita
                FROM '{p}/receitas.parquet' GROUP BY 1
            ) r USING (sq_candidato)
        """)
    con.sql("CREATE OR REPLACE TABLE cand AS " + " UNION ALL BY NAME ".join(partes))
    # Quem era deputado na legislatura que terminava. A ligação com a candidatura é, nesta ordem:
    # pelo CPF (quando a Câmara publica), pelo nome civil no mesmo estado, pelo nome de urna
    # no mesmo estado. Cada candidatura fica com uma ligação só, e cada deputado com uma candidatura só.
    legislaturas = ", ".join(f"({a}, {leg}, {repr(gov) if gov else 'NULL'})" for a, (leg, gov) in ELEICOES.items())
    chave = CHAVE.format
    con.sql(f"""
        CREATE OR REPLACE TABLE deputados AS
        SELECT DISTINCT e.ano, l.id::BIGINT AS deputado_id, l.siglaUf AS uf, e.governo,
               nullif(lpad(regexp_replace(coalesce(c.cpf::VARCHAR, ''), '\\D', '', 'g'), 11, '0'), '00000000000') AS cpf,
               {chave('l.nome')} AS chave_nome, {chave('c.nomeCivil')} AS chave_civil
        FROM '{CAMARA}/deputados_legislaturas.parquet' l
        JOIN (VALUES {legislaturas}) e(ano, legislatura, governo) ON e.legislatura = l.idLegislatura
        LEFT JOIN '{CAMARA}/deputados_cadastro.parquet' c
               ON regexp_extract(c.uri, '(\\d+)$', 1)::BIGINT = l.id::BIGINT
    """)
    con.sql(f"""
        CREATE OR REPLACE TABLE ligacao AS
        WITH candidatos AS (
            SELECT ano, sq_candidato, uf,
                   nullif(lpad(regexp_replace(coalesce(cpf, ''), '\\D', '', 'g'), 11, '0'), '00000000000') AS cpf,
                   {chave('nome')} AS chave_civil, {chave('nome_urna')} AS chave_urna
            FROM cand
        ),
        possiveis AS (
            SELECT c.ano, c.sq_candidato, d.deputado_id, d.governo, 1 AS prioridade, 'cpf' AS metodo
            FROM candidatos c JOIN deputados d ON d.ano = c.ano AND d.cpf = c.cpf AND length(c.cpf) = 11
            UNION ALL
            SELECT c.ano, c.sq_candidato, d.deputado_id, d.governo, 2, 'nome civil'
            FROM candidatos c JOIN deputados d ON d.ano = c.ano AND d.uf = c.uf AND d.chave_civil = c.chave_civil
            UNION ALL
            SELECT c.ano, c.sq_candidato, d.deputado_id, d.governo, 3, 'nome de urna'
            FROM candidatos c JOIN deputados d ON d.ano = c.ano AND d.uf = c.uf AND d.chave_nome = c.chave_urna
        ),
        melhor AS (
            SELECT * FROM possiveis
            QUALIFY row_number() OVER (PARTITION BY ano, sq_candidato ORDER BY prioridade) = 1
                AND count(DISTINCT deputado_id) OVER (PARTITION BY ano, sq_candidato, prioridade) = 1
        )
        SELECT * FROM melhor
        QUALIFY count(*) OVER (PARTITION BY ano, deputado_id) = 1
    """)
    con.sql(f"""
        CREATE OR REPLACE TABLE cand AS
        SELECT c.*, {ELEITO} AS eleito, d.deputado_id, d.deputado_id IS NOT NULL AS deputado_no_mandato,
               coalesce(e.total_pago, 0) AS emendas_mandato
        FROM cand c
        LEFT JOIN ligacao d ON d.ano = c.ano AND d.sq_candidato = c.sq_candidato
        LEFT JOIN (
            SELECT parlamentar_id, governo, sum(total_pago) AS total_pago
            FROM '{PAINEL}/emendas_parlamentar.parquet' WHERE casa = 'camara' GROUP BY 1, 2
        ) e ON e.parlamentar_id = d.deputado_id AND lower(e.governo) = d.governo
    """)
    return anos


def resumo(con: duckdb.DuckDBPyConnection) -> None:
    print("\n=== Candidatos a deputado federal, por eleição ===")
    con.sql("""
        SELECT ano, count(*) AS candidatos, count(*) FILTER (WHERE votos > 0) AS com_votos,
               count(*) FILTER (WHERE eleito) AS eleitos,
               count(*) FILTER (WHERE deputado_no_mandato) AS deputados_concorrendo,
               count(*) FILTER (WHERE deputado_no_mandato AND eleito) AS reeleitos,
               round(sum(fefc) / 1e6, 1) AS fefc_mi,
               round(100 * sum(fefc) FILTER (WHERE eleito) / nullif(sum(fefc), 0), 1) AS pct_fefc_para_eleitos,
               round(100 * sum(fefc) / nullif(sum(receita), 0), 1) AS pct_fefc_na_receita
        FROM cand GROUP BY 1 ORDER BY 1
    """).show()
    print("Conferência: eleitos devem ser 513; deputados da legislatura ligados a uma candidatura a deputado federal:")
    con.sql("""
        SELECT d.ano, count(DISTINCT d.deputado_id) AS deputados_na_legislatura,
               count(DISTINCT l.deputado_id) AS ligados,
               count(DISTINCT l.deputado_id) FILTER (WHERE l.metodo = 'cpf') AS pelo_cpf,
               count(DISTINCT l.deputado_id) FILTER (WHERE l.metodo = 'nome civil') AS pelo_nome_civil,
               count(DISTINCT l.deputado_id) FILTER (WHERE l.metodo = 'nome de urna') AS pelo_nome_de_urna
        FROM deputados d LEFT JOIN ligacao l USING (ano, deputado_id)
        GROUP BY 1 ORDER BY 1
    """).show()

    print("\n=== Taxa de eleição por faixa de fundo eleitoral (quintis dentro do estado, só quem teve voto) ===")
    con.sql("""
        WITH base AS (
            SELECT *, ntile(5) OVER (PARTITION BY ano, uf ORDER BY fefc) AS quintil
            FROM cand WHERE votos > 0
        )
        SELECT ano, quintil, count(*) AS candidatos,
               round(median(fefc) / 1e3, 0) AS fefc_mediano_mil,
               round(100 * avg(eleito::INT), 1) AS pct_eleitos
        FROM base GROUP BY 1, 2 ORDER BY 1, 2
    """).show()

    print("\n=== Eleitos com pouco ou nenhum fundo eleitoral ===")
    con.sql("""
        SELECT ano, count(*) FILTER (WHERE eleito AND fefc = 0) AS eleitos_sem_fefc,
               count(*) FILTER (WHERE eleito AND fefc < 100000) AS eleitos_menos_100mil,
               round(median(fefc) FILTER (WHERE eleito) / 1e3, 0) AS mediana_eleitos_mil,
               round(median(fefc) FILTER (WHERE NOT eleito AND votos > 0) / 1e3, 0) AS mediana_nao_eleitos_mil,
               round(sum(fefc) FILTER (WHERE eleito) / sum(votos) FILTER (WHERE eleito), 2) AS fefc_por_voto_eleitos
        FROM cand GROUP BY 1 ORDER BY 1
    """).show()

    print("\n=== Quem tentou a reeleição: emendas no mandato + fundo eleitoral ===")
    con.sql("""
        WITH base AS (
            SELECT *, emendas_mandato + fefc AS recursos,
                   ntile(4) OVER (PARTITION BY ano ORDER BY emendas_mandato + fefc) AS quartil
            FROM cand WHERE deputado_no_mandato AND ano > 2018
        )
        SELECT ano, quartil, count(*) AS deputados,
               round(median(emendas_mandato) / 1e6, 1) AS emendas_mediana_mi,
               round(median(fefc) / 1e6, 2) AS fefc_mediana_mi,
               round(median(recursos) / 1e6, 1) AS recursos_mediana_mi,
               round(100 * avg(eleito::INT), 1) AS pct_reeleitos
        FROM base GROUP BY 1, 2 ORDER BY 1, 2
    """).show()


def modelos(con: duckdb.DuckDBPyConnection) -> dict:
    """Modelos lineares de probabilidade, com efeitos fixos de estado e partido por eleição."""
    dados = con.sql("""
        SELECT ano, uf, partido, eleito::INT AS eleito, deputado_no_mandato::INT AS no_mandato,
               fefc / 1e6 AS fefc_mi, emendas_mandato / 1e6 AS emendas_mi,
               ln(1 + fefc) AS log_fefc, ln(1 + emendas_mandato) AS log_emendas,
               ano || '-' || uf AS ano_uf, ano || '-' || partido AS ano_partido
        FROM cand WHERE votos > 0
    """).df()
    resultados = {}
    especificacoes = {
        "todos: eleito ~ fefc (R$ mi) + no_mandato": (
            "eleito ~ fefc_mi + no_mandato | ano_uf + ano_partido", dados),
        "todos: eleito ~ log(fefc) + no_mandato": (
            "eleito ~ log_fefc + no_mandato | ano_uf + ano_partido", dados),
        "reeleição: eleito ~ emendas (R$ mi) + fefc (R$ mi)": (
            "eleito ~ emendas_mi + fefc_mi | ano_uf + ano_partido",
            dados[(dados.no_mandato == 1) & (dados.ano > 2018)]),
        "reeleição: eleito ~ log(emendas) + log(fefc)": (
            "eleito ~ log_emendas + log_fefc | ano_uf + ano_partido",
            dados[(dados.no_mandato == 1) & (dados.ano > 2018)]),
    }
    print("\n=== Modelos (probabilidade de se eleger; erro-padrão agrupado por partido e eleição) ===")
    for nome, (formula, base) in especificacoes.items():
        if len(base) < 50:
            print(f"{nome}: poucos casos ({len(base)})")
            continue
        tabela = pf.feols(formula, data=base, vcov={"CRV1": "ano_partido"}).tidy()
        print(f"\n{nome} (n = {len(base)})")
        print(tabela[["Estimate", "Std. Error", "Pr(>|t|)", "2.5%", "97.5%"]].round(4).to_string())
        resultados[nome] = {"n": len(base), "coeficientes": coeficientes(tabela)}
    return resultados


def regional(con: duckdb.DuckDBPyConnection) -> dict:
    """Votos de quem tentou a reeleição em cada município do seu estado, com as emendas que mandou para lá."""
    partes = []
    for ano, (_, governo) in ELEICOES.items():
        if governo and (TSE / str(ano) / "votos.parquet").exists():
            partes.append(f"SELECT {ano} AS ano, * FROM '{TSE / str(ano)}/votos.parquet'")
    if not partes:
        return {}
    con.sql("CREATE OR REPLACE TABLE votos_mun AS " + " UNION ALL BY NAME ".join(partes))
    cadastro(con)
    ligar(con, "votos_mun")
    print("\n=== Ligação dos municípios do TSE ao IBGE ===")
    con.sql("""
        SELECT ano, round(100 * sum(votos) FILTER (WHERE codigo_ibge IS NOT NULL) / sum(votos), 3) AS pct_votos_ligados,
               count(DISTINCT (uf, municipio)) FILTER (WHERE codigo_ibge IS NULL) AS nomes_sem_ligacao
        FROM votos_mun GROUP BY 1 ORDER BY 1
    """).show()
    con.sql("""
        SELECT ano, uf, municipio, sum(votos) AS votos FROM votos_mun WHERE codigo_ibge IS NULL
        GROUP BY 1, 2, 3 ORDER BY 4 DESC LIMIT 15
    """).show()
    governos = ", ".join(f"({a}, '{g}')" for a, (_, g) in ELEICOES.items() if g)
    # Para cada deputado que tentou a reeleição: todos os municípios do estado dele (com ou sem voto).
    con.sql(f"""
        CREATE OR REPLACE TABLE regiao AS
        WITH dep AS (
            SELECT ano, sq_candidato, deputado_id, uf, eleito, votos AS votos_total, fefc
            FROM cand WHERE deputado_no_mandato AND ano > 2018
        ),
        emendas AS (
            SELECT g.ano, e.parlamentar_id, e.codigo_ibge, sum(e.total) AS emendas
            FROM '{PAINEL}/emendas_municipio_parlamentar.parquet' e
            JOIN (VALUES {governos}) g(ano, governo) ON lower(e.governo) = g.governo
            WHERE e.casa = 'camara'
            GROUP BY 1, 2, 3
        ),
        votos AS (
            SELECT ano, sq_candidato, codigo_ibge, sum(votos) AS votos
            FROM votos_mun WHERE codigo_ibge IS NOT NULL GROUP BY 1, 2, 3
        )
        SELECT d.ano, d.sq_candidato, d.deputado_id, d.eleito, m.codigo_ibge, m.uf,
               coalesce(v.votos, 0) AS votos, coalesce(e.emendas, 0) AS emendas,
               m.populacao, d.votos_total
        FROM dep d
        JOIN cadastro m ON m.uf = d.uf
        LEFT JOIN votos v ON v.ano = d.ano AND v.sq_candidato = d.sq_candidato AND v.codigo_ibge = m.codigo_ibge
        LEFT JOIN emendas e ON e.ano = d.ano AND e.parlamentar_id = d.deputado_id AND e.codigo_ibge = m.codigo_ibge
    """)
    print("\n=== Onde estão os votos de quem tentou a reeleição (fora o DF, que é um município só) ===")
    con.sql("""
        WITH por_dep AS (
            SELECT ano, sq_candidato,
                   sum(votos) FILTER (WHERE emendas > 0) / nullif(sum(votos), 0) AS pct_votos_onde_mandou,
                   sum(populacao) FILTER (WHERE emendas > 0) / sum(populacao) AS pct_populacao_onde_mandou,
                   count(*) FILTER (WHERE emendas > 0) AS municipios_com_emenda
            FROM regiao WHERE uf <> 'DF' GROUP BY 1, 2
        )
        SELECT ano, count(*) AS deputados,
               round(100 * median(pct_votos_onde_mandou), 1) AS mediana_pct_votos_onde_mandou,
               round(100 * median(pct_populacao_onde_mandou), 1) AS mediana_pct_populacao_onde_mandou,
               round(median(municipios_com_emenda), 0) AS mediana_municipios_com_emenda
        FROM por_dep GROUP BY 1 ORDER BY 1
    """).show()
    dados = con.sql("""
        SELECT ano || '-' || sq_candidato AS candidato, ano || '-' || codigo_ibge AS municipio,
               ln(1 + votos) AS log_votos, ln(1 + emendas) AS log_emendas,
               (emendas > 0)::INT AS recebeu, emendas / 1e6 AS emendas_mi
        FROM regiao WHERE uf <> 'DF'
    """).df()
    resultado = {}
    if dados.empty:
        print("Sem deputados ligados: modelo regional não rodou")
        return resultado
    print("Modelo: votos no município ~ emendas do deputado para o município | deputado + município")
    for nome, formula in {
        "log(votos) ~ log(emendas)": "log_votos ~ log_emendas | candidato + municipio",
        "log(votos) ~ recebeu emenda": "log_votos ~ recebeu | candidato + municipio",
    }.items():
        tabela = pf.feols(formula, data=dados, vcov={"CRV1": "candidato"}).tidy()
        print(f"\n{nome} (n = {len(dados)})")
        print(tabela[["Estimate", "Std. Error", "Pr(>|t|)", "2.5%", "97.5%"]].round(4).to_string())
        resultado[nome] = {"n": len(dados), "coeficientes": coeficientes(tabela)}
    con.sql(f"""
        COPY (SELECT * FROM regiao WHERE votos > 0 OR emendas > 0)
        TO '{PAINEL}/eleicoes_municipio.parquet' (FORMAT parquet)
    """)
    return resultado


def main() -> None:
    con = duckdb.connect()
    anos = carregar(con)
    if not anos:
        raise SystemExit("Sem dados do TSE: rode coleta/tse.py antes")
    resumo(con)
    resultados = {"modelos": modelos(con), "regional": regional(con)}
    con.sql(f"""
        COPY (SELECT ano, sq_candidato, uf, nome_urna, partido, resultado, eleito, votos, fefc,
                     fundo_partidario, receita, deputado_no_mandato, deputado_id, emendas_mandato
              FROM cand) TO '{PAINEL}/eleicoes_candidatos.parquet' (FORMAT parquet)
    """)
    (PAINEL / "eleicoes_modelos.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=1)
    )
    print("\nGravado: eleicoes_candidatos.parquet, eleicoes_municipio.parquet, eleicoes_modelos.json")


if __name__ == "__main__":
    main()
