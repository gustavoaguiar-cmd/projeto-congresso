"""Monta as tabelas de análise da Câmara a partir dos Parquet brutos.

Saídas (em data/parquet/painel/):
    votacoes_plenario   uma linha por votação nominal do plenário, com o projeto votado
    votos_deputados     uma linha por deputado em cada votação: como votou e se seguiu o governo
    governismo          uma linha por deputado e governo: % de votos com o governo e mandatos

O assunto (tema) de cada projeto vem da classificação da própria Câmara
(arquivo proposicoesTemas), quando ele já foi baixado.

Como rodar:
    uv run python -m transform.painel
"""

from pathlib import Path

import duckdb

ORIGEM = "data/parquet/camara"
DESTINO = Path("data/parquet/painel")
GOVERNOS = "seeds/governos.csv"

# Mínimo de votos comparáveis para um deputado entrar nos rankings.
# Quem votou pouco (suplente por 1 mês, por exemplo) teria um % instável.
MINIMO_VOTOS = 50


def tabela(tema: str) -> str:
    """Lê todos os anos de um tema de uma vez."""
    return f"read_parquet('{ORIGEM}/{tema}-*.parquet', union_by_name=true)"


# Assunto de cada votação: os temas de todos os projetos envolvidos nela.
# Liga a votação ao projeto pelo endereço (URI) do projeto na API da Câmara.
CTE_TEMAS = f"""
temas AS (
    SELECT vp.idVotacao, string_agg(DISTINCT t.tema, ' · ' ORDER BY t.tema) AS temas
    FROM {tabela('votacoesProposicoes')} vp
    JOIN read_parquet('{ORIGEM}/temas-*.parquet', union_by_name=true) t
      ON t.uriProposicao = vp.proposicao_uri
    GROUP BY vp.idVotacao
),"""
CTE_SEM_TEMAS = """
temas AS (SELECT NULL::VARCHAR AS idVotacao, NULL::VARCHAR AS temas WHERE false),"""

# 1. Votações nominais do plenário, com o projeto votado e a orientação do governo.
SQL_VOTACOES = f"""
CREATE OR REPLACE TABLE votacoes_plenario AS
WITH {{temas}}
nominais AS (
    -- Só votações que têm votos individuais registrados (exclui as simbólicas).
    SELECT DISTINCT idVotacao FROM {tabela('votacoesVotos')}
),
projetos AS (
    -- Uma votação pode envolver mais de um projeto: juntamos os títulos num texto só.
    SELECT idVotacao,
           string_agg(DISTINCT proposicao_titulo, ' | ') AS projetos,
           -- Na votação de urgência entram o requerimento (REQ) e o projeto;
           -- o tipo e a ementa que interessam são os do projeto, não os do REQ.
           coalesce(any_value(proposicao_ementa) FILTER (WHERE proposicao_siglaTipo <> 'REQ'),
                    any_value(proposicao_ementa))        AS ementa,
           coalesce(any_value(proposicao_siglaTipo) FILTER (WHERE proposicao_siglaTipo <> 'REQ'),
                    any_value(proposicao_siglaTipo))     AS tipo_projeto
    FROM {tabela('votacoesProposicoes')}
    GROUP BY idVotacao
),
governo AS (
    -- Até 2022 a Câmara registrava a bancada do governo como "GOV.";
    -- de 2023 em diante, como "Governo". Aceitamos as duas grafias.
    SELECT idVotacao,
           first(orientacao ORDER BY siglaBancada = 'Governo' DESC) AS orient_governo
    FROM {tabela('votacoesOrientacoes')}
    WHERE siglaBancada IN ('Governo', 'GOV.') AND orientacao IS NOT NULL
    GROUP BY idVotacao
),
lider_governo AS (
    -- Quem era o Líder do Governo na Câmara em cada período.
    SELECT parlamentar.id AS deputado_id,
           dataInicio,
           coalesce(dataFim, DATE '2099-12-31') AS dataFim  -- sem fim = ainda no cargo
    FROM read_parquet('{ORIGEM}/lideres.parquet')
    WHERE bancada.nome = 'Governo na CD' AND titulo = 'Líder'
),
voto_do_lider AS (
    -- Como o líder do governo votou em cada votação (só Sim ou Não).
    SELECT vt.idVotacao,
           any_value(vt.voto)        AS voto_lider,
           any_value(vt.deputado_id) AS lider_id
    FROM {tabela('votacoesVotos')} vt
    JOIN {tabela('votacoes')} v ON v.id = vt.idVotacao
    JOIN lider_governo l
      ON l.deputado_id = vt.deputado_id AND v.data BETWEEN l.dataInicio AND l.dataFim
    WHERE vt.voto IN ('Sim', 'Não')
    GROUP BY vt.idVotacao
)
SELECT v.id AS idVotacao,
       v.data,
       v.descricao,
       v.aprovacao,
       v.votosSim,
       v.votosNao,
       p.projetos,
       p.ementa,
       p.tipo_projeto,
       -- Classificação pelo texto da descrição. É uma aproximação, revisável.
       CASE
           WHEN v.descricao ILIKE '%urgência%' THEN 'urgência'
           WHEN v.descricao ILIKE '%destaque%' THEN 'destaque'
           WHEN v.descricao ILIKE '%emenda%'   THEN 'emenda'
           WHEN v.descricao ILIKE '%requerimento%' THEN 'requerimento'
           ELSE 'mérito'
       END AS tipo_votacao,
       -- Orientação explícita quando existe; senão, o voto do líder do governo.
       coalesce(g.orient_governo, vl.voto_lider) AS orient_governo,
       CASE WHEN g.orient_governo IS NOT NULL THEN 'explícita'
            WHEN vl.voto_lider IS NOT NULL    THEN 'inferida: voto do líder do governo'
       END AS fonte_orientacao,
       vl.lider_id,
       t.temas,
       -- Qual governo estava no poder na data da votação.
       gv.mandato AS governo
FROM {tabela('votacoes')} v
JOIN nominais n ON n.idVotacao = v.id
LEFT JOIN projetos p ON p.idVotacao = v.id
LEFT JOIN governo g  ON g.idVotacao = v.id
LEFT JOIN voto_do_lider vl ON vl.idVotacao = v.id
LEFT JOIN temas t ON t.idVotacao = v.id
LEFT JOIN read_csv('{GOVERNOS}') gv
       ON v.data::DATE BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')
WHERE v.siglaOrgao = 'PLEN'
"""

# 2. Cada voto de cada deputado, comparado com a orientação do governo.
SQL_VOTOS = f"""
CREATE OR REPLACE TABLE votos_deputados AS
SELECT vp.idVotacao,
       vp.data,
       vp.projetos,
       vp.ementa,
       vp.tipo_votacao,
       vp.tipo_projeto,
       vp.temas,
       vp.governo,
       vt.deputado_id,
       vt.deputado_nome          AS nome,
       vt.deputado_siglaPartido  AS partido,
       vt.deputado_siglaUf       AS uf,
       vt.deputado_idLegislatura AS legislatura,
       vt.voto,
       vp.orient_governo,
       vp.fonte_orientacao,
       -- Classificação de cada voto em relação ao governo. Nada fica sem rótulo:
       -- assim fica claro POR QUE um voto não entra na conta do governismo.
       CASE
           WHEN vt.voto IS NULL                        THEN 'sem registro'
           WHEN vt.voto = 'Artigo 17'                  THEN 'presidiu a sessão'
           WHEN vp.orient_governo IS NULL              THEN 'governo não orientou'
           -- Quando a orientação foi inferida do voto do líder, o voto dele mesmo
           -- não pode contar: ele "seguiria" a si próprio.
           WHEN vp.fonte_orientacao LIKE 'inferida%' AND vt.deputado_id = vp.lider_id
                                                       THEN 'líder do governo (referência)'
           WHEN vp.orient_governo = 'Liberado'         THEN 'governo liberou'
           WHEN vt.voto = 'Abstenção'                  THEN 'absteve-se'
           WHEN vt.voto = vp.orient_governo            THEN 'seguiu'
           -- Obstruir é uma forma mais forte de votar Não.
           WHEN vt.voto = 'Obstrução' AND vp.orient_governo = 'Não' THEN 'seguiu'
           WHEN vt.voto = 'Não' AND vp.orient_governo = 'Obstrução' THEN 'seguiu'
           ELSE 'contrariou'
       END AS alinhamento
FROM {tabela('votacoesVotos')} vt
JOIN votacoes_plenario vp ON vp.idVotacao = vt.idVotacao
"""

# 2b. A coluna seguiu_governo (verdadeiro/falso) é derivada do rótulo acima:
#     só "seguiu" e "contrariou" contam; o resto fica NULL e é contado à parte.
SQL_SEGUIU = """
ALTER TABLE votos_deputados ADD COLUMN seguiu_governo BOOLEAN;
UPDATE votos_deputados SET seguiu_governo = CASE alinhamento
    WHEN 'seguiu' THEN true WHEN 'contrariou' THEN false END;
"""

# 3. Resumo por deputado e governo, com o número de mandatos desde 1983.
#    Separar por governo evita misturar quem foi base de um e oposição do outro.
SQL_GOVERNISMO = f"""
CREATE OR REPLACE TABLE governismo AS
WITH mandatos AS (
    SELECT id AS deputado_id, count(DISTINCT idLegislatura) AS mandatos_desde_1983
    FROM read_parquet('{ORIGEM}/deputados_legislaturas.parquet')
    GROUP BY id
),
periodo AS (
    -- Para cada deputado: quantas votações nominais houve enquanto ele votava.
    SELECT d.deputado_id, d.governo,
           (SELECT count(*) FROM votacoes_plenario vp
             WHERE vp.data BETWEEN d.inicio AND d.fim) AS votacoes_no_periodo
    FROM (SELECT deputado_id, governo, min(data) inicio, max(data) fim
          FROM votos_deputados GROUP BY 1, 2) d
)
SELECT v.deputado_id,
       any_value(v.nome)                         AS nome,
       -- O partido mais recente na legislatura (arg_max pega o valor da data maior).
       arg_max(v.partido, v.data)                AS partido,
       any_value(v.uf)                           AS uf,
       v.governo,
       arg_max(v.legislatura, v.data)            AS legislatura,
       count(*)                                  AS votos_registrados,
       count(v.seguiu_governo)                   AS votos_comparaveis,
       round(100 * avg(v.seguiu_governo::INT), 1) AS pct_com_governo,
       -- Contagem de cada situação que NÃO entra no percentual.
       count(*) FILTER (WHERE alinhamento = 'absteve-se')           AS abstencoes,
       count(*) FILTER (WHERE alinhamento = 'governo não orientou') AS sem_orientacao,
       count(*) FILTER (WHERE alinhamento = 'governo liberou')      AS liberadas,
       count(*) FILTER (WHERE alinhamento = 'presidiu a sessão')    AS presidiu,
       -- Presença aproximada: votos registrados ÷ votações nominais ocorridas
       -- entre o primeiro e o último voto dele na legislatura.
       round(100 * count(*) / any_value(p.votacoes_no_periodo), 1) AS pct_presenca,
       -- Aviso de amostra pequena: percentual instável, não deve entrar em ranking.
       count(v.seguiu_governo) < {MINIMO_VOTOS}  AS amostra_pequena,
       m.mandatos_desde_1983
FROM votos_deputados v
LEFT JOIN mandatos m USING (deputado_id)
LEFT JOIN periodo p USING (deputado_id, governo)
WHERE v.governo IS NOT NULL
GROUP BY v.deputado_id, v.governo, m.mandatos_desde_1983
"""


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()  # banco em memória: some quando o programa termina

    # Com os temas, se o arquivo existir e as colunas baterem; senão, sem eles.
    sql_votacoes = SQL_VOTACOES.replace("{temas}", CTE_TEMAS)
    if not list(Path(ORIGEM).glob("temas-*.parquet")):
        sql_votacoes = SQL_VOTACOES.replace("{temas}", CTE_SEM_TEMAS)
    try:
        con.sql(sql_votacoes)
    except duckdb.Error as erro:
        print(f"Aviso: temas não puderam ser ligados ({erro}). Seguindo sem eles.")
        con.sql(SQL_VOTACOES.replace("{temas}", CTE_SEM_TEMAS))

    for nome, sql in [("votacoes_plenario", None), ("votos_deputados", SQL_VOTOS), ("governismo", SQL_GOVERNISMO)]:
        if sql:
            con.sql(sql)
        if nome == "votos_deputados":
            con.sql(SQL_SEGUIU)
        con.sql(f"COPY {nome} TO '{DESTINO / nome}.parquet' (FORMAT parquet)")
        linhas = con.sql(f"SELECT count(*) FROM {nome}").fetchall()[0][0]
        print(f"{nome}: {linhas:,} linhas".replace(",", "."))

    print("\n=== Orientação do governo por ano: explícita, inferida ou ausente ===")
    con.sql("""
        SELECT year(data) ano, count(*) votacoes,
               count(*) FILTER (WHERE fonte_orientacao = 'explícita') AS explicita,
               count(*) FILTER (WHERE fonte_orientacao LIKE 'inferida%') AS inferida,
               count(*) FILTER (WHERE fonte_orientacao IS NULL) AS sem_orientacao
        FROM votacoes_plenario GROUP BY 1 ORDER BY 1
    """).show()

    print("\n=== Como os votos se distribuem em relação ao governo ===")
    con.sql("SELECT alinhamento, count(*) votos FROM votos_deputados GROUP BY 1 ORDER BY 2 DESC").show()

    print("\n=== Votações com assunto identificado ===")
    con.sql("SELECT count(*) total, count(temas) com_tema FROM votacoes_plenario").show()

    print("\n=== Governismo por partido (governo atual) ===")
    con.sql(f"""
        SELECT partido, count(*) deputados, round(avg(pct_com_governo), 1) AS pct_medio
        FROM governismo
        WHERE governo = (SELECT mandato FROM read_csv('{GOVERNOS}') WHERE current_date BETWEEN inicio::DATE AND coalesce(fim::DATE, DATE '2099-12-31'))
          AND votos_comparaveis >= {MINIMO_VOTOS}
        GROUP BY 1 HAVING count(*) >= 3 ORDER BY 3 DESC
    """).show(max_rows=40)

    print("\n=== Governismo por número de mandatos (governo atual) ===")
    con.sql(f"""
        SELECT CASE WHEN mandatos_desde_1983 >= 4 THEN '4 ou mais'
                    ELSE mandatos_desde_1983::VARCHAR END AS mandatos,
               count(*) deputados, round(avg(pct_com_governo), 1) AS pct_medio
        FROM governismo
        WHERE governo = (SELECT mandato FROM read_csv('{GOVERNOS}') WHERE current_date BETWEEN inicio::DATE AND coalesce(fim::DATE, DATE '2099-12-31'))
          AND votos_comparaveis >= {MINIMO_VOTOS}
        GROUP BY 1 ORDER BY 1
    """).show()

    print("\n=== Últimas votações de urgência ===")
    con.sql("""
        SELECT data, projetos, aprovacao, votosSim, votosNao, orient_governo
        FROM votacoes_plenario WHERE tipo_votacao = 'urgência'
        ORDER BY data DESC LIMIT 8
    """).show(max_width=200)


if __name__ == "__main__":
    main()
