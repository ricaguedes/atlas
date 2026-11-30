#!/usr/bin/env python3
"""Gera proxies H.264 CFR em proxies/ para os vídeos que o Remotion decodifica mal (HEVC, ProRes, VFR, HDR, 4K).

Uso: proxies.py <projeto> [--todos] [--fps 30] [--altura-max 1920] [--simular]
Sem --todos, só gera para quem precisa. O original em brutos/ nunca é tocado. O proxy mantém o mesmo nome
(.mp4) e a mesma duração, então tempos de transcrição/silêncio/EDL valem para os dois.
Rotação do celular já sai aplicada (o proxy sai em pé). Keyframe a cada 1 s (-g = fps): o seek do Remotion não trava.
Existindo o proxy, não refaz.
"""
import argparse
import json
import os
import subprocess
import sys

EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mxf")
HDR = ("arib-std-b67", "smpte2084")
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def sonda(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,width,height,r_frame_rate,avg_frame_rate,color_transfer:stream_side_data=rotation",
                        "-of", "json", arq], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)["streams"][0]
    except (ValueError, KeyError, IndexError):
        return None


def fps_num(s):
    a, _, b = (s or "0/1").partition("/")
    return float(a) / float(b or 1) if float(b or 1) else 0.0


def motivos(s, altura_max):
    m = []
    if s.get("codec_name") in ("hevc", "h265", "prores", "av1", "vp9"):
        m.append(s["codec_name"])
    if abs(fps_num(s.get("r_frame_rate")) - fps_num(s.get("avg_frame_rate"))) > 0.01:
        m.append("VFR")
    if s.get("color_transfer") in HDR:
        m.append("HDR")
    if max(s.get("width", 0), s.get("height", 0)) > altura_max:
        m.append("%dx%d grande" % (s.get("width", 0), s.get("height", 0)))
    return m


def tem_zscale():
    r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
    return " zscale " in r.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--todos", action="store_true", help="gera proxy de todos, mesmo os que não precisam")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--altura-max", type=int, default=1920, help="lado maior do proxy (padrão 1920)")
    ap.add_argument("--simular", action="store_true", help="só lista o que faria")
    a = ap.parse_args()
    pasta = os.path.join(a.projeto, "brutos", "video")
    if not os.path.isdir(pasta):
        sys.exit("ERRO: não achei " + pasta)
    os.makedirs(os.path.join(a.projeto, "proxies"), exist_ok=True)
    feitos = 0
    for nome in sorted(os.listdir(pasta)):
        if not nome.lower().endswith(EXT) or nome.startswith("."):
            continue
        origem = os.path.join(pasta, nome)
        destino = os.path.join(a.projeto, "proxies", os.path.splitext(nome)[0] + ".mp4")
        s = sonda(origem)
        if not s:
            print("pulei (sem vídeo): " + nome)
            continue
        porque = motivos(s, a.altura_max)
        if not porque and not a.todos:
            print("não precisa: %s (H.264, CFR, SDR)" % nome)
            continue
        if os.path.exists(destino):
            print("já existe: " + destino)
            continue
        vf = []
        if s.get("color_transfer") in HDR:
            if tem_zscale():
                vf.append(TONEMAP)
            else:
                print("AVISO: ffmpeg sem zscale; HDR de %s vai sair com cor lavada (instale um ffmpeg completo)." % nome)
        lado = a.altura_max
        vf.append("scale='if(gt(iw,ih),min(iw,%d),-2)':'if(gt(iw,ih),-2,min(ih,%d))'" % (lado, lado))
        print("proxy de %s (%s)" % (nome, ", ".join(porque) or "pedido"), flush=True)
        if a.simular:
            continue
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", origem, "-map", "0:v:0", "-map", "0:a:0?", "-vf", ",".join(vf),
               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(a.fps), "-g", str(a.fps),
               "-fps_mode", "cfr", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", destino + ".parcial.mp4"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("ERRO do ffmpeg em %s:\n%s" % (nome, r.stderr[-400:]))
        os.replace(destino + ".parcial.mp4", destino)
        feitos += 1
    print("%d proxy(s) gerado(s)." % feitos)


if __name__ == "__main__":
    main()
