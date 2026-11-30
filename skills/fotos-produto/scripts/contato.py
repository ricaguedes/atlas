#!/usr/bin/env python3
"""Folha de contato para REVISAR OLHANDO: grade numerada de uma pasta, ou matriz comparando várias pastas lado a lado.

Uma pasta -> grade (--colunas). Várias pastas -> uma linha por produto (nome do arquivo sem extensão) e uma coluna por
pasta: original | recorte | final/<destino> | ia. Recorte (transparência) aparece sobre xadrez ou cor chapada (--fundo)
para mostrar halo, buraco e pedaço faltando. Cada quadro leva nome, tamanho em px e peso.
Exemplos:
  contato.py fotos/recortes --saida fotos/contato_recortes.jpg
  contato.py fotos/originais fotos/recortes fotos/final/mercado-livre --saida fotos/contato.jpg
  contato.py fotos/recortes --fundo "#ff00ff"        # cor chapada: revela halo claro
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _comum as C  # noqa: E402

C.garantir_pillow()
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

TILE, LEG, GAP = 340, 34, 10
PAPEL, TEXTO = (32, 34, 40), (235, 235, 235)


def fonte(tam):
    try:
        return ImageFont.load_default(size=tam)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def fundo_tile(modo: str) -> Image.Image:
    if modo != "xadrez":
        return Image.new("RGB", (TILE, TILE), C.hex_rgb(modo))
    t = Image.new("RGB", (TILE, TILE), (205, 205, 205))
    d = ImageDraw.Draw(t)
    for y in range(0, TILE, 20):
        for x in range(0, TILE, 20):
            if (x // 20 + y // 20) % 2:
                d.rectangle([x, y, x + 19, y + 19], fill=(240, 240, 240))
    return t


def quadro(arq, rotulo: str, fundo: str) -> Image.Image:
    q = Image.new("RGB", (TILE, TILE + LEG), PAPEL)
    d = ImageDraw.Draw(q)
    if arq is None:
        d.text((TILE // 2, TILE // 2), "—", fill=(110, 110, 110), font=fonte(28), anchor="mm")
        d.text((6, TILE + 8), rotulo, fill=(150, 150, 150), font=fonte(13))
        return q
    im = Image.open(arq)
    w, h = im.size
    kb = Path(arq).stat().st_size / 1024
    transp = im.mode in ("RGBA", "LA") or "transparency" in im.info
    im = im.convert("RGBA")
    k = min((TILE - 8) / w, (TILE - 8) / h)
    im = im.resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
    base = fundo_tile(fundo) if transp else Image.new("RGB", (TILE, TILE), (16, 17, 20))
    base.paste(im, ((TILE - im.width) // 2, (TILE - im.height) // 2), im)
    q.paste(base, (0, 0))
    d.text((6, TILE + 3), f"{rotulo}", fill=TEXTO, font=fonte(13))
    d.text((6, TILE + 18), f"{w}x{h}  {kb:.0f} KB", fill=(160, 165, 175), font=fonte(11))
    return q


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pastas", nargs="+")
    ap.add_argument("--saida", default="fotos/contato.jpg")
    ap.add_argument("--colunas", type=int, default=4, help="grade de uma pasta (padrão 4)")
    ap.add_argument("--fundo", default="xadrez", help="xadrez (padrão) ou cor #RRGGBB atrás das transparências")
    a = ap.parse_args()

    cols_dir = []
    for p in a.pastas:
        arqs = C.listar_imagens(p)
        if not arqs:
            C.sair(f"Sem imagens em {p}")
        cols_dir.append((Path(p), {f.stem: f for f in arqs}))
    if len(cols_dir) == 1:
        nome, itens = cols_dir[0]
        celulas = [quadro(f, f"{i}. {s}", a.fundo) for i, (s, f) in enumerate(sorted(itens.items()), 1)]
        n = min(a.colunas, len(celulas))
        linhas = -(-len(celulas) // n)
        W, H = n * (TILE + GAP) + GAP, linhas * (TILE + LEG + GAP) + GAP
        folha = Image.new("RGB", (W, H), (16, 17, 20))
        for i, c in enumerate(celulas):
            folha.paste(c, (GAP + (i % n) * (TILE + GAP), GAP + (i // n) * (TILE + LEG + GAP)))
    else:
        stems = sorted({s for _, d in cols_dir for s in d})
        W = len(cols_dir) * (TILE + GAP) + GAP
        H = len(stems) * (TILE + LEG + GAP) + GAP + 28
        folha = Image.new("RGB", (W, H), (16, 17, 20))
        dr = ImageDraw.Draw(folha)
        for c, (nome, _) in enumerate(cols_dir):
            dr.text((GAP + c * (TILE + GAP) + 6, 6), "/".join(nome.parts[-2:]), fill=(255, 214, 0), font=fonte(14))
        for r, s in enumerate(stems):
            for c, (nome, d) in enumerate(cols_dir):
                folha.paste(quadro(d.get(s), s, a.fundo), (GAP + c * (TILE + GAP), 28 + GAP + r * (TILE + LEG + GAP)))
    saida = Path(a.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    folha.save(saida, quality=88)
    print(f"folha: {saida} ({folha.width}x{folha.height}). Abra a imagem e olhe antes de seguir.")


if __name__ == "__main__":
    main()
