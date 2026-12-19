"""Liga as emendas aos parlamentares e monta as tabelas do cruzamento com os votos.

Passos:
1. Quem é o autor de cada emenda? O Portal informa só o nome (e um código
   próprio do orçamento). Ligamos esse nome ao deputado ou senador pelo nome
   parlamentar ou pelo nome civil.
2. Quanto foi pago a cada parlamentar, mês a mês (arquivo por favorecido).
3. Para cada voto de deputado, quanto foi pago a ele no mês anterior, no mês
   da votação e no mês seguinte (este último serve de teste de controle).

Saídas em data/parquet/painel/ e data/parquet/emendas/.

Como rodar:
    uv run python -m transform.emendas
"""

import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import duckdb

EMENDAS = Path("data/parquet/emendas")
CAMARA = Path("data/parquet/camara")
SENADO = Path("data/parquet/senado")
PAINEL = Path("data/parquet/painel")
GOVERNOS = "seeds/governos.csv"

# Palavras que não ajudam a identificar uma pessoa.
LIGACOES = {"DA", "DE", "DO", "DAS", "DOS", "E"}


def normalizar(nome: str | None) -> str:
    """'Rodrigo da Zaeli (ex-parlamentar ...)' -> 'RODRIGO DA ZAELI'."""
    if not nome:
        return ""
    nome = re.sub(r"\(.*$", "", nome)  # tira observações entre parênteses
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()  # tira acentos
    nome = re.sub(r"[^A-Za-z ]", " ", nome).upper()
    return " ".join(nome.split())


def palavras(nome: str) -> set[str]:
    return {p for p in nome.split() if p not in LIGACOES and len(p) > 1}


def candidatos() -> list[dict]:
    """Deputados (legislaturas 56 e 57) e senadores, com todos os nomes conhecidos."""
    lista = []
    for dep_id, nome, civil in duckdb.sql(f"""
        SELECT DISTINCT regexp_extract(uri, '(\\d+)$', 1)::BIGINT, nome, nomeCivil
        FROM '{CAMARA}/deputados_cadastro.parquet'
        WHERE idLegislaturaFinal >= 56
    """).fetchall():
        lista.append({"casa": "camara", "id": dep_id, "nomes": {normalizar(nome), normalizar(civil)} - {""}})
    for sen_id, nome, completo in duckdb.sql(f"""
        SELECT DISTINCT senador_id, nome, nome_completo FROM '{SENADO}/senadores.parquet'
    """).fetchall():
        lista.append({"casa": "senado", "id": sen_id, "nomes": {normalizar(nome), normalizar(completo)} - {""}})
    return lista


def ligar_autores() -> list[tuple]:
    """Para cada autor de emenda individual, encontra o parlamentar correspondente.

    1º tentativa: nome idêntico (parlamentar ou civil), depois de normalizar.
    2º tentativa: todas as palavras do nome do autor aparecem no nome civil de
       um único parlamentar (ex.: 'JOAO BACELAR' dentro de 'JOAO CARLOS BACELAR').
    Se mais de um parlamentar servir, o autor fica sem ligação (ambíguo):
    melhor deixar de fora do que atribuir a pessoa errada.
    """
    autores = duckdb.sql(f"""
        SELECT "Código do Autor da Emenda", any_value("Nome do Autor da Emenda")
        FROM '{EMENDAS}/emendas.parquet'
        WHERE "Tipo de Emenda" ILIKE 'Emenda Individual%'
        GROUP BY 1
    """).fetchall()
    pessoas = candidatos()
    por_nome = defaultdict(set)
    for p in pessoas:
        for n in p["nomes"]:
            por_nome[n].add((p["casa"], p["id"]))

    ligacoes = []
    for codigo, nome in autores:
        alvo = normalizar(nome)
        achados = por_nome.get(alvo, set())
        metodo = "nome idêntico"
        if len(achados) != 1:
            alvo_palavras = palavras(alvo)
            achados = {
                (p["casa"], p["id"]) for p in pessoas
                if alvo_palavras and any(alvo_palavras <= palavras(n) for n in p["nomes"])
            }
            metodo = "palavras do nome"
        if len(achados) == 1:
            casa, pid = next(iter(achados))
            ligacoes.append((codigo, nome, casa, pid, metodo))
        else:
            situacao = "ambíguo" if achados else "não encontrado"
            ligacoes.append((codigo, nome, None, None, situacao))
    return ligacoes


def main() -> None:
    PAINEL.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()

    # 1. Autor -> parlamentar
    con.sql("CREATE TABLE autor_parlamentar (codigo_autor VARCHAR, nome_autor VARCHAR, casa VARCHAR, parlamentar_id BIGINT, metodo VARCHAR)")
    con.executemany("INSERT INTO autor_parlamentar VALUES (?, ?, ?, ?, ?)", ligar_autores())
    con.sql(f"COPY autor_parlamentar TO '{EMENDAS}/autor_parlamentar.parquet' (FORMAT parquet)")

    # 2. Pagamentos mês a mês, por emenda individual, com o parlamentar ligado.
    #    Valores vêm como texto "17989,00": trocamos a vírgula por ponto.
    con.sql(f"""
        CREATE TABLE pagamentos AS
        SELECT a.casa, a.parlamentar_id,
               p."Código da Emenda"              AS codigo_emenda,
               p."Tipo de Emenda"                AS tipo_emenda,
               strptime(p."Ano/Mês", '%Y%m')::DATE AS mes,
               p."UF Favorecido"                 AS uf_destino,
               p."Município Favorecido"          AS municipio_destino,
               replace(p."Valor Recebido", ',', '.')::DOUBLE AS valor
        FROM '{EMENDAS}/pagamentos_favorecido.parquet' p
        JOIN autor_parlamentar a ON a.codigo_autor = p."Código do Autor da Emenda"
        WHERE p."Tipo de Emenda" ILIKE 'Emenda Individual%'
    """)

    print("=== Ligação autor -> parlamentar (emendas individuais) ===")
    con.sql(f"""
        WITH valor_autor AS (
            SELECT "Código do Autor da Emenda" AS codigo_autor,
                   sum(replace("Valor Recebido", ',', '.')::DOUBLE) AS valor
            FROM '{EMENDAS}/pagamentos_favorecido.parquet'
            WHERE "Tipo de Emenda" ILIKE 'Emenda Individual%'
            GROUP BY 1
        )
        SELECT a.metodo, count(*) AS autores,
               round(sum(v.valor) / 1e9, 2) AS bilhoes_pagos,
               round(100 * sum(v.valor) / sum(sum(v.valor)) OVER (), 1) AS pct_do_valor
        FROM autor_parlamentar a LEFT JOIN valor_autor v USING (codigo_autor)
        GROUP BY 1 ORDER BY 3 DESC NULLS LAST
    """).show()
    print("Exemplos de autores sem ligação (os de maior valor):")
    con.sql(f"""
        SELECT a.nome_autor, a.metodo,
               round(sum(replace(p."Valor Recebido", ',', '.')::DOUBLE) / 1e6, 1) AS milhoes
        FROM autor_parlamentar a
        JOIN '{EMENDAS}/pagamentos_favorecido.parquet' p ON p."Código do Autor da Emenda" = a.codigo_autor
        WHERE a.casa IS NULL
        GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 15
    """).show(max_width=160)

    # 3. Total pago por parlamentar e governo, por tipo de emenda individual.
    con.sql(f"""
        CREATE TABLE emendas_parlamentar AS
        SELECT p.casa, p.parlamentar_id, gv.presidente AS governo,
               sum(p.valor) AS total_pago,
               sum(p.valor) FILTER (WHERE p.tipo_emenda ILIKE '%Especiais%') AS pago_transferencia_especial,
               sum(p.valor) FILTER (WHERE p.tipo_emenda ILIKE '%Finalidade Definida%') AS pago_finalidade_definida,
               count(DISTINCT p.municipio_destino) AS municipios_atendidos
        FROM pagamentos p
        JOIN read_csv('{GOVERNOS}') gv
          ON p.mes BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')
        GROUP BY 1, 2, 3
    """)
    con.sql(f"COPY emendas_parlamentar TO '{PAINEL}/emendas_parlamentar.parquet' (FORMAT parquet)")

    # 4. Total por estado de destino e governo (todas as emendas, não só individuais).
    con.sql(f"""
        COPY (
            SELECT p."UF Favorecido" AS uf, gv.presidente AS governo,
                   p."Tipo de Emenda" AS tipo_emenda,
                   sum(replace(p."Valor Recebido", ',', '.')::DOUBLE) AS total_pago
            FROM '{EMENDAS}/pagamentos_favorecido.parquet' p
            JOIN read_csv('{GOVERNOS}') gv
              ON strptime(p."Ano/Mês", '%Y%m')::DATE BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')
            GROUP BY 1, 2, 3
        ) TO '{PAINEL}/emendas_uf.parquet' (FORMAT parquet)
    """)

    # 5. Para cada voto comparável de deputado: pago no mês anterior, no mês e no seguinte.
    con.sql("""
        CREATE TABLE pago_mes AS
        SELECT parlamentar_id AS deputado_id, mes, sum(valor) AS valor
        FROM pagamentos WHERE casa = 'camara' GROUP BY 1, 2
    """)
    con.sql(f"""
        COPY (
            SELECT v.deputado_id, v.idVotacao, v.data, v.governo, v.partido, v.uf,
                   v.seguiu_governo::INT AS seguiu,
                   coalesce(ant.valor, 0) AS pago_mes_anterior,
                   coalesce(cur.valor, 0) AS pago_mes,
                   coalesce(seg.valor, 0) AS pago_mes_seguinte
            FROM '{PAINEL}/votos_deputados.parquet' v
            LEFT JOIN pago_mes ant ON ant.deputado_id = v.deputado_id
                 AND ant.mes = date_trunc('month', v.data) - INTERVAL 1 MONTH
            LEFT JOIN pago_mes cur ON cur.deputado_id = v.deputado_id
                 AND cur.mes = date_trunc('month', v.data)
            LEFT JOIN pago_mes seg ON seg.deputado_id = v.deputado_id
                 AND seg.mes = date_trunc('month', v.data) + INTERVAL 1 MONTH
            WHERE v.seguiu_governo IS NOT NULL
        ) TO '{PAINEL}/votos_com_emendas.parquet' (FORMAT parquet)
    """)

    print("\n=== Total pago em emendas individuais por governo (R$ bilhões) ===")
    con.sql("""
        SELECT governo, casa, count(*) parlamentares, round(sum(total_pago) / 1e9, 2) AS bilhoes
        FROM emendas_parlamentar GROUP BY 1, 2 ORDER BY 1, 2
    """).show()

    print("\n=== Câmara, governo atual: governismo × emendas pagas (quartis de governismo) ===")
    con.sql(f"""
        WITH base AS (
            SELECT g.deputado_id, g.pct_com_governo, coalesce(e.total_pago, 0) AS pago
            FROM '{PAINEL}/governismo.parquet' g
            LEFT JOIN emendas_parlamentar e
              ON e.casa = 'camara' AND e.parlamentar_id = g.deputado_id AND e.governo = g.governo
            WHERE g.governo = (SELECT presidente FROM read_csv('{GOVERNOS}') WHERE fim IS NULL)
              AND NOT g.amostra_pequena
        )
        SELECT ntile(4) OVER (ORDER BY pct_com_governo) AS quartil_governismo,
               pct_com_governo, pago
        FROM base
    """).create("quartis")
    con.sql("""
        SELECT quartil_governismo, count(*) deputados,
               round(min(pct_com_governo), 1) AS pct_min, round(max(pct_com_governo), 1) AS pct_max,
               round(avg(pago) / 1e6, 2) AS milhoes_medio_pago
        FROM quartis GROUP BY 1 ORDER BY 1
    """).show()


if __name__ == "__main__":
    main()
