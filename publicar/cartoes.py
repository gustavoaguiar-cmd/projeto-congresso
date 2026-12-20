"""Imagens de compartilhamento (1200 × 630) de cada deputado, senador e município.

Quando alguém manda o link de uma página no WhatsApp ou numa rede social, aparece
esta imagem com os números principais. Roda depois do build e grava em
site/dist/compartilhar/ (o endereço que o cabeçalho de cada página aponta).

Como rodar:
    uv run python -m publicar.cartoes
"""

import json
import subprocess
import textwrap
from pathlib import Path

import duckdb
from PIL import Image, ImageDraw, ImageFont

PAINEL = Path("data/parquet/painel")
GOVERNOS = "seeds/governos.csv"
DIST = Path("site/dist")
SAIDA = DIST / "compartilhar"
LARGURA, ALTURA = 1200, 630

TINTA, SUAVE, PRIMARIA, CLARA = "#0f172a", "#475569", "#0f766e", "#ccfbf1"


def fonte(negrito: bool) -> str:
    """Caminho da fonte DejaVu (vem instalada no Ubuntu do GitHub Actions)."""
    nome = "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"
    caminho = Path("/usr/share/fonts/truetype/dejavu") / nome
    if caminho.exists():
        return str(caminho)
    achado = subprocess.run(["fc-match", "-f", "%{file}", "DejaVu Sans:bold" if negrito else "DejaVu Sans"],
                            capture_output=True, text=True, check=False).stdout
    if not achado:
        raise SystemExit("Fonte DejaVu não encontrada (instale fonts-dejavu-core).")
    return achado


FONTES: dict = {}


def f(tamanho: int, negrito: bool = False) -> ImageFont.FreeTypeFont:
    chave = (tamanho, negrito)
    if chave not in FONTES:
        FONTES[chave] = ImageFont.truetype(fonte(negrito), tamanho)
    return FONTES[chave]


def reais(v: float | None) -> str:
    """1.234.567 -> 'R$ 1,2 mi' (como no site)."""
    if v is None:
        return "—"
    v = float(v)

    def n(x: float, casas: int = 1) -> str:
        return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".").removesuffix(",0")
    if abs(v) >= 1e9:
        return f"R$ {n(v / 1e9)} bi"
    if abs(v) >= 1e6:
        return f"R$ {n(v / 1e6)} mi"
    if abs(v) >= 1e3:
        return f"R$ {n(v / 1e3, 0)} mil"
    return f"R$ {n(v, 0)}"


def titulo_ajustado(desenho: ImageDraw.ImageDraw, texto: str, largura: int) -> tuple[list[str], ImageFont.FreeTypeFont]:
    """Quebra o nome em até duas linhas, diminuindo a letra se precisar."""
    for tamanho in (68, 60, 52, 46, 40):
        fonte_t = f(tamanho, True)
        caracteres = max(8, int(largura / (tamanho * 0.58)))
        linhas = textwrap.wrap(texto, caracteres)
        if len(linhas) <= 2 and all(desenho.textlength(linha, font=fonte_t) <= largura for linha in linhas):
            return linhas, fonte_t
    return textwrap.wrap(texto, 40)[:2], f(40, True)


def caber(d: ImageDraw.ImageDraw, texto: str, largura: int, maior: int, menor: int, negrito: bool = False):
    """Maior letra (entre `maior` e `menor`) em que o texto cabe na largura."""
    for tamanho in range(maior, menor - 1, -2):
        if d.textlength(texto, font=f(tamanho, negrito)) <= largura:
            return f(tamanho, negrito)
    return f(menor, negrito)


def cartao(destino: Path, nome: str, subtitulo: str, numeros: list[tuple[str, str]], rodape: str,
           itens: list[str] | None = None) -> None:
    """Desenha um cartão: marca, nome, subtítulo e até dois números grandes com legenda (ou itens)."""
    img = Image.new("RGB", (LARGURA, ALTURA), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 18, ALTURA], fill=PRIMARIA)
    x = 80
    util = LARGURA - 2 * x
    d.text((x, 56), "◆ Projeto Congresso", font=f(32, True), fill=PRIMARIA)
    linhas, fonte_nome = titulo_ajustado(d, nome, util)
    y = 120
    for linha in linhas:
        d.text((x, y), linha, font=fonte_nome, fill=TINTA)
        y += int(fonte_nome.size * 1.18)
    d.text((x, y + 6), subtitulo, font=caber(d, subtitulo, util, 30, 22), fill=SUAVE)
    # Números: caixas lado a lado na parte de baixo.
    topo, largura_caixa = 372, (util - 30) // 2
    for i, (valor, legenda) in enumerate(numeros[:2]):
        esq = x + i * (largura_caixa + 30)
        d.rounded_rectangle([esq, topo, esq + largura_caixa, topo + 150], radius=18, fill=CLARA)
        d.text((esq + 24, topo + 18), valor, font=caber(d, valor, largura_caixa - 48, 62, 34, True), fill=PRIMARIA)
        d.text((esq + 24, topo + 104), legenda, font=caber(d, legenda, largura_caixa - 48, 24, 17), fill=TINTA)
    # Sem números (páginas gerais): uma lista curta do que há no site.
    for i, item in enumerate(itens or []):
        d.ellipse([x, 386 + i * 52, x + 16, 402 + i * 52], fill=PRIMARIA)
        d.text((x + 34, 376 + i * 52), item, font=f(30), fill=TINTA)
    d.text((x, ALTURA - 62), rodape, font=f(24), fill=SUAVE)
    destino.parent.mkdir(parents=True, exist_ok=True)
    # Poucas cores: o arquivo fica bem menor.
    img.quantize(colors=48, method=Image.Quantize.MEDIANCUT).save(destino)


RODAPE = "projetocongresso.com.br · dados oficiais, método aberto"


def rotulos_governo() -> dict[str, str]:
    return {
        mandato: f"governo {nome} ({inicio[:4]}–{int(inicio[:4]) + 3})"
        for mandato, nome, inicio in duckdb.sql(
            f"SELECT mandato, nome_curto, inicio::VARCHAR FROM read_csv('{GOVERNOS}')").fetchall()
    }


def parlamentares(casa: str, tabela: str, coluna_id: str, pasta: str, nomes: dict[str, str]) -> int:
    rotulo = rotulos_governo()
    emendas = PAINEL / "emendas_parlamentar.parquet"
    totais = dict(duckdb.sql(f"""
        SELECT parlamentar_id, sum(total_pago)::DOUBLE FROM '{emendas}' WHERE casa = '{casa}' GROUP BY 1
    """).fetchall()) if emendas.exists() else {}
    # Governismo do período mais recente com amostra suficiente (senão, o mais recente que houver).
    governismo = {
        pid: (pct, gov) for pid, pct, gov in duckdb.sql(f"""
            SELECT DISTINCT ON (t.{coluna_id}) t.{coluna_id}, t.pct_com_governo, t.governo
            FROM '{PAINEL}/{tabela}.parquet' t JOIN read_csv('{GOVERNOS}') g ON g.mandato = t.governo
            WHERE t.pct_com_governo IS NOT NULL
            ORDER BY t.{coluna_id}, t.amostra_pequena, g.inicio DESC
        """).fetchall()
    }
    n = 0
    for chave, nome in nomes.items():
        if not chave.startswith(f"/{pasta}/"):
            continue
        pid = int(chave.rsplit("/", 1)[1])
        nome_curto, _, partido_uf = nome.rpartition(" (")
        pct, gov = governismo.get(pid, (None, None))
        cartao(
            SAIDA / pasta / f"{pid}.png",
            nome_curto or nome,
            f"{'Senador(a)' if casa == 'senado' else 'Deputado(a) federal'} · {partido_uf.rstrip(')')}",
            [
                (f"{pct:.0f}%".replace(".", ",") if pct is not None else "—",
                 f"dos votos com o {rotulo.get(gov, 'governo')}"),
                (reais(totais.get(pid)), "em emendas individuais desde 2019"),
            ],
            RODAPE,
        )
        n += 1
    return n


def municipios() -> int:
    arquivo = PAINEL / "municipios.parquet"
    if not arquivo.exists():
        return 0
    n = 0
    for uf, slug, nome, sigla, total, por_hab, pos, n_uf in duckdb.sql(f"""
        SELECT lower(uf), slug, nome, uf, total::DOUBLE, por_habitante::DOUBLE, posicao_uf,
               municipios_uf
        FROM '{arquivo}' WHERE total > 0
    """).fetchall():
        hab = f"R$ {por_hab:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") if por_hab else "—"
        cartao(
            SAIDA / "municipio" / uf / f"{slug}.png",
            nome,
            f"{sigla} · emendas parlamentares pagas desde 2019",
            [(reais(total), "no total, todos os tipos de emenda"),
             (hab, f"por habitante · {pos}º de {n_uf} no estado")],
            RODAPE,
        )
        n += 1
    return n


def gerais() -> None:
    """Imagem das páginas gerais, uma por idioma."""
    textos = {
        "pt": ("Como cada deputado e senador vota, e quanto recebe em emendas",
               "Câmara e Senado, desde 2019, em linguagem simples",
               ["Cada voto comparado com a orientação do governo",
                "Emendas pagas, parlamentar por parlamentar",
                "Quanto chegou a cada cidade"],
               "projetocongresso.com.br · dados oficiais, método aberto"),
        "en": ("How each Brazilian legislator votes, and what they get in amendments",
               "Chamber and Senate, since 2019, in plain language",
               ["Every vote compared with the government's guidance",
                "Amendments paid, legislator by legislator",
                "How much reached each city"],
               "projetocongresso.com.br · official data, open method"),
        "es": ("Cómo vota cada diputado y senador, y cuánto recibe en enmiendas",
               "Cámara y Senado, desde 2019, en lenguaje sencillo",
               ["Cada voto comparado con la orientación del gobierno",
                "Enmiendas pagadas, parlamentario por parlamentario",
                "Cuánto llegó a cada ciudad"],
               "projetocongresso.com.br · datos oficiales, método abierto"),
    }
    for idioma, (titulo, sub, itens, rodape) in textos.items():
        cartao(SAIDA / f"site-{idioma}.png", titulo, sub, [], rodape, itens)


def main() -> None:
    nomes = json.loads(Path("site/ids.json").read_text())["nomes"]
    gerais()
    d = parlamentares("camara", "governismo", "deputado_id", "deputado", nomes)
    s = parlamentares("senado", "senado_governismo", "senador_id", "senador", nomes)
    m = municipios()
    print(f"imagens de compartilhamento: {d} deputados, {s} senadores, {m} municípios")


if __name__ == "__main__":
    main()
