"""Coletor do Senado: votações nominais do plenário, votos e orientações.

O Senado não publica arquivos anuais prontos como a Câmara. Usamos a API,
mês a mês, em dois serviços:

    /votacao                                   votações e o voto de cada senador
    /plenario/votacao/orientacaoBancada/...    orientação de cada liderança

As duas respostas se ligam pelo campo sequencialVotacao.

Como rodar:
    uv run python -m coleta.senado --anos 2025 2026
"""

import argparse
import calendar
import json
import sys
from pathlib import Path

import duckdb
import httpx

from coleta.comum import TEMPO, ano_fechado, pedir_json

BASE = "https://legis.senado.leg.br/dadosabertos"
PASTA_BRUTO = Path("data/raw/senado")
PASTA_PARQUET = Path("data/parquet/senado")


def meses(ano: int) -> list[tuple[str, str]]:
    """Primeiro e último dia de cada mês do ano, no formato AAAA-MM-DD."""
    saida = []
    for mes in range(1, 13):
        ultimo = calendar.monthrange(ano, mes)[1]  # 28, 29, 30 ou 31
        saida.append((f"{ano}-{mes:02d}-01", f"{ano}-{mes:02d}-{ultimo:02d}"))
    return saida


def baixar_mes(cliente: httpx.Client, inicio: str, fim: str, forcar: bool) -> tuple[list, list]:
    """Baixa (ou reaproveita do cache) as votações e as orientações de um mês."""
    mes = inicio[:7]  # "2025-03"
    arq_vot = PASTA_BRUTO / f"votacao-{mes}.json"
    arq_ori = PASTA_BRUTO / f"orientacao-{mes}.json"

    if not (arq_vot.exists() and arq_ori.exists() and ano_fechado(int(inicio[:4])) and not forcar):
        votacoes = pedir_json(cliente, f"{BASE}/votacao", {"dataInicio": inicio, "dataFim": fim})
        # O serviço de orientação usa datas sem hífen: 20250301.
        url_ori = f"{BASE}/plenario/votacao/orientacaoBancada/{inicio.replace('-', '')}/{fim.replace('-', '')}.json"
        orientacoes = pedir_json(cliente, url_ori)
        arq_vot.write_text(json.dumps(votacoes, ensure_ascii=False))
        arq_ori.write_text(json.dumps(orientacoes, ensure_ascii=False))

    votacoes = json.loads(arq_vot.read_text())
    # Mês sem votação pode vir como lista vazia ou sem a chave "votacoes".
    orientacoes = (json.loads(arq_ori.read_text()) or {}).get("votacoes") or []
    return votacoes or [], orientacoes


def achatar(votacoes: list, orientacoes: list) -> tuple[list, list, list]:
    """Transforma o JSON aninhado em três listas de linhas (uma por tabela)."""
    linhas_vot, linhas_votos, linhas_ori = [], [], []

    for v in votacoes:
        linhas_vot.append({
            "idVotacao": v.get("sequencialVotacao"),
            "data": v.get("dataSessao"),
            "projeto": v.get("identificacao"),          # ex.: "PEC 18/2024"
            "tipo_projeto": v.get("sigla"),
            "ementa": v.get("ementa"),
            "descricao": v.get("descricaoVotacao"),
            "resultado": v.get("resultadoVotacao"),     # A = aprovada, R = rejeitada
            "secreta": v.get("votacaoSecreta"),
            "codigoMateria": v.get("codigoMateria"),
        })
        for voto in v.get("votos") or []:
            linhas_votos.append({
                "idVotacao": v.get("sequencialVotacao"),
                "senador_id": voto.get("codigoParlamentar"),
                "nome": voto.get("nomeParlamentar"),
                "partido": voto.get("siglaPartidoParlamentar"),
                "uf": voto.get("siglaUFParlamentar"),
                "voto": voto.get("siglaVotoParlamentar"),
            })

    for o in orientacoes:
        for orientacao in o.get("orientacoesLideranca") or []:
            linhas_ori.append({
                "idVotacao": o.get("sequencialVotacao"),
                "bancada": orientacao.get("partido"),
                "orientacao": orientacao.get("voto"),
            })
    return linhas_vot, linhas_votos, linhas_ori


def gravar(linhas: list, nome: str) -> int:
    """Grava as linhas em JSON Lines e converte para Parquet com o DuckDB."""
    bruto = PASTA_BRUTO / f"{nome}.jsonl"
    with bruto.open("w") as saida:
        for linha in linhas:
            saida.write(json.dumps(linha, ensure_ascii=False) + "\n")
    if not linhas:
        return 0
    duckdb.sql(f"COPY (SELECT * FROM read_json('{bruto}')) TO '{PASTA_PARQUET / nome}.parquet' (FORMAT parquet)")
    return len(linhas)


def coletar(anos: list[int], forcar: bool = False) -> list[str]:
    PASTA_BRUTO.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    falhas = []

    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
        for ano in anos:
            todas_vot, todos_votos, todas_ori = [], [], []
            for inicio, fim in meses(ano):
                try:
                    votacoes, orientacoes = baixar_mes(cliente, inicio, fim, forcar)
                except (httpx.HTTPError, json.JSONDecodeError) as erro:
                    print(f"{inicio[:7]}: FALHOU. {type(erro).__name__}: {erro}")
                    falhas.append(inicio[:7])
                    continue
                v, vt, o = achatar(votacoes, orientacoes)
                todas_vot += v
                todos_votos += vt
                todas_ori += o

            n_vot = gravar(todas_vot, f"votacoes-{ano}")
            n_votos = gravar(todos_votos, f"votos-{ano}")
            n_ori = gravar(todas_ori, f"orientacoes-{ano}")
            print(f"{ano}: {n_vot} votações, {n_votos} votos, {n_ori} orientações")
    return falhas


def coletar_senadores(legislaturas: list[int]) -> None:
    """Senadores de cada legislatura, com o nome completo (para ligar às emendas)."""
    PASTA_BRUTO.mkdir(parents=True, exist_ok=True)
    PASTA_PARQUET.mkdir(parents=True, exist_ok=True)
    linhas = []
    with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
        for leg in legislaturas:
            resposta = pedir_json(cliente, f"{BASE}/senador/lista/legislatura/{leg}.json")
            lista = resposta["ListaParlamentarLegislatura"]["Parlamentares"]["Parlamentar"]
            for p in lista:
                ident = p.get("IdentificacaoParlamentar", {})
                linhas.append({
                    "senador_id": int(ident.get("CodigoParlamentar")),
                    "nome": ident.get("NomeParlamentar"),
                    "nome_completo": ident.get("NomeCompletoParlamentar"),
                    "legislatura": leg,
                })
            print(f"senadores legislatura {leg}: {len(lista)}")
    n = gravar(linhas, "senadores")
    print(f"senadores: {n} linhas")

    # Quem está no exercício do mandato hoje (81 cadeiras, titulares ou suplentes).
    # Se falhar, fica a lista de ontem (ou nenhuma: o site então mostra todos).
    try:
        with httpx.Client(timeout=TEMPO, follow_redirects=True) as cliente:
            resposta = pedir_json(cliente, f"{BASE}/senador/lista/atual.json")
    except httpx.HTTPError as erro:
        print(f"senadores em exercício: a API falhou ({erro!r}); mantida a lista anterior, se houver")
        return
    atuais = resposta["ListaParlamentarEmExercicio"]["Parlamentares"]["Parlamentar"]
    n = gravar(
        [{"senador_id": int(p["IdentificacaoParlamentar"]["CodigoParlamentar"])} for p in atuais],
        "senadores_em_exercicio",
    )
    print(f"senadores em exercício hoje: {n}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Coleta votações do Senado.")
    parser.add_argument("--anos", type=int, nargs="+")
    parser.add_argument("--senadores", action="store_true", help="coleta a lista de senadores (legislaturas 55 a 57)")
    parser.add_argument("--forcar", action="store_true", help="baixa de novo mesmo os anos fechados")
    args = parser.parse_args()
    if args.senadores:
        coletar_senadores([55, 56, 57])
        return

    falhas = coletar(args.anos, args.forcar)
    if falhas:
        print(f"\nMeses com falha: {', '.join(falhas)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
