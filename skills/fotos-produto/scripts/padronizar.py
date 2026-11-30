#!/usr/bin/env python3
"""Padroniza recortes PNG (RGBA) para cada destino: enquadra pela caixa do produto, aplica margem %, sombra e fundo, exporta
no tamanho, formato e peso do destino. Mapa de destinos: assets/destinos.json (`--listar`).

fotos/recortes/<codigo>.png -> fotos/final/<destino>/<codigo>.<formato> + fotos/final/relatorio.json (medidas e avisos).
Fundo: cor (#RRGGBB) ou imagem (cena/textura, cobre o quadro). Destino com fundo_obrigatorio (marketplace) ignora --fundo.
Sombra: nenhuma | suave (projetada, leve) | contato (elipse sob a base). Marketplace usa nenhuma: a borda precisa ser 255 puro.
Cena de IA (fotos/ia, sem transparência) só é cortada para o quadro e não vai a destino de fundo branco obrigatório.
Idempotente: mesma entrada e mesmos parâmetros não regera (--forcar refaz). O original e o recorte nunca são alterados.
Verifica ao final: tamanho exato, ocupação do produto, borda branca pura (destino com fundo branco), peso máximo; EXIF/GPS não vai.
Exemplos:
  padronizar.py --destino mercado-livre,instagram-feed --projeto .
  padronizar.py fotos/recortes/caneca.png --destino instagram-feed --fundo "#f3e9dc" --sombra contato
  padronizar.py --destino todos --fundo fotos/ia/cena_madeira_v01.png
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _comum as C  # noqa: E402

C.garantir_pillow()
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

BORDA_BRANCA_MIN = 253  # JPEG pode devolver 254; abaixo disso o marketplace enxerga cinza
AMPLIACAO_AVISO = 1.5


def caixa_produto(rgba: Image.Image):
    return rgba.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()


def camada_sombra(produto: Image.Image, tipo: str, tela: tuple, pos: tuple) -> Image.Image | None:
    """Camada RGBA (preta com alpha) do tamanho da tela. `pos` = canto sup. esq. do produto na tela."""
    W, H = tela
    if tipo == "nenhuma":
        return None
    a = Image.new("L", tela, 0)
    if tipo == "suave":
        a.paste(produto.getchannel("A"), (pos[0], pos[1] + round(H * 0.012)))
        a = a.filter(ImageFilter.GaussianBlur(H * 0.012)).point(lambda v: int(v * 0.30))
    else:  # contato: elipse achatada sob a base
        w, h = produto.size
        cx, base = pos[0] + w // 2, pos[1] + h
        rx, ry = w * 0.42, max(4, H * 0.016)
        ImageDraw.Draw(a).ellipse([cx - rx, base - ry * 0.6, cx + rx, base + ry * 1.4], fill=255)
        a = a.filter(ImageFilter.GaussianBlur(H * 0.01)).point(lambda v: int(v * 0.32))
    cam = Image.new("RGBA", tela, (0, 0, 0, 0))
    cam.putalpha(a)
    return cam


def fundo_de(fundo: str, tela: tuple) -> Image.Image:
    if Path(fundo).is_file():
        im = Image.open(fundo).convert("RGB")
        k = max(tela[0] / im.width, tela[1] / im.height)
        im = im.resize((max(tela[0], round(im.width * k)), max(tela[1], round(im.height * k))), Image.LANCZOS)
        x, y = (im.width - tela[0]) // 2, (im.height - tela[1]) // 2
        return im.crop((x, y, x + tela[0], y + tela[1]))
    return Image.new("RGB", tela, C.hex_rgb(fundo))


def compor(rgba: Image.Image, d: dict, fundo: str, margem: float, sombra: str):
    """Devolve (imagem RGB, info). Produto contido na caixa útil (tela menos margem), centrado pela caixa do alpha."""
    W, H = d["largura"], d["altura"]
    bb = caixa_produto(rgba)
    if not bb:
        raise ValueError("recorte vazio (sem pixels opacos)")
    prod = rgba.crop(bb)
    util = (W * (1 - 2 * margem / 100), H * (1 - 2 * margem / 100))
    k = min(util[0] / prod.width, util[1] / prod.height)
    novo = (max(1, round(prod.width * k)), max(1, round(prod.height * k)))
    prod = prod.resize(novo, Image.LANCZOS)  # Pillow reamostra RGBA com alpha pré-multiplicado (sem halo)
    pos = ((W - novo[0]) // 2, (H - novo[1]) // 2)
    tela = fundo_de(fundo, (W, H)).convert("RGBA")
    sh = camada_sombra(prod, sombra, (W, H), pos)
    if sh is not None:
        tela = Image.alpha_composite(tela, sh)
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    camada.paste(prod, pos)
    tela = Image.alpha_composite(tela, camada)
    info = {"ocupacao_pct": round(max(novo[0] / W, novo[1] / H) * 100, 1), "ampliacao": round(k, 2)}
    return tela.convert("RGB"), info


def simulado(arq) -> bool:
    """Placeholder de ia.py --simular (sidecar .json ao lado com simulado=true): nunca vira foto final."""
    return bool(C.ler_json(Path(str(arq) + ".json"), {}).get("simulado"))


def cobrir(img: Image.Image, d: dict) -> Image.Image:
    """Cena pronta (IA): preenche o quadro do destino cortando o excesso, sem recompor produto."""
    W, H = d["largura"], d["altura"]
    k = max(W / img.width, H / img.height)
    im = img.convert("RGB").resize((max(W, round(img.width * k)), max(H, round(img.height * k))), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def salvar(img: Image.Image, destino: Path, d: dict) -> tuple:
    """Grava no formato do destino, baixando a qualidade até caber em peso_max_kb. Devolve (kb, qualidade)."""
    fmt, q = d["formato"].lower(), d.get("qualidade", 90)
    limite = d.get("peso_max_kb", 10 ** 9) * 1024
    while True:
        buf = io.BytesIO()
        if fmt == "jpg":
            img.save(buf, "JPEG", quality=q, optimize=True, subsampling=0)
        elif fmt == "webp":
            img.save(buf, "WEBP", quality=q, method=6)
        else:
            img.save(buf, "PNG", optimize=True)
        if buf.tell() <= limite or fmt == "png" or q <= 50:
            break
        q -= 4
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(buf.getvalue())
    return round(buf.tell() / 1024, 1), q


def verificar(arq: Path, d: dict, info: dict, branco: bool, kb: float) -> list:
    avisos = []
    with Image.open(arq) as im:
        im.load()
        im = im.convert("RGB")
        if im.size != (d["largura"], d["altura"]):
            avisos.append(f"tamanho {im.size} diferente de {d['largura']}x{d['altura']}")
        if branco:
            W, H = im.size
            lados = [im.crop((0, 0, W, 1)), im.crop((0, H - 1, W, H)), im.crop((0, 0, 1, H)), im.crop((W - 1, 0, W, H))]
            menor = min(min(l.getextrema()[c][0] for c in range(3)) for l in lados)
            if menor < BORDA_BRANCA_MIN:
                avisos.append(f"borda não é branco puro (mínimo {menor})")
    if info["ocupacao_pct"] + 0.5 < d.get("ocupacao_min_pct", 0):
        avisos.append(f"produto ocupa {info['ocupacao_pct']}% (< {d['ocupacao_min_pct']}% exigido)")
    if kb > d.get("peso_max_kb", 10 ** 9):
        avisos.append(f"{kb:.0f} KB passa de {d['peso_max_kb']} KB")
    if info["ampliacao"] > AMPLIACAO_AVISO:
        avisos.append(f"foto ampliada {info['ampliacao']}x (pode ficar mole): upscale.py da video-vfx ou foto maior")
    return avisos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", nargs="?", help="recorte PNG ou pasta (padrão: <projeto>/fotos/recortes)")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--destino", default="todos", help="nomes separados por vírgula ou 'todos' (padrão)")
    ap.add_argument("--fundo", help="#RRGGBB ou caminho de imagem (cena/textura). Padrão: o fundo do destino")
    ap.add_argument("--margem", type=float, help="margem %% de cada lado (padrão: a do destino)")
    ap.add_argument("--sombra", choices=["nenhuma", "suave", "contato"], help="padrão: a do destino")
    ap.add_argument("--destinos-arquivo", help="outro destinos.json")
    ap.add_argument("--listar", action="store_true", help="mostra os destinos e sai")
    ap.add_argument("--cena-pronta", action="store_true", help="imagem sem transparência (cena de IA) vai só cortada para o quadro; já vale para arquivo em pasta `ia`")
    ap.add_argument("--forcar", action="store_true")
    a = ap.parse_args()

    dest = C.destinos(a.destinos_arquivo)
    if a.listar:
        for k, d in dest.items():
            print(f"{k:16} {d['largura']}x{d['altura']} {d['formato']:4} <= {d['peso_max_kb']} KB  margem {d['margem_pct']}%  "
                  f"fundo {d['fundo']}{' (fixo)' if d['fundo_obrigatorio'] else ''}  sombra {d['sombra']}")
        return
    nomes = list(dest) if a.destino == "todos" else [n.strip() for n in a.destino.split(",")]
    for n in nomes:
        if n not in dest:
            C.sair(f"Destino desconhecido: {n}. Válidos: {', '.join(dest)}")
    p = C.pastas(a.projeto)
    recortes = C.listar_imagens(a.entrada or p["recortes"])
    if not recortes:
        C.sair("Nenhum recorte. Rode recortar.py antes.")
    rel_arq = p["final"] / "relatorio.json"
    rel = C.ler_json(rel_arq, {})
    if a.fundo and Path(a.fundo).is_file() and simulado(a.fundo):
        C.sair(f"{a.fundo} é placeholder de --simular. Gere a cena de verdade (ia.py sem --simular) antes.", 3)
    fundo_hash = C.hash_arquivo(a.fundo) if a.fundo and Path(a.fundo).is_file() else a.fundo
    total_avisos = feitos = 0
    for f in recortes:
        rgba = Image.open(f)
        pronta = rgba.mode != "RGBA" or rgba.getchannel("A").getextrema()[0] == 255
        if pronta and not (a.cena_pronta or f.parent.name == "ia"):
            print(f"{f.name}: SEM TRANSPARÊNCIA (não é recorte). Rode recortar.py antes; ignorada.", file=sys.stderr)
            total_avisos += 1
            continue
        if pronta and simulado(f):
            print(f"{f.name}: placeholder de --simular; ignorada.", file=sys.stderr)
            continue
        h_rec = C.hash_arquivo(f)
        for n in nomes:
            d = dest[n]
            if pronta and d.get("fundo_obrigatorio"):
                print(f"{f.stem}: cena pronta não vai para {n} (exige fundo branco puro); ignorada neste destino.")
                continue
            obrig = d.get("fundo_obrigatorio", False)
            fundo = d["fundo"] if obrig or not a.fundo else a.fundo
            margem = a.margem if a.margem is not None else d["margem_pct"]
            sombra = a.sombra or d.get("sombra", "nenhuma")
            saida = p["final"] / n / f"{f.stem}.{d['formato']}"
            chave = f"{n}/{f.stem}"
            h = C.hash_de(h_rec, d, fundo if obrig else fundo_hash, margem, sombra)
            if saida.exists() and rel.get(chave, {}).get("hash") == h and not a.forcar:
                print(f"{chave}: já existe")
                continue
            try:
                if pronta:
                    img = cobrir(rgba, d)
                    info = {"ocupacao_pct": 100.0, "ampliacao": round(max(d["largura"] / rgba.width, d["altura"] / rgba.height), 2)}
                else:
                    img, info = compor(rgba, d, fundo, margem, sombra)
            except ValueError as e:
                print(f"{chave}: {e}; ignorada.", file=sys.stderr)
                total_avisos += 1
                continue
            kb, q = salvar(img, saida, d)
            branco = fundo.upper() == "#FFFFFF" and not pronta
            avisos = verificar(saida, d, info, branco, kb)
            if a.fundo and obrig:
                avisos.append(f"--fundo ignorado: {n} exige fundo {d['fundo']}")
            rel[chave] = {"hash": h, "arquivo": saida.relative_to(p["raiz"].parent).as_posix(), "kb": kb, "qualidade": q,
                          "fundo": fundo if not Path(fundo).is_file() else Path(fundo).name, "sombra": sombra, "margem_pct": margem,
                          **info, "avisos": avisos}
            feitos += 1
            total_avisos += len(avisos)
            print(f"{chave}: {saida.name} {d['largura']}x{d['altura']} {kb:.0f} KB, produto {info['ocupacao_pct']}%"
                  + ("".join(f"\n   AVISO: {x}" for x in avisos)))
    C.gravar_json(rel_arq, rel)
    print(f"{feitos} gerada(s); relatório em {rel_arq}. Agora olhe: contato.py fotos/recortes fotos/final/<destino>")
    sys.exit(0)


if __name__ == "__main__":
    main()
