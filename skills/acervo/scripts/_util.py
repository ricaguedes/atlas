"""_util.py: HTTP com cache, modo --simular, caminhos, ffmpeg. Só stdlib."""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

http.client._MAXLINE = 1 << 20  # ccMixter devolve cabeçalho gigante
UA = "estudio-acervo/1.0 (+skill acervo)"
CACHE = Path(os.environ.get("ACERVO_CACHE") or (Path.home() / ".cache" / "estudio" / "acervo"))
TTL = 24 * 3600  # Pixabay exige cache de 24 h; vale para todas as buscas
SECRETOS = ("authorization", "x-api-key")


class Simulado(Exception):
    """Levantada no 1º acesso à rede quando --simular está ligado."""


class ErroAcervo(Exception):
    pass


ESTADO = {"simular": False, "log": True}


def aviso(msg: str):
    print("aviso: " + msg, file=sys.stderr)


def slug(txt: str, maximo: int = 48) -> str:
    t = unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-").lower()
    return (t[:maximo].strip("-")) or "sem-nome"


def tira_html(txt: str) -> str:
    t = re.sub(r"<[^>]+>", "", txt or "")
    t = t.replace("&amp;", "&").replace("&quot;", '"').replace("&#039;", "'").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", t).strip()


def mascara(headers: dict) -> dict:
    return {k: ("***" if k.lower() in SECRETOS else v) for k, v in (headers or {}).items()}


def mascara_url(url: str) -> str:
    return re.sub(r"(?i)([?&](?:key|token|client_id|api_key)=)[^&]+", r"\1***", url)


def _req(url, headers=None, data=None, method=None):
    h = {"User-Agent": UA, "Accept": "application/json, */*"}
    h.update(headers or {})
    return urllib.request.Request(url, headers=h, data=data, method=method)


def _abrir(url, headers=None, data=None, method=None, timeout=60, tentativas=3):
    if ESTADO["simular"]:
        corpo = " corpo=" + data.decode()[:200] if data else ""
        print("[simular] %s %s headers=%s%s" % (method or ("POST" if data else "GET"), mascara_url(url), mascara(headers), corpo))
        raise Simulado()
    ultimo = None
    for i in range(tentativas):
        try:
            return urllib.request.urlopen(_req(url, headers, data, method), timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tentativas - 1:
                time.sleep(2 * (i + 1))
                ultimo = e
                continue
            detalhe = ""
            try:
                detalhe = e.read().decode("utf-8", "replace")[:200]
            except Exception:
                pass
            raise ErroAcervo("HTTP %s em %s %s" % (e.code, mascara_url(url)[:120], detalhe))
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            ultimo = e
            time.sleep(1 + i)
    raise ErroAcervo("sem rede/timeout em %s (%s)" % (mascara_url(url)[:120], ultimo))


def _chave_cache(url, headers, data):
    sem = {k: v for k, v in (headers or {}).items() if k.lower() not in SECRETOS}
    base = json.dumps([url, sem, data.decode() if data else ""], sort_keys=True)
    # chave de API não entra no hash: a mesma busca com outra chave reaproveita
    base = re.sub(r"([?&](?:key|token|client_id)=)[^&\"]+", r"\1", base, flags=re.I)
    return hashlib.sha256(base.encode()).hexdigest()[:40]


def get_json(url, headers=None, data=None, ttl=TTL):
    """GET/POST com cache em disco. data (bytes) => POST."""
    arq = CACHE / "http" / (_chave_cache(url, headers, data) + ".json")
    if arq.exists() and time.time() - arq.stat().st_mtime < ttl and not ESTADO["simular"]:
        return json.loads(arq.read_text(encoding="utf-8"))
    h = dict(headers or {})
    if data:
        h.setdefault("Content-Type", "application/json")
    with _abrir(url, h, data) as r:
        corpo = r.read()
    try:
        obj = json.loads(corpo.decode("utf-8"))
    except ValueError:
        raise ErroAcervo("resposta não é JSON em %s" % mascara_url(url)[:120])
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps(obj), encoding="utf-8")
    return obj


def get_texto(url, headers=None, ttl=TTL):
    arq = CACHE / "http" / (_chave_cache(url, headers, None) + ".txt")
    if arq.exists() and time.time() - arq.stat().st_mtime < ttl and not ESTADO["simular"]:
        return arq.read_text(encoding="utf-8")
    with _abrir(url, headers) as r:
        t = r.read().decode("utf-8", "replace")
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(t, encoding="utf-8")
    return t


def existe(url, headers=None) -> bool:
    """HEAD barato (licença de fonte do Google, por exemplo). Em --simular devolve False sem imprimir."""
    if ESTADO["simular"]:
        return False
    try:
        with urllib.request.urlopen(_req(url, headers, method="HEAD"), timeout=20):
            return True
    except Exception:
        return False


def baixar_arquivo(url, destino: Path, headers=None, cache=True) -> Path:
    """Baixa para destino (atômico). Reaproveita ~/.cache/estudio/acervo/dl/ pelo hash da URL."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    c = CACHE / "dl" / hashlib.sha256(url.encode()).hexdigest()[:40]
    if cache and c.exists() and c.stat().st_size > 0 and not ESTADO["simular"]:
        shutil.copyfile(c, destino)
        return destino
    tmp = destino.with_name(destino.name + ".part")
    with _abrir(url, headers, timeout=180) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    if tmp.stat().st_size == 0:
        tmp.unlink()
        raise ErroAcervo("download vazio: " + mascara_url(url)[:120])
    if cache:
        c.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tmp, c)
    tmp.replace(destino)
    return destino


def ffmpeg_bin() -> str:
    f = shutil.which("ffmpeg")
    if not f:
        raise ErroAcervo("ffmpeg não encontrado. mac: brew install ffmpeg | Windows: winget install Gyan.FFmpeg")
    return f


def ffmpeg(args: list, timeout=600):
    p = subprocess.run([ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y"] + [str(a) for a in args],
                       capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise ErroAcervo("ffmpeg falhou: " + p.stderr.strip()[-300:])


def duracao_s(txt) -> float:
    """'00:05:07' | '3:26' | '12' -> segundos."""
    try:
        partes = [float(x) for x in str(txt).split(":")]
    except ValueError:
        return 0.0
    s = 0.0
    for p in partes:
        s = s * 60 + p
    return s


def orientacao_de(l, a) -> str:
    if not l or not a:
        return ""
    return "vertical" if a > l * 1.05 else ("horizontal" if l > a * 1.05 else "quadrado")
