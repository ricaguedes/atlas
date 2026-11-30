#!/usr/bin/env python3
"""Catálogo em PDF a partir de fotos/final/<destino>/ (padrão: catalogo): HTML de impressão (A4) + Chrome headless.
Fonte única do catálogo de produtos do pacote.

Dados opcionais: CSV com cabeçalho `codigo,nome,preco,descricao` (codigo = nome do arquivo sem extensão); sem CSV sai só foto + código.
Preço e texto entram exatamente como estão no CSV (confira antes: preço errado em catálogo é problema do cliente).
Cores e fonte vêm da marca do cliente (`estudio.py mostrar`): --cor-destaque, --cor-fundo, --cor-texto, --fonte, --logo.
Saída: fotos/final/catalogo.html e catalogo.pdf (ao lado das pastas por destino). Chrome: mac /Applications/Google Chrome.app; Windows Program Files; Linux google-chrome.
Exemplo:
  catalogo.py --titulo "Coleção Verão" --dados produtos.csv --cor-destaque "#8a5a2b" --colunas 2 --projeto .
"""
from __future__ import annotations

import argparse
import csv
import html
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _comum as C  # noqa: E402

CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           r"C:\Program Files\Google\Chrome\Application\chrome.exe",
           r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]

CSS = """
@page { size: A4; margin: 0 }
:root { --destaque: %(destaque)s; --fundo: %(fundo)s; --texto: %(texto)s; --fonte: %(fonte)s }
* { box-sizing: border-box }
body { margin: 0; background: var(--fundo); color: var(--texto); font-family: var(--fonte), system-ui, sans-serif }
.pag { width: 210mm; height: 297mm; padding: 16mm 14mm; page-break-after: always; overflow: hidden; position: relative }
.capa { display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center }
.capa h1 { font-size: 34pt; margin: 8mm 0 2mm; color: var(--destaque) }
.capa p { font-size: 13pt; margin: 0; opacity: .75 }
.capa img { max-width: 60mm; max-height: 30mm }
.grade { display: grid; grid-template-columns: repeat(%(colunas)d, 1fr); gap: 8mm; height: 100%% }
.item { display: flex; flex-direction: column; min-height: 0 }
.item .foto { flex: 1; min-height: 0; border-radius: 3mm; overflow: hidden; background: #fff; display: flex }
.item img { width: 100%%; height: 100%%; object-fit: contain }
.item h3 { font-size: 11pt; margin: 3mm 0 0 }
.item .cod { font-size: 8pt; opacity: .6 }
.item .preco { font-weight: 700; color: var(--destaque); font-size: 12pt }
.item p { font-size: 8.5pt; margin: 1mm 0 0; opacity: .85 }
.rodape { position: absolute; bottom: 7mm; left: 14mm; right: 14mm; font-size: 8pt; opacity: .55; display: flex; justify-content: space-between }
"""


def esc(x):
    return html.escape(str(x or ""))


def montar(itens, dados, a, pasta_html: Path, final: Path) -> str:
    por_pag = a.colunas * a.linhas
    paginas = [itens[i:i + por_pag] for i in range(0, len(itens), por_pag)]
    css = CSS % {"destaque": a.cor_destaque, "fundo": a.cor_fundo, "texto": a.cor_texto, "fonte": a.fonte, "colunas": a.colunas}
    out = [f"<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>{esc(a.titulo)}</title><style>{css}</style><body>"]
    logo = f"<img src='{esc(os.path.relpath(Path(a.logo).resolve(), pasta_html))}' alt=''>" if a.logo else ""
    out.append(f"<section class='pag capa'>{logo}<h1>{esc(a.titulo)}</h1><p>{esc(a.subtitulo)}</p></section>")
    for n, pg in enumerate(paginas, 1):
        out.append(f"<section class='pag'><div class='grade' style='grid-template-rows:repeat({a.linhas},1fr)'>")
        for f in pg:
            d = dados.get(f.stem, {})
            rel = os.path.relpath(f.resolve(), pasta_html)
            out.append(f"<div class='item'><div class='foto'><img src='{esc(rel)}' alt='{esc(d.get('nome') or f.stem)}'></div>"
                       f"<h3>{esc(d.get('nome') or f.stem)}</h3><span class='cod'>{esc(f.stem if d.get('nome') else '')}</span>"
                       f"<span class='preco'>{esc(d.get('preco'))}</span><p>{esc(d.get('descricao'))}</p></div>")
        out.append(f"</div><div class='rodape'><span>{esc(a.titulo)}</span><span>{n}</span></div></section>")
    out.append("</body></html>")
    return "".join(out)


def achar_chrome():
    for c in CHROMES:
        if Path(c).exists():
            return c
    return shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--destino", default="catalogo", help="pasta em fotos/final (padrão catalogo)")
    ap.add_argument("--titulo", default="Catálogo")
    ap.add_argument("--subtitulo", default="")
    ap.add_argument("--dados", help="CSV codigo,nome,preco,descricao")
    ap.add_argument("--logo")
    ap.add_argument("--colunas", type=int, default=2)
    ap.add_argument("--linhas", type=int, default=3)
    ap.add_argument("--cor-destaque", default="#1a1a1a")
    ap.add_argument("--cor-fundo", default="#ffffff")
    ap.add_argument("--cor-texto", default="#222222")
    ap.add_argument("--fonte", default="Helvetica")
    ap.add_argument("--so-html", action="store_true", help="não gera o PDF")
    a = ap.parse_args()

    p = C.pastas(a.projeto)
    final = p["final"] / a.destino
    itens = C.listar_imagens(final) if final.is_dir() else []
    if not itens:
        C.sair(f"Sem imagens em {final}. Rode padronizar.py --destino {a.destino} antes.")
    dados = {}
    if a.dados:
        with open(a.dados, encoding="utf-8-sig", newline="") as fh:
            dados = {r.get("codigo", "").strip(): r for r in csv.DictReader(fh)}
        sem = [f.stem for f in itens if f.stem not in dados]
        if sem:
            print(f"AVISO: sem linha no CSV para: {', '.join(sem)} (saem só com foto e código)")
    pasta = p["final"]
    pasta.mkdir(parents=True, exist_ok=True)
    arq_html = pasta / "catalogo.html"
    arq_html.write_text(montar(itens, dados, a, pasta, final), encoding="utf-8")
    print(f"html: {arq_html} ({len(itens)} produtos)")
    if a.so_html:
        return
    chrome = achar_chrome()
    if not chrome:
        C.sair("Chrome não encontrado. Abra o HTML no navegador e use Imprimir > Salvar como PDF (A4, sem margens, com gráficos de fundo).", 2)
    pdf = pasta / "catalogo.pdf"
    r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--hide-scrollbars",
                        f"--print-to-pdf={pdf}", arq_html.resolve().as_uri()], capture_output=True, text=True, timeout=180)
    if not pdf.exists() or pdf.stat().st_size < 1000:
        C.sair(f"Chrome não gerou o PDF: {r.stderr[-300:]}", 3)
    print(f"pdf: {pdf} ({pdf.stat().st_size // 1024} KB). Confira as páginas olhando (pdftoppm ou o próprio Chrome).")


if __name__ == "__main__":
    main()
