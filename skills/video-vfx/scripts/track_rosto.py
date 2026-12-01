#!/usr/bin/env python3
"""Rastreia rosto, pose ou mão (MediaPipe, Apache-2.0) -> JSON por frame com caixa, rotação e âncoras nomeadas.
Cola gráfico no rosto/corpo: óculos, selo na testa, texto acima da cabeça, legenda que segue o ombro.
Saída: gerado/vfx/<plano>_track-<modo>_vNN.json  {fps,width,height,modo,track:[{f,ok,x,y,w,h,rot,ancoras:{nome:[x,y]}}]}
Tudo em pixels do vídeo de origem (mesmo esquema do track_caixa.py: o componente Track serve aos dois). Vários rostos:
escolhe o maior. Âncoras: rosto = testa nariz queixo olho_e olho_d boca; pose = nariz ombro_e ombro_d punho_e punho_d
quadril_e quadril_d; mao = punho polegar indicador meio anelar mindinho palma (centro da palma). (e = esquerda da IMAGEM).
Mão também grava por quadro `dedos` = [polegar, indicador, meio, anelar, mindinho] (1 = levantado) e `n_dedos`; `rot` = inclinação da
mão em graus (0 = dedos para cima, horário positivo). Modelos: baixados 1x para o cache.
Exemplos:
  track_rosto.py clipe.mp4 --modo rosto --projeto . --plano p03
  track_rosto.py clipe.mp4#2-5 --modo pose --saida out/pose.json"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402

ANCORAS = {
    "rosto": {"testa": 10, "nariz": 1, "queixo": 152, "olho_e": 33, "olho_d": 263, "boca": 13},
    "pose": {"nariz": 0, "ombro_e": 11, "ombro_d": 12, "punho_e": 15, "punho_d": 16, "quadril_e": 23, "quadril_d": 24},
    "mao": {"punho": 0, "polegar": 4, "indicador": 8, "meio": 12, "anelar": 16, "mindinho": 20},
}
PALMA = (0, 5, 9, 13, 17)          # punho + base dos 4 dedos: a palma é a média deles


def dedos_levantados(P) -> list:
    """P = 21 pontos (x, y) em pixels. Dedo longo levantado: a ponta está mais longe do punho que a 2ª articulação.
    Polegar: ponta longe da base do mindinho (> 1,3 x largura da palma). Funciona com a mão girada; palma de frente."""
    d = lambda a, b: math.dist(P[a], P[b])  # noqa: E731
    larg = d(5, 17) or 1.0
    longos = [int(d(t, 0) > 1.1 * d(j, 0)) for t, j in ((8, 6), (12, 10), (16, 14), (20, 18))]
    return [int(d(4, 17) > 1.3 * larg)] + longos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="vídeo ou vídeo#ini-fim (segundos)")
    ap.add_argument("--modo", choices=list(ANCORAS), default="rosto")
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida")
    ap.add_argument("--prever", action="store_true", help="grava <saida>.prev.jpg com as âncoras em 3 quadros")
    a = ap.parse_args()
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    V.entrar_no_venv()
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import vision
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.modo, *(["dedos2"] if a.modo == "mao" else []))
    saida, existe = V.caminho_saida(projeto, a.plano, f"track-{a.modo}", "json", h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    base = mpp.BaseOptions(model_asset_path=str(V.modelo_mediapipe(a.modo)))
    mod = vision.RunningMode.VIDEO
    det = {"rosto": lambda: vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=base, running_mode=mod, num_faces=3)),
           "pose": lambda: vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=base, running_mode=mod)),
           "mao": lambda: vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(base_options=base, running_mode=mod, num_hands=1))}[a.modo]()
    cap = cv2.VideoCapture(str(entrada))
    fps, W, H = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if ini:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(ini * fps)))
    limite = int(round((fim - (ini or 0)) * fps)) if fim else 10**9
    res, n = [], 0
    while n < limite:
        ok, fr = cap.read()
        if not ok:
            break
        r = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(n * 1000 / fps))
        listas = r.face_landmarks if a.modo == "rosto" else r.pose_landmarks if a.modo == "pose" else r.hand_landmarks
        if not listas:
            res.append({**{k: res[-1][k] for k in ("x", "y", "w", "h", "rot", "ancoras", "dedos", "n_dedos") if k in res[-1]}, "f": n, "ok": False} if res
                       else {"f": n, "ok": False, "x": 0, "y": 0, "w": 0, "h": 0, "rot": 0, "ancoras": {}})
            n += 1
            continue
        lm = max(listas, key=lambda L: (max(p.x for p in L) - min(p.x for p in L)) * (max(p.y for p in L) - min(p.y for p in L)))
        xs, ys = [p.x * W for p in lm], [p.y * H for p in lm]
        anc = {k: [round(lm[i].x * W, 1), round(lm[i].y * H, 1)] for k, i in ANCORAS[a.modo].items()}
        rot, extra = 0.0, {}
        if a.modo == "mao":
            pts = [(x, y) for x, y in zip(xs, ys)]
            anc["palma"] = [round(sum(pts[i][0] for i in PALMA) / len(PALMA), 1), round(sum(pts[i][1] for i in PALMA) / len(PALMA), 1)]
            rot = math.degrees(math.atan2(pts[9][0] - pts[0][0], -(pts[9][1] - pts[0][1])))
            dd = dedos_levantados(pts)
            extra = {"dedos": dd, "n_dedos": sum(dd)}
        if a.modo == "rosto":
            rot = math.degrees(math.atan2(anc["olho_d"][1] - anc["olho_e"][1], anc["olho_d"][0] - anc["olho_e"][0]))
        elif a.modo == "pose":
            rot = math.degrees(math.atan2(anc["ombro_d"][1] - anc["ombro_e"][1], anc["ombro_d"][0] - anc["ombro_e"][0]))
        res.append({"f": n, "ok": True, "x": round(min(xs), 1), "y": round(min(ys), 1), "w": round(max(xs) - min(xs), 1),
                    "h": round(max(ys) - min(ys), 1), "rot": round(rot, 2), "ancoras": anc, **extra})
        n += 1
    cap.release()
    V.gravar_json(saida, {"fps": fps, "width": W, "height": H, "origem": entrada.name, "inicio_s": ini or 0, "modo": a.modo, "track": res})
    perdas = sum(not r["ok"] for r in res)
    if a.prever and res:
        cap = cv2.VideoCapture(str(entrada))
        if ini:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(ini * fps)))
        quadros, alvo = {}, {0, len(res) // 2, len(res) - 1}
        for i in range(len(res)):
            ok, fr = cap.read()
            if ok and i in alvo:
                r = res[i]
                cv2.rectangle(fr, (int(r["x"]), int(r["y"])), (int(r["x"] + r["w"]), int(r["y"] + r["h"])), (0, 200, 0), max(3, W // 300))
                for p in r["ancoras"].values():
                    cv2.circle(fr, (int(p[0]), int(p[1])), max(6, W // 120), (0, 0, 255), -1)
                if "n_dedos" in r:
                    cv2.putText(fr, str(r["n_dedos"]), (int(r["x"]), max(60, int(r["y"]) - 20)), cv2.FONT_HERSHEY_SIMPLEX, W / 300, (0, 255, 255), max(4, W // 200))
                quadros[i] = cv2.resize(fr, (W // 3, H // 3))
        cv2.imwrite(str(saida) + ".prev.jpg", cv2.hconcat([quadros[k] for k in sorted(quadros)]))
        print("prévia:", str(saida) + ".prev.jpg")
    V.sidecar(saida, h, f"track_rosto:{a.modo}", quadros=len(res), perdas=perdas)
    V.licenca_md(projeto, saida, "Apache-2.0 (MediaPipe)", "gerado localmente")
    print(f"ok: {saida} ({len(res)} quadros, {perdas} sem detecção)")


if __name__ == "__main__":
    main()
