#!/usr/bin/env python3
"""Upscale por IA (Real-ESRGAN x4plus/x2plus via spandrel, BSD-3) de foto ou de trecho curto de vídeo.
Pesos baixados 1x para ~/.cache/estudio/vfx-modelos. Em Mac (MPS) leva ~4-11 s/quadro (270x480 -> 1080x1920): 10 s de
vídeo = 20-50 min. Por isso o script recusa mais de --max-quadros (padrão 90) sem --forcar, e mostra a estimativa.
Para clipe longo use API (fal_run.py fal-ai/seedvr/upscale/video, ~US$ 0,25 por 1080p x 121 quadros) ou, sem IA,
`ffx.py nitidez` (lanczos + unsharp, 1,6 s). Real-ESRGAN inventa textura: não use em rosto de pessoa real sem conferir.
Saída: gerado/vfx/<plano>_upscale_vNN.(png|mp4). --definir-midia grava no `midia` do plano (substitui o clipe).
Exemplos:
  upscale.py brutos/imagem/foto.jpg --fator 2 --projeto . --plano p02
  upscale.py brutos/video/a.mp4#1-3 --fator 4 --lado-final 1920 --projeto . --plano p05 --definir-midia"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402

PESOS = {2: ("RealESRGAN_x2plus.pth", "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth"),
         4: ("RealESRGAN_x4plus.pth", "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth")}
IMG = {".jpg", ".jpeg", ".png", ".webp"}


def carregar(fator: int):
    import torch
    from spandrel import ModelLoader
    nome, url = PESOS[fator]
    arq = V.MODELOS / nome
    if not arq.exists():
        print(f"baixando pesos {nome} …", flush=True)
        V.baixar(url, arq)
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    return ModelLoader().load_from_file(str(arq)).to(dev).eval(), dev


def ampliar(modelo, dev, img, tile: int = 384, pad: int = 16):
    """PIL -> PIL, em ladrilhos com sobreposição (memória baixa)."""
    import numpy as np
    import torch
    from PIL import Image
    x = torch.from_numpy(np.array(img.convert("RGB"))).permute(2, 0, 1).float().div(255).unsqueeze(0)
    _, _, H, W = x.shape
    s = modelo.scale
    saida = torch.zeros(1, 3, H * s, W * s)
    for y0 in range(0, H, tile):
        for x0 in range(0, W, tile):
            ya, xa = max(y0 - pad, 0), max(x0 - pad, 0)
            yb, xb = min(y0 + tile + pad, H), min(x0 + tile + pad, W)
            with torch.no_grad():
                t = modelo(x[:, :, ya:yb, xa:xb].to(dev)).cpu()
            oy, ox = (y0 - ya) * s, (x0 - xa) * s
            hh, ww = min(tile, H - y0) * s, min(tile, W - x0) * s
            saida[:, :, y0 * s:y0 * s + hh, x0 * s:x0 * s + ww] = t[:, :, oy:oy + hh, ox:ox + ww]
    return Image.fromarray((saida.clamp(0, 1).squeeze(0).permute(1, 2, 0).numpy() * 255).astype("uint8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="foto, vídeo ou vídeo#ini-fim")
    ap.add_argument("--fator", type=int, choices=[2, 4], default=4)
    ap.add_argument("--lado-final", type=int, help="reduz o resultado para este lado maior (ex.: 1920) com lanczos")
    ap.add_argument("--max-quadros", type=int, default=90)
    ap.add_argument("--forcar", action="store_true")
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida")
    ap.add_argument("--definir-midia", action="store_true")
    a = ap.parse_args()
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    V.entrar_no_venv()
    from PIL import Image
    foto = entrada.suffix.lower() in IMG
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.fator, a.lado_final)
    saida, existe = V.caminho_saida(projeto, a.plano, "upscale", "png" if foto else "mp4", h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    modelo, dev = carregar(a.fator)
    t0 = time.time()
    if foto:
        im = ampliar(modelo, dev, Image.open(entrada))
        if a.lado_final and max(im.size) > a.lado_final:
            r = a.lado_final / max(im.size)
            im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        im.save(saida)
        n = 1
    else:
        v = V.info_video(entrada)
        est = int(((fim or v["duracao_s"]) - (ini or 0)) * v["fps"])
        print(f"{est} quadros a ampliar (~{est * 6 / 60:.0f} min estimados em MPS).", flush=True)
        if est > a.max_quadros and not a.forcar:
            V.sair(f"Mais de {a.max_quadros} quadros. Reduza o trecho (#ini-fim), use API/ffx.py nitidez, ou --forcar.", 3)
        tmp = Path(tempfile.mkdtemp(prefix="up_"))
        try:
            n = V.extrair_quadros(entrada, tmp / "q", None, None, ini, fim)
            (tmp / "o").mkdir()
            for i, f in enumerate(sorted((tmp / "q").glob("*.png"))):
                ampliar(modelo, dev, Image.open(f)).save(tmp / "o" / f.name)
                if i % 10 == 0:
                    print(f"  {i + 1}/{n} ({time.time() - t0:.0f}s)", flush=True)
            vf = []
            if a.lado_final:
                vf = ["-vf", f"scale=-2:{a.lado_final}:flags=lanczos" if v["altura"] >= v["largura"] else f"scale={a.lado_final}:-2:flags=lanczos"]
            V.rodar(["ffmpeg", "-y", "-v", "error", "-framerate", f"{v['fps']}", "-i", tmp / "o" / "%05d.png", *vf, "-c:v", "libx264",
                     "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", saida])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    V.sidecar(saida, h, f"upscale:realesrgan-x{a.fator}", quadros=n, dispositivo=dev, segundos=round(time.time() - t0, 1))
    V.licenca_md(projeto, saida, "BSD-3 (Real-ESRGAN)", "github.com/xinntao/Real-ESRGAN")
    if a.definir_midia and not foto:
        V.definir_midia(projeto, a.plano, saida)
    print(f"ok: {saida} ({n} quadro(s), {dev}) em {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
