#!/usr/bin/env python3
"""Máscara de UM objeto por clique em vídeo (SAM 2.1, Apache-2.0): clique/ponto no 1º quadro -> máscara por quadro.
Serve para: remover objeto (máscara -> Bria Eraser/VOID), recortar produto escolhido, isolar um item. A borda é DURA (sem alpha
fino): para pessoa use matte.py (RVM); aqui use `--dilatar` antes de mandar para eraser. ~1,1 s/quadro (modelo tiny, MPS).
Saída: gerado/vfx/<plano>_mascara-<nome>_vNN.mp4 (cinza, branco = objeto) e, com --alpha, <plano>_recorte-<nome>_vNN.webm.
--ponto aceita fração (0..1) ou pixels, no quadro 0 do trecho; repita para marcar partes diferentes do objeto (um clique só
pega a parte clicada) e use --negativo no que não é o objeto. Exemplo:
  sam2.py brutos/video/a.mp4#0-3 --ponto 0.5 0.3 --ponto 0.5 0.7 --nome caixa --dilatar 12 --projeto . --plano p04"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402

MODELO = "facebook/sam2.1-hiera-tiny"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="vídeo ou vídeo#ini-fim")
    ap.add_argument("--ponto", nargs=2, type=float, action="append", required=True, metavar=("X", "Y"),
                    help="clique no objeto; repita 2-3x em partes diferentes (um clique só pega a parte: rosto, não a pessoa)")
    ap.add_argument("--negativo", nargs=2, type=float, action="append", default=[], metavar=("X", "Y"), help="clique no que NÃO é o objeto")
    ap.add_argument("--nome", default="objeto")
    ap.add_argument("--lado", type=int, default=720, help="lado maior de trabalho (16 GB de RAM: não suba muito)")
    ap.add_argument("--dilatar", type=int, default=0, help="engrossa a máscara N px (use 8-20 antes do eraser)")
    ap.add_argument("--alpha", action="store_true", help="também grava o recorte com alpha (WebM)")
    ap.add_argument("--modelo", default=MODELO)
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida")
    ap.add_argument("--pesquisa", action="store_true")
    a = ap.parse_args()
    V.checar_licenca(a.modelo, a.pesquisa)
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    V.entrar_no_venv()
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.ponto, a.negativo, a.lado, a.dilatar, a.alpha, a.modelo)
    saida, existe = V.caminho_saida(projeto, a.plano, f"mascara-{a.nome}", "mp4", h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    import numpy as np
    import torch
    from PIL import Image
    from transformers import Sam2VideoModel, Sam2VideoProcessor
    tmp = Path(tempfile.mkdtemp(prefix="sam2_"))
    t0 = time.time()
    try:
        n = V.extrair_quadros(entrada, tmp / "q", a.lado, None, ini, fim)
        fps = V.info_video(entrada)["fps"]
        dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
        frames = [np.array(Image.open(f).convert("RGB")) for f in sorted((tmp / "q").glob("*.png"))]
        hh, ww = frames[0].shape[:2]
        vid = V.info_video(entrada)
        conv = lambda p: [p[0] * ww if p[0] <= 1 else p[0] * ww / vid["largura"], p[1] * hh if p[1] <= 1 else p[1] * hh / vid["altura"]]  # noqa: E731
        pts = [conv(p) for p in a.ponto] + [conv(p) for p in a.negativo]
        rotulos = [1] * len(a.ponto) + [0] * len(a.negativo)
        model = Sam2VideoModel.from_pretrained(a.modelo).to(dev)
        proc = Sam2VideoProcessor.from_pretrained(a.modelo)
        sess = proc.init_video_session(video=frames, inference_device=dev, video_storage_device="cpu", dtype=torch.float32)
        proc.add_inputs_to_inference_session(inference_session=sess, frame_idx=0, obj_ids=1, input_points=[[pts]], input_labels=[[rotulos]])
        model(inference_session=sess, frame_idx=0)
        masks = tmp / "m"
        masks.mkdir()
        for o in model.propagate_in_video_iterator(sess):
            m = proc.post_process_masks([o.pred_masks], original_sizes=[[sess.video_height, sess.video_width]], binarize=True)[0]
            Image.fromarray((m[0, 0].cpu().numpy() * 255).astype(np.uint8)).save(masks / f"{o.frame_idx:05d}.png")
        filtro = ",".join(["dilation"] * a.dilatar)
        V.rodar(["ffmpeg", "-y", "-v", "error", "-framerate", f"{fps}", "-start_number", "0", "-i", masks / "%05d.png",
                 "-vf", ",".join(["format=gray"] + ([filtro] if filtro else [])), "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", saida])
        V.sidecar(saida, h, "sam2", quadros=n, dispositivo=dev, segundos=round(time.time() - t0, 1))
        V.licenca_md(projeto, saida, "Apache-2.0 (SAM 2.1)", "github.com/facebookresearch/sam2")
        if a.alpha:
            base = tmp / "base.mp4"
            V.rodar(["ffmpeg", "-y", "-v", "error"] + (["-ss", str(ini)] if ini else []) + (["-t", str(fim - (ini or 0))] if fim else [])
                    + ["-i", entrada, "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", base])
            rec = saida.with_name(saida.name.replace("_mascara-", "_recorte-").rsplit(".", 1)[0] + ".webm")
            V.alpha_pack(masks, base, rec, fps, "webm", 30, filtro)
            V.sidecar(rec, h, "sam2", quadros=n)
            print("recorte:", rec)
        print(f"ok: {saida} ({n} quadros, {dev}) em {time.time() - t0:.0f}s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
