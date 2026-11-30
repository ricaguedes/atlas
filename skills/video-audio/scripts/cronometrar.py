#!/usr/bin/env python3
"""cronometrar.py: preenche inicio_frame/duracao_frames do shotlist a partir de palavras.json ("o áudio é o relógio").

Regra do contrato: o plano começa PRE frames (6) antes da 1ª palavra da sua 1ª fala e termina onde o próximo
plano começa. O 1º plano começa no frame 0; o último termina no fim da narração (ou da última palavra + cauda).
Plano sem fala usa duracao_s_estimada: entre dois planos com fala ele ocupa a lacuna (escalando as estimativas
na mesma proporção); depois do último plano com fala usa a estimativa. Sem palavras.json (vídeo sem narração) todos
os planos usam round(duracao_s_estimada x fps), encadeados. Com audio/batidas.json, o início de cada plano sem fala
é encaixado na batida mais próxima (±6 frames), sem invadir a fala vizinha.
Plano com `midia: "plano/edl.json"` (caminho editar) tem a duração TRAVADA na do EDL (mesma conta de frames do
edl.ts): não escala, não vai para a batida, e os seguintes começam depois dele. A voz (voz_editada.wav) começa no
frame 0 do mix: o plano do EDL tem que ser o primeiro, senão voz e legenda saem deslocadas (aviso).

Uso: cronometrar.py [--projeto DIR] [--shotlist plano/shotlist.json] [--palavras audio/palavras.json]
                    [--batidas audio/batidas.json] [--edl plano/edl.json] [--tol-batida 6] [--saida ARQ] [--pre 6] [--cauda-s 0.8]
Só stdlib (Python 3.9+). Idempotente: o resultado só depende das entradas.
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path
from typing import Dict, List, Optional


def duracao_wav_ms(caminho: Path) -> Optional[float]:
    try:
        with open(caminho, "rb") as f:
            h = f.read(44)
        taxa, = struct.unpack("<I", h[24:28])
        tam, = struct.unpack("<I", h[40:44])
        return tam / (2 * taxa) * 1000.0 if taxa else None   # narrar.mjs grava s16 mono
    except Exception:
        return None


def ms_para_frame(ms: float, fps: int) -> int:
    return int(round(ms * fps / 1000.0))


EDL_MIDIA = "plano/edl.json"


def frames_edl(edl: dict, fps: int) -> int:
    """Duração da timeline do EDL em frames, pela mesma conta de trechosEmFrames (assets/edl.ts)."""
    acum, fim = 0, 0
    for t in edl["trechos"]:
        acum += t["fim_ms"] - t["inicio_ms"]
        fim = max(fim + 1, int(math.floor(acum * fps / 1000.0 + 0.5)))      # Math.round do JS
    return fim


def encaixar_batidas(planos: list, ini: List[Optional[int]], fim_fala: List[Optional[int]], fim_total: int, fps: int,
                     batidas_ms: List[float], tol: int, info: List[str], travados: Dict[int, int]) -> None:
    """Move o início de cada plano sem fala (exceto o 1º) para a batida mais próxima dentro de ±tol frames.
    Plano travado (EDL) e o que vem logo depois dele não se mexem: a duração do travado não muda."""
    bf = sorted({ms_para_frame(t, fps) for t in batidas_ms})
    n = len(planos)
    for x in range(1, n):
        if planos[x].get("falas") or x in travados or (x - 1) in travados:
            continue                                   # a fala (e o EDL) manda
        lo = ini[x - 1] + 1
        if planos[x - 1].get("falas") and fim_fala[x - 1] is not None:
            lo = max(lo, fim_fala[x - 1])              # não corta a última palavra do plano anterior
        hi = (ini[x + 1] - 1) if x + 1 < n else fim_total - 1
        cand = [b for b in bf if abs(b - ini[x]) <= tol and lo <= b <= hi]
        if cand:
            novo = min(cand, key=lambda b: (abs(b - ini[x]), b))
            if novo != ini[x]:
                info.append("plano %s: início %d -> %d (batida)" % (planos[x]["id"], ini[x], novo))
                ini[x] = novo


def cronometrar(shot: dict, pal: Optional[dict], pre: int, cauda_s: float, fim_audio_ms: Optional[float],
                batidas_ms: Optional[List[float]] = None, tol: int = 6, info: Optional[List[str]] = None,
                edl: Optional[dict] = None) -> List[str]:
    fps = int(shot["fps"])
    avisos: List[str] = []
    info = info if info is not None else []
    travados: Dict[int, int] = {}                  # índice do plano -> frames (duração do EDL)
    for i, p in enumerate(shot["planos"]):
        if p.get("midia") == EDL_MIDIA:
            if edl is None:
                raise SystemExit("erro: plano %s usa %s e o EDL não foi lido (rode montar_edl.py)" % (p["id"], EDL_MIDIA))
            travados[i] = frames_edl(edl, fps)
            if p.get("falas"):
                avisos.append("plano %s usa o EDL: a voz já está nele; as falas do plano não entram no tempo" % p["id"])
    if pal is None:
        if any(p.get("falas") for i, p in enumerate(shot["planos"]) if i not in travados):
            raise SystemExit("erro: o shotlist tem planos com fala e falta audio/palavras.json (rode narrar.mjs)")
        pal = {"falas": []}
    if int(pal.get("fps", fps)) != fps:
        avisos.append("fps do palavras.json (%s) difere do shotlist (%s); uso o do shotlist" % (pal.get("fps"), fps))
    falas = {f["id"]: f for f in pal["falas"]}
    planos = shot["planos"]
    n = len(planos)
    ini: List[Optional[int]] = [None] * n
    fim_fala: List[Optional[int]] = [None] * n   # frame da última palavra do plano
    for i, p in enumerate(planos):
        ids = p.get("falas") or []
        if not ids or i in travados:
            continue
        faltando = [x for x in ids if x not in falas]
        if faltando:
            raise SystemExit("erro: plano %s usa fala(s) sem tempo em palavras.json: %s" % (p["id"], ", ".join(faltando)))
        ini[i] = max(0, min(ms_para_frame(falas[x]["inicio_ms"], fps) for x in ids) - pre)
        fim_fala[i] = max(ms_para_frame(falas[x]["fim_ms"], fps) for x in ids)
    if n and ini[0] is not None:
        ini[0] = 0                                   # o vídeo começa no frame 0
    ult = -1
    for i in range(n):
        if ini[i] is None:
            continue
        if ini[i] < ult + 1 and i > 0:
            avisos.append("plano %s: a fala começa antes do plano anterior terminar; empurrado para o frame %d" % (planos[i]["id"], ult + 1))
            ini[i] = ult + 1
        ult = ini[i]
    if not pal["falas"] or travados:                 # sem narração (ou voz dentro do EDL): o fim é a soma dos planos
        fim_ms = 0.0
    else:
        fim_ms = fim_audio_ms if fim_audio_ms else max(f["fim_ms"] for f in pal["falas"]) + cauda_s * 1000
    fim_total = max(ms_para_frame(fim_ms, fps), (ult + 1) if ult >= 0 else 1)
    i = 0
    while i < n:                                     # blocos de planos sem fala (maximais)
        if ini[i] is not None:
            i += 1
            continue
        j = i
        while j < n and ini[j] is None:
            j += 1
        est = [travados[x] if x in travados else max(1, ms_para_frame(float(planos[x].get("duracao_s_estimada") or 1.0) * 1000, fps)) for x in range(i, j)]
        fx = [x in travados for x in range(i, j)]
        comeco = 0 if i == 0 else max(fim_fala[i - 1] or 0, ini[i - 1] + 1)
        if j < n:                                    # lacuna até a próxima fala
            lacuna = ini[j] - comeco
            minimo = sum(e if f else 1 for e, f in zip(est, fx))
            if lacuna < minimo:
                avisos.append("planos %s..%s: só %d frame(s) de pausa antes da próxima fala; aumente --pausas na narração" % (planos[i]["id"], planos[j - 1]["id"], max(lacuna, 0)))
                comeco = max(ini[j] - minimo, (ini[i - 1] + 1) if i else 0)
                est = [e if f else 1 for e, f in zip(est, fx)]
                lacuna = ini[j] - comeco
            livre = float(sum(e for e, f in zip(est, fx) if not f))
            esc = (lacuna - (sum(est) - livre)) / livre if livre else 1.0
            if not 0.5 <= esc <= 2.0 and livre > fx.count(False):
                avisos.append("planos %s..%s: estimativa escalada x%.2f para caber na pausa de %.1fs" % (planos[i]["id"], planos[j - 1]["id"], esc, lacuna / fps))
            acc = float(comeco)
            for t, x in enumerate(range(i, j)):
                ini[x] = int(math.floor(acc + 0.5))      # meio para cima: não muda ao somar frames inteiros
                acc += est[t] * (1.0 if fx[t] else esc)
        else:                                        # fim do vídeo: usa a estimativa
            acc = comeco
            for t, x in enumerate(range(i, j)):
                ini[x] = acc
                acc += est[t]
            fim_total = max(fim_total, acc)
        i = j
    if batidas_ms:
        encaixar_batidas(planos, ini, fim_fala, fim_total, fps, batidas_ms, tol, info, travados)
    for i, p in enumerate(planos):
        fim = ini[i + 1] if i + 1 < n else fim_total
        p["inicio_frame"] = int(ini[i])
        p["duracao_frames"] = int(travados.get(i) or max(1, fim - ini[i]))
        if i in travados and ini[i] != 0:
            avisos.append("plano %s (EDL) começa no frame %d, mas voz_editada.wav e palavras.json começam no 0: ponha o EDL no 1º plano" % (p["id"], ini[i]))
    return avisos


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Preenche inicio_frame/duracao_frames do shotlist pelo palavras.json.")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--shotlist", default="plano/shotlist.json")
    ap.add_argument("--palavras", default="audio/palavras.json")
    ap.add_argument("--audio", default="audio/narracao.wav", help="usado só para achar o fim da narração")
    ap.add_argument("--batidas", default="audio/batidas.json", help="se existir, encaixa planos sem fala na batida")
    ap.add_argument("--edl", default=EDL_MIDIA, help="duração dos planos com midia plano/edl.json")
    ap.add_argument("--tol-batida", type=int, default=6, help="tolerância do encaixe, em frames")
    ap.add_argument("--saida", help="grava aqui em vez de sobrescrever o shotlist")
    ap.add_argument("--pre", type=int, default=6, help="frames antes da 1ª palavra (contrato: 6)")
    ap.add_argument("--cauda-s", type=float, default=0.8, help="usado se não houver narracao.wav")
    a = ap.parse_args(argv)
    base = Path(a.projeto)
    sj, pj, bj = base / a.shotlist, base / a.palavras, base / a.batidas
    if not sj.exists():
        print("erro: falta %s" % sj, file=sys.stderr)
        return 1
    shot = json.loads(sj.read_text(encoding="utf-8"))
    pal = json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else None
    batidas = json.loads(bj.read_text(encoding="utf-8")).get("batidas_ms") if bj.exists() else None
    info: List[str] = []
    ej = base / a.edl
    edl = json.loads(ej.read_text(encoding="utf-8")) if ej.exists() else None
    fim_audio = duracao_wav_ms(base / a.audio) if pal is not None else None
    avisos = cronometrar(shot, pal, a.pre, a.cauda_s, fim_audio, batidas, a.tol_batida, info, edl)
    for av in avisos:
        print("aviso: " + av, file=sys.stderr)
    for x in info:
        print("batida: " + x)
    if pal is None:
        print("sem palavras.json: tempos pela estimativa de cada plano" + (" e pelas batidas" if batidas else ""))
    alvo = Path(a.saida) if a.saida else sj
    txt = json.dumps(shot, ensure_ascii=False, indent=2) + "\n"
    if alvo.exists() and alvo.read_text(encoding="utf-8") == txt:
        print("shotlist já atualizado")
    else:
        alvo.write_text(txt, encoding="utf-8")
    fps = shot["fps"]
    print("%-5s %8s %8s %7s  falas" % ("plano", "inicio", "frames", "seg"))
    for p in shot["planos"]:
        print("%-5s %8d %8d %7.2f  %s" % (p["id"], p["inicio_frame"], p["duracao_frames"], p["duracao_frames"] / fps, ",".join(p.get("falas") or []) or "-"))
    ult = shot["planos"][-1]
    print("total: %d frames = %.2fs -> %s" % (ult["inicio_frame"] + ult["duracao_frames"], (ult["inicio_frame"] + ult["duracao_frames"]) / fps, alvo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
