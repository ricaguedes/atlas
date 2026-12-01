"""_sfx.py: efeitos sonoros canônicos (síntese por ffmpeg, sem rede nem licença) e posição de cada um no mix.

Usado por mixar.py. Os 8 nomes canônicos são gerados em <projeto>/audio/.cache/sfx/ quando não há arquivo com o
mesmo nome em audio/sfx/ (um arquivo do usuário vence a síntese). Nome fora da lista = erro.
Cada nome sintético tem VARIACOES tomadas (tom e duração levemente diferentes) que mixar.py reveza; o ataque
(1ª amostra a -30 dB do pico) é medido em todo arquivo, para o transiente cair no instante do evento.
"""
from __future__ import annotations

import array
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

EXTS = (".wav", ".mp3", ".ogg", ".m4a", ".flac")
CANONICOS = ("whoosh", "whip", "hit", "riser", "pop", "ding", "click", "sub-drop")
# nível relativo a --sfx-db (impactos pesam mais, cliques menos)
NIVEL_REL: Dict[str, float] = {"whoosh": 0, "whip": 0, "hit": 3, "riser": -2, "pop": -2, "ding": -2, "click": -4, "sub-drop": 3}
# Alinhamento pelo papel: o instante do evento (início do plano, `@s` ou `@fim`) é onde cai o PICO de energia do whoosh/whip,
# o FIM do riser e o ATAQUE (1ª amostra audível) dos demais (impacto, pop, clique, ding).
ALINHA = {"whoosh": "pico", "whip": "pico", "riser": "fim"}
PICO_SINTETICO = {"whoosh": 0.5, "whip": 0.371}   # pico dos sintéticos, em fração da duração (pela receita: sino e t^0,7)
# Regra única de densidade: conta MOMENTOS (sfx a até JANELA_MOMENTO_FRAMES quadros entre si = camadas do mesmo evento)
LIMITE_CORPO_S = 2.5                  # corpo: no máximo 1 momento a cada 2,5 s
LIMITE_GANCHO_S = 1.2                 # gancho (até mapa.gancho_fim_ms): no máximo 1 a cada 1,2 s
GANCHO_PADRAO_MS = 4000               # sem plano/mapa.json
JANELA_MOMENTO_FRAMES = 4
MAX_CAMADAS = 3
REPETE_S = 20.0                       # o mesmo arquivo não volta antes disso
IMPACTOS = ("hit", "sub-drop")        # a trilha recua antes deles
VERSAO = "v2"                         # mudou a receita: troque aqui para refazer o cache
# (tom, duração) de cada tomada em relação à receita base: tom ±8%, duração ±10%
TOMADAS = ((1.0, 1.0), (0.92, 1.10), (1.08, 0.90))
VARIACOES = len(TOMADAS)
ATAQUE_DB = -30.0                     # o ataque é a 1ª amostra acima deste nível relativo ao pico
PICO_DB = -3.0                        # pico de todo sfx sintético (como os arquivos de bibliotecas)


def ffmpeg(args: List[str]) -> str:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y"] + args, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg falhou: " + r.stderr[-600:])
    return r.stderr


def duracao(arq: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(arq)], capture_output=True, text=True)
    return float(r.stdout.strip())


def varredura(f0: float, f1: float, dur: float, forma: str, passos: int = 28) -> str:
    """Comandos do asendcmd que movem o corte do lowpass@lp: sino (f0 -> f1 -> f0) ou subida exponencial (f0 -> f1)."""
    cmds = []
    for k in range(passos + 1):
        u = k / passos
        f = f0 + (f1 - f0) * (math.sin(math.pi * u) ** 2 if forma == "sino" else u ** 2.2)
        cmds.append("%.4f lowpass@lp frequency %.0f" % (u * dur, f))
    return ";".join(cmds)


def _ruido(dur: float, f0: float, f1: float, forma: str, env: str, hp: int, seed: int, extra: str = "") -> List[str]:
    return ["-f", "lavfi", "-i", "anoisesrc=d=%.3f:c=pink:r=48000:a=0.9:seed=%d" % (dur, seed), "-af",
            "asendcmd=c='%s',lowpass@lp=f=%.0f:p=2,highpass=f=%d,asetnsamples=n=64:p=0,volume='%s':eval=frame%s" % (varredura(f0, f1, dur, forma), f0, hp, env, extra)]


def _expr(expr: str, dur: float, pos: str = "") -> List[str]:
    return ["-f", "lavfi", "-i", "aevalsrc='%s':d=%.3f:s=48000" % (expr, dur)] + (["-af", pos] if pos else [])


def receita(nome: str, seed: int = 0) -> Tuple[float, List[str]]:
    """(duração s, argumentos de entrada/filtro do ffmpeg) de cada som canônico. `seed` (a tomada) fixa o ruído."""
    if nome == "whoosh":      # ruído rosa com corte em sino e volume em sino: pico no centro, 14 quadros a 30 fps
        d = 0.46
        return d, _ruido(d, 320, 5200, "sino", "pow(sin(PI*t/%.2f),2)" % d, 160, seed)
    if nome == "whip":        # mais curto e agudo, ataque rápido
        d = 0.28
        return d, _ruido(d, 900, 9000, "sino", "pow(sin(PI*pow(t/%.2f,0.7)),2)" % d, 500, seed)
    if nome == "riser":       # ruído que abre o filtro e sobe de volume + glissando; termina no pico
        d = 2.0
        return d, _ruido(d, 300, 7500, "subida", "pow(t/%.1f,2.2)" % d, 200, seed, ",afade=t=out:st=%.3f:d=0.03" % (d - 0.03))
    if nome == "hit":         # seno que cai de ~140 para 42 Hz + estalo de ruído
        return 1.1, _expr("0.9*sin(2*PI*(42*t+(95/14)*(1-exp(-14*t))))*exp(-2.6*t)*(1-exp(-t*900))+0.45*(random(%d)*2-1)*exp(-t*70)" % seed, 1.1, "lowpass=f=6000")
    if nome == "sub-drop":    # seno de 96 para 26 Hz, cauda longa
        return 1.8, _expr("0.95*sin(2*PI*(26*t+(70/2.2)*(1-exp(-2.2*t))))*exp(-t*1.5)*(1-exp(-t*250))", 1.8)
    if nome == "pop":         # bolha: seno curto com queda de tom
        return 0.18, _expr("0.9*sin(2*PI*(320*t+(520/38)*(1-exp(-38*t))))*exp(-t*26)*(1-exp(-t*1200))", 0.18)
    if nome == "ding":        # sino: parciais inarmônicos com quedas diferentes
        return 1.3, _expr("(0.55*sin(2*PI*1319*t)*exp(-t*4.2)+0.28*sin(2*PI*3640*t)*exp(-t*7.5)+0.14*sin(2*PI*7000*t)*exp(-t*13))*(1-exp(-t*2000))", 1.3)
    if nome == "click":       # estalo seco: ruído de 1 ms + seno agudo
        return 0.08, _expr("0.9*(random(%d)*2-1)*exp(-t*1100)+0.45*sin(2*PI*2600*t)*exp(-t*220)" % seed, 0.08, "highpass=f=1200")
    raise KeyError(nome)


def gerar(nome: str, destino: Path, tomada: int = 0) -> Path:
    """Sintetiza o som (tomada 0 = receita base), normaliza o pico para PICO_DB e grava em destino (wav mono 48 kHz)."""
    dur, args = receita(nome, tomada)
    tom, d = TOMADAS[tomada]
    destino.parent.mkdir(parents=True, exist_ok=True)
    bruto = destino.with_suffix(".bruto.wav")
    ffmpeg(args + ["-t", "%.3f" % dur, "-c:a", "pcm_f32le", str(bruto)])
    if tomada:   # asetrate muda tom e duração juntos; atempo leva a duração a dur x d sem mexer no tom
        var = destino.with_suffix(".var.wav")
        ffmpeg(["-i", str(bruto), "-af", "asetrate=%d,aresample=48000,atempo=%.4f" % (round(48000 * tom), 1 / (tom * d)), "-c:a", "pcm_f32le", str(var)])
        var.replace(bruto)
    err = ffmpeg(["-i", str(bruto), "-af", "volumedetect", "-f", "null", "-"])
    pico = float(re.search(r"max_volume: (-?[\d.]+) dB", err).group(1))
    ffmpeg(["-i", str(bruto), "-af", "volume=%.2fdB" % (PICO_DB - pico), "-ar", "48000", "-c:a", "pcm_s16le", str(destino)])
    bruto.unlink()
    return destino


def ataque(arq: Path) -> float:
    """Segundos até a 1ª amostra acima de ATAQUE_DB do pico (olha os 5 primeiros segundos)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-t", "5", "-ac", "1", "-ar", "48000", "-f", "f32le", "pipe:1"], capture_output=True).stdout
    a = array.array("f")
    a.frombytes(raw[: len(raw) // 4 * 4])
    if not a:
        return 0.0
    lim = max(abs(v) for v in a) * 10 ** (ATAQUE_DB / 20.0)
    return next(i for i, v in enumerate(a) if abs(v) >= lim) / 48000.0


def pcm_mono(arq: Path, sr: int = 48000, seg: float = 10.0) -> array.array:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-t", "%.2f" % seg, "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"], capture_output=True).stdout
    a = array.array("f")
    a.frombytes(raw[: len(raw) // 4 * 4])
    return a


def pico(arq: Path) -> float:
    """Segundos até o PICO de energia (centro da região a 1,5 dB do máximo do RMS em quadros de 10 ms, suavizado): serve ao whoosh,
    que não tem ataque. Olha os 10 primeiros segundos."""
    a = pcm_mono(arq)
    n = 480
    env = [math.sqrt(sum(v * v for v in a[i:i + n]) / n) for i in range(0, len(a) - n + 1, n)]
    if not env:
        return 0.0
    env = [sum(env[max(0, k - 1):k + 2]) / len(env[max(0, k - 1):k + 2]) for k in range(len(env))]
    m = max(range(len(env)), key=lambda k: env[k])
    lim = env[m] * 10 ** (-1.5 / 20)
    i = j = m
    while i > 0 and env[i - 1] >= lim:
        i -= 1
    while j < len(env) - 1 and env[j + 1] >= lim:
        j += 1
    return (i + j + 1) / 2 * n / 48000.0


_DESLOC: Dict[Tuple[str, str], float] = {}


def deslocamento(nome: str, arq: Path, externo: bool) -> float:
    """Quanto o som precisa começar ANTES do evento (s), pelo papel: pico (whoosh/whip), duração (riser, termina no evento), ataque (os demais)."""
    chave = (str(arq), nome)
    if chave not in _DESLOC:
        papel = ALINHA.get(nome, "ataque")
        if papel == "fim":
            v = duracao(arq)
        elif papel == "pico":
            v = pico(arq) if externo or nome not in PICO_SINTETICO else PICO_SINTETICO[nome] * duracao(arq)
        else:
            v = ataque(arq)
        _DESLOC[chave] = v
    return _DESLOC[chave]


def momentos(ancoras: List[float], fps: float) -> List[List[float]]:
    """Agrupa instantes (s) que ficam a até JANELA_MOMENTO_FRAMES quadros do 1º do grupo: cada grupo é 1 momento (camadas do mesmo evento)."""
    grupos: List[List[float]] = []
    for t in sorted(ancoras):
        if grupos and t - grupos[-1][0] <= JANELA_MOMENTO_FRAMES / fps + 1e-9:
            grupos[-1].append(t)
        else:
            grupos.append([t])
    return grupos


def obter(nome: str, sfx_dir: Path, cache_dir: Path, tomada: int = 0) -> Tuple[Path, bool]:
    """(arquivo, externo). Arquivo do usuário em sfx_dir vence (sem variação); senão a tomada sintética (gerada uma vez no cache)."""
    if nome not in CANONICOS:
        sys.exit("erro: sfx '%s' desconhecido. Nomes válidos: %s" % (nome, " ".join(CANONICOS)))
    for e in EXTS:
        if (sfx_dir / (nome + e)).exists():
            return sfx_dir / (nome + e), True
    alvo = cache_dir / ("%s.%s.%d.wav" % (nome, VERSAO, tomada % VARIACOES))
    if not alvo.exists():
        gerar(nome, alvo, tomada % VARIACOES)
    return alvo, False
