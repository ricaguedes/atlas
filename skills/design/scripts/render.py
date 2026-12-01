#!/usr/bin/env python3
"""Motor comum de renderização do pacote: HTML -> PNG/PDF pelo Chrome headless e medição do layout no navegador.

Fonte única: conteudo/carrossel.py, documentos/gerar.py e artes/arte.py importam daqui (não copie as funções).
  achar_chrome(pedido=None)                       caminho do Chrome/Edge/Chromium
  html_para_png(html, saida, largura_px, altura_px)
  html_para_pdf(html, saida, largura_mm=None, altura_mm=None)   com medidas: força @page do tamanho pedido
  medir(html, largura_px, altura_px, area=None, minimo_px=0, grande_px=24)
      -> {"falhas", "avisos", "menor_fonte", "textos", "imagens"}: estouro de texto, fonte abaixo do mínimo, texto fora da
         área (x, y, largura, altura em px CSS), contraste texto/fundo (AA: 4,5:1; 3:1 se >= grande_px ou
         negrito >= 0,78 x grande_px), texto sobre foto sem faixa (cobertura < 50%) e fonte que não carregou;
         "imagens": cada foto com tamanho natural, caixa e dpi efetivo (96 / px CSS por px da imagem).
  tamanho_png(png) -> (l, a) · tamanho_pdf_mm(pdf) -> (l, a) da 1ª página · paginas_pdf(pdf)
`html` = caminho de um .html ou URL (file://, http://). Elemento com atributo data-ignorar fica fora da medição.
Chrome: argumento > CHROME_PATH > CHROME > instalado (mac, Windows, Linux). Instalar: mac `brew install --cask
google-chrome`; Windows `winget install Google.Chrome`. Só biblioteca padrão, Python 3.9+ (Windows: `python`).
CLI: render.py png|pdf|medir <html> ... (render.py <comando> --help). Códigos: 0 ok; 1 medição reprovou; 2 erro.
"""
from __future__ import annotations

import argparse
import html as _html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

MM_PX = 96 / 25.4  # 1 mm em px CSS
MM_PT = 72 / 25.4  # 1 mm em pontos de PDF
FOLGA = 200  # px CSS a mais na altura da janela do screenshot (recortados depois)
NOMES_PATH = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge"]


class ErroRender(RuntimeError):
    pass


def _fixos() -> list:
    fixos = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            fixos += [base + r"\Google\Chrome\Application\chrome.exe", base + r"\Microsoft\Edge\Application\msedge.exe"]
    return fixos + [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def achar_chrome(pedido: str | None = None) -> str:
    """Pedido explícito (argumento, CHROME_PATH ou CHROME) que não existe é erro: não troca de navegador calado."""
    for c in (pedido, os.environ.get("CHROME_PATH"), os.environ.get("CHROME")):
        if c:
            if Path(c).is_file() or shutil.which(c):
                return shutil.which(c) or c
            raise ErroRender("Chrome não encontrado em %s" % c)
    for c in _fixos():
        if Path(c).is_file():
            return c
    for n in NOMES_PATH:
        if shutil.which(n):
            return shutil.which(n)
    raise ErroRender("Chrome/Edge/Chromium não encontrado. Instale (mac: brew install --cask google-chrome; Windows: "
                     "winget install Google.Chrome) ou aponte CHROME_PATH.")


def url_de(html) -> str:
    s = str(html)
    return s if re.match(r"^(file|https?|data):", s) else Path(s).resolve().as_uri()


def rodar_chrome(args: list, largura: int = 1280, altura: int = 800, chrome: str | None = None,
                 timeout: int = 120, escala: float = 1) -> subprocess.CompletedProcess:
    """Chrome headless com perfil temporário e 8 s de tempo virtual (fontes e imagens carregam). escala = px por px CSS."""
    perfil = tempfile.mkdtemp(prefix="atlas-chrome-")  # apagado com tolerância: no Windows o Chrome segura arquivos
    cmd = [chrome or achar_chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           "--force-device-scale-factor=%g" % escala, "--no-first-run", "--no-pdf-header-footer",
           "--user-data-dir=" + perfil, "--virtual-time-budget=8000", "--window-size=%d,%d" % (largura, altura)] + args
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ErroRender("o Chrome passou de %d s (página travada?)" % timeout)
    finally:
        shutil.rmtree(perfil, ignore_errors=True)


def _injetado(html, trecho: str, antes_de: str):
    """Cópia temporária do HTML, na mesma pasta (caminhos relativos continuam valendo), com o trecho injetado."""
    p = Path(str(html))
    if not p.is_file():
        raise ErroRender("para injetar medida ou script, passe o caminho de um .html (não URL): %s" % html)
    t = p.read_text(encoding="utf-8")
    i = t.lower().rfind(antes_de)
    t = t[:i] + trecho + t[i:] if i >= 0 else (trecho + t if antes_de == "</head>" else t + trecho)
    tmp = p.with_name(".%s.atlas-%d.html" % (p.stem, os.getpid()))
    tmp.write_text(t, encoding="utf-8")
    return tmp


def tamanho_png(png) -> tuple:
    d = Path(png).read_bytes()[:24] if Path(png).is_file() else b""
    return struct.unpack(">II", d[16:24]) if d[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)


def recortar_png(png, altura: int) -> None:
    """Corta o PNG nas primeiras `altura` linhas sem decodificar os filtros (cada linha só depende da de cima)."""
    d = Path(png).read_bytes()
    i, antes, idat, depois = 8, b"", b"", b""
    while i < len(d):
        n, tipo = struct.unpack(">I4s", d[i:i + 8])
        bloco = d[i:i + 12 + n]
        if tipo == b"IHDR":
            w, h, prof, cor = struct.unpack(">IIBB", d[i + 8:i + 18])
            ihdr = bytearray(d[i + 8:i + 8 + n])
        elif tipo == b"IDAT":
            idat += d[i + 8:i + 8 + n]
        elif tipo != b"IEND":
            antes, depois = (antes + bloco, depois) if not idat else (antes, depois + bloco)
        i += 12 + n
    if altura >= h:
        return
    linha = 1 + (w * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[cor] * prof + 7) // 8
    ihdr[4:8] = struct.pack(">I", altura)
    def chunk(tp, dd):
        return struct.pack(">I", len(dd)) + tp + dd + struct.pack(">I", zlib.crc32(tp + dd) & 0xFFFFFFFF)
    novo = zlib.compress(zlib.decompress(idat)[:linha * altura], 6)
    Path(png).write_bytes(d[:8] + chunk(b"IHDR", bytes(ihdr)) + antes + chunk(b"IDAT", novo) + depois + chunk(b"IEND", b""))


def html_para_png(html, saida, largura_px: int, altura_px: int, chrome: str | None = None, escala: float = 1) -> Path:
    """largura/altura em px CSS; o PNG sai com round(px x escala) (escala 300/96 = 300 dpi de página em mm).
    A janela ganha FOLGA px embaixo e o PNG é recortado: o headless às vezes pinta menos que a janela e deixava
    uma faixa branca no rodapé. Por isso a página deve ter altura fixa (não use vh)."""
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    r = rodar_chrome(["--screenshot=" + str(saida.resolve()), url_de(html)], largura_px, altura_px + FOLGA, chrome,
                     escala=escala)
    if saida.is_file():
        recortar_png(saida, round(altura_px * escala))
    esperado, real = (round(largura_px * escala), round(altura_px * escala)), tamanho_png(saida)
    if max(abs(a - b) for a, b in zip(real, esperado)) > (0 if escala == 1 else 1):  # escala fracionária: ±1 px
        raise ErroRender("%s saiu com %s, esperado %dx%d. %s" % ((saida.name, "x".join(map(str, tamanho_png(saida))))
                                                                  + esperado + (r.stderr.strip()[-300:],)))
    return saida


def _caixas(pdf) -> list:
    return re.findall(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", Path(pdf).read_bytes())


def tamanho_pdf_mm(pdf) -> tuple:
    c = _caixas(pdf)
    if not c:
        raise ErroRender("MediaBox não achada em %s" % pdf)
    x0, y0, x1, y1 = map(float, c[0])
    return round((x1 - x0) / MM_PT, 2), round((y1 - y0) / MM_PT, 2)


def paginas_pdf(pdf) -> int:
    return len(re.findall(rb"/Type\s*/Page(?![s\w])", Path(pdf).read_bytes()))


def html_para_pdf(html, saida, largura_mm: float | None = None, altura_mm: float | None = None,
                  chrome: str | None = None) -> Path:
    """Sem medidas: vale o @page do próprio HTML. Com medidas: injeta @page {size; margin:0} e confere o PDF (±0,5 mm)."""
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    if largura_mm and altura_mm:
        tmp = _injetado(html, "<style>@page{size:%gmm %gmm;margin:0}</style>" % (largura_mm, altura_mm), "</head>")
    try:
        r = rodar_chrome(["--print-to-pdf=" + str(saida.resolve()), url_de(tmp or html)], chrome=chrome)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
    if not saida.is_file() or saida.stat().st_size < 1000:
        raise ErroRender("Chrome não gerou o PDF: %s" % (r.stderr.strip()[-400:] or "sem saída"))
    if largura_mm and altura_mm:
        l, a = tamanho_pdf_mm(saida)
        if abs(l - largura_mm) > 0.5 or abs(a - altura_mm) > 0.5:
            raise ErroRender("PDF saiu com %gx%g mm, esperado %gx%g mm" % (l, a, largura_mm, altura_mm))
    return saida


# Contraste WCAG no navegador. Também usado pelo modelo do carrossel ({{JS_CORES}}): mude aqui, vale nos dois.
JS_CORES = r"""function cor(c) { const k = document.createElement('canvas').getContext('2d'); k.fillStyle = '#000'; k.fillStyle = c; k.fillRect(0, 0, 1, 1);
  return [...k.getImageData(0, 0, 1, 1).data].slice(0, 3); }
function lum(r) { const l = r.map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); });
  return .2126 * l[0] + .7152 * l[1] + .0722 * l[2]; }
function razao(a, b) { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + .05) / (y + .05); }"""

JS_MEDIR = r"""(async () => {
const CFG = __CFG__, [AX, AY, AW, AH] = CFG.area, falhas = [], avisos = [], textos = [], fams = new Set();
await document.fonts.ready;
await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
function corA(c) { const k = document.createElement('canvas').getContext('2d'); k.fillStyle = 'rgba(0,0,0,0)'; k.fillStyle = c;
  k.fillRect(0, 0, 1, 1); const d = k.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; }
const sobre = (c, b) => [0, 1, 2].map(i => c[i] * c[3] + b[i] * (1 - c[3]));
const eTexto = e => !e.closest('[data-ignorar],script,style,head') && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
const ancestrais = e => { const a = []; for (let x = e; x; x = x.parentElement) a.push(x); return a; };
function fundo(e, x, y) {  // camadas de cima para baixo até cor opaca ou foto; (x, y) em coordenadas da página
  scrollTo(x - innerWidth / 2, y - innerHeight / 2);  // no --dump-dom a janela é menor que a página
  const pilha = document.elementsFromPoint(x - scrollX, y - scrollY), i = pilha.indexOf(e), camadas = [];
  if (i < 0) avisos.push(`contraste medido só pelos elementos-pai (texto coberto ou fora da janela): ${e.textContent.trim().slice(0, 28)}`);
  let foto = false;
  for (const x of (i >= 0 ? pilha.slice(i) : ancestrais(e))) {
    const s = getComputedStyle(x);
    if (['IMG', 'VIDEO', 'CANVAS', 'PICTURE'].includes(x.tagName) || /url\(/.test(s.backgroundImage)) { foto = true; break; }
    if (/gradient/.test(s.backgroundImage)) {
      const cs = (s.backgroundImage.match(/rgba?\([^)]*\)|#[0-9a-f]{3,8}\b/gi) || []).map(corA);
      if (cs.length) { const m = [0, 1, 2, 3].map(k => cs.reduce((a, c) => a + c[k], 0) / cs.length); camadas.push(m); if (m[3] >= .99) break; }
    }
    const c = corA(s.backgroundColor);
    if (c[3] > 0) { camadas.push(c); if (c[3] >= .99) break; }
  }
  const cobre = 1 - camadas.reduce((p, c) => p * (1 - c[3]), 1);
  const bases = foto ? [[255, 255, 255], [0, 0, 0]] : [[255, 255, 255]];
  return {foto, cobre, cores: bases.map(b => camadas.slice().reverse().reduce((acc, c) => sobre(c, acc), b))};
}
scrollTo(0, 0);
const lista = [...document.body.querySelectorAll('*')].filter(eTexto).map(e => {
  const rg = document.createRange(); rg.selectNodeContents(e); return [e, rg.getBoundingClientRect(), e.getBoundingClientRect()]; });
const rects = new Map([...document.querySelectorAll('*')].map(x => [x, x.getBoundingClientRect()]));
for (const [e, t, b] of lista) {
  const s = getComputedStyle(e);
  if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) continue;
  if (!t.width || !t.height) continue;
  const fs = parseFloat(s.fontSize), peso = +s.fontWeight || 400;
  const nome = (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/)[0] : e.tagName.toLowerCase())
    + ' "' + e.textContent.trim().replace(/\s+/g, ' ').slice(0, 28) + '"';
  textos.push({nome, fs, peso, x: Math.round(t.left), y: Math.round(t.top), l: Math.round(t.width), a: Math.round(t.height)});
  fams.add(s.fontFamily.split(',')[0].trim().replace(/["']/g, ''));
  if (fs < CFG.minimo - .05) falhas.push(`fonte ${fs.toFixed(1)}px abaixo do mínimo ${CFG.minimo}px: ${nome}`);
  const estoura = s.display !== 'inline' && (e.scrollHeight > e.clientHeight + fs * .15 || t.bottom > b.bottom + fs * .15 || t.right > b.right + 2);
  let cortado = false;
  for (let p = e.parentElement; p && !cortado; p = p.parentElement) {
    const ps = getComputedStyle(p), pr = rects.get(p);
    if (ps.overflow !== 'visible' && (t.bottom > pr.bottom + 1 || t.right > pr.right + 1 || t.top < pr.top - 1 || t.left < pr.left - 1)) cortado = true;
  }
  if (estoura || cortado) falhas.push(`texto estoura a caixa${cortado ? ' e fica cortado' : ''}: ${nome}`);
  if (t.left < AX - 1 || t.top < AY - 1 || t.right > AX + AW + 1 || t.bottom > AY + AH + 1) falhas.push(`texto fora da área segura: ${nome}`);
  if (cortado) continue;  // escondido: contraste não se aplica
  const f = fundo(e, t.left + t.width / 2, t.top + t.height / 2), tc = corA(s.color);
  if (f.foto && f.cobre < .5) { falhas.push(`texto sobre foto sem faixa (cobertura ${Math.round(f.cobre * 100)}%; mínimo 50%): ${nome}`); continue; }
  const rz = Math.min(...f.cores.map(bg => razao(sobre(tc, bg), bg))), grande = fs >= CFG.grande || (fs >= CFG.grande * .78 && peso >= 700);
  textos[textos.length - 1].contraste = +rz.toFixed(2);
  if (rz < (grande ? 3 : 4.5)) falhas.push(`contraste ${rz.toFixed(2)} (mínimo ${grande ? 3 : 4.5}): ${nome}`);
}
for (const n of fams) {
  const faces = [...document.fonts].filter(f => f.family.replace(/["']/g, '') === n);
  if (faces.length && !faces.some(f => f.status === 'loaded')) falhas.push(`fonte não carregou: ${n}`);
  if (!faces.length && !/^(serif|sans-serif|monospace|system-ui|cursive)$/.test(n)) avisos.push(`fonte sem @font-face (usa a do sistema, se houver): ${n}`);
}
scrollTo(0, 0);
const imagens = [], nat = async u => new Promise(r => { const i = new Image(); i.onload = () => r([i.naturalWidth, i.naturalHeight]); i.onerror = () => r([0, 0]); i.src = u; });
for (const e of document.body.querySelectorAll('*')) {  // dpi efetivo = 96 / (px CSS por px da imagem)
  if (e.closest('[data-ignorar]')) continue;
  const s = getComputedStyle(e), u = e.tagName === 'IMG' ? e.currentSrc : ((s.backgroundImage.match(/url\(["']?([^"')]+)/) || [])[1]);
  const r = e.getBoundingClientRect();
  if (!u || !r.width || !r.height || s.display === 'none' || /\.svg([?#]|$)|^data:image\/svg/i.test(u)) continue;  // vetor: sem dpi
  const [nw, nh] = e.tagName === 'IMG' ? [e.naturalWidth, e.naturalHeight] : await nat(u);
  if (!nw) { falhas.push(`imagem não carregou: ${u.split('/').pop()}`); continue; }
  const sx = r.width / nw, sy = r.height / nh, ajuste = e.tagName === 'IMG' ? s.objectFit : s.backgroundSize;
  const esc = ajuste === 'contain' ? Math.min(sx, sy) : Math.max(sx, sy);
  imagens.push({arquivo: decodeURIComponent(u.split('/').pop()), natural: [nw, nh], caixa: [Math.round(r.width), Math.round(r.height)],
    x: Math.round(r.left), y: Math.round(r.top), dpi: Math.round(96 / esc)});
}
const pre = document.createElement('pre'); pre.id = 'resultado-medir'; pre.style.display = 'none';
pre.textContent = 'RESULTADO_MEDIR ' + JSON.stringify({falhas, avisos, textos, imagens, familias: [...fams],
  menor_fonte: textos.length ? Math.min(...textos.map(x => x.fs)) : null}) + ' FIM';
document.body.appendChild(pre);
})();"""


def medir(html, largura_px: int, altura_px: int, area=None, minimo_px: float = 0, grande_px: float = 24,
          chrome: str | None = None) -> dict:
    """Mede o HTML aberto em largura_px x altura_px. area = (x, y, largura, altura) em px; padrão: a página toda."""
    cfg = {"area": list(area or (0, 0, largura_px, altura_px)), "minimo": minimo_px, "grande": grande_px}
    js = "<script>\n%s\n%s\n</script>" % (JS_CORES, JS_MEDIR.replace("__CFG__", json.dumps(cfg)))
    tmp = _injetado(html, js, "</body>")
    try:
        r = rodar_chrome(["--dump-dom", url_de(tmp)], largura_px, altura_px, chrome)
    finally:
        tmp.unlink(missing_ok=True)
    m = re.search(r"RESULTADO_MEDIR (\{.*?\}) FIM", r.stdout, re.S)
    if not m:
        raise ErroRender("o Chrome não devolveu a medição (rc=%s). %s" % (r.returncode, r.stderr.strip()[-300:]))
    return json.loads(_html.unescape(m.group(1)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("png", help="HTML -> PNG no tamanho exato")
    p.add_argument("html"), p.add_argument("saida"), p.add_argument("largura", type=int), p.add_argument("altura", type=int)
    p = sub.add_parser("pdf", help="HTML -> PDF (medidas em mm opcionais)")
    p.add_argument("html"), p.add_argument("saida")
    p.add_argument("--mm", nargs=2, type=float, metavar=("LARGURA", "ALTURA"))
    p = sub.add_parser("medir", help="estouro, menor fonte, área segura e contraste (JSON)")
    p.add_argument("html"), p.add_argument("largura", type=int), p.add_argument("altura", type=int)
    p.add_argument("--area", nargs=4, type=float, metavar=("X", "Y", "L", "A"))
    p.add_argument("--minimo", type=float, default=0, help="menor fonte aceita em px")
    p.add_argument("--grande", type=float, default=24, help="px a partir do qual o texto é 'grande' (3:1)")
    for p in sub.choices.values():
        p.add_argument("--chrome", help="caminho do Chrome/Edge/Chromium")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "png":
            print(html_para_png(a.html, a.saida, a.largura, a.altura, a.chrome))
        elif a.cmd == "pdf":
            s = html_para_pdf(a.html, a.saida, *(a.mm or (None, None)), chrome=a.chrome)
            print("%s (%gx%g mm, %d pág.)" % ((s,) + tamanho_pdf_mm(s) + (paginas_pdf(s),)))
        else:
            r = medir(a.html, a.largura, a.altura, a.area, a.minimo, a.grande, a.chrome)
            print(json.dumps({k: v for k, v in r.items() if k != "textos"}, ensure_ascii=False, indent=1))
            return 1 if r["falhas"] else 0
    except (ErroRender, OSError) as e:
        print("ERRO: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
