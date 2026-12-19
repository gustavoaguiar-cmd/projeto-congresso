"""Monta as tabelas de análise da Câmara a partir dos Parquet brutos.

Saídas (em data/parquet/painel/):
    votacoes_plenario   uma linha por votação nominal do plenário, com o projeto votado
    votos_deputados     uma linha por deputado em cada votação: como votou e se seguiu o governo
    governismo          uma linha por deputado e legislatura: % de votos com o governo e mandatos

Como rodar:
    uv run python -m transform.painel
"""

from pathlib import Path

import duckdb

ORIGEM = "data/parquet/camara"
DESTINO = Path("data/parquet/painel")

# Mínimo de votos comparáveis para um deputado entrar nos rankings.
# Quem votou pouco (suplente por 1 mês, por exemplo) teria um % instável.
MINIMO_VOTOS = 50


def tabela(tema: str) -> str:
    """Lê todos os anos de um tema de uma vez."""
    return f"read_parquet('{ORIGEM}/{tema}-*.parquet', union_by_name=true)"


# 1. Votações nominais do plenário, com o projeto votado e a orientação do governo.
SQL_VOTACOES = f"""
CREATE OR REPLACE TABLE votacoes_plenario AS
WITH nominais AS (
    -- Só votações que têm votos individuais registrados (exclui as simbólicas).
    SELECT DISTINCT idVotacao FROM {tabela('votacoesVotos')}
),
projetos AS (
    -- Uma votação pode envolver mais de um projeto: juntamos os títulos num texto só.
    SELECT idVotacao,
           string_agg(DISTINCT proposicao_titulo, ' | ') AS projetos,
           any_value(proposicao_ementa)                  AS ementa,
           any_value(proposicao_siglaTipo)               AS tipo_projeto
    FROM {tabela('votacoesProposicoes')}
    GROUP BY idVotacao
),
governo AS (
    SELECT idVotacao, any_value(orientacao) AS orient_governo
    FROM {tabela('votacoesOrientacoes')}
    WHERE siglaBancada = 'Governo'
    GROUP BY idVotacao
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
       g.orient_governo
FROM {tabela('votacoes')} v
JOIN nominais n ON n.idVotacao = v.id
LEFT JOIN projetos p ON p.idVotacao = v.id
LEFT JOIN governo g  ON g.idVotacao = v.id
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
       vt.deputado_id,
       vt.deputado_nome          AS nome,
       vt.deputado_siglaPartido  AS partido,
       vt.deputado_siglaUf       AS uf,
       vt.deputado_idLegislatura AS legislatura,
       vt.voto,
       vp.orient_governo,
       -- Classificação de cada voto em relação ao governo. Nada fica sem rótulo:
       -- assim fica claro POR QUE um voto não entra na conta do governismo.
       CASE
           WHEN vt.voto IS NULL                        THEN 'sem registro'
           WHEN vt.voto = 'Artigo 17'                  THEN 'presidiu a sessão'
           WHEN vp.orient_governo IS NULL              THEN 'governo não orientou'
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

# 3. Resumo por deputado e legislatura, com o número de mandatos desde 1983.
SQL_GOVERNISMO = f"""
CREATE OR REPLACE TABLE governismo AS
WITH mandatos AS (
    SELECT id AS deputado_id, count(DISTINCT idLegislatura) AS mandatos_desde_1983
    FROM read_parquet('{ORIGEM}/deputados_legislaturas.parquet')
    GROUP BY id
),
periodo AS (
    -- Para cada deputado: quantas votações nominais houve enquanto ele votava.
    SELECT d.deputado_id, d.legislatura,
           (SELECT count(*) FROM votacoes_plenario vp
             WHERE vp.data BETWEEN d.inicio AND d.fim) AS votacoes_no_periodo
    FROM (SELECT deputado_id, legislatura, min(data) inicio, max(data) fim
          FROM votos_deputados GROUP BY 1, 2) d
)
SELECT v.deputado_id,
       any_value(v.nome)                         AS nome,
       -- O partido mais recente na legislatura (arg_max pega o valor da data maior).
       arg_max(v.partido, v.data)                AS partido,
       any_value(v.uf)                           AS uf,
       v.legislatura,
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
LEFT JOIN periodo p USING (deputado_id, legislatura)
GROUP BY v.deputado_id, v.legislatura, m.mandatos_desde_1983
"""


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()  # banco em memória: some quando o programa termina

    for nome, sql in [("votacoes_plenario", SQL_VOTACOES), ("votos_deputados", SQL_VOTOS), ("governismo", SQL_GOVERNISMO)]:
        con.sql(sql)
        if nome == "votos_deputados":
            con.sql(SQL_SEGUIU)
        con.sql(f"COPY {nome} TO '{DESTINO / nome}.parquet' (FORMAT parquet)")
        linhas = con.sql(f"SELECT count(*) FROM {nome}").fetchall()[0][0]
        print(f"{nome}: {linhas:,} linhas".replace(",", "."))

    print("\n=== Votações nominais do plenário por tipo ===")
    con.sql("""
        SELECT tipo_votacao, count(*) votacoes,
               count(orient_governo) AS com_orientacao_do_governo
        FROM votacoes_plenario GROUP BY 1 ORDER BY 2 DESC
    """).show()

    print("\n=== Como os votos se distribuem em relação ao governo ===")
    con.sql("SELECT alinhamento, count(*) votos FROM votos_deputados GROUP BY 1 ORDER BY 2 DESC").show()

    print("\n=== Governismo por partido (legislatura 57) ===")
    con.sql(f"""
        SELECT partido, count(*) deputados, round(avg(pct_com_governo), 1) AS pct_medio
        FROM governismo
        WHERE legislatura = 57 AND votos_comparaveis >= {MINIMO_VOTOS}
        GROUP BY 1 HAVING count(*) >= 3 ORDER BY 3 DESC
    """).show(max_rows=40)

    print("\n=== Governismo por número de mandatos (legislatura 57) ===")
    con.sql(f"""
        SELECT CASE WHEN mandatos_desde_1983 >= 4 THEN '4 ou mais'
                    ELSE mandatos_desde_1983::VARCHAR END AS mandatos,
               count(*) deputados, round(avg(pct_com_governo), 1) AS pct_medio
        FROM governismo
        WHERE legislatura = 57 AND votos_comparaveis >= {MINIMO_VOTOS}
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
