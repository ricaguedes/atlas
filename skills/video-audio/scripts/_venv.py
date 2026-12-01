"""_venv.py: scripts de áudio que usam o ambiente Python isolado do pacote (torch, demucs, CLAP).
O ambiente e o instalador são da `video-vfx` (fonte única: `vfx_doctor.py --instalar demucs|clap|whisperx`); aqui só se acha o
ambiente e se reexecuta o script nele. Não é um comando."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DOCTOR = AQUI.parent.parent / "video-vfx" / "scripts" / "vfx_doctor.py"
CACHE = Path(os.environ.get("ESTUDIO_CACHE", Path.home() / ".cache" / "estudio"))
VENV = CACHE / "vfx-venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PY_CMD = "python" if os.name == "nt" else "python3"


def sair(msg: str, codigo: int = 1):
    print(msg, file=sys.stderr)
    sys.exit(codigo)


def no_venv() -> bool:
    return Path(sys.prefix).resolve() == VENV.resolve()


def tem(modulo: str) -> bool:
    """O módulo existe no ambiente isolado? (sem importar: não paga o custo do torch)"""
    if not PY.exists():
        return False
    r = subprocess.run([str(PY), "-c", f"import importlib.util as u,sys;sys.exit(0 if u.find_spec('{modulo}') else 1)"], capture_output=True)
    return r.returncode == 0


def entrar(extra: str):
    """Reexecuta o script no ambiente isolado. `extra` = item do doctor que o script precisa (demucs, clap, whisperx)."""
    if no_venv():
        return
    if not PY.exists() or not tem({"demucs": "demucs", "clap": "transformers", "whisperx": "whisperx"}.get(extra, extra)):
        base = "" if PY.exists() else f"{PY_CMD} {DOCTOR} --instalar py && "
        sair(f"Falta o ambiente Python do pacote ({extra}). Instale uma vez (fora da skill, usa o ambiente da video-vfx):\n"
             f"  {base}{PY_CMD} {DOCTOR} --instalar {extra}", 2)
    if os.name == "nt":
        sys.exit(subprocess.call([str(PY), *sys.argv]))
    os.execv(str(PY), [str(PY), *sys.argv])
