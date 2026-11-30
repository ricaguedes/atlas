#!/usr/bin/env python3
"""Detecta silêncios com limiar adaptativo (ffmpeg loudnorm -> silencedetect).

Passo 1: loudnorm em JSON mede o limiar de gate (input_thresh) do próprio arquivo.
Passo 2: silencedetect usa esse limiar como "noise". Serve para sala silenciosa ou barulhenta.
Saída: JSON em ms, relativo ao início da fonte (mesma regra da transcrição).
"""
import argparse
import json
import os
import re
import subprocess
import sys


def rodar(cmd):
    try:
        return subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True, check=False).stderr
    except FileNotFoundError:
        sys.exit("ERRO: ffmpeg não encontrado (mac: brew install ffmpeg; Windows: winget install Gyan.FFmpeg).")


def duracao_ms(arq):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                         capture_output=True, text=True).stdout.strip()
    return int(round(float(out) * 1000))


def medir(arq):
    err = rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-map", "0:a:0", "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        sys.exit("ERRO: não consegui medir o áudio (o arquivo tem faixa de áudio?).\n" + err[-400:])
    j = json.loads(m.group(0))
    if j["input_thresh"] in ("-inf", "inf") or float(j["input_i"]) < -60:
        sys.exit("ERRO: áudio praticamente mudo; não há o que detectar.")
    return float(j["input_i"]), float(j["input_thresh"])


def detectar(arq, limiar, min_ms):
    err = rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-map", "0:a:0", "-af",
                 "silencedetect=noise=%sdB:d=%s" % (limiar, min_ms / 1000.0), "-f", "null", "-"])
    inicios = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    fins = re.findall(r"silence_end: ([\d.]+)", err)
    return inicios, [float(x) for x in fins]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("midia", help="vídeo ou áudio (use o original ou o proxy; o tempo é o mesmo)")
    ap.add_argument("--min-ms", type=int, default=150, help="silêncio mínimo a registrar (padrão 150; use >=400 como ponto de corte)")
    ap.add_argument("--margem-db", type=float, default=0.0, help="soma ao limiar medido (positivo = mais rigoroso com ruído de fundo)")
    ap.add_argument("--saida", help="JSON de saída (padrão: <pasta do projeto>/_organizacao/silencios/<nome>.json)")
    a = ap.parse_args()
    if not os.path.isfile(a.midia):
        sys.exit("ERRO: arquivo não existe: " + a.midia)
    total = duracao_ms(a.midia)
    input_i, thresh = medir(a.midia)
    limiar = round(thresh + a.margem_db, 1)
    inicios, fins = detectar(a.midia, limiar, a.min_ms)
    lista = []
    for i, ini in enumerate(inicios):
        fim = int(round(fins[i] * 1000)) if i < len(fins) else total  # silêncio que vai até o fim do arquivo
        ini_ms = max(0, int(round(ini * 1000)))
        lista.append({"inicio_ms": ini_ms, "fim_ms": min(fim, total), "duracao_ms": min(fim, total) - ini_ms})
    nome = os.path.splitext(os.path.basename(a.midia))[0]
    saida = a.saida
    if not saida:
        base = os.path.abspath(os.path.dirname(a.midia))
        raiz = os.path.dirname(os.path.dirname(base)) if os.path.basename(os.path.dirname(base)) == "brutos" else os.path.dirname(base)
        saida = os.path.join(raiz, "_organizacao", "silencios", nome + ".json")
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    doc = {"versao": 1, "fonte": os.path.basename(a.midia), "duracao_ms": total, "loudness_integrado_lufs": input_i,
           "limiar_db": limiar, "minimo_ms": a.min_ms, "silencios": lista}
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    longos = sum(1 for s in lista if s["duracao_ms"] >= 400)
    print("%s: limiar %s dB (loudness %.1f LUFS), %d silêncios (%d com >= 400 ms) -> %s" % (nome, limiar, input_i, len(lista), longos, saida))


if __name__ == "__main__":
    main()
