#!/usr/bin/env python3
"""Gera os tokens do design system a partir de um tokens.json (W3C DTCG 2025.10) e confere contraste WCAG.

Saídas em --saida:
  tokens.css     variáveis shadcn em :root (claro) e .dark (escuro) com color-scheme e o theme-color dos dois modos + tipo, raio, espaço, sombra, desfoque, movimento, estilo
  fontes.css     @import do Google Fonts (dispensável se o projeto hospeda as fontes)
  tailwind.css   bloco @theme inline do Tailwind v4
  tema.ts        tema do vídeo: modelo da video-motion com cores, fontes, perfil e logo daqui
  video.css      cores do vídeo para a seção vídeo da amostra (uso video ou ambos)
  contraste.md   tabela de contraste para o DESIGN.md
  amostra.html   página de aprovação (abra no navegador; ?modo=escuro, ?lado=1, ?temporada=<nome>, ?uso=video)
Com --temporada X.tokens.json: temporada-<nome>.css (camada removível) e tema-<nome>.ts.
Uso ($extensions.estudio.design.uso): site | video | ambos (padrão). Em video, só os pares do vídeo
são conferidos e cor.<modo> só exige background, foreground, primary e primary-foreground.
Foco e gráfico que herdam a marca ({marca.*}) e ficam abaixo de 3:1 são ajustados na mesma matiz, com aviso.
Estilo ($extensions.estudio.design.estilo): "base" ou {"base", "acento"}, chaves de references/estilos.md; 1 acento no máximo.

Exemplos:
  python3 tokens.py design/tokens.json --saida design/gerado
  python3 tokens.py design/tokens.json --temporada design/natal.tokens.json --saida design/gerado
  python3 tokens.py design/tokens.json --so-checar
  python3 tokens.py --par "#767676" "#ffffff"
Sai com 1 se algum par reprovar (texto < 4.5:1; foco e gráfico < 3:1); cada falha traz uma cor da mesma matiz que passa.
Só biblioteca padrão (Python 3.9+).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
MODELO_TEMA = SKILL.parent / "video-motion" / "assets" / "tema.ts"
AMOSTRA = SKILL / "assets" / "amostra.html"
ESTILOS = SKILL / "references" / "estilos.md"  # fonte única das chaves de estilo (títulos "### Nome (`chave`)")

USOS = ("site", "video", "ambos")
OBRIG_VIDEO = ["background", "foreground", "primary", "primary-foreground"]
OBRIG = ["background", "foreground", "primary", "primary-foreground", "secondary", "secondary-foreground",
         "muted", "muted-foreground", "accent", "accent-foreground", "destructive", "border", "ring"]
DERIVA = [("card", "background"), ("card-foreground", "foreground"), ("popover", "card"),
          ("popover-foreground", "card-foreground"), ("input", "border"), ("sidebar", "card"),
          ("sidebar-foreground", "card-foreground"), ("sidebar-primary", "primary"),
          ("sidebar-primary-foreground", "primary-foreground"), ("sidebar-accent", "accent"),
          ("sidebar-accent-foreground", "accent-foreground"), ("sidebar-border", "border"), ("sidebar-ring", "ring")]
OPC = ["destructive-foreground", "success", "success-foreground", "warning", "warning-foreground",
       "info", "info-foreground"] + ["chart-%d" % i for i in range(1, 6)]
ORDEM = ["background", "foreground", "card", "card-foreground", "popover", "popover-foreground", "primary",
         "primary-foreground", "secondary", "secondary-foreground", "muted", "muted-foreground", "accent",
         "accent-foreground", "destructive", "destructive-foreground", "success", "success-foreground", "warning",
         "warning-foreground", "info", "info-foreground", "border", "input", "ring"] + \
        ["chart-%d" % i for i in range(1, 6)] + [k for k, _ in DERIVA if k.startswith("sidebar")]
# (cor do texto/elemento, fundo, mínimo, uso). Reprova se abaixo.
PARES = [("foreground", "background", 4.5, "texto"), ("card-foreground", "card", 4.5, "texto"),
         ("popover-foreground", "popover", 4.5, "texto"), ("primary-foreground", "primary", 4.5, "texto"),
         ("secondary-foreground", "secondary", 4.5, "texto"), ("muted-foreground", "muted", 4.5, "texto"),
         ("muted-foreground", "background", 4.5, "texto"), ("accent-foreground", "accent", 4.5, "texto"),
         ("destructive", "background", 4.5, "texto de erro"),
         ("destructive-foreground", "destructive", 4.5, "texto"), ("success-foreground", "success", 4.5, "texto"),
         ("warning-foreground", "warning", 4.5, "texto"), ("info-foreground", "info", 4.5, "texto"),
         ("sidebar-foreground", "sidebar", 4.5, "texto"),
         ("sidebar-primary-foreground", "sidebar-primary", 4.5, "texto"),
         ("sidebar-accent-foreground", "sidebar-accent", 4.5, "texto"), ("ring", "background", 3.0, "foco")] + \
        [("chart-%d" % i, "card", 3.0, "gráfico") for i in range(1, 6)]
# Só avisam: dependem do uso.
AVISOS = [("primary", "background", 4.5, "primary como texto/link"), ("input", "background", 3.0, "borda de campo")]
PASSOS = [("legenda", -2, 1.5), ("pequeno", -1, 1.5), ("corpo", 0, 1.5), ("h4", 1, 1.35), ("h3", 2, 1.3),
          ("h2", 3, 1.2), ("h1", 4, 1.1), ("display", 6, 1.05)]
MIN_PX = 12  # nenhum texto abaixo de 12 px
GENERICAS = {"serif", "sans-serif", "monospace", "system-ui", "cursive", "ui-sans-serif", "ui-serif", "ui-monospace"}


class Erro(Exception):
    pass


# ---------- cor ----------

def _hex(h: str):
    h = h.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    if len(h) not in (6, 8) or not re.fullmatch(r"[0-9a-fA-F]+", h):
        raise Erro("hex inválido: #%s" % h)
    a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def _gama(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def oklch_rgb(L: float, C: float, H: float):
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (_gama(4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_),
            _gama(-1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_),
            _gama(-0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_))


def _num(s: str, cem: float = 1.0) -> float:
    s = s.strip()
    return float(s[:-1]) / 100 * cem if s.endswith("%") else float(s)


def ler_cor(v, onde: str = ""):
    """hex, oklch(L C H / a), rgb(r g b / a) ou objeto DTCG → (r, g, b, a) em 0–1."""
    try:
        if isinstance(v, dict):
            if v.get("hex") and v.get("colorSpace", "srgb") == "srgb" and "components" not in v:
                return _hex(v["hex"])
            cs, comp, a = v.get("colorSpace", "srgb"), v.get("components"), float(v.get("alpha", 1))
            if cs == "srgb" and comp:
                return (float(comp[0]), float(comp[1]), float(comp[2]), a)
            if cs == "oklch" and comp:
                return oklch_rgb(float(comp[0]), float(comp[1]), float(comp[2] or 0)) + (a,)
            if v.get("hex"):
                return _hex(v["hex"])
            raise Erro("espaço de cor não suportado: %s (use srgb, oklch ou hex)" % cs)
        s = str(v).strip()
        if s.startswith("#"):
            return _hex(s)
        m = re.fullmatch(r"(oklch|rgba?)\(\s*([^)]*)\)", s)
        if m:
            corpo, a = m.group(2), 1.0
            if "/" in corpo:
                corpo, al = corpo.split("/")
                a = _num(al)
            p = corpo.replace(",", " ").split()
            if m.group(1) == "oklch":
                return oklch_rgb(_num(p[0]), _num(p[1], 0.4), float(p[2]) if len(p) > 2 else 0.0) + (a,)
            if len(p) == 4:
                a = _num(p[3])
            return (_num(p[0], 255) / 255, _num(p[1], 255) / 255, _num(p[2], 255) / 255, a)
    except (ValueError, IndexError, TypeError):
        pass
    raise Erro("cor inválida em %s: %r" % (onde or "?", v))


def para_hex(c) -> str:
    h = "#%02x%02x%02x" % tuple(int(round(min(1, max(0, x)) * 255)) for x in c[:3])
    return h if c[3] >= 0.999 else h + "%02x" % int(round(c[3] * 255))


def compor(fg, bg):
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def luminancia(c) -> float:
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def rgb_oklch(c):
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    l, m, s = (max(0.0, sum(k * v for k, v in zip(linha, lin))) ** (1 / 3) for linha in (
        (0.4122214708, 0.5363325363, 0.0514459929), (0.2119034982, 0.6806995451, 0.1073969566),
        (0.0883024619, 0.2817188376, 0.6299787005)))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    b = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def ajustar(cor, fundo, minimo: float):
    """Mesma matiz e croma, luminosidade mais perto da original que passa `minimo` sobre `fundo` (None se não há)."""
    L, C, H = rgb_oklch(compor(cor, fundo) if cor[3] < 1 else cor)
    cor_l = lambda l: _hex(para_hex(oklch_rgb(l, C, H) + (1.0,)))  # mede já arredondado para hex
    passa = lambda l: razao(cor_l(l), fundo) >= minimo
    escurecer = luminancia(fundo) > 0.18
    ruim, bom = (L, 0.0) if escurecer else (L, 1.0)
    if not passa(bom):
        return None
    for _ in range(40):
        meio = (ruim + bom) / 2
        ruim, bom = (ruim, meio) if passa(meio) else (meio, bom)
    return cor_l(bom)


def razao(fg, bg) -> float:
    branco = (1.0, 1.0, 1.0, 1.0)
    bg = compor(bg, branco) if bg[3] < 1 else bg
    fg = compor(fg, bg) if fg[3] < 1 else fg
    l1, l2 = sorted((luminancia(fg), luminancia(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ---------- DTCG ----------

def achar(raiz: dict, caminho: str):
    no = raiz
    for parte in caminho.split("."):
        if not isinstance(no, dict) or parte not in no:
            raise Erro("referência para token inexistente: {%s}" % caminho)
        no = no[parte]
    if not isinstance(no, dict) or "$value" not in no:
        raise Erro("{%s} não é um token (falta $value)" % caminho)
    return no


def valor(raiz: dict, v, pilha=()):
    """Resolve aliases {grupo.token}, inclusive encadeados."""
    if isinstance(v, str):
        m = re.fullmatch(r"\{([^{}]+)\}", v.strip())
        if m:
            if m.group(1) in pilha:
                raise Erro("referência circular: %s" % " → ".join(pilha + (m.group(1),)))
            return valor(raiz, achar(raiz, m.group(1))["$value"], pilha + (m.group(1),))
    return v


def filhos(grupo) -> dict:
    return {k: t for k, t in (grupo or {}).items() if not k.startswith("$") and isinstance(t, dict) and "$value" in t}


def ext(no: dict, chave: str, padrao=None):
    return (no.get("$extensions") or {}).get(chave, padrao)


def mesclar(base: dict, extra: dict) -> dict:
    out = dict(base)
    for k, v in extra.items():
        out[k] = mesclar(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) and "$value" not in v else v
    return out


def dimensao(raiz: dict, tok, onde: str) -> float:
    """Dimensão DTCG → px (rem/em = 16 px)."""
    v = valor(raiz, tok["$value"] if isinstance(tok, dict) and "$value" in tok else tok)
    if isinstance(v, dict):
        n, u = float(v["value"]), v.get("unit", "px")
    else:
        m = re.fullmatch(r"\s*(-?[\d.]+)\s*(px|rem|em)?\s*", str(v))
        if not m:
            raise Erro("dimensão inválida em %s: %r" % (onde, v))
        n, u = float(m.group(1)), m.group(2) or "px"
    return n * 16 if u in ("rem", "em") else n


def rem(px: float) -> str:
    return ("%.4f" % (px / 16)).rstrip("0").rstrip(".") + "rem"


def uso_de(raiz: dict) -> str:
    u = (ext(raiz, "estudio.design", {}) or {}).get("uso", "ambos")
    if u not in USOS:
        raise Erro("estudio.design.uso deve ser %s" % " | ".join(USOS))
    return u


def estilo_de(raiz: dict) -> str:
    """estudio.design.estilo: "base" ou {"base", "acento"} → "base" ou "base + acento". 1 base + no máximo 1 acento."""
    e = (ext(raiz, "estudio.design", {}) or {}).get("estilo")
    if not e:
        return ""
    if isinstance(e, str):
        partes = [x.strip() for x in e.split("+")]
        if len(partes) > 2:
            raise Erro("estilo: 1 base + no máximo 1 acento")
        e = dict(zip(("base", "acento"), partes))
    if isinstance(e.get("acento"), list):
        raise Erro("estilo: 1 base + no máximo 1 acento (acento é uma chave só, não lista)")
    chaves = set(re.findall(r"`([a-z0-9-]+)`", " ".join(re.findall(r"^### .*$", ESTILOS.read_text(encoding="utf-8"),
                                                                     flags=re.M)))) if ESTILOS.is_file() else set()
    for papel in ("base", "acento"):
        if e.get(papel) and chaves and e[papel] not in chaves:
            raise Erro("estilo.%s '%s' não existe (veja references/estilos.md: %s)" % (papel, e[papel], ", ".join(sorted(chaves))))
    if not e.get("base") or e.get("acento") == e.get("base"):
        raise Erro("estilo precisa de base, e o acento tem de ser outro")
    return e["base"] + (" + " + e["acento"] if e.get("acento") else "")


def paleta(raiz: dict, modo: str, avisos: list = None) -> dict:
    grupo = (raiz.get("cor") or {}).get(modo)
    if not grupo:
        return {}
    cores = {k: ler_cor(valor(raiz, t["$value"]), "cor.%s.%s" % (modo, k)) for k, t in filhos(grupo).items()}
    falta = [k for k in (OBRIG_VIDEO if uso_de(raiz) == "video" else OBRIG) if k not in cores]
    if falta:
        raise Erro("cor.%s sem: %s" % (modo, ", ".join(falta)))
    proprias = set(cores)
    for k, de in DERIVA:
        if de in cores:
            cores.setdefault(k, cores[de])
    # Foco e gráfico herdados da marca: ajusta na mesma matiz em vez de reprovar (marca clara não é erro).
    for a, b, m, _ in PARES:
        bruto = str((grupo.get(a) or {}).get("$value", ""))
        if m < 4.5 and a in cores and b in cores and re.fullmatch(r"\{marca\.[^{}]+\}", bruto.strip()) \
                and razao(cores[a], cores[b]) < m:
            novo = ajustar(cores[a], cores[b], m)
            if novo:
                if avisos is not None:
                    avisos.append("%s: %s herda %s e teria %.2f:1 sobre %s; usei %s (mesma matiz, %g:1). Outra cor: "
                                  "defina cor.%s.%s." % (modo, a, bruto, razao(cores[a], cores[b]), b,
                                                         para_hex(novo), m, modo, a))
                cores[a] = novo
    for k, de in DERIVA:
        if k not in proprias and de in cores:
            cores[k] = cores[de]
    return cores


def fontes(raiz: dict) -> dict:
    """{papel: (pilha CSS, família principal, pesos, é Google Fonts)}"""
    out = {}
    for papel, t in filhos(raiz.get("fonte")).items():
        v = valor(raiz, t["$value"])
        lista = [v] if isinstance(v, str) else list(v)
        pilha = ", ".join(f if f in GENERICAS or " " not in f else '"%s"' % f for f in lista)
        pesos = [str(p) for p in ext(t, "estudio.pesos", [400, 700])]
        out[papel] = (pilha, lista[0], pesos, ext(t, "estudio.google", lista[0] not in GENERICAS))
    if "corpo" not in out:
        raise Erro("fonte.corpo é obrigatória")
    out.setdefault("titulo", out["corpo"])
    return out


def escala_tipo(raiz: dict) -> list:
    t = raiz.get("tipo") or {}
    base = dimensao(raiz, t["base"], "tipo.base") if "base" in t else 16.0
    r = float(valor(raiz, t["escala"]["$value"])) if "escala" in t else 1.25
    rm = float(valor(raiz, t["escala-mobile"]["$value"])) if "escala-mobile" in t else min(r, 1.2)
    return [(n, max(MIN_PX, base * r ** p), max(MIN_PX, base * rm ** p), lh) for n, p, lh in PASSOS]


def sombra_css(raiz: dict, v) -> str:
    v = valor(raiz, v)
    partes = []
    for s in (v if isinstance(v, list) else [v]):
        s = {k: valor(raiz, x) for k, x in s.items()}
        px = [dimensao(raiz, s.get(k, 0), "sombra") for k in ("offsetX", "offsetY", "blur", "spread")]
        partes.append("%s%s" % ("inset " if s.get("inset") else "",
                                " ".join("%gpx" % x for x in px) + " " + para_hex(ler_cor(s["color"], "sombra"))))
    return ", ".join(partes)


def nome_ds(raiz: dict, arquivo: Path) -> str:
    return (ext(raiz, "estudio.design", {}) or {}).get("nome") or arquivo.stem.replace(".tokens", "")


# ---------- CSS ----------

def bloco(seletor: str, linhas: list, ind: str = "") -> str:
    return "%s%s {\n%s\n%s}\n" % (ind, seletor, "\n".join(ind + "  " + l for l in linhas), ind)


def vars_cor(cores: dict, so: set = None) -> list:
    return ["--%s: %s;" % (k, para_hex(cores[k])) for k in ORDEM + [k for k in cores if k not in ORDEM]
            if k in cores and (so is None or k in so)]


def gerar_css(raiz: dict, nome: str, claro: dict, escuro: dict) -> str:
    fs, linhas = fontes(raiz), ['--ds-nome: "%s";' % nome.replace('"', ""), '--ds-uso: "%s";' % uso_de(raiz)]
    if estilo_de(raiz):
        linhas.append('--ds-estilo: "%s";' % estilo_de(raiz))
    linhas += ["color-scheme: light;"] + vars_cor(claro)
    linhas += ["--fonte-%s: %s;" % (p, f[0]) for p, f in fs.items()]
    mob = []
    for n, px, pxm, lh in escala_tipo(raiz):
        linhas += ["--tipo-%s: %s;" % (n, rem(px)), "--tipo-%s-lh: %g;" % (n, lh)]
        mob.append("--tipo-%s: %s;" % (n, rem(pxm)))
    if "raio" in raiz and "base" in raiz["raio"]:
        linhas.append("--radius: %s;" % rem(dimensao(raiz, raiz["raio"]["base"], "raio.base")))
    if "espaco" in raiz and "base" in raiz["espaco"]:
        linhas.append("--espaco: %s;" % rem(dimensao(raiz, raiz["espaco"]["base"], "espaco.base")))
    for k, t in filhos(raiz.get("sombra")).items():
        linhas.append("--sombra-%s: %s;" % (k, sombra_css(raiz, t["$value"])))
    for k, t in filhos(raiz.get("desfoque")).items():
        linhas.append("--desfoque-%s: %gpx;" % (k, dimensao(raiz, t, "desfoque.%s" % k)))
    dur = []
    for k, t in filhos(raiz.get("movimento")).items():
        v = valor(raiz, t["$value"])
        if isinstance(v, list) and len(v) == 4:
            linhas.append("--curva-%s: cubic-bezier(%s);" % (k, ", ".join("%g" % float(x) for x in v)))
        else:
            ms = float(v["value"]) * (1000 if v.get("unit") == "s" else 1) if isinstance(v, dict) else \
                float(re.sub(r"ms$", "", str(v)))
            linhas.append("--duracao-%s: %gms;" % (k, ms))
            dur.append("--duracao-%s: 0ms;" % k)
    css = "/* Gerado por design/scripts/tokens.py. Não edite: mude o tokens.json e gere de novo. */\n"
    css += "/* No <head>: <meta name=\"theme-color\" content=\"%s\" media=\"(prefers-color-scheme: light)\">%s */\n" % (
        para_hex(claro["background"]), "" if not escuro else
        " e o mesmo com \"%s\" e \"(prefers-color-scheme: dark)\"" % para_hex(escuro["background"]))
    css += bloco(":root", linhas)
    if escuro:
        css += "\n" + bloco(".dark", ["color-scheme: dark;"] + vars_cor(escuro))
    css += "\n@media (max-width: 640px) {\n%s}\n" % bloco(":root", mob, "  ")
    if dur:
        css += "\n@media (prefers-reduced-motion: reduce) {\n%s}\n" % bloco(":root", dur, "  ")
    return css


def gerar_fontes_css(raiz: dict) -> str:
    fams = {}
    for papel, (_, fam, pesos, google) in fontes(raiz).items():
        if google:
            fams.setdefault(fam, set()).update(pesos)
    if not fams:
        return "/* Sem fontes do Google Fonts. */\n"
    q = "&".join("family=%s:wght@%s" % (f.replace(" ", "+"), ";".join(sorted(p, key=int))) for f, p in fams.items())
    url = "https://fonts.googleapis.com/css2?%s&display=swap" % q
    return ("@import url('%s');\n/* Com Tailwind/Vite, prefira no <head> do index.html (o @import precisa ser a 1ª regra do CSS):\n"
            "<link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>\n<link rel=\"stylesheet\" href=\"%s\"> */\n"
            % (url, url.replace("&", "&amp;")))


def gerar_tailwind(raiz: dict, claro: dict, escuro: dict) -> str:
    nomes = [k for k in ORDEM if k in claro or k in escuro] + [k for k in claro if k not in ORDEM]
    ls = ["--color-%s: var(--%s);" % (k, k) for k in nomes]
    fs = fontes(raiz)
    ls += ["--font-sans: var(--fonte-corpo);"] + ["--font-%s: var(--fonte-%s);" % (p, p) for p in fs if p != "corpo"]
    for n, _, _, _ in escala_tipo(raiz):
        ls += ["--text-%s: var(--tipo-%s);" % (n, n), "--text-%s--line-height: var(--tipo-%s-lh);" % (n, n)]
    if "raio" in raiz:
        ls += ["--radius-sm: calc(var(--radius) * 0.6);", "--radius-md: calc(var(--radius) * 0.8);",
               "--radius-lg: var(--radius);", "--radius-xl: calc(var(--radius) * 1.4);",
               "--radius-2xl: calc(var(--radius) * 1.8);"]
    if "espaco" in raiz:
        ls.append("--spacing: var(--espaco);")
    ls += ["--shadow-%s: var(--sombra-%s);" % (k, k) for k in filhos(raiz.get("sombra"))]
    ls += ["--blur-%s: var(--desfoque-%s);" % (k, k) for k in filhos(raiz.get("desfoque"))]
    ls += ["--ease-%s: var(--curva-%s);" % (k, k) for k, t in filhos(raiz.get("movimento")).items()
           if isinstance(valor(raiz, t["$value"]), list)]
    return ("/* Gerado por design/scripts/tokens.py. No CSS de entrada: @import \"tailwindcss\"; depois tokens.css\n"
            "   e este arquivo. Modo escuro: @custom-variant dark (&:is(.dark *)); */\n" + bloco("@theme inline", ls))


# ---------- tema.ts do vídeo ----------

PERFIS = ("impacto", "luxo", "divertido")


def cores_video(raiz: dict, claro: dict, escuro: dict):
    v = dict(ext(raiz, "estudio.video", {}) or {})
    modo = v.get("modo") or ("escuro" if escuro else "claro")
    pal = escuro if modo == "escuro" and escuro else claro
    destaque = filhos(raiz.get("marca")).get("destaque")
    cores = {"fundo": pal["background"], "texto": pal["foreground"], "textoSobreMarca": pal["primary-foreground"],
             "marca": pal["primary"],
             "destaque": ler_cor(valor(raiz, destaque["$value"]), "marca.destaque") if destaque else pal["primary"],
             "contorno": (0.0, 0.0, 0.0, 1.0)}
    for k in cores:
        if k in v:
            cores[k] = ler_cor(valor(raiz, v[k]), "estudio.video.%s" % k)
    if v.get("perfil") and v["perfil"] not in PERFIS:
        raise Erro("estudio.video.perfil deve ser %s" % " | ".join(PERFIS))
    return {k: compor(c, pal["background"]) if c[3] < 1 else c for k, c in cores.items()}, v


def gerar_video_css(raiz: dict, claro: dict, escuro: dict) -> str:
    cores, v = cores_video(raiz, claro, escuro)
    ls = ["--video-%s: %s;" % (re.sub(r"([A-Z])", lambda m: "-" + m.group(1).lower(), k), para_hex(c))
          for k, c in cores.items()]
    ls += ['--video-perfil: "%s";' % v.get("perfil", "impacto"),
           '--video-modo: "%s";' % (v.get("modo") or ("escuro" if escuro else "claro"))]
    return "/* Gerado por tokens.py: cores do tema.ts para a seção vídeo da amostra. */\n" + bloco(":root", ls)


def gerar_tema(raiz: dict, claro: dict, escuro: dict, modelo: Path, origem: str, avisos: list) -> str:
    if not modelo.is_file():
        raise Erro("modelo do tema não encontrado: %s (use --modelo-tema)" % modelo)
    t = modelo.read_text(encoding="utf-8")
    # tema.ts já gerado serve de modelo: tira o que esta função acrescenta (preserva tipo, legenda, look).
    t = re.sub(r"^(// Cores, fontes, perfil e logo GERADOS.*|import \{loadFont as loadCorpo\}.*|const corpo = loadCorpo\(.*)\n",
               "", t, flags=re.M)

    def troca(rx: str, novo, onde: str):
        nonlocal t
        t, n = re.subn(rx, novo if callable(novo) else (lambda m: novo), t, count=1, flags=re.M)
        if n != 1:
            raise Erro("o modelo tema.ts mudou: não achei %s. Atualize tokens.py junto com a video-motion." % onde)

    cores, v = cores_video(raiz, claro, escuro)
    fs = fontes(raiz)
    tit, corpo = fs["titulo"], fs["corpo"]
    carregar = "%s('normal', {weights: [%s], subsets: ['latin']});"
    if tit[3]:
        imp = "import {loadFont as loadTitulo} from '@remotion/google-fonts/%s';" % re.sub(r"[^A-Za-z0-9]", "", tit[1])
        cst = "const titulo = " + carregar % ("loadTitulo", ", ".join("'%s'" % p for p in tit[2]))
        linha_f = "fontes: {titulo: titulo.fontFamily, corpo: titulo.fontFamily},"
        if corpo[1] != tit[1] and corpo[3]:
            imp += "\nimport {loadFont as loadCorpo} from '@remotion/google-fonts/%s';" % re.sub(r"[^A-Za-z0-9]", "", corpo[1])
            cst += "\nconst corpo = " + carregar % ("loadCorpo", ", ".join("'%s'" % p for p in corpo[2]))
            linha_f = "fontes: {titulo: titulo.fontFamily, corpo: corpo.fontFamily},"
        troca(r"^import \{loadFont as loadTitulo\} from '@remotion/google-fonts/\w+';$", imp, "o import da fonte")
        troca(r"^const titulo = loadTitulo\(.*\);$", cst, "const titulo")
        troca(r"fontes: \{titulo: titulo\.fontFamily, corpo: (?:titulo|corpo)\.fontFamily\},", linha_f, "fontes")
        if "800" not in tit[2]:
            avisos.append("tema.ts: a legenda usa peso 800 e a fonte de título carrega %s (o navegador simula o negrito)"
                          % "/".join(tit[2]))
    else:
        avisos.append("tema.ts: '%s' não é do Google Fonts; troque o import por @remotion/fonts (video-motion)" % tit[1])
    for k, c in cores.items():
        troca(r"^(\s+%s: )'#[0-9a-fA-F]{3,8}',(.*)$" % k,
              lambda m, c=c, k=k: "%s'%s',%s" % (m.group(1), para_hex(c), "" if k == "fundo" else m.group(2)),
              "cores.%s" % k)
    if v.get("perfil"):
        troca(r"perfil: '\w+' as PerfilNome,", "perfil: '%s' as PerfilNome," % v["perfil"], "perfil")
    nome = str(valor(raiz, filhos(raiz.get("marca")).get("nome", {}).get("$value", ""))).strip()
    if nome:  # sem nome nos tokens, fica o que estiver no tema.ts (preenchido à mão)
        lit = "'%s'" % nome.replace("\\", "\\\\").replace("'", "\\'")
        troca(r"^(\s+)nome: '(?:[^'\\]|\\.)*' as string,", lambda m: "%snome: %s as string," % (m.group(1), lit), "nome")
    if v.get("logo"):
        troca(r"logo: (?:null|'[^']*') as string \| null,", "logo: '%s' as string | null," % v["logo"], "logo")
    return ("// Cores, fontes, perfil e logo GERADOS de %s pela skill design (scripts/tokens.py): mude o tokens.json e"
            " gere de novo.\n" % origem) + t


# ---------- contraste ----------

def checar(cores: dict, video: dict, titulo: str, uso: str = "ambos") -> tuple:
    """→ (linhas do relatório, mensagens de falha com sugestão, avisos)."""
    linhas, falhas, avisos = [], [], []
    pares = [] if uso == "video" else [(a, b, m, u, cores) for a, b, m, u in PARES]
    if video:
        pares += [("texto", "fundo", 4.5, "vídeo: texto", video), ("textoSobreMarca", "marca", 4.5, "vídeo: texto", video),
                  ("destaque", "fundo", 3.0, "vídeo: destaque (texto grande)", video)]
    for a, b, m, u, pal in pares:
        if a in pal and b in pal:
            r = razao(pal[a], pal[b])
            ok = r >= m - 1e-9
            linhas.append("| %s | %s sobre %s | %.2f | %g | %s |" % (titulo, a, b, r, m, "ok" if ok else "**FALHA**"))
            if not ok:
                sug = ajustar(pal[a], pal[b], m)
                falhas.append("FALHA %s: %s sobre %s = %.2f (mín. %g)%s" % (
                    titulo, a, b, r, m, "; mesma matiz que passa: %s" % para_hex(sug) if sug else ""))
    for a, b, m, u in ([] if uso == "video" else AVISOS):
        if a in cores and b in cores and razao(cores[a], cores[b]) < m:
            avisos.append("%s: %s sobre %s = %.2f (< %g): evite %s" % (titulo, a, b, razao(cores[a], cores[b]), m, u))
    return linhas, falhas, avisos


def cmd_par(fg: str, bg: str) -> int:
    r = razao(ler_cor(fg, "texto"), ler_cor(bg, "fundo"))
    print("%s sobre %s: %.2f:1" % (fg, bg, r))
    for rot, m in (("texto normal (AA)", 4.5), ("texto grande ≥24px ou ≥18,66px negrito (AA)", 3.0),
                   ("ícone, borda, foco (AA)", 3.0), ("texto normal (AAA)", 7.0)):
        print("  %-48s %s (mín. %g)" % (rot, "ok" if r >= m else "FALHA", m))
    return 0 if r >= 4.5 else 1


# ---------- principal ----------

def slug(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "temporada"


def ler_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Erro("não consegui ler %s: %s" % (p, e))


def gerar_temporada_css(nome: str, base: tuple, temp: tuple) -> str:
    sel = ".temporada-%s" % nome
    css = "/* Temporada '%s': camada removível. Ative com a classe %s no <html>; tire a classe para voltar ao tema-base. */\n" \
          % (nome, sel[1:])
    for (b, t), seletor in zip(zip(base, temp), (sel, "%s.dark,\n%s .dark" % (sel, sel))):
        mud = {k for k in t if k not in b or para_hex(t[k]) != para_hex(b[k])}
        if mud:
            css += "\n" + bloco(seletor, vars_cor(t, mud))
    return css


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tokens", nargs="?", help="tokens.json (DTCG) do design system")
    ap.add_argument("--saida", help="pasta de saída (padrão: <pasta do tokens.json>/gerado)")
    ap.add_argument("--temporada", help="tokens da temporada (só o que muda), gera a camada removível")
    ap.add_argument("--modelo-tema", default=str(MODELO_TEMA), help="tema.ts modelo (padrão: o da video-motion)")
    ap.add_argument("--tema-ts", help="grava só o tema do vídeo neste caminho (ex.: remotion/src/tema.ts); "
                    "se já existir, serve de modelo e o resto dele (tipo, legenda, look) é mantido")
    ap.add_argument("--nome", help="nome da marca no tema.ts (cartela sem logo); padrão: marca.nome do tokens.json. "
                    "Sem nenhum dos dois, o nome do tema.ts existente fica como está")
    ap.add_argument("--so-checar", action="store_true", help="só confere contraste, não grava nada")
    ap.add_argument("--par", nargs=2, metavar=("TEXTO", "FUNDO"), help="mede o contraste de um par e sai")
    a = ap.parse_args(argv)
    try:
        if a.par:
            return cmd_par(*a.par)
        if not a.tokens:
            ap.error("informe o tokens.json (ou --par)")
        arq = Path(a.tokens)
        raiz = ler_json(arq)
        if a.nome:
            raiz.setdefault("marca", {})["nome"] = {"$type": "string", "$value": a.nome}
        nome = nome_ds(raiz, arq)
        uso, avisos = uso_de(raiz), []
        estilo_de(raiz)  # recusa estilo desconhecido ou mais de um acento antes de gerar
        claro, escuro = paleta(raiz, "claro", avisos), paleta(raiz, "escuro", avisos)
        if not claro:
            raise Erro("tokens.json sem cor.claro")
        if not escuro and uso != "video":
            avisos.append("sem cor.escuro: o site não terá modo escuro")
        conjuntos = [("claro", claro, raiz), ("escuro", escuro, raiz)]
        temp = None
        if a.temporada:
            tarq = Path(a.temporada)
            tr = ler_json(tarq)
            tnome = slug(nome_ds(tr, tarq))
            mr = mesclar(raiz, tr)
            temp = (tnome, mr, paleta(mr, "claro", avisos), paleta(mr, "escuro", avisos) if escuro else {})
            conjuntos += [("%s claro" % tnome, temp[2], mr), ("%s escuro" % tnome, temp[3], mr)]
        tabela, falhas = ["| modo | par | razão | mínimo | resultado |", "|---|---|---|---|---|"], []
        for rot, pal, r in conjuntos:
            if not pal:
                continue
            modo_v = "escuro" if escuro and (ext(r, "estudio.video", {}) or {}).get("modo", "escuro") == "escuro" else "claro"
            video = cores_video(r, *(pal, pal))[0] if rot.endswith(modo_v) and uso != "site" else None
            ls, f, av = checar(pal, video, rot, uso)
            tabela += ls
            falhas += f
            avisos += av
        if a.tema_ts and not a.so_checar:
            alvo = Path(a.tema_ts)
            fonte = temp[1] if temp else raiz
            tc, te = (temp[2], temp[3]) if temp else (claro, escuro)
            modelo = alvo if alvo.is_file() else Path(a.modelo_tema)
            origem = arq.name + (" + " + Path(a.temporada).name if temp else "")
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_text(gerar_tema(fonte, tc, te, modelo, origem, avisos), encoding="utf-8")
            print("Gravei %s (cores, fontes, perfil e logo do design system%s)." % (alvo, " + temporada" if temp else ""))
        elif not a.so_checar:
            out = Path(a.saida) if a.saida else arq.resolve().parent / "gerado"
            out.mkdir(parents=True, exist_ok=True)
            arquivos = {"tokens.css": gerar_css(raiz, nome, claro, escuro), "fontes.css": gerar_fontes_css(raiz),
                        "tailwind.css": gerar_tailwind(raiz, claro, escuro),
                        "tema.ts": gerar_tema(raiz, claro, escuro, Path(a.modelo_tema), arq.name, avisos),
                        "contraste.md": "# Contraste WCAG: %s\n\n%s\n" % (nome, "\n".join(tabela))}
            if uso != "site":
                arquivos["video.css"] = gerar_video_css(raiz, claro, escuro)
            if temp:
                tnome, mr, tc, te = temp
                arquivos["temporada-%s.css" % tnome] = gerar_temporada_css(tnome, (claro, escuro), (tc, te))
                arquivos["tema-%s.ts" % tnome] = gerar_tema(mr, tc, te, Path(a.modelo_tema), "%s + %s" % (arq.name, Path(a.temporada).name), [])
            for n, txt in arquivos.items():
                (out / n).write_text(txt, encoding="utf-8")
            if AMOSTRA.is_file():
                shutil.copy2(str(AMOSTRA), str(out / "amostra.html"))
            print("Gravei em %s: %s, amostra.html" % (out, ", ".join(arquivos)))
        for x in falhas:
            print(x)
        for x in dict.fromkeys(avisos):
            print("AVISO " + x)
        print("Contraste (uso %s): %d par(es) conferido(s), %d falha(s)." % (uso, len(tabela) - 2, len(falhas)))
        if falhas:
            print("REPROVADO: ajuste as cores no tokens.json e gere de novo (texto ≥ 4.5:1; foco e gráfico ≥ 3:1).")
        return 1 if falhas else 0
    except Erro as e:
        print("ERRO " + str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
