"""Gera sitemap.xml e robots.txt dentro do site já construído (site/dist).

O sitemap lista todas as páginas para o Google encontrar, inclusive as de cada
deputado e senador. Roda depois do build.

Como rodar:
    uv run python -m publicar.sitemap
"""

import datetime
from pathlib import Path

SITE = "https://projetocongresso.com.br"
DIST = Path("site/dist")


def endereco(html: Path) -> str:
    caminho = html.relative_to(DIST).as_posix().removesuffix(".html")
    if caminho == "index":
        return SITE + "/"
    # Página de pasta (en/index.html): o Cloudflare serve em "/en/" e redireciona "/en" para lá.
    # O sitemap usa o endereço final, para o Google não ver redirecionamento.
    if caminho.endswith("/index"):
        return f"{SITE}/{caminho.removesuffix('index')}"
    return f"{SITE}/{caminho}"


def main() -> None:
    hoje = datetime.date.today().isoformat()
    paginas = sorted(
        endereco(h) for h in DIST.rglob("*.html")
        if not h.name.startswith("404") and "_observablehq" not in h.parts and "_file" not in h.parts
    )
    itens = "\n".join(f"  <url><loc>{u}</loc><lastmod>{hoje}</lastmod></url>" for u in paginas)
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{itens}\n</urlset>\n"
    )
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"sitemap.xml: {len(paginas)} páginas")


if __name__ == "__main__":
    main()
