"""_fontes_assets.py (2/2): 3D, texturas, HDRI, Lottie, ícones e fontes: Poly Haven, ambientCG, Sketchfab, LottieFiles, Iconify, Google Fonts."""
from __future__ import annotations

import json
import os
import re
import urllib.parse as up

from _fontes import Fonte, Filtros, item, registrar
from _util import ESTADO, ErroAcervo, Simulado, existe, get_json, get_texto, slug

PH = "https://api.polyhaven.com"
PH_T = {"hdri": "hdris", "texturas": "textures", "3d": "models"}
MAPAS_TEX = ("Diffuse", "nor_gl", "Rough", "AO", "Displacement", "Metal", "arm")


def pontua(toks, texto):
    t = texto.lower()
    return sum(1 for x in toks if x in t)


def escolhe_res(disp, pedido, padrao):
    """Resolução ('1k'..'16k'): a pedida; se não houver, a maior abaixo; senão a menor."""
    num = lambda r: int(re.sub(r"\D", "", str(r)) or 0)
    ordem = sorted(disp, key=num)
    alvo = num(pedido or padrao)
    if not ordem:
        raise ErroAcervo("sem resoluções disponíveis")
    abaixo = [r for r in ordem if num(r) <= alvo]
    return next((r for r in ordem if num(r) == alvo), (abaixo[-1] if abaixo else ordem[0]))


def parse_polyhaven(slug_, d, tipo):
    return item("polyhaven", slug_, tipo, d.get("name", slug_), ", ".join((d.get("authors") or {}).keys()), "CC0", "",
                "https://polyhaven.com/a/" + slug_, d.get("thumbnail_url", ""), 0, 0, 0, None,
                {"max_resolucao": d.get("max_resolution"), "categorias": d.get("categories") or []})


def dl_polyhaven(id_, tipo, arqs: dict, res_pedida):
    if tipo == "hdri":
        mapa = arqs.get("hdri") or {}
        res = escolhe_res(mapa.keys(), res_pedida, "2k")
        fmt = "hdr" if "hdr" in mapa[res] else "exr"
        return {"arquivos": [{"url": mapa[res][fmt]["url"], "ext": "." + fmt}], "sufixo": "_" + res}
    if tipo == "texturas":
        lista = []
        base = arqs.get("Diffuse") or {}
        res = escolhe_res(base.keys(), res_pedida, "2k")
        for m in MAPAS_TEX:
            fm = (arqs.get(m) or {}).get(res) or {}
            fmt = "jpg" if "jpg" in fm else ("png" if "png" in fm else "")
            if fmt:
                lista.append({"url": fm[fmt]["url"], "nome": "%s.%s" % (m, fmt)})
        return {"pasta": True, "arquivos": lista, "sufixo": "_" + res}
    mapa = arqs.get("gltf") or {}
    res = escolhe_res(mapa.keys(), res_pedida, "1k")
    g = mapa[res]["gltf"]
    lista = [{"url": g["url"], "nome": id_ + ".gltf"}]
    lista += [{"url": v["url"], "nome": k} for k, v in (g.get("include") or {}).items()]
    return {"pasta": True, "arquivos": lista, "sufixo": "_" + res}


@registrar
class PolyHaven(Fonte):
    nome = "polyhaven"
    tipos = ("hdri", "texturas", "3d")
    limites = "sem chave; CC0; UA identificado"

    def buscar(self, tipo, termos, f):
        j = get_json("%s/assets?t=%s" % (PH, PH_T[tipo]))
        toks = [t for t in termos.lower().split() if t]
        pts = []
        for k, d in j.items():
            texto = " ".join([d.get("name", ""), " ".join(d.get("tags") or []), " ".join(d.get("categories") or []), d.get("description", "")])
            n = pontua(toks, texto)
            if n or not toks:
                pts.append((n, d.get("download_count", 0), k, d))
        pts.sort(key=lambda x: (-x[0], -x[1]))
        return [parse_polyhaven(k, d, tipo) for _n, _c, k, d in pts[:max(f.n * 2, 12)]]

    def obter(self, tipo, id_, f):
        info = get_json("%s/info/%s" % (PH, id_))
        it = parse_polyhaven(id_, info, tipo)
        it["dl"] = dl_polyhaven(id_, tipo, get_json("%s/files/%s" % (PH, id_)), f.resolucao)
        return it


AC = "https://ambientcg.com/api/v2/full_json"
AC_T = {"texturas": "Material", "hdri": "HDRI"}


def parse_ambientcg(a, tipo, res_pedida=""):
    prev = a.get("previewImage") or {}
    previa = prev.get("256-PNG") or prev.get("512-PNG") or next(iter(prev.values()), "") if isinstance(prev, dict) else ""
    it = item("ambientcg", a["assetId"], tipo, a.get("displayName") or a["assetId"], "ambientCG", "CC0", "",
              a.get("shortLink", ""), previa, 0, 0, 0, None, {"categoria": a.get("displayCategory")})
    zips = (((a.get("downloadFolders") or {}).get("default") or {}).get("downloadFiletypeCategories") or {}).get("zip", {}).get("downloads", [])
    if zips:
        por_res = {z["attribute"].split("-")[0].lower(): z for z in zips if tipo == "hdri" or z["attribute"].upper().endswith("JPG")}
        if tipo == "hdri":
            por_res = {z["attribute"].lower(): z for z in zips if "-" not in z["attribute"]} or por_res
        res = escolhe_res(por_res.keys(), res_pedida, "2k")
        z = por_res[res]
        it["dl"] = {"zip": True, "pasta": True, "arquivos": [{"url": z["downloadLink"], "nome": z["fileName"]}], "sufixo": "_" + res}
    return it


@registrar
class AmbientCG(Fonte):
    nome = "ambientcg"
    tipos = ("texturas", "hdri")
    limites = "sem chave; CC0; sem limite documentado, seja gentil"

    def buscar(self, tipo, termos, f):
        q = {"q": termos, "type": AC_T[tipo], "limit": min(max(f.n * 2, 10), 50), "sort": "Popular", "include": "previewData,downloadData"}
        j = get_json("%s?%s" % (AC, up.urlencode(q)))
        return [parse_ambientcg(a, tipo, f.resolucao) for a in j.get("foundAssets", [])]

    def obter(self, tipo, id_, f):
        j = get_json("%s?%s" % (AC, up.urlencode({"id": id_, "include": "previewData,downloadData"})))
        if not j.get("foundAssets"):
            raise ErroAcervo("ambientcg: %s não encontrado" % id_)
        return parse_ambientcg(j["foundAssets"][0], tipo, f.resolucao)


SK = "https://api.sketchfab.com/v3"


def parse_sketchfab(r):
    ths = sorted((r.get("thumbnails") or {}).get("images", []), key=lambda x: abs((x.get("width") or 0) - 480))
    lic = (r.get("license") or {})
    u = r.get("user") or {}
    return item("sketchfab", r["uid"], "3d", r.get("name"), u.get("displayName") or u.get("username"),
                lic.get("label") or lic.get("slug", ""), "", r.get("viewerUrl", ""), ths[0]["url"] if ths else "", 0, 0, 0, None,
                {"faces": r.get("faceCount"), "animacoes": r.get("animationCount"), "idade": r.get("isAgeRestricted")})


@registrar
class Sketchfab(Fonte):
    nome = "sketchfab"
    tipos = ("3d",)
    chave_baixar = "SKETCHFAB_API_TOKEN"
    chave_url = "https://sketchfab.com/settings#password (aba API token)"
    limites = "busca sem chave; baixar exige token; só modelos com download liberado e licença CC0/CC BY"

    def buscar(self, tipo, termos, f):
        saida = []
        for lic in (("cc0",) if f.licenca == "cc0" else ("cc0", "by")):
            q = {"type": "models", "q": termos, "downloadable": "true", "license": lic, "count": min(max(f.n, 6), 24)}
            j = get_json("%s/search?%s" % (SK, up.urlencode(q)))
            saida += [parse_sketchfab(r) for r in j.get("results", []) if not r.get("isAgeRestricted")]
        return saida

    def obter(self, tipo, id_, f):
        it = parse_sketchfab(get_json("%s/models/%s" % (SK, id_)))
        tok = os.environ.get(self.chave_baixar)
        if ESTADO["simular"]:
            print("[simular] GET %s/models/%s/download headers={'Authorization': 'Token ***'}" % (SK, id_))
            raise Simulado()
        if not tok:
            raise ErroAcervo("sketchfab: baixar exige token. Crie em %s e defina %s" % (self.chave_url, self.chave_baixar))
        d = get_json("%s/models/%s/download" % (SK, id_), {"Authorization": "Token " + tok}, ttl=0)
        alvo = (d.get("gltf") or {}).get("url")
        if not alvo:
            raise ErroAcervo("sketchfab: sem glTF para baixar (modelo sem download liberado?)")
        it["dl"] = {"zip": True, "pasta": True, "arquivos": [{"url": alvo, "nome": id_ + ".zip"}]}
        return it


LF = "https://graphql.lottiefiles.com/2022-08"
NO = "id name url imageUrl jsonUrl frameRate createdBy { firstName lastName }"


def parse_lottie(n):
    cb = n.get("createdBy") or {}
    img = n.get("imageUrl") or ""
    return item("lottiefiles", n["id"], "lottie", n.get("name"), ("%s %s" % (cb.get("firstName") or "", cb.get("lastName") or "")).strip(),
                "Lottie Simple License", "", n.get("url", ""), "" if "default_animation" in img else img, 0, 0, 0,
                {"arquivos": [{"url": n.get("jsonUrl", ""), "ext": ".json"}]}, {"fps": n.get("frameRate")})


@registrar
class LottieFiles(Fonte):
    nome = "lottiefiles"
    tipos = ("lottie",)
    limites = "sem chave; endpoint GraphQL público sem SLA (experimental); Lottie Simple License"

    def buscar(self, tipo, termos, f):
        q = {"query": "query($q:String!,$n:Int){searchPublicAnimations(query:$q,first:$n){edges{node{%s}}}}" % NO,
             "variables": {"q": termos, "n": min(max(f.n * 2, 8), 30)}}
        j = get_json(LF, data=json.dumps(q).encode())
        if j.get("errors"):
            raise ErroAcervo("lottiefiles: GraphQL recusou a consulta (%s)" % str(j["errors"][0].get("message"))[:100])
        return [parse_lottie(e["node"]) for e in ((j.get("data") or {}).get("searchPublicAnimations") or {}).get("edges", [])]

    def obter(self, tipo, id_, f):
        q = {"query": "query($i:Int!){publicAnimation(id:$i){%s}}" % NO, "variables": {"i": int(id_)}}
        n = (get_json(LF, data=json.dumps(q).encode()).get("data") or {}).get("publicAnimation")
        if not n:
            raise ErroAcervo("lottiefiles: animação %s não encontrada" % id_)
        return parse_lottie(n)
