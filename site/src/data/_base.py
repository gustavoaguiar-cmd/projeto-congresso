"""Caminhos compartilhados pelos carregadores de dados do site."""

from pathlib import Path

# site/src/data/arquivo.py -> raiz do repositório é 3 pastas acima de data/
RAIZ = Path(__file__).resolve().parents[3]
PAINEL = RAIZ / "data" / "parquet" / "painel"
GOVERNOS = RAIZ / "seeds" / "governos.csv"
