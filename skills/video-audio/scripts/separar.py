#!/usr/bin/env python3
"""separar.py: separa voz e música (e bateria, baixo) de um áudio ou vídeo com Demucs (MIT, local, grátis).

Uso:
  separar.py <arquivo[#ini-fim]> [--projeto .] [--faixas 2|4] [--modelo htdemucs] [--device auto|cpu|mps|cuda]
                                 [--shifts 1] [--saida PASTA] [--forcar]
  --faixas 2 (padrão): voz.wav + sem_voz.wav (a música e tudo que não é voz).
  --faixas 4:          voz.wav, bateria.wav, baixo.wav, outros.wav (a soma das 4 sem a voz = sem_voz.wav, também gravado).
Entrada: qualquer áudio/vídeo; `#ini-fim` (segundos) separa só o trecho. O original nunca é tocado.
Saída: <projeto>/gerado/audio/<nome>_separar_vNN/ (+ separar.json: hash, modelo, tempo, medidas). Mesma entrada reaproveita a
versão; entrada nova ganha vNN+1. Registra a licença em <projeto>/licencas.md. Sem projeto: ./gerado/audio/.
Instalação (1x, fora da skill): python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar demucs  (Windows: python).
Os pesos (~80 MB) baixam no 1º uso. Cai para CPU se o MPS falhar. Requer ffmpeg."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _venv as E  # noqa: E402

LICENCA = "MIT (Demucs, código e pesos htdemucs)"


def faixa(txt: str):
    arq, _, f = txt.partition("#")
    ini = fim = None
    if f:
        a, _, b = f.partition("-")
        ini, fim = float(a), (float(b) if b else None)
    return Path(arq), ini, fim


def hash_de(arq: Path, ini, fim, modelo: str, faixas: int) -> str:
    h = hashlib.sha256()
    with open(arq, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    h.update(json.dumps([ini, fim, modelo, faixas]).encode())
    return h.hexdigest()[:16]


def pasta_saida(base: Path, nome: str, h: str, forcar: bool):
    """(pasta, existe). Mesmo hash reaproveita; nunca sobrescreve outra versão."""
    base.mkdir(parents=True, exist_ok=True)
    n = 1
    while True:
        p = base / f"{nome}_separar_v{n:02d}"
        if not p.exists():
            return p, False
        meta = _ler(p / "separar.json")
        if meta.get("hash") == h and not forcar and (p / "voz.wav").exists():
            return p, True
        n += 1


def _ler(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def rodar_demucs(wav: Path, tmp: Path, modelo: str, faixas: int, device: str, shifts: int) -> str:
    import torch
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"  # medido: MPS ~3x mais rápido que CPU
    cmd = [sys.executable, "-m", "demucs", "-n", modelo, "-d", device, "--shifts", str(shifts), "-o", str(tmp),
           "--filename", "{stem}.{ext}"]
    if faixas == 2:
        cmd += ["--two-stems", "vocals"]
    r = subprocess.run(cmd + [str(wav)], capture_output=True, text=True)
    if r.returncode != 0 and device == "mps":
        print("AVISO: MPS falhou; refazendo em CPU.", file=sys.stderr)
        return rodar_demucs(wav, tmp, modelo, faixas, "cpu", shifts)
    if r.returncode != 0:
        E.sair("Demucs falhou:\n" + r.stderr[-800:])
    return device


def medir(arq: Path) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(arq), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    out = {}
    for linha in r.stderr.splitlines()[-14:]:
        if linha.strip().startswith("I:"):
            out["lufs"] = float(linha.split()[1])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada")
    ap.add_argument("--projeto")
    ap.add_argument("--faixas", type=int, choices=(2, 4), default=2)
    ap.add_argument("--modelo", default="htdemucs", help="htdemucs (padrão), htdemucs_ft (mais lento, um pouco melhor)")
    ap.add_argument("--device", default="auto", choices=("auto", "cpu", "mps", "cuda"))
    ap.add_argument("--shifts", type=int, default=1, help="mais = melhor e mais lento (padrão 1)")
    ap.add_argument("--saida", help="pasta de saída (padrão gerado/audio/<nome>_separar_vNN)")
    ap.add_argument("--forcar", action="store_true", help="refaz mesmo com resultado igual")
    a = ap.parse_args()
    arq, ini, fim = faixa(a.entrada)
    if not arq.is_file():
        E.sair(f"Entrada não existe: {arq}")
    E.entrar("demucs")
    if not shutil.which("ffmpeg"):
        E.sair("ffmpeg não encontrado (mac: brew install ffmpeg | Windows: winget install Gyan.FFmpeg)", 2)
    proj = Path(a.projeto).resolve() if a.projeto else Path.cwd()
    h = hash_de(arq, ini, fim, a.modelo, a.faixas)
    nome = arq.stem.replace(" ", "-")
    alvo, existe = (Path(a.saida), False) if a.saida else pasta_saida(proj / "gerado" / "audio", nome, h, a.forcar)
    if existe:
        print(f"Já existe (mesma entrada): {alvo}")
        return
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wav = tmp / "entrada.wav"
        cmd = ["ffmpeg", "-y", "-v", "error"] + (["-ss", str(ini)] if ini else []) + (["-t", str(fim - (ini or 0))] if fim else []) + \
              ["-i", str(arq), "-vn", "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(wav)]
        subprocess.run(cmd, check=True)
        dispositivo = rodar_demucs(wav, tmp, a.modelo, a.faixas, a.device, a.shifts)
        origem = tmp / a.modelo / "entrada"
        if not origem.exists():  # demucs põe em <out>/<modelo>/ com --filename sem {track}
            origem = tmp / a.modelo
        alvo.mkdir(parents=True, exist_ok=True)
        if a.faixas == 2:
            shutil.copy(origem / "vocals.wav", alvo / "voz.wav")
            shutil.copy(origem / "no_vocals.wav", alvo / "sem_voz.wav")
        else:
            for de, para in (("vocals", "voz"), ("drums", "bateria"), ("bass", "baixo"), ("other", "outros")):
                shutil.copy(origem / f"{de}.wav", alvo / f"{para}.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(alvo / "bateria.wav"), "-i", str(alvo / "baixo.wav"), "-i", str(alvo / "outros.wav"),
                            "-filter_complex", "amix=inputs=3:normalize=0", "-c:a", "pcm_s16le", str(alvo / "sem_voz.wav")], check=True)
    meta = {"hash": h, "ferramenta": f"demucs:{a.modelo}", "entrada": arq.name, "trecho": [ini, fim], "faixas": a.faixas,
            "dispositivo": dispositivo, "segundos": round(time.time() - t0, 1), "licenca": LICENCA,
            "arquivos": sorted(p.name for p in alvo.glob("*.wav")), "simulado": False}
    for n in ("voz", "sem_voz"):
        meta[f"{n}_lufs"] = medir(alvo / f"{n}.wav").get("lufs")
    (alvo / "separar.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    if (proj / "plano").is_dir():
        lic = proj / "licencas.md"
        txt = lic.read_text(encoding="utf-8") if lic.exists() else ""
        rel = alvo.resolve().relative_to(proj).as_posix() if str(alvo.resolve()).startswith(str(proj)) else alvo.as_posix()
        if f"- {rel}/:" not in txt:
            lic.write_text(txt + ("" if txt.endswith("\n") or not txt else "\n") + f"- {rel}/: {LICENCA} — gerado localmente\n", encoding="utf-8")
    print(f"ok: {alvo} ({meta['segundos']} s em {dispositivo}; voz {meta['voz_lufs']} LUFS, sem_voz {meta['sem_voz_lufs']} LUFS)")


if __name__ == "__main__":
    main()
