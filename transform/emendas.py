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

import json
import re
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import duckdb

EMENDAS = Path("data/parquet/emendas")
CAMARA = Path("data/parquet/camara")
SENADO = Path("data/parquet/senado")
PAINEL = Path("data/parquet/painel")
GOVERNOS = "seeds/governos.csv"

# Palavras que não ajudam a identificar uma pessoa.
LIGACOES = {"DA", "DE", "DO", "DAS", "DOS", "E"}

# Títulos que aparecem no nome parlamentar ou no nome do autor da emenda.
TITULOS = {
    "DR", "DRA", "PASTOR", "PASTORA", "PR", "PADRE", "CABO", "SARGENTO", "SGT", "SUBTENENTE",
    "TENENTE", "CAPITAO", "MAJOR", "CORONEL", "CEL", "GENERAL", "DELEGADO", "DELEGADA", "DEL",
    "PROFESSOR", "PROFESSORA", "PROF", "BISPO", "IRMAO", "IRMA", "MISSIONARIO", "COMANDANTE",
    "DEP", "DEPUTADO", "DEPUTADA", "SEN", "SENADOR", "SENADORA",
}
# Sufixos de família: ajudam a separar homônimos, mas às vezes somem num dos nomes.
SUFIXOS = {"FILHO", "JUNIOR", "NETO", "SOBRINHO"}


def normalizar(nome: str | None, *, com_titulos: bool = False) -> str:
    """'Dr. Rodrigo da Zaeli (ex-parlamentar ...)' -> 'RODRIGO DA ZAELI'.

    Com com_titulos=True o 'DR' fica: 'PADRE JOAO' só é único com o 'PADRE'.
    """
    if not nome:
        return ""
    nome = re.sub(r"\(.*$", "", nome)  # tira observações entre parênteses
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()  # tira acentos
    nome = re.sub(r"[^A-Za-z ]", " ", nome).upper()
    nome = re.sub(r"\bJR\b", "JUNIOR", nome)
    return " ".join(p for p in nome.split() if com_titulos or p not in TITULOS)


def palavras(nome: str) -> set[str]:
    return {p for p in nome.split() if p not in LIGACOES and len(p) > 1}


def _nomes(*brutos: str | None) -> set[str]:
    """Todas as formas de um nome: com e sem títulos."""
    return {normalizar(n, com_titulos=t) for n in brutos for t in (True, False)} - {""}


def candidatos() -> list[dict]:
    """Deputados das legislaturas 55 a 57 e senadores, com todos os nomes conhecidos.

    A 55ª (2015–2019) entra porque emendas de quem saiu em janeiro de 2019
    ainda são pagas depois: o dinheiro é dessa pessoa, mesmo sem votos no período.
    Os nomes vêm de duas fontes da Câmara (cadastro e lista por legislatura),
    porque uma às vezes traz o nome de urna que a outra não traz.
    """
    nomes = defaultdict(set)
    for dep_id, nome, civil in duckdb.sql(f"""
        SELECT regexp_extract(uri, '(\\d+)$', 1)::BIGINT, nome, nomeCivil
        FROM '{CAMARA}/deputados_cadastro.parquet'
        WHERE idLegislaturaFinal >= 55
        UNION
        SELECT id::BIGINT, nome, NULL FROM '{CAMARA}/deputados_legislaturas.parquet'
        WHERE idLegislatura >= 55
    """).fetchall():
        nomes[("camara", dep_id)] |= _nomes(nome, civil)
    for sen_id, nome, completo in duckdb.sql(f"""
        SELECT DISTINCT senador_id, nome, nome_completo FROM '{SENADO}/senadores.parquet'
    """).fetchall():
        nomes[("senado", sen_id)] |= _nomes(nome, completo)
    return [{"casa": c, "id": i, "nomes": n} for (c, i), n in nomes.items()]


def correcoes_manuais() -> dict[str, tuple[str, int]]:
    """Ligações conferidas à mão (seeds/autores_emendas.csv), para os casos que o algoritmo não resolve."""
    caminho = Path("seeds/autores_emendas.csv")
    if not caminho.exists():
        return {}
    return {
        cod: (casa, int(pid))
        for cod, casa, pid in duckdb.sql(
            f"SELECT codigo_autor, casa, parlamentar_id FROM read_csv('{caminho}', all_varchar=true)"
        ).fetchall()
    }


def ligar_autores() -> list[tuple]:
    """Para cada autor de emenda individual, encontra o parlamentar correspondente.

    Tentativas, em ordem (para na primeira que achar exatamente uma pessoa):
    1. nome idêntico (parlamentar ou civil), depois de normalizar;
    2. todas as palavras do nome do autor aparecem num nome do parlamentar
       (ex.: 'JOAO BACELAR' dentro de 'JOAO CARLOS BACELAR');
    3. o mesmo, ignorando sufixos como FILHO e JUNIOR;
    4. nomes quase iguais (diferença de grafia, como FOLETTO e FOLLETTO).
    Se a mesma pessoa foi deputado e senador (dois cadastros com o mesmo nome,
    um em cada Casa), ficam as duas ligações: o pagamento é atribuído à Casa
    em que ela estava no mês do pagamento.
    Se mais de uma pessoa servir, o autor fica sem ligação (ambíguo):
    é melhor deixar de fora do que atribuir a pessoa errada.
    """
    autores = duckdb.sql(f"""
        SELECT "Código do Autor da Emenda", any_value("Nome do Autor da Emenda")
        FROM '{EMENDAS}/emendas.parquet'
        WHERE "Tipo de Emenda" ILIKE 'Emenda Individual%'
          AND "Nome do Autor da Emenda" <> 'Sem informação'
        GROUP BY 1
    """).fetchall()
    pessoas = candidatos()

    # Para separar homônimos: em que legislaturas cada autor propôs emendas
    # (o código da emenda começa pelo ano do Orçamento; a emenda é proposta no ano anterior)
    # e em que legislaturas cada candidato tinha mandato.
    leg_autor = defaultdict(set)
    for cod, leg in duckdb.sql(f"""
        SELECT DISTINCT "Código do Autor da Emenda",
               56 + floor((regexp_extract("Código da Emenda", '^(20\\d\\d)', 1)::INT - 1 - 2019) / 4)::INT
        FROM '{EMENDAS}/emendas.parquet'
        WHERE "Tipo de Emenda" ILIKE 'Emenda Individual%'
          AND regexp_matches("Código da Emenda", '^20\\d\\d')
    """).fetchall():
        leg_autor[cod].add(leg)
    leg_pessoa = defaultdict(set)
    for casa, pid, leg in duckdb.sql(f"""
        SELECT 'camara', id::BIGINT, idLegislatura FROM '{CAMARA}/deputados_legislaturas.parquet'
        UNION SELECT 'senado', senador_id, legislatura FROM '{SENADO}/senadores.parquet'
    """).fetchall():
        leg_pessoa[(casa, pid)].add(leg)

    por_nome = defaultdict(set)
    for p in pessoas:
        for n in p["nomes"]:
            por_nome[n].add((p["casa"], p["id"]))

    def contem(alvo: set[str], sem_sufixo: bool) -> set:
        if sem_sufixo:
            alvo = alvo - SUFIXOS
        return {
            (p["casa"], p["id"]) for p in pessoas
            if alvo and any(alvo <= (palavras(n) - (SUFIXOS if sem_sufixo else set())) for n in p["nomes"])
        }

    def parecido(alvo: str) -> set:
        return {
            (p["casa"], p["id"]) for p in pessoas
            # real_quick_ratio é um limite superior barato: descarta logo os nomes muito diferentes.
            if any(
                (m := SequenceMatcher(None, alvo, n)).real_quick_ratio() >= 0.92 and m.ratio() >= 0.92
                for n in p["nomes"]
            )
        }

    def resolvido(achados: set) -> bool:
        """Uma pessoa só, ou a mesma pessoa nas duas Casas (um deputado e um senador)."""
        casas = [c for c, _ in achados]
        return len(achados) == 1 or (len(achados) == 2 and sorted(casas) == ["camara", "senado"])

    manuais = correcoes_manuais()
    ligacoes = []
    for codigo, nome in autores:
        if codigo in manuais:
            casa, pid = manuais[codigo]
            ligacoes.append((codigo, nome, casa, pid, "conferido à mão"))
            continue
        # Cada tentativa é uma função que recebe o nome do autor como veio da fonte.
        tentativas = [
            ("nome idêntico", lambda b: por_nome.get(normalizar(b, com_titulos=True), set())),
            ("nome idêntico", lambda b: por_nome.get(normalizar(b), set())),
            ("palavras do nome", lambda b: contem(palavras(normalizar(b)), False)),
            ("palavras sem sufixo", lambda b: contem(palavras(normalizar(b)), True)),
            ("grafia parecida", lambda b: parecido(normalizar(b))),
        ]
        ultimo = set()
        for metodo, tentar in tentativas:
            achados = tentar(nome)
            if achados and not resolvido(achados):
                # Homônimos: fica só quem tinha mandato quando a emenda foi proposta.
                no_periodo = {a for a in achados if leg_pessoa[a] & leg_autor[codigo]}
                if no_periodo and resolvido(no_periodo):
                    achados, metodo = no_periodo, metodo + ", homônimo separado pelo mandato"
            if achados and resolvido(achados):
                if len(achados) == 2:
                    metodo += " (deputado e senador)"
                for casa, pid in sorted(achados):
                    ligacoes.append((codigo, nome, casa, pid, metodo))
                break
            ultimo = achados or ultimo
        else:
            ligacoes.append((codigo, nome, None, None, "ambíguo" if ultimo else "não encontrado"))
            if ultimo:
                AMBIGUOS[codigo] = sorted(ultimo)
    return ligacoes


# Candidatos de cada autor ambíguo, para conferência no log (e correção em seeds/autores_emendas.csv).
AMBIGUOS: dict[str, list] = {}


def mandatos(con: duckdb.DuckDBPyConnection) -> None:
    """Em que legislatura cada pessoa estava em cada Casa (para pagamentos de quem trocou de Casa)."""
    con.sql(f"""
        CREATE TABLE mandatos AS
        SELECT 'camara' AS casa, id AS parlamentar_id, idLegislatura AS legislatura
        FROM '{CAMARA}/deputados_legislaturas.parquet'
        UNION
        SELECT 'senado', senador_id, legislatura FROM '{SENADO}/senadores.parquet'
    """)


# Código IBGE da UF -> sigla (usado quando a emenda é destinada ao estado inteiro).
UF_IBGE = {
    11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI",
    23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES",
    33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF",
}
# Nome do estado (como o Portal escreve em "ESPÍRITO SANTO (UF)") -> sigla.
UF_NOME = {
    "RONDONIA": "RO", "ACRE": "AC", "AMAZONAS": "AM", "RORAIMA": "RR", "PARA": "PA", "AMAPA": "AP",
    "TOCANTINS": "TO", "MARANHAO": "MA", "PIAUI": "PI", "CEARA": "CE", "RIO GRANDE DO NORTE": "RN",
    "PARAIBA": "PB", "PERNAMBUCO": "PE", "ALAGOAS": "AL", "SERGIPE": "SE", "BAHIA": "BA",
    "MINAS GERAIS": "MG", "ESPIRITO SANTO": "ES", "RIO DE JANEIRO": "RJ", "SAO PAULO": "SP",
    "PARANA": "PR", "SANTA CATARINA": "SC", "RIO GRANDE DO SUL": "RS", "MATO GROSSO DO SUL": "MS",
    "MATO GROSSO": "MT", "GOIAS": "GO", "DISTRITO FEDERAL": "DF",
}

# Entidades privadas sem fins lucrativos (fundações de apoio, associações, OS...): executam
# projetos e podem ter sede longe de onde o dinheiro é aplicado.
ENTIDADE_PRIVADA = """(p.natureza ILIKE '%Privad%' OR p.natureza ILIKE '%Organiza%Social%'
                   OR p.natureza ILIKE '%Servi%o Social Aut%' OR p.natureza ILIKE '%Cooperativa%'
                   OR p.natureza ILIKE '%Religios%')"""
# Prefeituras, fundos municipais, estados e seus órgãos: o dinheiro é aplicado onde eles estão.
PUBLICO_LOCAL = """(p.natureza ILIKE '%Municip%' OR p.natureza ILIKE '%Estad%')"""


# Pagamento ao governo do estado (ou a um órgão estadual) fica no endereço dele, a capital,
# mas o dinheiro pode ser aplicado em qualquer lugar do estado. Nas páginas de município
# ele não conta para a capital. (No Distrito Federal o estado e a cidade são o mesmo.)
SO_ESTADO = """(p.origem_local = 'favorecido' AND p.natureza ILIKE '%Estadual%'
               AND coalesce(p.uf_aplicacao, '') <> 'DF')"""
LOCAL_DEFINIDO = """p.uf_aplicacao IS NOT NULL AND nullif(trim(p.municipio_aplicacao), '') IS NOT NULL
               AND NOT starts_with(p.municipio_aplicacao, '(')"""


def exportar_municipios(con: duckdb.DuckDBPyConnection) -> None:
    """Totais por município de aplicação, para as páginas de município (transform/municipios.py).

    Usa os nomes como o Portal escreve; a ligação com o código do IBGE vem depois.
    """
    governo = f"""JOIN read_csv('{GOVERNOS}') gv
          ON p.mes BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')"""
    # Todas as emendas (individuais, de bancada, de comissão, de relator), por tipo.
    con.sql(f"""
        COPY (
            SELECT p.uf_aplicacao AS uf, trim(p.municipio_aplicacao) AS municipio, gv.mandato AS governo,
                   p.tipo_emenda, sum(p.valor) AS total_pago
            FROM todos_pagamentos_local p {governo}
            WHERE {LOCAL_DEFINIDO} AND NOT {SO_ESTADO}
            GROUP BY 1, 2, 3, 4
        ) TO '{PAINEL}/emendas_municipio_bruto.parquet' (FORMAT parquet)
    """)
    # Emendas individuais ligadas a um parlamentar: quem mandou para cada município.
    con.sql(f"""
        COPY (
            SELECT p.uf_aplicacao AS uf, trim(p.municipio_aplicacao) AS municipio, p.casa, p.parlamentar_id,
                   gv.mandato AS governo, sum(p.valor) AS total,
                   coalesce(sum(p.valor) FILTER (WHERE p.tipo_emenda ILIKE '%Especiais%'), 0) AS pix
            FROM pagamentos_local p {governo}
            WHERE {LOCAL_DEFINIDO} AND NOT {SO_ESTADO}
            GROUP BY 1, 2, 3, 4, 5
            HAVING sum(p.valor) > 0
        ) TO '{PAINEL}/emendas_municipio_parlamentar_bruto.parquet' (FORMAT parquet)
    """)
    # Conferência: emendas individuais aplicadas fora do estado do parlamentar, por quem recebeu.
    print("\n=== Emendas individuais em município de outro estado que não o do parlamentar ===")
    con.sql(f"""
        WITH uf_parl AS (
            SELECT 'camara' AS casa, deputado_id AS id, any_value(uf) AS uf FROM '{PAINEL}/governismo.parquet' GROUP BY 2
            UNION ALL
            SELECT 'senado', senador_id, any_value(uf) FROM '{PAINEL}/senado_governismo.parquet' GROUP BY 2
        ),
        local_texto AS (
            SELECT "Código da Emenda" AS codigo_emenda,
                   string_agg(DISTINCT "Localidade de aplicação do recurso", ' | ') AS localidade
            FROM '{EMENDAS}/emendas.parquet' GROUP BY 1
        )
        SELECT u.uf AS uf_parl, p.uf_aplicacao AS uf_ap, trim(p.municipio_aplicacao) AS municipio,
               p.favorecido, p.natureza, p.origem_local, any_value(l.localidade) AS localidade_emenda,
               count(DISTINCT p.parlamentar_id) AS parlamentares, round(sum(p.valor) / 1e6, 2) AS mi
        FROM pagamentos_local p
        JOIN uf_parl u ON u.casa = p.casa AND u.id = p.parlamentar_id
        LEFT JOIN local_texto l USING (codigo_emenda)
        WHERE {LOCAL_DEFINIDO} AND NOT {SO_ESTADO} AND p.uf_aplicacao <> u.uf
        GROUP BY 1, 2, 3, 4, 5, 6 ORDER BY mi DESC LIMIT 40
    """).show(max_width=260, max_col_width=60)
    con.sql(f"""
        WITH uf_parl AS (
            SELECT 'camara' AS casa, deputado_id AS id, any_value(uf) AS uf FROM '{PAINEL}/governismo.parquet' GROUP BY 2
            UNION ALL
            SELECT 'senado', senador_id, any_value(uf) FROM '{PAINEL}/senado_governismo.parquet' GROUP BY 2
        )
        SELECT p.natureza, p.origem_local, round(sum(p.valor) / 1e6, 1) AS mi, count(DISTINCT p.favorecido) AS favorecidos
        FROM pagamentos_local p JOIN uf_parl u ON u.casa = p.casa AND u.id = p.parlamentar_id
        WHERE {LOCAL_DEFINIDO} AND NOT {SO_ESTADO} AND p.uf_aplicacao <> u.uf
        GROUP BY 1, 2 ORDER BY mi DESC LIMIT 20
    """).show(max_width=200)
    print("\n=== Pagamentos a órgãos estaduais (fora das páginas de município), R$ bilhões ===")
    con.sql(f"""
        SELECT round(sum(valor) FILTER (WHERE {SO_ESTADO}) / 1e9, 2) AS estaduais,
               round(sum(valor) / 1e9, 2) AS todos
        FROM todos_pagamentos_local p
    """).show()


def localizar_pagamentos(con: duckdb.DuckDBPyConnection, origem: str = "pagamentos", saida: str = "pagamentos_local") -> None:
    """Onde o dinheiro foi aplicado, e não só onde foi pago.

    Parte dos pagamentos vai para quem opera o repasse ou executa a emenda em nome
    do governo federal: a Caixa e o Banco do Brasil (convênios e contratos de
    repasse) ou empresas pagas em Brasília. Nesses casos o favorecido está em
    Brasília, mas o dinheiro é aplicado em outro lugar. Para eles usamos, nesta ordem:
    1. o local do convênio da emenda (se houver vários, o pagamento é dividido
       na proporção do valor de cada convênio);
    2. o local de aplicação indicado na própria emenda (município ou estado).
    Contam como intermediários também as empresas fornecedoras e os órgãos federais
    (pela natureza jurídica): o endereço deles não é onde o dinheiro foi aplicado.
    Sem convênio nem local na emenda, o pagamento fica como "local não informado",
    e não no endereço da empresa.
    Os demais pagamentos (prefeituras, fundos, estados, entidades) ficam no município do favorecido.
    """
    ufs = ", ".join(f"({c}, '{s}')" for c, s in UF_IBGE.items())
    con.sql(f"CREATE OR REPLACE TABLE uf_ibge AS SELECT * FROM (VALUES {ufs}) t(codigo, sigla)")
    nomes = ", ".join(f"('{n}', '{s}')" for n, s in UF_NOME.items())
    con.sql(f"CREATE OR REPLACE TABLE uf_nome AS SELECT * FROM (VALUES {nomes}) t(nome, sigla)")
    # Estado do parlamentar autor de cada emenda individual (preenchido em main; vazio nos testes).
    con.sql("CREATE TABLE IF NOT EXISTS uf_autor_emenda (codigo_emenda VARCHAR, uf VARCHAR)")
    # Local de cada convênio: "CAMPINAS - SP" vira município e UF; "(UF)" e "Nacional" ficam de fora.
    con.sql(f"""
        CREATE OR REPLACE TABLE local_convenio AS
        WITH c AS (
            SELECT "Código da Emenda" AS codigo_emenda,
                   regexp_extract("Localidade do gasto", '^(.*) - ([A-Z]{{2}})$', 1) AS municipio,
                   regexp_extract("Localidade do gasto", '^(.*) - ([A-Z]{{2}})$', 2) AS uf,
                   try_cast(replace(replace("Valor Convênio", '.', ''), ',', '.') AS DOUBLE) AS valor
            FROM '{EMENDAS}/convenios.parquet'
            WHERE regexp_matches("Localidade do gasto", '^.* - [A-Z]{{2}}$')
        )
        SELECT codigo_emenda, municipio, uf,
               sum(valor) / sum(sum(valor)) OVER (PARTITION BY codigo_emenda) AS fracao
        FROM c
        GROUP BY 1, 2, 3
        HAVING sum(valor) > 0
    """)
    # Local de aplicação escrito na emenda; só quando a emenda tem um local só.
    con.sql(f"""
        CREATE OR REPLACE TABLE local_emenda AS
        WITH e AS (
            SELECT "Código da Emenda" AS codigo_emenda,
                   CASE WHEN regexp_matches("Localidade de aplicação do recurso", '^.* - [A-Z]{{2}}$')
                        THEN regexp_extract("Localidade de aplicação do recurso", '^(.*) - ([A-Z]{{2}})$', 1)
                        WHEN "Localidade de aplicação do recurso" ILIKE '%(UF)%' THEN '(estado, sem município)'
                        ELSE '(nacional, sem local definido)' END AS municipio,
                   coalesce(
                       nullif(regexp_extract("Localidade de aplicação do recurso", '^.* - ([A-Z]{{2}})$', 1), ''),
                       -- "ESPÍRITO SANTO (UF)": o nome do estado vale mais que o código, que às vezes falta.
                       n.sigla,
                       u.sigla) AS uf
            FROM '{EMENDAS}/emendas.parquet' e
            LEFT JOIN uf_ibge u ON u.codigo = try_cast(try_cast(e."Código UF IBGE" AS DOUBLE) AS INT)
            LEFT JOIN uf_nome n ON n.nome = upper(strip_accents(trim(
                regexp_extract(e."Localidade de aplicação do recurso", '^(.*)\\(UF\\)\\s*$', 1))))
        )
        SELECT codigo_emenda, any_value(municipio) AS municipio, any_value(uf) AS uf
        FROM e WHERE uf IS NOT NULL OR municipio = '(nacional, sem local definido)'
        GROUP BY 1
        HAVING count(DISTINCT (municipio, uf)) = 1
    """)
    con.sql(f"""
        CREATE OR REPLACE TABLE {saida} AS
        WITH marcados AS (
            SELECT p.*,
                   (upper(strip_accents(coalesce(p.municipio_destino, ''))) = 'BRASILIA'
                    OR coalesce(p.municipio_destino, '') ILIKE 'Sem informa%'
                    -- Quem recebeu fica em outro estado que não o da emenda (ex.: uma fundação
                    -- de outro estado que executa o projeto): vale o local da emenda.
                    -- Prefeitura, fundo municipal e estado ficam onde estão.
                    OR (NOT coalesce({PUBLICO_LOCAL}, FALSE)
                        AND le.uf IS NOT NULL AND p.uf_destino IS DISTINCT FROM le.uf)
                    -- Entidade privada de outro estado que não o do parlamentar, em emenda sem
                    -- estado definido (nacional ou vários locais): a sede dela não diz onde o
                    -- dinheiro foi aplicado (ex.: fundação de apoio de uma universidade).
                    OR (coalesce({ENTIDADE_PRIVADA}, FALSE) AND le.uf IS NULL
                        AND ua.uf IS NOT NULL AND p.uf_destino IS DISTINCT FROM ua.uf)
                    OR p.favorecido ILIKE '%CAIXA ECONOMICA FEDERAL%'
                    OR p.favorecido ILIKE '%BANCO DO BRASIL%'
                    -- Empresas fornecedoras: o endereço da empresa não é onde o dinheiro foi aplicado
                    -- (ex.: um órgão federal compra equipamentos de uma fábrica em outro estado).
                    OR p.natureza ILIKE '%Empres%'
                    OR p.natureza ILIKE '%Sociedade An%nima%'
                    OR p.natureza ILIKE '%Limitada%'
                    OR p.natureza ILIKE '%EIRELI%'
                    -- Órgãos e entidades federais: executam a emenda, não são o destino final.
                    -- (Cuidado: "Estadual ou do Distrito Federal" é governo de estado, e fica.)
                    OR (p.natureza ILIKE '%Federal%' AND p.natureza NOT ILIKE '%Distrito Federal%')) AS intermediario
            FROM {origem} p
            LEFT JOIN local_emenda le USING (codigo_emenda)
            LEFT JOIN uf_autor_emenda ua USING (codigo_emenda)
        )
        -- Pagamentos diretos ao município, ao estado ou à entidade do lugar: ficam onde estão.
        SELECT * EXCLUDE (intermediario), uf_destino AS uf_aplicacao,
               municipio_destino AS municipio_aplicacao, 'favorecido' AS origem_local
        FROM marcados WHERE NOT intermediario
        UNION ALL BY NAME
        -- Intermediários com convênio: divididos entre os locais dos convênios.
        SELECT m.* EXCLUDE (intermediario, valor), m.valor * c.fracao AS valor,
               c.uf AS uf_aplicacao, c.municipio AS municipio_aplicacao, 'convênio' AS origem_local
        FROM marcados m JOIN local_convenio c USING (codigo_emenda)
        WHERE m.intermediario
        UNION ALL BY NAME
        -- Intermediários sem convênio: local escrito na emenda; sem ele, fica onde foi pago.
        SELECT m.* EXCLUDE (intermediario),
               CASE WHEN e.codigo_emenda IS NOT NULL THEN e.uf ELSE NULL END AS uf_aplicacao,
               CASE WHEN e.codigo_emenda IS NOT NULL THEN e.municipio ELSE '(local não informado)' END
                   AS municipio_aplicacao,
               CASE WHEN e.codigo_emenda IS NOT NULL THEN 'local da emenda' ELSE 'sem local' END AS origem_local
        FROM marcados m
        LEFT JOIN local_emenda e USING (codigo_emenda)
        WHERE m.intermediario
          AND NOT EXISTS (SELECT 1 FROM local_convenio c WHERE c.codigo_emenda = m.codigo_emenda)
    """)
    print(f"\n=== Onde o dinheiro foi aplicado ({origem}) ===")
    con.sql(f"""
        SELECT origem_local, round(sum(valor) / 1e9, 2) AS bilhoes,
               round(100 * sum(valor) / sum(sum(valor)) OVER (), 1) AS pct
        FROM {saida} GROUP BY 1 ORDER BY 2 DESC
    """).show()
    # Quem foi tratado como intermediário, por natureza jurídica (para conferência).
    con.sql(f"""
        SELECT coalesce(natureza, '?') AS natureza, origem_local, round(sum(valor) / 1e9, 2) AS bilhoes
        FROM {saida} WHERE origem_local <> 'favorecido'
        GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 15
    """).show(max_width=200)
    # Os maiores intermediários pelo nome, e se a cidade deles bate com a da emenda.
    con.sql(f"""
        SELECT favorecido, natureza, origem_local,
               round(100 * avg((upper(strip_accents(municipio_destino)) = upper(strip_accents(municipio_aplicacao)))::INT), 1)
                   AS pct_mesma_cidade,
               round(sum(valor) / 1e9, 2) AS bilhoes
        FROM {saida} WHERE origem_local <> 'favorecido'
        GROUP BY 1, 2, 3 ORDER BY 5 DESC LIMIT 12
    """).show(max_width=220)
    # A divisão entre convênios não pode criar nem sumir com dinheiro.
    con.sql(f"""
        SELECT round(abs((SELECT sum(valor) FROM {origem}) - (SELECT sum(valor) FROM {saida})), 2)
               AS diferenca_total_reais
    """).show()


def exportar_mensal(con: duckdb.DuckDBPyConnection) -> None:
    """Emendas individuais por parlamentar, mês e local de aplicação, desde o primeiro mês do Portal.

    Para o estudo das eleições (transform/fundo_eleitoral.py), que soma o que foi pago
    a cada deputado entre o começo do mandato e a eleição. `municipal` diz se o pagamento
    conta para um município (as mesmas regras das páginas de município).
    """
    con.sql(f"""
        COPY (
            SELECT p.casa, p.parlamentar_id, p.mes, p.uf_aplicacao AS uf,
                   trim(p.municipio_aplicacao) AS municipio,
                   coalesce({LOCAL_DEFINIDO} AND NOT {SO_ESTADO}, FALSE) AS municipal,
                   sum(p.valor) AS valor
            FROM pagamentos_local p
            GROUP BY ALL
        ) TO '{PAINEL}/emendas_parlamentar_mes.parquet' (FORMAT parquet)
    """)
    print("\n=== Emendas individuais ligadas a parlamentar, por ano (R$ bilhões) ===")
    con.sql(f"""
        SELECT year(mes) AS ano, round(sum(valor) / 1e9, 2) AS bilhoes, count(DISTINCT parlamentar_id) AS parlamentares
        FROM '{PAINEL}/emendas_parlamentar_mes.parquet' GROUP BY 1 ORDER BY 1
    """).show()


def main() -> None:
    PAINEL.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()

    # 1. Autor -> parlamentar
    con.sql("CREATE TABLE autor_parlamentar (codigo_autor VARCHAR, nome_autor VARCHAR, casa VARCHAR, parlamentar_id BIGINT, metodo VARCHAR)")
    con.executemany("INSERT INTO autor_parlamentar VALUES (?, ?, ?, ?, ?)", ligar_autores())
    con.sql(f"COPY autor_parlamentar TO '{EMENDAS}/autor_parlamentar.parquet' (FORMAT parquet)")

    # 2. Pagamentos mês a mês, por emenda individual, com o parlamentar ligado.
    #    Valores vêm como texto "17989,00": trocamos a vírgula por ponto.
    #    Quem foi deputado e depois senador tem duas ligações; fica a da Casa
    #    em que a pessoa estava na legislatura do mês do pagamento.
    mandatos(con)
    con.sql("""
        CREATE TABLE ligacoes_duplas AS
        SELECT codigo_autor FROM autor_parlamentar WHERE casa IS NOT NULL
        GROUP BY 1 HAVING count(*) > 1
    """)
    # Nome de quem recebeu (prefeitura, fundo municipal, entidade, órgão federal...).
    # Procuramos a coluna pelo nome, porque o Portal já mudou o cabeçalho antes.
    colunas = [c for (c, *_) in con.sql(f"DESCRIBE '{EMENDAS}/pagamentos_favorecido.parquet'").fetchall()]
    col_nome = next((c for c in colunas if c.lower() in ("favorecido", "nome do favorecido", "nome favorecido")), None)
    nome_favorecido = f'p."{col_nome}"' if col_nome else "NULL::VARCHAR"
    # Natureza jurídica de quem recebeu: separa prefeituras, fundos e entidades do lugar
    # de empresas fornecedoras e órgãos federais (que só executam a emenda).
    natureza = 'p."Natureza Jurídica"' if "Natureza Jurídica" in colunas else "NULL::VARCHAR"
    print(f"Coluna com o nome do favorecido: {col_nome}")
    con.sql(f"""
        CREATE TABLE pagamentos AS
        WITH base AS (
            SELECT p.*, strptime(p."Ano/Mês", '%Y%m')::DATE AS mes_data
            FROM '{EMENDAS}/pagamentos_favorecido.parquet' p
        )
        SELECT a.casa, a.parlamentar_id,
               p."Código da Emenda"              AS codigo_emenda,
               p."Tipo de Emenda"                AS tipo_emenda,
               p.mes_data                        AS mes,
               p."UF Favorecido"                 AS uf_destino,
               p."Município Favorecido"          AS municipio_destino,
               {nome_favorecido}                 AS favorecido,
               {natureza}                        AS natureza,
               replace(p."Valor Recebido", ',', '.')::DOUBLE AS valor
        FROM base p
        JOIN autor_parlamentar a ON a.codigo_autor = p."Código do Autor da Emenda"
        WHERE p."Tipo de Emenda" ILIKE 'Emenda Individual%'
          AND a.casa IS NOT NULL
          AND (a.codigo_autor NOT IN (SELECT codigo_autor FROM ligacoes_duplas)
               OR EXISTS (
                   SELECT 1 FROM mandatos m
                   WHERE m.casa = a.casa AND m.parlamentar_id = a.parlamentar_id
                     -- legislatura do mês: 56 de fev/2019 a jan/2023, 57 de fev/2023 a jan/2027...
                     AND m.legislatura = 56 + floor(datediff('month', DATE '2019-02-01', p.mes_data) / 48)
               ))
    """)

    print("=== Ligação autor -> parlamentar (emendas individuais) ===")
    cobertura = con.sql(f"""
        WITH valor_autor AS (
            SELECT "Código do Autor da Emenda" AS codigo_autor,
                   sum(replace("Valor Recebido", ',', '.')::DOUBLE) AS valor
            FROM '{EMENDAS}/pagamentos_favorecido.parquet'
            WHERE "Tipo de Emenda" ILIKE 'Emenda Individual%'
              AND "Ano/Mês" >= '201902'
            GROUP BY 1
        )
        SELECT a.metodo, count(DISTINCT a.codigo_autor) AS autores,
               round(sum(v.valor) / 1e9, 2) AS bilhoes_pagos,
               round(100 * sum(v.valor) / sum(sum(v.valor)) OVER (), 1) AS pct_do_valor
        FROM (SELECT DISTINCT codigo_autor, metodo FROM autor_parlamentar) a
        JOIN valor_autor v USING (codigo_autor)
        GROUP BY 1 ORDER BY 3 DESC NULLS LAST
    """)
    cobertura.show()
    # O site mostra quanto do dinheiro conseguimos ligar a um parlamentar.
    sem_ligacao = sum(pct for metodo, _, _, pct in cobertura.fetchall() if metodo in ("ambíguo", "não encontrado"))
    (PAINEL / "emendas_cobertura.json").write_text(
        json.dumps({"pct_valor_ligado": round(100 - sem_ligacao, 1)}, ensure_ascii=False)
    )
    print("Exemplos de autores sem ligação (os de maior valor):")
    con.sql(f"""
        SELECT a.nome_autor, a.metodo,
               round(sum(replace(p."Valor Recebido", ',', '.')::DOUBLE) / 1e6, 1) AS milhoes
        FROM autor_parlamentar a
        JOIN '{EMENDAS}/pagamentos_favorecido.parquet' p ON p."Código do Autor da Emenda" = a.codigo_autor
        WHERE a.casa IS NULL AND p."Ano/Mês" >= '201902'
        GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 15
    """).show(max_width=160)
    print("Autores ambíguos e seus candidatos (para conferir e, se for o caso, pôr em seeds/autores_emendas.csv):")
    nomes_de = {(p["casa"], p["id"]): sorted(p["nomes"]) for p in candidatos()}
    for codigo, achados in sorted(AMBIGUOS.items()):
        print(f"  {codigo}: " + " | ".join(f"{c} {i} {nomes_de.get((c, i), [])[:2]}" for c, i in achados))

    # Estado do autor de cada emenda individual (o mais recente, se mudou de estado).
    con.sql(f"""
        CREATE OR REPLACE TABLE uf_autor_emenda AS
        WITH uf_parl AS (
            SELECT 'camara' AS casa, deputado_id AS id, arg_max(uf, governo) AS uf
            FROM '{PAINEL}/governismo.parquet' GROUP BY 2
            UNION ALL
            SELECT 'senado', senador_id, arg_max(uf, governo) FROM '{PAINEL}/senado_governismo.parquet' GROUP BY 2
        )
        SELECT p.codigo_emenda, any_value(u.uf) AS uf
        FROM (SELECT DISTINCT codigo_emenda, casa, parlamentar_id FROM pagamentos) p
        JOIN uf_parl u ON u.casa = p.casa AND u.id = p.parlamentar_id
        GROUP BY 1 HAVING count(DISTINCT u.uf) = 1
    """)
    localizar_pagamentos(con)

    # 3. Total pago por parlamentar e governo, por tipo de emenda individual.
    con.sql(f"""
        CREATE TABLE emendas_parlamentar AS
        SELECT p.casa, p.parlamentar_id, gv.mandato AS governo,
               sum(p.valor) AS total_pago,
               sum(p.valor) FILTER (WHERE p.tipo_emenda ILIKE '%Especiais%') AS pago_transferencia_especial,
               sum(p.valor) FILTER (WHERE p.tipo_emenda ILIKE '%Finalidade Definida%') AS pago_finalidade_definida,
               count(DISTINCT (p.municipio_aplicacao, p.uf_aplicacao))
                   FILTER (WHERE p.municipio_aplicacao IS NOT NULL
                           AND NOT starts_with(p.municipio_aplicacao, '(')
                           AND NOT {SO_ESTADO}) AS municipios_atendidos
        FROM pagamentos_local p
        JOIN read_csv('{GOVERNOS}') gv
          ON p.mes BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')
        GROUP BY 1, 2, 3
    """)
    con.sql(f"COPY emendas_parlamentar TO '{PAINEL}/emendas_parlamentar.parquet' (FORMAT parquet)")

    # 3b. Para onde foi o dinheiro de cada parlamentar: município e estado de quem recebeu.
    #     Sem município, o favorecido é o próprio estado ou um órgão estadual.
    con.sql(f"""
        COPY (
            -- Primeiro somamos por favorecido; depois juntamos por município,
            -- guardando os nomes dos três favorecidos que mais receberam ali.
            WITH por_favorecido AS (
                SELECT p.casa, p.parlamentar_id, gv.mandato AS governo,
                       p.uf_aplicacao AS uf,
                       -- Governo do estado e órgãos estaduais: o endereço é a capital, mas o
                       -- dinheiro pode ir para qualquer lugar do estado.
                       CASE WHEN {SO_ESTADO} THEN '(estado, sem município)'
                            ELSE coalesce(nullif(trim(p.municipio_aplicacao), ''), '(estado, sem município)')
                       END AS municipio,
                       p.favorecido,
                       sum(p.valor) AS total,
                       coalesce(sum(p.valor) FILTER (WHERE p.tipo_emenda ILIKE '%Especiais%'), 0) AS pix
                FROM pagamentos_local p
                JOIN read_csv('{GOVERNOS}') gv
                  ON p.mes BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')
                GROUP BY 1, 2, 3, 4, 5, 6
            )
            SELECT casa, parlamentar_id, governo, uf, municipio,
                   sum(total) AS total,
                   sum(pix) AS pix,
                   sum(total) - sum(pix) AS finalidade,
                   -- Explica, por exemplo, dinheiro "em Brasília" que foi para um órgão federal executar.
                   array_to_string(list_slice(list(favorecido ORDER BY total DESC)
                                              FILTER (WHERE favorecido IS NOT NULL), 1, 3), ' · ') AS favorecidos
            FROM por_favorecido
            GROUP BY 1, 2, 3, 4, 5
            HAVING sum(total) > 0
        ) TO '{PAINEL}/emendas_destinos.parquet' (FORMAT parquet)
    """)


    # Conferência geral: dinheiro de cada deputado aplicado fora do estado dele.
    # Emenda individual quase sempre vai para o próprio estado; o que sobra aqui
    # é para olhar à mão (pode ser legítimo, como hospitais de referência nacional).
    print("\n=== Deputados com mais dinheiro aplicado fora do próprio estado ===")
    con.sql(f"""
        WITH uf_dep AS (
            SELECT DISTINCT ON (deputado_id) deputado_id, uf FROM '{PAINEL}/governismo.parquet'
            ORDER BY deputado_id, governo DESC
        ),
        fora AS (
            SELECT p.parlamentar_id, d.uf AS uf_deputado,
                   sum(p.valor) AS total,
                   sum(p.valor) FILTER (WHERE p.uf_aplicacao IS NOT NULL AND p.uf_aplicacao <> d.uf) AS fora
            FROM pagamentos_local p JOIN uf_dep d ON d.deputado_id = p.parlamentar_id
            WHERE p.casa = 'camara'
            GROUP BY 1, 2
        )
        SELECT parlamentar_id, uf_deputado, round(total / 1e6, 1) AS total_mi,
               round(coalesce(fora, 0) / 1e6, 1) AS fora_mi,
               round(100 * coalesce(fora, 0) / total, 1) AS pct_fora
        FROM fora ORDER BY pct_fora DESC LIMIT 15
    """).show()
    con.sql(f"""
        WITH uf_dep AS (
            SELECT DISTINCT ON (deputado_id) deputado_id, uf FROM '{PAINEL}/governismo.parquet'
            ORDER BY deputado_id, governo DESC
        )
        SELECT round(100 * sum(p.valor) FILTER (WHERE p.uf_aplicacao IS NOT NULL AND p.uf_aplicacao <> d.uf)
                     / sum(p.valor), 2) AS pct_fora_do_estado_geral
        FROM pagamentos_local p JOIN uf_dep d ON d.deputado_id = p.parlamentar_id
        WHERE p.casa = 'camara'
    """).show()
    print("Principais favorecidos fora do estado do deputado:")
    con.sql(f"""
        WITH uf_dep AS (
            SELECT DISTINCT ON (deputado_id) deputado_id, uf FROM '{PAINEL}/governismo.parquet'
            ORDER BY deputado_id, governo DESC
        )
        SELECT p.favorecido, p.natureza, p.origem_local, round(sum(p.valor) / 1e6, 1) AS mi
        FROM pagamentos_local p JOIN uf_dep d ON d.deputado_id = p.parlamentar_id
        WHERE p.casa = 'camara' AND p.uf_aplicacao IS NOT NULL AND p.uf_aplicacao <> d.uf
        GROUP BY 1, 2, 3 ORDER BY 4 DESC LIMIT 15
    """).show(max_width=200)

    # 4. Total por estado onde o dinheiro foi aplicado e governo (todas as emendas, não só individuais).
    con.sql(f"""
        CREATE TABLE todos_pagamentos AS
        SELECT p."Código da Emenda" AS codigo_emenda, p."Tipo de Emenda" AS tipo_emenda,
               strptime(p."Ano/Mês", '%Y%m')::DATE AS mes,
               p."UF Favorecido" AS uf_destino, p."Município Favorecido" AS municipio_destino,
               {nome_favorecido} AS favorecido,
               {natureza} AS natureza,
               replace(p."Valor Recebido", ',', '.')::DOUBLE AS valor
        FROM '{EMENDAS}/pagamentos_favorecido.parquet' p
    """)
    localizar_pagamentos(con, "todos_pagamentos", "todos_pagamentos_local")
    con.sql(f"""
        COPY (
            SELECT p.uf_aplicacao AS uf, gv.mandato AS governo, p.tipo_emenda,
                   sum(p.valor) AS total_pago
            FROM todos_pagamentos_local p
            JOIN read_csv('{GOVERNOS}') gv
              ON p.mes BETWEEN gv.inicio::DATE AND coalesce(gv.fim::DATE, DATE '2099-12-31')
            GROUP BY 1, 2, 3
        ) TO '{PAINEL}/emendas_uf.parquet' (FORMAT parquet)
    """)
    exportar_municipios(con)
    exportar_mensal(con)


    # 5. Para cada voto comparável de deputado: pago no mês anterior, no mês e no seguinte.
    con.sql("""
        CREATE TABLE pago_mes AS
        SELECT parlamentar_id AS deputado_id, mes, sum(valor) AS valor
        FROM pagamentos WHERE casa = 'camara' GROUP BY 1, 2
    """)
    # Meses em volta da votação: de 3 antes (m3) a 3 depois (p3). Os de -1, 0 e +1
    # mantêm os nomes antigos; os outros servem ao "estudo de evento" do modelo.
    deslocamentos = {
        "pago_m3": -3, "pago_m2": -2, "pago_mes_anterior": -1, "pago_mes": 0,
        "pago_mes_seguinte": 1, "pago_p2": 2, "pago_p3": 3,
    }
    colunas = ",\n".join(f"coalesce(t{i}.valor, 0) AS {nome}" for i, nome in enumerate(deslocamentos))
    juncoes = "\n".join(
        f"LEFT JOIN pago_mes t{i} ON t{i}.deputado_id = v.deputado_id "
        f"AND t{i}.mes = date_trunc('month', v.data) + INTERVAL ({k}) MONTH"
        for i, k in enumerate(deslocamentos.values())
    )
    con.sql(f"""
        COPY (
            SELECT v.deputado_id, v.idVotacao, v.data, v.governo, v.partido, v.uf,
                   v.seguiu_governo::INT AS seguiu,
                   {colunas}
            FROM '{PAINEL}/votos_deputados.parquet' v
            {juncoes}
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
            WHERE g.governo = (SELECT mandato FROM read_csv('{GOVERNOS}') WHERE current_date BETWEEN inicio::DATE AND coalesce(fim::DATE, DATE '2099-12-31'))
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
