#!/usr/bin/env python3
"""Efeitos de vídeo só com ffmpeg (sem IA): chroma key, estabilização, delogo (marca d'água fixa), nitidez/denoise.
  chroma      fundo verde/azul REAL e iluminado -> alpha (melhor e mais barato que IA; sem tremida). Amostra a cor do fundo
              nos 4 cantos (--cor auto) em vez de chutar. Saída WebM VP9 alpha (--formato mov = ProRes 4444).
  estabilizar vidstab em 2 passes (precisa de ffmpeg-full) ou deshake (nativo, mais fraco). Corta/zoom leve nas bordas.
  delogo      apaga marca fixa num retângulo (x y w h) por interpolação; só serve para marca pequena e parada.
  nitidez     lanczos + unsharp + hqdn3d: ampliação leve (1,6 s/60 quadros), alternativa barata ao upscale IA.
Saída: gerado/vfx/<plano>_<comando>_vNN.(webm|mov|mp4). `estabilizar`, `delogo` e `nitidez` SUBSTITUEM o clipe:
--definir-midia grava no `midia` do plano. Exemplos:
  ffx.py chroma brutos/video/verde.mp4 --projeto . --plano p02
  ffx.py estabilizar brutos/video/a.mp4#1-5 --suavizar 15 --projeto . --plano p03 --definir-midia
  ffx.py delogo clipe.mp4 --retangulo 900 40 120 60 --saida out/limpo.mp4"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402


def cor_do_fundo(arq: Path, ini) -> str:
    """Mediana dos 4 cantos (blocos 16x16) do 1º quadro, em hex. Cantos com pessoa/objeto estragam: confira a cor."""
    v = V.info_video(arq)
    W, H = v["largura"], v["altura"]
    pts = [(4, 4), (W - 20, 4), (4, H - 20), (W - 20, H - 20)]
    cores = []
    for x, y in pts:
        r = subprocess.run(["ffmpeg", "-v", "error"] + (["-ss", str(ini)] if ini else []) + ["-i", str(arq), "-vf", f"crop=16:16:{x}:{y}",
                           "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        px = [r.stdout[i:i + 3] for i in range(0, len(r.stdout), 3)]
        cores.append(tuple(sorted(p[c] for p in px)[len(px) // 2] for c in range(3)))
    med = tuple(sorted(c[i] for c in cores)[2] for i in range(3))  # mediana (índice 2 de 4 = a maior das do meio)
    return "%02x%02x%02x" % med


def entrada_ffmpeg(arq: Path, ini, fim) -> list:
    return (["-ss", str(ini)] if ini is not None else []) + (["-t", str(fim - (ini or 0))] if fim is not None else []) + ["-i", str(arq)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("chroma")
    c.add_argument("--cor", default="auto", help="hex do fundo (ex.: 00b140) ou auto (amostra os cantos)")
    c.add_argument("--similaridade", type=float, default=0.12, help="0.08-0.2; sobe = tira mais")
    c.add_argument("--mistura", type=float, default=0.04, help="suavidade da borda")
    c.add_argument("--despill", type=float, default=0.3, help="0 desliga. Alto esmaece dourado/pele (começar em 0.3)")
    c.add_argument("--formato", choices=["webm", "mov"], default="webm")
    e = sub.add_parser("estabilizar")
    e.add_argument("--motor", choices=["vidstab", "deshake"], default=None)
    e.add_argument("--suavizar", type=int, default=15)
    d = sub.add_parser("delogo")
    d.add_argument("--retangulo", nargs=4, type=int, required=True, metavar=("X", "Y", "W", "H"))
    n = sub.add_parser("nitidez")
    n.add_argument("--lado", type=int, default=1920)
    n.add_argument("--denoise", action="store_true")
    for p in (c, e, d, n):
        p.add_argument("entrada", help="vídeo ou vídeo#ini-fim")
        p.add_argument("--projeto"), p.add_argument("--plano"), p.add_argument("--saida")
        p.add_argument("--definir-midia", action="store_true")
    a = ap.parse_args()
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    projeto = V.achar_projeto(a.projeto)
    ext = ("webm" if a.formato == "webm" else "mov") if a.cmd == "chroma" else "mp4"
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, vars(a).get("cmd"), {k: v for k, v in vars(a).items() if k in
                  ("cor", "similaridade", "mistura", "despill", "formato", "motor", "suavizar", "retangulo", "lado", "denoise")})
    saida, existe = V.caminho_saida(projeto, a.plano, a.cmd, ext, h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    ent = entrada_ffmpeg(entrada, ini, fim)
    base = ["ffmpeg", "-y", "-v", "error"]
    if a.cmd == "chroma":
        cor = cor_do_fundo(entrada, ini) if a.cmd == "chroma" and a.cor == "auto" else a.cor.lstrip("#")
        print(f"cor do fundo: #{cor}")
        vf = f"chromakey=color=0x{cor}:similarity={a.similaridade}:blend={a.mistura}"
        if a.despill > 0:
            tipo = "green" if int(cor[2:4], 16) >= int(cor[4:6], 16) else "blue"
            vf += f",despill=type={tipo}:mix={a.despill}:expand=0.1"
        if a.formato == "mov":
            V.rodar(base + ent + ["-an", "-vf", vf + ",format=yuva444p10le", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", saida])
        else:
            V.rodar(base + ent + ["-an", "-vf", vf + ",format=yuva420p", "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "28", "-row-mt", "1",
                                  "-auto-alt-ref", "0", saida])
        lic = ("processado localmente (ffmpeg); sem restrição na saída", "gerado localmente")
    elif a.cmd == "estabilizar":
        full = next((Path(c) for c in (V.exe("ffmpeg"), "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg") if c and Path(c).exists()
                     and "vidstabdetect" in subprocess.run([str(c), "-hide_banner", "-filters"], capture_output=True, text=True).stdout), None)
        motor = a.motor or ("vidstab" if full else "deshake")
        if not a.motor and not full:
            print("AVISO: vidstab indisponível (brew install ffmpeg-full); usando deshake, que é mais fraco.")
        if motor == "vidstab" and not full:
            V.sair("vidstab não existe neste ffmpeg. mac: brew install ffmpeg-full | Windows: build 'full' (gyan.dev). Ou --motor deshake.", 2)
        cod = ["-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        if motor == "vidstab":
            trf = Path(tempfile.mkdtemp(prefix="vs_")) / "t.trf"
            V.rodar([full, "-y", "-v", "error"] + ent + ["-vf", f"vidstabdetect=shakiness=5:result={trf}", "-f", "null", "-"])
            V.rodar([full, "-y", "-v", "error"] + ent + ["-vf", f"vidstabtransform=input={trf}:smoothing={a.suavizar}:zoom=1,unsharp=5:5:0.8:3:3:0.4"] + cod + [saida])
        else:
            V.rodar(base + ent + ["-vf", "deshake=rx=32:ry=32:edge=mirror"] + cod + [saida])
        lic = ("processado localmente (ffmpeg); sem restrição na saída", "gerado localmente")
    elif a.cmd == "delogo":
        x, y, w, hh = a.retangulo
        V.rodar(base + ent + ["-an", "-vf", f"delogo=x={x}:y={y}:w={w}:h={hh}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", saida])
        lic = ("processado localmente (ffmpeg); sem restrição na saída", "gerado localmente")
    else:
        v = V.info_video(entrada)
        esc = f"scale=-2:{a.lado}:flags=lanczos" if v["altura"] >= v["largura"] else f"scale={a.lado}:-2:flags=lanczos"
        vf = ("hqdn3d=4:3:6:4.5," if a.denoise else "") + esc + ",unsharp=5:5:0.8"
        V.rodar(base + ent + ["-an", "-vf", vf, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", saida])
        lic = ("processado localmente (ffmpeg); sem restrição na saída", "gerado localmente")
    V.sidecar(saida, h, f"ffx:{a.cmd}")
    V.licenca_md(projeto, saida, *lic)
    if a.definir_midia and a.cmd != "chroma":
        V.definir_midia(projeto, a.plano, saida)
    print(f"ok: {saida}")


if __name__ == "__main__":
    main()
