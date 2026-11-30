#!/usr/bin/env python3
"""Rastreia um ponto ou objeto (caixa) num vídeo -> JSON por frame para colar texto/selo/gráfico que segue o alvo.
Usa CSRT do OpenCV (Apache-2.0, 60 frames em ~2 s). Dê a caixa inicial (--caixa x y w h) ou um ponto (--ponto x y --tam 96).
Valores de 0 a 1 são fração da largura/altura; maiores que 1 são pixels do vídeo.
Saída: gerado/vfx/<plano>_track-<nome>_vNN.json  {fps,width,height,track:[{f,ok,x,y,w,h}]} (x,y = canto superior esquerdo,
em pixels do vídeo de origem). Quadro perdido = ok:false (o componente mantém a última posição). --prever grava uma folha
com a caixa nos quadros 0, meio e fim: OLHE antes de usar (CSRT escorrega com oclusão, mudança de escala e desfoque).
Exemplos:
  track_caixa.py clipe.mp4#0-3 --caixa 0.40 0.55 0.12 0.08 --nome selo --projeto . --plano p03 --prever
  track_caixa.py clipe.mp4 --ponto 540 800 --tam 120 --saida out/track.json"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="vídeo ou vídeo#ini-fim (segundos)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--caixa", nargs=4, type=float, metavar=("X", "Y", "W", "H"))
    g.add_argument("--ponto", nargs=2, type=float, metavar=("X", "Y"))
    ap.add_argument("--tam", type=float, default=96, help="lado da caixa em torno do ponto (px)")
    ap.add_argument("--nome", default="alvo")
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida")
    ap.add_argument("--prever", action="store_true", help="grava <saida>.prev.jpg com a caixa em 3 quadros")
    a = ap.parse_args()
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    V.entrar_no_venv()
    import cv2
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.caixa, a.ponto, a.tam)
    saida, existe = V.caminho_saida(projeto, a.plano, f"track-{a.nome}", "json", h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    cap = cv2.VideoCapture(str(entrada))
    fps, W, H = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if ini:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(ini * fps)))
    limite = int(round((fim - (ini or 0)) * fps)) if fim else 10**9
    ok, fr = cap.read()
    if not ok:
        V.sair("Não consegui ler o primeiro quadro.")
    fx = lambda v, d: v * d if v <= 1.0 else v  # noqa: E731
    if a.ponto:
        cx, cy = fx(a.ponto[0], W), fx(a.ponto[1], H)
        caixa = (cx - a.tam / 2, cy - a.tam / 2, a.tam, a.tam)
    else:
        caixa = (fx(a.caixa[0], W), fx(a.caixa[1], H), fx(a.caixa[2], W), fx(a.caixa[3], H))
    caixa = tuple(int(round(v)) for v in caixa)
    tr = cv2.TrackerCSRT_create()
    tr.init(fr, caixa)
    res = [{"f": 0, "ok": True, "x": caixa[0], "y": caixa[1], "w": caixa[2], "h": caixa[3]}]
    n = 1
    while n < limite:
        ok, fr = cap.read()
        if not ok:
            break
        achou, b = tr.update(fr)
        r = {"f": n, "ok": bool(achou), "x": round(b[0], 1), "y": round(b[1], 1), "w": round(b[2], 1), "h": round(b[3], 1)} if achou \
            else {**{k: res[-1][k] for k in ("x", "y", "w", "h")}, "f": n, "ok": False}
        res.append(r)
        n += 1
    cap.release()
    V.gravar_json(saida, {"fps": fps, "width": W, "height": H, "origem": entrada.name, "inicio_s": ini or 0, "track": res})
    perdas = sum(not r["ok"] for r in res)
    if a.prever:
        cap = cv2.VideoCapture(str(entrada))
        if ini:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(ini * fps)))
        quadros = {}
        alvo = {0, len(res) // 2, len(res) - 1}
        for i in range(len(res)):
            ok, fr = cap.read()
            if ok and i in alvo:
                r = res[i]
                cor = (0, 200, 0) if r["ok"] else (0, 0, 255)
                cv2.rectangle(fr, (int(r["x"]), int(r["y"])), (int(r["x"] + r["w"]), int(r["y"] + r["h"])), cor, max(3, W // 200))
                quadros[i] = cv2.resize(fr, (W // 3, H // 3))
        cv2.imwrite(str(saida) + ".prev.jpg", cv2.hconcat([quadros[k] for k in sorted(quadros)]))
        print("prévia:", str(saida) + ".prev.jpg")
    V.sidecar(saida, h, "track_caixa:csrt", quadros=len(res), perdas=perdas)
    V.licenca_md(projeto, saida, "Apache-2.0 (OpenCV CSRT)", "gerado localmente")
    print(f"ok: {saida} ({len(res)} quadros, {perdas} perdidos)")


if __name__ == "__main__":
    main()
