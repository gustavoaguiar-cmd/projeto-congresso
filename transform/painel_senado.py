"""Monta as tabelas de análise do Senado, no mesmo formato da Câmara.

Saídas (em data/parquet/painel/):
    senado_votacoes     uma linha por votação nominal, com o projeto e a orientação do governo
    senado_votos        uma linha por senador em cada votação, com o rótulo de alinhamento
    senado_governismo   uma linha por senador e governo: % de votos com o governo

Diferenças em relação à Câmara:
    - Quase metade das votações do Senado é secreta (autoridades, por exemplo).
      Nelas o sistema registra só "Votou", sem o sentido do voto.
    - Votos vêm como "Sim"/"Não"; orientações, como "SIM"/"NÃO"/"LIVRE".
    - Ausências aparecem com códigos (AP, LS, MIS, NCom...).

Como rodar:
    uv run python -m transform.painel_senado
"""

from pathlib import Path

import duckdb

ORIGEM = "data/parquet/senado"
DESTINO = Path("data/parquet/painel")
GOVERNOS = "seeds/governos.csv"

# O Senado tem menos votações abertas que a Câmara; o mínimo é menor.
MINIMO_VOTOS = 20

# Códigos de ausência e licença usados pelo Senado.
AUSENCIAS = ("AP", "LS", "MIS", "NCom", "LP", "LG", "MERC", "LAP", "NA")


def tabela(nome: str) -> str:
    return f"read_parquet('{ORIGEM}/{nome}-*.parquet', union_by_name=true)"


SQL_VOTACOES = f"""
CREATE OR REPLACE TABLE senado_votacoes AS
WITH governo AS (
    SELECT idVotacao, any_value(upper(orientacao)) AS orient_governo
    FROM {tabela('orientacoes')}
    WHERE bancada = 'Governo' AND orientacao IS NOT NULL
    GROUP BY idVotacao
)
SELECT v.idVotacao,
       v.data::DATE AS data,
       v.projeto,
       v.tipo_projeto,
       v.ementa,
       v.descricao,
       v.resultado,
       v.secreta = 'S' AS secreta,
       g.orient_governo,
       -- Qual governo estava no poder na data da votação.
       gv.mandato AS governo
FROM {tabela('votacoes')} v
LEFT JOIN governo g USING (idVotacao)
LEFT JOIN read_csv('{GOVERNOS}') gv
       ON v.data::DATE BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')
"""

SQL_VOTOS = f"""
CREATE OR REPLACE TABLE senado_votos AS
SELECT vp.idVotacao, vp.data, vp.governo, vp.projeto, vp.ementa,
       vt.senador_id, vt.nome, vt.partido, vt.uf, vt.voto,
       vp.orient_governo,
       CASE
           WHEN vp.secreta                                THEN 'voto secreto'
           WHEN vt.voto IS NULL                           THEN 'sem registro'
           WHEN vt.voto LIKE 'Presidente%'                THEN 'presidiu a sessão'
           WHEN vt.voto IN {AUSENCIAS}                    THEN 'ausente ou licenciado'
           WHEN vt.voto = 'P-NRV'                         THEN 'presente sem votar'
           WHEN vp.orient_governo IS NULL                 THEN 'governo não orientou'
           WHEN vp.orient_governo = 'LIVRE'               THEN 'governo liberou'
           WHEN vt.voto = 'Abstenção'                     THEN 'absteve-se'
           WHEN upper(vt.voto) = vp.orient_governo        THEN 'seguiu'
           WHEN vt.voto IN ('Sim', 'Não')                 THEN 'contrariou'
           ELSE 'outro'
       END AS alinhamento
FROM {tabela('votos')} vt
JOIN senado_votacoes vp USING (idVotacao)
"""

SQL_GOVERNISMO = f"""
CREATE OR REPLACE TABLE senado_governismo AS
SELECT senador_id,
       any_value(nome)            AS nome,
       arg_max(partido, data)     AS partido,
       any_value(uf)              AS uf,
       governo,
       count(*)                                                   AS votos_registrados,
       count(*) FILTER (WHERE alinhamento IN ('seguiu', 'contrariou')) AS votos_comparaveis,
       round(100 * avg(CASE alinhamento WHEN 'seguiu' THEN 1 WHEN 'contrariou' THEN 0 END), 1)
                                                                  AS pct_com_governo,
       count(*) FILTER (WHERE alinhamento = 'ausente ou licenciado') AS ausencias,
       count(*) FILTER (WHERE alinhamento = 'voto secreto')          AS votos_secretos,
       count(*) FILTER (WHERE alinhamento IN ('seguiu', 'contrariou')) < {MINIMO_VOTOS} AS amostra_pequena
FROM senado_votos
GROUP BY senador_id, governo
"""


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    for nome, sql in [("senado_votacoes", SQL_VOTACOES), ("senado_votos", SQL_VOTOS),
                      ("senado_governismo", SQL_GOVERNISMO)]:
        con.sql(sql)
        con.sql(f"COPY {nome} TO '{DESTINO / nome}.parquet' (FORMAT parquet)")
        linhas = con.sql(f"SELECT count(*) FROM {nome}").fetchall()[0][0]
        print(f"{nome}: {linhas:,} linhas".replace(",", "."))

    print("\n=== Como os votos se distribuem em relação ao governo ===")
    con.sql("SELECT alinhamento, count(*) votos FROM senado_votos GROUP BY 1 ORDER BY 2 DESC").show()

    print("\n=== Governismo por partido no Senado (governo atual) ===")
    con.sql(f"""
        SELECT partido, count(*) senadores, round(avg(pct_com_governo), 1) AS pct_medio
        FROM senado_governismo
        WHERE governo = (SELECT mandato FROM read_csv('{GOVERNOS}') WHERE current_date BETWEEN inicio::DATE AND coalesce(fim::DATE, DATE '2099-12-31'))
          AND NOT amostra_pequena
        GROUP BY 1 HAVING count(*) >= 2 ORDER BY 3 DESC
    """).show(max_rows=40)


if __name__ == "__main__":
    main()
