#!/usr/bin/env python3
"""alinhar_whisperx.py: refina o tempo de cada palavra de um Caption[] por alinhamento forçado (WhisperX, BSD-2; wav2vec2 pt-BR).
Não transcreve: o TEXTO é o do whisper.cpp (whisper.mjs); aqui só se reposicionam início e fim de cada palavra no sinal.

Uso: alinhar_whisperx.py <áudio ou vídeo> --palavras <captions.json> --saida <captions-alinhado.json> [--device auto|cpu|mps]
                         [--idioma pt] [--modelo-alinhamento <repo HF>]
Entrada/saída: Caption[] ({text, startMs, endMs, timestampMs, confidence}). Palavra que o alinhador não casa (número, símbolo)
fica com o tempo original. Saída 0 sempre que gravou; imprime o deslocamento médio e máximo das bordas (ms).
Instalação (1x, opcional): python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar whisperx (Windows: python). O modelo de
alinhamento (~1,2 GB) baixa no 1º uso. Requer ffmpeg."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _venv as E  # noqa: E402

GAP_S, MAX_PALAVRAS = 0.8, 28     # segmento = fala contínua (o alinhador funciona melhor em janelas curtas)


def segmentar(caps: list) -> list:
    segs, atual = [], []
    for c in caps:
        if atual and (c["startMs"] - atual[-1]["endMs"] > GAP_S * 1000 or len(atual) >= MAX_PALAVRAS):
            segs.append(atual)
            atual = []
        atual.append(c)
    return segs + ([atual] if atual else [])


def alinhar(audio_arq: str, caps: list, idioma: str, device: str, modelo: str | None) -> tuple:
    import torch
    import whisperx
    if device == "auto":
        device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    kw = {"model_name": modelo} if modelo else {}
    try:
        mod, meta = whisperx.load_align_model(language_code=idioma, device=device, **kw)
    except Exception:
        device = "cpu"
        mod, meta = whisperx.load_align_model(language_code=idioma, device=device, **kw)
    audio = whisperx.load_audio(audio_arq)
    grupos = segmentar(caps)
    segs = [{"text": " ".join(c["text"].strip() for c in g), "start": g[0]["startMs"] / 1000, "end": g[-1]["endMs"] / 1000} for g in grupos]
    res = whisperx.align(segs, mod, meta, audio, device, return_char_alignments=False)
    ws = [w for seg in res["segments"] for w in seg.get("words", [])]   # o alinhador pode partir um segmento em frases: achata
    if len(ws) != len(caps):
        E.sair(f"o alinhador devolveu {len(ws)} palavras para {len(caps)}: mantenha o tempo do whisper.cpp", 3)
    novos, n_casadas = [], 0
    for c, w in zip(caps, ws):
        if "start" in w and "end" in w:
            ini, fim = round(w["start"] * 1000), round(w["end"] * 1000)
            n_casadas += 1
            novos.append({**c, "startMs": ini, "endMs": max(fim, ini + 1), "timestampMs": round((ini + fim) / 2)})   # confidence: a do whisper.cpp
        else:
            novos.append(dict(c))
    return novos, n_casadas, device


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada")
    ap.add_argument("--palavras", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--device", default="auto", choices=("auto", "cpu", "mps", "cuda"))
    ap.add_argument("--idioma", default="pt")
    ap.add_argument("--modelo-alinhamento", default=None)
    a = ap.parse_args()
    if not Path(a.entrada).is_file() or not Path(a.palavras).is_file():
        E.sair("entrada ou --palavras não existe")
    E.entrar("whisperx")
    try:
        import whisperx  # noqa: F401
    except ImportError:
        E.sair(f"whisperx não instalado no ambiente: {E.PY_CMD} {E.DOCTOR} --instalar whisperx", 2)
    caps = json.loads(Path(a.palavras).read_text(encoding="utf-8"))
    t0 = time.time()
    novos, casadas, dev = alinhar(a.entrada, caps, a.idioma, a.device, a.modelo_alinhamento)
    desl = [abs(n["startMs"] - c["startMs"]) for n, c in zip(novos, caps)] + [abs(n["endMs"] - c["endMs"]) for n, c in zip(novos, caps)]
    Path(a.saida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.saida).write_text(json.dumps(novos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"ok: {casadas}/{len(caps)} palavras realinhadas em {time.time() - t0:.0f} s ({dev}); bordas moveram em média "
          f"{sum(desl) / max(1, len(desl)):.0f} ms (máx {max(desl, default=0)} ms) -> {a.saida}")


if __name__ == "__main__":
    main()
