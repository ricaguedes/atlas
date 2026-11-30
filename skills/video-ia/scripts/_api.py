"""Rede (Gemini API, Interactions) e arquivos de saída. urllib, sem dependências."""
import base64
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

from _gem import BASE, ENDPOINT, tabela_precos

ARQUIVOS = BASE + "/files/"


def chave():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        sys.exit("erro: defina GEMINI_API_KEY (Google AI Studio > Get API key, projeto com faturamento). "
                 "Sem chave use --simular.")
    return k


def _cabecalhos(k):
    h = {"x-goog-api-key": k, "Content-Type": "application/json"}
    rev = os.environ.get("GEMINI_API_REVISION", tabela_precos().get("api_revision", ""))
    if rev:
        h["Api-Revision"] = rev
    return h


def _pedir(url, k, corpo=None, metodo=None, timeout=900, tentativas=4):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    for n in range(tentativas):
        req = urllib.request.Request(url, data=dados, headers=_cabecalhos(k), method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode(errors="replace")[:600]
            if e.code in (429, 503) and n < tentativas - 1:
                espera = 15 * 2 ** n
                print(f"  HTTP {e.code} (limite/ocupado); nova tentativa em {espera}s", file=sys.stderr)
                time.sleep(espera)
                continue
            raise RuntimeError(f"HTTP {e.code}: {detalhe}")


class Falhou(RuntimeError):
    """A geração terminou sem vídeo (failed, cancelled, bloqueio): não há o que retomar, pode gerar de novo."""


def criar(req, k, timeout=900):
    return _pedir(ENDPOINT, k, req, timeout=timeout)


def consultar(id_, k):
    """GET /interactions/{id}: estado de uma geração já criada (retomar não cria outra nem cobra de novo)."""
    return _pedir(f"{ENDPOINT}/{id_}", k, timeout=120)


def esperar_interacao(resp, k, limite_s=900):
    """Modo background: polling de GET /interactions/{id} até status final. Estourou o tempo: RuntimeError (a
    interação segue no servidor; o `.pendente.json` do clipe permite retomar)."""
    t0, passo_s = time.time(), max(0.2, min(5.0, limite_s / 10))
    while resp.get("status") == "in_progress":
        resp = consultar(resp["id"], k)
        if resp.get("status") != "in_progress":
            break
        if time.time() - t0 + passo_s > limite_s:
            raise RuntimeError(f"tempo esgotado esperando a interação {resp.get('id')} (ela continua no servidor)")
        time.sleep(passo_s)
    if resp.get("status") not in (None, "completed"):
        raise Falhou(f"geração terminou com status {resp.get('status')}: {json.dumps(resp)[:400]}")
    return resp


def cortes_de_cena(arquivo, limiar=0.35):
    """Segundos em que o ffmpeg acusa troca de cena (corte que ninguém pediu). None sem ffmpeg."""
    if not shutil.which("ffmpeg"):
        return None
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(arquivo), "-vf", f"select='gt(scene,{limiar})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [round(float(t), 2) for t in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def extrair(resp, tipo):
    """Acha a mídia na resposta REST: steps[].content[] (type video|image) com data (base64) ou uri."""
    for passo in resp.get("steps", []):
        for c in passo.get("content", []) or []:
            if c.get("type") == tipo and (c.get("data") or c.get("uri")):
                return c
    saida = resp.get(f"output_{tipo}")
    return saida if saida and (saida.get("data") or saida.get("uri")) else None


def baixar_midia(item, k, destino, limite_s=600):
    """Grava a mídia em destino. item = {'data': b64} ou {'uri': ...} (espera o arquivo ficar ACTIVE)."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if item.get("data"):
        destino.write_bytes(base64.b64decode(item["data"]))
        return
    uri = item["uri"]
    m = re.search(r"files/([^:/?]+)", uri)
    t0 = time.time()
    while m:
        estado = _pedir(ARQUIVOS + m.group(1), k, timeout=60).get("state", "ACTIVE")
        if estado == "ACTIVE":
            break
        if estado == "FAILED" or time.time() - t0 > limite_s:
            raise RuntimeError(f"arquivo {m.group(1)} em estado {estado}")
        time.sleep(5)
    # a chave só viaja para o host da API (nunca para uma URI de terceiros)
    cab = {"x-goog-api-key": k} if uri.startswith(BASE.split("/v1")[0]) else {}
    req = urllib.request.Request(uri, headers=cab)
    with urllib.request.urlopen(req, timeout=600) as r, open(destino, "wb") as f:
        shutil.copyfileobj(r, f)


def salvar_imagem(item, k, destino):
    """Salva imagem como PNG (converte com ffmpeg se a API devolver JPEG)."""
    destino = Path(destino)
    tmp = destino.with_suffix(".baixando")
    baixar_midia(item, k, tmp)
    if tmp.read_bytes()[:2] == b"\xff\xd8" and shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "mjpeg", "-i", str(tmp), "-f", "image2",
                        "-c:v", "png", str(destino)], check=True)
        tmp.unlink()
    else:
        os.replace(tmp, destino)


def placeholder_png(destino, prop, cor=(70, 70, 90)):
    """PNG sólido mínimo na proporção certa (modo --simular)."""
    w, h = {"9:16": (90, 160), "16:9": (160, 90)}.get(prop, (120, 120))
    linha = b"\x00" + bytes(cor) * w
    bruto = zlib.compress(linha * h)
    def bloco(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + bloco(b"IDAT", bruto) + bloco(b"IEND", b""))
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    Path(destino).write_bytes(png)


def placeholder_mp4(destino, prop, seg):
    """MP4 de teste (barras coloridas, sem áudio) na proporção e duração certas; usa ffmpeg se houver."""
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    tam = "360x640" if prop == "9:16" else "640x360"
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"testsrc2=s={tam}:r=30:d={seg}", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-an",
                        str(destino)], check=True)
    else:
        Path(destino).write_bytes(b"")
        print("  aviso: ffmpeg ausente; placeholder .mp4 vazio", file=sys.stderr)
