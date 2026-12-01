#!/usr/bin/env python3
"""Gera a capa a partir de um JSON + modelo HTML de assets/ + tokens.css da marca, e confere com o checar_thumb.

Uso: capa.py capa_a.json [capa_b.json ...] [--sem-checar] [--chrome CAMINHO]
JSON (caminhos relativos à pasta do JSON):
  {"modelo": "heroi-16x9",            nome em assets/ (heroi-16x9, antes-depois-16x9, rosto-objeto-16x9,
                                       vertical-9x16) ou caminho de um .html próprio com os mesmos {{campos}}
   "tokens": "design/gerado/tokens.css", "fontes": "design/gerado/fontes.css" (opcional),
   "saida": "capa_a.png",             .png ou .jpg (JPG qualidade 90); padrão: <nome do JSON>.png
   "texto": "24h *depois*",           texto da capa (0–3 palavras); *palavra* = cor de destaque; \\n quebra linha
   "titulo": "...", "plataforma": "youtube|shorts|reels|tiktok" (padrão: youtube no 16:9, reels no 9:16),
   "campos": {"principal": "pao.png", "selo": "..."},   imagem por caminho; o resto é texto (conta palavras)
   "css": ".texto{top:120px}"}       ajuste fino opcional
Grava <saida>, <saida>_sem-texto.png (mesma capa sem texto: a checagem acha o texto pela diferença),
<saida>.meta.json e <saida>.html. Renderiza pelo motor comum <skills>/design/scripts/render.py (Chrome headless).
Precisa: Python 3.9+, Pillow (pip install pillow), Chrome/Edge/Chromium (mac: brew install --cask google-chrome;
Windows: winget install Google.Chrome) e ffmpeg para a checagem.
Códigos: 0 ok; 1 checagem ou medição reprovou (as imagens saem mesmo assim, para olhar); 2 erro de uso ou render.
"""
import argparse
import html
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(AQUI))
ASSETS = os.path.join(os.path.dirname(AQUI), "assets")
sys.path.insert(0, os.path.join(SKILLS, "design", "scripts"))
sys.path.insert(0, AQUI)
try:
    import render  # motor comum HTML -> PNG (skill design)
except ImportError:
    sys.exit("Falta <skills>/design/scripts/render.py (skill design). Instale o pacote completo.")
import checar_thumb  # noqa: E402

IMAGEM = re.compile(r"\.(png|jpe?g|webp|svg|gif|avif)$", re.I)
GRADE_9x16 = (0, 285, 1080, 1350)  # recorte 4:5 que a grade do perfil mostra (contrato do vídeo)
# Contraste e "texto sobre foto" o checar_thumb mede nos pixels (vê contorno e sombra, que o DOM não vê): saem da medição.
PIXEL = ("contraste", "texto sobre foto")
TENTATIVAS, FOLGA = 3, 60  # renders do par com/sem texto; folga (px) em volta do texto para contorno, sombra e faixa


def erro(msg):
    print("ERRO: " + msg, file=sys.stderr)
    sys.exit(2)


def uri(base, caminho):
    p = caminho if os.path.isabs(caminho) else os.path.join(base, caminho)
    if not os.path.isfile(p):
        erro("arquivo não encontrado: %s" % p)
    return render.url_de(p)  # file:// válido também no Windows e com espaço, # ou ? no caminho


def marcar(t):
    """Escapa o texto; *palavra* vira <em> (cor de destaque) e \\n vira quebra de linha."""
    t = html.escape(t or "")
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t).replace("\n", "<br>")


def modelo_html(nome, base):
    for p in (os.path.join(ASSETS, nome + ".html"), os.path.join(ASSETS, nome), os.path.join(base, nome)):
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                return f.read()
    erro("modelo não encontrado: %s (em assets/: %s)" % (nome, ", ".join(sorted(
        f[:-5] for f in os.listdir(ASSETS) if f.endswith(".html")))))


def diferenca_fora_do_texto(png, png_st, textos):
    """Fração da capa que muda entre as duas versões longe de qualquer texto medido. Deve ser 0: se não for, o
    Chrome entregou um quadro incompleto (faixa branca, imagem por carregar) e a checagem acharia texto onde não há."""
    from PIL import Image, ImageDraw
    a = Image.open(png).convert("RGB")
    mask = checar_thumb.mascara_texto(a, Image.open(png_st).convert("RGB"))[0]
    d = ImageDraw.Draw(mask)
    for t in textos:
        d.rectangle((t["x"] - FOLGA, t["y"] - FOLGA, t["x"] + t["l"] + FOLGA, t["y"] + t["a"] + FOLGA), fill=0)
    hist = mask.histogram()
    return sum(hist[1:]) / float(a.width * a.height)


def montar(cfg, base, classe):
    """Preenche o modelo. Devolve (html, largura, altura, texto visível)."""
    h = modelo_html(cfg.get("modelo") or erro("falta 'modelo'"), base)
    m = re.search(r"html, body \{[^}]*width: (\d+)px; height: (\d+)px", h)
    if not m:
        erro("o modelo precisa declarar 'html, body { ... width: Npx; height: Npx; }'")
    fontes = cfg.get("fontes")
    textos = [cfg.get("texto") or ""]
    valores = {"classe": classe, "tokens": uri(base, cfg.get("tokens") or erro("falta 'tokens' (tokens.css da design)")),
               "fontes": '<link rel="stylesheet" href="%s">' % uri(base, fontes) if fontes else "",
               "texto": marcar(cfg.get("texto")), "css": cfg.get("css", "")}
    for k, v in (cfg.get("campos") or {}).items():
        if isinstance(v, str) and IMAGEM.search(v):
            valores[k] = uri(base, v)
        else:
            valores[k] = marcar(str(v))
            textos.append(str(v))
    faltam = [k for k in re.findall(r'src="\{\{(\w+)\}\}"', h) if k not in valores]
    if faltam:
        erro("faltam imagens em 'campos': %s" % ", ".join(faltam))
    h = re.sub(r"\{\{(\w+)\}\}", lambda x: valores.get(x.group(1), ""), h)
    visivel = " ".join(t.replace("*", "").replace("\n", " ") for t in textos if t).strip()
    return h, int(m.group(1)), int(m.group(2)), visivel


def gerar(json_path, chrome=None):
    base = os.path.dirname(os.path.abspath(json_path))
    with open(json_path, encoding="utf-8") as f:
        cfg = json.load(f)
    saida = os.path.join(base, cfg.get("saida") or os.path.splitext(os.path.basename(json_path))[0] + ".png")
    raiz = os.path.splitext(saida)[0]
    html_ok, w, h, visivel = montar(cfg, base, "")
    html_st = montar(cfg, base, "sem-texto")[0]
    plat = cfg.get("plataforma") or ("youtube" if w > h else "reels")
    pag, pag_st = raiz + ".html", raiz + "_sem-texto.html"
    for p, conteudo in ((pag, html_ok), (pag_st, html_st)):
        with open(p, "w", encoding="utf-8") as f:
            f.write(conteudo)
    medida = render.medir(pag, w, h, area=None if w > h else GRADE_9x16, minimo_px=40, chrome=chrome)
    png = raiz + ".png" if saida.lower().endswith(".png") else raiz + "_render.png"
    for _ in range(TENTATIVAS):
        render.html_para_png(pag, png, w, h, chrome)
        render.html_para_png(pag_st, raiz + "_sem-texto.png", w, h, chrome)
        sobra = diferenca_fora_do_texto(png, raiz + "_sem-texto.png", medida.get("textos") or [])
        if sobra <= 0.001:
            break
    else:
        medida.setdefault("falhas", []).append(
            "render instável: as versões com e sem texto diferem fora do texto (%.1f%% da capa); rode de novo" % (100 * sobra))
    os.remove(pag_st)
    if png != saida:  # JPG de entrega a partir do PNG renderizado
        from PIL import Image
        Image.open(png).convert("RGB").save(saida, "JPEG", quality=90, optimize=True)
        os.remove(png)
    with open(raiz + ".meta.json", "w", encoding="utf-8") as f:
        json.dump({"texto": visivel, "titulo": cfg.get("titulo", ""), "plataforma": plat,
                   "modelo": cfg.get("modelo")}, f, ensure_ascii=False, indent=1)
    return saida, plat, medida


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("\n", 1)[1])
    ap.add_argument("jsons", nargs="+")
    ap.add_argument("--sem-checar", action="store_true", help="só gera, sem rodar o checar_thumb")
    ap.add_argument("--chrome", help="caminho do Chrome/Edge/Chromium")
    a = ap.parse_args(argv)
    reprovou = False
    for j in a.jsons:
        if not os.path.isfile(j):
            erro("JSON não encontrado: %s" % j)
        try:
            saida, plat, medida = gerar(j, a.chrome)
        except render.ErroRender as e:
            erro(str(e))
        print("Gerei %s" % saida)
        for nivel in ("falhas", "avisos"):
            itens = [i for i in medida.get(nivel) or [] if not i.startswith(PIXEL)]
            for item in itens:
                print("  layout %s: %s" % ("falha" if nivel == "falhas" else "aviso", item))
            reprovou |= nivel == "falhas" and bool(itens)
        if not a.sem_checar:
            c = checar_thumb.checar(saida, plat)
            print(checar_thumb.relatorio([c]).split("\n", 2)[2])
            reprovou |= any(i[0] == "erro" for i in c["itens"])
    return 1 if reprovou else 0


if __name__ == "__main__":
    sys.exit(main())
