"""Exploração das fontes de emendas parlamentares (Portal da Transparência/CGU).

1. Arquivo em lote "Emendas parlamentares" (sem chave).
2. API de dados com a chave (variável PORTAL_TRANSPARENCIA_CHAVE): emendas de um
   ano e documentos (empenho, pagamento) de uma emenda, com os cabeçalhos de
   limite de requisições.

Como rodar:
    PORTAL_TRANSPARENCIA_CHAVE=... uv run python -m coleta.explorar_emendas
"""

import io
import os
import zipfile

import httpx

LOTE = "https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO"
API = "https://api.portaldatransparencia.gov.br/api-de-dados"


def explorar_lote(cliente: httpx.Client) -> None:
    print(f"=== Arquivo em lote ===\n{LOTE}")
    resposta = cliente.get(LOTE)
    print(f"status {resposta.status_code}, {len(resposta.content):,} bytes, tipo {resposta.headers.get('content-type')}")
    if resposta.status_code != 200:
        return
    with zipfile.ZipFile(io.BytesIO(resposta.content)) as z:
        for info in z.infolist():
            print(f"  arquivo: {info.filename} ({info.file_size:,} bytes)")
            with z.open(info) as f:
                cabecalho = f.readline().decode("latin-1").strip()
                exemplo = f.readline().decode("latin-1").strip()
            print(f"  colunas: {cabecalho}")
            print(f"  exemplo: {exemplo[:600]}")


def explorar_api(cliente: httpx.Client) -> None:
    chave = os.environ.get("PORTAL_TRANSPARENCIA_CHAVE")
    if not chave:
        print("\nSem chave: API não explorada.")
        return
    cab = {"chave-api-dados": chave, "Accept": "application/json"}
    print("\n=== API: emendas de 2025, página 1 ===")
    r = cliente.get(f"{API}/emendas", params={"ano": 2025, "pagina": 1}, headers=cab)
    print(f"status {r.status_code}; limites: { {k: v for k, v in r.headers.items() if 'limit' in k.lower() or 'rate' in k.lower()} }")
    emendas = r.json() if r.status_code == 200 else []
    print(f"{len(emendas)} emendas na página; primeira: {emendas[0] if emendas else None}")
    if emendas:
        codigo = emendas[0]["codigoEmenda"]
        print(f"\n=== API: documentos da emenda {codigo} ===")
        r = cliente.get(f"{API}/emendas/documentos/{codigo}", params={"pagina": 1}, headers=cab)
        print(f"status {r.status_code}")
        docs = r.json() if r.status_code == 200 else []
        print(f"{len(docs)} documentos; exemplos: {docs[:3]}")
        if docs:
            doc = docs[0]["codigoDocumento"]
            print(f"\n=== API: detalhe do documento {doc} ===")
            r = cliente.get(f"{API}/despesas/documentos/{doc}", headers=cab)
            print(f"status {r.status_code}; {str(r.json())[:900] if r.status_code == 200 else r.text[:300]}")


def main() -> None:
    with httpx.Client(timeout=httpx.Timeout(300, connect=30), follow_redirects=True) as cliente:
        explorar_lote(cliente)
        explorar_api(cliente)


if __name__ == "__main__":
    main()
