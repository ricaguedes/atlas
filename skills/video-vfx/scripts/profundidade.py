#!/usr/bin/env python3
"""Profundidade (Depth Anything V2 Small, Apache-2.0) de foto ou vídeo -> mapa cinza (perto = claro) + efeitos.
  mapa   (padrão) foto -> gerado/vfx/<plano>_profundidade_vNN.png ; vídeo -> .mp4 cinza (mesmo fps), normalizado no clipe todo
  foco   desfoca o que está longe do plano de foco (--foco 0..1, 1 = mais perto)  -> <plano>_foco_vNN
  nevoa  mistura cor de névoa no que é longe                                      -> <plano>_nevoa_vNN
O mapa alimenta o componente Parallax (foto) ou os efeitos acima. Base/Large do Depth Anything são NÃO comerciais (bloqueados).
Tempo medido: ~0,3 s/frame em 540x960 (MPS); teste 10 frames e extrapole antes de rodar clipe longo.
Exemplos:
  profundidade.py foto.jpg --projeto . --plano p02
  profundidade.py clipe.mp4#0-3 --efeito foco --foco 0.7 --desfoque 10 --projeto . --plano p04
  profundidade.py clipe.mp4 --efeito nevoa --cor dde6f0 --forca 1.4 --saida out/nevoa.mp4"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402

MODELO = "depth-anything/Depth-Anything-V2-Small-hf"
IMG = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def calcular(quadros: Path, saida: Path, modelo: str):
    """quadros/%05d.png -> saida/%05d.png (cinza, perto = claro), normalização única no clipe (percentis 2-98)."""
    import numpy as np
    import torch
    from PIL import Image
    from transformers import pipeline
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    pipe = pipeline("depth-estimation", model=modelo, device=dev)
    saida.mkdir(parents=True, exist_ok=True)
    arqs = sorted(quadros.glob("*.png"))
    brutos = []
    for f in arqs:
        im = Image.open(f).convert("RGB")
        p = pipe(im)["predicted_depth"]
        p = torch.nn.functional.interpolate(p.unsqueeze(0).float().cpu() if p.dim() == 3 else p[None, None].float().cpu(),
                                            size=(im.height, im.width), mode="bicubic", align_corners=False)[0, 0]
        brutos.append(p.numpy().astype("float16"))
    lo, hi = np.percentile(np.stack(brutos), [2, 98])
    for f, d in zip(arqs, brutos):
        n = np.clip((d.astype("float32") - lo) / max(hi - lo, 1e-6), 0, 1)
        Image.fromarray((n * 255).astype("uint8")).save(saida / f.name)
    return len(arqs), dev


def efeito_ff(a, w: int, h: int, dur: float = 1.0, fps: float = 30) -> str:
    """filter_complex de foco/névoa. [0:v] = cor, [1:v] = profundidade (cinza). `format=gbrp` é obrigatório."""
    base = f"[1:v]scale={w}:{h},format=gray"
    if a.efeito == "foco":
        g = int(round(a.foco * 255))
        return (f"[0:v]format=gbrp,split[a][b];[b]gblur=sigma={a.desfoque}[bl];color=c=0x{g:02x}{g:02x}{g:02x}:s={w}x{h}:r={fps}:d={dur},format=gray[f];"
                f"{base}[d];[d][f]blend=all_mode=difference,eq=contrast={a.forca},gblur=sigma=3,format=gbrp[m];[a][bl][m]maskedmerge")
    return (f"[0:v]format=gbrp[a];color=c=0x{a.cor}:s={w}x{h}:r={fps}:d={dur},format=gbrp[f];{base},negate,eq=contrast={a.forca}:brightness=-0.1,"
            f"gblur=sigma=3,format=gbrp[m];[a][f][m]maskedmerge")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="foto, vídeo ou vídeo#ini-fim")
    ap.add_argument("--efeito", choices=["mapa", "foco", "nevoa"], default="mapa")
    ap.add_argument("--modelo", default=MODELO)
    ap.add_argument("--lado", type=int, default=960, help="lado maior para o modelo (vídeo; foto usa o tamanho original)")
    ap.add_argument("--foco", type=float, default=0.7, help="foco: profundidade nítida, 0 (longe) a 1 (perto)")
    ap.add_argument("--desfoque", type=float, default=10, help="foco: sigma do desfoque")
    ap.add_argument("--cor", default="dde6f0", help="névoa: cor hex sem #")
    ap.add_argument("--forca", type=float, default=1.4, help="contraste da máscara (foco/névoa)")
    ap.add_argument("--tmix", type=int, default=3, help="vídeo: média temporal do mapa (tira pisca); 0 desliga")
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida")
    ap.add_argument("--pesquisa", action="store_true", help="libera modelo não comercial (uso pessoal, pedido explícito)")
    a = ap.parse_args()
    V.checar_licenca(a.modelo, a.pesquisa)
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    V.entrar_no_venv()
    foto = entrada.suffix.lower() in IMG
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.efeito, a.modelo, a.lado, a.foco, a.desfoque, a.cor, a.forca, a.tmix)
    sufixo = "profundidade" if a.efeito == "mapa" else a.efeito
    ext = "png" if foto else "mp4"
    saida, existe = V.caminho_saida(projeto, a.plano, sufixo, ext, h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    tmp = Path(tempfile.mkdtemp(prefix="prof_"))
    t0 = time.time()
    try:
        q = tmp / "q"
        if foto:
            q.mkdir()
            from PIL import Image
            Image.open(entrada).convert("RGB").save(q / "00000.png")
            fps, (w, hh) = 30, Image.open(entrada).size
        else:
            V.extrair_quadros(entrada, q, a.lado, None, ini, fim)
            v = V.info_video(entrada)
            fps = v["fps"]
        n, dev = calcular(q, tmp / "d", a.modelo)
        if a.efeito == "mapa":
            if foto:
                shutil.copyfile(tmp / "d" / "00000.png", saida)
            else:
                vf = "format=gray" + (f",tmix=frames={a.tmix}" if a.tmix > 1 else "")
                V.rodar(["ffmpeg", "-y", "-v", "error", "-framerate", f"{fps}", "-i", tmp / "d" / "%05d.png", "-vf", vf,
                         "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", saida])
        else:  # foco/névoa: precisa do vídeo/foto original recortado em escala de trabalho
            if foto:
                V.rodar(["ffmpeg", "-y", "-v", "error", "-i", entrada, "-i", tmp / "d" / "00000.png", "-filter_complex",
                         efeito_ff(a, w, hh), "-frames:v", "1", saida])
            else:
                cor = tmp / "cor"
                V.extrair_quadros(entrada, cor, None, None, ini, fim)
                v = V.info_video(entrada)
                V.rodar(["ffmpeg", "-y", "-v", "error", "-framerate", f"{fps}", "-i", cor / "%05d.png", "-framerate", f"{fps}",
                         "-i", tmp / "d" / "%05d.png", "-filter_complex", efeito_ff(a, v["largura"], v["altura"], len(list((tmp / "d").glob("*.png"))) / fps + 1, fps),
                         "-frames:v", str(n), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", saida])
        V.sidecar(saida, h, f"profundidade:{a.efeito}", modelo=a.modelo, quadros=n, dispositivo=dev, segundos=round(time.time() - t0, 1))
        V.licenca_md(projeto, saida, "Apache-2.0 (Depth Anything V2 Small)", "huggingface.co/depth-anything/Depth-Anything-V2-Small-hf")
        print(f"ok: {saida} ({n} quadro(s), {dev}) em {time.time() - t0:.1f}s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
