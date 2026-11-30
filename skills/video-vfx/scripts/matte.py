#!/usr/bin/env python3
"""Recorte de pessoa/objeto em vídeo -> WebM VP9 com alpha (entra no Remotion) ou ProRes 4444, + máscara opcional.

Motores (--motor):
  rvm       padrão para PESSOA. PyTorch/MPS, cabelo limpo, ~12 fps em 540x960. Licença GPL-3 (ferramenta; a saída é livre).
  apple     Vision do macOS (sem instalar nada). --modo person (padrão) | foreground (pega também o objeto na mão).
  birefnet  OBJETO/produto (MIT), ~1,5 s/frame: só clipes curtos.
  remotion  @remotion/video-matting (modnet|ben2-base) dentro do projeto Remotion; WebGPU, ~2,6 fps.
  fal-bria  API (US$ 0,05/s). Mostra custo, grava custo.json; use --simular para só estimar.
Entrada: arquivo ou 'arquivo#inicio-fim' (segundos, igual ao campo midia do shotlist). Recorte o material LIMPO
(sem legenda queimada: ela também vira recorte). O recorte e o `base` (trecho cortado) têm o mesmo frame 0.
Saída: gerado/vfx/<plano>_recorte_vNN.webm (+ <plano>_base_vNN.mp4 se cortou/redimensionou, + _mascara_vNN.mp4).
Exemplos:
  matte.py brutos/video/a.mp4#4.0-6.5 --projeto . --plano p03
  matte.py clipe.mp4 --saida out/recorte.webm --motor apple --formato mov --dilatar 2 --suavizar 1
"""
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

LICENCA = {"rvm": ("GPL-3.0 (ferramenta; saída livre)", "github.com/PeterL1n/RobustVideoMatting"),
           "apple": ("API do sistema (macOS Vision)", "developer.apple.com/documentation/vision"),
           "birefnet": ("MIT", "github.com/ZhengPeng7/BiRefNet"),
           "remotion": ("Apache-2.0 (modnet) / MIT (ben2)", "remotion.dev/docs/video-matting"),
           "fal-bria": ("comercial (Bria via fal)", "fal.ai/models/bria/video/background-removal/v3")}


def partes_entrada(txt: str):
    arq, _, faixa = txt.partition("#")
    ini = fim = None
    if faixa:
        a, _, b = faixa.partition("-")
        ini, fim = float(a), (float(b) if b else None)
    return Path(arq), ini, fim


def preparar_base(entrada: Path, ini, fim, lado_saida: int, fps_alvo, destino: Path) -> Path:
    """Devolve o vídeo-base. Corta/redimensiona/fixa fps só se preciso; senão usa o original."""
    v = V.info_video(entrada)
    precisa = ini is not None or fim is not None or max(v["largura"], v["altura"]) > lado_saida or fps_alvo
    if not precisa:
        return entrada
    vf = []
    if max(v["largura"], v["altura"]) > lado_saida:
        vf.append("scale=%s:flags=lanczos" % (f"-2:{lado_saida}" if v["altura"] >= v["largura"] else f"{lado_saida}:-2"))
    if fps_alvo:
        vf.append(f"fps={fps_alvo}")
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if ini is not None:
        cmd += ["-ss", str(ini)]
    if fim is not None:
        cmd += ["-to", str(fim)] if ini is None else ["-t", str(fim - ini)]
    cmd += ["-i", entrada, "-an", "-vf", ",".join(vf) or "null", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", destino]
    V.rodar(cmd)
    return destino


def versao_trabalho(base: Path, tmp: Path, lado: int) -> Path:
    """Cópia leve para os modelos (lado maior = --lado)."""
    v = V.info_video(base)
    if max(v["largura"], v["altura"]) <= lado:
        return base
    esc = f"-2:{lado}" if v["altura"] >= v["largura"] else f"{lado}:-2"
    w = tmp / "trabalho.mp4"
    V.rodar(["ffmpeg", "-y", "-v", "error", "-i", base, "-an", "-vf", f"scale={esc}", "-c:v", "libx264", "-crf", "14",
             "-pix_fmt", "yuv420p", w])
    return w


def motor_rvm(trab: Path, masks: Path, modelo: str):
    import torch
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    kw = dict(trust_repo=True, skip_validation=True)  # skip_validation: torch.hub quebra com KeyError no torch 2.15
    m = torch.hub.load("PeterL1n/RobustVideoMatting", modelo, **kw).to(dev).eval()
    conv = torch.hub.load("PeterL1n/RobustVideoMatting", "converter", **kw)
    conv(m, input_source=str(trab), output_type="png_sequence", output_alpha=str(masks), seq_chunk=1, device=dev,
         progress=False)
    return "%04d.png", dev


def motor_apple(trab: Path, masks: Path, modo: str):
    if sys.platform != "darwin":
        V.sair("Motor apple só existe no macOS. Use rvm.", 2)
    exe = V.BIN / "vision_matte"
    src = V.AQUI / "vision_matte.swift"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
        V.BIN.mkdir(parents=True, exist_ok=True)
        V.rodar(["swiftc", "-O", src, "-o", exe])
    V.rodar([exe, trab, masks, modo])
    return "%05d.png", "apple-vision"


def motor_birefnet(trab: Path, masks: Path, tmp: Path):
    import numpy as np
    import torch
    from PIL import Image
    from torchvision import transforms
    from transformers import AutoModelForImageSegmentation
    quadros = tmp / "q"
    quadros.mkdir()
    V.rodar(["ffmpeg", "-y", "-v", "error", "-i", trab, str(quadros / "%05d.png")])
    fs = sorted(quadros.glob("*.png"))
    print(f"BiRefNet: {len(fs)} frames, ~{len(fs) * 1.5 / 60:.1f} min estimados (MPS)", flush=True)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    m = AutoModelForImageSegmentation.from_pretrained("ZhengPeng7/BiRefNet_lite", trust_remote_code=True).to(dev).eval()
    tf = transforms.Compose([transforms.Resize((1024, 1024)), transforms.ToTensor(),
                             transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    masks.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(fs):
        im = Image.open(f).convert("RGB")
        with torch.no_grad():
            p = m(tf(im).unsqueeze(0).to(dev))[-1].sigmoid().cpu()[0, 0]
        Image.fromarray((p.numpy() * 255).astype(np.uint8)).resize(im.size, Image.BILINEAR).save(masks / f"{i:05d}.png")
    return "%05d.png", dev


def motor_remotion(base: Path, projeto: Path | None, saida: Path, modelo: str):
    rem = (projeto / "remotion") if projeto else Path.cwd()
    pkg = V.ler_json(rem / "package.json", {})
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    ver = (deps.get("remotion") or "4.0.547").lstrip("^~")
    exigidos = {"@remotion/video-matting": ver, "@huggingface/transformers": "4.2.0", "mediabunny": "1.66.0",
                "@mediabunny/server": "1.66.0"}
    falta = [f"{k}@{v}" for k, v in exigidos.items() if deps.get(k, "").lstrip("^~") != v]
    if falta:
        V.sair("O @remotion/video-matting exige versões EXATAS (mediabunny duplicado dá 'primary video track cannot be "
               f"decoded'). Em {rem} rode:\n  npm i --save-exact {' '.join(falta)}", 2)
    shutil.copyfile(V.AQUI / "matte_remotion.mjs", rem / "matte_remotion.mjs")
    try:
        V.rodar(["node", "matte_remotion.mjs", base.resolve(), saida.resolve(), modelo], cwd=rem)
    finally:
        (rem / "matte_remotion.mjs").unlink(missing_ok=True)


def motor_fal(a, base: Path):
    cmd = [sys.executable, V.AQUI / "fal_run.py", "bria/video/background-removal/v3", "--entrada", f"video_url={base}",
           "--param", "background_color=Transparent", "--param",
           "output_container_and_codec=" + ("mov_proresks" if a.formato == "mov" else "webm_vp9"),
           "--sufixo", "recorte", "--ext", a.formato]
    for k, f in (("--projeto", a.projeto), ("--plano", a.plano), ("--saida", a.saida)):
        if f:
            cmd += [k, f]
    if a.simular:
        cmd.append("--simular")
    if a.ok_excedente:
        cmd.append("--ok-excedente")
    sys.exit(subprocess.run([str(c) for c in cmd]).returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada")
    ap.add_argument("--motor", choices=list(LICENCA), default="rvm")
    ap.add_argument("--modo", default=None, help="apple: person|foreground; rvm: mobilenetv3|resnet50; remotion: modnet|ben2-base")
    ap.add_argument("--formato", choices=["webm", "mov"], default="webm", help="webm = VP9 alpha (Remotion); mov = ProRes 4444")
    ap.add_argument("--projeto"), ap.add_argument("--plano"), ap.add_argument("--saida", help="arquivo de saída (ignora gerado/vfx)")
    ap.add_argument("--lado", type=int, default=960, help="lado maior para o modelo (padrão 960; 16 GB de RAM)")
    ap.add_argument("--lado-saida", type=int, default=1920, help="limite do lado maior do recorte/base (padrão 1920)")
    ap.add_argument("--fps", type=float, help="força este fps no base (ex.: 30 = o do projeto)")
    ap.add_argument("--mascara", action="store_true", help="grava também a máscara em vídeo cinza")
    ap.add_argument("--dilatar", type=int, default=0, help="engrossa a máscara N px (contorno/sticker)")
    ap.add_argument("--erodir", type=int, default=0, help="afina a máscara N px (tira halo)")
    ap.add_argument("--suavizar", type=float, default=0, help="desfoque da borda (px)")
    ap.add_argument("--tmix", type=int, default=0, help="média temporal de N frames (tira pisca)")
    ap.add_argument("--crf", type=int, default=30)
    ap.add_argument("--simular", action="store_true", help="só motor fal-bria: estima custo sem chamar a API")
    ap.add_argument("--ok-excedente", action="store_true"), ap.add_argument("--pesquisa", action="store_true")
    a = ap.parse_args()
    V.checar_licenca(a.motor)
    entrada, ini, fim = partes_entrada(a.entrada)
    if not entrada.is_file():
        V.sair(f"Entrada não existe: {entrada}")
    if a.motor in ("rvm", "birefnet"):
        V.entrar_no_venv()
    projeto = V.achar_projeto(a.projeto)
    h = V.hash_de(str(entrada.resolve()), entrada, ini, fim, a.motor, a.modo, a.formato, a.lado, a.dilatar, a.erodir,
                  a.suavizar, a.tmix, a.fps)
    saida, existe = V.caminho_saida(projeto, a.plano, "recorte", a.formato, h, a.saida)
    if existe:
        print(f"Já existe (mesma entrada): {saida}")
        return
    tmp = Path(tempfile.mkdtemp(prefix="matte_"))
    try:
        base_dest = saida.with_name(saida.name.replace("_recorte_", "_base_").rsplit(".", 1)[0] + ".mp4")
        base = preparar_base(entrada, ini, fim, a.lado_saida, a.fps, base_dest)
        if a.motor == "fal-bria":
            motor_fal(a, base)
        t0 = time.time()
        masks = tmp / "m"
        trab = versao_trabalho(base, tmp, a.lado)
        fps = V.info_video(base)["fps"]
        if a.motor == "remotion":
            motor_remotion(base, projeto, saida, a.modo or "modnet")
            dev, padrao = "webgpu", None
        else:
            masks.mkdir()
            if a.motor == "rvm":
                padrao, dev = motor_rvm(trab, masks, a.modo or "mobilenetv3")
            elif a.motor == "apple":
                padrao, dev = motor_apple(trab, masks, a.modo or "person")
            else:
                padrao, dev = motor_birefnet(trab, masks, tmp)
            filtros = (["erosion"] * a.erodir) + (["dilation"] * a.dilatar)
            if a.suavizar:
                filtros.append(f"gblur=sigma={a.suavizar}")
            if a.tmix:
                filtros.append(f"tmix=frames={a.tmix}")
            V.alpha_pack(masks, base, saida, fps, a.formato, a.crf, ",".join(filtros), padrao)
            if a.mascara:
                m = saida.with_name(saida.name.replace("_recorte_", "_mascara_").rsplit(".", 1)[0] + ".mp4")
                V.rodar(["ffmpeg", "-y", "-v", "error", "-framerate", f"{fps}", "-start_number", "0", "-i", masks / padrao,
                         "-vf", ",".join(["format=gray"] + filtros), "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", m])
                print("máscara:", m)
        V.sidecar(saida, h, f"matte:{a.motor}", base=str(base), fps=fps, dispositivo=dev, segundos=round(time.time() - t0, 1))
        V.licenca_md(projeto, saida, *LICENCA[a.motor])
        print(f"ok: {saida} (base: {base}) em {time.time() - t0:.1f}s [{a.motor}/{dev}]")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
