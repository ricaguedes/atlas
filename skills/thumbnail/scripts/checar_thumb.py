#!/usr/bin/env python3
"""Confere capas prontas (thumbnail de YouTube, capa de Shorts/Reels/TikTok) e monta a folha em tamanho pequeno.

Uso:
  checar_thumb.py capa_a.png [capa_b.png ...] [--plataforma youtube|shorts|reels|tiktok] [--titulo "..."]
                  [--texto "..."] [--sem-texto img.png | --caixa x,y,w,h] [--folha folha.png] [--referencia img ...]
                  [--relatorio checagem.md] [--zoom 1]
Para cada capa X.png procura ao lado X.meta.json ({"texto": ..., "plataforma": ...}) e X_sem-texto.png, que o
capa.py grava: com a versão sem texto a diferença das duas acha os pixels do texto (contraste, altura da letra,
canto e recorte). Sem ela, --caixa dá a área do texto (contraste aproximado); sem nada, o contraste não é medido.
Mede: formato, proporção e resolução, peso, borda que some no tema claro/escuro, saturação, poluição (bordas),
nitidez na miniatura, canto da duração (16:9), recorte 4:5 (9:16), nº de palavras e repetição do título.
Precisa: Python 3.9+, Pillow (pip install pillow) e ffmpeg no PATH (mac: brew install ffmpeg; Windows:
winget install Gyan.FFmpeg) para a densidade de bordas, que vem de <skills>/video-revisao/scripts/entrega.py.
Códigos: 0 sem erro (avisos podem existir); 1 alguma capa reprovou; 2 erro de uso.
"""
import argparse
import json
import os
import re
import sys
import unicodedata

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat
except ImportError:
    sys.exit("Falta o Pillow: pip install pillow")

_SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_SKILLS, "video-revisao", "scripts"))
try:
    from entrega import densidade_bordas  # fonte única da medida de detalhe por região (ffmpeg edgedetect)
except Exception:  # skill video-revisao ausente: as medidas de bordas viram "não medido"
    densidade_bordas = None

PLATAFORMAS = {  # proporção, lado mínimo (largura no 16:9, altura no 9:16), lado recomendado
    "youtube": (16 / 9, 640, 1280), "shorts": (9 / 16, 640, 1920),
    "reels": (9 / 16, 1080, 1920), "tiktok": (9 / 16, 1080, 1920),
}
LIMITE_MB, ALVO_MB = 50, 2
CANTO = (0.18, 0.15)            # canto inferior direito coberto pela duração no YouTube (largura, altura)
GRADE = (285 / 1920, 1635 / 1920)  # faixa vertical do recorte 4:5 no 9:16 (contrato do vídeo)
FAIXA_LIMITE = 0.5              # mesmo critério do entrega.py: faixa cortada com detalhe > 50% do centro
PALAVRAS_OK, PALAVRAS_ERRO = 3, 6
CONTRASTE_ERRO, CONTRASTE_OK = 3.0, 4.5
LETRA = {"youtube": (0.05, 0.08), "vertical": (0.025, 0.04)}   # altura da letra / altura da capa: (erro, aviso)
MINORIA = 0.005                 # menor fração de pixels da máscara que conta como grupo (letra pequena dentro de faixa)
DENSO = 0.75                    # máscara que preenche ≥ 75% da própria caixa = faixa sólida atrás do texto
DIFF_TEXTO = 16                 # diferença mínima (0–255) entre capa e versão sem texto para contar como texto
FUNDO_CLARO, FUNDO_ESCURO = (255, 255, 255), (15, 15, 15)
VAZIAS = {"a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "que", "em", "no", "na", "um", "uma", "para",
          "com", "por", "como", "se", "nao", "the", "to", "of", "and", "in"}


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def razao(l1, l2):
    """Razão de contraste WCAG entre dois cinzas sRGB (0–255)."""
    a, b = lin(l1) + 0.05, lin(l2) + 0.05
    return max(a, b) / min(a, b)


def norm(p):
    p = unicodedata.normalize("NFD", p.lower())
    return "".join(c for c in p if unicodedata.category(c) != "Mn")


def palavras(t):
    return [w for w in re.findall(r"[\w$%]+", t or "", re.UNICODE)]


def otsu(hist, com_corte=False):
    """Divide um histograma de 256 cinzas em dois grupos: devolve [(peso, média), (peso, média)] (e o corte)."""
    total = sum(hist)
    if not total:
        return ([], 0) if com_corte else []
    soma = sum(i * h for i, h in enumerate(hist))
    melhor, corte, wb, sb = -1.0, 0, 0, 0.0
    for i, h in enumerate(hist):
        wb += h
        sb += i * h
        wf = total - wb
        if not wb or not wf:
            continue
        var = wb * wf * (sb / wb - (soma - sb) / wf) ** 2
        if var > melhor:
            melhor, corte = var, i
    grupos = []
    for faixa in (range(0, corte + 1), range(corte + 1, 256)):
        w = sum(hist[i] for i in faixa)
        if w:
            grupos.append((w / total, sum(i * hist[i] for i in faixa) / w))
    return (grupos, corte) if com_corte else grupos


def mascara_texto(img, sem_texto):
    """Pixels onde a capa difere da versão sem texto (o texto e o que veio com ele: contorno, faixa)."""
    if sem_texto.size != img.size:
        sem_texto = sem_texto.resize(img.size, Image.LANCZOS)
    d = ImageChops.difference(img, sem_texto).split()
    m = ImageChops.lighter(ImageChops.lighter(d[0], d[1]), d[2])
    return m.point(lambda v: 255 if v > DIFF_TEXTO else 0).filter(ImageFilter.MinFilter(3)), sem_texto


def faixas_de_linha(mask):
    """Alturas (px) das linhas de texto: sequências de linhas da imagem com pixels de texto."""
    w, h = mask.size
    perfil = list(mask.resize((1, h), Image.BOX).getdata())
    faixas, ini = [], None
    for y, v in enumerate(perfil + [0]):
        if v > 2 and ini is None:
            ini = y
        elif v <= 2 and ini is not None:
            faixas.append(y - ini)
            ini = None
    return [f for f in faixas if f >= max(4, h * 0.01)]


def altura_letra(cinza, mask):
    """Altura (px) de cada linha de texto. Com contorno ou faixa atrás (2 grupos fortes de cinza na máscara) mede
    cada grupo e fica com o menor: a letra, não a caixa da faixa nem a letra engordada pelo contorno."""
    g, corte = otsu(cinza.histogram(mask=mask), com_corte=True)
    if len(g) < 2 or min(g[0][0], g[1][0]) < MINORIA:
        return faixas_de_linha(mask)
    por_grupo = []
    for f in (lambda v: 255 if v <= corte else 0, lambda v: 255 if v > corte else 0):
        linhas = faixas_de_linha(ImageChops.multiply(mask, cinza.point(f)))
        if linhas:
            por_grupo.append(linhas)
    return min(por_grupo, key=lambda l: max(l)) if por_grupo else []


def contraste_texto(cinza, fundo_cinza, mask):
    """Razão de contraste do texto. Máscara que preenche a própria caixa (faixa atrás do texto, ou --caixa): letra ×
    faixa. Senão, a maior entre letra × contorno (2 grupos fortes) e letra × o que está atrás na versão sem texto.
    Limite: letra fraca com contorno forte passa; olhe a folha."""
    g = otsu(cinza.histogram(mask=mask))
    if not g:
        return None, ""
    dois = len(g) == 2 and min(g[0][0], g[1][0]) >= MINORIA
    if dois and ImageStat.Stat(mask.crop(mask.getbbox())).mean[0] / 255 >= DENSO:
        return razao(g[0][1], g[1][1]), "letra × faixa"
    melhor = (None, "")
    if dois and min(g[0][0], g[1][0]) >= 0.2:
        melhor = (razao(g[0][1], g[1][1]), "letra × contorno")
    if fundo_cinza is not None:
        atras = fundo_cinza.histogram(mask=mask)
        n, acc, med = sum(atras), 0, 0
        for i, c in enumerate(atras):
            acc += c
            if acc >= n / 2:
                med = i
                break
        r = razao(max(g, key=lambda x: x[0])[1], med)
        if melhor[0] is None or r > melhor[0]:
            melhor = (r, "letra × fundo")
    return melhor


def bordas(path, img, x, y, w, h):
    if densidade_bordas is None:
        return None
    return densidade_bordas(path, "%d:%d:%d:%d" % (w, h, x, y))


def ler_meta(path):
    base = os.path.splitext(path)[0]
    meta = {}
    if os.path.isfile(base + ".meta.json"):
        with open(base + ".meta.json", encoding="utf-8") as f:
            meta = json.load(f)
    st = base + "_sem-texto.png"
    return meta, (st if os.path.isfile(st) else None)


def checar_arquivo(path, img, plat, r):
    """Formato, proporção, resolução e peso."""
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png") or img.format not in ("JPEG", "PNG"):
        r.append(("erro", "formato", "%s (%s): use JPG ou PNG" % (ext, img.format)))
    if (img.mode in ("RGBA", "LA") or "transparency" in img.info) and img.convert("RGBA").getextrema()[3][0] < 255:
        r.append(("aviso", "formato", "tem transparência: a rede põe um fundo que você não escolheu; exporte sem alfa"))
    prop, minimo, recom = PLATAFORMAS[plat]
    w, h = img.size
    if abs(w / h - prop) > 0.01 * prop:
        r.append(("erro", "proporção", "%d×%d não é %s" % (w, h, "16:9" if prop > 1 else "9:16")))
    lado = w if prop > 1 else h
    if lado < minimo:
        r.append(("erro", "resolução", "%d px no lado de referência; mínimo %d" % (lado, minimo)))
    elif lado < recom:
        r.append(("aviso", "resolução", "%d px; recomendado ≥ %d" % (lado, recom)))
    mb = os.path.getsize(path) / 1e6
    if mb > LIMITE_MB:
        r.append(("erro", "peso", "%.1f MB; limite %d MB" % (mb, LIMITE_MB)))
    elif mb > ALVO_MB:
        r.append(("aviso", "peso", "%.1f MB; alvo ≤ %d MB (JPG qualidade 90 resolve)" % (mb, ALVO_MB)))
    return mb


def checar_feed(path, img, rgb, r, med):
    """Borda que some no tema claro/escuro, saturação, nitidez na miniatura e poluição."""
    w, h = rgb.size
    cinza = rgb.convert("L")
    tira = [cinza.crop(c) for c in ((0, 0, w, 10), (0, h - 10, w, h), (0, 0, 10, h), (w - 10, 0, w, h))]
    hist = [sum(x) for x in zip(*[t.histogram() for t in tira])]
    n = sum(hist)
    claro, escuro = sum(hist[236:]) / n, sum(hist[:20]) / n
    med["borda_clara"], med["borda_escura"] = round(claro, 2), round(escuro, 2)
    if claro > 0.6 or escuro > 0.6:
        r.append(("aviso", "feed", "borda %s em %d%% do contorno: some no tema %s do YouTube" % (
            "branca" if claro > 0.6 else "preta", 100 * max(claro, escuro), "claro" if claro > 0.6 else "escuro")))
    sat = ImageStat.Stat(rgb.convert("HSV").split()[1]).mean[0] / 255
    med["saturacao"] = round(sat, 2)
    if sat < 0.15:
        r.append(("aviso", "cor", "saturação média %.2f: capa lavada some no feed" % sat))
    peq = rgb.resize((320, round(320 * h / w)), Image.LANCZOS).convert("L")
    lap = peq.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], 1, 128))
    nit = ImageStat.Stat(lap).var[0]
    med["nitidez_320"] = round(nit, 1)
    if nit < 40:
        r.append(("aviso", "nitidez", "pouca definição em 320 px (variância %.0f): sujeito borrado ou sem contraste" % nit))
    total = bordas(path, img, 0, 0, w, h)
    med["bordas_total"] = None if total is None else round(total, 2)
    if total is not None and total > 30:
        r.append(("aviso", "poluição", "muito detalhe (bordas %.1f): mais de um ponto focal?" % total))
    return total


def checar_palavras(texto, titulo, r, med):
    p = palavras(texto)
    med["palavras"] = len(p)
    if len(p) >= PALAVRAS_ERRO:
        r.append(("erro", "texto", "%d palavras na capa; use 0–%d (o título explica, a capa provoca)" % (len(p), PALAVRAS_OK)))
    elif len(p) > PALAVRAS_OK:
        r.append(("aviso", "texto", "%d palavras; o ideal é 0–%d" % (len(p), PALAVRAS_OK)))
    if titulo and p:
        cheias = {norm(w) for w in p} - VAZIAS
        rep = cheias & ({norm(w) for w in palavras(titulo)} - VAZIAS)
        pn, tn = [norm(w) for w in p], [norm(w) for w in palavras(titulo)]
        if any(tn[i:i + len(pn)] == pn for i in range(len(tn) - len(pn) + 1)):
            r.append(("erro", "pacote", "o texto da capa repete o título: a capa deve complementar"))
        elif len(rep) >= 2:
            r.append(("aviso", "pacote", "repete do título: %s" % ", ".join(sorted(rep))))


def checar_texto_imagem(path, img, rgb, plat, texto, st_path, caixa, r, med):
    """Contraste, altura da letra, canto da duração e recorte 4:5, a partir dos pixels do texto."""
    w, h = rgb.size
    cinza, fundo, mask = rgb.convert("L"), None, None
    if st_path:
        mask, st = mascara_texto(rgb, Image.open(st_path).convert("RGB"))
        fundo = st.convert("L")
    elif caixa:
        x, y, cw, ch = caixa
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rectangle((x, y, x + cw - 1, y + ch - 1), fill=255)
    vertical = PLATAFORMAS[plat][0] < 1
    bbox = mask.getbbox() if mask else None
    if texto and st_path and not bbox:
        r.append(("erro", "contraste", "o texto não aparece: difere quase nada do fundo (ou ficou fora da capa)"))
    if bbox:
        med["texto_caixa"] = [bbox[0], bbox[1], bbox[2] - bbox[0], bbox[3] - bbox[1]]
        c, modo = contraste_texto(cinza, fundo, mask)
        if c is not None:
            med["contraste"], med["contraste_modo"] = round(c, 2), modo
            if c < CONTRASTE_ERRO:
                r.append(("erro", "contraste", "%.1f:1 (%s); mínimo %.1f:1, ideal ≥ %.1f:1" % (c, modo, CONTRASTE_ERRO, CONTRASTE_OK)))
            elif c < CONTRASTE_OK:
                r.append(("aviso", "contraste", "%.1f:1 (%s); ideal ≥ %.1f:1 ou contorno" % (c, modo, CONTRASTE_OK)))
    if mask and st_path and bbox:
        linhas = altura_letra(cinza, mask)
        if linhas:
            alt = min(linhas) / h
            e, a = LETRA["vertical" if vertical else "youtube"]
            med["letra_pct"], med["letra_px_miniatura"] = round(100 * alt, 1), round(alt * (180 if vertical else 94), 1)
            if alt < e:
                r.append(("erro", "legibilidade", "letra com %.1f%% da altura (%.0f px na miniatura): não lê pequeno" % (100 * alt, med["letra_px_miniatura"])))
            elif alt < a:
                r.append(("aviso", "legibilidade", "letra com %.1f%% da altura; ideal ≥ %.0f%%" % (100 * alt, 100 * a)))
    if not vertical:
        cw, ch = round(w * CANTO[0]), round(h * CANTO[1])
        if mask and bbox and ImageStat.Stat(mask.crop((w - cw, h - ch, w, h))).mean[0] > 255 * 0.01:
            r.append(("erro", "canto", "texto no canto inferior direito: a duração cobre"))
        else:
            canto, tot = bordas(path, img, w - cw, h - ch, cw, ch), med.get("bordas_total")
            med["bordas_canto"] = None if canto is None else round(canto, 2)
            if canto is not None and tot and canto > 1.5 * tot and canto > 8:
                r.append(("aviso", "canto", "detalhe no canto da duração (%.1f contra %.1f na capa): algo importante ali?" % (canto, tot)))
    else:
        y0, y1 = round(h * GRADE[0]), round(h * GRADE[1])
        if mask and bbox and (bbox[1] < y0 - 2 or bbox[3] > y1 + 2):
            r.append(("erro", "recorte", "texto fora do centro 4:5 (y %d–%d): a grade do perfil corta" % (y0, y1)))
        centro = bordas(path, img, 0, y0, w, y1 - y0)
        for nome, yy, hh in (("topo", 0, y0), ("base", y1, h - y1)):
            f = bordas(path, img, 0, yy, w, hh)
            if centro and f is not None and f > FAIXA_LIMITE * centro:
                r.append(("aviso", "recorte", "faixa %s fora do 4:5 com detalhe (%.1f contra %.1f no centro)" % (nome, f, centro)))


def checar(path, plat=None, texto=None, titulo=None, sem_texto=None, caixa=None):
    """Devolve {'arquivo', 'plataforma', 'itens': [(nivel, item, msg)], 'medidas': {...}}."""
    meta, st_auto = ler_meta(path)
    # o .meta.json do capa.py vence: cada capa tem o seu título casado; os argumentos valem para capa sem ele
    plat = meta.get("plataforma") or plat or "youtube"
    texto = meta.get("texto", "") if texto is None or "texto" in meta else texto
    titulo = meta.get("titulo") or titulo
    st = sem_texto or st_auto
    img = Image.open(path)
    rgb = img.convert("RGB")
    r, med = [], {}
    med["peso_mb"] = round(checar_arquivo(path, img, plat, r), 2)
    med["tamanho"] = "%dx%d" % img.size
    checar_feed(path, img, rgb, r, med)
    checar_palavras(texto, titulo, r, med)
    checar_texto_imagem(path, img, rgb, plat, texto, st, caixa, r, med)
    if texto and not st and not caixa:
        r.append(("info", "contraste", "não medido: gere pelo capa.py (versão sem texto) ou passe --caixa x,y,w,h"))
    return {"arquivo": path, "plataforma": plat, "texto": texto, "itens": r, "medidas": med}


def selo_duracao(d, x, y, w, h):
    """Desenha um '12:34' no canto como o YouTube, para a folha mostrar o que fica coberto."""
    bw, bh, m = max(22, round(w * 0.12)), max(10, round(h * 0.09)), max(2, round(w * 0.012))
    d.rounded_rectangle((x + w - bw - m, y + h - bh - m, x + w - m, y + h - m), radius=2, fill=(0, 0, 0))
    try:
        d.text((x + w - m - bw / 2, y + h - m - bh / 2), "12:34", fill=(255, 255, 255), font=fonte(max(7, bh - 3)), anchor="mm")
    except ValueError:  # fonte bitmap (Pillow antigo) não aceita âncora
        d.text((x + w - m - bw + 2, y + h - m - bh), "12:34", fill=(255, 255, 255), font=fonte(max(7, bh - 3)))


def fonte(tam):
    try:
        return ImageFont.load_default(size=tam)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def folha(capas, saida, zoom=1):
    """Cada capa em 168×94 e 320×180 (vertical: altura 94 e 180) sobre o fundo claro e o escuro do YouTube."""
    alturas, pad, rot = (94, 180), 16, 18
    linhas = []
    for c in capas:
        im = Image.open(c["arquivo"]).convert("RGB")
        vert = im.width < im.height
        tam = [(round(a * im.width / im.height), a) for a in alturas]
        linhas.append((c, im, vert, tam))
    larg = max([pad + 2 * (sum(w for w, _ in l[3]) + 4 * pad) for l in linhas] + [400])
    alt = sum(rot + max(a for _, a in l[3]) + 2 * pad + pad // 2 for l in linhas) + pad
    out = Image.new("RGB", (larg, alt), (128, 128, 128))
    d = ImageDraw.Draw(out)
    y = pad
    for c, im, vert, tam in linhas:
        d.text((pad, y), os.path.basename(c["arquivo"]) + ("  [referência]" if c.get("ref") else ""), fill=(0, 0, 0), font=fonte(13))
        y += rot + pad // 2
        x = 0
        for cor in (FUNDO_CLARO, FUNDO_ESCURO):
            bw = sum(w for w, _ in tam) + 3 * pad
            bh = max(a for _, a in tam) + 2 * pad
            d.rectangle((x + pad // 2, y - pad // 2, x + pad // 2 + bw, y - pad // 2 + bh), fill=cor)
            xx = x + pad
            for w, a in tam:
                out.paste(im.resize((w, a), Image.LANCZOS), (xx, y + pad // 2))
                if not vert:
                    selo_duracao(d, xx, y + pad // 2, w, a)
                xx += w + pad
            x += bw + pad
        y += max(a for _, a in tam) + 2 * pad
    if zoom > 1:
        out = out.resize((out.width * zoom, out.height * zoom), Image.NEAREST)
    out.save(saida)
    return saida


SIMBOLO = {"erro": "✘ erro", "aviso": "⚠ aviso", "info": "· info"}


def relatorio(res):
    out = ["# Checagem das capas", ""]
    for c in res:
        n = sum(1 for i in c["itens"] if i[0] == "erro")
        out.append("## %s — %s (%s)" % (os.path.basename(c["arquivo"]), "REPROVADA" if n else "aprovada", c["plataforma"]))
        out.append("")
        out.append("Texto: \"%s\" · medidas: %s" % (c["texto"], json.dumps(c["medidas"], ensure_ascii=False)))
        out.append("")
        out += ["- %s · %s: %s" % (SIMBOLO[n_], it, msg) for n_, it, msg in c["itens"]] or ["- ✔ nada a corrigir"]
        out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("\n", 1)[1])
    ap.add_argument("capas", nargs="+")
    ap.add_argument("--plataforma", choices=sorted(PLATAFORMAS))
    ap.add_argument("--texto", help="texto da capa (sobrepõe o .meta.json); vale para todas as capas")
    ap.add_argument("--titulo", help="título do vídeo (confere repetição)")
    ap.add_argument("--sem-texto", help="versão sem texto (só com 1 capa)")
    ap.add_argument("--caixa", help="x,y,w,h da área do texto (só com 1 capa)")
    ap.add_argument("--folha", help="PNG da folha comparativa em tamanho pequeno")
    ap.add_argument("--referencia", nargs="*", default=[], help="capas do nicho para a folha (não são checadas)")
    ap.add_argument("--relatorio", help="grava o relatório em markdown")
    ap.add_argument("--zoom", type=int, default=1, help="amplia a folha (pixel duplicado) só para inspecionar")
    a = ap.parse_args(argv)
    if (a.sem_texto or a.caixa) and len(a.capas) > 1:
        ap.error("--sem-texto e --caixa valem para 1 capa só")
    caixa = None
    if a.caixa:
        try:
            caixa = [int(v) for v in a.caixa.split(",")]
            assert len(caixa) == 4
        except (ValueError, AssertionError):
            ap.error("--caixa espera x,y,w,h em pixels")
    for p in a.capas + a.referencia + ([a.sem_texto] if a.sem_texto else []):
        if not os.path.isfile(p):
            ap.error("arquivo não encontrado: %s" % p)
    res = [checar(p, a.plataforma, a.texto, a.titulo, a.sem_texto, caixa) for p in a.capas]
    txt = relatorio(res)
    print(txt)
    if a.relatorio:
        with open(a.relatorio, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
    if a.folha:
        folha(res + [{"arquivo": p, "ref": True} for p in a.referencia], a.folha, a.zoom)
        print("Folha: %s (abra e olhe: entende em 1 s? qual chama mais?)" % a.folha)
    return 1 if any(i[0] == "erro" for c in res for i in c["itens"]) else 0


if __name__ == "__main__":
    sys.exit(main())
