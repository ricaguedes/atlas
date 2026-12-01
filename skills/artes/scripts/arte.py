#!/usr/bin/env python3
"""Gera peça gráfica com a marca: arte.json + tokens -> HTML (assets/) -> PDF para gráfica e PNG, e roda a prova.

Uso:
  arte.py <arte.json> --saida <pasta> [--projeto <pasta>] --rascunhos      3 estruturas lado a lado (rascunhos.png)
  arte.py <arte.json> --saida <pasta> [--projeto <pasta>] [--layout foto|tipo|oferta] [--marcas] [--cmyk] [--guias]
Peça (campo "peca"): ids de references/formatos.md (prova.py --listar). Campos do JSON: assets/arte.modelo.json.
  impresso: final/<peca>_<layout>.pdf (1 página por face; final + sangria; --marcas = marcas de corte fora da sangria)
            + final/<peca>_<layout>_face<N>.png no dpi da peça (com sangria); TrimBox/BleedBox se houver pypdf.
  digital:  final/<peca>_<layout>.png no tamanho exato.
  --cmyk: cópia _cmyk.pdf convertida pelo Ghostscript (aproximada; não é PDF/X). Sem gs: avisa e segue em RGB.
projeto: raiz onde ficam as imagens e licencas.md (padrão: pasta atual). Imagem sem linha em licencas.md (acervo)
  nem "propria": true reprova. tokens: --tokens > <projeto>/design/tokens.json > ./design/tokens.json > estúdio do
  cliente ativo (ESTUDIO_DIR).
Saída também: _html/ (fonte; ?face=N mostra uma face), _html/relatorio.json (medição) e entrega.md (refeito a cada geração).
Códigos: 0 aprovado; 1 prova reprovou (arquivos saem mesmo assim, para olhar); 2 erro.
Precisa de Chrome/Edge/Chromium (design/scripts/render.py). Só biblioteca padrão, Python 3.9+; pypdf e gs opcionais.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SKILL = AQUI.parent
ASSETS = SKILL / "assets"
SKILLS = SKILL.parent
sys.path.insert(0, str(SKILLS / "design" / "scripts"))
sys.path.insert(0, str(AQUI))
import render as R  # noqa: E402  motor comum
import prova as PV  # noqa: E402  tabela de formatos e conferências

LAYOUTS = {"foto": "foto dominante", "tipo": "tipografia dominante", "oferta": "oferta em bloco"}
FOLDER_EXT, FOLDER_INT = [97, 100, 100], [100, 100, 97]  # painéis do A4 3 dobras (mm): aba | contracapa | capa
MARCAS_MM = 10


class ErroArte(Exception):
    pass


def tema(tokens: str | None, temporada: str | None, pasta: Path, projeto: Path) -> tuple:
    """(fontes.css, tokens.css, classe) pelo tokens.py da design."""
    cands = [Path(tokens)] if tokens else [projeto / "design" / "tokens.json", Path("design/tokens.json")]
    estudio = Path(os.environ.get("ESTUDIO_DIR") or Path.home() / ".config" / "estudio")
    if not tokens and (estudio / "ativo.txt").is_file():
        ativo = (estudio / "ativo.txt").read_text(encoding="utf-8").strip()
        cands.append(estudio / "clientes" / ativo / "marca" / "tokens.json")
    tj = next((c for c in cands if c.is_file()), None)
    if not tj:
        raise ErroArte("tokens.json não achado (tentei: %s). Crie o design system pela skill `design`."
                       % ", ".join(map(str, cands)))
    cmd = [sys.executable, str(SKILLS / "design" / "scripts" / "tokens.py"), str(tj), "--saida", str(pasta)]
    r = subprocess.run(cmd + (["--temporada", temporada] if temporada else []), capture_output=True, text=True)
    if r.returncode != 0:
        raise ErroArte("os tokens reprovam no contraste; corrija pela skill `design`:\n" + r.stdout + r.stderr)
    css = (pasta / "tokens.css").read_text(encoding="utf-8")
    extra = sorted(pasta.glob("temporada-*.css")) if temporada else []
    if extra:
        css += "\n" + extra[0].read_text(encoding="utf-8")
    return (pasta / "fontes.css").read_text(encoding="utf-8"), css, extra[0].stem if extra else ""


def texto(s) -> str:
    """Escapa e aceita **negrito**."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(s or ""), quote=False)).replace("\n", "<br>")


def fragmento(nome: str, campos: dict) -> str:
    t = (ASSETS / "quadros.html").read_text(encoding="utf-8")
    m = re.search(r"<!-- quadro:%s -->\n(.*?)<!-- /quadro -->" % nome, t, re.S)
    return re.sub(r"\{\{(\w+)\}\}", lambda k: str(campos.get(k.group(1), "")), m.group(1))


class Peca:
    """Medidas, escala de texto e HTML de uma peça da tabela de formatos."""

    def __init__(self, cfg: dict, projeto: Path):
        pc = PV.peca(cfg.get("peca", ""))
        if not pc["modelo"]:
            raise ErroArte("'%s' não é peça de texto: %s" % (pc["id"], pc["notas"]))
        g, mm = cfg.get("grafica") or {}, pc["unidade"] == "mm"
        if mm:
            pc["sangria"] = float(g.get("sangria_mm", pc["sangria"]))
            if "seguranca_mm" in g:
                pc["seg"] = {k: float(g["seguranca_mm"]) for k in pc["seg"]}  # topo, base, esq, dir
        self.pc, self.cfg, self.projeto, self.mm = pc, cfg, projeto, mm
        self.k = R.MM_PX if mm else 1  # px CSS por unidade
        self.S, self.W, self.H, self.seg = (pc["sangria"] if mm else 0), pc["W"], pc["H"], pc["seg"]
        m = min(self.W / 3, self.H) if pc["modelo"] == "folder" else min(self.W, self.H)
        v, un = pc["minimo"]
        n3 = max(v * PV.PT_MM if un == "pt" else v, m * (0.032 if pc["modelo"] == "folder" else 0.026))  # folder: lido na mão, em painel estreito
        self.n = (max(n3 * 2.56, m * 0.105), n3 * 1.6, n3)
        self.faixa = max(0.45, (self.S + self.seg["base"]) / (self.H + 2 * self.S) + 0.27)
        self.creditos, self.sem_licenca = [], []

    def L(self, v: float) -> str:
        return "%.4f%s" % (v, self.pc["unidade"])

    def pagina(self, marcas: bool) -> tuple:
        mc = MARCAS_MM if marcas and self.mm else 0
        return self.W + 2 * self.S + 2 * mc, self.H + 2 * self.S + 2 * mc

    def vars_css(self, marcas: bool) -> str:
        s = self.seg
        v = {"W": self.W, "H": self.H, "S": self.S, "MC": MARCAS_MM if marcas and self.mm else 0, "mt": s["topo"],
             "mb": s["base"], "ml": s["esq"], "mr": s["dir"], "n1": self.n[0], "n2": self.n[1], "n3": self.n[2]}
        return " ".join("--%s: %s;" % (k, self.L(x)) for k, x in v.items()) + " --faixa: %.1f%%;" % (self.faixa * 100)

    def imagem(self, info) -> dict:
        """Campos de foto do quadro; confere a licença (acervo) ou "propria"."""
        info = {"arquivo": info} if isinstance(info, str) else (info or {})
        if not info.get("arquivo"):
            return {"SEM_FOTO": "data-vazia", "COM_FOTO": ""}
        p = Path(info["arquivo"])
        p = p if p.is_absolute() else self.projeto / p
        if not p.is_file():
            raise ErroArte("imagem não existe: %s" % p)
        if not info.get("propria"):
            lic = self.projeto / "licencas.md"
            linhas = [l for l in (lic.read_text(encoding="utf-8").splitlines() if lic.is_file() else []) if info["arquivo"] in l]
            if not linhas:
                self.sem_licenca.append("imagem %s sem linha em licencas.md (baixe pelo acervo ou marque \"propria\": true)"
                                        % info["arquivo"])
            self.creditos += [l for l in linhas if "atribuição obrigatória" in l and l not in self.creditos]
        return {"FOTO": p.resolve().as_uri(), "ALT": html.escape(info.get("alt", ""), quote=True),
                "FOCO": html.escape(info.get("foco", "50% 50%"), quote=True), "COM_FOTO": "com-foto"}

    def marca(self) -> str:
        mc = self.cfg.get("marca") or {}
        if mc.get("logo"):
            p = Path(mc["logo"])
            p = p if p.is_absolute() else self.projeto / p
            return '<img src="%s" alt="%s">' % (p.resolve().as_uri(), html.escape(mc.get("nome", ""), quote=True))
        return texto(mc.get("nome", ""))

    def impacto(self, layout: str, quadro: str, estilo: str, orient: str, t: dict, img) -> str:
        nome = (self.cfg.get("marca") or {}).get("nome", "")
        repete = nome and not (self.cfg.get("marca") or {}).get("logo") and nome.lower() in str(t.get("chamada", "")).lower()
        c = {"QUADRO": quadro + (" com-destaque" if t.get("destaque") else ""), "ORIENTACAO": orient, "LAYOUT": layout,
             "ESTILO": estilo, "MARCA": "" if repete else self.marca(),
             "CHAMADA": texto(t.get("chamada")), "APOIO": texto(t.get("apoio")), "DESTAQUE": texto(t.get("destaque")),
             "DETALHES": "".join("<li>%s</li>" % texto(x) for x in t.get("detalhes") or []), "CTA": texto(t.get("cta"))}
        return fragmento("impacto", dict(c, **self.imagem(img)))

    def faces(self, layout: str) -> list:
        """Lista de faces: cada uma = (HTML dos quadros, vincos em mm a partir do corte, áreas seguras (x, y, l, a) na unidade)."""
        S, W, H, sg, t, mod = self.S, self.W, self.H, self.seg, self.cfg.get("texto") or {}, self.pc["modelo"]
        inteira = [(S + sg["esq"], S + sg["topo"], W - sg["esq"] - sg["dir"], H - sg["topo"] - sg["base"])]
        orient = "paisagem" if W / H >= 1.3 else "retrato"
        if mod == "peca":
            return [(self.impacto(layout, "inteiro", "", orient, t, self.cfg.get("imagem")), [], inteira)]
        if mod == "cartao":
            v = self.cfg.get("verso") or {}
            qr = self.imagem({"arquivo": v["qr"], "propria": True}) if v.get("qr") else {}
            verso = fragmento("contato", {"QUADRO": "inteiro", "MARCA": self.marca(), "NOME": texto(v.get("nome")),
                                          "DETALHES": "".join("<li>%s</li>" % texto(x) for x in v.get("detalhes") or []),
                                          "QR": qr.get("FOTO", ""), "SEM_QR": "" if qr else "data-vazia",
                                          "ESTILO": "--qr: %s" % self.L(16) if qr else ""})
            return [(self.impacto(layout, "inteiro", "", orient, t, self.cfg.get("imagem")), [], inteira), (verso, [], inteira)]
        f = self.cfg.get("folder") or {}
        internos = (f.get("internos") or [{}, {}, {}])[:3]
        ext = [("coluna", f.get("aba") or {}), ("coluna", f.get("contracapa") or {}), ("impacto", t)]
        return [self._paineis(FOLDER_EXT, ext, layout), self._paineis(FOLDER_INT, [("coluna", p) for p in internos], layout)]

    def _paineis(self, larguras: list, conteudo: list, layout: str) -> tuple:
        S, H, g = self.S, self.H, self.seg["esq"]
        html_, areas, x = [], [], 0
        for i, (w, (tipo, c)) in enumerate(zip(larguras, conteudo)):
            esq, dir_ = i == 0, i == len(larguras) - 1
            estilo = "top: 0; bottom: 0; left: %s; width: %s; --pt: %s; --pb: %s; --pl: %s; --pr: %s" % (
                self.L(0 if esq else S + x), self.L(w + S * (esq + dir_)), self.L(S + g), self.L(S + g),
                self.L(S * esq + g), self.L(S * dir_ + g))
            if tipo == "impacto":
                html_.append(self.impacto(layout, "", estilo, "retrato", c, self.cfg.get("imagem")))
            else:
                img = self.imagem(c.get("imagem"))
                html_.append(fragmento("coluna", dict(img, QUADRO="escuro" if c.get("escuro") else "", ESTILO=estilo,
                                                      TITULO=texto(c.get("titulo")), TEXTO=texto(c.get("texto")), CTA=texto(c.get("cta")),
                                                      DETALHES="".join("<li>%s</li>" % texto(d) for d in c.get("itens") or []))))
            areas.append((S + x + g, S + g, w - 2 * g, H - 2 * g))
            x += w
        vincos = [sum(larguras[:i + 1]) for i in range(len(larguras) - 1)]
        return "\n".join(html_), vincos, areas

    def html(self, layout: str, marcas: bool, guias: bool, fontes: str, css: str, classe: str) -> str:
        pw, ph = self.pagina(marcas)
        mc, S, paginas = (pw - self.W - 2 * self.S) / 2, self.S, []
        for quadros, vincos, _ in self.faces(layout):
            extra = ""
            if guias:
                extra += '<div class="guia corte" data-ignorar></div>'
                extra += '<div class="guia seguro" data-ignorar></div>' if not vincos else ""
                extra += "".join('<div class="guia vinco" style="left: %s" data-ignorar></div>' % self.L(S + v) for v in vincos)
            corte = ""
            if marcas and mc:
                linhas = [(S + mc + v, True) for v in [0, self.W]] + [(S + mc + v, False) for v in [0, self.H]]
                for pos, vertical in linhas:
                    for ini in (1, (ph if vertical else pw) - mc + 1):
                        corte += ('<div class="marca-corte" data-ignorar style="%s"></div>' % (
                            "left: %smm; top: %smm; width: .1mm; height: %smm" % (pos - .05, ini, mc - 2) if vertical else
                            "top: %smm; left: %smm; height: .1mm; width: %smm" % (pos - .05, ini, mc - 2)))
            paginas.append('<section class="pagina%s">%s<div class="face">%s%s</div></section>'
                           % (" com-marcas" if marcas and mc else "", corte, quadros, extra))
        t = (ASSETS / "pagina.html").read_text(encoding="utf-8")
        classes = " ".join(x for x in [classe, "dark" if self.cfg.get("modo") == "escuro" else ""] if x)
        for k, v in {"HTML_CLASSE": classes, "TITULO": html.escape(self.pc["nome"]), "FONTES_CSS": fontes, "TOKENS_CSS": css,
                     "BASE_CSS": (ASSETS / "base.css").read_text(encoding="utf-8"), "VARS": self.vars_css(marcas),
                     "PAGINAS": "\n".join(paginas)}.items():
            t = t.replace("{{%s}}" % k, v)
        return t


def caixas_pdf(pdf: Path, p: Peca, marcas: bool) -> bool:
    """MediaBox exata e BleedBox/TrimBox (pypdf, opcional). False se o pypdf não estiver instalado."""
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import RectangleObject
    except ImportError:
        return False
    pw, ph = (v * R.MM_PT for v in p.pagina(marcas))
    mc, s = (MARCAS_MM if marcas else 0) * R.MM_PT, p.S * R.MM_PT
    try:
        w = PdfWriter(clone_from=PdfReader(str(pdf)))
    except TypeError:
        raise ErroArte("pypdf antigo (precisa da versão 3 ou mais nova): pip install -U pypdf")
    for pg in w.pages:
        pg.mediabox = pg.cropbox = RectangleObject([0, 0, pw, ph])
        pg.bleedbox = RectangleObject([mc, mc, pw - mc, ph - mc])
        pg.trimbox = RectangleObject([mc + s, mc + s, pw - mc - s, ph - mc - s])
    with open(pdf, "wb") as f:
        w.write(f)
    return True


def cmyk(pdf: Path) -> Path | None:
    """Cópia CMYK pelo Ghostscript (perfil padrão dele: aproximada). None se não houver gs."""
    gs = shutil.which("gs") or shutil.which("gswin64c") or shutil.which("gswin32c")
    if not gs:
        return None
    saida = pdf.with_name(pdf.stem + "_cmyk.pdf")
    r = subprocess.run([gs, "-dBATCH", "-dNOPAUSE", "-dSAFER", "-dQUIET", "-sDEVICE=pdfwrite", "-dPDFSETTINGS=/prepress",
                        "-sColorConversionStrategy=CMYK", "-sProcessColorModel=DeviceCMYK", "-dAutoRotatePages=/None",
                        "-sOutputFile=" + str(saida), str(pdf)], capture_output=True, text=True)
    if r.returncode != 0 or not saida.is_file():
        raise ErroArte("Ghostscript falhou: %s" % (r.stderr.strip()[-300:] or r.stdout.strip()[-300:]))
    return saida


def dpi_png(png: Path, dpi: int) -> None:
    """Grava o dpi no PNG (pHYs), para o programa da gráfica abrir no tamanho certo."""
    d = png.read_bytes()
    dados = struct.pack(">IIB", round(dpi / 0.0254), round(dpi / 0.0254), 1)
    bloco = struct.pack(">I", 9) + b"pHYs" + dados + struct.pack(">I", zlib.crc32(b"pHYs" + dados) & 0xFFFFFFFF)
    png.write_bytes(d[:33] + bloco + d[33:])


def esc_prova(pw: float, ph: float) -> float:
    """Escala leve para olhar e conferir (o Chrome não aceita menos que 0,5)."""
    return 1 if max(pw, ph) <= 1400 else 0.5


def render_faces(url: str, p: Peca, n: int, pasta: Path, nome: str, escala: float, chrome: str) -> list:
    pw, ph = (v * p.k for v in p.pagina(False))
    return [R.html_para_png("%s?face=%d" % (url, i), pasta / (nome % i), round(pw), round(ph), chrome, escala)
            for i in range(1, n + 1)]


def folha_rascunhos(p: Peca, saida: Path, args, fontes: str, css: str, classe: str, chrome: str) -> Path:
    """As 3 estruturas lado a lado, com guias de corte, segurança e vinco."""
    work, pw, ph = saida / "_html", *(v * p.k for v in p.pagina(False))
    esc, cards = min(560 / pw, 560 / ph), []  # o Chrome não desce de escala 0,5: reduz na folha, por CSS
    for i, lay in enumerate(LAYOUTS, 1):
        h = work / ("rascunho-%s.html" % lay)
        h.write_text(p.html(lay, False, True, fontes, css, classe), encoding="utf-8")
        png = render_faces(h.resolve().as_uri(), p, 1, work, "rascunho-" + lay + "-%d.png", esc_prova(pw, ph), chrome)[0]
        cards.append('<figure><img src="%s" style="width:%dpx;height:%dpx"><figcaption>%d · %s (--layout %s)</figcaption></figure>'
                     % (png.name, pw * esc, ph * esc, i, LAYOUTS[lay], lay))
    W, H = round(3 * pw * esc + 4 * 32), round(ph * esc + 110)
    folha = work / "rascunhos.html"
    folha.write_text("<!doctype html><html><head><meta charset='utf-8'><style>%s\n%s\nbody{margin:0;background:var(--muted);"
                     "display:flex;gap:32px;padding:32px;font:600 20px var(--fonte-corpo);color:var(--foreground)}"
                     "figure{margin:0}img{display:block;box-shadow:var(--sombra-md)}figcaption{margin-top:14px}</style></head>"
                     "<body>%s</body></html>" % (fontes, css, "".join(cards)), encoding="utf-8")
    return R.html_para_png(folha, saida / "rascunhos.png", W, H, chrome)


ENTREGA = """# Entrega — {nome} ({id})

- Arquivos: {arquivos}
- Fonte aberta: `_html/arte.html` (+ `arte.json`, tokens da marca e imagens do projeto)
- Specs: final {final} · sangria {sangria} · segurança {seg} · {dpi}
- Cor: o PDF sai em **RGB** (Chrome). {cor} Peça a **prova da gráfica** antes da tiragem.
- Gráfica, papel, acabamento e quantidade: {produto}
- Créditos e licenças das imagens: {creditos}
- Conferir na prova: cor, corte e sangria, {extra}texto mínimo legível, QR lido pelo celular.
"""


def gerar(cfg: dict, args, saida: Path) -> int:
    projeto = Path(args.projeto).resolve()
    p = Peca(cfg, projeto)
    work, final = saida / "_html", saida / "final"
    work.mkdir(parents=True, exist_ok=True)
    fontes, css, classe = tema(args.tokens, args.temporada, work / "tema", projeto)
    chrome = R.achar_chrome(args.chrome)
    if args.rascunhos:
        print("Rascunhos: %s" % folha_rascunhos(p, saida, args, fontes, css, classe, chrome))
        return 0
    lay = args.layout or cfg.get("layout") or "foto"
    if lay not in LAYOUTS:
        raise ErroArte("layout '%s' inválido (%s)" % (lay, " | ".join(LAYOUTS)))
    medida = work / "medida.html"
    medida.write_text(p.html(lay, False, args.guias, fontes, css, classe), encoding="utf-8")
    fonte = work / "arte.html"
    fonte.write_text(p.html(lay, args.marcas, args.guias, fontes, css, classe), encoding="utf-8")
    if args.so_html:
        print("HTML: %s" % fonte)
        return 0
    nf, (pw, ph) = len(p.faces(lay)), (v * p.k for v in p.pagina(False))
    grande = 24 * (p.W / 360 if p.pc["id"].startswith("anuncio") else 1)  # anúncio 1080 é visto com ~360 px
    med = R.medir(medida, math.ceil(pw), math.ceil(ph * nf), minimo_px=PV.minimo_px(p.pc), grande_px=grande, chrome=chrome)
    base, finais, provas, avisos = "%s_%s" % (p.pc["id"], lay), [], [], []
    if p.mm:
        pdf = R.html_para_pdf(fonte, final / (base + ".pdf"), *p.pagina(args.marcas), chrome=chrome)
        if not caixas_pdf(pdf, p, args.marcas):
            avisos.append("sem pypdf: TrimBox/BleedBox não gravadas (pip install pypdf)")
        finais.append(pdf)
        if args.cmyk:
            c = cmyk(pdf)
            if c:
                caixas_pdf(c, p, args.marcas)
                finais.append(c)
            else:
                avisos.append("--cmyk pedido, mas o Ghostscript não está instalado: entregue o PDF RGB e avise o cliente")
        url = medida.resolve().as_uri()
        for png in render_faces(url, p, nf, final, base + "_face%d.png", p.pc["dpi"] / 96, chrome):
            dpi_png(png, p.pc["dpi"])
            finais.append(png)
        provas = render_faces(url, p, nf, work, "prova_face%d.png", esc_prova(pw, ph), chrome)
    else:
        finais.append(render_faces(medida.resolve().as_uri(), p, 1, final, base + "_%d.png", 1, chrome)[0])
        if nf == 1:
            os.replace(finais[0], final / (base + ".png"))  # replace: no Windows o rename falha se já existir
            finais[0] = final / (base + ".png")
    rel = {"spec": p.pc, "layout": lay, "marcas": args.marcas, "pagina_px": [pw, ph], "pagina_mm": list(p.pagina(False)),
           "pagina_mm_marcas": list(p.pagina(args.marcas)), "medicao": med,
           "areas": [[[v * p.k for v in a] for a in areas] for _, _, areas in p.faces(lay)],
           "pdf": str(finais[0].relative_to(saida)), "finais": [str(f.relative_to(saida)) for f in finais],
           "provas": [str(x.relative_to(saida)) for x in provas]}
    (work / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    escrever_entrega(saida, p, rel, args)
    print("%s (%s): %s" % (p.pc["nome"], LAYOUTS[lay], ", ".join(rel["finais"])))
    falhas, av, info = PV.provar_gerada(saida)
    return PV.imprimir(falhas + p.sem_licenca, avisos + av, info)


def escrever_entrega(saida: Path, p: Peca, rel: dict, args) -> None:
    arq = saida / "entrega.md"  # regravado a cada geração: o que é decisão do usuário fica no arte.json e no estúdio
    pc, u = p.pc, p.pc["unidade"]
    seg = "/".join("%g" % pc["seg"][k] for k in ("topo", "base", "esq", "dir")) if len(set(pc["seg"].values())) > 1 else "%g" % pc["seg"]["topo"]
    arq.write_text(ENTREGA.format(
        nome=pc["nome"], id=pc["id"], arquivos=", ".join("`%s`" % f for f in rel["finais"]),
        final="%g×%g %s" % (pc["W"], pc["H"], u), sangria="%g mm" % pc["sangria"] if p.mm else "—", seg="%s %s" % (seg, u),
        dpi="%d dpi" % pc["dpi"] if pc["dpi"] else "sRGB, tela",
        cor="A cópia `_cmyk.pdf` é conversão aproximada (Ghostscript), não PDF/X." if args.cmyk else "Sem conversão CMYK.",
        creditos="; ".join(p.creditos) or "sem crédito obrigatório (confira licencas.md)",
        extra="vinco e painel que dobra para dentro, " if pc["modelo"] == "folder" else "",
        produto=(p.cfg.get("grafica") or {}).get("produto") or "[A PREENCHER: campo grafica.produto do arte.json]"),
        encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json", help="arte.json (modelo em assets/arte.modelo.json)")
    ap.add_argument("--saida", required=True, help="pasta da peça (artes/AAAA-MM-DD_<peca>_<tema>)")
    ap.add_argument("--projeto", default=".", help="raiz do projeto (imagens, licencas.md)")
    ap.add_argument("--tokens", help="tokens.json da marca")
    ap.add_argument("--temporada", help="X.tokens.json da campanha ativa")
    ap.add_argument("--rascunhos", action="store_true", help="só a folha com as 3 estruturas (rascunhos.png)")
    ap.add_argument("--layout", choices=list(LAYOUTS), help="estrutura escolhida (padrão: campo layout ou foto)")
    ap.add_argument("--marcas", action="store_true", help="marcas de corte no PDF (só se a gráfica pedir)")
    ap.add_argument("--cmyk", action="store_true", help="cópia CMYK aproximada pelo Ghostscript")
    ap.add_argument("--guias", action="store_true", help="mostra corte, segurança e vinco também no final (prova visual)")
    ap.add_argument("--chrome", help="caminho do Chrome/Edge/Chromium")
    ap.add_argument("--so-html", action="store_true", help="gera só o HTML")
    a = ap.parse_args(argv)
    try:
        cfg = json.loads(Path(a.json).read_text(encoding="utf-8"))
        saida = Path(a.saida)
        r = gerar(cfg, a, saida)
        if Path(a.json).resolve() != (saida / "arte.json").resolve():
            shutil.copyfile(a.json, saida / "arte.json")
        return r
    except (ErroArte, PV.ErroProva, R.ErroRender, OSError, ValueError, KeyError) as e:
        print("ERRO: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
