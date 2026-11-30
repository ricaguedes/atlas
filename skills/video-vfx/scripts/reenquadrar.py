#!/usr/bin/env python3
"""Reenquadra vídeo horizontal (16:9) para vertical (9:16) seguindo o rosto (MediaPipe FaceDetector, Apache-2.0).
Não corta o vídeo: gera o JSON de onde a janela vertical deve ficar a cada frame; o Remotion faz o recorte
(`focosDeReenquadro` em src/vfx/vfx.ts alimenta o <Reenquadro> da video-editar, ou use objectPosition = centerX*100%).
Detecta a cada --passo quadros, interpola, antecipa a câmera (--antecipar s) e suaviza com zona morta (a câmera só
anda se o rosto sair 4% do centro). Vários rostos: o maior. Sem rosto: mantém a última posição (centro no início).
Saída: gerado/vfx/<plano>_reenquadro_vNN.json {fps,width,height,aspect,cropWidthFrac,centerX:[por frame],focos:[{frame,x}]}
Para produto/objeto sem rosto use track_caixa.py e o centro da caixa. --prever grava 3 quadros com a janela desenhada.
Exemplo: reenquadrar.py brutos/video/entrevista.mp4#10-25 --projeto . --plano p04 --prever"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="vídeo ou vídeo#ini-fim (segundos)")
    ap.add_argument("--aspecto", type=float, default=9 / 16, help="largura/altura da janela (padrão 0.5625)")
    ap.add_argument("--passo", type=int, default=3, help="detecta a cada N quadros")
    ap.add_argument("--antecipar", type=float, default=0.3, help="segundos de antecipação da câmera")
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida")
    ap.add_argument("--prever", action="store_true")
    a = ap.parse_args()
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    V.entrar_no_venv()
    import cv2
    import mediapipe as mp
    import numpy as np
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import vision
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.aspecto, a.passo, a.antecipar)
    saida, existe = V.caminho_saida(projeto, a.plano, "reenquadro", "json", h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
        base_options=mpp.BaseOptions(model_asset_path=str(V.modelo_mediapipe("rosto-detector"))), min_detection_confidence=0.5))
    cap = cv2.VideoCapture(str(entrada))
    fps, W, H = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if ini:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(ini * fps)))
    limite = int(round((fim - (ini or 0)) * fps)) if fim else 10**9
    meia = (H * a.aspecto) / 2 / W
    brutos, n = [], 0
    while n < limite:
        ok, fr = cap.read()
        if not ok:
            break
        if n % a.passo == 0:
            r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
            if r.detections:
                b = max(r.detections, key=lambda d: d.bounding_box.width).bounding_box
                brutos.append((n, (b.origin_x + b.width / 2) / W))
        n += 1
    cap.release()
    if n == 0:
        V.sair("Vídeo sem quadros.")
    xs = np.interp(np.arange(n), [i for i, _ in brutos], [x for _, x in brutos]) if brutos else np.full(n, 0.5)
    adiant = int(round(a.antecipar * fps))
    xs = np.concatenate([xs[adiant:], np.full(adiant, xs[-1])]) if adiant else xs
    sm, cur = [], float(xs[0])
    for x in xs:
        if abs(x - cur) > 0.04:
            cur += (x - cur) * 0.08
        sm.append(round(float(np.clip(cur, meia, 1 - meia)), 4))
    focos = [{"frame": i, "x": sm[i]} for i in range(0, n, max(1, int(fps // 2)))]
    if focos[-1]["frame"] != n - 1:
        focos.append({"frame": n - 1, "x": sm[-1]})
    V.gravar_json(saida, {"fps": fps, "width": W, "height": H, "aspect": a.aspecto, "cropWidthFrac": round(2 * meia, 4),
                          "inicio_s": ini or 0, "deteccoes": len(brutos), "centerX": sm, "focos": focos})
    if a.prever:
        cap = cv2.VideoCapture(str(entrada))
        if ini:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(ini * fps)))
        quadros, alvo = [], {0, n // 2, n - 1}
        for i in range(n):
            ok, fr = cap.read()
            if ok and i in alvo:
                x0 = int((sm[i] - meia) * W)
                cv2.rectangle(fr, (x0, 0), (x0 + int(2 * meia * W), H - 1), (0, 200, 0), max(4, W // 250))
                quadros.append(cv2.resize(fr, (W // 2, H // 2)))
        cv2.imwrite(str(saida) + ".prev.jpg", cv2.vconcat(quadros))
        print("prévia:", str(saida) + ".prev.jpg")
    V.sidecar(saida, h, "reenquadrar:mediapipe", quadros=n, deteccoes=len(brutos))
    V.licenca_md(projeto, saida, "Apache-2.0 (MediaPipe)", "gerado localmente")
    print(f"ok: {saida} ({n} quadros, {len(brutos)} detecções, centerX {min(sm):.2f}..{max(sm):.2f})")


if __name__ == "__main__":
    main()
