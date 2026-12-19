"""Gera as versões em inglês (/en) e espanhol (/es) do site, antes do build.

Como funciona:
- Páginas com muito código (Câmara, Senado, emendas...): copiamos a página em
  português e trocamos cada texto pela tradução da lista em textos.py. Assim
  uma correção de código feita no português vale nas três línguas.
- Páginas que são quase só texto (Como funciona, Sobre): já vêm traduzidas
  inteiras em site/i18n/en e site/i18n/es.
Em todas, os caminhos relativos ganham um "../" a mais, porque a página fica
uma pasta abaixo.

As pastas geradas (site/src/en e site/src/es) não vão para o Git.

Como rodar (de dentro de site/):
    python3 i18n/gerar.py
"""

import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from textos import COMUNS, PAGINAS

SITE = Path(__file__).resolve().parent.parent
SRC = SITE / "src"
IDIOMAS = {"en": 0, "es": 1}
LOCALE = {"en": "en-US", "es": "es-ES"}


def ajustar_caminhos(texto: str) -> str:
    """A página traduzida fica uma pasta abaixo: ./x vira ../x e ../x vira ../../x."""
    # Imports e FileAttachment em JavaScript.
    texto = re.sub(r'(["`])\.\./(components|data)/', r"\1../../\2/", texto)
    texto = re.sub(r'(["`])\./(components|data)/', r"\1../\2/", texto)
    texto = re.sub(r'FileAttachment\((["`])data/', r"FileAttachment(\1../data/", texto)
    # Imagens do site (ex.: QR code do Pix).
    texto = texto.replace('src="./pix-qr.svg"', 'src="../pix-qr.svg"')
    return texto


def substituir(texto: str, pares: list[tuple[str, str]], origem: str, avisos: list[str]) -> str:
    """Troca cada texto em português pela tradução, do mais longo para o mais curto."""
    for pt, traducao in sorted(pares, key=lambda p: -len(p[0])):
        # Textos curtos que começam/terminam com letra só trocam como palavra inteira.
        inicio = r"(?<![\wÀ-ÿ])" if pt[:1].isalnum() else ""
        fim = r"(?![\wÀ-ÿ])" if pt[-1:].isalnum() else ""
        padrao = re.compile(inicio + re.escape(pt) + fim)
        texto, n = padrao.subn(lambda _m, tr=traducao: tr, texto)
        if n == 0:
            avisos.append(f"{origem}: não encontrado: {pt[:70]!r}")
    return texto


def main() -> None:
    avisos: list[str] = []
    for idioma, coluna in IDIOMAS.items():
        destino_raiz = SRC / idioma
        shutil.rmtree(destino_raiz, ignore_errors=True)
        for pagina, pares in PAGINAS.items():
            origem = SRC / pagina
            pronto = SITE / "i18n" / idioma / pagina
            if pronto.exists():
                texto = pronto.read_text()
            else:
                texto = origem.read_text()
                lista = [(pt, tr[coluna]) for pt, *tr in pares]
                texto = substituir(texto, lista, f"{idioma}/{pagina}", avisos)
                comuns = [(pt, tr[coluna]) for pt, *tr in COMUNS if pt in texto]
                texto = substituir(texto, comuns, f"{idioma}/{pagina} (comuns)", [])
                texto = texto.replace('"pt-BR"', f'"{LOCALE[idioma]}"')
            texto = ajustar_caminhos(texto)
            saida = destino_raiz / pagina
            saida.parent.mkdir(parents=True, exist_ok=True)
            saida.write_text(texto)
    for aviso in avisos:
        print("aviso:", aviso)
    print(f"páginas geradas em {', '.join(IDIOMAS)}: {len(PAGINAS)} cada")


if __name__ == "__main__":
    main()
