#!/usr/bin/env python3
"""visemas.py: palavras.json -> visemas.json (Oculus 15) com regras de grafema para visema do pt-BR.

Uso:
  visemas.py [--projeto DIR] [--palavras audio/palavras.json] [--roteiro plano/roteiro.json]
             [--saida audio/visemas.json] [--antecipar-ms 33] [--pausa-ms 100]
  visemas.py --palavra "pão"        # mostra a sequência de uma palavra (depuração)

Só stdlib (Python 3.9+). Formato: skills/video/references/contratos.md.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import List, Optional, Tuple

VISEMAS = "sil PP FF TH DD kk CH SS nn RR aa E I O U".split()
VOGAIS = set("aeiou")
# prominência visual: quem vence quando dois visemas caem no mesmo quadro
PROM = {"PP": 3, "FF": 3, "aa": 2, "E": 2, "I": 2, "O": 2, "U": 2}

Unid = Tuple[str, float, float]  # (visema, duração relativa, peso 0..1)


def _decompor(p: str) -> List[Tuple[str, str]]:
    """Cada letra base com seu diacrítico: 'ã' -> ('a','~'), 'é' -> ('e','´')."""
    marcas = {"̃": "~", "́": "'", "̂": "^", "̀": "`", "̧": ","}
    out: List[Tuple[str, str]] = []
    for ch in unicodedata.normalize("NFD", p.lower()):
        if ch == "\u0327" and out and out[-1][0] == "c":
            out[-1] = ("ç", "")
        elif ch in marcas and out:
            out[-1] = (out[-1][0], marcas[ch])
        elif ch.isalpha():
            out.append((ch, ""))
    return out


def palavra_para_visemas(palavra: str) -> List[Unid]:
    L = _decompor(palavra)
    n = len(L)
    res: List[Unid] = []

    def let(i: int) -> str:
        return L[i][0] if 0 <= i < n else ""

    def acento(i: int) -> str:
        return L[i][1] if 0 <= i < n else ""

    def vogal(i: int) -> bool:
        return let(i) in VOGAIS

    def add(v: str, d: float = 1.0, w: float = 1.0) -> None:
        res.append((v, d, w))

    def nasal_depois(i: int) -> bool:
        """vogal em i seguida de m/n que nasaliza (antes de consoante ou fim)."""
        return let(i + 1) in ("m", "n") and not vogal(i + 2) and not (let(i + 1) == "n" and let(i + 2) == "h")

    i = 0
    while i < n:
        c, ac = L[i]
        prox, ant = let(i + 1), let(i - 1)
        ini = i == 0
        # --- dígrafos e grupos
        if c == "c" and prox == "h":
            add("CH", 0.8); i += 2; continue
        if c == "l" and prox == "h":
            add("nn", 0.6); add("I", 0.4, 0.7); i += 2; continue
        if c == "n" and prox == "h":
            add("nn", 0.6); add("I", 0.4, 0.7); i += 2; continue
        if c == "r" and prox == "r":
            add("RR", 0.7); i += 2; continue
        if c == "s" and (prox == "s" or prox == "ç" or (prox == "c" and let(i + 2) in ("e", "i"))):
            add("SS", 0.8); i += 2; continue
        if c == "q" and prox == "u":
            add("kk", 0.5)
            if let(i + 2) in ("e", "i"):
                i += 2          # u mudo: que, qui
            else:
                i += 1          # quando: o u soa
            continue
        if c == "g" and prox == "u" and let(i + 2) in ("e", "i"):
            add("kk", 0.5); i += 2; continue
        # --- vogais e nasais
        if c in VOGAIS:
            fim = i == n - 1
            fim_s = i == n - 2 and let(n - 1) == "s"
            # ão, õe, ãe
            if c == "a" and ac == "~" and prox == "o":
                add("aa", 1.4); add("U", 0.7, 0.7); i += 2; continue
            if c == "a" and ac == "~" and prox == "e":
                add("aa", 1.4); add("I", 0.7, 0.7); i += 2; continue
            if c == "o" and ac == "~" and prox == "e":
                add("O", 1.4); add("I", 0.7, 0.7); i += 2; continue
            v = {"a": "aa", "e": "E", "i": "I", "o": "O", "u": "U"}[c]
            d, w = 1.0, 1.0
            if ac == "~" or nasal_depois(i):
                d = 1.4
                if nasal_depois(i):
                    # am/an final (falam) vira glide u; em final vira glide i
                    if (i + 2 >= n) and c == "a":
                        add("aa", 1.4); add("U", 0.6, 0.6); i += 2; continue
                    if (i + 2 >= n) and c == "e":
                        add("E", 1.4); add("I", 0.6, 0.6); i += 2; continue
                    add(v, d, w); i += 2; continue   # pula m/n nasalizador
            elif (fim or fim_s) and ac == "" and c == "e" and n > 1:
                v, d, w = "I", 0.7, 0.6              # fome -> fomi
            elif (fim or fim_s) and ac == "" and c == "o" and n > 1:
                v, d, w = "U", 0.7, 0.6              # gato -> gatu
            elif vogal(i - 1) and c in ("i", "u") and ac == "":
                d, w = 0.5, 0.7                      # glide em ditongo
            add(v, d, w); i += 1; continue
        # --- consoantes simples
        if c in "bpm":
            add("PP", 0.6)
        elif c in "fv":
            add("FF", 0.7)
        elif c == "t" or c == "d":
            add("DD", 0.5)
        elif c == "l":
            if vogal(i + 1):
                add("nn", 0.6)
            else:
                add("U", 0.6, 0.7)                   # l em coda soa u (Brasil)
        elif c == "n":
            add("nn", 0.6)
        elif c == "r":
            if ini or ant in ("n", "l", "s") or not vogal(i + 1):
                add("RR", 0.7)
            else:
                add("DD", 0.4, 0.8)                  # r fraco entre vogais
        elif c == "s" or c == "z" or c == "ç":
            add("SS", 0.8)
        elif c == "c":
            add("SS" if prox in ("e", "i") else "kk", 0.6 if prox in ("e", "i") else 0.5)
        elif c == "g":
            add("CH" if prox in ("e", "i") else "kk", 0.6)
        elif c == "j":
            add("CH", 0.7)
        elif c == "x":
            if i == 1 and ant == "e" and vogal(i + 1):
                add("SS", 0.7)                       # exame, exato
            else:
                add("CH", 0.8)
        elif c in "kq":
            add("kk", 0.5)
        elif c == "w":
            add("U", 0.6, 0.8)
        elif c == "y":
            add("I", 0.8)
        elif c == "h":
            pass
        i += 1
    return res


# ---------------------------------------------------------------- tempo e JSON

def _frame(ms: float, fps: int) -> int:
    return max(0, int(round(ms * fps / 1000.0)))


def visemas_da_palavra(palavra: dict, fps: int, antecipar_ms: float) -> List[Tuple[int, str, float]]:
    """Distribui as unidades dentro de [inicio_ms, fim_ms] da palavra. Colisão no mesmo quadro: vence a prominência."""
    unid = palavra_para_visemas(palavra["texto"])
    if not unid:
        return []
    ini, fim = float(palavra["inicio_ms"]), float(palavra["fim_ms"])
    total = sum(d for _, d, _ in unid)
    quadros: List[Tuple[int, str, float, float]] = []
    t = ini
    for v, d, w in unid:
        dur = (fim - ini) * d / total
        f = _frame(t - antecipar_ms, fps)
        if quadros and quadros[-1][0] == f:
            ant = quadros[-1]
            if PROM.get(v, 1) * d >= PROM.get(ant[1], 1) * ant[3]:
                quadros[-1] = (f, v, w, d)
        else:
            quadros.append((f, v, w, d))
        t += dur
    return [(f, v, w) for f, v, w, _ in quadros]


def visemas_da_fala(fala: dict, fps: int, antecipar_ms: float, pausa_ms: float) -> List[dict]:
    seq: List[Tuple[int, str, float]] = []
    pal = fala.get("palavras", [])
    for k, p in enumerate(pal):
        seq.extend(visemas_da_palavra(p, fps, antecipar_ms))
        prox_ini = pal[k + 1]["inicio_ms"] if k + 1 < len(pal) else None
        if prox_ini is None or prox_ini - p["fim_ms"] >= pausa_ms:
            seq.append((_frame(p["fim_ms"], fps), "sil", 1.0))
    # só grava mudança; no mesmo quadro o último vence (exceto sil, que nunca cobre a vogal anterior)
    out: List[dict] = []
    for f, v, w in seq:
        if out and f <= out[-1]["frame"]:
            if v == "sil":
                continue
            if f == out[-1]["frame"]:
                out[-1] = {"frame": f, "visema": v, "peso": round(w, 2)}
                continue
            f = out[-1]["frame"] + 1
        if out and out[-1]["visema"] == v:
            continue
        out.append({"frame": f, "visema": v, "peso": round(w, 2)})
    return out


def gerar(palavras: dict, roteiro: Optional[dict], antecipar_ms: float, pausa_ms: float) -> dict:
    fps = int(palavras.get("fps", 30))
    pers = {f["id"]: f.get("personagem", "narrador") for f in (roteiro or {}).get("falas", [])}
    falas = []
    for fala in palavras["falas"]:
        quadros = visemas_da_fala(fala, fps, antecipar_ms, pausa_ms)
        for q in quadros:
            assert q["visema"] in VISEMAS, q
        falas.append({"id": fala["id"], "personagem": pers.get(fala["id"], "narrador"), "quadros": quadros})
    return {"fps": fps, "conjunto": "oculus15", "falas": falas}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="palavras.json -> visemas.json (Oculus 15, pt-BR).")
    ap.add_argument("--projeto", default=".", help="pasta do projeto (padrão: atual)")
    ap.add_argument("--palavras", default="audio/palavras.json")
    ap.add_argument("--roteiro", default="plano/roteiro.json", help="opcional: dá o personagem de cada fala")
    ap.add_argument("--saida", default="audio/visemas.json")
    ap.add_argument("--antecipar-ms", type=float, default=33, help="boca antes do som (padrão 33 ms)")
    ap.add_argument("--pausa-ms", type=float, default=100, help="lacuna entre palavras que vira sil")
    ap.add_argument("--palavra", help="só mostra os visemas de uma palavra e sai")
    a = ap.parse_args(argv)
    if a.palavra:
        for v, d, w in palavra_para_visemas(a.palavra):
            print("%-3s dur=%.1f peso=%.1f" % (v, d, w))
        return 0
    base = Path(a.projeto)
    pj = base / a.palavras
    if not pj.exists():
        print("erro: %s não existe (rode narrar.mjs antes)" % pj, file=sys.stderr)
        return 1
    palavras = json.loads(pj.read_text(encoding="utf-8"))
    rj = base / a.roteiro
    roteiro = json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else None
    saida = gerar(palavras, roteiro, a.antecipar_ms, a.pausa_ms)
    alvo = base / a.saida
    alvo.parent.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(saida, ensure_ascii=False, indent=2) + "\n"
    txt = re.sub(r'\{\s+"frame": (\d+),\s+"visema": "(\w+)",\s+"peso": ([\d.]+)\s+\}', r'{ "frame": \1, "visema": "\2", "peso": \3 }', txt)  # um quadro por linha
    if alvo.exists() and alvo.read_text(encoding="utf-8") == txt:
        print("visemas.json já atualizado")
    else:
        alvo.write_text(txt, encoding="utf-8")
    nq = sum(len(f["quadros"]) for f in saida["falas"])
    print("ok: %d falas, %d quadros -> %s" % (len(saida["falas"]), nq, alvo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
