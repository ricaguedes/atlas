#!/usr/bin/env python3
"""Captura 3D de objeto real (fotos ou vídeo girando em volta) -> modelo para a video-3d / splat.
  objcapture  Apple Object Capture (macOS 12+, GPU Apple): pasta de fotos (20-100) ou vídeo -> pasta obj (ou .usdz). Detalhe preview|reduced|medium|full|raw.
  glb         pasta/.obj -> .glb (obj2gltf via npx; validado) ou .usdz (usd2gltf: falha nas texturas do Object Capture); --otimizar = meshopt/webp
  brush       Gaussian Splatting: vídeo/fotos -> COLMAP -> Brush (Rust/WebGPU, Apache-2.0) -> .ply. Precisa de paralaxe.
Para UMA foto só use image-to-3D por API: fal_run.py fal-ai/trellis-2 (ver references/captura-3d.md).
Saída: gerado/vfx/<plano>_objeto_vNN.(obj|usdz|glb) e <plano>_splat_vNN.ply. O GLB entra na video-3d (elenco/modelos + licencas.md).
LIMITE HONESTO: objeto BRILHANTE/TRANSPARENTE (metal polido, pedra, vidro) quebra fotogrametria (geometria derretida). Para vídeo
de produto brilhante real, prefira o próprio vídeo com recorte (matte.py); use 3D só como silhueta ou com material PBR manual.
objcapture e glb foram rodados de verdade, mas com quadros de um vídeo que NÃO era uma órbita completa (a malha saiu parcial);
brush só foi testado até o --help. Confira o modelo (still no Remotion) antes de usar.
Exemplos:
  captura3d.py objcapture brutos/video/giro.mp4#0-12 --fps 3 --detalhe reduced --projeto . --plano p06
  captura3d.py glb gerado/vfx/p06_objeto_v01.obj --otimizar --projeto . --plano p06
  captura3d.py brush brutos/video/giro.mp4 --passos 15000 --projeto . --plano p06"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402


def fotos_de(entrada: str, fps: float, tmp: Path) -> Path:
    arq, ini, fim = V.faixa(entrada)
    if arq.is_dir():
        return arq
    if not arq.is_file():
        V.sair(f"Entrada não existe: {arq}")
    n = V.extrair_quadros(arq, tmp / "fotos", 1920, fps, ini, fim, "jpg", inicio=1)
    print(f"{n} quadros extraídos")
    if n < 20:
        print("AVISO: menos de 20 fotos; a reconstrução tende a falhar. Aumente --fps ou use um vídeo mais longo.")
    return tmp / "fotos"


def objcapture(a, projeto, tmp):
    if sys.platform != "darwin":
        V.sair("Object Capture só existe no macOS. Alternativas: brush (splat) ou image-to-3D por API.", 2)
    exe = V.BIN / "objcapture"
    src = V.AQUI / "objcapture.swift"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
        V.BIN.mkdir(parents=True, exist_ok=True)
        V.rodar(["swiftc", "-O", src, "-o", exe])
    fotos = fotos_de(a.entrada, a.fps, tmp)
    h = V.hash_de(a.entrada, a.detalhe, a.ordem, a.fps, a.formato)
    saida, existe = V.caminho_saida(projeto, a.plano, "objeto", a.formato, h, a.saida)
    if existe:
        print(f"Já existe: {saida}")
        return
    t0 = time.time()
    if a.formato == "obj":  # pasta com .obj + .mtl + textura (o caminho que converte bem para GLB)
        saida.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(exe), str(fotos), str(saida) + ("/" if a.formato == "obj" else ""), a.detalhe, a.ordem])
    if r.returncode != 0 or not saida.exists() or (a.formato == "obj" and not list(saida.glob("*.obj"))):
        V.sair("Object Capture não gerou o modelo (poucas fotos, pouca sobreposição, ou objeto liso/brilhante).", 6)
    V.sidecar(saida, h, "objcapture", detalhe=a.detalhe, segundos=round(time.time() - t0, 1))
    V.licenca_md(projeto, saida, "gerado a partir de fotos do usuário (Apple Object Capture)", "gerado localmente")
    print(f"ok: {saida} em {time.time() - t0:.0f}s. Próximo: captura3d.py glb {saida}")


def glb(a, projeto, tmp):
    src = Path(a.entrada)
    if not src.exists():
        V.sair(f"Entrada não existe: {src}")
    obj = next(iter(sorted(src.glob("*.obj"))), None) if src.is_dir() else (src if src.suffix == ".obj" else None)
    h = V.hash_de(str(src.resolve()), obj or src, a.otimizar)
    saida, existe = V.caminho_saida(projeto, a.plano, "objeto", "glb", h, a.saida)
    if existe:
        print(f"Já existe: {saida}")
        return
    if obj:  # obj2gltf (Apache-2.0): o caminho validado com a saída do Object Capture
        V.rodar(["npx", "--yes", "obj2gltf@3.2.0", "-i", obj.resolve(), "-o", saida.resolve()])
    else:    # usd2gltf: falha em texturas do Object Capture (bug conhecido); serve para USD simples
        conv = V.VENV / ("Scripts/usd2gltf.exe" if V.WIN else "bin/usd2gltf")
        if not conv.exists():
            V.sair("usd2gltf não instalado: python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar py. Prefira --formato obj no objcapture.", 2)
        V.rodar([conv, "-i", src, "-o", saida, "-f"])
    if a.otimizar:
        bruto = saida.with_name(saida.stem + "_bruto.glb")
        shutil.move(saida, bruto)
        V.rodar(["npx", "--yes", "@gltf-transform/cli@4.5.1", "optimize", bruto, saida, "--compress", "meshopt", "--texture-compress", "webp"])
        bruto.unlink()
    V.sidecar(saida, h, "obj2gltf" if obj else "usd2gltf", otimizado=a.otimizar)
    V.licenca_md(projeto, saida, "gerado a partir de fotos do usuário", "convertido de " + src.name)
    print(f"ok: {saida} ({saida.stat().st_size / 1e6:.1f} MB). Registre no elenco/props da video-3d (elenco/modelos/).")


def brush(a, projeto, tmp):
    b = V.exe("brush_app") or V.exe("brush")
    if not b:
        V.sair("Brush não instalado: python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar brush", 2)
    h = V.hash_de(a.entrada, a.passos, a.fps)
    saida, existe = V.caminho_saida(projeto, a.plano, "splat", "ply", h, a.saida)
    if existe:
        print(f"Já existe: {saida}")
        return
    ds = tmp / "dataset"
    cam = V.AQUI / "colmap_camera.py"
    saida_json = tmp / "cam.json"
    arq, ini, fim = V.faixa(a.entrada)
    r = subprocess.run([sys.executable, str(cam), "video", a.entrada, "--fps", str(a.fps), "--saida", str(saida_json), "--manter"])
    if r.returncode != 0:
        sys.exit(r.returncode)
    trab = saida_json.with_name(saida_json.stem + "_colmap")
    (ds).mkdir()
    shutil.copytree(trab / "images", ds / "images")
    shutil.copytree(trab / "sparse" / "0", ds / "sparse" / "0")
    t0 = time.time()
    V.rodar([b, ds, "--total-steps", a.passos, "--max-resolution", 1080, "--export-path", saida.parent, "--export-name", saida.name])
    if not saida.exists():
        ply = sorted(saida.parent.glob("*.ply"), key=lambda p: p.stat().st_mtime)
        if ply:
            ply[-1].rename(saida)
    V.sidecar(saida, h, "brush", passos=a.passos, segundos=round(time.time() - t0, 1))
    V.licenca_md(projeto, saida, "Apache-2.0 (Brush); dados do usuário", "gerado localmente")
    print(f"ok: {saida}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("objcapture")
    o.add_argument("entrada", help="pasta de fotos, vídeo ou vídeo#ini-fim")
    o.add_argument("--detalhe", choices=["preview", "reduced", "medium", "full", "raw"], default="reduced")
    o.add_argument("--ordem", choices=["sequential", "unordered"], default="sequential", help="sequential = quadros de vídeo")
    o.add_argument("--fps", type=float, default=3)
    o.add_argument("--formato", choices=["obj", "usdz"], default="obj", help="obj = pasta (converte bem para GLB); usdz = arquivo único")
    g = sub.add_parser("glb")
    g.add_argument("entrada")
    g.add_argument("--otimizar", action="store_true")
    b = sub.add_parser("brush")
    b.add_argument("entrada", help="vídeo ou vídeo#ini-fim")
    b.add_argument("--passos", type=int, default=15000)
    b.add_argument("--fps", type=float, default=3)
    for p in (o, g, b):
        p.add_argument("--projeto"), p.add_argument("--plano"), p.add_argument("--saida")
    a = ap.parse_args()
    projeto = V.achar_projeto(a.projeto)
    tmp = Path(tempfile.mkdtemp(prefix="c3d_"))
    try:
        {"objcapture": objcapture, "glb": glb, "brush": brush}[a.cmd](a, projeto, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
