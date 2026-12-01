#!/usr/bin/env python3
"""Gera audio/palavras.json (fonte das legendas) das transcrições das fontes + plano/edl.json. Não transcreve nada.

Uso: palavras_json.py <projeto> [--edl plano/edl.json] [--saida audio/palavras.json] [--confianca-min 0.5]
Para cada trecho do EDL pega as palavras da transcrição da sua fonte (`fontes[].transcricao`, Caption[]) cujo meio
cai dentro do trecho (palavra cortada pela borda sai) e leva para a timeline: t = palavra - início do trecho
+ posição do trecho. Início do trecho e posição usam a mesma conta de frames do assets/edl.ts, então os tempos
batem com audio/voz_editada.wav. Uma `fala` por trecho (id = id do trecho). Avisa as palavras de baixa confiança:
corrija em _organizacao/transcricoes/<fonte>.json (uma vez só) e rode de novo.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _cortes as C  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "video", "scripts"))
import tempo  # noqa: E402  linha do tempo única (video/scripts/tempo.py)


def meio_para_cima(x):
    return int(math.floor(x + 0.5))  # igual ao Math.round do JS


def timeline(edl):
    """(trecho, posição na timeline em ms, início da fonte em ms) de cada trecho, pela conta de frames do edl.ts."""
    fps = edl["fps"]
    return [(t, tf["inicio"] * 1000.0 / fps, tf["fonte_inicio"] * 1000.0 / fps) for t, tf in zip(edl["trechos"], tempo.trechos_em_frames(edl))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--edl", default=os.path.join("plano", "edl.json"))
    ap.add_argument("--saida", default=os.path.join("audio", "palavras.json"))
    ap.add_argument("--confianca-min", type=float, default=0.5, help="avisa palavras abaixo disto (padrão 0.5)")
    a = ap.parse_args()
    j = lambda p: os.path.join(a.projeto, p)  # noqa: E731
    edl = C.ler_json(j(a.edl))
    caps, falas, baixas, sem = {}, [], [], set()
    for t, pos, ini_fonte in timeline(edl):
        tr = edl["fontes"][t["fonte"]].get("transcricao")
        if not tr or not os.path.isfile(j(tr)):
            sem.add(t["fonte"])
            continue
        if tr not in caps:
            caps[tr] = [c for c in C.ler_captions(j(tr)) if c["text"].strip()]
        pal = []
        for c in caps[tr]:
            if not t["inicio_ms"] <= (c["startMs"] + c["endMs"]) / 2.0 < t["fim_ms"]:
                continue
            ini = pos + max(c["startMs"], ini_fonte) - ini_fonte           # palavra que cruza a borda é aparada nela
            pal.append({"texto": c["text"].strip(), "inicio_ms": int(round(ini)),
                        "fim_ms": int(round(max(ini, pos + min(c["endMs"], t["fim_ms"]) - ini_fonte)))})
            if (c.get("confidence") if c.get("confidence") is not None else 1) < a.confianca_min:
                baixas.append("%s (%s, %.1f s)" % (c["text"].strip(), t["id"], c["startMs"] / 1000.0))
        if pal:
            falas.append({"id": t["id"], "inicio_ms": pal[0]["inicio_ms"], "fim_ms": pal[-1]["fim_ms"], "palavras": pal})
    if sem:
        print("aviso: sem transcrição (rode transcrever.py): " + ", ".join(sorted(sem)))
    if not falas:
        sys.exit("ERRO: nenhuma palavra nos trechos do EDL (as fontes têm fala e foram transcritas?).")
    C.gravar_json(j(a.saida), {"fonte": "audio/voz_editada.wav", "fps": edl["fps"], "falas": falas})
    print("%d palavras em %d falas -> %s" % (sum(len(f["palavras"]) for f in falas), len(falas), a.saida))
    if baixas:
        print("baixa confiança (corrija na transcrição da fonte): " + ", ".join(baixas[:20]))


if __name__ == "__main__":
    main()
