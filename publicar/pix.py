"""Gera o QR code do Pix de doações (site/src/pix-qr.svg) a partir de seeds/pix.txt.

seeds/pix.txt guarda o "Pix copia e cola" gerado pelo banco. Antes de gerar,
conferimos o código de verificação (CRC16) do final, para não publicar um
código com erro de digitação.

Como rodar:
    uv run python -m publicar.pix
"""

from pathlib import Path

import segno

ORIGEM = Path("seeds/pix.txt")
DESTINO = Path("site/src/pix-qr.svg")


def crc16(texto: str) -> str:
    """CRC16-CCITT (polinômio 0x1021, início 0xFFFF), como pede o padrão do Pix."""
    crc = 0xFFFF
    for byte in texto.encode():
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return f"{crc:04X}"


def main() -> None:
    codigo = ORIGEM.read_text().strip()
    if crc16(codigo[:-4]) != codigo[-4:]:
        raise SystemExit("Código Pix com verificação errada: confira seeds/pix.txt")
    segno.make(codigo, error="m").save(str(DESTINO), kind="svg", scale=6, border=2, dark="#0f172a")
    print(f"QR code gravado em {DESTINO}")


if __name__ == "__main__":
    main()
