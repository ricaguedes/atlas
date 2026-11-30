"""Núcleo comum da fotos-produto: pastas, destinos, hash, JSON e acesso aos scripts das skills irmãs.
Só biblioteca padrão (Pillow entra por `garantir_pillow`). Não é um comando."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ_SKILL = AQUI.parent
SKILLS = RAIZ_SKILL.parent  # pasta-mãe: onde ficam as irmãs (video-vfx, video-ia, acervo...)
VFX = SKILLS / "video-vfx" / "scripts"
IA = SKILLS / "video-ia" / "scripts"
EXT_IMG = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}


def sair(msg: str, codigo: int = 1):
    print(msg, file=sys.stderr)
    sys.exit(codigo)


def usar_irma(pasta: Path):
    """Põe os scripts de uma skill irmã no sys.path (reuso: nada é copiado)."""
    if not pasta.is_dir():
        sair(f"Skill irmã ausente: {pasta}. O pacote Atlas completo precisa estar instalado.", 2)
    if str(pasta) not in sys.path:
        sys.path.insert(0, str(pasta))


def garantir_pillow():
    """Pillow no python atual; sem ele, reexecuta no venv do video-vfx (mesmo ambiente do recorte)."""
    try:
        import PIL  # noqa: F401
        return
    except ImportError:
        pass
    usar_irma(VFX)
    import _vfx
    if not _vfx.PY_VENV.exists():
        sair("Falta Pillow. Instale: `python3 -m pip install pillow` (Windows: `py -m pip install pillow`) "
             f"ou crie o ambiente do VFX: python3 {VFX / 'vfx_doctor.py'} --instalar py", 2)
    _vfx.entrar_no_venv()


def pastas(projeto) -> dict:
    raiz = Path(projeto or ".").resolve() / "fotos"
    return {"raiz": raiz, "originais": raiz / "originais", "recortes": raiz / "recortes",
            "final": raiz / "final", "ia": raiz / "ia"}


def slug(txt: str) -> str:
    s = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "foto"


def hash_arquivo(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()[:16]


def hash_de(*partes) -> str:
    return hashlib.sha256(json.dumps(partes, sort_keys=True, default=str).encode()).hexdigest()[:16]


def ler_json(p, padrao=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return padrao


def gravar_json(p, dado):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(dado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def destinos(arquivo=None) -> dict:
    d = ler_json(arquivo or RAIZ_SKILL / "assets" / "destinos.json")
    if not d:
        sair(f"destinos.json ilegível: {arquivo or RAIZ_SKILL / 'assets' / 'destinos.json'}")
    return d["destinos"]


def listar_imagens(entrada) -> list:
    """Arquivo ou pasta (sem recursão) -> imagens ordenadas, ignorando ocultos."""
    p = Path(entrada)
    if p.is_file():
        return [p]
    return sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() in EXT_IMG and not f.name.startswith("."))


def hex_rgb(txt: str) -> tuple:
    t = txt.lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", t):
        sair(f"Cor inválida: {txt} (use #RRGGBB)")
    return tuple(int(t[i:i + 2], 16) for i in (0, 2, 4))


def licenca_linha(projeto, rel: str, texto: str):
    """Uma linha por arquivo em <projeto>/licencas.md (contratos.md): `- <caminho>: <licença> — <fonte>`. Mesma linha substitui."""
    f = Path(projeto or ".").resolve() / "licencas.md"
    antigas = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    mantidas = [l for l in antigas if not l.startswith(f"- {rel}:")]
    f.write_text("\n".join(mantidas + [f"- {rel}: {texto}"]) + "\n", encoding="utf-8")
