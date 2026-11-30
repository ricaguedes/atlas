#!/usr/bin/env python3
"""Tira o fundo de foto de produto, local e grátis: fotos/originais/<codigo>.jpg -> fotos/recortes/<codigo>.png (RGBA).

Reusa os motores da skill video-vfx (matte.py): `birefnet` (padrão; MIT, uso comercial livre) ou `apple`
(Apple Vision foreground, só no mac, sem instalar nada). Rode `vfx_doctor.py` se faltar o ambiente.
RMBG-2.0 e outros modelos não comerciais são recusados (video-vfx/scripts/licencas.json).
O RGB do recorte é o do original (sem reamostrar; a borda semitransparente é limpa da cor do fundo antigo); o alpha vem do modelo. Idempotente (hash no .json ao lado).
Foto que já tem transparência é copiada como está. Avisa recorte suspeito (quase nada ou quase tudo recortado).
Exemplos:
  recortar.py --projeto .                         # todas as fotos de fotos/originais
  recortar.py fotos/originais/caneca.jpg --motor apple --erodir 1 --projeto .
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _comum as C  # noqa: E402

C.garantir_pillow()
from PIL import Image, ImageFilter, ImageOps  # noqa: E402

LICENCA = {"birefnet": ("MIT (BiRefNet)", "github.com/ZhengPeng7/BiRefNet"),
           "apple": ("API do sistema (macOS Vision)", "developer.apple.com/documentation/vision")}


def imagem_trabalho(im: Image.Image, lado: int, destino: Path) -> Path:
    """Cópia RGB com lado maior <= lado e dimensões pares (exigência do vídeo de 1 quadro do motor apple)."""
    w, h = im.size
    k = min(1.0, lado / max(w, h))
    w2, h2 = max(2, int(w * k) // 2 * 2), max(2, int(h * k) // 2 * 2)
    im.convert("RGB").resize((w2, h2), Image.LANCZOS).save(destino)
    return destino


def mascara_motor(motor: str, trab: Path, tmp: Path) -> Image.Image:
    """Chama o motor da video-vfx sobre a imagem de trabalho (1 quadro) e devolve a máscara L."""
    import matte  # video-vfx/scripts/matte.py
    masks = tmp / "m"
    masks.mkdir()
    if motor == "birefnet":
        padrao, _ = matte.motor_birefnet(trab, masks, tmp)
    else:
        mp4 = tmp / "trab.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(trab), "-frames:v", "1", "-c:v", "libx264", "-crf", "1",
                        "-pix_fmt", "yuv420p", str(mp4)], check=True)
        padrao, _ = matte.motor_apple(mp4, masks, "foreground")
    arqs = sorted(masks.glob("*.png"))
    if not arqs:
        C.sair("O motor não devolveu máscara (apple/foreground não achou objeto?). Tente --motor birefnet.", 3)
    return Image.open(arqs[0]).convert("L")


def refinar(m: Image.Image, erodir: int, suavizar: float, corte: float) -> Image.Image:
    """Afina, amacia e 'fecha' o que é quase 0 ou quase 1 (tira névoa cinza do fundo sem endurecer a borda)."""
    if erodir:
        m = m.filter(ImageFilter.MinFilter(2 * erodir + 1))
    if suavizar:
        m = m.filter(ImageFilter.GaussianBlur(suavizar))
    lo, hi = int(255 * corte), int(255 * (1 - corte))
    lut = [0 if v <= lo else 255 if v >= hi else round((v - lo) * 255 / (hi - lo)) for v in range(256)]
    return m.point(lut)


def descontaminar(rgb: Image.Image, alpha: Image.Image) -> Image.Image:
    """Borda semitransparente carrega cor do fundo antigo (franja clara em alça ou fio fino). Se o fundo é quase uniforme
    (medido nas bordas da foto), desfaz a mistura: F = (C - (1-a)*B) / a. Sem numpy ou fundo irregular: devolve igual."""
    try:
        import numpy as np
    except ImportError:
        return rgb
    c = np.asarray(rgb, dtype=np.float32)
    borda = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    if borda.std(axis=0).max() > 14:
        return rgb
    b = np.median(borda, axis=0)
    a = np.asarray(alpha, dtype=np.float32)[..., None] / 255.0
    f = (c - (1 - a) * b) / np.maximum(a, 0.08)
    mix = ((a > 0.02) & (a < 0.98))
    return Image.fromarray(np.where(mix, np.clip(f, 0, 255), c).astype(np.uint8))


def fracao(alpha: Image.Image) -> float:
    h = alpha.histogram()
    return sum(h[128:]) / max(1, sum(h))


def processar(orig: Path, saida: Path, a, projeto: Path) -> str:
    h = C.hash_de(C.hash_arquivo(orig), a.motor, a.lado, a.erodir, a.suavizar, a.corte, a.sem_descontaminar)
    meta = C.ler_json(saida.with_name(saida.name + ".json"), {})
    if saida.exists() and meta.get("hash") == h and not a.forcar:
        return "já existe"
    t0 = time.time()
    im = ImageOps.exif_transpose(Image.open(orig))
    if im.mode in ("RGBA", "LA") and im.getchannel("A").getextrema()[0] < 255:
        rgba, motor = im.convert("RGBA"), "alpha-original"
    else:
        tmp = Path(tempfile.mkdtemp(prefix="recorte_"))
        try:
            trab = imagem_trabalho(im, a.lado, tmp / "trab.png")
            m = mascara_motor(a.motor, trab, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        m = refinar(m.resize(im.size, Image.BILINEAR), a.erodir, a.suavizar, a.corte)
        rgb = im.convert("RGB")
        rgba, motor = (rgb if a.sem_descontaminar else descontaminar(rgb, m)).convert("RGBA"), a.motor
        rgba.putalpha(m)
    saida.parent.mkdir(parents=True, exist_ok=True)
    rgba.save(saida, optimize=True)
    f = fracao(rgba.getchannel("A"))
    aviso = ""
    if f < 0.01 or f > 0.98:
        aviso = f" AVISO: recorte suspeito (produto = {f:.0%} do quadro). Produto branco sobre fundo claro? Tente outro --motor"
    C.gravar_json(saida.with_name(saida.name + ".json"), {
        "simulado": False, "hash": h, "ferramenta": f"recortar:{motor}", "original": orig.name,
        "produto_pct": round(f * 100, 1), "segundos": round(time.time() - t0, 1)})
    if motor in LICENCA:
        C.licenca_linha(projeto, saida.relative_to(projeto).as_posix(),
                        f"recorte local, {LICENCA[motor][0]} — {LICENCA[motor][1]} (derivado de fotos/originais/{orig.name})")
    return f"ok em {time.time() - t0:.1f}s (produto {f:.0%}){aviso}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", nargs="?", help="arquivo ou pasta (padrão: <projeto>/fotos/originais)")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--motor", choices=list(LICENCA), default="birefnet")
    ap.add_argument("--lado", type=int, default=1600, help="lado maior da cópia enviada ao modelo (padrão 1600; 16 GB de RAM)")
    ap.add_argument("--erodir", type=int, default=0, help="afina a máscara N px (fundo escuro/colorido deixa halo: use 1)")
    ap.add_argument("--suavizar", type=float, default=0.6, help="desfoque da borda em px (padrão 0,6)")
    ap.add_argument("--corte", type=float, default=0.04, help="alpha abaixo disso vira 0 e acima de 1-corte vira 1 (padrão 0,04)")
    ap.add_argument("--sem-descontaminar", action="store_true", help="não tira a cor do fundo antigo da borda semitransparente")
    ap.add_argument("--forcar", action="store_true", help="refaz mesmo que já exista")
    ap.add_argument("--pesquisa", action="store_true")
    a = ap.parse_args()

    C.usar_irma(C.VFX)
    import _vfx as V
    V.checar_licenca(a.motor, a.pesquisa)
    if a.motor == "birefnet":
        V.entrar_no_venv()
    p = C.pastas(a.projeto)
    projeto = p["raiz"].parent
    fotos = C.listar_imagens(a.entrada or p["originais"])
    if not fotos:
        C.sair("Nenhuma foto. Rode organizar.py antes.")
    falhas = 0
    for f in fotos:
        saida = p["recortes"] / (f.stem + ".png")
        try:
            print(f"{f.name}: {processar(f, saida, a, projeto)}", flush=True)
        except Exception as e:  # noqa: BLE001
            falhas += 1
            print(f"{f.name}: FALHOU {str(e)[:200]}", file=sys.stderr)
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
