#!/usr/bin/env python3
"""Exporta um logo SVG para todas as versões e tamanhos: cor, mono, negativo, PNGs, favicon, ícone de app e avatar.

Convenção do SVG mestre: desenhe com fill="currentColor" (e stroke, se houver); partes de cor de destaque levam
class="destaque". Assim um só arquivo gera: cor (currentColor = --cor, .destaque = --destaque), mono (preto) e
negativo (branco, para fundo escuro). Sem currentColor, só a versão cor sai (com aviso).
Texto (<text>) precisa virar curva: passe a fonte com --fonte [Familia=]arquivo.ttf (requer fontTools:
pip install fonttools). Uma linha por <text>, sem <tspan>; kerning da fonte não é aplicado (ajuste letter-spacing).

Saída em --saida:
  <nome>.svg  <nome>-cor.svg  <nome>-mono.svg  <nome>-negativo.svg    (texto já em curvas)
  png/<nome>-<versao>-<N>.png   N = lado maior em px (quadrado: 16 32 180 192 512 1024; retangular: 512 1024 2048)
  icones/ (só SVG quadrado): favicon.ico (16+32+48), favicon.svg, apple-touch-icon.png (180), icone-192/512.png,
          maskable-512.png, app-1024.png (opaco), avatar-1024.png (cabe no recorte redondo), head.html
  respiro-<nome>.png: área de respiro (x = 25% da altura do logo) para o manual
  previa-<nome>.html (+ .png com Chrome): cada versão só no fundo em que vale (cor e mono no claro, negativo no escuro;
  cor no escuro só com contraste ≥ 3:1, senão com selo NÃO USE), e o 16/32 px ampliados
Motor de render (--motor auto escolhe nesta ordem): rsvg-convert (mac: brew install librsvg; Windows: choco install
rsvg-convert ou MSYS2), cairosvg (pip install cairosvg; precisa da biblioteca cairo), Chrome/Edge/Chromium headless
(CHROME_PATH aponta outro). Todos dão fundo transparente.
Exemplos:
  python3 logo_export.py simbolo.svg --saida identidade/logo --nome simbolo --cor "#6b3e26" --destaque "#c8892b"
  python3 logo_export.py logo-h.svg --saida identidade/logo --nome logo-h --cor "#6b3e26" --fonte Fraunces-700.ttf
Sai com 2 em erro de entrada (SVG inválido, texto sem fonte, sem motor). Só biblioteca padrão (+ fontTools para texto).
"""
from __future__ import annotations

import argparse
import base64
import html
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

QUADRADO = [16, 32, 180, 192, 512, 1024]
RETANGULAR = [512, 1024, 2048]
CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
           "/Applications/Chromium.app/Contents/MacOS/Chromium",
           r"C:\Program Files\Google\Chrome\Application\chrome.exe",
           r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
NS = 'xmlns="http://www.w3.org/2000/svg"'


class Erro(Exception):
    pass


# ---------- SVG ----------

def limpar(svg: str) -> str:
    svg = re.sub(r"<\?xml[^>]*\?>|<!DOCTYPE[^>]*>|<!--.*?-->", "", svg, flags=re.S).strip()
    if not re.match(r"<svg\b", svg):
        raise Erro("não é um SVG (falta a tag <svg> na raiz)")
    return svg


def raiz(svg: str) -> str:
    return re.search(r"<svg\b[^>]*>", svg).group(0)


def caixa(svg: str):
    """(x, y, largura, altura) do viewBox (ou de width/height)."""
    tag = raiz(svg)
    m = re.search(r'viewBox="([^"]+)"', tag)
    if m:
        v = [float(x) for x in m.group(1).replace(",", " ").split()]
        return tuple(v)
    w, h = (re.search(r'\b%s="([\d.]+)' % k, tag) for k in ("width", "height"))
    if not (w and h):
        raise Erro("SVG sem viewBox nem width/height")
    return (0.0, 0.0, float(w.group(1)), float(h.group(1)))


def attr(tag: str, nome: str, padrao=None):
    m = re.search(r'\b%s="([^"]*)"' % re.escape(nome), tag)
    if m:
        return m.group(1)
    m = re.search(r'style="[^"]*\b%s\s*:\s*([^;"]+)' % re.escape(nome), tag)
    return m.group(1).strip() if m else padrao


def contornar(svg: str, fontes: dict) -> str:
    """Troca cada <text> por <path> com o contorno dos glifos (fontTools)."""
    textos = list(re.finditer(r"<text\b([^>]*)>(.*?)</text>", svg, flags=re.S))
    if not textos:
        return svg
    if re.search(r"<tspan\b", svg):
        raise Erro("<tspan> não é suportado: use um <text> por linha")
    if not fontes:
        raise Erro("o SVG tem <text>: passe --fonte [Familia=]arquivo.ttf para converter em curvas "
                   "(sem isso cada programa troca a fonte)")
    try:
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.ttLib import TTFont
    except ImportError:
        raise Erro("texto em curvas precisa do fontTools: pip install fonttools (Windows: py -m pip install fonttools)")
    cache = {}
    for m in reversed(textos):
        tag, txt = m.group(1), html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        fam = (attr(tag, "font-family", "") or "").split(",")[0].strip(" '\"")
        arq = fontes.get(fam) or fontes.get("") or (next(iter(fontes.values())) if len(fontes) == 1 else None)
        if not arq:
            raise Erro("sem --fonte para a família '%s'" % fam)
        if arq not in cache:
            f = TTFont(arq)
            cache[arq] = (f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm)
        gs, cmap, upm = cache[arq]
        num = lambda k, p: float(re.sub(r"px$", "", str(attr(tag, k, p))))
        x, y, tam, esp = num("x", 0), num("y", 0), num("font-size", 16), num("letter-spacing", 0)
        s = tam / upm
        nomes = []
        for ch in txt:
            if ord(ch) not in cmap:
                raise Erro("a fonte %s não tem o caractere %r" % (Path(arq).name, ch))
            nomes.append(cmap[ord(ch)])
        largura = sum(gs[n].width for n in nomes) * s + esp * max(0, len(nomes) - 1)
        x -= largura * {"middle": 0.5, "end": 1.0}.get(attr(tag, "text-anchor", "start"), 0.0)
        caneta = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        for n in nomes:
            gs[n].draw(TransformPen(caneta, (s, 0, 0, -s, x, y)))
            x += gs[n].width * s + esp
        extras = " ".join('%s="%s"' % (k, attr(tag, k)) for k in ("fill", "stroke", "class", "transform", "opacity")
                          if attr(tag, k) is not None)
        svg = svg[:m.start()] + '<path %s d="%s"/>' % (extras, caneta.getCommands()) + svg[m.end():]
    return svg


def versao(svg: str, tinta: str, destaque: str = None) -> str:
    out = svg.replace("currentColor", tinta)
    if destaque and re.search(r'class="[^"]*\bdestaque\b', out):
        tag = raiz(out)
        out = out.replace(tag, tag + "<style>.destaque{fill:%s}</style>" % destaque, 1)
    return out


def emoldurar(svg: str, fundo: str, fracao: float) -> str:
    """Centraliza o desenho num quadrado com fundo sólido, ocupando `fracao` do lado."""
    x, y, w, h = caixa(svg)
    lado = 1000.0
    k = lado * fracao / max(w, h)
    iw, ih = w * k, h * k
    tag = raiz(svg)
    nova = re.sub(r'\s(?:width|height|x|y)="[^"]*"', "", tag)
    nova = nova[:-1] + ' x="%g" y="%g" width="%g" height="%g">' % ((lado - iw) / 2, (lado - ih) / 2, iw, ih)
    if "viewBox" not in nova:
        nova = nova[:-1] + ' viewBox="%g %g %g %g">' % (x, y, w, h)
    return '<svg %s viewBox="0 0 1000 1000"><rect width="1000" height="1000" fill="%s"/>%s</svg>' % (
        NS, fundo, svg.replace(tag, nova, 1))


def respiro(svg: str) -> str:
    """Diagrama da área de respiro: logo + margem x = 25% da altura, tracejada, com o quadrado x no canto."""
    x, y, w, h = caixa(svg)
    m = 0.25 * h
    W, H = w + 4 * m, h + 4 * m
    tag = raiz(svg)
    nova = re.sub(r'\s(?:width|height|x|y)="[^"]*"', "", tag)
    nova = nova[:-1] + ' x="%g" y="%g" width="%g" height="%g">' % (2 * m, 2 * m, w, h)
    if "viewBox" not in nova:
        nova = nova[:-1] + ' viewBox="%g %g %g %g">' % (x, y, w, h)
    traco = max(w, h) / 400
    return ('<svg %s viewBox="0 0 %g %g"><rect width="%g" height="%g" fill="#ffffff"/>'
            '<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="#d0342c" stroke-width="%g" stroke-dasharray="%g %g"/>'
            '<rect x="%g" y="%g" width="%g" height="%g" fill="#d0342c" fill-opacity="0.15"/>'
            '<text x="%g" y="%g" font-family="sans-serif" font-size="%g" fill="#d0342c" text-anchor="middle">x</text>%s</svg>'
            % (NS, W, H, W, H, m, m, w + 2 * m, h + 2 * m, traco, traco * 4, traco * 3, m, m, m, m, 1.5 * m, 1.75 * m,
               m * 0.7, svg.replace(tag, nova, 1)))


# ---------- render ----------

def achar_chrome():
    for c in [os.environ.get("CHROME_PATH")] + CHROMES + [shutil.which(n) for n in
                                                          ("google-chrome", "chromium", "chromium-browser", "msedge")]:
        if c and Path(c).is_file():
            return c
    return None


def escolher_motor(pref: str = "auto"):
    ops = {"rsvg": lambda: shutil.which("rsvg-convert"), "chrome": achar_chrome}
    def cairo():
        try:
            import cairosvg  # noqa: F401
            return "cairosvg"
        except (ImportError, OSError):
            return None
    ops["cairosvg"] = cairo
    for nome in (["rsvg", "cairosvg", "chrome"] if pref == "auto" else [pref]):
        alvo = ops[nome]()
        if alvo:
            return nome, alvo
    raise Erro("nenhum motor de render: instale rsvg-convert (brew install librsvg), cairosvg (pip install cairosvg) "
               "ou o Chrome" if pref == "auto" else "motor '%s' indisponível" % pref)


def tamanho_png(p: Path):
    d = p.read_bytes()[:24]
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        raise Erro("%s não é PNG" % p)
    return struct.unpack(">II", d[16:24])


def render(motor, svg: str, w: int, h: int, out: Path, tmp: Path):
    nome, alvo = motor
    out.parent.mkdir(parents=True, exist_ok=True)
    fonte = tmp / "r.svg"
    fonte.write_text(svg, encoding="utf-8")
    if nome == "rsvg":
        subprocess.run([alvo, "-w", str(w), "-h", str(h), "-f", "png", "-o", str(out), str(fonte)], check=True)
    elif nome == "cairosvg":
        import cairosvg
        cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(out), output_width=w, output_height=h)
    else:
        uri = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()
        pag = tmp / "r.html"
        pag.write_text('<!doctype html><html><body style="margin:0;background:transparent"><img src="%s" style="display:'
                       'block;width:%dpx;height:%dpx"></body></html>' % (uri, w, h), encoding="utf-8")
        captura(alvo, pag, w, h, out, tmp)
    if tamanho_png(out) != (w, h):
        raise Erro("%s saiu com %s, esperado %dx%d" % (out.name, tamanho_png(out), w, h))


def captura(chrome: str, pagina: Path, w: int, h: int, out: Path, tmp: Path):
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                    "--user-data-dir=%s" % (tmp / "perfil"), "--default-background-color=00000000",
                    "--force-device-scale-factor=1", "--window-size=%d,%d" % (w, h), "--virtual-time-budget=2000",
                    "--screenshot=%s" % out, pagina.resolve().as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)


def sem_alfa(p: Path) -> bool:
    """Ícone da App Store não aceita canal alfa: regrava em RGB (Pillow ou ImageMagick). False se não conseguiu."""
    try:
        from PIL import Image
        Image.open(p).convert("RGB").save(p)
        return True
    except ImportError:
        pass
    magick = shutil.which("magick")
    return bool(magick) and subprocess.run([magick, str(p), "-alpha", "off", str(p)]).returncode == 0


def ico(pngs: list) -> bytes:
    """favicon.ico com PNGs dentro (aceito por todos os navegadores atuais e pelo Windows Vista+)."""
    dados = [p.read_bytes() for p in pngs]
    cab = struct.pack("<HHH", 0, 1, len(dados))
    off, ents = 6 + 16 * len(dados), b""
    for p, d in zip(pngs, dados):
        w, h = tamanho_png(p)
        ents += struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, 1, 32, len(d), off)
        off += len(d)
    return cab + ents + b"".join(dados)


def dims(svg: str, lado: int):
    _, _, w, h = caixa(svg)
    return (lado, max(1, round(lado * h / w))) if w >= h else (max(1, round(lado * w / h)), lado)


# ---------- principal ----------

HEAD = """<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<!-- manifest.webmanifest, campo icons:
[{"src": "/icone-192.png", "sizes": "192x192", "type": "image/png"},
 {"src": "/icone-512.png", "sizes": "512x512", "type": "image/png"},
 {"src": "/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}] -->
"""


def contraste(a: str, b: str):
    """Razão WCAG entre duas cores #rrggbb (usa as funções de <skills>/design/scripts/tokens.py; sem ela, a fórmula local)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "design" / "scripts"))
        import tokens as T
        return T.razao(T.ler_cor(a), T.ler_cor(b))
    except (Exception, SystemExit):
        try:
            lum = lambda h: sum(k * ((x / 255 / 12.92) if x / 255 <= 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4)
                                for k, x in zip((0.2126, 0.7152, 0.0722), (int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))))
            la, lb = sorted((lum(a), lum(b)), reverse=True)
            return (la + 0.05) / (lb + 0.05)
        except ValueError:
            return None


def previa(nome: str, versoes: dict, pngs: list, icones: bool, escuro: str, cor: str = None) -> str:
    """Cada versão só no fundo em que vale: cor e mono no claro; negativo no escuro; cor no escuro só se a cor
    principal tiver ≥ 3:1 contra o fundo escuro (senão aparece com o selo NÃO USE)."""
    cel = lambda svgf, bg, selo="": '<div style="background:%s;padding:24px;display:flex;align-items:center;' \
        'justify-content:center;position:relative">%s<img src="%s" style="max-width:100%%;height:120px%s"></div>' % (
            bg, selo, svgf, ";opacity:.55" if selo else "")
    linhas = []
    for v, f in versoes.items():
        tiles = []
        if v != "negativo":
            tiles.append(cel(f, "#ffffff"))
        if v == "negativo":
            tiles.append('<div></div>' + cel(f, escuro))
        elif v == "cor":
            r = contraste(cor, escuro) if cor else None
            if r is not None and r >= 3:
                tiles.append(cel(f, escuro))
            elif r is not None:
                tiles.append(cel(f, escuro, '<b style="position:absolute;top:8px;right:8px;background:#c62828;color:#fff;'
                                 'padding:3px 8px;border-radius:4px;font-size:12px">NÃO USE: contraste %.1f:1 (mín. 3:1)</b>' % r))
        linhas.append("<h2>%s</h2><div class='g'>%s</div>" % (v, "".join(tiles)))
    pequenos = [p for p in pngs if re.search(r"-(16|32)\.png$", p)]
    if pequenos:
        linhas.append("<h2>16 e 32 px (tamanho real e 8x)</h2><div>%s</div>" % "".join(
            '<span style="display:inline-block;margin:8px;padding:8px;text-align:center;background:%s"><img src="%s"><br>'
            '<img src="%s" style="image-rendering:pixelated;width:%dpx"><br><small style="color:#888">%s</small></span>'
            % (escuro if "-negativo-" in p else "#ffffff", p, p, 8 * int(re.search(r"(\d+)\.png$", p).group(1)),
               Path(p).name) for p in pequenos))
    if icones:
        linhas.append("<h2>Ícones</h2><div>%s</div>" % "".join(
            '<img src="icones/%s" style="width:120px;margin:8px;%s">' % (f, r) for f, r in (
                ("app-1024.png", "border-radius:26px"), ("avatar-1024.png", "border-radius:50%"),
                ("maskable-512.png", "border-radius:50%"), ("apple-touch-icon.png", "border-radius:26px"))))
    return ("<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><title>Prévia %s</title><style>body{font:14px "
            "system-ui,sans-serif;margin:24px;background:#f4f4f4;color:#222}.g{display:grid;grid-template-columns:1fr 1fr;"
            "gap:8px}h2{font-size:14px;margin:20px 0 6px}</style></head><body>%s</body></html>\n"
            % (html.escape(nome), "".join(linhas)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg", help="logo mestre em SVG (currentColor + class=destaque)")
    ap.add_argument("--saida", required=True, help="pasta de saída")
    ap.add_argument("--nome", help="prefixo dos arquivos (padrão: nome do SVG)")
    ap.add_argument("--cor", default="#000000", help="cor da versão cor (currentColor)")
    ap.add_argument("--destaque", help="cor das partes class=destaque na versão cor")
    ap.add_argument("--fundo", default="#ffffff", help="fundo dos ícones opacos (app, apple-touch, maskable, avatar)")
    ap.add_argument("--escuro", default="#1a1a1a", help="fundo escuro da prévia (use o fundo escuro da marca)")
    ap.add_argument("--icone-versao", default="cor", choices=["cor", "mono", "negativo"], help="versão usada nos ícones")
    ap.add_argument("--tamanhos", help="lados em px separados por vírgula (padrão: depende do formato)")
    ap.add_argument("--fonte", action="append", default=[], metavar="[FAMILIA=]ARQ.ttf", help="fonte para o texto virar curva")
    ap.add_argument("--motor", default="auto", choices=["auto", "rsvg", "cairosvg", "chrome"])
    a = ap.parse_args(argv)
    try:
        src = Path(a.svg)
        if not src.is_file():
            raise Erro("arquivo não encontrado: %s" % src)
        fontes = {}
        for f in a.fonte:
            fam, _, arq = f.rpartition("=")
            if not Path(arq).is_file():
                raise Erro("fonte não encontrada: %s" % arq)
            fontes[fam.strip()] = arq
        mestre = contornar(limpar(src.read_text(encoding="utf-8")), fontes)
        caixa(mestre)
        nome, out = a.nome or src.stem, Path(a.saida)
        out.mkdir(parents=True, exist_ok=True)
        avisos = ["<%s> não é portátil (alguns motores, apps de corte e bordado ignoram): refaça com path e "
                  "fill-rule=\"evenodd\"" % t for t in sorted(set(re.findall(
                      r"<(mask|clipPath|filter|linearGradient|radialGradient|image|foreignObject)\b", mestre)))]
        versoes = {"cor": versao(mestre, a.cor, a.destaque)}
        if "currentColor" in mestre:
            versoes.update(mono=versao(mestre, "#000000"), negativo=versao(mestre, "#ffffff"))
            if re.search(r'(?:fill|stroke)\s*[=:]\s*"?\s*(?:#|rgb)', re.sub(r"<mask\b.*?</mask>", "", mestre, flags=re.S)):
                avisos.append("o SVG tem cores fixas além de currentColor: mono e negativo não ficam de uma cor só")
        else:
            avisos.append("SVG sem currentColor: só a versão cor (desenhe com fill=\"currentColor\" para ter mono e negativo)")
        (out / ("%s.svg" % nome)).write_text(mestre + "\n", encoding="utf-8")
        for v, s in versoes.items():
            (out / ("%s-%s.svg" % (nome, v))).write_text(s + "\n", encoding="utf-8")
        _, _, w, h = caixa(mestre)
        quadrado = abs(w / h - 1) < 0.05
        lados = [int(x) for x in a.tamanhos.split(",")] if a.tamanhos else (QUADRADO if quadrado else RETANGULAR)
        motor = escolher_motor(a.motor)
        tmp = Path(tempfile.mkdtemp(prefix="logo_"))
        pngs = []
        for v, s in versoes.items():
            for lado in lados:
                p = out / "png" / ("%s-%s-%d.png" % (nome, v, lado))
                render(motor, s, *dims(s, lado), p, tmp)
                pngs.append(p.relative_to(out).as_posix())
        render(motor, respiro(versoes["cor"]), *dims(respiro(versoes["cor"]), 1600), out / ("respiro-%s.png" % nome), tmp)
        if not quadrado:
            avisos.append("logo retangular: favicon e ícones saem do símbolo quadrado (rode de novo com ele)")
        else:
            ic, base = out / "icones", versoes[a.icone_versao]
            for lado in (16, 32, 48):
                render(motor, base, lado, lado, tmp / ("f%d.png" % lado), tmp)
            ic.mkdir(exist_ok=True)
            (ic / "favicon.ico").write_bytes(ico([tmp / ("f%d.png" % n) for n in (16, 32, 48)]))
            (ic / "favicon.svg").write_text(base + "\n", encoding="utf-8")
            for arq, lado, s in (("icone-192.png", 192, base), ("icone-512.png", 512, base),
                                 ("apple-touch-icon.png", 180, emoldurar(base, a.fundo, 0.70)),
                                 ("app-1024.png", 1024, emoldurar(base, a.fundo, 0.70)),
                                 ("maskable-512.png", 512, emoldurar(base, a.fundo, 0.56)),
                                 ("avatar-1024.png", 1024, emoldurar(base, a.fundo, 0.56))):
                render(motor, s, lado, lado, ic / arq, tmp)
            if not sem_alfa(ic / "app-1024.png"):
                avisos.append("app-1024.png ficou com canal alfa (a App Store recusa): instale Pillow ou ImageMagick "
                              "e rode de novo")
            (ic / "head.html").write_text(HEAD, encoding="utf-8")
        svgs = {v: "%s-%s.svg" % (nome, v) for v in versoes}
        (out / ("previa-%s.html" % nome)).write_text(previa(nome, svgs, pngs, quadrado, a.escuro, a.cor if "currentColor" in mestre else None), encoding="utf-8")
        chrome = achar_chrome()
        if chrome:
            captura(chrome, out / ("previa-%s.html" % nome), 1100, 100 + 212 * len(versoes) + (1000 if quadrado else 0), out / ("previa-%s.png" % nome), tmp)
        shutil.rmtree(str(tmp), ignore_errors=True)
        print("Motor: %s. Gravei em %s: %d SVG, %d PNG%s, previa-%s.html%s." % (
            motor[0], out, len(versoes) + 1, len(pngs), ", icones/" if quadrado else "", nome,
            " e .png" if chrome else ""))
        for x in avisos:
            print("AVISO " + x)
        print("Olhe a prévia e o 16 px ampliado antes de mostrar: o símbolo ainda se reconhece?")
        return 0
    except Erro as e:
        print("ERRO " + str(e), file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as e:
        print("ERRO o motor de render falhou: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
