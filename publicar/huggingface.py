"""Envia os Parquet para um repositório de dados público no Hugging Face.

O computador do GitHub Actions é apagado no fim de cada execução. O Hugging
Face é onde os dados ficam guardados de forma permanente, com histórico de
versões (cada envio vira um commit), e de onde qualquer pessoa pode baixá-los.

O token vem da variável de ambiente HF_TOKEN, que o workflow lê dos Secrets
do GitHub. Ele nunca aparece no código nem no log.

Como rodar:
    HF_TOKEN=... uv run python -m publicar.huggingface
"""

import datetime
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

NOME_DO_REPOSITORIO = "projeto-congresso-dados"
PASTA = Path("data/parquet")

# Página de apresentação do repositório de dados (o "cartão" do dataset).
CARTAO = """---
license: cc-by-4.0
language:
- pt
pretty_name: Projeto Congresso - votações e emendas
---

# Projeto Congresso: dados

Votações nominais da Câmara dos Deputados e do Senado Federal desde 2019,
com o voto de cada parlamentar classificado em relação à orientação do governo.

Gerado automaticamente pelo código aberto em
https://github.com/gustavoaguiar-cmd/projeto-congresso

- `camara/` e `senado/`: dados brutos das fontes oficiais, convertidos para Parquet.
- `painel/`: tabelas de análise (votações, votos com rótulo de alinhamento, governismo).

Os resultados são associações estatísticas, não prova de conduta individual.
Fontes: Dados Abertos da Câmara dos Deputados e do Senado Federal.
Licença dos dados derivados: CC BY 4.0.

Última atualização: {data}
"""


def main() -> None:
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("HF_TOKEN não definido: nada foi enviado.")
        sys.exit(1)

    api = HfApi(token=token)
    usuario = api.whoami()["name"]  # descobre o seu usuário a partir do token
    repo_id = f"{usuario}/{NOME_DO_REPOSITORIO}"

    # Cria o repositório na primeira vez; nas próximas, só confirma que existe.
    api.create_repo(repo_id, repo_type="dataset", private=False, exist_ok=True)

    agora = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M UTC")
    (PASTA / "README.md").write_text(CARTAO.format(data=agora), encoding="utf-8")

    api.upload_folder(
        repo_id=repo_id,
        repo_type="dataset",
        folder_path=PASTA,
        commit_message=f"Atualização automática de {agora}",
    )
    print(f"Enviado para https://huggingface.co/datasets/{repo_id}")


if __name__ == "__main__":
    main()
