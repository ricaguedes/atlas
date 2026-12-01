"""Utilidades comuns da video-vfx: venv isolado, caminhos do projeto, versões, licenças, custo, HTTP.
Só biblioteca padrão (roda no python3 do sistema). Não é um comando."""
from __future__ import annotations

import datetime
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("ESTUDIO_CACHE", Path.home() / ".cache" / "estudio"))
VENV = CACHE / "vfx-venv"
BIN = CACHE / "vfx-bin"
MODELOS = CACHE / "vfx-modelos"
WIN = os.name == "nt"
PY_VENV = VENV / ("Scripts/python.exe" if WIN else "bin/python")
ETAPA = "video-vfx"
CLAP_MODELO = "laion/larger_clap_general"      # busca de sfx por descrição (video-audio/clap_sfx.py); Apache-2.0
WAV2VEC_PT = "jonatasgrosman/wav2vec2-large-xlsr-53-portuguese"   # alinhamento forçado pt-BR (video-audio/alinhar_whisperx.py); Apache-2.0


def sair(msg: str, codigo: int = 1):
    print(msg, file=sys.stderr)
    sys.exit(codigo)


def entrar_no_venv():
    """Reexecuta o script no venv isolado (torch, opencv, mediapipe…). Sem venv: diz como criar."""
    if Path(sys.prefix).resolve() == VENV.resolve():
        return
    if not PY_VENV.exists():
        sair(f"Ambiente Python do VFX não existe. Crie (1x, ~3 GB, fora da skill):\n"
             f"  python3 {AQUI / 'vfx_doctor.py'} --instalar py", 2)
    if WIN:  # no Windows execv não espera o filho
        sys.exit(subprocess.call([str(PY_VENV), *sys.argv]))
    os.execv(str(PY_VENV), [str(PY_VENV), *sys.argv])


def exe(nome: str) -> str | None:
    """Acha binário no PATH, no vfx-bin ou no ffmpeg-full do brew."""
    p = shutil.which(nome) or shutil.which(nome + ".exe")
    if p:
        return p
    for d in [BIN, *(sorted(BIN.glob("*")) if BIN.exists() else []), Path("/opt/homebrew/opt/ffmpeg-full/bin")]:
        c = d / (nome + (".exe" if WIN else ""))
        if c.is_file():
            return str(c)
    return None


def rodar(cmd: list, **kw) -> subprocess.CompletedProcess:
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def info_video(arq) -> dict:
    """largura, altura, fps, frames, duracao_s via ffprobe."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_read_packets,duration", "-of", "json", str(arq)],
                       capture_output=True, text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
    except Exception:
        sair(f"ffprobe não leu {arq}")
    n, d = (s["r_frame_rate"].split("/") + ["1"])[:2]
    fps = float(n) / float(d or 1)
    frames = int(s.get("nb_read_packets") or 0)
    return {"largura": int(s["width"]), "altura": int(s["height"]), "fps": fps, "frames": frames,
            "duracao_s": frames / fps if fps else 0.0}


# ---------- projeto, nomes e versões ----------
def achar_projeto(p: str | None) -> Path | None:
    for c in ([Path(p)] if p else [Path.cwd()]):
        if (c / "plano").is_dir() or (c / "projeto.md").exists():
            return c.resolve()
    if p:
        sair(f"--projeto {p} não parece um projeto (sem plano/ nem projeto.md)")
    return None


def hash_de(*partes) -> str:
    h = hashlib.sha256()
    for p in partes:
        if isinstance(p, (str, Path)) and Path(str(p)).is_file():
            with open(p, "rb") as f:
                for blk in iter(lambda: f.read(1 << 20), b""):
                    h.update(blk)
        else:
            h.update(json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]


def caminho_saida(projeto: Path | None, plano: str | None, sufixo: str, ext: str, h: str, saida: str | None = None,
                  simular: bool = False) -> tuple[Path, bool]:
    """(arquivo, ja_existe). Padrão gerado/vfx/<plano>_<sufixo>_vNN.<ext>. Mesma entrada (hash) reaproveita a
    versão; entrada nova ganha vNN+1; nunca sobrescreve. Simulado e real não se confundem."""
    if saida:
        s = Path(saida)
        s.parent.mkdir(parents=True, exist_ok=True)
        meta = ler_json(s.with_name(s.name + ".json"), {})
        return s, s.exists() and meta.get("hash") == h and bool(meta.get("simulado")) == simular
    base = (projeto or Path.cwd()) / "gerado" / "vfx"
    base.mkdir(parents=True, exist_ok=True)
    nome = f"{plano or 'vfx'}_{sufixo}"
    n = 1
    while True:
        f = base / f"{nome}_v{n:02d}.{ext}"
        if not f.exists():
            return f, False
        meta = ler_json(f.with_name(f.name + ".json"), {})
        if meta.get("hash") == h and bool(meta.get("simulado")) == simular:
            return f, True
        n += 1


def achar_por_hash(projeto: Path | None, plano: str | None, sufixo: str, h: str, simular: bool):
    """Saída já gerada com a mesma entrada (idempotência: não paga a API de novo)."""
    base = (projeto or Path.cwd()) / "gerado" / "vfx"
    for j in sorted(base.glob(f"{plano or 'vfx'}_{sufixo}_v[0-9][0-9]*.json")):
        meta, arq = ler_json(j, {}), j.with_name(j.name[:-5])
        if arq.exists() and meta.get("hash") == h and bool(meta.get("simulado")) == simular:
            return arq
    return None


def proximo_caminho(projeto: Path | None, plano: str | None, sufixo: str, ext: str, saida: str | None = None) -> Path:
    if saida:
        Path(saida).parent.mkdir(parents=True, exist_ok=True)
        return Path(saida)
    base = (projeto or Path.cwd()) / "gerado" / "vfx"
    base.mkdir(parents=True, exist_ok=True)
    n = 1
    while list(base.glob(f"{plano or 'vfx'}_{sufixo}_v{n:02d}.*")):
        n += 1
    return base / f"{plano or 'vfx'}_{sufixo}_v{n:02d}.{ext}"


def definir_midia(projeto: Path | None, plano: str | None, arq: Path):
    """Grava o arquivo escolhido no campo `midia` do plano (shotlist). Só para saída que SUBSTITUI o clipe."""
    f = (projeto / "plano" / "shotlist.json") if projeto else None
    sl = ler_json(f, None) if f else None
    pl = next((p for p in (sl or {}).get("planos", []) if p.get("id") == plano), None)
    if not pl:
        print(f"AVISO: plano {plano} não está no shotlist; `midia` não alterado.")
        return
    pl["midia"] = arq.resolve().relative_to(projeto).as_posix()
    gravar_json(f, sl)
    print(f"shotlist: {plano}.midia = {pl['midia']}")


def ler_json(p, padrao=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return padrao


def gravar_json(p, dado):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(dado, ensure_ascii=False, indent=1), encoding="utf-8")


# Efeitos que o `src/vfx/index.ts` exporta (token do campo `vfx` do plano; `track:<alvo>` vale para qualquer alvo).
EFEITOS = ("recorte-pessoa", "texto-atras", "troca-fundo", "sticker", "track", "parallax", "match-move", "reenquadro-rosto",
           "mao-palma", "mao-dedos", "mao-traco")


def avisar_efeitos(proj: Path, plano: str):
    """Avisa token desconhecido em `vfx` do plano (o Video só faria console.warn e o vídeo sairia sem o efeito)."""
    sl = ler_json(proj / "plano" / "shotlist.json", {}) or {}
    pl = next((p for p in sl.get("planos", []) if p.get("id") == plano), None)
    for tok in (pl or {}).get("vfx") or []:
        if tok.split(":")[0] not in EFEITOS:
            perto = difflib.get_close_matches(tok.split(":")[0], EFEITOS, n=1)
            print(f"AVISO: efeito vfx desconhecido \"{tok}\" no plano {plano}" + (f" (quis dizer \"{perto[0]}\"?)" if perto else "")
                  + f". Válidos: {', '.join(EFEITOS)} (track:<alvo>).", file=sys.stderr)


def sidecar(arq: Path, h: str, ferramenta: str, simulado: bool = False, **extra):
    """<arquivo>.json ao lado: hash da entrada, ferramenta, simulado (a video-revisao reprova simulado).
    Em gerado/vfx/, registra também a versão mais nova de cada tipo em gerado/vfx/manifesto.json (lido pelos componentes)."""
    proj = arq.resolve().parent.parent.parent if arq.resolve().parent.name == "vfx" and arq.resolve().parent.parent.name == "gerado" else None
    if proj and isinstance(extra.get("base"), (str, Path)) and Path(str(extra["base"])).is_absolute():
        extra["base"] = Path(str(extra["base"])).relative_to(proj).as_posix()
    gravar_json(arq.with_name(arq.name + ".json"),
                {"simulado": simulado, "hash": h, "ferramenta": ferramenta, "criado_em": datetime.date.today().isoformat(), **extra})
    m = re.match(r"^([^_]+)_(.+)_v\d\d\.[^.]+$", arq.name)
    if proj and m:
        avisar_efeitos(proj, m.group(1))
    if proj and m and not simulado:
        f = proj / "gerado" / "vfx" / "manifesto.json"
        dado = ler_json(f, {})
        dado.setdefault(m.group(1), {})[m.group(2)] = {"arquivo": arq.resolve().relative_to(proj).as_posix(), **extra}
        gravar_json(f, dado)


def licenca_md(projeto: Path | None, arq: Path, licenca: str, fonte: str):
    """Uma linha por arquivo gerado em <projeto>/licencas.md (sem duplicar)."""
    if not projeto:
        return
    try:
        rel = arq.resolve().relative_to(projeto).as_posix()
    except ValueError:
        rel = arq.as_posix()
    f = projeto / "licencas.md"
    txt = f.read_text(encoding="utf-8") if f.exists() else ""
    if f"- {rel}:" in txt:
        return
    f.write_text(txt + ("" if txt.endswith("\n") or not txt else "\n") + f"- {rel}: {licenca} — {fonte}\n", encoding="utf-8")


# ---------- licenças ----------
def licencas() -> dict:
    return ler_json(AQUI / "licencas.json", {"nc": [], "condicional": []})


def checar_licenca(chave: str, pesquisa: bool = False) -> str:
    """Bloqueia modelo não comercial (exit 4) salvo --pesquisa. Devolve aviso (str) para condicional/liberado."""
    t = licencas()
    k = chave.lower()
    for n in t["nc"]:
        if n["padrao"] in k and n.get("exceto", "\0") not in k:
            if pesquisa:
                return f"AVISO: {chave} é NÃO COMERCIAL ({n['licenca']}); liberado por --pesquisa. Só uso pessoal, nunca em vídeo de marca/anúncio."
            sair(f"BLOQUEADO: {chave} é não comercial ({n['licenca']}). Alternativa: {n['alternativa']}.\n"
                 f"Só se o usuário pedir explicitamente, para uso pessoal: repita com --pesquisa.", 4)
    for n in t["condicional"]:
        if n["padrao"] in k:
            return f"AVISO de licença ({n['licenca']}): {n['nota']}"
    return ""


# ---------- custo ----------
def custo_arq(projeto: Path) -> Path:
    return projeto / "plano" / "custo.json"


def _soma(c: dict) -> dict:
    c["total_estimado"] = round(sum(i["total"] for i in c["itens"] if not i["real"]), 4)
    c["total_real"] = round(sum(i["total"] for i in c["itens"] if i["real"]), 4)
    c["conferido_em"] = datetime.date.today().isoformat()
    return c


def ler_custo(projeto: Path) -> dict:
    c = ler_json(custo_arq(projeto), None) or {"moeda": "USD", "itens": []}
    c.setdefault("itens", [])
    return c


def registrar_custo(projeto: Path, servico: str, qtd: float, unidade: str, preco: float, real: bool):
    """Estimativa (real=False) substitui a anterior do mesmo serviço; gasto real (True) é novo item."""
    c = ler_custo(projeto)
    item = {"etapa": ETAPA, "servico": servico, "quantidade": round(qtd, 3), "unidade": unidade,
            "preco_unit": preco, "total": round(qtd * preco, 4), "real": real}
    if not real:
        c["itens"] = [i for i in c["itens"] if not (i["servico"] == servico and not i["real"])]
    c["itens"].append(item)
    gravar_json(custo_arq(projeto), _soma(c))
    return item


def estimativa_de(projeto: Path, servico: str):
    return next((i for i in ler_custo(projeto)["itens"] if i["servico"] == servico and not i["real"]), None)


def barrar_excesso(projeto: Path, novo_total: float, ok: bool):
    """Para se o gasto real passar de 1,5x o estimado aprovado."""
    c = _soma(ler_custo(projeto))
    if c["total_estimado"] > 0 and c["total_real"] + novo_total > 1.5 * c["total_estimado"] and not ok:
        sair(f"PARE: gasto real {c['total_real'] + novo_total:.2f} passaria de 1,5x o estimado "
             f"({c['total_estimado']:.2f}). Pergunte ao usuário; se ele aprovar, repita com --ok-excedente.", 3)


# ---------- HTTP (sem dependências) ----------
def http(metodo: str, url: str, headers: dict | None = None, corpo=None, timeout: int = 120, bruto: bool = False):
    dados = corpo if isinstance(corpo, (bytes, type(None))) else json.dumps(corpo).encode()
    h = {"User-Agent": "estudio-vfx/1", **(headers or {})}
    if isinstance(corpo, (dict, list)):
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=dados, method=metodo, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
    except urllib.error.HTTPError as e:
        sair(f"HTTP {e.code} em {metodo} {url.split('?')[0]}: {e.read()[:400].decode('utf-8', 'replace')}", 5)
    except Exception as e:
        sair(f"Falha de rede em {url.split('?')[0]}: {e}", 5)
    return b if bruto else (json.loads(b) if b else {})


def baixar(url: str, destino: Path):
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "estudio-vfx/1"})
    with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    tmp.replace(destino)
    return destino


def alpha_pack(masks: Path, original: Path, saida: Path, fps: float, formato: str = "webm", crf: int = 30,
               filtro_mascara: str = "", padrao: str = "%05d.png"):
    """Frames de máscara (cinza) + vídeo original -> vídeo com alpha. A máscara é esticada ao tamanho do original.
    webm = VP9 yuva420p (entra no Remotion); mov = ProRes 4444 (troca com editor)."""
    v = info_video(original)
    m = f"[1:v]scale={v['largura']}:{v['altura']}:flags=lanczos,format=gray" + (f",{filtro_mascara}" if filtro_mascara else "") + "[m]"
    ent = ["-i", original, "-framerate", f"{fps}", "-start_number", "0", "-i", masks / padrao]
    if formato == "mov":
        cmd = ["ffmpeg", "-y", "-v", "error", *ent, "-filter_complex", f"{m};[0:v]format=yuv444p[v];[v][m]alphamerge",
               "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-an", saida]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", *ent, "-filter_complex", f"{m};[0:v][m]alphamerge", "-c:v", "libvpx-vp9",
               "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", str(crf), "-row-mt", "1", "-cpu-used", "4",
               "-auto-alt-ref", "0", "-an", saida]
    rodar(cmd)


# ---------- apoio a scripts de modelo ----------
MP_URL = "https://storage.googleapis.com/mediapipe-models/"
MP_MODELOS = {
    "rosto-detector": "face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite",
    "rosto": "face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
    "pose": "pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
    "mao": "hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task",
}


def modelo_mediapipe(nome: str) -> Path:
    destino = MODELOS / Path(MP_MODELOS[nome]).name
    if not destino.exists():
        print(f"baixando modelo MediaPipe {destino.name} …", flush=True)
        baixar(MP_URL + MP_MODELOS[nome], destino)
    return destino


def extrair_quadros(video: Path, destino: Path, lado: int | None = None, fps: float | None = None, ini=None, fim=None,
                    ext: str = "png", inicio: int = 0) -> int:
    """Vídeo -> destino/%05d.<ext> a partir de 0. Devolve quantos quadros."""
    destino.mkdir(parents=True, exist_ok=True)
    v = info_video(video)
    vf = []
    if lado and max(v["largura"], v["altura"]) > lado:
        vf.append("scale=-2:%d" % lado if v["altura"] >= v["largura"] else "scale=%d:-2" % lado)
    if fps:
        vf.append(f"fps={fps}")
    cmd = ["ffmpeg", "-y", "-v", "error"] + (["-ss", str(ini)] if ini is not None else []) + \
          (["-t", str(fim - (ini or 0))] if fim is not None else []) + ["-i", video, "-an"] + \
          (["-vf", ",".join(vf)] if vf else []) + ["-start_number", str(inicio)] + \
          (["-q:v", "2"] if ext == "jpg" else []) + [destino / f"%05d.{ext}"]
    rodar(cmd)
    return len(list(destino.glob(f"*.{ext}")))


def faixa(txt: str):
    """'arquivo#ini-fim' -> (Path, ini, fim)."""
    arq, _, f = txt.partition("#")
    ini = fim = None
    if f:
        a, _, b = f.partition("-")
        ini, fim = float(a), (float(b) if b else None)
    return Path(arq), ini, fim
