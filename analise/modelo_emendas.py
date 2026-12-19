"""Emendas pagas × voto com o governo: o modelo estatístico principal e os testes de robustez.

Pergunta: no mês seguinte a um pagamento de emenda, o MESMO deputado vota mais
vezes com o governo do que nos outros meses?

Como funciona, em linguagem simples:
- Cada linha é um voto de um deputado (seguiu o governo = 1, contrariou = 0).
- Comparamos cada deputado com ele mesmo (efeito fixo do deputado): quem é da
  base vota mais com o governo sempre, e isso não pode ser confundido com o
  efeito do dinheiro.
- Comparamos deputados dentro da mesma votação (efeito fixo da votação): isso
  também tira tudo o que é comum a um mês (fim de ano, recesso, eleições).
- Teste de controle: o pagamento do mês SEGUINTE. Se ele também aparece ligado
  ao voto, o padrão pode vir de outra coisa (tendências de cada deputado ou
  partido, ou pagamentos feitos depois das votações).
- Testes de robustez: a mesma conta com outros controles. Um resultado que só
  aparece numa versão do modelo não é sólido.

O resultado é uma associação estatística, não prova de troca de voto.

Como rodar:
    uv run python -m analise.modelo_emendas
"""

import json
from pathlib import Path

import duckdb
import numpy as np
import pyfixest as pf

PAINEL = Path("data/parquet/painel")
SAIDA = PAINEL / "modelo_emendas.json"

# Duas medidas do pagamento, cada uma com sua pergunta:
# - "recebeu": houve algum pagamento no mês (sim ou não)?
# - "milhoes": quanto foi pago, em R$ milhões (o efeito é por R$ 1 milhão a mais).
EFEITOS_FIXOS = "| deputado_id + idVotacao"
ESPECIFICACOES = {
    "recebeu": "seguiu ~ recebeu_mes_anterior + recebeu_no_mes + recebeu_mes_seguinte",
    "milhoes": "seguiu ~ mi_mes_anterior + mi_no_mes + mi_mes_seguinte",
}
NOMES = {
    "recebeu_mes_anterior": "Recebeu pagamento no mês anterior à votação",
    "recebeu_no_mes": "Recebeu pagamento no mesmo mês da votação",
    "recebeu_mes_seguinte": "Recebeu pagamento no mês seguinte (teste de controle)",
    "mi_mes_anterior": "R$ 1 milhão a mais pago no mês anterior à votação",
    "mi_no_mes": "R$ 1 milhão a mais pago no mesmo mês da votação",
    "mi_mes_seguinte": "R$ 1 milhão a mais pago no mês seguinte (teste de controle)",
}

# Versões alternativas do modelo em R$ milhões. Cada uma muda uma escolha:
# se o resultado principal for sólido, ele deve aparecer na maioria delas.
FORMULA_MI = "seguiu ~ mi_mes_anterior + mi_no_mes + mi_mes_seguinte"
ROBUSTEZ = {
    "erro_duas_vias": {
        "descricao": "Erro-padrão agrupado por deputado e por mês (choques comuns do mês)",
        "formula": FORMULA_MI + EFEITOS_FIXOS, "vcov": {"CRV1": "deputado_id+mes"},
    },
    "deputado_ano": {
        "descricao": "Cada deputado comparado com ele mesmo dentro de cada ano (tira tendências do deputado)",
        "formula": FORMULA_MI + "| deputado_id^ano + idVotacao", "vcov": {"CRV1": "deputado_id"},
    },
    "partido_votacao": {
        "descricao": "Deputados comparados só com colegas do mesmo partido na mesma votação",
        "formula": FORMULA_MI + "| deputado_id + partido^idVotacao", "vcov": {"CRV1": "deputado_id"},
    },
    "log": {
        "descricao": "Valor em escala logarítmica (meses de pagamento muito alto pesam menos)",
        "formula": "seguiu ~ log_mes_anterior + log_no_mes + log_mes_seguinte" + EFEITOS_FIXOS,
        "vcov": {"CRV1": "deputado_id"},
    },
    "sem_primeiro_ano": {
        "descricao": "Sem o primeiro ano de cada legislatura (2019 e 2023), quando novatos quase não recebem",
        "formula": FORMULA_MI + EFEITOS_FIXOS, "vcov": {"CRV1": "deputado_id"}, "filtro": "~primeiro_ano",
    },
    "sem_meses_extremos": {
        "descricao": "Valores mensais limitados ao percentil 99 (poucos meses enormes não decidem o resultado)",
        "formula": "seguiu ~ w_mes_anterior + w_no_mes + w_mes_seguinte" + EFEITOS_FIXOS,
        "vcov": {"CRV1": "deputado_id"},
    },
}
EVENTO = ["pago_m3", "pago_m2", "pago_mes_anterior", "pago_mes", "pago_mes_seguinte", "pago_p2", "pago_p3"]
ROTULO_EVENTO = {"pago_m3": -3, "pago_m2": -2, "pago_mes_anterior": -1, "pago_mes": 0,
                 "pago_mes_seguinte": 1, "pago_p2": 2, "pago_p3": 3}


def carregar(governo: str):
    """Votos comparáveis de um governo, com as medidas de pagamento."""
    dados = duckdb.sql(f"""
        SELECT deputado_id, idVotacao, seguiu, coalesce(partido, '?') AS partido,
               year(data) AS ano, strftime(data, '%Y-%m') AS mes,
               year(data) IN (2019, 2023, 2027) AS primeiro_ano,
               (pago_mes_anterior > 0)::INT AS recebeu_mes_anterior,
               (pago_mes > 0)::INT          AS recebeu_no_mes,
               (pago_mes_seguinte > 0)::INT AS recebeu_mes_seguinte,
               pago_mes_anterior / 1e6      AS mi_mes_anterior,
               pago_mes / 1e6               AS mi_no_mes,
               pago_mes_seguinte / 1e6      AS mi_mes_seguinte,
               {", ".join(f"{c} / 1e6 AS ev_{c}" for c in EVENTO)}
        FROM '{PAINEL}/votos_com_emendas.parquet'
        WHERE governo = '{governo}'
    """).df()
    for sufixo in ("mes_anterior", "no_mes", "mes_seguinte"):
        dados[f"log_{sufixo}"] = np.log1p(dados[f"mi_{sufixo}"])
    # Limite no percentil 99 dos meses com pagamento (o mesmo limite para as três colunas).
    positivos = dados.loc[dados.mi_no_mes > 0, "mi_no_mes"]
    teto = float(positivos.quantile(0.99)) if len(positivos) else 0.0
    for sufixo in ("mes_anterior", "no_mes", "mes_seguinte"):
        dados[f"w_{sufixo}"] = dados[f"mi_{sufixo}"].clip(upper=teto)
    return dados


def coeficiente(tabela, var: str, descricao: str) -> dict:
    linha = tabela.loc[var]
    return {
        "variavel": var,
        "descricao": descricao,
        # Multiplicamos por 100: o efeito vira "pontos percentuais".
        "efeito_pp": round(100 * float(linha["Estimate"]), 3),
        "ic95_pp": [round(100 * float(linha["2.5%"]), 3), round(100 * float(linha["97.5%"]), 3)],
        "p_valor": round(float(linha["Pr(>|t|)"]), 4),
    }


def pagamento_tipico(dados) -> dict:
    """Quanto um deputado recebe num mês em que recebe algo (mediana e percentil 90), em R$ milhões."""
    meses = dados.drop_duplicates(["deputado_id", "mes"])
    positivos = meses.loc[meses.mi_no_mes > 0, "mi_no_mes"]
    if positivos.empty:
        return {"mediana_mi": None, "p90_mi": None}
    return {"mediana_mi": round(float(positivos.median()), 2), "p90_mi": round(float(positivos.quantile(0.9)), 2)}


def main() -> None:
    governos = [g for (g,) in duckdb.sql(
        f"SELECT DISTINCT governo FROM '{PAINEL}/votos_com_emendas.parquet' WHERE governo IS NOT NULL ORDER BY 1"
    ).fetchall()]
    resultados = []
    for governo in governos:
        dados = carregar(governo)
        n_dep = int(dados.deputado_id.nunique())
        print(f"\n=== {governo}: {len(dados):,} votos, {n_dep} deputados ===".replace(",", "."))
        item = {
            "governo": governo,
            "votos": len(dados),
            "deputados": n_dep,
            "pct_seguiu": round(100 * float(dados.seguiu.mean()), 1),
            "pct_votos_com_pagamento_no_mes_anterior": round(100 * float(dados.recebeu_mes_anterior.mean()), 1),
            "pagamento_tipico": pagamento_tipico(dados),
            "modelos": {},
            "robustez": [],
            "evento": [],
        }
        for nome, formula in ESPECIFICACOES.items():
            # Erros-padrão agrupados por deputado: votos do mesmo deputado não são independentes.
            modelo = pf.feols(formula + EFEITOS_FIXOS, data=dados, vcov={"CRV1": "deputado_id"})
            tabela = modelo.tidy()
            print(f"-- {nome}\n" + tabela.round(4).to_string())
            item["modelos"][nome] = [coeficiente(tabela, var, NOMES[var]) for var in tabela.index]

        for nome, spec in ROBUSTEZ.items():
            base = dados.query(spec["filtro"]) if "filtro" in spec else dados
            try:
                tabela = pf.feols(spec["formula"], data=base, vcov=spec["vcov"]).tidy()
            except Exception as erro:  # noqa: BLE001 - uma versão que não roda não deve derrubar as outras
                print(f"-- robustez {nome}: não rodou ({erro})")
                continue
            anterior, seguinte = tabela.index[0], tabela.index[2]
            print(f"-- robustez {nome}\n" + tabela.round(4).to_string())
            item["robustez"].append({
                "nome": nome,
                "descricao": spec["descricao"],
                "mes_anterior": coeficiente(tabela, anterior, "mês anterior"),
                "controle": coeficiente(tabela, seguinte, "mês seguinte"),
            })

        # Estudo de evento: pagamentos de 3 meses antes a 3 meses depois, todos juntos.
        formula = "seguiu ~ " + " + ".join(f"ev_{c}" for c in EVENTO) + EFEITOS_FIXOS
        tabela = pf.feols(formula, data=dados, vcov={"CRV1": "deputado_id"}).tidy()
        print("-- estudo de evento\n" + tabela.round(4).to_string())
        item["evento"] = [
            {"mes": ROTULO_EVENTO[c], **coeficiente(tabela, f"ev_{c}", f"pagamento no mês {ROTULO_EVENTO[c]:+d}")}
            for c in EVENTO
        ]
        resultados.append(item)
    SAIDA.write_text(json.dumps(resultados, ensure_ascii=False, indent=2))
    print(f"\nResultados gravados em {SAIDA}")


if __name__ == "__main__":
    main()
