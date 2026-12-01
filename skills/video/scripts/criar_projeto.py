#!/usr/bin/env python3
"""Cria (ou completa) o projeto do vídeo. Motor principal HyperFrames (--motor hyperframes, padrão): pastas do contrato + hf/ com
o GSAP de versão fixa; o HTML sai do montar_hf.py da video-motion. Motor secundário Remotion (--motor remotion; padrão de 3d e
vfx) em <projeto>/remotion, como abaixo. Idempotente: nada que já existe é sobrescrito.

Faz, nesta ordem:
  1. pastas do contrato (references/contratos.md) e `remotion/` em branco (create-video na versão testada + skills oficiais);
  2. a UNIÃO dos pacotes de todas as rotas (remotion, three, @react-three/fiber, @pixiv/three-vrm, zod...);
  3. copia os assets das skills irmãs SEM sobrescrever: video-motion -> src/motion (+ src/tema.ts, Video.tsx, Root.tsx),
     video-editar -> src/editar, video-3d -> src/video3d, video-vfx -> src/vfx (só se a skill existir);
  4. remotion.config.ts (renderer angle + concurrency) e ajuste do tsconfig;
  5. links remotion/public/<pasta> -> <projeto>/<pasta> (symlink no mac/Linux, junction no Windows) para toda pasta
     do contrato menos remotion/ e saidas/;
  6. `tsc --noEmit`.

Uso: criar_projeto.py <projeto> [--modelo editar|motion|3d|vfx] [--simular]
  --modelo   caminho principal do vídeo (só orienta a mensagem final; as rotas se misturam, então os assets e
             pacotes de todas as rotas entram sempre). Padrão: motion.
  --simular  mostra o que faria, sem executar nada.
Códigos de saída: 0 ok; 1 erro; 2 projeto criado, mas o `tsc` achou erros.
Requisitos: Node 22+ e ffmpeg (mac: brew install node ffmpeg; Windows: winget install OpenJS.NodeJS.LTS Gyan.FFmpeg).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]  # <skills> = pasta-mãe da pasta desta skill
PACOTES_REMOTION = ["transitions", "paths", "shapes", "noise", "effects", "captions", "media", "media-utils",
                    "google-fonts", "fonts", "three", "motion-blur", "sfx", "rough-notation", "layout-utils",
                    "animation-utils", "lottie"]
PACOTES_TERCEIROS = ["three", "@react-three/fiber", "@pixiv/three-vrm", "zod"]
# pastas do contrato (menos remotion/ e saidas/) que viram link em remotion/public/
LINKS = ["acervo", "_organizacao", "brutos", "marca", "plano", "audio", "elenco", "gerado", "proxies"]
SUBPASTAS = ["brutos/video", "brutos/audio", "brutos/imagem", "gerado/ia", "gerado/vfx", "gerado/blender",
             "audio/sfx", "saidas/revisao"]
RAIZ_SRC = {"tema.ts": "tema.ts", "Video.tsx": "Video.tsx", "Root.tsx": "Root.tsx"}  # da video-motion -> src/
SO_PROJETO = {"Root.tsx", "index.ts", "tema.ts", "remotion.config.ts"}  # da raiz da video-motion: nunca vão para src/motion/
REMOTION_TESTADO = "4.0.548"  # versão com que os assets foram testados; suba só depois de testar
LIXO = {"__pycache__", ".DS_Store"}


class Relatorio:
    def __init__(self):
        self.criados, self.pulados, self.diferentes, self.avisos = [], [], [], []


def rodar(cmd, cwd: Path, simular: bool):
    print("$ (%s) %s" % (cwd.name, " ".join(cmd)))
    if simular:
        return
    r = subprocess.run(cmd, cwd=str(cwd), shell=(os.name == "nt"))  # no Windows npx/npm são .cmd
    if r.returncode != 0:
        sys.exit("ERRO: comando falhou (%d): %s" % (r.returncode, " ".join(cmd)))


def versao_node() -> int:
    try:
        out = subprocess.run(["node", "-v"], capture_output=True, text=True, shell=(os.name == "nt")).stdout.strip()
        return int(out.lstrip("v").split(".")[0])
    except (OSError, ValueError):
        return 0


def dependencias(rem: Path) -> dict:
    p = rem / "package.json"
    if not p.is_file():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    return {**d.get("devDependencies", {}), **d.get("dependencies", {})}


def copiar(origem: Path, destino: Path, rel: Relatorio, simular: bool, nome_rel: str):
    """Copia um arquivo se o destino não existe; senão pula (e anota se o conteúdo difere)."""
    if destino.exists():
        rel.pulados.append(nome_rel)
        if destino.read_bytes() != origem.read_bytes():
            rel.diferentes.append(nome_rel)
        return
    rel.criados.append(nome_rel)
    if not simular:
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origem, destino)


def copiar_pasta(origem: Path, destino: Path, rem: Path, rel: Relatorio, simular: bool):
    for p in sorted(origem.rglob("*")):
        if not p.is_file() or set(p.relative_to(origem).parts) & LIXO:
            continue
        d = destino / p.relative_to(origem)
        copiar(p, d, rel, simular, str(d.relative_to(rem)))


def copiar_assets(rem: Path, rel: Relatorio, simular: bool):
    motion = SKILLS / "video-motion" / "assets"
    if motion.is_dir():
        for nome, dest in RAIZ_SRC.items():
            f = motion / nome
            if not f.is_file():
                continue
            d = rem / "src" / dest
            if nome == "Root.tsx" and d.is_file() and "MyComposition" in d.read_text(encoding="utf-8"):
                rel.criados.append("src/Root.tsx (substitui o modelo em branco)")
                if not simular:
                    shutil.copyfile(f, d)
                continue
            copiar(f, d, rel, simular, "src/" + dest)
        for p in sorted(motion.iterdir()):
            if p.is_file() and p.name not in RAIZ_SRC and p.name not in SO_PROJETO and p.name not in LIXO:
                copiar(p, rem / "src" / "motion" / p.name, rel, simular, "src/motion/" + p.name)
            elif p.is_dir() and p.name not in LIXO:
                copiar_pasta(p, rem / "src" / "motion" / p.name, rem, rel, simular)
    else:
        rel.avisos.append("video-motion/assets não encontrada em %s: sem tema, legenda nem componentes de motion" % SKILLS)
    for skill, sub, dest in [("video-editar", "assets", "editar"), ("video-3d", "assets/video3d", "video3d"),
                             ("video-vfx", "assets", "vfx")]:
        origem = SKILLS / skill / sub
        if origem.is_dir():
            copiar_pasta(origem, rem / "src" / dest, rem, rel, simular)
        elif skill == "video-vfx":
            stub = rem / "src" / "vfx" / "index.ts"
            if not stub.exists():
                rel.criados.append("src/vfx/index.ts (vazio: video-vfx não instalada)")
                if not simular:
                    stub.parent.mkdir(parents=True, exist_ok=True)
                    stub.write_text("// video-vfx não instalada: nenhum efeito disponível.\nexport {};\n", encoding="utf-8")
        else:
            rel.avisos.append("%s/%s não encontrada: rota sem componentes em src/%s" % (skill, sub, dest))


def escrever_config(rem: Path, rel: Relatorio, simular: bool):
    f = rem / "remotion.config.ts"
    if f.is_file() and "setChromiumOpenGlRenderer" in f.read_text(encoding="utf-8"):
        rel.pulados.append("remotion.config.ts")
        return
    rel.criados.append("remotion.config.ts")
    if simular:
        return
    f.write_text(
        "import os from 'node:os';\n"
        "import {Config} from '@remotion/cli/config';\n\n"
        "// angle: obrigatório para efeitos de GPU (@remotion/effects) e three.js no render.\n"
        "Config.setChromiumOpenGlRenderer('angle');\n"
        "Config.setVideoImageFormat('jpeg');\n"
        "// Metade dos núcleos, entre 1 e 4: cada aba WebGL pesa. Suba só se a memória aguentar.\n"
        "Config.setConcurrency(Math.max(1, Math.min(4, Math.floor(os.cpus().length / 2))));\n",
        encoding="utf-8")


def ajustar_tsconfig(rem: Path, rel: Relatorio, simular: bool):
    f = rem / "tsconfig.json"
    if not f.is_file():
        return
    try:
        cfg = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        rel.avisos.append("tsconfig.json não é JSON puro; ajuste à mão: lib com DOM, include [\"src\"], sem noUnusedLocals")
        return
    co = cfg.setdefault("compilerOptions", {})
    novo = {"target": "ES2022", "lib": ["ES2022", "DOM", "DOM.Iterable"], "noUnusedLocals": False}
    mudou = any(co.get(k) != v for k, v in novo.items()) or cfg.get("include") != ["src"]
    if not mudou:
        return
    co.update(novo)
    cfg["include"] = ["src"]
    cfg.pop("exclude", None)
    rel.criados.append("tsconfig.json (ajustado)")
    if not simular:
        f.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def criar_link(proj: Path, rem: Path, nome: str, rel: Relatorio, simular: bool):
    alvo, link = proj / nome, rem / "public" / nome
    if os.path.lexists(link):
        if os.path.islink(link) and not link.exists():
            rel.avisos.append("public/%s é um link quebrado; apague-o e rode de novo" % nome)
        elif os.name != "nt" and not os.path.islink(link):
            rel.avisos.append("public/%s já existe e não é link (mídia copiada?); mantido" % nome)
        else:
            rel.pulados.append("public/" + nome)
        return
    rel.criados.append("public/%s -> %s" % (nome, nome))
    if simular:
        return
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":  # junction não pede administrador
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(alvo)], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("ERRO: mklink /J falhou: %s" % (r.stderr or r.stdout).strip())
    else:
        os.symlink(os.path.relpath(alvo, link.parent), link)


def instalar_pacotes(rem: Path, simular: bool):
    tem = dependencias(rem)
    faltam = ["@remotion/" + p for p in PACOTES_REMOTION if "@remotion/" + p not in tem]
    if faltam:
        rodar(["npx", "remotion", "add"] + faltam, rem, simular)  # instala na mesma versão do remotion
    terceiros = [p for p in PACOTES_TERCEIROS if p not in tem]
    if terceiros:
        rodar(["npm", "install", "--save-exact"] + terceiros, rem, simular)
    tem = dependencias(rem)
    if "@types/three" not in tem:
        v = "latest"
        pj = rem / "node_modules" / "three" / "package.json"
        if pj.is_file():  # @types/three acompanha a versão menor do three (0.187.x)
            v = ".".join(json.loads(pj.read_text(encoding="utf-8"))["version"].split(".")[:2])
        rodar(["npm", "install", "--save-dev", "--save-exact", "@types/three@" + v], rem, simular)
    if not faltam and not terceiros:
        print("pacotes: todos já instalados")


def resumo(rel: Relatorio, modelo: str, rem: Path):
    print("\n== Resumo ==")
    print("criado/ajustado: %d" % len(rel.criados))
    for x in rel.criados:
        print("  + " + x)
    print("pulado (já existia, nada sobrescrito): %d" % len(rel.pulados))
    for x in rel.pulados[:12]:
        print("  = " + x)
    if len(rel.pulados) > 12:
        print("  = ... e mais %d" % (len(rel.pulados) - 12))
    if rel.diferentes:
        print("  %d diferem do modelo atual da skill (compare à mão se quiser a versão nova): %s" % (
            len(rel.diferentes), ", ".join(rel.diferentes[:8]) + (" ..." if len(rel.diferentes) > 8 else "")))
    for x in rel.avisos:
        print("AVISO: " + x)
    print("Projeto em %s (caminho principal: %s). Rode os comandos dentro de remotion/, gravando em ../saidas/." % (rem, modelo))


HF_VERSAO, GSAP_VERSAO = "0.10.4", "3.15.0"
GSAP_URL = "https://cdn.jsdelivr.net/npm/gsap@%s/dist/gsap.min.js" % GSAP_VERSAO


def gsap_cache() -> Path:
    """GSAP de versão fixa, baixado 1x para ~/.cache/estudio/gsap/<versão>/ (fora do projeto e das skills)."""
    c = Path(os.environ.get("ESTUDIO_CACHE", Path.home() / ".cache" / "estudio")) / "gsap" / GSAP_VERSAO / "gsap.min.js"
    if not c.is_file():
        import urllib.request
        c.parent.mkdir(parents=True, exist_ok=True)
        tmp = c.with_suffix(".baixando")
        with urllib.request.urlopen(GSAP_URL, timeout=60) as r, open(tmp, "wb") as f:
            f.write(r.read())
        if b"gsap" not in tmp.read_bytes()[-4000:] and tmp.stat().st_size < 50000:
            tmp.unlink()
            sys.exit("ERRO: download do GSAP veio incompleto; rode de novo")
        os.replace(tmp, c)  # nunca deixa um arquivo pela metade no cache
    return c


def marcar_motor(proj: Path, motor: str, trocar: bool = False):
    """Linha `motor:` do projeto.md (versão fixa do motor neste vídeo; trocar no meio muda o que já foi aprovado).
    Com --motor explícito (trocar), regrava a linha e avisa."""
    md = proj / "projeto.md"
    t = md.read_text(encoding="utf-8") if md.is_file() else ""
    atual = re.search(r"^motor:\s*(\S+)", t, re.M)
    if atual and (not trocar or atual.group(1) == motor):
        return
    if atual:
        print("AVISO: motor trocado de %s para %s neste vídeo" % (atual.group(1), motor))
        md.write_text(re.sub(r"^motor:.*$", "motor: %s" % motor, t, count=1, flags=re.M), encoding="utf-8")
        return
    md.write_text(t + ("" if not t or t.endswith("\n") else "\n") + "motor: %s\n" % motor, encoding="utf-8")


def criar_hyperframes(proj: Path, modelo: str, simular: bool, trocar: bool = False) -> int:
    """Projeto HyperFrames: hf/ com o GSAP de versão fixa (sem npm install). O HTML é gerado pelo montar_hf.py da video-motion."""
    if versao_node() < 22:
        sys.exit("ERRO: precisa de Node 22 ou mais (mac: brew install node; Windows: winget install OpenJS.NodeJS.LTS).")
    if not shutil.which("ffmpeg"):
        print("AVISO: ffmpeg não encontrado (mac: brew install ffmpeg; Windows: winget install Gyan.FFmpeg)")
    gsap = proj / "hf" / "assets" / "gsap.min.js"
    print("criar: %s (pastas do contrato), hf/assets/gsap.min.js (GSAP %s), motor: hyperframes@%s" % (proj, GSAP_VERSAO, HF_VERSAO))
    if simular:
        return 0
    for sub in LINKS + ["saidas"] + SUBPASTAS:
        (proj / sub).mkdir(parents=True, exist_ok=True)
    gsap.parent.mkdir(parents=True, exist_ok=True)
    if not gsap.is_file():
        shutil.copy2(gsap_cache(), gsap)
    marcar_motor(proj, "hyperframes@" + HF_VERSAO, trocar)
    print("Projeto %s pronto (caminho %s, motor HyperFrames). Monte e renderize com "
          "python3 <skills>/video-motion/scripts/montar_hf.py %s" % (proj, modelo, proj))
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)  # saída na ordem certa quando redirecionada
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto", help="pasta do projeto (criada se não existir)")
    ap.add_argument("--modelo", choices=["editar", "motion", "3d", "vfx"], default="motion")
    ap.add_argument("--motor", choices=["hyperframes", "remotion"],
                    help="padrão: hyperframes (principal); 3d e vfx usam remotion (secundário) até serem portados")
    ap.add_argument("--simular", action="store_true", help="só mostra o que faria")
    a = ap.parse_args()
    proj = Path(a.projeto).expanduser().resolve()
    motor = a.motor or ("remotion" if a.modelo in ("3d", "vfx") else "hyperframes")
    if motor == "hyperframes":
        return criar_hyperframes(proj, a.modelo, a.simular, trocar=bool(a.motor))
    rem = proj / "remotion"
    if versao_node() < 22:
        sys.exit("ERRO: precisa de Node 22 ou mais (mac: brew install node; Windows: winget install OpenJS.NodeJS.LTS).")
    rel = Relatorio()
    if not shutil.which("ffmpeg"):
        rel.avisos.append("ffmpeg não encontrado (mac: brew install ffmpeg; Windows: winget install Gyan.FFmpeg)")
    if not a.simular:
        proj.mkdir(parents=True, exist_ok=True)
        for sub in LINKS + ["saidas"] + SUBPASTAS:
            (proj / sub).mkdir(parents=True, exist_ok=True)
    if not (rem / "package.json").is_file():
        # 'remotion' no fim é a pasta de destino; --skills instala as skills oficiais em remotion/.agents/skills
        rodar(["npx", "--yes", "create-video@" + REMOTION_TESTADO, "--yes", "--blank", "--no-tailwind", "--skills", "remotion"], proj, a.simular)
        rel.criados.append("remotion/ (projeto em branco)")
    elif not (rem / ".agents" / "skills").is_dir():
        rodar(["npx", "remotion", "skills", "add"], rem, a.simular)
    else:
        rel.pulados.append("remotion/ (projeto já existe)")
    instalar_pacotes(rem, a.simular)
    copiar_assets(rem, rel, a.simular)
    escrever_config(rem, rel, a.simular)
    ajustar_tsconfig(rem, rel, a.simular)
    for nome in LINKS:
        criar_link(proj, rem, nome, rel, a.simular)
    resumo(rel, a.modelo, rem)
    if a.simular:
        return 0
    marcar_motor(proj, "remotion@" + REMOTION_TESTADO, trocar=bool(a.motor))
    r = subprocess.run(["npx", "tsc", "--noEmit"], cwd=str(rem), shell=(os.name == "nt"))
    if r.returncode != 0:
        print("AVISO: `tsc --noEmit` achou erros (acima). Projeto criado; corrija antes de renderizar.")
        return 2
    print("tsc --noEmit: sem erros.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
