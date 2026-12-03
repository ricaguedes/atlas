#!/usr/bin/env python3
"""compor_voz.py: narração TTS + trechos gravados de pessoas -> UMA faixa de voz, com palavras.json e tempos por parte.

Uso: compor_voz.py [--projeto DIR] [--sequencia plano/sequencia.json] [--lufs -16]
                   [--folga-ms 30] [--fade-ms 20] [--limiar-db -45] [--cauda-ms 100] [--pausa-min-ms 120]
                   [--recuo-max-ms 400] [--ext-max-ms 1000] [--inicio-ms 0] [--final-ms 800] [--fps N] [--so-avisar]

Sequência (JSON, partes em ordem; ex.: narração, depoimento A, narração, depoimento B):
  {"partes": [
    {"fala": "f01"},
    {"trecho": "material/a.mp4", "de_ms": 12000, "ate_ms": 19800, "texto": "Chegou no prazo e gostei muito."},
    {"fala": "f02", "texto": "Legenda corrigida (opcional)", "folga_ms": 300}
  ]}
  fala     id de uma fala já narrada por narrar.mjs (áudio e tempos de audio/narracao.wav + audio/palavras.json).
  trecho   vídeo ou áudio gravado (caminho a partir do projeto); de_ms/ate_ms = onde a fala da pessoa começa e termina
           NO ARQUIVO. Legenda: "texto" (tempos proporcionais ao som) e/ou "palavras" ([{texto,inicio_ms,fim_ms}] ou Caption
           do whisper.mjs). Tempos de "palavras" são do arquivo; se vêm de transcrever.py --trecho (.trecho-*.json, contados
           desde o início do trecho), marque "palavras_relativas": true (valem desde de_ms). "id" opcional (t01, t02...).
  campos opcionais de qualquer parte: "folga_ms" (silêncio depois dela, padrão --folga-ms), "limiar_db" (padrão --limiar-db;
  suba para gravação com ruído de fundo). Pausa entre falas de narração: 450 ms de narrar.mjs não é mantida; use "folga_ms".

Bordas pelo SOM, nunca só pelo tempo alinhado (o whisper termina cedo): o fim é o último ponto acima de --limiar-db
(janelas de 10 ms), parando na 1ª pausa de --pausa-min-ms depois do fim alinhado, mais --cauda-ms; nunca antes do tempo
alinhado. O início recua enquanto houver som acima de --limiar-db - 10 dB (consoante suave) e deixa 80 ms de margem.
Fade de --fade-ms (10 a 30) nas emendas.
Nível: cada parte vai para --lufs e um limitador (alimiter, teto -1 dBFS) segura estalo e pico isolado sem baixar o resto.
Prova embutida: mede a energia nos 60 ms do começo e nos 60 ms antes do fim de cada parte; começou ou terminou alto
(consoante ou palavra cortada, ou som que não parou em --ext-max-ms) = saída 3 (--so-avisar: só avisa).

Saídas: audio/narracao.wav (a voz única que o mixar.py usa), audio/palavras.json (combinado, "composta": true),
plano/sequencia_tempos.json (inicio_ms/fim_ms de cada parte na faixa nova, ganho, ini_db/fim_db; trecho traz
corte_de_ms/corte_ate_ms do arquivo para o vídeo entrar no mesmo instante). A narração original (audio/narracao.wav
e palavras.json sem a marca "composta") é copiada para audio/tts/ antes de qualquer sobrescrita, mesmo em sequência só
de trechos; rodar de novo parte dessa cópia, e se o narrar.mjs refizer a narração a cópia é atualizada. O fim real da
última palavra de cada parte substitui o tempo alinhado.
Saída 0 = ok, 1 = entrada inválida, 3 = prova reprovou. Requer ffmpeg e Python 3.9+ (só stdlib).
"""
from __future__ import annotations

import argparse
import array
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Optional

SR = 48000
J = SR // 100                  # janela de 10 ms
PROVA_MS = 60                  # janela da prova de fim
PROVA_FOLGA_DB = 3.0           # tolerância sobre o limiar (fade e média de 60 ms)
PICO_MAX_DB = -1.0
INI_DELTA_DB = 10.0            # o início recua até som 10 dB abaixo do limiar (consoante suave, respiração)
MARGEM_INI_MS = 80             # silêncio antes do 1º som do início
GANHO_ALTO_DB = 24.0           # acima disto a gravação é baixa ou ruidosa demais: avisa
SAIDA = "audio/narracao.wav"   # a voz do vídeo no contrato (o mixar.py a usa)


def erro(msg: str) -> None:
    sys.exit("erro: " + msg)


def decodificar(arq: Path, ini_ms: float = 0.0, dur_ms: Optional[float] = None) -> array.array:
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if ini_ms > 0:
        cmd += ["-ss", "%.3f" % (ini_ms / 1000)]
    if dur_ms is not None:
        cmd += ["-t", "%.3f" % (dur_ms / 1000)]
    cmd += ["-i", str(arq), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        erro("ffmpeg não leu %s: %s" % (arq, r.stderr.decode(errors="replace")[-300:]))
    a = array.array("f")
    a.frombytes(r.stdout[: len(r.stdout) // 4 * 4])
    return a


def rms_db(a: array.array, i0: int, i1: int) -> float:
    i0, i1 = max(0, i0), min(len(a), i1)
    if i1 <= i0:
        return -120.0
    s = sum(v * v for v in a[i0:i1]) / (i1 - i0)
    return 10 * math.log10(s + 1e-12)


def lufs(a: array.array) -> Optional[float]:
    """LUFS integrado (ebur128 via ffmpeg). Trecho curto demais para o gate: nível RMS - 0,7 como aproximação."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0",
                        "-af", "ebur128", "-f", "null", "-"], input=a.tobytes(), capture_output=True)
    txt = r.stderr.decode(errors="replace")
    m = re.search(r"I:\s+(-?[\d.]+) LUFS", txt[txt.rfind("Summary:"):])
    v = float(m.group(1)) if m else -70.0
    if v > -69:
        return v
    d = rms_db(a, 0, len(a))
    return d - 0.7 if d > -69 else None


class Nivel:
    """dBFS (RMS) por janela de 10 ms, calculado sob demanda."""

    def __init__(self, a: array.array):
        self.a, self.c = a, {}

    def __call__(self, k: int) -> float:
        if k not in self.c:
            self.c[k] = rms_db(self.a, k * J, (k + 1) * J) if k >= 0 else -120.0
        return self.c[k]


def achar_bordas(a: array.array, ini_al: int, fim_al: int, lim_ini: int, lim_fim: int, o: argparse.Namespace, limiar: float) -> dict:
    """Índices (amostras) de início e fim da parte, a partir do tempo alinhado (ini_al, fim_al), dentro de [lim_ini, lim_fim]."""
    nv = Nivel(a)
    pausa = max(1, o.pausa_min_ms // 10)
    cauda, lead = o.cauda_ms * SR // 1000, MARGEM_INI_MS * SR // 1000
    lim_som_ini = limiar - INI_DELTA_DB
    # fim: do último som até a 1ª pausa depois do fim alinhado
    k_fim, k_lim = fim_al // J, min(lim_fim, fim_al + o.ext_max_ms * SR // 1000) // J
    k, ultimo, quieto, parou = max(0, (fim_al - cauda) // J), None, 0, False
    while k < k_lim:
        if nv(k) > limiar:
            ultimo, quieto = (k + 1) * J, 0
        elif k >= k_fim:
            quieto += 1
            if quieto >= pausa:
                parou = True
                break
        k += 1
    cortado = not parou and k >= k_lim and k > 0 and nv(k - 1) > limiar
    fim = max(fim_al, (ultimo + cauda) if ultimo else 0)
    fim = min(fim, lim_fim, len(a))
    # início: recua enquanto houver som (pausas menores que --pausa-min-ms contam como a mesma fala)
    k_ini, k_min = ini_al // J, max(lim_ini, ini_al - o.recuo_max_ms * SR // 1000) // J
    k, primeiro, quieto, parou_i = k_ini, None, 0, False
    while k >= k_min:
        if nv(k) > lim_som_ini:
            primeiro, quieto = k * J, 0
        elif k < k_ini:
            quieto += 1
            if quieto >= pausa:
                parou_i = True
                break
        k -= 1
    cortado_ini = not parou_i and k < k_min and primeiro is not None and primeiro <= k_min * J
    ini = max(lim_ini, (min(ini_al, primeiro) if primeiro is not None else ini_al) - lead)
    return {"ini": ini, "fim": fim, "cortado_fim": cortado, "cortado_ini": cortado_ini}


def proporcional(texto: str, ini_ms: float, fim_ms: float) -> List[dict]:
    ws = texto.split()
    peso = [len(w) + 1 for w in ws]
    t, passo = ini_ms, (fim_ms - ini_ms) / (sum(peso) or 1)
    out = []
    for w, p in zip(ws, peso):
        out.append({"texto": w, "inicio_ms": t, "fim_ms": t + p * passo})
        t += p * passo
    return out


def reatribuir(palavras: List[dict], texto: str) -> List[dict]:
    """Troca o texto da legenda; mesma contagem de palavras mantém os tempos, senão redistribui no mesmo intervalo."""
    novas = texto.split()
    if not palavras:
        return []
    if len(novas) == len(palavras):
        return [dict(p, texto=n) for p, n in zip(palavras, novas)]
    return proporcional(texto, palavras[0]["inicio_ms"], palavras[-1]["fim_ms"])


def normalizar_palavra(p: dict) -> dict:
    if "text" in p:   # Caption do whisper.mjs
        return {"texto": p["text"].strip(), "inicio_ms": p["startMs"], "fim_ms": p["endMs"]}
    return {"texto": p["texto"], "inicio_ms": p["inicio_ms"], "fim_ms": p["fim_ms"]}


def limitar(seg: array.array) -> tuple:
    """Limitador de pico (alimiter, teto PICO_MAX_DB): só atua se a parte passa do teto. Devolve (parte, atuou)."""
    teto = 10 ** (PICO_MAX_DB / 20)
    if max((abs(v) for v in seg), default=0.0) <= teto:
        return seg, False
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-af",
                        "alimiter=limit=%.4f:attack=5:release=80:level=0" % teto, "-f", "f32le", "pipe:1"], input=seg.tobytes(), capture_output=True)
    if r.returncode != 0:
        erro("ffmpeg alimiter falhou: " + r.stderr.decode(errors="replace")[-300:])
    out = array.array("f")
    out.frombytes(r.stdout[: len(r.stdout) // 4 * 4])
    out = out[:len(seg)] if len(out) >= len(seg) else out + array.array("f", [0.0] * (len(seg) - len(out)))
    return array.array("f", (max(-teto, min(teto, v)) for v in out)), True   # rede de segurança contra pico residual


def fade(seg: array.array, n: int) -> None:
    n = min(n, len(seg) // 2)
    for i in range(n):
        g = i / n
        seg[i] *= g
        seg[len(seg) - 1 - i] *= g


def sons_extremos(seg: array.array, limiar: float) -> tuple:
    nv = Nivel(seg)
    ks = [k for k in range(len(seg) // J) if nv(k) > limiar]
    return (ks[0] * J, (ks[-1] + 1) * J) if ks else (0, len(seg))


def carregar_sequencia(arq: Path, base: Path) -> List[dict]:
    if not arq.exists():
        erro("falta %s (formato: compor_voz.py --help)" % arq)
    try:
        partes = json.loads(arq.read_text("utf8"))["partes"]
    except (ValueError, KeyError, TypeError):
        erro("%s inválido: esperado {\"partes\": [...]}" % arq)
    if not isinstance(partes, list) or not partes:
        erro("sequência sem partes")
    ids = set()
    for i, p in enumerate(partes):
        tipo = [k for k in ("fala", "trecho") if k in p]
        if len(tipo) != 1:
            erro("parte %d: use exatamente um de \"fala\" ou \"trecho\"" % (i + 1))
        if "trecho" in p:
            f = base / p["trecho"]
            if not f.exists():
                erro("parte %d: arquivo não existe: %s" % (i + 1, f))
            if not (isinstance(p.get("de_ms"), (int, float)) and isinstance(p.get("ate_ms"), (int, float)) and p["ate_ms"] > p["de_ms"] >= 0):
                erro("parte %d: trecho precisa de de_ms < ate_ms (ms no arquivo)" % (i + 1))
            if "texto" not in p and "palavras" not in p:
                print("aviso: parte %d (trecho) sem texto nem palavras: sem legenda nesse trecho" % (i + 1), file=sys.stderr)
        n = p.get("id") or (p["fala"] if "fala" in p else "t%02d" % (1 + sum(1 for q in partes[:i] if "trecho" in q)))
        p["_id"] = n
        if n in ids:
            erro("id repetido na sequência: %s" % n)
        ids.add(n)
    return partes


def guardar_original(base: Path) -> None:
    """Copia a narração do narrar.mjs (sem a marca "composta") para audio/tts/ antes de qualquer sobrescrita."""
    wav, pj = base / SAIDA, base / "audio" / "palavras.json"
    if pj.exists():
        try:
            if json.loads(pj.read_text("utf8")).get("composta"):
                return
        except ValueError:
            pass
    for src in (wav, pj):
        if src.exists():
            (base / "audio" / "tts").mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, base / "audio" / "tts" / src.name)


def carregar_tts(base: Path) -> tuple:
    tts = base / "audio" / "tts"
    if not (tts / "narracao.wav").exists() or not (tts / "palavras.json").exists():
        erro("falta a narração original (audio/narracao.wav e audio/palavras.json do narrar.mjs, ou a cópia em %s)" % tts)
    return tts / "narracao.wav", json.loads((tts / "palavras.json").read_text("utf8"))


def segmento_fala(p: dict, tts_sig: array.array, tts_js: dict, o: argparse.Namespace) -> dict:
    falas = tts_js["falas"]
    idx = next((i for i, f in enumerate(falas) if f["id"] == p["fala"]), None)
    if idx is None:
        erro("fala %s não está em palavras.json da narração" % p["fala"])
    f = falas[idx]
    if not f["palavras"]:
        erro("fala %s sem palavras alinhadas" % p["fala"])
    ms = lambda v: int(v * SR / 1000)  # noqa: E731
    lim_ini = ms(falas[idx - 1]["fim_ms"]) if idx else 0
    lim_fim = ms(falas[idx + 1]["inicio_ms"]) if idx + 1 < len(falas) else len(tts_sig)
    limiar = p.get("limiar_db", o.limiar_db)
    b = achar_bordas(tts_sig, ms(f["palavras"][0]["inicio_ms"]), ms(f["palavras"][-1]["fim_ms"]), lim_ini, lim_fim, o, limiar)
    return {"sig": tts_sig[b["ini"]:b["fim"]], "fonte_ini_ms": b["ini"] * 1000 / SR, "palavras": [normalizar_palavra(w) for w in f["palavras"]],
            "limiar": limiar, **b}


def segmento_trecho(p: dict, base: Path, o: argparse.Namespace) -> dict:
    reg0 = max(0, p["de_ms"] - o.recuo_max_ms)
    sig = decodificar(base / p["trecho"], reg0, p["ate_ms"] + o.ext_max_ms - reg0)
    if not len(sig):
        erro("trecho %s: sem áudio entre %s e %s ms" % (p["trecho"], p["de_ms"], p["ate_ms"]))
    ms = lambda v: int((v - reg0) * SR / 1000)  # noqa: E731
    limiar = p.get("limiar_db", o.limiar_db)
    b = achar_bordas(sig, ms(p["de_ms"]), min(ms(p["ate_ms"]), len(sig)), 0, len(sig), o, limiar)
    pal = [normalizar_palavra(w) for w in p.get("palavras", [])]
    if p.get("palavras_relativas"):   # tempos contados desde de_ms (ex.: transcrever.py --trecho, .trecho-*.json)
        pal = [dict(w, inicio_ms=w["inicio_ms"] + p["de_ms"], fim_ms=w["fim_ms"] + p["de_ms"]) for w in pal]
    return {"sig": sig[b["ini"]:b["fim"]], "fonte_ini_ms": reg0 + b["ini"] * 1000 / SR, "palavras": pal, "limiar": limiar, **b}


def compor(partes: List[dict], base: Path, o: argparse.Namespace, fps: int) -> tuple:
    guardar_original(base)
    tts_sig = tts_js = None
    if any("fala" in p for p in partes):
        wav, tts_js = carregar_tts(base)
        tts_sig = decodificar(wav)
    faixa = array.array("f", [0.0] * (o.inicio_ms * SR // 1000))
    falas, tempos, avisos, reprovas = [], [], [], []
    for n, p in enumerate(partes):
        s = segmento_fala(p, tts_sig, tts_js, o) if "fala" in p else segmento_trecho(p, base, o)
        seg, nome = s["sig"], p["_id"]
        fonte_ini, limiar = s["fonte_ini_ms"], s["limiar"]
        pico = max((abs(v) for v in seg), default=0.0)
        antes = lufs(seg)
        ganho = 0.0
        if antes is None or pico == 0:
            avisos.append("%s: sem som acima de %s dBFS; ganho não aplicado" % (nome, limiar))
        else:
            ganho = o.lufs - antes
            if ganho > GANHO_ALTO_DB:
                avisos.append("%s: ganho de %+.1f dB: gravação muito baixa ou ruidosa, confira de ouvido" % (nome, ganho))
        g = 10 ** (ganho / 20)
        seg, limitado = limitar(array.array("f", (v * g for v in seg)))
        if limitado:
            avisos.append("%s: limitador de pico (-1 dBFS) atuou; confira estalo ou pico isolado" % nome)
        fade(seg, o.fade_ms * SR // 1000)
        if s["cortado_fim"]:
            avisos.append("%s: o som não parou em %d ms depois do fim; ajuste ate_ms ou --ext-max-ms" % (nome, o.ext_max_ms))
        if s["cortado_ini"]:
            avisos.append("%s: há som contínuo antes do início; confira de_ms" % nome)
        ini_ms = len(faixa) * 1000 / SR
        faixa.extend(seg)
        fim_ms = len(faixa) * 1000 / SR
        pri, ult = sons_extremos(seg, limiar + ganho)
        desloc = ini_ms - fonte_ini
        if "texto" in p and s["palavras"]:
            pal_src = reatribuir([w for w in s["palavras"] if fonte_ini <= (w["inicio_ms"] + w["fim_ms"]) / 2 <= fonte_ini + len(seg) * 1000 / SR], p["texto"])
        elif "texto" in p:
            pal_src = proporcional(p["texto"], fonte_ini + pri * 1000 / SR, fonte_ini + ult * 1000 / SR)
        else:
            pal_src = [w for w in s["palavras"] if fonte_ini <= (w["inicio_ms"] + w["fim_ms"]) / 2 <= fonte_ini + len(seg) * 1000 / SR]
        pw = [{"texto": w["texto"], "inicio_ms": round(w["inicio_ms"] + desloc), "fim_ms": round(w["fim_ms"] + desloc)} for w in pal_src]
        if pw:
            pw[-1]["fim_ms"] = max(pw[-1]["fim_ms"], round(ini_ms + ult * 1000 / SR))   # o som real passa do tempo alinhado
        falas.append({"id": nome, "inicio_ms": pw[0]["inicio_ms"] if pw else round(ini_ms), "fim_ms": pw[-1]["fim_ms"] if pw else round(fim_ms), "palavras": pw})
        t = {"indice": n + 1, "tipo": "fala" if "fala" in p else "trecho", "id": nome, "inicio_ms": round(ini_ms), "fim_ms": round(fim_ms),
             "voz_inicio_ms": round(ini_ms + pri * 1000 / SR), "voz_fim_ms": round(ini_ms + ult * 1000 / SR),
             "ganho_db": round(ganho, 1), "lufs_antes": None if antes is None else round(antes, 1), "limitado": limitado,
             "som_antes": bool(s["cortado_ini"])}
        if "trecho" in p:
            t.update(arquivo=p["trecho"], corte_de_ms=round(fonte_ini), corte_ate_ms=round(fonte_ini + len(seg) * 1000 / SR))
        tempos.append((t, limiar, ganho))
        faixa.extend([0.0] * int(p.get("folga_ms", o.folga_ms) * SR // 1000))
    faixa.extend([0.0] * (o.final_ms * SR // 1000))
    return faixa, falas, tempos, avisos


def prova_fim(faixa: array.array, fim_ms: float, limiar: float, ganho: float) -> tuple:
    """Energia (dBFS) nos 60 ms antes do fim da parte, e se terminou alto: acima do limiar de som (já sem o ganho)."""
    fim = int(fim_ms * SR / 1000)
    db = rms_db(faixa, fim - PROVA_MS * SR // 1000, fim)
    return db, (db - ganho) > limiar + PROVA_FOLGA_DB


def prova_ini(faixa: array.array, ini_ms: float, limiar: float, ganho: float) -> tuple:
    """Energia (dBFS) nos 60 ms do começo da parte, e se começou alto: som acima do limiar de início (consoante cortada)."""
    ini = int(ini_ms * SR / 1000)
    db = rms_db(faixa, ini, ini + PROVA_MS * SR // 1000)
    return db, (db - ganho) > limiar - INI_DELTA_DB + PROVA_FOLGA_DB


def gravar_wav(arq: Path, a: array.array) -> None:
    arq.parent.mkdir(parents=True, exist_ok=True)
    pcm = array.array("h", (max(-32768, min(32767, int(round(v * 32767)))) for v in a))
    with wave.open(str(arq), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--sequencia", default="plano/sequencia.json")
    ap.add_argument("--lufs", type=float, default=-16.0, help="alvo de cada parte (padrão -16)")
    ap.add_argument("--folga-ms", type=int, default=30, help="silêncio entre partes (padrão 30)")
    ap.add_argument("--fade-ms", type=int, default=20, help="fade nas emendas, 10 a 30 (padrão 20)")
    ap.add_argument("--limiar-db", type=float, default=-45.0, help="abaixo disto é silêncio (padrão -45 dBFS)")
    ap.add_argument("--cauda-ms", type=int, default=100, help="cauda depois do último som, 80 a 120 (padrão 100)")
    ap.add_argument("--pausa-min-ms", type=int, default=120, help="pausa que encerra a fala (padrão 120)")
    ap.add_argument("--recuo-max-ms", type=int, default=400, help="quanto o início pode recuar (padrão 400)")
    ap.add_argument("--ext-max-ms", type=int, default=1000, help="quanto o fim pode passar do alinhado (padrão 1000)")
    ap.add_argument("--inicio-ms", type=int, default=0, help="silêncio antes da 1ª parte")
    ap.add_argument("--final-ms", type=int, default=800, help="silêncio depois da última parte (padrão 800)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--so-avisar", action="store_true", help="prova de fim só avisa (saída 0)")
    o = ap.parse_args(argv)
    if not 10 <= o.fade_ms <= 30 or not 80 <= o.cauda_ms <= 120:
        erro("--fade-ms deve ficar entre 10 e 30 e --cauda-ms entre 80 e 120")
    base = Path(o.projeto).resolve()
    partes = carregar_sequencia(base / o.sequencia, base)
    fps = o.fps
    if not fps:
        try:
            fps = json.loads((base / "plano" / "brief.json").read_text("utf8")).get("fps")
        except (OSError, ValueError):
            fps = None
    fps = int(fps or 30)
    faixa, falas, tempos, avisos = compor(partes, base, o, fps)
    reprovadas = []
    for t, limiar, ganho in tempos:
        t["fim_db"], alto = prova_fim(faixa, t["fim_ms"], limiar, ganho)
        t["fim_db"], t["fim_ok"] = round(t["fim_db"], 1), not alto
        if alto:
            reprovadas.append("%s termina alto (%.1f dBFS nos %d ms finais): palavra cortada" % (t["id"], t["fim_db"], PROVA_MS))
        ini_db, ini_alto = prova_ini(faixa, t["inicio_ms"], limiar, ganho)
        t["ini_db"], t["ini_ok"] = round(ini_db, 1), not ini_alto
        if ini_alto and t["som_antes"]:   # ruído de fundo contínuo (gravação em sala): o começo alto não prova corte; o aviso de de_ms já saiu
            avisos.append("%s começa sobre som contínuo (%.1f dBFS): ouça o começo" % (t["id"], t["ini_db"]))
        elif ini_alto:
            reprovadas.append("%s começa alto (%.1f dBFS nos %d ms iniciais): início cortado" % (t["id"], t["ini_db"], PROVA_MS))
    gravar_wav(base / SAIDA, faixa)
    (base / "audio" / "palavras.json").write_text(json.dumps({"fonte": SAIDA, "fps": fps, "composta": True, "falas": falas}, ensure_ascii=False, indent=2) + "\n", "utf8")
    tj = {"fonte": SAIDA, "duracao_ms": round(len(faixa) * 1000 / SR), "partes": [t for t, _, _ in tempos]}
    (base / "plano").mkdir(exist_ok=True)
    (base / "plano" / "sequencia_tempos.json").write_text(json.dumps(tj, ensure_ascii=False, indent=2) + "\n", "utf8")
    for t, _, _ in tempos:
        print("%-4s %-7s %7d-%7d ms  ganho %+5.1f dB  ini %6.1f / fim %6.1f dBFS %s" % (t["id"], t["tipo"], t["inicio_ms"], t["fim_ms"], t["ganho_db"],
                                                                                    t["ini_db"], t["fim_db"], "ok" if t["fim_ok"] and t["ini_ok"] else "ALTO"))
    for a in avisos:
        print("aviso: " + a, file=sys.stderr)
    for r in reprovadas:
        print(("aviso: " if o.so_avisar else "REPROVADO: ") + r, file=sys.stderr)
    print("%s, %s, plano/sequencia_tempos.json (%.1f s)" % (SAIDA, "audio/palavras.json", tj["duracao_ms"] / 1000))
    return 0 if (o.so_avisar or not reprovadas) else 3


if __name__ == "__main__":
    sys.exit(main())
