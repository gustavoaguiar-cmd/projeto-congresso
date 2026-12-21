"""Fundo eleitoral, emendas e votos: deputados federais nas eleições de 2018, 2022 e 2026.

Perguntas (todas de associação, não de causa):
1. Quem recebe mais fundo eleitoral (FEFC, o "Fundo Especial" do TSE) se elege mais?
2. Quem já era deputado e tentou a reeleição: quanto tinha entre emendas pagas no
   mandato e fundo eleitoral na campanha, e quanto isso se associa a ser reeleito?
3. Onde estão os votos: os municípios que receberam emendas do deputado deram
   mais votos a ele?

As emendas de cada mandato são as pagas do começo da legislatura (fevereiro) até
o mês anterior à eleição. Para 2018, os pagamentos do Portal começam praticamente
em 2016: o primeiro ano do mandato (2015) fica de fora.

Entrada:
    data/raw/tse/{ano}/candidatos.parquet, votos.parquet, receitas.parquet  (coleta/tse.py)
    data/parquet/camara/deputados_cadastro.parquet, deputados_legislaturas.parquet
    data/parquet/painel/emendas_parlamentar_mes.parquet                     (transform/emendas.py)
    data/parquet/ibge/populacao_municipio.parquet
Saída (data/parquet/painel):
    eleicoes_candidatos.parquet    um por candidato a deputado federal e eleição
    eleicoes_municipio.parquet     de quem tentou a reeleição: votos e emendas em cada município do estado
    eleicoes_modelos.json          coeficientes dos modelos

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
# Eleição -> legislatura que terminava, legislatura que começava e janela das emendas do mandato.
ELEICOES = {
    2018: {"saindo": 55, "entrando": 56, "inicio": "2015-02-01", "fim": "2018-10-01"},
    2022: {"saindo": 56, "entrando": 57, "inicio": "2019-02-01", "fim": "2022-10-01"},
    2026: {"saindo": 57, "entrando": 58, "inicio": "2023-02-01", "fim": "2026-10-01"},
}
ELEITO = "resultado IN ('ELEITO POR QP', 'ELEITO POR MÉDIA', 'ELEITO')"
COLUNAS_MODELO = ["Estimate", "Std. Error", "Pr(>|t|)", "2.5%", "97.5%"]


def coeficientes(tabela) -> dict:
    """Tabela do pyfixest -> dicionário simples (NaN vira None, para o JSON)."""
    def numero(x: float) -> float | None:
        return None if math.isnan(x) else float(x)
    return {v: {"estimativa": numero(r["Estimate"]), "erro_padrao": numero(r["Std. Error"]), "p": numero(r["Pr(>|t|)"]),
                "ic_baixo": numero(r["2.5%"]), "ic_alto": numero(r["97.5%"])} for v, r in tabela.iterrows()}


def ligar_deputados(con: duckdb.DuckDBPyConnection, pares: list[tuple[int, int]], saida: str) -> None:
    """Liga candidaturas de cada eleição a deputados de uma legislatura.

    Ordem: CPF (quando a Câmara publica), nome civil no mesmo estado, nome de urna
    no mesmo estado. Cada candidatura fica com uma ligação só, e cada deputado com
    uma candidatura só; o que for ambíguo fica sem ligação.
    """
    valores = ", ".join(f"({a}, {leg})" for a, leg in pares)
    chave = CHAVE.format
    cpf = "nullif(lpad(regexp_replace(coalesce({}, ''), '\\D', '', 'g'), 11, '0'), '00000000000')"
    con.sql(f"""
        CREATE OR REPLACE TABLE {saida}_deputados AS
        SELECT DISTINCT e.ano, l.id::BIGINT AS deputado_id, l.siglaUf AS uf,
               {cpf.format('c.cpf::VARCHAR')} AS cpf,
               {chave('l.nome')} AS chave_nome, {chave('c.nomeCivil')} AS chave_civil
        FROM '{CAMARA}/deputados_legislaturas.parquet' l
        JOIN (VALUES {valores}) e(ano, legislatura) ON e.legislatura = l.idLegislatura
        LEFT JOIN '{CAMARA}/deputados_cadastro.parquet' c
               ON regexp_extract(c.uri, '(\\d+)$', 1)::BIGINT = l.id::BIGINT
    """)
    con.sql(f"""
        CREATE OR REPLACE TABLE {saida} AS
        WITH candidatos AS (
            SELECT ano, sq_candidato, uf, {cpf.format('cpf')} AS cpf,
                   {chave('nome')} AS chave_civil, {chave('nome_urna')} AS chave_urna
            FROM cand
        ),
        possiveis AS (
            SELECT c.ano, c.sq_candidato, d.deputado_id, 1 AS prioridade, 'cpf' AS metodo
            FROM candidatos c JOIN {saida}_deputados d ON d.ano = c.ano AND d.cpf = c.cpf
            UNION ALL
            SELECT c.ano, c.sq_candidato, d.deputado_id, 2, 'nome civil'
            FROM candidatos c JOIN {saida}_deputados d
                 ON d.ano = c.ano AND d.uf = c.uf AND d.chave_civil = c.chave_civil
            UNION ALL
            SELECT c.ano, c.sq_candidato, d.deputado_id, 3, 'nome de urna'
            FROM candidatos c JOIN {saida}_deputados d
                 ON d.ano = c.ano AND d.uf = c.uf AND d.chave_nome = c.chave_urna
        ),
        melhor AS (
            SELECT * FROM possiveis
            QUALIFY count(DISTINCT deputado_id) OVER (PARTITION BY ano, sq_candidato, prioridade) = 1
        ),
        uma AS (
            SELECT * FROM melhor
            QUALIFY row_number() OVER (PARTITION BY ano, sq_candidato ORDER BY prioridade) = 1
        )
        SELECT * FROM uma
        QUALIFY count(*) OVER (PARTITION BY ano, deputado_id) = 1
    """)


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
    # Quem era deputado na legislatura que terminava (tentou a reeleição) e quem se elegeu
    # para a seguinte (para saber, quatro anos depois, quem era titular eleito).
    ligar_deputados(con, [(a, e["saindo"]) for a, e in ELEICOES.items()], "ligacao")
    ligar_deputados(con, [(a, e["entrando"]) for a, e in ELEICOES.items()], "ligacao_eleitos")
    janelas = ", ".join(f"({a}, DATE '{e['inicio']}', DATE '{e['fim']}')" for a, e in ELEICOES.items())
    con.sql(f"""
        CREATE OR REPLACE TABLE janelas AS SELECT * FROM (VALUES {janelas}) t(ano, inicio, fim)
    """)
    con.sql(f"""
        CREATE OR REPLACE TABLE cand AS
        WITH emendas AS (
            SELECT j.ano, m.parlamentar_id, sum(m.valor) AS valor
            FROM '{PAINEL}/emendas_parlamentar_mes.parquet' m
            JOIN janelas j ON m.mes >= j.inicio AND m.mes < j.fim
            WHERE m.casa = 'camara'
            GROUP BY 1, 2
        ),
        titulares AS (
            -- Eleito na eleição anterior e ligado a um deputado da legislatura que agora termina.
            SELECT l.ano + 4 AS ano, l.deputado_id
            FROM ligacao_eleitos l JOIN cand c USING (ano, sq_candidato)
            WHERE c.{ELEITO}
        )
        SELECT c.*, c.{ELEITO} AS eleito, d.deputado_id, d.deputado_id IS NOT NULL AS deputado_no_mandato,
               t.deputado_id IS NOT NULL AS titular_eleito,
               coalesce(e.valor, 0) AS emendas_mandato
        FROM cand c
        LEFT JOIN ligacao d ON d.ano = c.ano AND d.sq_candidato = c.sq_candidato
        LEFT JOIN titulares t ON t.ano = c.ano AND t.deputado_id = d.deputado_id
        LEFT JOIN emendas e ON e.ano = c.ano AND e.parlamentar_id = d.deputado_id
    """)
    return anos


def resumo(con: duckdb.DuckDBPyConnection) -> None:
    print("\n=== Candidatos a deputado federal, por eleição ===")
    con.sql("""
        SELECT ano, count(*) AS candidatos, count(*) FILTER (WHERE votos > 0) AS com_votos,
               count(*) FILTER (WHERE eleito) AS eleitos,
               count(*) FILTER (WHERE deputado_no_mandato) AS deputados_concorrendo,
               count(*) FILTER (WHERE deputado_no_mandato AND eleito) AS reeleitos,
               count(*) FILTER (WHERE titular_eleito) AS titulares_concorrendo,
               round(sum(fefc) / 1e6, 1) AS fefc_mi,
               round(100 * sum(fefc) FILTER (WHERE eleito) / nullif(sum(fefc), 0), 1) AS pct_fefc_eleitos,
               round(100 * sum(fefc) / nullif(sum(receita), 0), 1) AS pct_fefc_receita
        FROM cand GROUP BY 1 ORDER BY 1
    """).show(max_width=250)
    print("Conferência: deputados de cada legislatura ligados a uma candidatura a deputado federal:")
    for tabela in ("ligacao", "ligacao_eleitos"):
        con.sql(f"""
            SELECT '{tabela}' AS tabela, d.ano, count(DISTINCT d.deputado_id) AS deputados,
                   count(DISTINCT l.deputado_id) AS ligados,
                   count(DISTINCT l.deputado_id) FILTER (WHERE l.metodo = 'cpf') AS cpf,
                   count(DISTINCT l.deputado_id) FILTER (WHERE l.metodo = 'nome civil') AS nome_civil,
                   count(DISTINCT l.deputado_id) FILTER (WHERE l.metodo = 'nome de urna') AS nome_urna
            FROM {tabela}_deputados d LEFT JOIN {tabela} l USING (ano, deputado_id)
            GROUP BY 1, 2 ORDER BY 2
        """).show()
    print("Eleitos ligados a um deputado da legislatura seguinte (devem ser quase 513):")
    con.sql("""
        SELECT c.ano, count(*) AS eleitos, count(l.deputado_id) AS ligados
        FROM cand c LEFT JOIN ligacao_eleitos l USING (ano, sq_candidato)
        WHERE c.eleito GROUP BY 1 ORDER BY 1
    """).show()

    print("\n=== Taxa de eleição por faixa de fundo eleitoral (quintis dentro do estado, só quem teve voto) ===")
    con.sql("""
        WITH base AS (
            SELECT *, ntile(5) OVER (PARTITION BY ano, uf ORDER BY fefc, sq_candidato) AS quintil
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
    """).show(max_width=250)

    print("\n=== Quem tentou a reeleição: emendas no mandato + fundo eleitoral (quartis por eleição) ===")
    con.sql("""
        WITH base AS (
            SELECT *, emendas_mandato + fefc AS recursos,
                   ntile(4) OVER (PARTITION BY ano ORDER BY emendas_mandato + fefc, sq_candidato) AS quartil
            FROM cand WHERE deputado_no_mandato
        )
        SELECT ano, quartil, count(*) AS deputados,
               round(median(emendas_mandato) / 1e6, 1) AS emendas_mediana_mi,
               round(median(fefc) / 1e6, 2) AS fefc_mediana_mi,
               round(median(recursos) / 1e6, 1) AS recursos_mediana_mi,
               round(100 * avg(eleito::INT), 1) AS pct_reeleitos,
               round(100 * avg(titular_eleito::INT), 1) AS pct_titulares
        FROM base GROUP BY 1, 2 ORDER BY 1, 2
    """).show(max_width=250)


def modelos(con: duckdb.DuckDBPyConnection) -> dict:
    """Modelos lineares de probabilidade, com efeitos fixos de estado e partido em cada eleição."""
    dados = con.sql("""
        SELECT ano, uf, partido, eleito::INT AS eleito, deputado_no_mandato::INT AS no_mandato,
               titular_eleito::INT AS titular, fefc / 1e6 AS fefc_mi, emendas_mandato / 1e6 AS emendas_mi,
               ln(1 + fefc) AS log_fefc, ln(1 + emendas_mandato) AS log_emendas,
               ano || '-' || uf AS ano_uf, ano || '-' || partido AS ano_partido
        FROM cand WHERE votos > 0
    """).df()
    reeleicao = dados[dados.no_mandato == 1]
    especificacoes = {
        "todos": ("eleito ~ fefc_mi + no_mandato | ano_uf + ano_partido", dados),
        "todos_log": ("eleito ~ log_fefc + no_mandato | ano_uf + ano_partido", dados),
        **{f"reeleicao_{a}": ("eleito ~ emendas_mi + fefc_mi | ano_uf + ano_partido", reeleicao[reeleicao.ano == a])
           for a in ELEICOES},
        # Só quem foi eleito titular na eleição anterior: tira o efeito de suplentes que ficaram pouco
        # tempo no mandato (menos emendas e menos chance de se reeleger).
        "reeleicao_titulares": ("eleito ~ emendas_mi + fefc_mi | ano_uf + ano_partido",
                                reeleicao[(reeleicao.titular == 1) & (reeleicao.ano > 2018)]),
        "reeleicao_titulares_log": ("eleito ~ log_emendas + log_fefc | ano_uf + ano_partido",
                                    reeleicao[(reeleicao.titular == 1) & (reeleicao.ano > 2018)]),
    }
    resultados = {}
    print("\n=== Modelos (probabilidade de se eleger; erro-padrão agrupado por partido em cada eleição) ===")
    for nome, (formula, base) in especificacoes.items():
        if len(base) < 50:
            print(f"{nome}: poucos casos ({len(base)})")
            continue
        tabela = pf.feols(formula, data=base, vcov={"CRV1": "ano_partido"}).tidy()
        print(f"\n{nome}: {formula} (n = {len(base)}, eleitos {int(base.eleito.sum())})")
        print(tabela[COLUNAS_MODELO].round(4).to_string())
        resultados[nome] = {"formula": formula, "n": len(base), "eleitos": int(base.eleito.sum()),
                            "coeficientes": coeficientes(tabela)}
    return resultados


def regional(con: duckdb.DuckDBPyConnection) -> dict:
    """Votos de quem tentou a reeleição em cada município do seu estado, com as emendas que mandou para lá."""
    partes = [f"SELECT {a} AS ano, * FROM '{TSE / str(a)}/votos.parquet'"
              for a in ELEICOES if (TSE / str(a) / "votos.parquet").exists()]
    con.sql("CREATE OR REPLACE TABLE votos_mun AS " + " UNION ALL BY NAME ".join(partes))
    con.sql(f"""
        CREATE OR REPLACE TABLE emendas_mun AS
        SELECT j.ano, m.parlamentar_id, m.uf, m.municipio, sum(m.valor) AS valor
        FROM '{PAINEL}/emendas_parlamentar_mes.parquet' m
        JOIN janelas j ON m.mes >= j.inicio AND m.mes < j.fim
        WHERE m.casa = 'camara' AND m.municipal
        GROUP BY 1, 2, 3, 4
    """)
    cadastro(con)
    ligar(con, "votos_mun")
    ligar(con, "emendas_mun")
    print("\n=== Ligação dos municípios ao IBGE ===")
    con.sql("""
        SELECT 'votos (TSE)' AS fonte, ano, round(100 * sum(votos) FILTER (WHERE codigo_ibge IS NOT NULL) / sum(votos), 3) AS pct_ligado
        FROM votos_mun GROUP BY 1, 2
        UNION ALL
        SELECT 'emendas (Portal)', ano, round(100 * sum(valor) FILTER (WHERE codigo_ibge IS NOT NULL) / sum(valor), 3)
        FROM emendas_mun GROUP BY 1, 2
        ORDER BY 1, 2
    """).show()
    con.sql("""
        SELECT ano, uf, municipio, sum(votos) AS votos FROM votos_mun WHERE codigo_ibge IS NULL
        GROUP BY 1, 2, 3 ORDER BY 4 DESC LIMIT 10
    """).show()
    # Para cada deputado que tentou a reeleição: todos os municípios do estado dele (com ou sem voto).
    con.sql("""
        CREATE OR REPLACE TABLE regiao AS
        WITH dep AS (
            SELECT ano, sq_candidato, deputado_id, uf, eleito, titular_eleito
            FROM cand WHERE deputado_no_mandato
        ),
        emendas AS (
            SELECT ano, parlamentar_id, codigo_ibge, sum(valor) AS emendas
            FROM emendas_mun WHERE codigo_ibge IS NOT NULL GROUP BY 1, 2, 3
        ),
        votos AS (
            SELECT ano, sq_candidato, codigo_ibge, sum(votos) AS votos
            FROM votos_mun WHERE codigo_ibge IS NOT NULL GROUP BY 1, 2, 3
        )
        SELECT d.ano, d.sq_candidato, d.deputado_id, d.eleito, d.titular_eleito, m.codigo_ibge, m.uf,
               coalesce(v.votos, 0) AS votos, coalesce(e.emendas, 0) AS emendas, m.populacao
        FROM dep d
        JOIN cadastro m ON m.uf = d.uf
        LEFT JOIN votos v ON v.ano = d.ano AND v.sq_candidato = d.sq_candidato AND v.codigo_ibge = m.codigo_ibge
        LEFT JOIN emendas e ON e.ano = d.ano AND e.parlamentar_id = d.deputado_id AND e.codigo_ibge = m.codigo_ibge
    """)
    print("\n=== Onde estão os votos de quem tentou a reeleição (fora o DF, que é um município só) ===")
    resumo_regional = con.sql("""
        WITH por_dep AS (
            SELECT ano, sq_candidato,
                   sum(votos) FILTER (WHERE emendas > 0) / nullif(sum(votos), 0) AS pct_votos,
                   sum(populacao) FILTER (WHERE emendas > 0) / sum(populacao) AS pct_populacao,
                   count(*) FILTER (WHERE emendas > 0) AS municipios
            FROM regiao WHERE uf <> 'DF' GROUP BY 1, 2
        )
        SELECT ano, count(*) AS deputados,
               round(100 * median(coalesce(pct_votos, 0)), 1) AS mediana_pct_votos_onde_mandou,
               round(100 * median(coalesce(pct_populacao, 0)), 1) AS mediana_pct_populacao_onde_mandou,
               median(municipios) AS mediana_municipios_com_emenda
        FROM por_dep GROUP BY 1 ORDER BY 1
    """)
    resumo_regional.show(max_width=250)
    dados = con.sql("""
        SELECT ano, ano || '-' || sq_candidato AS candidato, ano || '-' || codigo_ibge AS municipio,
               ln(1 + votos) AS log_votos, ln(1 + emendas) AS log_emendas, (emendas > 0)::INT AS recebeu
        FROM regiao WHERE uf <> 'DF'
    """).df()
    resultado = {"resumo": [dict(zip(resumo_regional.columns, linha, strict=True))
                            for linha in resumo_regional.fetchall()]}
    if dados.empty:
        print("Sem deputados ligados: modelo regional não rodou")
        return resultado
    print("Modelo: votos no município ~ emendas do deputado para o município | deputado + município")
    for nome, formula in {
        "log_votos_log_emendas": "log_votos ~ log_emendas | candidato + municipio",
        "log_votos_recebeu": "log_votos ~ recebeu | candidato + municipio",
    }.items():
        tabela = pf.feols(formula, data=dados, vcov={"CRV1": "candidato"}).tidy()
        print(f"\n{nome}: {formula} (n = {len(dados)})")
        print(tabela[COLUNAS_MODELO].round(4).to_string())
        resultado[nome] = {"formula": formula, "n": len(dados), "coeficientes": coeficientes(tabela)}
    con.sql(f"""
        COPY (SELECT * EXCLUDE (populacao) FROM regiao WHERE votos > 0 OR emendas > 0)
        TO '{PAINEL}/eleicoes_municipio.parquet' (FORMAT parquet)
    """)
    return resultado


def main() -> None:
    con = duckdb.connect()
    if not carregar(con):
        raise SystemExit("Sem dados do TSE: rode coleta/tse.py antes")
    resumo(con)
    resultados = {"modelos": modelos(con), "regional": regional(con)}
    con.sql(f"""
        COPY (SELECT ano, sq_candidato, uf, nome_urna, partido, resultado, eleito, votos, fefc,
                     fundo_partidario, receita, deputado_no_mandato, titular_eleito, deputado_id, emendas_mandato
              FROM cand) TO '{PAINEL}/eleicoes_candidatos.parquet' (FORMAT parquet)
    """)
    (PAINEL / "eleicoes_modelos.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=1, default=str))
    print("\nGravado: eleicoes_candidatos.parquet, eleicoes_municipio.parquet, eleicoes_modelos.json")


if __name__ == "__main__":
    main()
