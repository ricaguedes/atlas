#!/usr/bin/env python3
"""Gera os cards PNG (4:5 por padrão) de um carrossel com a marca do cliente, e confere o resultado.

Fluxo: carrossel.json + tokens da marca -> HTML (assets/carrossel.modelo.html) -> Chrome headless -> NN.png.
Antes de renderizar o Chrome mede o HTML e reprova: texto estourando, fonte abaixo do mínimo, texto fora da
margem segura (90 px), contraste abaixo de AA (4,5:1; 3:1 para texto grande) e fonte da marca que não carregou.

Formato (campo "formato" do JSON): 4x5 (padrão, 1080x1350: feed, carrossel, LinkedIn), 1x1 (1080x1080), 9x16 (1080x1920: stories,
TikTok em fotos).
Uso: carrossel.py <carrossel.json> --saida <pasta> [--projeto <pasta>] [--tokens tokens.json]
                  [--temporada X.tokens.json] [--chrome caminho] [--so-html]
  projeto: raiz onde ficam acervo/, marca/ e licencas.md (padrão: pasta atual). `imagem` e `marca.logo` do JSON são
           relativos a ela. Toda imagem precisa de linha em licencas.md (acervo) ou de "propria": true no card
           (foto do próprio cliente, com autorização de quem aparece). Sai creditos.md com o texto de crédito.
  tokens: --tokens > ./design/tokens.json > <estudio>/clientes/<ativo>/marca/tokens.json (ESTUDIO_DIR muda o estudio).
  chrome: --chrome > $CHROME > Chrome/Edge/Chromium instalado (mac, Windows, Linux).
Saída: <pasta>/01.png ... NN.png, creditos.md, <pasta>/_html/carrossel.html (abra no navegador; ?card=2 mostra só o card 2).
Códigos: 0 ok; 1 conferência reprovou (PNGs saem mesmo assim, para olhar); 2 erro (sem Chrome, JSON ou tokens inválidos).
JSON: veja assets/carrossel.modelo.json. Só biblioteca padrão (Python 3.9+; no Windows use `python`).
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]  # <skills> = pasta-mãe da pasta desta skill
MODELO = Path(__file__).resolve().parent.parent / "assets" / "carrossel.modelo.html"
TOKENS_PY = SKILLS / "design" / "scripts" / "tokens.py"
# formato: (largura, altura, margem de cima, margem de baixo, altura mínima da foto, escala do título). 9x16 segue a zona segura do contrato (y 220-1400).
FORMATOS = {"4x5": (1080, 1350, 104, 104, 480, 1), "1x1": (1080, 1080, 88, 88, 300, 0.74), "9x16": (1080, 1920, 220, 520, 520, 1)}
FUNDOS = {"primaria", "destaque", "claro", "suave"}
PADRAO_FUNDO = {"capa": "primaria", "ideia": "claro", "cta": "primaria"}
CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
           "/Applications/Chromium.app/Contents/MacOS/Chromium",
           r"C:\Program Files\Google\Chrome\Application\chrome.exe",
           r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
           r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
           r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
CHROMES_PATH = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]


def erro(msg: str, codigo: int = 2):
    print("ERRO: " + msg, file=sys.stderr)
    sys.exit(codigo)


def achar_chrome(pedido: str | None) -> str:
    for c in [pedido, os.environ.get("CHROME")]:
        if c:
            if Path(c).is_file() or shutil.which(c):
                return c
            erro("Chrome não encontrado em %s" % c)
    for c in CHROMES:
        if Path(c).is_file():
            return c
    for n in CHROMES_PATH:
        if shutil.which(n):
            return shutil.which(n)
    erro("Chrome/Edge/Chromium não encontrado. Instale (mac: brew install --cask google-chrome; Windows: "
         "winget install Google.Chrome) ou passe --chrome <caminho>.")


def achar_tokens(pedido: str | None) -> Path:
    cands = [Path(pedido)] if pedido else [Path("design/tokens.json")]
    estudio = Path(os.environ.get("ESTUDIO_DIR") or Path.home() / ".config" / "estudio")
    ativo = estudio / "ativo.txt"
    if not pedido and ativo.is_file():
        cands.append(estudio / "clientes" / ativo.read_text(encoding="utf-8").strip() / "marca" / "tokens.json")
    for c in cands:
        if c.is_file():
            return c.resolve()
    erro("tokens.json não achado (tentei: %s). Crie o design system pela skill `design`." % ", ".join(map(str, cands)))


def gerar_tema(tokens: Path, temporada: str | None, pasta: Path) -> tuple[str, str, str]:
    """Roda o tokens.py da skill design; devolve (fontes_css, tokens_css, classe_html)."""
    cmd = [sys.executable, str(TOKENS_PY), str(tokens), "--saida", str(pasta)]
    if temporada:
        cmd += ["--temporada", temporada]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        erro("os tokens da marca reprovam no contraste; corrija pela skill `design`:\n" + r.stdout + r.stderr, 1)
    fontes = (pasta / "fontes.css").read_text(encoding="utf-8")
    css = (pasta / "tokens.css").read_text(encoding="utf-8")
    classe = ""
    if temporada:
        extra = sorted(pasta.glob("temporada-*.css"))
        if extra:
            css += "\n" + extra[0].read_text(encoding="utf-8")
            classe = extra[0].stem
    return fontes, css, classe


def md_leve(txt: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(txt or "", quote=False))


def uri(base: Path, caminho: str) -> str:
    p = Path(caminho)
    p = p if p.is_absolute() else base / p
    if not p.is_file():
        erro("arquivo não existe: %s" % p)
    return p.resolve().as_uri()


def card_html(c: dict, i: int, n: int, marca: dict, base: Path) -> str:
    tipo = c.get("tipo", "ideia")
    if tipo not in PADRAO_FUNDO:
        erro("card %d: tipo '%s' inválido (capa | ideia | cta)" % (i, tipo))
    fundo = c.get("fundo", PADRAO_FUNDO[tipo])
    if fundo not in FUNDOS:
        erro("card %d: fundo '%s' inválido (%s)" % (i, fundo, " | ".join(sorted(FUNDOS))))
    if not c.get("titulo"):
        erro("card %d: sem título" % i)
    p = ['<section class="card %s fundo-%s%s">' % (tipo, fundo, " com-foto" if c.get("imagem") else "")]
    if c.get("rotulo"):
        p.append('<div class="rotulo" data-min="36">%s</div>' % md_leve(c["rotulo"]))
    p.append('<div class="corpo">')
    if c.get("imagem"):
        p.append('<div class="foto" role="img" aria-label="%s" style="background-image:url(\'%s\')"></div>'
                 % (html.escape(c.get("alt", ""), quote=True), uri(base, c["imagem"])))
    if tipo == "ideia" and c.get("passo") is not None:
        p.append('<div class="passo" data-min="60">%s</div>' % html.escape(str(c["passo"])))
    p.append('<div class="bloco">')
    p.append('<h2 class="titulo" data-min="64">%s</h2>' % md_leve(c["titulo"]))
    texto = '<p class="texto" data-min="44">%s</p>' % md_leve(c["texto"]) if c.get("texto") else ""
    botao = '<div class="botao" data-min="48">%s</div>' % md_leve(c["botao"]) if tipo == "cta" and c.get("botao") else ""
    p.append(botao + texto if tipo == "cta" else texto + botao)
    p.append("</div>")
    p.append("</div>")
    ident = ('<img src="%s" alt="%s">' % (uri(base, marca["logo"]), html.escape(marca.get("nome", ""), quote=True))
             if marca.get("logo") else '<span data-min="36">%s</span>' % md_leve(marca.get("nome", "")))
    barras = "".join('<i class="on"></i>' if k == i else "<i></i>" for k in range(1, n + 1)) if n <= 12 else ""
    pag = '<div class="progresso">%s</div><span data-min="36">%d/%d</span>' % (barras, i, n) if n > 1 else ""
    p.append('<div class="rodape">%s%s</div>' % (ident, pag))
    p.append("</section>")
    return "\n".join(p)


def montar(cfg: dict, base: Path, fontes: str, css: str, classe: str, fmt: tuple) -> str:
    cards, marca = cfg.get("cards") or [], cfg.get("marca") or {}
    if not 1 <= len(cards) <= 20:
        erro("a peça precisa de 1 a 20 cards (tem %d)" % len(cards))
    if cards[0].get("tipo") != "capa" or (len(cards) > 1 and cards[-1].get("tipo") != "cta"):
        erro("o primeiro card deve ser 'capa' e, em carrossel, o último 'cta' (post único = 1 card 'capa')")
    corpo = "\n".join(card_html(c, i, len(cards), marca, base) for i, c in enumerate(cards, 1))
    classes = " ".join(x for x in [classe, "dark" if cfg.get("modo") == "escuro" else ""] if x)
    t = MODELO.read_text(encoding="utf-8")
    for k, v in {"HTML_CLASSE": classes, "TITULO": html.escape(cfg.get("tema", "Carrossel")), "FONTES_CSS": fontes,
                 "TOKENS_CSS": css, "CARDS": corpo,
                 "FORMATO_CSS": ":root { --alt: %dpx; --pt: %dpx; --pb: %dpx; --foto: %dpx; --esc: %g; }" % fmt[1:]}.items():
        t = t.replace("{{%s}}" % k, v)
    return t


def gerar_creditos(cfg: dict, projeto: Path) -> tuple[str, list]:
    """Texto de crédito das imagens usadas (linhas do licencas.md do acervo) e a lista de imagens sem licença."""
    lic = projeto / "licencas.md"
    linhas = lic.read_text(encoding="utf-8").splitlines() if lic.is_file() else []
    cred, falhas = [], []
    for i, c in enumerate(cfg.get("cards") or [], 1):
        img = c.get("imagem")
        if not img or c.get("propria"):
            continue
        achou = [l for l in linhas if img in l]
        if not achou:
            falhas.append("card %d: %s sem linha em licencas.md (baixe pelo acervo, use `registrar` ou marque \"propria\": true)"
                          % (i, img))
        cred += [l for l in achou if "atribuição obrigatória" in l and l not in cred]
    return ("# Créditos\n\n" + "\n".join(cred) + "\n") if cred else "# Créditos\n\nNenhum crédito obrigatório.\n", falhas


def chrome(bin_: str, args: list, w: int, h: int, timeout: int = 90) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as perfil:
        cmd = [bin_, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
               "--no-first-run", "--user-data-dir=" + perfil, "--virtual-time-budget=8000",
               "--window-size=%d,%d" % (w, h)] + args
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def tamanho_png(p: Path):
    d = p.read_bytes()[:24]
    return struct.unpack(">II", d[16:24]) if d[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json", help="carrossel.json (modelo em assets/carrossel.modelo.json)")
    ap.add_argument("--saida", required=True, help="pasta da peça (conteudo/AAAA-MM-DD_tema)")
    ap.add_argument("--projeto", default=".", help="raiz do projeto (acervo/, licencas.md)")
    ap.add_argument("--tokens", help="tokens.json da marca")
    ap.add_argument("--temporada", help="X.tokens.json da campanha ativa (camada removível)")
    ap.add_argument("--chrome", help="caminho do Chrome/Edge/Chromium")
    ap.add_argument("--so-html", action="store_true", help="gera só o HTML, sem renderizar")
    a = ap.parse_args(argv)
    jp = Path(a.json)
    try:
        cfg = json.loads(jp.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        erro("carrossel.json ilegível: %s" % e)
    saida = Path(a.saida)
    work = saida / "_html"
    work.mkdir(parents=True, exist_ok=True)
    fontes, css, classe = gerar_tema(achar_tokens(a.tokens), a.temporada, work / "tema")
    fmt = FORMATOS.get(cfg.get("formato", "4x5"))
    if not fmt:
        erro("formato '%s' inválido (%s)" % (cfg.get("formato"), " | ".join(FORMATOS)))
    W, H = fmt[:2]
    pagina = work / "carrossel.html"
    pagina.write_text(montar(cfg, Path(a.projeto).resolve(), fontes, css, classe, fmt), encoding="utf-8")
    creditos, sem_licenca = gerar_creditos(cfg, Path(a.projeto).resolve())
    (saida / "creditos.md").write_text(creditos, encoding="utf-8")
    if jp.resolve() != (saida / "carrossel.json").resolve():
        shutil.copyfile(jp, saida / "carrossel.json")
    n = len(cfg["cards"])
    if a.so_html:
        print("HTML: %s" % pagina)
        return 0
    cr, url = achar_chrome(a.chrome), pagina.resolve().as_uri()
    r = chrome(cr, ["--dump-dom", url], W, H)
    m = re.search(r"RESULTADO (\{.*?\}) FIM", r.stdout, re.S)
    if not m:
        erro("o Chrome não devolveu a conferência (rc=%s). %s" % (r.returncode, r.stderr[-300:]))
    rel = json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">"))
    for k in range(1, n + 1):
        png = saida / ("%02d.png" % k)
        chrome(cr, ["--screenshot=" + str(png), url + "?card=%d" % k], W, H)
        if tamanho_png(png) != (W, H):
            erro("%s saiu com %s, esperado %dx%d" % (png.name, "x".join(map(str, tamanho_png(png))), W, H))
    print("%d cards em %s (%dx%d); menor fonte %spx" % (n, saida, W, H, rel.get("menor")))
    rel["falhas"] += sem_licenca
    for f in rel["falhas"]:
        print("FALHA " + f)
    print("REPROVADO" if rel["falhas"] else "Conferência ok: sem estouro, fonte e contraste dentro do mínimo.")
    return 1 if rel["falhas"] else 0


if __name__ == "__main__":
    sys.exit(main())
