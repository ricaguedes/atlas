#!/usr/bin/env python3
"""Vídeo de referência vira números: ritmo de cortes, duração, volume (LUFS) e uma folha de contato para a legenda.

Uso: referencia.py <video>... --projeto <pasta> [--limiar 0.3]
Grava plano/referencia.md (uma seção por vídeo) e _organizacao/folhas/<nome>.jpg. Só ffmpeg. Corte = mudança de cena
acima do limiar (0.3; baixe para 0.2 se a referência tem transições suaves). Legenda (palavras por página e posição em %
do quadro) não se mede em código: olhe a folha e anote no fim da seção.
"""
import argparse
import os
import re
import statistics
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import folha_contato as F  # noqa: E402


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i"] + args + ["-f", "null", "-"], capture_output=True, text=True).stderr


def medir(arq, limiar):
    dur = F.duracao(arq)
    cortes = [float(x) for x in re.findall(r"pts_time:([\d.]+)", ff([arq, "-an", "-vf", "select='gt(scene,%s)',showinfo" % limiar]))]
    planos = [b - a for a, b in zip([0.0] + cortes, cortes + [dur])]
    res = re.search(r"Summary:.*", ff([arq, "-vn", "-af", "ebur128=peak=true"]), re.S)
    pega = lambda rx: float(re.search(rx, res.group(0)).group(1)) if res and re.search(rx, res.group(0)) else None  # noqa: E731
    return {"dur": dur, "cortes": len(cortes), "planos": planos, "lufs": pega(r"I:\s+(-?[\d.]+) LUFS"), "lra": pega(r"LRA:\s+([\d.]+) LU"),
            "pico": pega(r"Peak:\s+(-?[\d.]+) dBFS")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--limiar", type=float, default=0.3)
    a = ap.parse_args()
    linhas = ["# Referência: números medidos", "", "Valem mais que os padrões das skills (abaixo só do pedido do usuário).", ""]
    for v in a.videos:
        if not os.path.isfile(v):
            sys.exit("ERRO: arquivo não existe: " + v)
        nome = os.path.splitext(os.path.basename(v))[0]
        m = medir(v, a.limiar)
        p = m["planos"]
        fmt = lambda x, u="": "n/d" if x is None else "%.1f%s" % (x, u)  # noqa: E731
        linhas += ["## " + nome, "- duração: %.1f s; cortes: %d (1 a cada %.1f s)" % (m["dur"], m["cortes"], m["dur"] / max(1, m["cortes"])),
                   "- plano: média %.1f s, mediana %.1f s, mín %.1f s, máx %.1f s" % (statistics.mean(p), statistics.median(p), min(p), max(p)),
                   "- volume: %s LUFS integrado, LRA %s LU, pico %s dBFS" % (fmt(m["lufs"]), fmt(m["lra"]), fmt(m["pico"])),
                   "- legenda (palavras por página, posição em %% do quadro): olhar _organizacao/folhas/%s.jpg e anotar aqui" % nome, ""]
        F.folha(v, os.path.abspath(a.projeto), None)
    os.makedirs(os.path.join(a.projeto, "plano"), exist_ok=True)
    with open(os.path.join(a.projeto, "plano", "referencia.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
