#!/usr/bin/env python3
"""preparar.py — confere o computador para o pacote de vídeo e instala item a item (só com o OK do usuário).

  preparar.py                  tabela: o que tem, o que falta, para que serve e o comando de instalação
  preparar.py --instalar NOME  roda a instalação de um item (peça o OK antes; um item por vez)
  preparar.py --json           o mesmo em JSON

Itens obrigatórios: python, ffmpeg, node, chrome, whisper (transcrição local grátis).
Opcionais: espeak-ng + kokoro (narração grátis em pt-BR), vfx (câmera que segue o rosto, efeitos; via vfx_doctor.py).
Chaves de API: só diz se a variável existe (nunca mostra o valor). Remotion é instalado por projeto (criar_projeto.py).
"""
import argparse, json, os, platform, re, shutil, subprocess, sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
SO = {"Darwin": "mac", "Windows": "windows"}.get(platform.system(), "linux")
CACHE = Path(os.environ.get("ESTUDIO_CACHE", Path.home() / ".cache" / "estudio"))
CHAVES = ["GEMINI_API_KEY", "ELEVENLABS_API_KEY", "REPLICATE_API_TOKEN", "FAL_KEY", "EPIDEMIC_SOUND_MCP_API_KEY"]
NODE_MIN = 22


def versao(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return None


def chrome():
    sys.path.insert(0, str(SKILLS / "design" / "scripts"))
    try:
        import render
        return render.achar_chrome()
    except Exception:
        return None


def node_ok():
    v = versao(["node", "--version"])
    m = re.match(r"v(\d+)", v or "")
    return (v, bool(m and int(m.group(1)) >= NODE_MIN))


def itens():
    """(nome, obrigatório, para que serve, estado ou None, ok, {so: comando})"""
    nv, nok = node_ok()
    wdir = Path(os.environ.get("WHISPER_DIR", CACHE / "whisper"))
    modelos = list(wdir.rglob("ggml-*.bin")) if wdir.exists() else []
    kokoro = Path(os.environ.get("KOKORO_DIR", CACHE / "kokoro")) / "node_modules" / "kokoro-js"
    vfx = CACHE / "vfx-venv" / ("Scripts/python.exe" if SO == "windows" else "bin/python")
    doctor = SKILLS / "video-vfx" / "scripts" / "vfx_doctor.py"
    py = "%d.%d" % sys.version_info[:2]
    audio = SKILLS / "video-audio" / "scripts"
    c = chrome()
    livre = shutil.disk_usage(Path.home()).free / 1e9
    return [
        ("python", True, "scripts do pacote", py, sys.version_info >= (3, 9),
         {"mac": "brew install python", "windows": "winget install Python.Python.3.12", "linux": "sudo apt install python3"}),
        ("ffmpeg", True, "analisar, extrair e mixar áudio e vídeo", versao(["ffmpeg", "-version"]), bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),
         {"mac": "brew install ffmpeg", "windows": "winget install Gyan.FFmpeg", "linux": "sudo apt install ffmpeg"}),
        ("node", True, "HyperFrames (montar e renderizar), Remotion (3D) e transcrição", nv, nok,
         {"mac": "brew install node", "windows": "winget install OpenJS.NodeJS.LTS", "linux": "instale o Node LTS (nodejs.org)"}),
        ("disco", True, "espaço livre para renderizar (o HyperFrames recusa com menos de 1 GB)", "%.1f GB livres" % livre, livre >= 2,
         {s: "libere espaço: caches de build, node_modules antigos (arquivar.py libera o que dá para refazer)" for s in ("mac", "windows", "linux")}),
        ("chrome", True, "render de imagens, capas e stills", c, bool(c),
         {"mac": "brew install --cask google-chrome", "windows": "winget install Google.Chrome", "linux": "sudo apt install chromium"}),
        ("whisper", True, "transcrição local e grátis, palavra a palavra (~1,6 GB)", ", ".join(m.name for m in modelos) or None, bool(modelos),
         {s: "node %s instalar" % (audio / "whisper.mjs") for s in ("mac", "windows", "linux")}),
        ("espeak-ng", False, "pronúncia pt-BR da narração grátis (Kokoro)", versao(["espeak-ng", "--version"]), bool(shutil.which("espeak-ng")),
         {"mac": "brew install espeak-ng", "windows": "winget install eSpeak-NG.eSpeak-NG", "linux": "sudo apt install espeak-ng"}),
        ("kokoro", False, "narração grátis no computador (~90 MB)", "instalado" if kokoro.exists() else None, kokoro.exists(),
         {s: "node %s --instalar" % (audio / "narrar.mjs") for s in ("mac", "windows", "linux")}),
        ("vfx", False, "câmera que segue o rosto, recorte, rastreio e efeitos (~3 GB; detalhes: vfx_doctor.py)",
         "instalado" if vfx.exists() else None, vfx.exists(),
         {s: "%s %s --instalar py" % ("py" if s == "windows" else "python3", doctor) for s in ("mac", "windows", "linux")}),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--instalar", metavar="NOME")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    lista = itens()
    if a.instalar:
        it = next((i for i in lista if i[0] == a.instalar), None)
        if not it:
            sys.exit("item desconhecido: %s (itens: %s)" % (a.instalar, ", ".join(i[0] for i in lista)))
        cmd = it[5][SO]
        print("instalando %s: %s" % (it[0], cmd))
        sys.exit(subprocess.call(cmd, shell=True))
    if a.json:
        print(json.dumps({"so": SO, "itens": [{"nome": n, "obrigatorio": o, "para": p, "estado": e, "ok": ok, "instalar": cmd[SO]}
                                             for n, o, p, e, ok, cmd in lista],
                          "chaves": {k: bool(os.environ.get(k)) for k in CHAVES}}, ensure_ascii=False, indent=1))
        return
    for n, o, p, e, ok, cmd in lista:
        print("%-5s %-10s %-11s %s%s%s" % ("ok" if ok else "FALTA", n, "obrigatório" if o else "opcional", p, " [%s]" % e if ok and e else "",
                                         "" if ok else "\n     instalar: %s" % cmd[SO]))
    print("chaves: " + ", ".join("%s %s" % (k, "definida" if os.environ.get(k) else "não") for k in CHAVES))
    faltam = [n for n, o, _, _, ok, _ in lista if o and not ok]
    print("pronto para vídeo" if not faltam else "falta (obrigatório): " + ", ".join(faltam))
    sys.exit(1 if faltam else 0)


if __name__ == "__main__":
    main()
