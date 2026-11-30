"""Funções comuns de corte (usadas por propor_cortes.py e montar_edl.py). Tempos sempre em ms, relativos à fonte.

Regras duras: nunca cortar dentro de palavra; folga de 30 a 200 ms nas bordas; preferir ponto de corte em
silêncio >= 400 ms (150 a 400: checar visual; < 150: inseguro).
"""
import glob
import json
import os
import re
import subprocess
import unicodedata

FOLGA_MIN, FOLGA_MAX = 30, 200
SIL_OK, SIL_CHECAR = 400, 150


def ler_json(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def gravar_json(caminho, obj):
    os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def ler_captions(caminho):
    """Transcrição única do pacote (video-audio/scripts/whisper.mjs): lista de Caption do @remotion/captions."""
    dados = ler_json(caminho)
    if not isinstance(dados, list):
        raise SystemExit("ERRO: %s não é Caption[] (lista). Gere com whisper.mjs transcrever." % caminho)
    return dados


def palavras(captions):
    """Lista de palavras {t, ini, fim, conf} a partir de Caption[] (texto com espaço antes)."""
    return [{"t": c["text"].strip(), "ini": c["startMs"], "fim": c["endMs"], "conf": c.get("confidence")}
            for c in captions if c["text"].strip()]


def duracao_midia_ms(arquivo):
    """Duração (ms) de um vídeo/áudio via ffprobe; None se não der para medir."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arquivo],
                           capture_output=True, text=True)
        return int(round(float(r.stdout.strip()) * 1000))
    except (OSError, ValueError):
        return None


def achar_fonte(raiz, nome):
    """Arquivo de brutos/ com este nome (sem extensão), ou None."""
    for sub in ("video", "audio"):
        for f in sorted(glob.glob(os.path.join(raiz, "brutos", sub, glob.escape(nome) + ".*"))):
            return f
    return None


def silencios(doc):
    return [(s["inicio_ms"], s["fim_ms"]) for s in doc["silencios"]]


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def checar_folga(folga):
    if not FOLGA_MIN <= folga <= FOLGA_MAX:
        raise SystemExit("ERRO: folga deve ficar entre %d e %d ms (recebi %d)." % (FOLGA_MIN, FOLGA_MAX, folga))


def silencio_em(t, sils):
    for s0, s1 in sils:
        if s0 - 15 <= t <= s1 + 15:
            return (s0, s1)
    return None


def classe_emenda(t, sils):
    """ok | checar | inseguro, conforme o silêncio que contém o ponto de corte."""
    s = silencio_em(t, sils)
    if not s:
        return "inseguro"
    d = s[1] - s[0]
    return "ok" if d >= SIL_OK else ("checar" if d >= SIL_CHECAR else "inseguro")


def pior(a, b):
    ordem = ["ok", "checar", "inseguro"]
    return ordem[max(ordem.index(a), ordem.index(b))]


def _fora_de_palavra(t, pals, para):
    """Se t cai dentro de uma palavra, empurra para a borda dela (para='depois' ou 'antes')."""
    for w in pals:
        if w["ini"] < t < w["fim"]:
            return w["fim"] if para == "depois" else w["ini"]
    return t


def _com_folga(t, pals, dur, folga):
    prev = max([w["fim"] for w in pals if w["fim"] <= t] or [0])
    prox = min([w["ini"] for w in pals if w["ini"] >= t] or [dur])
    if prox - prev >= 2 * folga:
        return min(max(t, prev + folga), prox - folga)
    return (prev + prox) // 2


def _ponto(t, para, pals, sils, dur, folga):
    s = silencio_em(t, sils)
    if s:  # silêncio medido no áudio manda; a palavra do ASR pode incluir cauda de silêncio
        lo, hi = s[0] + folga, s[1] - folga
        return int(min(max(t, lo), hi)) if hi > lo else int((s[0] + s[1]) // 2)
    t = _fora_de_palavra(t, pals, para)
    return int(_com_folga(t, pals, dur, folga))


def ajustar_corte(a, b, pals, sils, dur, folga):
    """Corrige [a, b] para não cortar palavra e respeitar a folga. Devolve (a, b) ou None se sobrar < 60 ms."""
    if a > 0:
        a = _ponto(a, "depois", pals, sils, dur, folga)
    if b < dur:
        b = _ponto(b, "antes", pals, sils, dur, folga)
    return (a, b) if b - a >= 60 else None


def segundos(ms):
    return ("%.1f" % (ms / 1000.0)).replace(".", ",")


def frases(pals, sils, quebra_ms=500):
    """Agrupa palavras em frases: quebra em ponto final/interrogação/exclamação ou silêncio >= quebra_ms."""
    out, cur = [], []
    for i, w in enumerate(pals):
        cur.append(w)
        fim_frase = w["t"][-1:] in ".?!…"
        sil = any(s0 >= w["fim"] - 80 and s0 <= w["fim"] + 120 and s1 - s0 >= quebra_ms for s0, s1 in sils)
        if fim_frase or sil or i == len(pals) - 1:
            out.append({"inicio_ms": cur[0]["ini"], "fim_ms": cur[-1]["fim"], "texto": " ".join(x["t"] for x in cur),
                        "palavras": cur})
            cur = []
    return out
