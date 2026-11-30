#!/usr/bin/env python3
"""Acha as cenas de um vídeo longo com PySceneDetect (opcional). Útil para a coluna "o que tem" do inventário.

Instalar (mac e Windows): python3 -m pip install "scenedetect[opencv-headless]"   (Windows: py -m pip ...)
Uso: cenas.py <video> [--projeto <pasta>] [--rapido] [--sem-imagens]
Saída: _organizacao/cenas/<nome>/cenas.csv (+ 1 imagem por cena) e a lista de cenas impressa em segundos.
Por padrão usa detect-adaptive (câmera na mão, celular). --rapido usa detect-content (cortes secos de edição).
"""
import argparse
import csv
import glob
import os
import shutil
import subprocess
import sys


def achar_cli():
    exe = shutil.which("scenedetect")
    if exe:
        return [exe]
    venv = os.path.join(os.path.dirname(sys.executable), "scenedetect")
    if os.path.exists(venv):
        return [venv]
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--projeto", help="pasta do projeto (padrão: acima de brutos/)")
    ap.add_argument("--rapido", action="store_true", help="detect-content em vez de detect-adaptive")
    ap.add_argument("--sem-imagens", action="store_true", help="não salva a imagem de cada cena")
    a = ap.parse_args()
    cli = achar_cli()
    if not cli:
        sys.exit('PySceneDetect não instalado. Instale com: python3 -m pip install "scenedetect[opencv-headless]"\n'
                 "(opcional: sem ele, use folha_contato.py para olhar o clipe).")
    if not os.path.isfile(a.video):
        sys.exit("ERRO: arquivo não existe: " + a.video)
    video = os.path.abspath(a.video)
    projeto = os.path.abspath(a.projeto) if a.projeto else None
    if not projeto:
        p = os.path.dirname(video)
        while p != os.path.dirname(p) and not os.path.isdir(os.path.join(p, "brutos")):
            p = os.path.dirname(p)
        projeto = p if os.path.isdir(os.path.join(p, "brutos")) else os.path.dirname(video)
    nome = os.path.splitext(os.path.basename(video))[0]
    saida = os.path.join(projeto, "_organizacao", "cenas", nome)
    os.makedirs(saida, exist_ok=True)
    cmd = cli + ["-i", video, "-o", saida, "detect-content" if a.rapido else "detect-adaptive", "list-scenes", "-f", "cenas.csv"]
    if not a.sem_imagens:
        cmd += ["save-images", "-n", "1", "-q", "85"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ERRO do scenedetect:\n" + (r.stderr or r.stdout)[-500:])
    csv_path = os.path.join(saida, "cenas.csv")
    with open(csv_path, newline="", encoding="utf-8") as f:
        linhas = list(csv.reader(f))
    # 1ª linha é a lista de timecodes; 2ª é o cabeçalho
    cab, dados = linhas[1], linhas[2:]
    i_ini, i_fim, i_dur = cab.index("Start Time (seconds)"), cab.index("End Time (seconds)"), cab.index("Length (seconds)")
    print("%d cenas em %s (imagens em %s)" % (len(dados), nome, saida))
    for n, d in enumerate(dados, 1):
        print("  cena %02d: %7.2f s -> %7.2f s (%.1f s)" % (n, float(d[i_ini]), float(d[i_fim]), float(d[i_dur])))
    if not a.sem_imagens and not glob.glob(os.path.join(saida, "*.jpg")):
        print("aviso: nenhuma imagem salva")


if __name__ == "__main__":
    main()
