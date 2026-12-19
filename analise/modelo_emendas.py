"""Emendas pagas × voto com o governo: o modelo estatístico principal.

Pergunta: no mês seguinte a um pagamento de emenda, o MESMO deputado vota mais
vezes com o governo do que nos meses em que não recebeu?

Como funciona, em linguagem simples:
- Cada linha é um voto de um deputado (seguiu o governo = 1, contrariou = 0).
- Comparamos cada deputado com ele mesmo (efeito fixo do deputado): quem é da
  base vota mais com o governo sempre, e isso não pode ser confundido com o
  efeito do dinheiro.
- Comparamos deputados dentro da mesma votação (efeito fixo da votação):
  votações fáceis, que quase todo mundo aprova, não distorcem o resultado.
- Teste de controle: o pagamento do mês SEGUINTE não pode "explicar" o voto
  de hoje. Se explicar, o modelo está pegando outra coisa, não o dinheiro.

O resultado é uma associação estatística, não prova de troca de voto.

Como rodar:
    uv run python -m analise.modelo_emendas
"""

import json
from pathlib import Path

import duckdb
import pyfixest as pf

PAINEL = Path("data/parquet/painel")
SAIDA = PAINEL / "modelo_emendas.json"

# Duas formas de medir o pagamento, cada uma com sua pergunta:
# - "recebeu": houve algum pagamento no mês (sim ou não)?
# - "milhões": quanto foi pago, em R$ milhões (o efeito é por R$ 1 milhão a mais).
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


def carregar(governo: str):
    """Votos comparáveis de um governo, com indicadores de pagamento (1 = recebeu algo)."""
    return duckdb.sql(f"""
        SELECT deputado_id, idVotacao, seguiu,
               (pago_mes_anterior > 0)::INT AS recebeu_mes_anterior,
               (pago_mes > 0)::INT          AS recebeu_no_mes,
               (pago_mes_seguinte > 0)::INT AS recebeu_mes_seguinte,
               pago_mes_anterior / 1e6      AS mi_mes_anterior,
               pago_mes / 1e6               AS mi_no_mes,
               pago_mes_seguinte / 1e6      AS mi_mes_seguinte
        FROM '{PAINEL}/votos_com_emendas.parquet'
        WHERE governo = '{governo}'
    """).df()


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
            "modelos": {},
        }
        for nome, formula in ESPECIFICACOES.items():
            # Erros-padrão agrupados por deputado: votos do mesmo deputado não são independentes.
            modelo = pf.feols(formula + EFEITOS_FIXOS, data=dados, vcov={"CRV1": "deputado_id"})
            tabela = modelo.tidy()
            print(f"-- {nome}\n" + tabela.round(4).to_string())
            item["modelos"][nome] = [
                {
                    "variavel": var,
                    "descricao": NOMES[var],
                    # Multiplicamos por 100: o efeito vira "pontos percentuais".
                    "efeito_pp": round(100 * float(linha["Estimate"]), 3),
                    "ic95_pp": [round(100 * float(linha["2.5%"]), 3), round(100 * float(linha["97.5%"]), 3)],
                    "p_valor": round(float(linha["Pr(>|t|)"]), 4),
                }
                for var, linha in tabela.iterrows()
            ]
        resultados.append(item)
    SAIDA.write_text(json.dumps(resultados, ensure_ascii=False, indent=2))
    print(f"\nResultados gravados em {SAIDA}")


if __name__ == "__main__":
    main()
