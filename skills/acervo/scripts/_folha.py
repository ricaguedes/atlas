"""_folha.py: folha de contato (grade numerada) das prévias de uma busca, para o agente ESCOLHER olhando.
Sem Pillow: ffmpeg escala e junta; os números são desenhados por um PNG mínimo gerado aqui (fonte 5x7 embutida)."""
from __future__ import annotations

import struct
import tempfile
import zlib
from pathlib import Path

from _util import CACHE, ErroAcervo, aviso, baixar_arquivo, ffmpeg

DIG = {"0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
       "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
       "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
       "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
       "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100"}


def png_numero(n: int, destino: Path, escala: int = 5):
    cols = [DIG[c].split() for c in str(n)]
    larg = (len(cols) * 6 + 1) * escala
    alt = 9 * escala
    linhas = []
    for y in range(alt):
        linha = bytearray([0])
        for x in range(larg):
            gx, gy = x // escala - 1, y // escala - 1
            cor = (0, 0, 0)
            if 0 <= gy < 7 and 0 <= gx < len(cols) * 6 and gx % 6 < 5:
                if cols[gx // 6][gy][gx % 6] == "1":
                    cor = (255, 214, 0)
            linha += bytes(cor)
        linhas.append(bytes(linha))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", larg, alt, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(b"".join(linhas))) + chunk(b"IEND", b"")
    destino.write_bytes(png)


def folha(itens: list, saida: Path, orientacao: str = "", colunas: int = 0):
    """Gera a PNG. Devolve a legenda [(n, item)] dos que entraram (prévia baixada)."""
    com_previa = [it for it in itens if it.get("previa") and not it["previa"].lower().split("?")[0].endswith(".svg")]
    if not com_previa:
        raise ErroAcervo("nenhum resultado tem prévia em imagem (ícones e áudio não geram folha; use a lista)")
    vert = orientacao == "vertical"
    W, H = (180, 320) if vert else (320, 200)
    cols = colunas or (6 if vert else 4)
    cols = min(cols, len(com_previa))
    linhas = -(-len(com_previa) // cols)
    work = Path(tempfile.mkdtemp(prefix="folha_", dir=str(CACHE) if CACHE.exists() else None))
    ajuste = "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=0x1e1e1e,setsar=1" % (W, H, W, H)
    legenda = []
    for i, it in enumerate(com_previa, 1):
        bruto, tile = work / ("p%02d" % i), work / ("t_%02d.png" % i)
        try:
            baixar_arquivo(it["previa"], bruto)
            badge = work / ("b%02d.png" % i)
            png_numero(i, badge)
            ffmpeg(["-i", bruto, "-i", badge, "-filter_complex", "[0:v]%s[a];[a][1:v]overlay=4:4,format=rgb24" % ajuste, "-frames:v", 1, tile])
            legenda.append((i, it))
        except (ErroAcervo, OSError) as e:
            aviso("prévia %d falhou (%s)" % (i, str(e)[:60]))
            ffmpeg(["-f", "lavfi", "-i", "color=c=0x3a1e1e:s=%dx%d" % (W, H), "-vf", "format=rgb24", "-frames:v", 1, tile])
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(["-framerate", 1, "-start_number", 1, "-i", work / "t_%02d.png", "-vf",
            "tile=%dx%d:padding=6:margin=6:color=black" % (cols, linhas), "-frames:v", 1, saida])
    return legenda
