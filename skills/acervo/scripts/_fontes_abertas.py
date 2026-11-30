"""_fontes_abertas.py (1/2): fontes sem chave de áudio, imagem e vídeo: Openverse, Wikimedia Commons, ccMixter, Incompetech."""
from __future__ import annotations

import urllib.parse as up
from pathlib import Path

from _fontes import Fonte, Filtros, item, registrar
from _util import ErroAcervo, duracao_s, get_json, slug, tira_html

OV = "https://api.openverse.org/v1"
AUTOR_INCOMPETECH = "Kevin MacLeod"  # crédito exigido pela CC BY 4.0 do catálogo (incompetech.com)


def _ext(url: str, padrao: str) -> str:
    suf = Path(up.urlparse(url).path).suffix.lower()
    return suf if 1 < len(suf) <= 5 else padrao


def parse_openverse(r: dict, tipo: str) -> dict:
    audio = tipo in ("musica", "sfx")
    dur = (r.get("duration") or 0) / 1000.0
    ext = "." + (r.get("filetype") or "").lower() if r.get("filetype") else _ext(r.get("url", ""), ".mp3" if audio else ".jpg")
    return item("openverse", r["id"], tipo, r.get("title"), r.get("creator"), r.get("license", ""), r.get("license_version", ""),
                r.get("foreign_landing_url") or r.get("url", ""), r.get("thumbnail", ""), r.get("width"), r.get("height"), dur,
                {"arquivos": [{"url": r.get("url", ""), "ext": ext}]},
                {"origem": r.get("source") or r.get("provider"), "mature": r.get("mature")})


@registrar
class Openverse(Fonte):
    nome = "openverse"
    tipos = ("imagem", "musica", "sfx")
    limites = "anônimo 100/min e 1000/dia"

    def _q(self, tipo, termos, f):
        q = {"q": termos, "page_size": min(max(f.n * 2, 10), 20), "mature": "false"}
        if f.licenca == "cc0":
            q["license"] = "cc0,pdm"
        else:
            q["license_type"] = "commercial,modification"
        if tipo == "imagem" and f.orientacao:
            q["aspect_ratio"] = {"vertical": "tall", "horizontal": "wide", "quadrado": "square"}[f.orientacao]
        return q

    def buscar(self, tipo, termos, f):
        rota = "images" if tipo == "imagem" else "audio"
        j = get_json("%s/%s/?%s" % (OV, rota, up.urlencode(self._q(tipo, termos, f))))
        return [parse_openverse(r, tipo) for r in j.get("results", [])]

    def obter(self, tipo, id_, f):
        rota = "images" if tipo == "imagem" else "audio"
        return parse_openverse(get_json("%s/%s/%s/" % (OV, rota, id_)), tipo)


WM = "https://commons.wikimedia.org/w/api.php"
WM_TIPO = {"imagem": "bitmap", "video": "video", "musica": "audio", "sfx": "audio"}


def parse_wikimedia(p: dict, tipo: str) -> dict:
    ii = (p.get("imageinfo") or [{}])[0]
    m = ii.get("extmetadata") or {}
    v = lambda k: tira_html((m.get(k) or {}).get("value", ""))
    lic = v("LicenseShortName") or v("UsageTerms")
    restr = v("Restrictions")
    if restr or v("NonFree").lower() == "true":  # marca registrada, direitos de personalidade, não livre
        lic = "Somente editorial (restrições: %s)" % (restr or "conteúdo não livre")
    url_orig = ii.get("url", "")
    thumb = ii.get("thumburl", "")
    thumb = "" if "file-type-icons" in thumb else thumb  # ícone genérico de áudio não serve de prévia
    return item("wikimedia", p.get("pageid"), tipo, p.get("title", "").replace("File:", "").rsplit(".", 1)[0], v("Artist"),
                lic, "", ii.get("descriptionurl", ""), thumb, ii.get("width"), ii.get("height"), ii.get("duration"),
                {"arquivos": [{"url": url_orig.split("?")[0], "ext": _ext(url_orig.split("?")[0], ".jpg"),
                               "miniatura": ii.get("thumburl", "")}]},
                {"mime": ii.get("mime"), "restricoes": restr})


@registrar
class Wikimedia(Fonte):
    nome = "wikimedia"
    tipos = ("imagem", "video", "musica", "sfx")
    limites = "sem chave; UA identificado; ~200 req/s global, use com calma"

    def _base(self, f):
        return {"action": "query", "prop": "imageinfo", "format": "json", "iiprop": "url|size|extmetadata|mime",
                "iiurlwidth": 480 if f is None else 480}

    def buscar(self, tipo, termos, f):
        q = self._base(f)
        q.update({"generator": "search", "gsrnamespace": 6, "gsrlimit": min(max(f.n * 3, 10), 50),
                  "gsrsearch": "%s filetype:%s" % (termos, WM_TIPO[tipo])})
        j = get_json("%s?%s" % (WM, up.urlencode(q)))
        pags = sorted((j.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
        return [parse_wikimedia(p, tipo) for p in pags if p.get("imageinfo")
                and not p.get("title", "").startswith("File:LL-Q")]  # LL-Q = pronúncia de palavra (Lingua Libre), não efeito

    def obter(self, tipo, id_, f):
        q = self._base(f)
        q.update({"pageids": id_, "iiurlwidth": f.largura if tipo == "imagem" else 480})
        j = get_json("%s?%s" % (WM, up.urlencode(q)))
        pags = list(((j.get("query") or {}).get("pages") or {}).values())
        if not pags or not pags[0].get("imageinfo"):
            raise ErroAcervo("wikimedia: id %s não encontrado" % id_)
        it = parse_wikimedia(pags[0], tipo)
        a = it["dl"]["arquivos"][0]
        if tipo == "imagem" and it["largura"] > f.largura and a.get("miniatura"):
            a["url"] = a["miniatura"]  # reduzida para a largura pedida (evita arquivo de 80 MB)
            a["ext"] = _ext(a["url"], ".jpg")
        return it


CCM = "https://ccmixter.org/api/query"


def parse_ccmixter(r: dict) -> dict:
    arq = (r.get("files") or [{}])[0]
    return item("ccmixter", r["upload_id"], "musica", r.get("upload_name"), r.get("user_real_name") or r.get("user_name"),
                r.get("license_url") or r.get("license_name", ""), "", r.get("file_page_url", ""), "", 0, 0,
                duracao_s((arq.get("file_format_info") or {}).get("ps", 0)),
                {"arquivos": [{"url": arq.get("download_url", ""), "ext": "." + ((arq.get("file_format_info") or {}).get("default-ext") or "mp3"),
                               "headers": {"Referer": r.get("file_page_url", "https://ccmixter.org/")}}]},  # o servidor exige Referer do próprio site
                {"tags": (r.get("upload_tags") or "").strip(",")[:80]})


@registrar
class CcMixter(Fonte):
    nome = "ccmixter"
    tipos = ("musica",)
    limites = "sem chave; API pública ccHost; licença por faixa (NC e Sampling+ são filtrados)"

    def buscar(self, tipo, termos, f):
        q = {"f": "json", "search": termos, "search_type": "all", "limit": min(max(f.n * 3, 10), 50), "sort": "rank"}
        j = get_json("%s?%s" % (CCM, up.urlencode(q)))
        return [parse_ccmixter(r) for r in j if (r.get("files") or [{}])[0].get("download_url")]

    def obter(self, tipo, id_, f):
        j = get_json("%s?%s" % (CCM, up.urlencode({"f": "json", "ids": id_})))
        if not j:
            raise ErroAcervo("ccmixter: faixa %s não encontrada" % id_)
        return parse_ccmixter(j[0])


INC = "https://incompetech.com/music/royalty-free"


def parse_incompetech(p: dict, generos: dict) -> dict:
    nome = p.get("filename", "")
    stem = nome.rsplit(".", 1)[0]
    gen = generos.get(str(p.get("genre")), "")
    return item("incompetech", slug(stem, 60), "musica", p.get("title"), AUTOR_INCOMPETECH, "CC BY 4.0", "4.0",
                "%s/index.html?isrc=%s" % (INC, p.get("isrc", "")), "", 0, 0, duracao_s(p.get("length")),
                {"arquivos": [{"url": "%s/mp3-royaltyfree/%s" % (INC, up.quote(nome)), "ext": ".mp3"}]},
                {"bpm": p.get("bpm"), "genero": gen, "clima": p.get("feel"), "instrumentos": p.get("instruments")})


@registrar
class Incompetech(Fonte):
    nome = "incompetech"
    tipos = ("musica",)
    limites = "sem chave; catálogo JSON público; CC BY 4.0 (crédito obrigatório)"

    def _dados(self):
        pecas = get_json(INC + "/pieces.json")
        g = get_json(INC + "/genre.json")
        return pecas, {str(x["id"]): x["genre"] for x in g}

    def buscar(self, tipo, termos, f):
        pecas, gen = self._dados()
        toks = [t for t in termos.lower().split() if t]
        pontos = []
        for p in pecas:
            texto = " ".join(str(p.get(k) or "") for k in ("title", "description", "feel", "instruments")) + " " + gen.get(str(p.get("genre")), "")
            texto = texto.lower()
            n = sum(1 for t in toks if t in texto)
            if n or not toks:
                pontos.append((n, p))
        pontos.sort(key=lambda x: -x[0])
        return [parse_incompetech(p, gen) for _n, p in pontos[:max(f.n * 4, 20)]]

    def obter(self, tipo, id_, f):
        pecas, gen = self._dados()
        for p in pecas:
            if slug(p.get("filename", "").rsplit(".", 1)[0], 60) == id_:
                return parse_incompetech(p, gen)
        raise ErroAcervo("incompetech: faixa %s não encontrada" % id_)
