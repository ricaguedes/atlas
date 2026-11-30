#!/usr/bin/env python3
"""Folha de contato: vários quadros do vídeo numa imagem só, para o agente olhar e descrever o clipe.

Uso:
  folha_contato.py <video|pasta> [--projeto <pasta>] [--quadros N] [--momento SEG]
Sem opções, gera _organizacao/folhas/<nome>.jpg com até 24 quadros (grade de 6 colunas).
Clipe curto (< 10 s): um quadro por segundo. Imprime o tempo (s) de cada quadro, em ordem de leitura.
"""
import argparse
import math
import os
import subprocess
import sys

EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")


def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def raiz_do_projeto(arq, dado):
    if dado:
        return os.path.abspath(dado)
    pasta = os.path.dirname(os.path.abspath(arq))
    while pasta != os.path.dirname(pasta):
        if os.path.isdir(os.path.join(pasta, "brutos")) or os.path.isdir(os.path.join(pasta, "_organizacao")):
            return pasta
        pasta = os.path.dirname(pasta)
    return os.path.dirname(os.path.abspath(arq))


def ffmpeg(args):
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("ERRO: ffmpeg não encontrado (mac: brew install ffmpeg; Windows: winget install Gyan.FFmpeg).")
    if r.returncode != 0:
        sys.exit("ERRO do ffmpeg: " + r.stderr[-300:])


def folha(arq, projeto, quadros):
    dur = duracao(arq)
    if dur <= 0:
        print("pulei (sem duração): " + arq)
        return
    n = quadros or (max(4, int(math.ceil(dur))) if dur < 10 else 24)
    n = min(n, 24)
    cols = min(n, 6)
    rows = int(math.ceil(n / float(cols)))
    nome = os.path.splitext(os.path.basename(arq))[0]
    saida = os.path.join(projeto, "_organizacao", "folhas", nome + ".jpg")
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    # amostra no meio de cada fatia: evita o 1º quadro preto e o último quadro fora do arquivo
    passo = dur / n
    filtro = "fps=1/%.4f:start_time=%.4f,scale=360:360:force_original_aspect_ratio=decrease,tile=%dx%d" % (passo, passo / 2, cols, rows)
    ffmpeg(["-i", arq, "-vf", filtro, "-frames:v", "1", "-q:v", "3", saida])
    tempos = ", ".join("%.1f" % (passo / 2 + i * passo) for i in range(n))
    print("%s -> %s\n  quadros (s), da esquerda p/ direita e de cima p/ baixo: %s" % (nome, saida, tempos))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("alvo", help="arquivo de vídeo ou pasta (varre recursivamente)")
    ap.add_argument("--projeto", help="pasta do projeto (padrão: acha a que tem brutos/ acima do arquivo)")
    ap.add_argument("--quadros", type=int, help="número de quadros (máx. 24)")
    ap.add_argument("--momento", type=float, help="extrai só o quadro desse segundo, em tamanho real")
    a = ap.parse_args()
    if os.path.isdir(a.alvo):
        arqs = sorted(os.path.join(d, f) for d, _, fs in os.walk(a.alvo) for f in fs
                      if f.lower().endswith(EXT) and not f.startswith("."))
    else:
        arqs = [a.alvo]
    if not arqs:
        sys.exit("Nenhum vídeo encontrado em " + a.alvo)
    for arq in arqs:
        if not os.path.isfile(arq):
            sys.exit("ERRO: arquivo não existe: " + arq)
        projeto = raiz_do_projeto(arq, a.projeto)
        if a.momento is not None:
            nome = os.path.splitext(os.path.basename(arq))[0]
            saida = os.path.join(projeto, "_organizacao", "folhas", "%s_%ss.jpg" % (nome, ("%g" % a.momento).replace(".", "-")))
            os.makedirs(os.path.dirname(saida), exist_ok=True)
            ffmpeg(["-ss", str(a.momento), "-i", arq, "-frames:v", "1", "-q:v", "2", saida])
            print(saida)
        else:
            folha(arq, projeto, a.quadros)


if __name__ == "__main__":
    main()
