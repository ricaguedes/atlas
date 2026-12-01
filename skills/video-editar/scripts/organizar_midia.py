#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Organiza uma pasta de material bruto de vídeo antes da edição.

Uso:
  python3 organizar_midia.py <pasta>              # dry-run: só gera o plano
  python3 organizar_midia.py <pasta> --aplicar    # executa o plano (_organizacao/plano.csv)
  python3 organizar_midia.py <pasta> --desfazer   # reverte pelo log

Regras:
  - Nunca apaga arquivo. Nunca sobrescreve (colisão -> sufixo -2, -3...).
  - Duplicatas são só sinalizadas (coluna duplicata_de).
  - Ignora: _organizacao, remotion, saidas, proxies, plano, audio, elenco, gerado, node_modules e tudo que começa com ".".
  - Arquivos já organizados (padrão de nome dentro de brutos/<tipo>/) e tudo em marca/ ficam onde estão.

Compatível com Python 3.9+. Só stdlib + ffprobe (opcional) via subprocess.
"""
from __future__ import print_function

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

PASTA_ORG = "_organizacao"
IGNORAR_DIRS = {PASTA_ORG, "hf", "remotion", "saidas", "proxies", "node_modules", "plano", "audio", "elenco", "gerado"}  # pastas do contrato
ESTRUTURA = ["brutos/video", "brutos/audio", "brutos/imagem", "marca", "docs", "outros", "saidas"]

EXT_VIDEO = {"mp4", "mov", "m4v", "avi", "mkv", "webm", "mts", "m2ts", "3gp", "mpg", "mpeg", "wmv", "flv", "mxf"}
EXT_AUDIO = {"mp3", "wav", "m4a", "aac", "flac", "ogg", "opus", "aif", "aiff", "wma", "caf"}
EXT_IMAGEM = {"jpg", "jpeg", "png", "heic", "heif", "webp", "gif", "tif", "tiff", "bmp", "svg", "avif",
              "dng", "cr2", "cr3", "nef", "arw", "raf", "psd"}
EXT_FONTE = {"ttf", "otf", "woff", "woff2"}
EXT_DOCS = {"pdf", "doc", "docx", "txt", "md", "rtf", "pages", "key", "ppt", "pptx", "xls", "xlsx",
            "csv", "odt", "numbers", "srt", "vtt", "ass"}

PADRAO_ORGANIZADO = re.compile(r"^(video|audio|imagem)_(\d{3,})_")
CAMPOS_PLANO = ["id", "tipo", "acao", "origem", "destino", "tamanho_bytes", "duracao_s", "largura", "altura",
                "orientacao", "rotacao", "fps", "vfr", "codec", "tem_audio", "data_criacao", "fonte_data",
                "duplicata_de"]


# ---------------------------------------------------------------- utilidades

def slugify(nome, limite=40):
    # type: (str, int) -> str
    s = unicodedata.normalize("NFKD", nome)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > limite:
        corte = s[:limite]
        if "-" in corte and s[limite:limite + 1] not in ("", "-"):
            corte = corte.rsplit("-", 1)[0]
        s = corte.strip("-")
    return s or "sem-nome"


def classificar(ext):
    # type: (str) -> str
    e = ext.lower()
    if e in EXT_VIDEO:
        return "video"
    if e in EXT_AUDIO:
        return "audio"
    if e in EXT_IMAGEM:
        return "imagem"
    if e in EXT_FONTE:
        return "fonte"
    if e in EXT_DOCS:
        return "docs"
    return "outros"


_RE_DATA = re.compile(
    r"^(\d{4})[-:](\d{2})[-:](\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?$")


def parse_data(texto):
    # type: (Optional[str]) -> Optional[dt.datetime]
    """Aceita ISO (com Z, -0300, -03:00, frações) e EXIF (2024:05:01 10:00:00)."""
    if not texto:
        return None
    m = _RE_DATA.match(texto.strip())
    if not m:
        return None
    a, mes, d, h, mi, s, tz = m.groups()
    try:
        base = dt.datetime(int(a), int(mes), int(d), int(h), int(mi), int(s))
    except ValueError:
        return None
    if base.year < 1990:  # metadado lixo (1904/1970)
        return None
    if tz:
        if tz == "Z":
            off = dt.timedelta(0)
        else:
            sinal = -1 if tz[0] == "-" else 1
            hh, mm = int(tz[1:3]), int(tz[-2:])
            off = sinal * dt.timedelta(hours=hh, minutes=mm)
        base = base.replace(tzinfo=dt.timezone(off))
    else:
        base = base.astimezone()  # sem fuso = hora local
    return base


def data_do_arquivo(caminho):
    # type: (str) -> dt.datetime
    st = os.stat(caminho)
    ts = getattr(st, "st_birthtime", None) or st.st_mtime
    return dt.datetime.fromtimestamp(ts).astimezone()


def hash_rapido(caminho, tamanho):
    # type: (str, int) -> str
    mb = 1024 * 1024
    h = hashlib.sha1()
    with open(caminho, "rb") as f:
        h.update(f.read(mb))
        if tamanho > mb:
            f.seek(max(tamanho - mb, mb))
            h.update(f.read(mb))
    return "%d-%s" % (tamanho, h.hexdigest())


def fracao(txt):
    # type: (Optional[str]) -> Optional[float]
    if not txt or txt in ("0/0", "N/A"):
        return None
    try:
        if "/" in txt:
            n, d = txt.split("/", 1)
            return float(n) / float(d) if float(d) else None
        return float(txt)
    except ValueError:
        return None


# ---------------------------------------------------------------- EXIF (JPEG)

def exif_jpeg(caminho):
    # type: (str) -> Dict[str, Any]
    """Lê orientação (0x0112) e DateTimeOriginal/DateTime de JPEG. Só stdlib."""
    out = {}  # type: Dict[str, Any]
    try:
        with open(caminho, "rb") as f:
            dados = f.read(256 * 1024)
    except OSError:
        return out
    if dados[:2] != b"\xff\xd8":
        return out
    i = 2
    while i + 4 <= len(dados):
        if dados[i] != 0xFF:
            break
        marcador = dados[i + 1]
        tam = struct.unpack(">H", dados[i + 2:i + 4])[0]
        if marcador == 0xE1 and dados[i + 4:i + 10] == b"Exif\x00\x00":
            tiff = dados[i + 10:i + 2 + tam]
            try:
                out.update(_ler_tiff(tiff))
            except (struct.error, IndexError, ValueError):
                pass
            break
        if marcador == 0xDA:  # início dos dados da imagem
            break
        i += 2 + tam
    return out


def _ler_tiff(t):
    # type: (bytes) -> Dict[str, Any]
    end = "<" if t[:2] == b"II" else ">"
    res = {}  # type: Dict[str, Any]

    def ler_ifd(off):
        # type: (int) -> Dict[int, Any]
        tags = {}  # type: Dict[int, Any]
        n = struct.unpack(end + "H", t[off:off + 2])[0]
        for k in range(n):
            e = off + 2 + k * 12
            tag, tipo, cnt = struct.unpack(end + "HHI", t[e:e + 8])
            val = t[e + 8:e + 12]
            if tipo == 3:  # SHORT
                tags[tag] = struct.unpack(end + "H", val[:2])[0]
            elif tipo == 4:  # LONG
                tags[tag] = struct.unpack(end + "I", val)[0]
            elif tipo == 2:  # ASCII
                if cnt <= 4:
                    raw = val[:cnt]
                else:
                    p = struct.unpack(end + "I", val)[0]
                    raw = t[p:p + cnt]
                tags[tag] = raw.split(b"\x00")[0].decode("ascii", "ignore")
        return tags

    ifd0 = ler_ifd(struct.unpack(end + "I", t[4:8])[0])
    if 0x0112 in ifd0:
        res["orientacao_exif"] = ifd0[0x0112]
    data = None
    if 0x8769 in ifd0:
        exif = ler_ifd(ifd0[0x8769])
        data = exif.get(0x9003) or exif.get(0x9004)
    res["data_exif"] = data or ifd0.get(0x0132)
    return res


# ---------------------------------------------------------------- ffprobe

def tem_ffprobe():
    # type: () -> bool
    return shutil.which("ffprobe") is not None


def ffprobe(caminho):
    # type: (str) -> Optional[Dict[str, Any]]
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", caminho],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout.decode("utf-8", "replace"))
    except ValueError:
        return None


def rotacao_stream(s):
    # type: (Dict[str, Any]) -> int
    rot = 0
    tags = s.get("tags") or {}
    if "rotate" in tags:
        try:
            rot = int(float(tags["rotate"]))
        except ValueError:
            pass
    for sd in s.get("side_data_list") or []:
        if "rotation" in sd:
            try:
                rot = int(float(sd["rotation"]))
            except (TypeError, ValueError):
                pass
    return rot


def sips_dimensoes(caminho):
    # type: (str) -> Tuple[Optional[int], Optional[int]]
    if sys.platform != "darwin" or not shutil.which("sips"):
        return None, None
    try:
        r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", caminho],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None, None
    txt = r.stdout.decode("utf-8", "replace")
    w = re.search(r"pixelWidth:\s*(\d+)", txt)
    h = re.search(r"pixelHeight:\s*(\d+)", txt)
    return (int(w.group(1)) if w else None, int(h.group(1)) if h else None)


def metadados(caminho, tipo, usar_ffprobe):
    # type: (str, str, bool) -> Dict[str, Any]
    m = {"duracao_s": None, "largura": None, "altura": None, "rotacao": 0, "fps": None, "vfr": "",
         "codec": "", "tem_audio": "", "data": None, "fonte_data": ""}  # type: Dict[str, Any]
    data_meta = None  # type: Optional[dt.datetime]

    if usar_ffprobe and tipo in ("video", "audio", "imagem"):
        info = ffprobe(caminho)
        if info:
            fmt = info.get("format") or {}
            streams = info.get("streams") or []
            vid = next((s for s in streams if s.get("codec_type") == "video"
                        and not (s.get("disposition") or {}).get("attached_pic")), None)
            aud = next((s for s in streams if s.get("codec_type") == "audio"), None)
            dur = fracao(fmt.get("duration"))
            if tipo != "imagem":
                m["duracao_s"] = dur
            if vid:
                m["largura"] = vid.get("width")
                m["altura"] = vid.get("height")
                m["rotacao"] = rotacao_stream(vid)
                m["codec"] = vid.get("codec_name", "")
                if tipo == "video":
                    r_fps = fracao(vid.get("r_frame_rate"))
                    a_fps = fracao(vid.get("avg_frame_rate"))
                    fps = a_fps or r_fps
                    m["fps"] = round(fps, 3) if fps else None
                    if r_fps and a_fps and abs(r_fps - a_fps) > 0.5:
                        m["vfr"] = "sim"
            elif aud:
                m["codec"] = aud.get("codec_name", "")
            if tipo == "video":
                m["tem_audio"] = "sim" if aud else "nao"
            tags = {}  # type: Dict[str, str]
            for fonte in [fmt.get("tags") or {}] + [s.get("tags") or {} for s in streams]:
                for k, v in fonte.items():
                    tags.setdefault(k.lower(), v)
            data_meta = parse_data(tags.get("com.apple.quicktime.creationdate")) or \
                parse_data(tags.get("creation_time")) or parse_data(tags.get("date"))

    if tipo == "imagem" and caminho.lower().endswith((".jpg", ".jpeg")):
        ex = exif_jpeg(caminho)
        ori = ex.get("orientacao_exif")
        if ori in (5, 6, 7, 8):  # celular: imagem gravada deitada, exibida em pé
            m["rotacao"] = 90
        if not data_meta:
            data_meta = parse_data(ex.get("data_exif"))

    if tipo == "imagem" and not m["largura"]:
        w, h = sips_dimensoes(caminho)
        m["largura"], m["altura"] = w, h

    if data_meta:
        m["data"], m["fonte_data"] = data_meta, "metadado"
    else:
        m["data"], m["fonte_data"] = data_do_arquivo(caminho), "arquivo"
    return m


def orientacao(m):
    # type: (Dict[str, Any]) -> str
    w, h = m.get("largura"), m.get("altura")
    if not w or not h:
        return "indef"
    if abs(int(m.get("rotacao") or 0)) % 180 == 90:
        w, h = h, w
    if abs(w - h) <= 0.02 * max(w, h):
        return "quadrado"
    return "vertical" if h > w else "horizontal"


# ---------------------------------------------------------------- varredura e plano

def varrer(raiz):
    # type: (str) -> List[str]
    arquivos = []
    for dirpath, dirnames, filenames in os.walk(raiz):
        rel = os.path.relpath(dirpath, raiz)
        if rel == ".":
            dirnames[:] = [d for d in dirnames if d not in IGNORAR_DIRS and not d.startswith(".")]
        else:
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "node_modules"]
        for fn in filenames:
            if fn.startswith("."):
                continue
            p = os.path.join(dirpath, fn)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            arquivos.append(os.path.relpath(p, raiz))
    return sorted(arquivos)


def manter_no_lugar(rel, tipo):
    # type: (str, str) -> bool
    partes = rel.replace("\\", "/").split("/")
    if partes[0] == "marca":
        return True
    if len(partes) == 3 and partes[0] == "brutos" and partes[1] == tipo and PADRAO_ORGANIZADO.match(partes[2]):
        return True
    if len(partes) == 2 and partes[0] in ("docs", "outros") and partes[0] == tipo:
        return True
    return False


def nome_destino(item, numero):
    # type: (Dict[str, Any], int) -> str
    tipo, ext, slug = item["tipo"], item["ext"], item["slug"]
    ori = item["orientacao"]
    dur = item["duracao_s"]
    dur_txt = ("%ds" % max(1, int(round(dur)))) if dur else None
    num = "%03d" % numero
    if tipo == "video":
        partes = ["video", num, ori] + ([dur_txt] if dur_txt else []) + [slug]
        return "brutos/video/" + "_".join(partes) + ext
    if tipo == "audio":
        partes = ["audio", num] + ([dur_txt] if dur_txt else []) + [slug]
        return "brutos/audio/" + "_".join(partes) + ext
    if tipo == "imagem":
        return "brutos/imagem/" + "_".join(["imagem", num, ori, slug]) + ext
    if tipo == "fonte":
        return "marca/" + item["nome_original"]  # nome de fonte fica como veio
    return "%s/%s%s" % (tipo, slug, ext)  # docs / outros


def unico(destino, ocupados):
    # type: (str, set) -> str
    if destino.lower() not in ocupados:
        return destino
    base, ext = os.path.splitext(destino)
    n = 2
    while ("%s-%d%s" % (base, n, ext)).lower() in ocupados:
        n += 1
    return "%s-%d%s" % (base, n, ext)


def montar_plano(raiz):
    # type: (str) -> List[Dict[str, Any]]
    usar_ff = tem_ffprobe()
    if not usar_ff:
        print("AVISO: ffprobe não encontrado. Seguindo só com extensão e data do arquivo "
              "(sem duração/orientação). Instale: mac `brew install ffmpeg` | Windows `winget install Gyan.FFmpeg`.")
    arquivos = varrer(raiz)
    itens = []  # type: List[Dict[str, Any]]
    for rel in arquivos:
        p = os.path.join(raiz, rel)
        nome = os.path.basename(rel)
        stem, ext = os.path.splitext(nome)
        tipo = classificar(ext.lstrip("."))
        m = metadados(p, tipo, usar_ff)
        tam = os.path.getsize(p)
        item = {
            "origem": rel.replace("\\", "/"), "nome_original": nome, "ext": ext.lower(), "tipo": tipo,
            "slug": slugify(stem), "tamanho_bytes": tam, "hash": hash_rapido(p, tam),
        }
        item.update(m)
        item["orientacao"] = orientacao(m) if tipo in ("video", "imagem") else ""
        item["manter"] = manter_no_lugar(item["origem"], tipo)
        itens.append(item)

    # duplicatas: mesmo tamanho + sha1 do 1º e último MB. O mais antigo é o "original".
    grupos = {}  # type: Dict[str, List[Dict[str, Any]]]
    for it in itens:
        grupos.setdefault(it["hash"], []).append(it)

    # numeração: continua a partir do maior número já organizado de cada tipo
    proximo = {"video": 1, "audio": 1, "imagem": 1}
    for it in itens:
        if it["manter"] and it["tipo"] in proximo:
            mm = PADRAO_ORGANIZADO.match(os.path.basename(it["origem"]))
            if mm:
                proximo[it["tipo"]] = max(proximo[it["tipo"]], int(mm.group(2)) + 1)

    ocupados = set(it["origem"].lower() for it in itens if it["manter"])
    itens.sort(key=lambda x: (x["data"], x["origem"]))
    for it in itens:
        if it["manter"]:
            it["destino"], it["acao"] = it["origem"], "manter"
            continue
        numero = 0
        if it["tipo"] in proximo:
            numero = proximo[it["tipo"]]
            proximo[it["tipo"]] += 1
        destino = unico(nome_destino(it, numero), ocupados)
        ocupados.add(destino.lower())
        it["destino"] = destino
        it["acao"] = "manter" if destino == it["origem"] else "mover"

    for grupo in grupos.values():
        if len(grupo) > 1:
            grupo.sort(key=lambda x: (x["data"], x["origem"]))
            for dup in grupo[1:]:
                dup["duplicata_de"] = grupo[0]["destino"]

    for n, it in enumerate(itens, 1):
        it["id"] = n
    return itens


# ---------------------------------------------------------------- saídas

def fmt_dur(s):
    # type: (Optional[float]) -> str
    if not s:
        return ""
    s = int(round(s))
    return "%d:%02d" % (s // 60, s % 60)


def fmt_tam(b):
    # type: (int) -> str
    for un in ("B", "KB", "MB", "GB"):
        if b < 1024 or un == "GB":
            return ("%.0f %s" % (b, un)) if un == "B" else ("%.1f %s" % (b, un))
        b = b / 1024.0
    return str(b)


def linha_plano(it):
    # type: (Dict[str, Any]) -> Dict[str, Any]
    return {
        "id": it["id"], "tipo": it["tipo"], "acao": it["acao"], "origem": it["origem"], "destino": it["destino"],
        "tamanho_bytes": it["tamanho_bytes"],
        "duracao_s": ("%.2f" % it["duracao_s"]) if it.get("duracao_s") else "",
        "largura": it.get("largura") or "", "altura": it.get("altura") or "",
        "orientacao": it.get("orientacao", ""), "rotacao": it.get("rotacao") or 0,
        "fps": it.get("fps") or "", "vfr": it.get("vfr", ""), "codec": it.get("codec", ""),
        "tem_audio": it.get("tem_audio", ""),
        "data_criacao": it["data"].isoformat(timespec="seconds"), "fonte_data": it["fonte_data"],
        "duplicata_de": it.get("duplicata_de", ""),
    }


def descricoes_existentes(caminho_md):
    # type: (str) -> Dict[str, Tuple[str, str]]
    """Preserva as colunas 'o que tem' e 'uso no vídeo' já preenchidas (aceita inventário antigo sem 'uso')."""
    res = {}  # type: Dict[str, Tuple[str, str]]
    if not os.path.exists(caminho_md):
        return res
    i_tem, i_uso = -1, None
    with open(caminho_md, encoding="utf-8") as f:
        for ln in f:
            cols = [c.strip() for c in ln.strip().strip("|").split("|")]
            if ln.startswith("| id"):
                i_tem = cols.index("o que tem") if "o que tem" in cols else -1
                i_uso = cols.index("uso no vídeo") if "uso no vídeo" in cols else None
                continue
            if not ln.startswith("| ") or ln.startswith("|--") or len(cols) < 2:
                continue
            tem = cols[i_tem] if -len(cols) <= i_tem < len(cols) else ""
            uso = cols[i_uso] if i_uso is not None and i_uso < len(cols) else ""
            if tem or uso:
                res[cols[1].strip("`")] = (tem, uso)
    return res


def escrever_saidas(raiz, itens):
    # type: (str, List[Dict[str, Any]]) -> None
    org = os.path.join(raiz, PASTA_ORG)
    os.makedirs(org, exist_ok=True)
    linhas = [linha_plano(it) for it in itens]

    with open(os.path.join(org, "plano.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_PLANO)
        w.writeheader()
        w.writerows(linhas)

    resumo = resumo_contagem(itens)
    with open(os.path.join(org, "inventario.json"), "w", encoding="utf-8") as f:
        json.dump({"pasta": os.path.abspath(raiz), "gerado_em": dt.datetime.now().astimezone().isoformat(
            timespec="seconds"), "resumo": resumo, "arquivos": linhas}, f, ensure_ascii=False, indent=2)

    md_path = os.path.join(org, "inventario.md")
    antigas = descricoes_existentes(md_path)
    out = ["# Inventário — %s" % os.path.basename(os.path.abspath(raiz)), "",
           "Gerado em %s. Depois de assistir/ver cada mídia, preencha **o que tem** e **uso no vídeo** (plano/função: gancho, apoio, fundo, trilha, logo, referência, descartar)." %
           dt.datetime.now().strftime("%d/%m/%Y %H:%M"), "",
           "Resumo: " + ", ".join("%s %d" % (k, v) for k, v in resumo.items() if v), "",
           "| id | arquivo (novo) | tipo | orient. | duração | resolução | fps | codec | data | origem | dup. de | o que tem | uso no vídeo |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for it, ln in zip(itens, linhas):
        res = ("%sx%s" % (ln["largura"], ln["altura"])) if ln["largura"] else ""
        if ln["rotacao"]:
            res += " (rot %s)" % ln["rotacao"]
        fps = str(ln["fps"]) + (" VFR" if ln["vfr"] else "") if ln["fps"] else ""
        desc, uso = antigas.get(ln["destino"], ("", ""))
        out.append("| %s | `%s` | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            ln["id"], ln["destino"], ln["tipo"], ln["orientacao"], fmt_dur(it.get("duracao_s")), res, fps,
            ln["codec"], it["data"].strftime("%d/%m/%Y %H:%M"), ln["origem"].replace("|", "\\|"),
            ln["duplicata_de"], desc, uso))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def resumo_contagem(itens):
    # type: (List[Dict[str, Any]]) -> Dict[str, int]
    r = {"video": 0, "audio": 0, "imagem": 0, "fonte": 0, "docs": 0, "outros": 0}
    for it in itens:
        r[it["tipo"]] = r.get(it["tipo"], 0) + 1
    r["mover"] = sum(1 for it in itens if it["acao"] == "mover")
    r["manter"] = sum(1 for it in itens if it["acao"] == "manter")
    r["duplicatas"] = sum(1 for it in itens if it.get("duplicata_de"))
    return r


def imprimir_resumo(itens):
    # type: (List[Dict[str, Any]]) -> None
    r = resumo_contagem(itens)
    total = sum(it["tamanho_bytes"] for it in itens)
    dur_v = sum(it.get("duracao_s") or 0 for it in itens if it["tipo"] == "video")
    print("Arquivos: %d (%s) | vídeo %d (%s no total) | áudio %d | imagem %d | fonte %d | docs %d | outros %d" % (
        len(itens), fmt_tam(total), r["video"], fmt_dur(dur_v) or "0:00", r["audio"], r["imagem"], r["fonte"],
        r["docs"], r["outros"]))
    print("Ações: mover %d | manter %d | duplicatas sinalizadas %d" % (r["mover"], r["manter"], r["duplicatas"]))
    for it in itens:
        if it["acao"] == "mover":
            extra = ("  [DUPLICATA de %s]" % it["duplicata_de"]) if it.get("duplicata_de") else ""
            print("  %s  ->  %s%s" % (it["origem"], it["destino"], extra))
    vfr = [it["destino"] for it in itens if it.get("vfr")]
    hevc = [it["destino"] for it in itens if it["tipo"] == "video" and it.get("codec") in ("hevc", "h265", "prores")]
    if hevc or vfr:
        print("Atenção (gerar proxy H.264 CFR antes do Remotion): " + ", ".join(sorted(set(hevc + vfr))))


# ---------------------------------------------------------------- aplicar / desfazer

def remover_vazias(raiz, pastas, protegidas=None):
    # type: (str, set, Optional[set]) -> None
    """Remove pastas que ficaram 100% vazias (sobe até a raiz). Pasta com qualquer arquivo, mesmo
    oculto (.DS_Store), fica — o script nunca apaga arquivo."""
    raiz_abs = os.path.abspath(raiz)
    prot = set(os.path.abspath(os.path.join(raiz, x)) for x in (protegidas or set()))
    prot.add(os.path.abspath(os.path.join(raiz, PASTA_ORG)))
    for d in sorted(pastas, key=lambda x: -len(x)):
        atual = os.path.abspath(d)
        while atual.startswith(raiz_abs + os.sep) and os.path.isdir(atual) and atual not in prot:
            if os.listdir(atual):
                break
            os.rmdir(atual)
            atual = os.path.dirname(atual)


def mover_sem_sobrescrever(src, dst):
    # type: (str, str) -> str
    base, ext = os.path.splitext(dst)
    n = 2
    while os.path.exists(dst):
        dst = "%s-%d%s" % (base, n, ext)
        n += 1
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(src, dst)
    return dst


def aplicar(raiz):
    # type: (str) -> int
    org = os.path.join(raiz, PASTA_ORG)
    plano = os.path.join(org, "plano.csv")
    if not os.path.exists(plano):
        print("ERRO: %s não existe. Rode primeiro sem --aplicar (dry-run) e confirme o plano." % plano)
        return 2
    with open(plano, encoding="utf-8") as f:
        linhas = [ln for ln in csv.DictReader(f) if ln["acao"] == "mover"]
    log_path = os.path.join(org, "log-renomeacao.csv")
    novo = not os.path.exists(log_path)
    lote = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    criadas_antes = set(e for e in ESTRUTURA if os.path.isdir(os.path.join(raiz, e)))
    pastas_origem = set()
    movidos = pulados = 0
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if novo:
            w.writerow(["lote", "origem", "destino"])
        for e in ESTRUTURA:
            os.makedirs(os.path.join(raiz, e), exist_ok=True)
        for ln in linhas:
            src = os.path.join(raiz, ln["origem"])
            if not os.path.isfile(src):
                print("  pulado (origem não existe mais): %s" % ln["origem"])
                pulados += 1
                continue
            dst = mover_sem_sobrescrever(src, os.path.join(raiz, ln["destino"]))
            rel_dst = os.path.relpath(dst, raiz).replace("\\", "/")
            w.writerow([lote, ln["origem"], rel_dst])
            f.flush()
            pastas_origem.add(os.path.dirname(src))
            movidos += 1
    # marca pastas da estrutura criadas agora (para o desfazer poder removê-las se ficarem vazias)
    with open(os.path.join(org, "estrutura-criada.txt"), "a", encoding="utf-8") as f:
        for e in ESTRUTURA:
            if e not in criadas_antes:
                f.write(e + "\n")
    protegidas = set(ESTRUTURA) | set(["brutos"])
    remover_vazias(raiz, pastas_origem, protegidas)
    print("Aplicado: %d movidos, %d pulados. Log: %s" % (movidos, pulados, log_path))
    return 0


def desfazer(raiz):
    # type: (str) -> int
    org = os.path.join(raiz, PASTA_ORG)
    log_path = os.path.join(org, "log-renomeacao.csv")
    if not os.path.exists(log_path):
        print("ERRO: não há log para desfazer (%s)." % log_path)
        return 2
    with open(log_path, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    pastas = set()
    voltaram = problemas = 0
    for ln in reversed(linhas):
        src = os.path.join(raiz, ln["destino"])
        dst = os.path.join(raiz, ln["origem"])
        if not os.path.isfile(src):
            print("  não encontrado (já desfeito?): %s" % ln["destino"])
            problemas += 1
            continue
        if os.path.exists(dst):
            print("  NÃO revertido, já existe arquivo em: %s" % ln["origem"])
            problemas += 1
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        pastas.add(os.path.dirname(src))
        voltaram += 1
    est = os.path.join(org, "estrutura-criada.txt")
    criadas = set()  # type: set
    if os.path.exists(est):
        with open(est, encoding="utf-8") as f:
            criadas = set(f.read().split())
        for e in criadas:
            pastas.add(os.path.join(raiz, e))
        os.rename(est, est.replace(".txt", "-desfeito-%s.txt" % dt.datetime.now().strftime("%Y%m%d-%H%M%S")))
    # pastas da estrutura que já existiam antes do --aplicar ficam
    protegidas = set(e for e in ESTRUTURA if e not in criadas)
    if any(e.startswith("brutos/") for e in protegidas):
        protegidas.add("brutos")
    remover_vazias(raiz, pastas, protegidas)
    os.rename(log_path, os.path.join(org, "log-renomeacao-desfeito-%s.csv" %
                                     dt.datetime.now().strftime("%Y%m%d-%H%M%S")))
    print("Desfeito: %d arquivos voltaram, %d problemas. Log arquivado em %s/." % (voltaram, problemas, PASTA_ORG))
    return 0 if problemas == 0 else 1


# ---------------------------------------------------------------- main

def main(argv=None):
    # type: (Optional[List[str]]) -> int
    ap = argparse.ArgumentParser(description="Organiza pasta de mídia para edição de vídeo (dry-run por padrão).")
    ap.add_argument("pasta")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--aplicar", action="store_true", help="executa _organizacao/plano.csv")
    g.add_argument("--desfazer", action="store_true", help="reverte pelo _organizacao/log-renomeacao.csv")
    a = ap.parse_args(argv)
    raiz = os.path.abspath(os.path.expanduser(a.pasta))
    if not os.path.isdir(raiz):
        print("ERRO: pasta não existe: %s" % raiz)
        return 2
    if a.aplicar:
        return aplicar(raiz)
    if a.desfazer:
        return desfazer(raiz)
    itens = montar_plano(raiz)
    escrever_saidas(raiz, itens)
    imprimir_resumo(itens)
    print("\nDRY-RUN: nada foi movido. Plano em %s/plano.csv e inventário em %s/inventario.md" % (
        PASTA_ORG, PASTA_ORG))
    print("Confirme com o usuário e rode de novo com --aplicar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
