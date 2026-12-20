"""Página /eleicoes: fundo eleitoral, emendas e votos dos deputados federais (2018, 2022, 2026)."""

import json
import sys

from _eleicoes import resumo_pagina

sys.stdout.write(json.dumps(resumo_pagina(), ensure_ascii=False, default=str))
