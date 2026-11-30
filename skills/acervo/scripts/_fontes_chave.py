"""_fontes_chave.py: fontes que exigem chave grátis: Pexels, Pixabay, Unsplash, Freesound.
Parsers testados com respostas de exemplo da documentação (sem chave real); a chamada real fica a cargo do usuário."""
from __future__ import annotations

import urllib.parse as up

from _fontes import Fonte, item, registrar
from _util import ESTADO, ErroAcervo, get_json

ORIENT_PEXELS = {"vertical": "portrait", "horizontal": "landscape", "quadrado": "square"}


def escolhe_arquivo_video(arquivos, qualidade="hd"):
    """arquivos: [{url,w,h}]. hd = lado menor <= 1080 (o maior que couber); max = o maior; sd = lado menor <= 540."""
    lim = {"hd": 1080, "sd": 540, "max": 10 ** 6}.get(qualidade, 1080)
    ok = [a for a in arquivos if a["url"] and min(a["w"] or 0, a["h"] or 0) <= lim] or [a for a in arquivos if a["url"]]
    if not ok:
        return None
    return max(ok, key=lambda a: (min(a["w"] or 0, a["h"] or 0), a["w"] or 0))


def parse_pexels_foto(p, largura=2560):
    w, h = p.get("width", 0), p.get("height", 0)
    orig = (p.get("src") or {}).get("original", "")
    lado = ("w" if w >= h else "h") + "=%d" % min(largura, max(w, h) or largura)
    return item("pexels", p["id"], "imagem", p.get("alt") or "foto Pexels %s" % p["id"], p.get("photographer"), "Pexels License", "",
                p.get("url", ""), (p.get("src") or {}).get("medium", ""), w, h, 0,
                {"arquivos": [{"url": orig + "?auto=compress&cs=tinysrgb&" + lado if orig else "", "ext": ".jpg"}]},
                {"autor_url": p.get("photographer_url")})


def parse_pexels_video(v, qualidade="hd"):
    arqs = [{"url": a.get("link"), "w": a.get("width"), "h": a.get("height")} for a in v.get("video_files", [])
            if (a.get("file_type") or "video/mp4") == "video/mp4"]
    esc = escolhe_arquivo_video(arqs, qualidade) or {"url": "", "w": v.get("width"), "h": v.get("height")}
    u = v.get("user") or {}
    return item("pexels", v["id"], "video", "vídeo Pexels %s" % v["id"], u.get("name"), "Pexels License", "", v.get("url", ""),
                v.get("image", ""), esc["w"] or v.get("width"), esc["h"] or v.get("height"), v.get("duration"),
                {"arquivos": [{"url": esc["url"], "ext": ".mp4"}]}, {"autor_url": u.get("url")})


@registrar
class Pexels(Fonte):
    nome = "pexels"
    tipos = ("imagem", "video")
    chave = "PEXELS_API_KEY"
    chave_url = "https://www.pexels.com/api/ (grátis, na hora)"
    limites = "200 req/h e 20 000/mês; mostrar crédito e link quando possível"
    H = property(lambda self: {"Authorization": self.segredo()})

    def buscar(self, tipo, termos, f):
        q = {"query": termos, "per_page": min(max(f.n * 2, 10), 40)}
        if f.orientacao:
            q["orientation"] = ORIENT_PEXELS[f.orientacao]
        if tipo == "video":
            if f.min_duracao:
                q["min_duration"] = int(f.min_duracao)
            if f.max_duracao:
                q["max_duration"] = int(f.max_duracao)
            j = get_json("https://api.pexels.com/videos/search?" + up.urlencode(q), self.H)
            return [parse_pexels_video(v, f.qualidade) for v in j.get("videos", [])]
        j = get_json("https://api.pexels.com/v1/search?" + up.urlencode(q), self.H)
        return [parse_pexels_foto(p, f.largura) for p in j.get("photos", [])]

    def obter(self, tipo, id_, f):
        if tipo == "video":
            return parse_pexels_video(get_json("https://api.pexels.com/videos/videos/%s" % id_, self.H), f.qualidade)
        return parse_pexels_foto(get_json("https://api.pexels.com/v1/photos/%s" % id_, self.H), f.largura)


PB = "https://pixabay.com/api/"


def parse_pixabay_foto(h):
    tags = h.get("tags", "")
    return item("pixabay", h["id"], "imagem", tags.split(",")[0] or "foto Pixabay", h.get("user"), "Pixabay Content License", "",
                h.get("pageURL", ""), h.get("webformatURL") or h.get("previewURL", ""), h.get("imageWidth"), h.get("imageHeight"), 0,
                {"arquivos": [{"url": h.get("largeImageURL") or h.get("webformatURL", ""), "ext": ".jpg"}]}, {"tags": tags})


def parse_pixabay_video(h, qualidade="hd"):
    vs = h.get("videos") or {}
    arqs = [{"url": v.get("url"), "w": v.get("width"), "h": v.get("height")} for v in vs.values() if isinstance(v, dict)]
    esc = escolhe_arquivo_video(arqs, qualidade) or {"url": "", "w": 0, "h": 0}
    prev = next((v.get("thumbnail") for k in ("medium", "small", "tiny", "large") if (v := vs.get(k)) and v.get("thumbnail")), "")
    tags = h.get("tags", "")
    return item("pixabay", h["id"], "video", tags.split(",")[0] or "vídeo Pixabay", h.get("user"), "Pixabay Content License", "",
                h.get("pageURL", ""), prev, esc["w"], esc["h"], h.get("duration"),
                {"arquivos": [{"url": esc["url"], "ext": ".mp4"}]}, {"tags": tags})


@registrar
class Pixabay(Fonte):
    nome = "pixabay"
    tipos = ("imagem", "video")
    chave = "PIXABAY_API_KEY"
    chave_url = "https://pixabay.com/api/docs/ (grátis, exige login)"
    limites = "100 req/60 s; cache de 24 h obrigatório; sem download em massa; música e sfx do site NÃO têm API"

    def buscar(self, tipo, termos, f):
        q = {"key": self.segredo(), "q": termos, "per_page": min(max(f.n * 2, 10), 50), "safesearch": "true"}
        if tipo == "video":
            q["video_type"] = "all"
            return [parse_pixabay_video(h, f.qualidade) for h in get_json(PB + "videos/?" + up.urlencode(q)).get("hits", [])]
        q["image_type"] = "photo"
        if f.orientacao in ("vertical", "horizontal"):
            q["orientation"] = f.orientacao
        return [parse_pixabay_foto(h) for h in get_json(PB + "?" + up.urlencode(q)).get("hits", [])]

    def obter(self, tipo, id_, f):
        q = {"key": self.segredo(), "id": id_}
        j = get_json((PB + "videos/?" if tipo == "video" else PB + "?") + up.urlencode(q))
        if not j.get("hits"):
            raise ErroAcervo("pixabay: id %s não encontrado" % id_)
        return parse_pixabay_video(j["hits"][0], f.qualidade) if tipo == "video" else parse_pixabay_foto(j["hits"][0])


UN = "https://api.unsplash.com"


def parse_unsplash(p, largura=2560):
    u = p.get("user") or {}
    raw = (p.get("urls") or {}).get("raw", "")
    sep = "&" if "?" in raw else "?"
    return item("unsplash", p["id"], "imagem", p.get("description") or p.get("alt_description") or "foto Unsplash", u.get("name"),
                "Unsplash License", "", (p.get("links") or {}).get("html", ""), (p.get("urls") or {}).get("small", ""),
                p.get("width"), p.get("height"),  0,
                {"arquivos": [{"url": raw + sep + "w=%d&q=85&fm=jpg" % min(largura, p.get("width") or largura), "ext": ".jpg"}],
                 "rastrear": (p.get("links") or {}).get("download_location", "")},
                {"autor_url": (u.get("links") or {}).get("html", "")})


@registrar
class Unsplash(Fonte):
    nome = "unsplash"
    tipos = ("imagem",)
    chave = "UNSPLASH_ACCESS_KEY"
    chave_url = "https://unsplash.com/oauth/applications (app novo = modo demo, 50 req/h)"
    limites = "50 req/h (demo) ou 1000/h (produção); crédito ao fotógrafo e à Unsplash; avisar download (download_location)"
    H = property(lambda self: {"Authorization": "Client-ID " + self.segredo(), "Accept-Version": "v1"})

    def buscar(self, tipo, termos, f):
        q = {"query": termos, "per_page": min(max(f.n, 6), 30)}
        if f.orientacao:
            q["orientation"] = {"vertical": "portrait", "horizontal": "landscape", "quadrado": "squarish"}[f.orientacao]
        j = get_json(UN + "/search/photos?" + up.urlencode(q), self.H)
        return [parse_unsplash(p, f.largura) for p in j.get("results", [])]

    def obter(self, tipo, id_, f):
        return parse_unsplash(get_json("%s/photos/%s" % (UN, id_), self.H), f.largura)

    def antes_de_baixar(self, it):
        """Regra da API: avisar a Unsplash a cada download (GET em download_location)."""
        alvo = it["dl"].get("rastrear")
        if alvo and not ESTADO["simular"]:
            get_json(alvo, self.H, ttl=0)


FS = "https://freesound.org/apiv2"
FS_CAMPOS = "id,name,username,license,previews,duration,url,tags,images"
FS_LIC = {"comercial": 'license:("Creative Commons 0" OR "Attribution")', "cc0": 'license:"Creative Commons 0"'}


def parse_freesound(s, tipo):
    pv = s.get("previews") or {}
    url = pv.get("preview-hq-mp3") or pv.get("preview-lq-mp3") or ""
    im = s.get("images") or {}
    return item("freesound", s["id"], tipo, s.get("name"), s.get("username"), s.get("license", ""), "", s.get("url", ""),
                im.get("waveform_m") or "", 0, 0, s.get("duration"), {"arquivos": [{"url": url, "ext": ".mp3"}], "previa_mp3": True},
                {"tags": ", ".join((s.get("tags") or [])[:8])})


@registrar
class Freesound(Fonte):
    nome = "freesound"
    tipos = ("sfx", "musica")
    chave = "FREESOUND_API_KEY"
    chave_url = "https://freesound.org/apiv2/apply (grátis; conta necessária)"
    limites = "60 req/min e 2000/dia (30/min e 500/dia ao baixar); só CC0 e CC BY; token baixa a prévia mp3 128 kbps (original exige OAuth2)"
    H = property(lambda self: {"Authorization": "Token " + self.segredo()})

    def buscar(self, tipo, termos, f):
        filtro = [FS_LIC["cc0" if f.licenca == "cc0" else "comercial"]]
        if f.min_duracao or f.max_duracao:
            filtro.append("duration:[%s TO %s]" % (f.min_duracao or "*", f.max_duracao or "*"))
        elif tipo == "sfx":
            filtro.append("duration:[* TO 15]")
        else:
            filtro.append("duration:[30 TO *]")
        q = {"query": termos, "filter": " ".join(filtro), "fields": FS_CAMPOS, "page_size": min(max(f.n * 2, 10), 40), "sort": "rating_desc"}
        j = get_json(FS + "/search/text/?" + up.urlencode(q), self.H)
        return [parse_freesound(s, tipo) for s in j.get("results", [])]

    def obter(self, tipo, id_, f):
        return parse_freesound(get_json("%s/sounds/%s/?%s" % (FS, id_, up.urlencode({"fields": FS_CAMPOS})), self.H), tipo)
