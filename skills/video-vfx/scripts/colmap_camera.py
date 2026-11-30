#!/usr/bin/env python3
"""Match-move: vídeo com câmera andando -> câmera three.js por frame (JSON), via COLMAP (BSD-3, CPU no Mac).
  video      vídeo -> quadros (3 fps) -> COLMAP -> gerado/vfx/<plano>_camera_vNN.json
  converter  pasta TXT do COLMAP (cameras.txt/images.txt) -> JSON
REGRA: precisa de PARALAXE (a câmera se desloca). Câmera parada ou giro de tripé = "no initial pair": não resolve em 3D
(use track_caixa/track_rosto, que são 2D). Zoom óptico muda a focal: não serve. Objeto móvel grande na cena atrapalha.
Saída: {width,height,fovY,fps_amostra,registrados,total,escala:"arbitraria",cena:{centro,raio},frames:[{name,t,position:[x,y,z],quaternion:[x,y,z,w]}]}
em convenção three.js (y cima, olha -z; t em segundos do trecho). A escala e o "chão" do COLMAP são arbitrários:
calibre no Remotion (componente MatchMove: escala/posição/rotação da cena) com um objeto de tamanho conhecido.
Avisos honestos: menos de 60% dos quadros registrados = reconstrução ruim. Validado com câmera sintética; teste em filmagem
real deve ser conferido olhando o still com o objeto 3D sobre o vídeo. Centenas de quadros ficam lentos (CPU).
Exemplos:
  colmap_camera.py video brutos/video/a.mp4#2-8 --fps 3 --projeto . --plano p05
  colmap_camera.py converter cm/txt --fps 3 --saida cameras.json"""
from __future__ import annotations

import argparse
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402


def q2R(w, x, y, z):
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def R2q(R):  # -> x,y,z,w
    t = R[0][0] + R[1][1] + R[2][2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        return [(R[2][1] - R[1][2]) / s, (R[0][2] - R[2][0]) / s, (R[1][0] - R[0][1]) / s, s / 4]
    if R[0][0] > R[1][1] and R[0][0] > R[2][2]:
        s = math.sqrt(1 + R[0][0] - R[1][1] - R[2][2]) * 2
        return [s / 4, (R[0][1] + R[1][0]) / s, (R[0][2] + R[2][0]) / s, (R[2][1] - R[1][2]) / s]
    if R[1][1] > R[2][2]:
        s = math.sqrt(1 + R[1][1] - R[0][0] - R[2][2]) * 2
        return [(R[0][1] + R[1][0]) / s, s / 4, (R[1][2] + R[2][1]) / s, (R[0][2] - R[2][0]) / s]
    s = math.sqrt(1 + R[2][2] - R[0][0] - R[1][1]) * 2
    return [(R[0][2] + R[2][0]) / s, (R[1][2] + R[2][1]) / s, s / 4, (R[1][0] - R[0][1]) / s]


def converter(pasta: Path, fps: float, total: int | None = None) -> dict:
    """cameras.txt + images.txt do COLMAP (mundo->câmera, OpenCV) -> câmera->mundo em eixos three.js."""
    cams = {}
    for ln in (pasta / "cameras.txt").read_text().splitlines():
        if ln.startswith("#") or not ln.strip():
            continue
        p = ln.split()
        cams[int(p[0])] = (p[1], int(p[2]), int(p[3]), list(map(float, p[4:])))
    linhas = [ln for ln in (pasta / "images.txt").read_text().splitlines() if not ln.startswith("#") and ln.strip()]
    quadros, fovY, W, H = [], None, None, None
    for ln in linhas[0::2]:  # a linha seguinte (pontos 2D) é ignorada
        p = ln.split()
        qw, qx, qy, qz, tx, ty, tz = map(float, p[1:8])
        modelo, W, H, par = cams[int(p[8])]
        fy = par[1] if modelo in ("PINHOLE", "OPENCV", "FULL_OPENCV") else par[0]
        fovY = math.degrees(2 * math.atan(H / (2 * fy)))
        R = q2R(qw, qx, qy, qz)
        Rt = [[R[j][i] for j in range(3)] for i in range(3)]                      # R^T
        C = [-sum(Rt[i][k] * (tx, ty, tz)[k] for k in range(3)) for i in range(3)]  # centro da câmera no mundo
        Rc = [[Rt[i][0], -Rt[i][1], -Rt[i][2]] for i in range(3)]                  # R^T @ diag(1,-1,-1)
        m = re.search(r"(\d+)", p[9])
        quadros.append({"name": p[9], "idx": int(m.group(1)) if m else len(quadros), "position": [round(c, 6) for c in C],
                        "quaternion": [round(c, 6) for c in R2q(Rc)]})
    cena = None
    pts = pasta / "points3D.txt"
    if pts.exists():  # centro e raio robustos (medianas) da nuvem esparsa: colocar o objeto sem chutar escala
        xyz = [tuple(map(float, ln.split()[1:4])) for ln in pts.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
        if xyz:
            med = lambda v: sorted(v)[len(v) // 2]  # noqa: E731
            ctr = [med([p[i] for p in xyz]) for i in range(3)]
            raio = med([math.dist(p, ctr) for p in xyz])
            cena = {"centro": [round(c, 5) for c in ctr], "raio": round(raio, 5), "pontos": len(xyz)}
    quadros.sort(key=lambda f: f["idx"])
    base = quadros[0]["idx"] if quadros else 0
    for f in quadros:
        f["t"] = round((f.pop("idx") - base) / fps, 4)
    return {"width": W, "height": H, "fovY": round(fovY or 0, 3), "fps_amostra": fps, "registrados": len(quadros),
            "total": total or len(quadros), "escala": "arbitraria", "cena": cena, "frames": quadros}


def colmap(cmd: list, **kw):
    try:
        subprocess.run([str(c) for c in cmd], check=True, stderr=subprocess.DEVNULL, **kw)
    except subprocess.CalledProcessError as e:
        V.sair(f"COLMAP falhou ({cmd[1]}): código {e.returncode}", 5)


def reconstruir(video: Path, ini, fim, fps: float, lado: int, trab: Path) -> tuple[Path, int]:
    exe = V.exe("colmap")
    if not exe:
        V.sair("COLMAP não instalado. mac: brew install colmap | Windows: binário em github.com/colmap/colmap/releases", 2)
    img = trab / "images"
    n = V.extrair_quadros(video, img, lado, fps, ini, fim, "jpg", inicio=1)  # nomes 00001.. (t = (idx-1)/fps)
    db = trab / "db.db"
    gpu = "0"  # Mac: SIFT em CPU
    colmap([exe, "feature_extractor", "--database_path", db, "--image_path", img, "--ImageReader.single_camera", "1",
            "--FeatureExtraction.use_gpu", gpu], stdout=subprocess.DEVNULL)
    colmap([exe, "sequential_matcher", "--database_path", db, "--FeatureMatching.use_gpu", gpu], stdout=subprocess.DEVNULL)
    sp = trab / "sparse"
    sp.mkdir()
    r = subprocess.run([str(exe), "mapper", "--database_path", str(db), "--image_path", str(img), "--output_path", str(sp)],
                       capture_output=True, text=True)
    if not (sp / "0").exists():
        V.sair("COLMAP não reconstruiu (\"no initial pair\" = sem paralaxe: câmera parada/giro de tripé; ou pouca textura).\n"
               "Alternativas: track_caixa/track_rosto (2D) ou refilmar andando em volta/ao lado do assunto.\n" + r.stdout[-300:], 6)
    txt = trab / "txt"
    txt.mkdir()
    colmap([exe, "model_converter", "--input_path", sp / "0", "--output_path", txt, "--output_type", "TXT"], stdout=subprocess.DEVNULL)
    return txt, n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("video")
    v.add_argument("entrada", help="vídeo ou vídeo#ini-fim")
    v.add_argument("--fps", type=float, default=3, help="quadros por segundo analisados (3 a 6)")
    v.add_argument("--lado", type=int, default=960)
    v.add_argument("--manter", action="store_true", help="mantém a pasta de trabalho do COLMAP (para Brush)")
    c = sub.add_parser("converter")
    c.add_argument("pasta_txt")
    c.add_argument("--fps", type=float, default=3)
    for p in (v, c):
        p.add_argument("--projeto"), p.add_argument("--plano"), p.add_argument("--saida")
    a = ap.parse_args()
    projeto = V.achar_projeto(a.projeto)
    if a.cmd == "converter":
        dado = converter(Path(a.pasta_txt), a.fps)
        saida = Path(a.saida or "cameras.json")
        V.gravar_json(saida, dado)
        print(f"ok: {saida} ({dado['registrados']} câmeras)")
        return
    entrada, ini, fim = V.faixa(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.fps, a.lado)
    saida, existe = V.caminho_saida(projeto, a.plano, "camera", "json", h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    trab = (saida.parent / f"{saida.stem}_colmap") if a.manter else Path(__import__("tempfile").mkdtemp(prefix="colmap_"))
    trab.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    try:
        txt, n = reconstruir(entrada, ini, fim, a.fps, a.lado, trab)
        dado = converter(txt, a.fps, n)
        V.gravar_json(saida, dado)
        pct = dado["registrados"] / max(n, 1)
        if pct < 0.6:
            print(f"AVISO: só {dado['registrados']} de {n} quadros registrados ({pct:.0%}): reconstrução fraca, confira antes de usar.")
        V.sidecar(saida, h, "colmap", registrados=dado["registrados"], total=n, segundos=round(time.time() - t0, 1))
        V.licenca_md(projeto, saida, "BSD-3 (COLMAP)", "gerado localmente")
        print(f"ok: {saida} ({dado['registrados']}/{n} quadros, fovY {dado['fovY']}°) em {time.time() - t0:.0f}s")
    finally:
        if not a.manter:
            shutil.rmtree(trab, ignore_errors=True)


if __name__ == "__main__":
    main()
