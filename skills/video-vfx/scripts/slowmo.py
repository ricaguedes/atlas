#!/usr/bin/env python3
"""Câmera lenta: gera quadros novos entre os existentes e devolve um vídeo MAIS LONGO no mesmo fps (toca normal no Remotion).
  --motor rife    RIFE ncnn-vulkan (MIT): melhor qualidade; 60 -> 120 quadros 540x960 em ~19 s (instale: vfx_doctor.py --instalar rife)
  --motor ffmpeg  minterpolate (sem instalar nada): mais artefatos em movimento rápido/mão na frente da câmera
--fator 2 = 2x mais lento (30 -> 60 quadros/s interpolados, tocados a 30). O trecho (#ini-fim) é o que fica lento; o resto
do plano continua com o clipe original. Remotion NÃO cria quadros novos: sem esta etapa, playbackRate baixo só repete quadro.
Saída: gerado/vfx/<plano>_slowmo_vNN.mp4 (mudo). --definir-midia grava no `midia` do plano (substitui o clipe).
Exemplo: slowmo.py brutos/video/a.mp4#3.0-4.5 --fator 3 --projeto . --plano p02 --definir-midia"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="vídeo ou vídeo#ini-fim (segundos)")
    ap.add_argument("--fator", type=int, default=2, help="2, 3 ou 4 (padrão 2)")
    ap.add_argument("--motor", choices=["rife", "ffmpeg"], default=None, help="padrão: rife se instalado, senão ffmpeg")
    ap.add_argument("--lado", type=int, default=1920, help="limita o lado maior (RIFE em 4K é lento)")
    ap.add_argument("--modelo", default="rife-v4.15")
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida")
    ap.add_argument("--definir-midia", action="store_true")
    a = ap.parse_args()
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    rife = V.exe("rife-ncnn-vulkan")
    motor = a.motor or ("rife" if rife else "ffmpeg")
    if motor == "rife" and not rife:
        V.sair("RIFE não instalado: python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar rife  (ou --motor ffmpeg)", 2)
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.fator, motor, a.lado, a.modelo)
    saida, existe = V.caminho_saida(projeto, a.plano, "slowmo", "mp4", h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    v = V.info_video(entrada)
    tmp = Path(tempfile.mkdtemp(prefix="slowmo_"))
    t0 = time.time()
    try:
        q = tmp / "q"
        n = V.extrair_quadros(entrada, q, a.lado, None, ini, fim)
        fps = v["fps"]
        if motor == "rife":
            o = tmp / "o"
            o.mkdir()
            V.rodar([rife, "-i", q, "-o", o, "-m", Path(rife).parent / a.modelo, "-n", n * a.fator, "-f", "%08d.png"])
            V.rodar(["ffmpeg", "-y", "-v", "error", "-framerate", f"{fps}", "-i", o / "%08d.png", "-c:v", "libx264", "-crf", "16",
                     "-pix_fmt", "yuv420p", "-movflags", "+faststart", saida])
        else:
            V.rodar(["ffmpeg", "-y", "-v", "error", "-framerate", f"{fps}", "-i", q / "%05d.png", "-vf",
                     f"minterpolate=fps={fps * a.fator}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts=PTS*{a.fator}",
                     "-r", f"{fps}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", saida])
        w = V.info_video(saida)
        V.sidecar(saida, h, f"slowmo:{motor}", fator=a.fator, quadros_entrada=n, quadros_saida=w["frames"], segundos=round(time.time() - t0, 1))
        V.licenca_md(projeto, saida, "processado localmente (RIFE, MIT); sem restrição na saída" if motor == "rife" else "processado localmente (ffmpeg); sem restrição na saída", "gerado localmente")
        if a.definir_midia:
            V.definir_midia(projeto, a.plano, saida)
        print(f"ok: {saida} ({n} -> {w['frames']} quadros, {w['duracao_s']:.2f}s) em {time.time() - t0:.0f}s [{motor}]")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
