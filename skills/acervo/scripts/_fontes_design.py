"""_fontes_design.py: ícones (Iconify) e fontes (Google Fonts), ambos sem chave."""
from __future__ import annotations

import re
import urllib.parse as up

from _fontes import Fonte, item, registrar
from _util import ErroAcervo, existe, get_json, get_texto

IF = "https://api.iconify.design"
# conjuntos de logotipos de marcas: licença do arquivo é livre, mas a MARCA tem dono (avisar, não bloquear)
MARCAS = {"simple-icons", "logos", "fa-brands", "fa6-brands", "fa7-brands", "devicon", "devicon-plain", "skill-icons", "cib",
          "brandico", "vscode-icons", "file-icons", "token-branded", "icon-park-brands", "fontisto"}
AVISO_MARCA = "logotipo de marca registrada: só com autorização do titular ou para citar a própria marca"


def parse_icone(id_, col: dict):
    prefix, nome = id_.split(":", 1)
    lic = col.get("license") or {}
    it = item("iconify", id_, "icones", nome, (col.get("author") or {}).get("name", ""), lic.get("spdx") or lic.get("title", ""), "",
              "https://icon-sets.iconify.design/%s/%s/" % (prefix, nome), "", 0, 0, 0, None,
              {"conjunto": col.get("name"), "marca": prefix in MARCAS, "estilo": ", ".join(col.get("tags") or [])})
    if prefix in MARCAS:
        it["extra"]["aviso"] = AVISO_MARCA
    return it


def svg_url(id_, cor="", altura=256):
    prefix, nome = id_.split(":", 1)
    q = {"height": altura}
    if cor:
        q["color"] = cor if cor.startswith("#") or cor == "currentColor" else "#" + cor
    return "%s/%s/%s.svg?%s" % (IF, prefix, nome, up.urlencode(q))


@registrar
class Iconify(Fonte):
    nome = "iconify"
    tipos = ("icones",)
    limites = "sem chave; API pública (uso razoável); licença por conjunto"

    def buscar(self, tipo, termos, f):
        q = {"query": termos, "limit": min(max(f.n * 4, 24), 96)}
        if f.prefixos:
            q["prefixes"] = f.prefixos
        j = get_json("%s/search?%s" % (IF, up.urlencode(q)))
        cols = j.get("collections") or {}
        saida = []
        for i in j.get("icons", []):
            it = parse_icone(i, cols.get(i.split(":")[0], {}))
            it["dl"] = {"arquivos": [{"url": svg_url(i, f.cor), "ext": ".svg"}]}
            saida.append(it)
        return saida

    def obter(self, tipo, id_, f):
        if ":" not in id_:
            raise ErroAcervo("iconify: id deve ser prefixo:nome (ex.: lucide:heart)")
        prefix = id_.split(":")[0]
        cols = get_json("%s/collections?prefixes=%s" % (IF, prefix))
        if prefix not in cols:
            raise ErroAcervo("iconify: conjunto %s não existe" % prefix)
        it = parse_icone(id_, cols[prefix])
        it["dl"] = {"arquivos": [{"url": svg_url(id_, f.cor), "ext": ".svg"}]}
        return it


GF_META = "https://fonts.google.com/metadata/fonts"
GF_CSS = "https://fonts.googleapis.com/css2"
GF_RAW = "https://raw.githubusercontent.com/google/fonts/main"
CATEGORIAS = {"serif": "Serif", "serifa": "Serif", "sans": "Sans Serif", "sans-serif": "Sans Serif", "display": "Display",
              "handwriting": "Handwriting", "manuscrita": "Handwriting", "script": "Handwriting", "monospace": "Monospace",
              "mono": "Monospace"}


def parse_fonte(fam: dict):
    nome = fam["family"]
    pesos = sorted({k.rstrip("i") for k in fam.get("fonts", {})}, key=int)
    return item("googlefonts", nome.replace(" ", "_"), "fontes", nome, ", ".join(fam.get("designers") or []), "Google Fonts", "",
                "https://fonts.google.com/specimen/" + nome.replace(" ", "+"), "", 0, 0, 0, None,
                {"categoria": fam.get("category"), "pesos": pesos, "variavel": bool(fam.get("axes")),
                 "italico": any(k.endswith("i") for k in fam.get("fonts", {}))})


def css_url(fam: dict, pesos: list, italico: bool) -> str:
    nome = fam["family"].replace(" ", "+")
    if len(fam.get("fonts", {})) <= 1 and not italico:
        return "%s?family=%s" % (GF_CSS, nome)
    if italico and any(k.endswith("i") for k in fam["fonts"]):
        par = ";".join(["0,%s" % p for p in pesos] + ["1,%s" % p for p in pesos if p + "i" in fam["fonts"]])
        return "%s?family=%s:ital,wght@%s" % (GF_CSS, nome, par)
    return "%s?family=%s:wght@%s" % (GF_CSS, nome, ";".join(pesos))


def parse_css(css: str):
    """[(peso, estilo, url)] de cada @font-face."""
    saida = []
    for bloco in re.findall(r"@font-face\s*{([^}]*)}", css):
        peso = (re.search(r"font-weight:\s*(\d+)", bloco) or [0, "400"])[1]
        est = (re.search(r"font-style:\s*(\w+)", bloco) or [0, "normal"])[1]
        url = (re.search(r"url\(([^)]+)\)", bloco) or [0, ""])[1].strip("'\"")
        if url:
            saida.append((peso, est, url))
    return saida


def monta_dl(fam: dict, faces: list, licenca_arq: str):
    """Arquivos locais da família; variável = um arquivo só. Devolve dl com css pronto."""
    nome = fam["family"].replace(" ", "")
    urls = {u for _p, _e, u in faces}
    arquivos, regras = [], []
    unico = len(urls) == 1 and len(faces) > 1
    for peso, est, url in faces:
        loc = "%s-VF.ttf" % nome if unico else "%s-%s%s.ttf" % (nome, peso, "Italic" if est == "italic" else "")
        if not any(a["nome"] == loc for a in arquivos):
            arquivos.append({"url": url, "nome": loc})
        regras.append("@font-face{font-family:'%s';font-style:%s;font-weight:%s;font-display:swap;src:url('%s') format('truetype');}"
                      % (fam["family"], est, peso, loc))
    if licenca_arq:
        arquivos.append({"url": licenca_arq, "nome": licenca_arq.rsplit("/", 1)[1]})
    return {"pasta": True, "arquivos": arquivos, "css": "\n".join(dict.fromkeys(regras)) + "\n"}


@registrar
class GoogleFonts(Fonte):
    nome = "googlefonts"
    tipos = ("fontes",)
    limites = "sem chave; metadados e CSS públicos; arquivos do CDN do Google"

    def _lista(self):
        return get_json(GF_META).get("familyMetadataList", [])

    def buscar(self, tipo, termos, f):
        toks = [t for t in termos.lower().split() if t]
        cat = next((CATEGORIAS[t] for t in toks if t in CATEGORIAS), None)
        nomes = [t for t in toks if t not in CATEGORIAS]
        lista = []
        for fam in self._lista():
            if cat and fam.get("category") != cat:
                continue
            if nomes and not all(t in fam["family"].lower() for t in nomes):
                continue
            lista.append(fam)
        lista.sort(key=lambda x: x.get("popularity", 9999))
        return [parse_fonte(x) for x in lista[:max(f.n * 2, 12)]]

    def obter(self, tipo, id_, f):
        alvo = id_.replace("_", " ").lower()
        fam = next((x for x in self._lista() if x["family"].lower() == alvo), None)
        if not fam:
            raise ErroAcervo("googlefonts: família '%s' não existe" % id_.replace("_", " "))
        it = parse_fonte(fam)
        disp = it["extra"]["pesos"]
        pedidos = [p for p in re.split(r"[,; ]+", f.pesos) if p] if f.pesos else [p for p in ("400", "700") if p in disp]
        pedidos = [p for p in pedidos if p in disp] or disp[:1]
        faces = parse_css(get_texto(css_url(fam, pedidos, f.italico)))
        if not faces:
            raise ErroAcervo("googlefonts: CSS sem arquivos para %s" % fam["family"])
        diretorio = re.sub(r"[^a-z0-9]", "", fam["family"].lower())
        lic, arq = "Google Fonts", ""
        for pasta, nome_lic, rotulo in (("ofl", "OFL.txt", "OFL"), ("apache", "LICENSE.txt", "Apache 2.0"), ("ufl", "UFL.txt", "UFL")):
            u = "%s/%s/%s/%s" % (GF_RAW, pasta, diretorio, nome_lic)
            if existe(u):
                lic, arq = rotulo, u
                break
        it["licenca"] = item("googlefonts", "x", "fontes", licenca_bruta=lic)["licenca"]
        it["dl"] = monta_dl(fam, faces, arq)
        return it
