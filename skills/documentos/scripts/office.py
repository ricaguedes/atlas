#!/usr/bin/env python3
"""Converte o documento já gerado (JSON do gerar.py) em DOCX, XLSX ou PPTX. Só quando o usuário pedir o formato.

  proposta | orcamento | contrato | recibo | onepager  → .docx  (do mesmo HTML dos modelos: texto único, sem cópia)
  orcamento                                           → .xlsx  (itens e totais com fórmulas)
  apresentacao                                        → .pptx  (16:9, uma ideia por slide)

Exemplos:
  python3 office.py projeto/documentos/orcamento/ORC-2026-001_v01.json --formato docx
  python3 office.py projeto/documentos/apresentacao/APR-2026-001_v01.json --formato pptx --saida deck.pptx
A saída fica ao lado do JSON (<numero>_vNN.<ext>) e nunca sobrescreve. Se existir uma skill oficial docx/pptx/xlsx no
ambiente, prefira-a (SKILL.md, passo "Outros formatos"); este script é o caminho mínimo sem ela.
Na 1ª execução cria o venv ~/.cache/estudio/docs-venv (Windows: %USERPROFILE%\\.cache\\estudio\\docs-venv) com
python-docx, python-pptx e openpyxl (precisa de internet uma vez). Fontes da marca precisam estar instaladas no PC que abrir.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

VENV = Path.home() / ".cache" / "estudio" / "docs-venv"
PACOTES = ["python-docx", "python-pptx", "openpyxl"]


def garantir_venv() -> None:
    """Reexecuta dentro do venv com as bibliotecas (cria na 1ª vez)."""
    try:
        import docx, openpyxl, pptx  # noqa: F401
        return
    except ImportError:
        pass
    py = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if Path(sys.prefix).resolve() == VENV.resolve():
        sys.exit("erro: o venv %s existe mas não tem %s" % (VENV, ", ".join(PACOTES)))
    if not py.exists():
        print("criando %s (uma vez)..." % VENV, file=sys.stderr)
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
        subprocess.run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check"] + PACOTES, check=True)
    sys.exit(subprocess.run([str(py)] + sys.argv).returncode)


def cores_e_fontes(css: str) -> dict:
    def pega(var, padrao):
        m = re.search(r"--%s:\s*([^;]+);" % var, css)
        return m.group(1).strip() if m else padrao
    fam = lambda v, p: (re.match(r"\s*[\"']?([^\"',]+)", pega(v, p)).group(1).strip())
    return {"brand": pega("primary", "#26394f").lstrip("#")[:6], "on_brand": pega("primary-foreground", "#ffffff").lstrip("#")[:6],
            "ink": pega("foreground", "#1c2330").lstrip("#")[:6], "mute": pega("muted-foreground", "#5b6573").lstrip("#")[:6],
            "soft": pega("muted", "#eff1f4").lstrip("#")[:6], "titulo": fam("fonte-titulo", "Calibri"),
            "corpo": fam("fonte-corpo", "Calibri")}


# ---------- DOCX: o HTML gerado vira Word ----------

class HtmlParaDocx(HTMLParser):
    def __init__(self, doc, cor):
        super().__init__(convert_charrefs=True)
        self.doc, self.cor = doc, cor
        self.runs, self.bloco, self.pilha = [], "p", []
        self.pular, self.tabela, self.cel = 0, None, None
        self.listas, self.cl, self.negrito = [], 0, 0

    def _classes(self, attrs):
        return (dict(attrs).get("class") or "").split()

    def handle_starttag(self, tag, attrs):
        cls = self._classes(attrs)
        self.pilha.append((tag, cls))
        if tag in ("style", "script", "head", "title") or "marca-dagua" in cls:
            self.pular += 1
        if self.pular:
            return
        if tag == "table":
            self.flush()
            self.tabela = {"linhas": [], "cls": cls}
        elif tag == "tr" and self.tabela is not None:
            self.tabela["linhas"].append([])
        elif tag in ("td", "th") and self.tabela is not None:
            self.cel = {"txt": "", "n": "n" in cls, "th": tag == "th"}
        elif tag in ("ol", "ul"):
            self.flush()
            self.listas.append({"tipo": tag, "cls": cls, "n": 0})
        elif tag == "li":
            self.flush()
            L = self.listas[-1]
            L["n"] += 1
            if "clausulas" in L["cls"]:
                self.cl += 1
            elif "alineas" in L["cls"]:
                self.runs.append(("%s) " % chr(96 + L["n"]), False))
            else:
                self.runs.append(("%s " % ("•" if L["tipo"] == "ul" else "%d." % L["n"]), False))
            self.bloco = "li-" + ("clausula" if "clausulas" in L["cls"] else "sub")
        elif tag == "h3" and self.listas and "clausulas" in self.listas[-1]["cls"]:
            self.runs.append(("CLÁUSULA %dª — " % self.cl, True))
            self.negrito += 1
        elif tag in ("h1", "h2", "h3", "p", "div", "dt", "dd", "blockquote"):
            if tag != "dd" and tag != "dt":
                self.flush()
            self.bloco = {"h1": "h1", "h2": "h2", "h3": "h3"}.get(tag, "p")
            if "linha" in cls:
                self.runs.append(("\n\n________________________________\n", False))
            if "recibo-valor" in cls:
                self.bloco = "valor"
            if "ctr-tit" in cls:
                self.bloco = "h1c"
        elif tag == "br":
            self.runs.append(("\n", False))
        elif tag in ("b", "strong"):
            self.negrito += 1
        elif tag == "img" and "marca" in (self.pilha[-2][1] if len(self.pilha) > 1 else []):
            src = dict(attrs).get("src", "")
            if src.startswith("data:") and "," in src:
                self.flush()
                try:
                    p = self.doc.add_paragraph()
                    from docx.shared import Cm
                    p.add_run().add_picture(io.BytesIO(base64.b64decode(src.split(",", 1)[1])), height=Cm(1.4))
                except Exception:  # imagem que o Word não lê (ex.: SVG): segue sem logo
                    pass

    def handle_endtag(self, tag):
        if self.pilha:
            self.pilha.pop()
        if tag in ("style", "script", "head", "title") or (self.pular and tag == "div"):
            self.pular = max(0, self.pular - 1)
            return
        if self.pular:
            return
        if tag in ("td", "th") and self.cel is not None and self.tabela is not None:
            self.tabela["linhas"][-1].append(self.cel)
            self.cel = None
        elif tag == "table" and self.tabela is not None:
            self.escrever_tabela()
            self.tabela = None
        elif tag in ("ol", "ul"):
            self.flush()
            self.listas.pop()
        elif tag == "h3" and self.listas and "clausulas" in self.listas[-1]["cls"]:
            self.negrito -= 1
        elif tag in ("b", "strong"):
            self.negrito = max(0, self.negrito - 1)
        elif tag in ("h1", "h2", "h3", "p", "div", "li", "blockquote", "dd"):
            if tag == "dd":
                self.runs.append(("\n", False))
            elif not (tag == "li" and self.listas and "clausulas" in self.listas[-1]["cls"] and False):
                self.flush()

    def handle_data(self, data):
        if self.pular:
            return
        if self.cel is not None:
            self.cel["txt"] += data
        elif data.strip() or (self.runs and data):
            self.runs.append((re.sub(r"\s+", " ", data), self.negrito > 0))

    def flush(self):
        txt = "".join(t for t, _ in self.runs).strip()
        if not txt:
            self.runs = []
            return
        from docx.shared import Pt, RGBColor, Cm
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p = self.doc.add_paragraph()
        b = self.bloco
        p.paragraph_format.space_after = Pt(5)
        if b == "li-sub":
            p.paragraph_format.left_indent = Cm(1)
        if b in ("h1", "h1c", "valor", "h2", "h3"):
            p.paragraph_format.space_before = Pt({"h1": 6, "h1c": 10, "valor": 10, "h2": 12, "h3": 8}[b])
            p.paragraph_format.keep_with_next = True
        if b == "h1c":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for t, neg in self.runs:
            r = p.add_run(t)
            r.bold = neg or b in ("h1", "h1c", "h2", "h3", "valor")
            f = {"h1": 22, "h1c": 15, "valor": 22, "h2": 13, "h3": 11}.get(b, 10)
            r.font.size = Pt(f)
            r.font.name = self.cor["titulo"] if b in ("h1", "h1c", "h2", "h3", "valor") else self.cor["corpo"]
            r.font.color.rgb = RGBColor.from_string((self.cor["brand"] if b in ("h2", "valor") else self.cor["ink"]).upper())
        self.runs, self.bloco = [], "p"

    def escrever_tabela(self):
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        linhas = [l for l in self.tabela["linhas"] if l]
        if not linhas:
            return
        t = self.doc.add_table(rows=len(linhas), cols=max(len(l) for l in linhas))
        if "totais" not in self.tabela["cls"]:
            t.style = "Table Grid"
        for i, l in enumerate(linhas):
            for j, c in enumerate(l):
                cel = t.cell(i, j)
                cel.text = ""
                p = cel.paragraphs[0]
                r = p.add_run(re.sub(r"\s+", " ", c["txt"]).strip())
                r.font.size, r.font.name = Pt(9), self.cor["corpo"]
                r.bold = c["th"] or (i == len(linhas) - 1 and "totais" in self.tabela["cls"])
                r.font.color.rgb = RGBColor.from_string(self.cor["ink"].upper())
                if c["n"]:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        self.doc.add_paragraph()


def para_docx(html: str, cor: dict, saida: Path, rodape: str) -> None:
    from docx import Document
    from docx.shared import Cm
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2)
    s.top_margin = s.bottom_margin = Cm(1.8)
    doc.styles["Normal"].font.name = cor["corpo"]
    s.footer.paragraphs[0].text = rodape
    p = HtmlParaDocx(doc, cor)
    p.feed(html.split("<body", 1)[1].split(">", 1)[1])
    p.flush()
    doc.save(str(saida))


# ---------- XLSX: orçamento com fórmulas ----------

def para_xlsx(ctx: dict, cor: dict, saida: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    c = ctx["calc"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Orçamento"
    brl = '"R$" #,##0.00'
    f_t = Font(name=cor["corpo"], bold=True, size=14, color=cor["brand"])
    ws["A1"], ws["A1"].font = ctx["emissor"].get("nome", ""), f_t
    ws["A2"] = "Orçamento %s · v%s · emitido em %s%s" % (ctx["numero"], ctx["versao"], ctx["emissao_br"],
                                                         (" · válido até " + ctx["validade_br"]) if ctx.get("validade_br") else "")
    ws["A3"] = "Cliente: %s" % ctx["cliente"].get("nome", "")
    cab = ["Descrição", "Qtd", "Unitário", "Desc. (%)", "Total"]
    for j, t in enumerate(cab, 1):
        x = ws.cell(row=5, column=j, value=t)
        x.font, x.fill = Font(bold=True, color=cor["on_brand"]), PatternFill("solid", fgColor=cor["brand"])
    r = 6
    for l in c["itens"]:
        ws.cell(row=r, column=1, value=l["descricao"])
        ws.cell(row=r, column=2, value=float(l["qtd"]))
        ws.cell(row=r, column=3, value=float(l["preco"])).number_format = brl
        ws.cell(row=r, column=4, value=float(l["desconto_pct"]) / 100).number_format = "0.0%"
        ws.cell(row=r, column=5, value="=ROUND(B%d*C%d*(1-D%d),2)" % (r, r, r)).number_format = brl
        r += 1
    ult = r - 1
    ws.cell(row=r, column=4, value="Subtotal").alignment = Alignment(horizontal="right")
    ws.cell(row=r, column=5, value="=SUM(E6:E%d)" % ult).number_format = brl
    sub, base, somar = r, "E%d" % r, []
    r += 1
    if c["tem_desconto"]:
        ws.cell(row=r, column=4, value=c["desconto_rotulo"]).alignment = Alignment(horizontal="right")
        pct = c.get("desconto_pct")
        ws.cell(row=r, column=5, value="=-ROUND(E%d*%s/100,2)" % (sub, pct) if pct is not None else -float(c["desconto"])
                ).number_format = brl
        base += "+E%d" % r
        r += 1
    for i in c["impostos"]:
        ws.cell(row=r, column=4, value="%s (%s)%s" % (i["nome"], i["percentual_fmt"], " já incluso" if i["incluso"] else "")
                ).alignment = Alignment(horizontal="right")
        ws.cell(row=r, column=5, value="=ROUND((%s)*%s/100,2)" % (base, i["percentual"])).number_format = brl
        if i["somar"]:
            somar.append("E%d" % r)
        r += 1
    ws.cell(row=r, column=4, value="Total").font = Font(bold=True)
    t = ws.cell(row=r, column=5, value="=" + "+".join([base] + somar))
    t.number_format, t.font = brl, Font(bold=True, size=12, color=cor["brand"])
    r += 2
    for p in c["parcelas"]:
        ws.cell(row=r, column=4, value=p["rotulo"]).alignment = Alignment(horizontal="right")
        ws.cell(row=r, column=5, value=float(p["valor"])).number_format = brl
        r += 1
    ws.column_dimensions["A"].width, ws.column_dimensions["D"].width = 46, 24
    for col in "BCE":
        ws.column_dimensions[col].width = 16
    wb.calculation.fullCalcOnLoad = True
    wb.save(str(saida))


# ---------- PPTX: apresentação ----------

def para_pptx(ctx: dict, cor: dict, saida: Path) -> None:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR
    from pptx.util import Emu, Inches, Pt
    rgb = lambda h: RGBColor.from_string(h.upper())
    pr = Presentation()
    pr.slide_width, pr.slide_height = Inches(13.333), Inches(7.5)

    def caixa(sl, x, y, w, h, txt, tam, cor_txt, negrito=False, fonte=None):
        tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.TOP
        for k, linha in enumerate(txt if isinstance(txt, list) else [txt]):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            r = p.add_run()
            r.text = linha
            r.font.size, r.font.bold, r.font.name = Pt(tam), negrito, fonte or cor["corpo"]
            r.font.color.rgb = rgb(cor_txt)
            p.space_after = Pt(10)

    for s in ctx["slides"]:
        sl = pr.slides.add_slide(pr.slide_layouts[6])
        escuro = s["tipo"] in ("capa", "encerramento")
        if escuro:
            sl.background.fill.solid()
            sl.background.fill.fore_color.rgb = rgb(cor["brand"])
        t, fg = s["tipo"], (cor["on_brand"] if escuro else cor["ink"])
        if t in ("capa", "encerramento"):
            caixa(sl, 1, 2.3, 11, 2, s.get("titulo", ""), 44, fg, True, cor["titulo"])
            caixa(sl, 1, 4.4, 11, 1.5, [x for x in (s.get("subtitulo"), s.get("texto"), s.get("contato")) if x], 20, fg)
        elif t == "numero":
            caixa(sl, 1, 1, 11, 1.5, s.get("titulo", ""), 32, fg, True, cor["titulo"])
            caixa(sl, 1, 2.6, 11, 2.2, s.get("valor", ""), 110, cor["brand"], True, cor["titulo"])
            caixa(sl, 1, 5, 11, 1, s.get("rotulo", ""), 24, cor["mute"])
        elif t == "citacao":
            caixa(sl, 1, 2.2, 11, 2.5, s.get("texto", ""), 36, fg, True, cor["titulo"])
            caixa(sl, 1, 5, 11, 1, s.get("autor", ""), 18, cor["mute"])
        elif t == "duas-colunas":
            caixa(sl, 1, 0.8, 11, 1.2, s.get("titulo", ""), 34, fg, True, cor["titulo"])
            for k, lado in enumerate(("esquerda", "direita")):
                d = s.get(lado) or {}
                caixa(sl, 1 + k * 5.8, 2.3, 5.3, 0.6, d.get("titulo", ""), 22, cor["brand"], True, cor["titulo"])
                caixa(sl, 1 + k * 5.8, 3.1, 5.3, 3.5, d.get("pontos", []), 20, fg)
        else:
            caixa(sl, 1, 0.8, 11, 1.4, s.get("titulo", ""), 34, fg, True, cor["titulo"])
            caixa(sl, 1, 2.5, 11, 4, s.get("pontos", []), 24, fg)
        if not escuro:
            caixa(sl, 1, 6.85, 6, 0.4, ctx["emissor"].get("nome", ""), 11, cor["mute"])
    pr.save(str(saida))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json", help="<numero>_vNN.json gerado pelo gerar.py (o .html irmão é a fonte do texto)")
    ap.add_argument("--formato", required=True, choices=["docx", "xlsx", "pptx"])
    ap.add_argument("--saida", help="arquivo de saída (padrão: ao lado do JSON; nunca sobrescreve)")
    a = ap.parse_args(argv)
    garantir_venv()
    import gerar as G
    jp = Path(a.json)
    dados = json.loads(jp.read_text(encoding="utf-8"))
    tipo = dados["tipo"]
    html_p = jp.with_suffix(".html")
    html = html_p.read_text(encoding="utf-8") if html_p.is_file() else ""
    cor = cores_e_fontes(html)
    ok = {"docx": ("proposta", "orcamento", "contrato", "recibo", "onepager"), "xlsx": ("orcamento",), "pptx": ("apresentacao",)}
    if tipo not in ok[a.formato]:
        print("erro: %s não gera .%s (tipos aceitos: %s)" % (tipo, a.formato, ", ".join(ok[a.formato])), file=sys.stderr)
        return 1
    saida = Path(a.saida) if a.saida else jp.with_suffix("." + a.formato)
    if saida.exists():
        print("erro: %s já existe (não sobrescrevo; gere uma versão nova com gerar.py ou use --saida)" % saida, file=sys.stderr)
        return 1
    ctx = G.preparar(dados, tipo, jp.resolve().parent, rascunho=True) if a.formato != "docx" else {}
    if a.formato == "docx":
        if not html:
            print("erro: falta %s (gere antes com gerar.py)" % html_p.name, file=sys.stderr)
            return 1
        para_docx(html, cor, saida, "%s · %s" % (jp.stem.replace("_v", " · v"), dados.get("emissor", {}).get("nome", "")))
    else:
        ctx.update(numero=dados.get("numero", ""), versao=jp.stem.rsplit("_v", 1)[-1])
        (para_xlsx if a.formato == "xlsx" else para_pptx)(ctx, cor, saida)
    print(saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
