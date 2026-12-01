#!/usr/bin/env python3
"""Diagnóstico da video-vfx: o que está instalado, que técnicas ficam disponíveis e como instalar o que falta.
Detecta: sistema, python/uv, ambiente Python isolado (torch MPS/CUDA, opencv, mediapipe, spandrel), ffmpeg (filtros),
swift (Vision/Object Capture), colmap, RIFE, Brush, node e pacotes do Remotion, chaves de API (só "definida/não").
  vfx_doctor.py                  relatório legível
  vfx_doctor.py --json           o mesmo em JSON
  vfx_doctor.py --instalar py    cria o ambiente isolado em ~/.cache/estudio/vfx-venv (~3 GB; use a fila de comandos pesados do ambiente, se houver)
  vfx_doctor.py --instalar rife  baixa o RIFE (câmera lenta) para ~/.cache/estudio/vfx-bin
  vfx_doctor.py --instalar brush baixa o Brush (Gaussian splat) para ~/.cache/estudio/vfx-bin
  vfx_doctor.py --instalar demucs   separar voz/música (video-audio/separar.py): pacote MIT no mesmo ambiente; pesos baixam no 1º uso
  vfx_doctor.py --instalar clap     busca de efeito sonoro por descrição (video-audio/clap_sfx.py): baixa o modelo CLAP (Apache-2.0, ~0,8 GB)
  vfx_doctor.py --instalar whisperx alinhamento de palavras (opcional, ver video-audio/references/ferramentas-audio.md): pacote sem torch fixo
  vfx_doctor.py --licencas       tabela de licenças bloqueadas (não comerciais) e condicionais
Windows: use `python` no lugar de `python3`. Nada é instalado sem --instalar."""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vfx as V  # noqa: E402

MAC = sys.platform == "darwin"
PY_PACOTES = ["torch", "torchvision", "transformers>=5", "opencv-contrib-python", "mediapipe", "spandrel", "av", "pims",
              "pillow", "numpy", "timm", "kornia", "einops", "requests", "usd2gltf"]
# Extras do mesmo ambiente (nome -> pacotes pip). O whisperx entra com --no-deps: ele fixa torch 2.8 e quebraria o resto do ambiente.
EXTRAS = {"demucs": ["demucs", "soundfile"], "clap": ["soundfile"], "whisperx": ["torchaudio", "pandas", "nltk"]}
RIFE_URL = "https://github.com/TNTwise/rife-ncnn-vulkan/releases/download/20250112/{so}.zip"
BRUSH = {"darwin": "https://github.com/ArthurBrussee/brush/releases/download/v0.3.0/brush-app-aarch64-apple-darwin.tar.xz",
         "win32": "https://github.com/ArthurBrussee/brush/releases/download/v0.3.0/brush-app-x86_64-pc-windows-msvc.zip",
         "linux": "https://github.com/ArthurBrussee/brush/releases/download/v0.3.0/brush-app-x86_64-unknown-linux-gnu.tar.xz"}

COMO = {  # nome -> (mac, windows)
    "uv": ("brew install uv", "winget install astral-sh.uv"),
    "ffmpeg": ("brew install ffmpeg", "winget install Gyan.FFmpeg"),
    "ffmpeg-full": ("brew install ffmpeg-full  (estabilização vidstab; fica em /opt/homebrew/opt/ffmpeg-full/bin)",
                    "baixe o build 'full' em gyan.dev/ffmpeg/builds (já traz vidstab)"),
    "colmap": ("brew install colmap  (só CPU no Mac)", "binário em github.com/colmap/colmap/releases (com ou sem CUDA)"),
    "swift": ("xcode-select --install", "não existe: use rvm no lugar do Vision; sem Object Capture (use COLMAP+Brush ou API image-to-3D)"),
    "node": ("brew install node  (22+)", "winget install OpenJS.NodeJS.LTS"),
    "py": ("python3 vfx_doctor.py --instalar py", "python vfx_doctor.py --instalar py  (no Windows com NVIDIA, depois: uv pip install torch --index-url https://download.pytorch.org/whl/cu124)"),
    "demucs": ("python3 vfx_doctor.py --instalar demucs  (1º uso baixa ~80 MB de pesos)", "python vfx_doctor.py --instalar demucs"),
    "clap": ("python3 vfx_doctor.py --instalar clap  (~0,8 GB, 1 vez)", "python vfx_doctor.py --instalar clap"),
    "whisperx": ("python3 vfx_doctor.py --instalar whisperx  (opcional)", "python vfx_doctor.py --instalar whisperx"),
    "rife": ("python3 vfx_doctor.py --instalar rife", "python vfx_doctor.py --instalar rife"),
    "brush": ("python3 vfx_doctor.py --instalar brush", "python vfx_doctor.py --instalar brush"),
}


def versao(cmd: list) -> str | None:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip().splitlines()[0][:80] if (r.stdout or r.stderr) else "ok"
    except Exception:
        return None


def filtros_ffmpeg(exe: str) -> set[str]:
    try:
        out = subprocess.run([exe, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return set()
    return {ln.split()[1] for ln in out.splitlines() if len(ln.split()) > 2 and ln.startswith(" ")}


def sondar() -> dict:
    d: dict = {"sistema": f"{platform.system()} {platform.machine()}", "python": platform.python_version()}
    d["uv"] = V.exe("uv")
    ff = V.exe("ffmpeg")
    fl = filtros_ffmpeg(ff) if ff else set()
    vid = next((c for c in (ff, "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg") if c and Path(c).exists()
                and "vidstabdetect" in filtros_ffmpeg(c)), None)
    d["ffmpeg"] = {"caminho": ff, "versao": versao([ff, "-version"]) if ff else None,
                   "chromakey": "chromakey" in fl, "despill": "despill" in fl, "deshake": "deshake" in fl,
                   "vidstab": bool(vid), "ffmpeg_full": vid}
    d["swift"] = V.exe("swiftc") if MAC else None
    d["colmap"] = V.exe("colmap")
    d["rife"] = V.exe("rife-ncnn-vulkan")
    d["brush"] = V.exe("brush_app") or V.exe("brush")
    d["node"] = versao(["node", "-v"]) if V.exe("node") else None
    venv = {"existe": V.PY_VENV.exists()}
    if venv["existe"]:
        code = ("import json,importlib;o={};import torch;o['torch']=torch.__version__;o['mps']=torch.backends.mps.is_available();"
                "o['cuda']=torch.cuda.is_available()\nfor m in ['transformers','cv2','mediapipe','spandrel','timm','av']:\n"
                " try: o[m]=getattr(importlib.import_module(m),'__version__','ok')\n except Exception: o[m]=None\n"
                "from importlib import metadata as M\nfor m in ['demucs','soundfile','whisperx']:\n"
                " try: o[m]=M.version(m)\n except Exception: o[m]=None\n"
                "try:\n from huggingface_hub import try_to_load_from_cache as T\n o['clap']=isinstance(T(%r,'config.json'),str)\n"
                "except Exception: o['clap']=False\nprint(json.dumps(o))" % V.CLAP_MODELO)
        try:
            r = subprocess.run([str(V.PY_VENV), "-c", code], capture_output=True, text=True, timeout=120)
            venv.update(json.loads(r.stdout.strip().splitlines()[-1]))
        except Exception as e:
            venv["erro"] = str(e)[:100]
    d["venv"] = venv
    d["chaves"] = {k: bool(os.environ.get(k)) for k in ("FAL_KEY", "REPLICATE_API_TOKEN")}
    return d


def rotas(d: dict) -> list[tuple[str, bool, str]]:
    ff, vn = d["ffmpeg"], d["venv"]
    py = vn.get("existe") and vn.get("torch")
    gpu = "MPS" if vn.get("mps") else ("CUDA" if vn.get("cuda") else "CPU")
    api = d["chaves"]["FAL_KEY"] or d["chaves"]["REPLICATE_API_TOKEN"]
    return [
        ("recorte de pessoa (rvm)", bool(py) and bool(ff["caminho"]), f"matte.py --motor rvm [{gpu}]" if py else "py"),
        ("recorte de pessoa (Vision, sem instalar)", bool(d["swift"]), "matte.py --motor apple" if d["swift"] else "swift"),
        ("recorte via Remotion (modnet)", bool(d["node"]), "matte.py --motor remotion (confere os pacotes no projeto)" if d["node"] else "node"),
        ("recorte por API", d["chaves"]["FAL_KEY"], "matte.py --motor fal-bria" if d["chaves"]["FAL_KEY"] else "FAL_KEY"),
        ("chroma key", ff["chromakey"], "ffx.py chroma" if ff["chromakey"] else "ffmpeg"),
        ("tracking de caixa/rosto/pose", bool(py and vn.get("cv2") and vn.get("mediapipe")), "track_caixa.py / track_rosto.py" if py else "py"),
        ("reenquadro 9:16 por rosto", bool(py and vn.get("mediapipe")), "reenquadrar.py" if py else "py"),
        ("profundidade / parallax", bool(py), "profundidade.py" if py else "py"),
        ("match-move de câmera", bool(d["colmap"]), "colmap_camera.py" if d["colmap"] else "colmap"),
        ("captura 3D por fotos (Object Capture)", bool(d["swift"]), "captura3d.py objcapture" if d["swift"] else "swift"),
        ("Gaussian splat (Brush)", bool(d["brush"] and d["colmap"]), "captura3d.py brush" if d["brush"] else "brush"),
        ("image-to-3D / remoção de objeto (API)", bool(api), "fal_run.py / replicate_run.py" if api else "FAL_KEY"),
        ("câmera lenta RIFE", bool(d["rife"]), "slowmo.py" if d["rife"] else "rife"),
        ("câmera lenta (minterpolate, sem instalar)", bool(ff["caminho"]), "slowmo.py --motor ffmpeg"),
        ("separar voz e música (Demucs)", bool(py and vn.get("demucs")), "video-audio/separar.py" if vn.get("demucs") else "demucs"),
        ("busca de sfx por descrição (CLAP)", bool(py and vn.get("clap")), "video-audio/clap_sfx.py" if vn.get("clap") else "clap"),
        ("alinhamento de palavras (WhisperX, opcional)", bool(py and vn.get("whisperx")), "video-audio/alinhar_whisperx.py" if vn.get("whisperx") else "whisperx"),
        ("upscale IA (spandrel)", bool(py), "upscale.py" if py else "py"),
        ("estabilização vidstab", ff["vidstab"], "ffx.py estabilizar" if ff["vidstab"] else "ffmpeg-full"),
        ("estabilização deshake (sem instalar)", ff["deshake"], "ffx.py estabilizar --motor deshake"),
    ]


def relatorio(d: dict):
    ok = lambda b: "OK " if b else "-- "  # noqa: E731
    print(f"Sistema: {d['sistema']} | python {d['python']}")
    print(f"{ok(d['uv'])}uv  {ok(d['ffmpeg']['caminho'])}ffmpeg ({d['ffmpeg']['versao']})  {ok(d['swift'])}swift  "
          f"{ok(d['colmap'])}colmap  {ok(d['rife'])}rife  {ok(d['brush'])}brush  {ok(d['node'])}node {d['node'] or ''}")
    v = d["venv"]
    print(f"{ok(v.get('torch'))}ambiente Python isolado ({V.VENV}): " + (
        f"torch {v.get('torch')} aceleração {'MPS' if v.get('mps') else 'CUDA' if v.get('cuda') else 'CPU'}, cv2 {v.get('cv2')}, "
        f"mediapipe {v.get('mediapipe')}, spandrel {v.get('spandrel')}" if v.get("existe") else "não criado"))
    print("Chaves: " + ", ".join(f"{k} {'definida' if b else 'NÃO definida'}" for k, b in d["chaves"].items()))
    print("\nTécnicas:")
    falta = set()
    for nome, disp, dica in rotas(d):
        print(f"  {ok(disp)}{nome:46s} {dica if disp else '→ falta: ' + dica}")
        if not disp and dica in COMO:
            falta.add(dica)
    if falta:
        print("\nComo instalar o que falta:")
        for k in sorted(falta):
            m, w = COMO[k]
            print(f"  {k:12s} mac: {m}\n  {'':12s} windows: {w}")
    if not any(d["chaves"].values()):
        print("\nSem chave de API: tudo que é pago roda só com --simular (estimativa). Chaves: variáveis FAL_KEY / REPLICATE_API_TOKEN.")


def baixar_extrair(url: str, destino: Path, manter: list[str] | None = None):
    V.BIN.mkdir(parents=True, exist_ok=True)
    arq = V.CACHE / Path(url).name
    print(f"baixando {url} …", flush=True)
    V.baixar(url, arq)
    if arq.suffix == ".zip":
        with zipfile.ZipFile(arq) as z:
            alvo = [n for n in z.namelist() if not manter or any(m in n for m in manter)]
            z.extractall(destino, alvo)
    else:
        subprocess.run(["tar", "-xf", str(arq), "-C", str(destino)], check=True)
    arq.unlink()


def instalar(que: str):
    if que == "py":
        uv = V.exe("uv")
        if not uv:
            V.sair(f"uv não instalado. mac: {COMO['uv'][0]} | windows: {COMO['uv'][1]}", 2)
        V.CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run([uv, "venv", "--python", "3.12", str(V.VENV)], check=True)
        subprocess.run([uv, "pip", "install", "--python", str(V.PY_VENV), *PY_PACOTES], check=True)
        print("Ambiente pronto. Rode de novo o doctor para conferir.")
    elif que in EXTRAS:
        uv = V.exe("uv")
        if not uv or not V.PY_VENV.exists():
            V.sair("Falta o ambiente base: python3 vfx_doctor.py --instalar py", 2)
        pip = [uv, "pip", "install", "--python", str(V.PY_VENV)]
        subprocess.run([*pip, *EXTRAS[que]], check=True)
        pos = {"clap": "from huggingface_hub import snapshot_download as s;print(s(%r))" % V.CLAP_MODELO,
               "whisperx": "import nltk;from huggingface_hub import snapshot_download as s;nltk.download('punkt_tab');print(s(%r, allow_patterns=['*.json', '*.txt', '*.safetensors']))" % V.WAV2VEC_PT}
        if que == "whisperx":
            subprocess.run([*pip, "--no-deps", "whisperx"], check=True)
        if que in pos:
            subprocess.run([str(V.PY_VENV), "-c", pos[que]], check=True)
        print(f"{que} pronto. Rode de novo o doctor para conferir.")
    elif que == "rife":
        so = {"darwin": "macos", "win32": "windows"}.get(sys.platform, "ubuntu")
        baixar_extrair(RIFE_URL.format(so=so), V.BIN, ["rife-ncnn-vulkan", "rife-v4.15/", "rife-v4.6/"])
        for f in V.BIN.rglob("rife-ncnn-vulkan*"):
            if f.is_file() and f.suffix in ("", ".exe"):
                f.chmod(0o755)
        print("RIFE em", V.BIN)
    elif que == "brush":
        baixar_extrair(BRUSH.get(sys.platform, BRUSH["linux"]), V.BIN)
        for f in V.BIN.rglob("brush_app*"):
            if f.is_file() and f.suffix in ("", ".exe"):
                f.chmod(0o755)
        print("Brush em", V.BIN)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--instalar", choices=["py", "rife", "brush", *EXTRAS])
    ap.add_argument("--licencas", action="store_true")
    a = ap.parse_args()
    if a.licencas:
        t = V.licencas()
        print("BLOQUEADOS (não comerciais; só com --pesquisa e pedido explícito do usuário, uso pessoal):")
        for n in t["nc"]:
            print(f"  {n['padrao']:30s} {n['licenca']:38s} use: {n['alternativa']}")
        print("CONDICIONAIS (avisa e segue):")
        for n in t["condicional"]:
            print(f"  {n['padrao']:30s} {n['licenca']:30s} {n['nota']}")
        return
    if a.instalar:
        instalar(a.instalar)
        return
    d = sondar()
    if a.json:
        d["tecnicas"] = [{"nome": n, "disponivel": b, "como": c} for n, b, c in rotas(d)]
        print(json.dumps(d, ensure_ascii=False, indent=1))
    else:
        relatorio(d)


if __name__ == "__main__":
    main()
