"""Resultado do modelo estatístico (analise/modelo_emendas.py), repassado ao site."""

import sys
from pathlib import Path

from _base import PAINEL

arquivo = Path(PAINEL) / "modelo_emendas.json"
sys.stdout.write(arquivo.read_text() if arquivo.exists() else "[]")
