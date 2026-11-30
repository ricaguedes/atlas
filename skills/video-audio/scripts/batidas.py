#!/usr/bin/env python3
"""batidas.py: BPM, batidas e tempos fortes da trilha -> audio/batidas.json {bpm, batidas_ms, fortes_ms}.

Método: PCM mono 11 kHz via ffmpeg em duas faixas (graves < 200 Hz e o resto), energia a cada 5 ms, força de ataque
(subida da energia em dB), autocorrelação para o BPM (prior em 120, faixa 70-180), ajuste fino de BPM e fase por pente
sobre os ataques, batidas coladas ao ataque mais próximo (±35 ms) e fortes = 1º tempo de um compasso 4/4 (a fase
com mais energia de grave). Usa numpy se houver, senão Python puro (mesmo resultado, só mais lento).
Uso: batidas.py [--projeto DIR] [--trilha ARQ] [--saida audio/batidas.json] [--duracao-s S] [--bpm N]
                [--min-bpm 70] [--max-bpm 180] [--sem-numpy]
--duracao-s estende a grade além do fim da trilha (o mix repete a trilha em loop); --bpm fixa o andamento conhecido
(só a fase é medida). Frames por batida = fps*60/BPM. Requer ffmpeg e Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from array import array
from pathlib import Path
from typing import List, Optional, Tuple

SR = 11025
HOP = 55                       # 5 ms por quadro
MS = HOP * 1000.0 / SR         # ms por quadro
EXTS = (".wav", ".mp3", ".m4a", ".ogg", ".flac")
MAX_S = 240                    # analisa no máximo 4 min da trilha


def pcm(arq: Path, filtro: str) -> bytes:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-vn", "-ac", "1", "-ar", str(SR), "-t", str(MAX_S), "-af", filtro, "-f", "s16le", "pipe:1"], capture_output=True)
    if r.returncode != 0:
        sys.exit("ffmpeg falhou: " + r.stderr.decode(errors="replace")[-400:])
    return r.stdout


def energia(dados: bytes, usar_numpy: bool) -> List[float]:
    """RMS por quadro de 5 ms."""
    if usar_numpy:
        import numpy as np
        x = np.frombuffer(dados[: len(dados) // 2 * 2], dtype="<i2").astype("float64") / 32768.0
        n = len(x) // HOP
        return np.sqrt((x[: n * HOP].reshape(n, HOP) ** 2).mean(axis=1)).tolist()
    a = array("h")
    a.frombytes(dados[: len(dados) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    out = []
    for i in range(0, len(a) - HOP + 1, HOP):
        s = 0
        for v in a[i:i + HOP]:
            s += v * v
        out.append(math.sqrt(s / HOP) / 32768.0)
    return out


def ataques(env: List[float]) -> List[float]:
    """Subida da energia em dB entre quadros vizinhos (ignora variações perto do silêncio)."""
    pico = max(env) if env else 0.0
    if pico <= 0:
        return [0.0] * len(env)
    piso = pico * 0.01
    c = [20 * math.log10(max(e, piso) / pico) for e in env]
    return [max(0.0, c[i] - c[i - 1]) if i else 0.0 for i in range(len(c))]


def normalizar(o: List[float]) -> List[float]:
    m = sum(o) / max(1, len(o))
    return [v / m for v in o] if m > 0 else o


def autocorr(o: List[float], lags: range) -> dict:
    n = len(o)
    base = sum(v * v for v in o) or 1.0
    return {L: sum(o[i] * o[i + L] for i in range(n - L)) / base for L in lags}


def interp(o: List[float], x: float) -> float:
    i = int(math.floor(x))
    if i < 0 or i + 1 >= len(o):
        return 0.0
    f = x - i
    return o[i] * (1 - f) + o[i + 1] * f


def estimar_bpm(o: List[float], lo: float, hi: float) -> float:
    """Autocorrelação a 10 ms (soma de pares de quadros) + prior em 120 BPM."""
    o10 = [o[i] + o[i + 1] for i in range(0, len(o) - 1, 2)]
    q = MS * 2 / 1000.0                                  # s por quadro de 10 ms
    lmax = int(60.0 / lo / q) * 4 + 2
    ac = autocorr(o10, range(1, min(lmax, len(o10) - 1)))
    at = lambda x: ac.get(int(round(x)), 0.0)  # noqa: E731
    melhor, melhor_s = lo, -1.0
    b = lo
    while b <= hi:
        p = 60.0 / b / q
        s = at(p) + 0.7 * at(2 * p) + 0.5 * at(4 * p)
        s *= math.exp(-0.5 * (math.log2(b / 120.0) / 0.8) ** 2)
        if s > melhor_s:
            melhor, melhor_s = b, s
        b += 0.25
    return melhor


def ajustar(o: List[float], bpm: float, largura: float) -> Tuple[float, float, float]:
    """Pente sobre os ataques: devolve (período em quadros, fase em quadros, score) com BPM em bpm*(1±largura)."""
    suave = [0.25 * o[i - 1] + 0.5 * o[i] + 0.25 * o[i + 1] if 0 < i < len(o) - 1 else o[i] for i in range(len(o))]
    p0 = 60000.0 / bpm / MS
    melhor = (p0, 0.0, -1.0)
    passos = 40 if largura > 0 else 1
    for s in range(passos):
        p = p0 * (1 - largura + 2 * largura * s / max(1, passos - 1))
        for ph in range(int(p) + 1):
            x, tot, n = float(ph), 0.0, 0
            while x < len(o) - 1:
                tot += interp(suave, x)
                x += p
                n += 1
            sc = tot / max(1, n)
            if sc > melhor[2]:
                melhor = (p, float(ph), sc)
    return melhor


def refinar_fase(o: List[float], p: float, ph: float) -> float:
    """Fase com resolução menor que um quadro (parábola em volta do melhor)."""
    def sc(f: float) -> float:
        x, t, n = f, 0.0, 0
        while x < len(o) - 1:
            t += interp(o, x)
            x += p
            n += 1
        return t / max(1, n)
    return max((ph + d * 0.25 for d in range(-4, 5)), key=sc)


def montar(o: List[float], o_grave: List[float], p: float, ph: float, ate_ms: float) -> Tuple[List[int], List[int]]:
    bat: List[float] = []
    x = ph
    while x * MS <= ate_ms:
        t = x
        lo, hi = int(max(0, x - 7)), int(min(len(o) - 1, x + 7))          # cola no ataque mais próximo (±35 ms)
        if hi > lo:
            pk = max(range(lo, hi + 1), key=lambda i: o[i])
            if o[pk] > 2.0 and (not bat or pk * MS > bat[-1] + p * MS * 0.5):
                t = float(pk)
        bat.append(t * MS)
        x += p
    bat_ms = [int(round(t)) for t in bat]
    if len(bat_ms) < 4:
        return bat_ms, bat_ms[:1]
    fase = max(range(4), key=lambda m: sum(interp(o_grave, t / MS) * 2 + interp(o, t / MS) for t in bat[m::4]))
    return bat_ms, [int(round(t)) for t in bat[fase::4]]


def achar_trilha(base: Path, arg: Optional[str]) -> Path:
    if arg:
        p = Path(arg) if Path(arg).is_absolute() else base / arg
        if not p.exists():
            sys.exit("erro: trilha não encontrada: %s" % p)
        return p
    for e in EXTS:
        if (base / "audio" / ("trilha" + e)).exists():
            return base / "audio" / ("trilha" + e)
    sys.exit("erro: sem trilha (audio/trilha.*). Escolha a trilha antes; sem música não há batidas.")


def analisar(arq: Path, duracao_s: Optional[float], bpm_fixo: Optional[float], lo: float, hi: float, usar_numpy: bool) -> dict:
    graves = ataques(energia(pcm(arq, "lowpass=f=200"), usar_numpy))
    resto = ataques(energia(pcm(arq, "highpass=f=200"), usar_numpy))
    n = min(len(graves), len(resto))
    if n < 400:
        sys.exit("erro: trilha curta demais para medir batida (%d s)" % (n * MS / 1000))
    og, orr = normalizar(graves[:n]), normalizar(resto[:n])
    o = [a + 0.8 * b for a, b in zip(og, orr)]
    if sum(o) <= 0:
        sys.exit("erro: trilha sem ataques (silêncio ou drone); sem batida para marcar. Informe o BPM com --bpm.")
    bpm0 = bpm_fixo or estimar_bpm(o, lo, hi)
    p, ph, sc = ajustar(o, bpm0, 0.0 if bpm_fixo else 0.03)
    media = sum(o) / len(o)
    ph = refinar_fase(o, p, ph)
    dur_ms = (duracao_s * 1000.0) if duracao_s else n * MS
    bat, fortes = montar(o, og, p, ph, dur_ms)
    return {"bpm": round(60000.0 / (p * MS), 1), "batidas_ms": bat, "fortes_ms": fortes, "_confianca": sc / media if media else 0.0}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="BPM, batidas e fortes da trilha -> audio/batidas.json.")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--trilha", help="padrão: audio/trilha.(wav|mp3|m4a|ogg|flac)")
    ap.add_argument("--saida", default="audio/batidas.json")
    ap.add_argument("--duracao-s", type=float, help="estende a grade até este tempo (padrão: fim da análise)")
    ap.add_argument("--bpm", type=float, help="andamento conhecido: só mede a fase")
    ap.add_argument("--min-bpm", type=float, default=70.0)
    ap.add_argument("--max-bpm", type=float, default=180.0)
    ap.add_argument("--sem-numpy", action="store_true", help="força o caminho em Python puro")
    a = ap.parse_args(argv)
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg não encontrado (mac: brew install ffmpeg | Windows: winget install Gyan.FFmpeg)")
    usar_numpy = False
    if not a.sem_numpy:
        try:
            import numpy  # noqa: F401
            usar_numpy = True
        except ImportError:
            pass
    base = Path(a.projeto)
    arq = achar_trilha(base, a.trilha)
    r = analisar(arq, a.duracao_s, a.bpm, a.min_bpm, a.max_bpm, usar_numpy)
    conf = r.pop("_confianca")
    saida = base / a.saida
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(r, ensure_ascii=False) + "\n", encoding="utf-8")
    print("batidas: %s -> %.1f BPM, %d batidas, %d fortes (%s) -> %s" % (arq.name, r["bpm"], len(r["batidas_ms"]), len(r["fortes_ms"]), "numpy" if usar_numpy else "python puro", saida))
    if conf < 2.0 and not a.bpm:
        print("aviso: grade pouco nítida (confiança %.1f); confira o BPM de ouvido ou informe --bpm" % conf, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
