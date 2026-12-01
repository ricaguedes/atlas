#!/usr/bin/env python3
"""voz_editada.py — audio/voz_editada.wav a partir do plano/edl.json, só com ffmpeg (sem motor de render).

  voz_editada.py <projeto>

Cada trecho sai da fonte original pelos MESMOS frames da imagem (tempo.trechos_em_frames: início na fonte e duração),
com fade de fade_ms nas duas pontas (tira o estalo da emenda), tudo emendado em 48 kHz estéreo. A duração final bate com
a do EDL em frames (conferida no ffprobe, ±1 frame). É a voz do mix no caminho editar (video-audio/mixar.py).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "video", "scripts"))
import tempo  # noqa: E402  linha do tempo única


def gerar(proj: Path) -> Path:
    edl = json.loads((proj / "plano/edl.json").read_text(encoding="utf-8"))
    fps, tf = edl["fps"], tempo.trechos_em_frames(edl)
    fontes = list(dict.fromkeys(t["fonte"] for t in tf))
    entradas = []
    for f in fontes:
        entradas += ["-i", str(proj / edl["fontes"][f]["arquivo"])]  # a fonte, nunca o proxy (o áudio do proxy pode ter sido refeito)
    filtros, partes = [], []
    for i, t in enumerate(tf):
        a, d, fd = t["fonte_inicio"] / fps, t["dur"] / fps, min(t["fade"] / fps, t["dur"] / fps / 4)
        filtros.append("[%d:a]atrim=start=%.6f:duration=%.6f,asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                       "apad=whole_dur=%.6f,afade=t=in:d=%.6f,afade=t=out:st=%.6f:d=%.6f[a%d]" % (fontes.index(t["fonte"]), a, d, d, fd, d - fd, fd, i))
        partes.append("[a%d]" % i)
    fc = ";".join(filtros) + ";" + "".join(partes) + "concat=n=%d:v=0:a=1[o]" % len(partes)
    saida = proj / "audio/voz_editada.wav"
    saida.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *entradas, "-filter_complex", fc, "-map", "[o]", "-c:a", "pcm_s16le", str(saida)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(saida)],
                               capture_output=True, text=True).stdout)
    esperado = tf[-1]["fim"] / fps
    if abs(dur - esperado) > 1.0 / fps:
        sys.exit("ERRO: voz_editada.wav com %.3f s; o EDL tem %.3f s" % (dur, esperado))
    print("audio/voz_editada.wav: %.3f s (%d trechos, = EDL em frames)" % (dur, len(tf)))
    return saida


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    gerar(Path(ap.parse_args().projeto).expanduser().resolve())


if __name__ == "__main__":
    main()
