#!/usr/bin/env python3
"""Prova da peça gráfica: confere tamanho, sangria, segurança, texto, contraste, imagens, fontes e peso.

Uso:
  prova.py <pasta-da-peça>                 peça gerada pelo arte.py (lê _html/relatorio.json): prova completa
  prova.py <arquivo.pdf|png|jpg> --peca ID  arquivo de fora: tamanho, sangria (TrimBox e fundo), dpi das imagens,
                                            fontes embutidas e peso (texto e contraste só nas peças do arte.py)
  prova.py --listar                         ids de peça (tabela de references/formatos.md)
Confere: tamanho final e páginas; TrimBox/BleedBox; fundo que não chega à sangria; texto fora da área segura
(atravessando vinco, inclusive); letra abaixo do mínimo da peça; mais de 3 níveis de texto ou salto < 1,5x;
contraste < 4,5:1 (3:1 grande); texto sobre foto sem faixa; texto estourando; painel de folder com vão vazio (aviso); fonte que não carregou ou não
embutida; imagem abaixo do dpi mínimo da peça (aviso abaixo do ideal) ou ampliada no digital; peso acima do limite.
Códigos: 0 aprovado; 1 reprovado; 2 erro. Só biblioteca padrão; com Poppler (pdffonts, pdfimages, pdftoppm)
confere também PDF de fora (mac: brew install poppler; Windows: winget install oschwartz10612.Poppler).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FORMATOS = SKILL / "references" / "formatos.md"
CONTRATOS = SKILL.parent / "video" / "references" / "contratos.md"
sys.path.insert(0, str(SKILL.parent / "design" / "scripts"))
import render as R  # noqa: E402  motor comum (design/scripts/render.py)

PT_MM = 25.4 / 72


class ErroProva(Exception):
    pass


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def formatos() -> dict:
    """Linhas da tabela de formatos.md com `id` -> dict com medidas na unidade da peça (mm ou px)."""
    pecas = {}
    for linha in FORMATOS.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if len(c) != 11 or not re.fullmatch(r"`[\w-]+`", c[0]):
            continue
        tam = re.findall(r"(\d+)×(\d+)", c[2])
        un = "px" if c[2].endswith("px") else "mm"
        if "contrato" in c[4]:
            seg = zona_contrato(int(tam[0][0]), int(tam[0][1]))
        else:
            v = ([_num(x) for x in re.findall(r"[\d.,]+", c[4])] or [0])[0]
            seg = {"topo": v, "base": v, "esq": v, "dir": v}
        dpi = [int(x) for x in re.findall(r"\d+", c[5])] or None  # "300 (mín. 240)": ideal e piso
        mn = re.match(r"([\d.,]+)\s*(pt|px)", c[6])
        peso = re.match(r"([\d.,]+)\s*KB", c[7])
        pecas[c[0].strip("`")] = {
            "id": c[0].strip("`"), "nome": c[1], "unidade": un, "W": int(tam[0][0]), "H": int(tam[0][1]),
            "tamanhos": [(int(a), int(b)) for a, b in tam], "sangria": _num(c[3]),
            "seg": seg, "dpi": dpi[0] if dpi else None, "dpi_min": dpi[1] if dpi else None,
            "minimo": (_num(mn.group(1)), mn.group(2)) if mn else None, "peso_kb": _num(peso.group(1)) if peso else None,
            "modelo": None if c[8] in ("—", "-", "") else c[8], "faces": int(c[9]), "notas": c[10]}
    return pecas


def zona_contrato(w: int, h: int) -> dict:
    """Zona segura 9:16 do contrato de vídeo (fonte única: <skills>/video/references/contratos.md)."""
    t = CONTRATOS.read_text(encoding="utf-8") if CONTRATOS.is_file() else ""
    m = re.search(r"Zona segura 1080×1920: .*?x (\d+)–(\d+), y (\d+)–(\d+)", t)
    if not m:
        raise ErroProva("zona segura 9:16 não achada em %s (a skill video está instalada?)" % CONTRATOS)
    x0, x1, y0, y1 = map(int, m.groups())
    return {"topo": y0, "base": h - y1, "esq": x0, "dir": w - x1}


def peca(pid: str) -> dict:
    t = formatos()
    if pid not in t:
        raise ErroProva("peça '%s' não está em references/formatos.md (ids: %s)" % (pid, ", ".join(t)))
    return t[pid]


def minimo_px(pc: dict) -> float:
    """Menor letra da peça em px CSS (96 px/pol): pt vira px; px fica."""
    if not pc["minimo"]:
        return 0
    v, u = pc["minimo"]
    return v * 96 / 72 if u == "pt" else v


# ---------- imagem: PNG (stdlib) e borda da sangria ----------

def ler_png(caminho) -> tuple:
    """(largura, altura, canais, linhas) de PNG 8 bits RGB/RGBA/cinza sem entrelaçamento (o que o Chrome e o pdftoppm geram)."""
    d = Path(caminho).read_bytes()
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        raise ErroProva("não é PNG: %s" % caminho)
    i, idat, w, h, ch = 8, b"", 0, 0, 3
    while i < len(d):
        n, tipo = struct.unpack(">I4s", d[i:i + 8])
        corpo = d[i + 8:i + 8 + n]
        if tipo == b"IHDR":
            w, h, prof, cor, _, _, entrel = struct.unpack(">IIBBBBB", corpo)
            if prof != 8 or entrel or cor not in (0, 2, 4, 6):
                raise ErroProva("PNG fora do padrão esperado (8 bits, sem entrelaçamento): %s" % caminho)
            ch = {0: 1, 2: 3, 4: 2, 6: 4}[cor]
        elif tipo == b"IDAT":
            idat += corpo
        i += 12 + n
    cru, linhas, ant, larg = zlib.decompress(idat), [], bytearray(w * ch), w * ch
    for y in range(h):
        f, lin = cru[y * (larg + 1)], bytearray(cru[y * (larg + 1) + 1:(y + 1) * (larg + 1)])
        for x in range(larg):
            a = lin[x - ch] if x >= ch else 0
            b, c = ant[x], (ant[x - ch] if x >= ch else 0)
            if f == 1:
                lin[x] = (lin[x] + a) & 255
            elif f == 2:
                lin[x] = (lin[x] + b) & 255
            elif f == 3:
                lin[x] = (lin[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                lin[x] = (lin[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        linhas.append(lin)
        ant = lin
    return w, h, ch, linhas


def checar_borda(png, sangria_mm: float, pagina_mm: tuple, marcas_mm: float = 0) -> list:
    """Fundo deve ir até a borda da sangria: reprova o lado em que a borda externa é papel (branco) e 1 mm para dentro
    do corte não é. Fundo branco de propósito passa (os dois brancos)."""
    w, h, ch, L = ler_png(png)
    pxmm = w / pagina_mm[0]
    m, s = marcas_mm * pxmm, sangria_mm * pxmm
    def px(x, y):
        return L[int(y)][int(x) * ch:int(x) * ch + min(ch, 3)]
    def difere(fora, dentro):  # borda de papel (branca) e, para dentro do corte, outra cor (até creme claro)
        return min(fora) >= 245 and max(abs(a - b) for a, b in zip(fora, dentro)) > 10
    falhas = []
    lados = {"esquerda": lambda t: ((m + 1, t), (m + s + pxmm, t)), "direita": lambda t: ((w - m - 2, t), (w - m - s - pxmm, t)),
             "topo": lambda t: ((t, m + 1), (t, m + s + pxmm)), "base": lambda t: ((t, h - m - 2), (t, h - m - s - pxmm))}
    for lado, f in lados.items():
        vert = lado in ("esquerda", "direita")
        ini, fim = (m + s, (h if vert else w) - m - s)
        pontos = [ini + (fim - ini) * k / 40 for k in range(1, 40)]
        ruins = sum(1 for t in pontos if difere(px(*f(t)[0]), px(*f(t)[1])))
        if ruins > len(pontos) * 0.15:
            falhas.append("fundo não chega até a sangria (%s): estenda foto/cor %g mm além do corte" % (lado, sangria_mm))
    return falhas


def niveis(tamanhos: list) -> list:
    """Agrupa tamanhos de letra em níveis (diferença < 8% = mesmo nível), do maior para o menor."""
    lv = []
    for t in sorted(set(round(x, 1) for x in tamanhos), reverse=True):
        if not lv or t < lv[-1][-1] * 0.92:
            lv.append([t])
        else:
            lv[-1].append(t)
    return [g[0] for g in lv]


# ---------- conferências ----------

def _poppler(cmd: list) -> str | None:
    if not shutil.which(cmd[0]):
        return None
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def checar_fontes_pdf(pdf) -> tuple:
    out = _poppler(["pdffonts", str(pdf)])
    if out is None:
        return [], ["fontes embutidas não conferidas (instale Poppler: pdffonts)"]
    ruins = [l.split()[0] for l in out.splitlines()[2:] if re.search(r"\s(no)\s+(yes|no)\s+(yes|no)\s+\d+", l)]
    t3 = "Type 3" in out
    return (["fonte não embutida no PDF: %s" % ", ".join(ruins)] if ruins else []), (
        ["fontes Type 3 no PDF (o Chrome faz isso com fonte variável): se a gráfica recusar, converta em curvas "
         "(references/grafica.md)"] if t3 else [])


def checar_imagens(imagens: list, impresso: bool, pc: dict) -> tuple:
    """dpi efetivo contra a peça: abaixo do piso reprova, abaixo do ideal avisa; no digital, ampliação avisa."""
    f, a = [], []
    for im in imagens:
        if impresso and im["dpi"] < pc["dpi_min"]:
            f.append("imagem %s com %d dpi efetivos (mínimo %d; ideal %d): troque por maior ou reduza a área"
                     % (im["arquivo"], im["dpi"], pc["dpi_min"], pc["dpi"]))
        elif impresso and im["dpi"] < pc["dpi"]:
            a.append("imagem %s com %d dpi efetivos (ideal %d)" % (im["arquivo"], im["dpi"], pc["dpi"]))
        elif not impresso and im["dpi"] < 91:
            a.append("imagem %s ampliada %.1fx (vai parecer borrada)" % (im["arquivo"], 96 / im["dpi"]))
    return f, a


def checar_textos(rel: dict) -> list:
    """Área segura por face/painel e níveis de texto (≤ 3, salto ≥ 1,5x) a partir da medição do arte.py."""
    falhas, ph = [], rel["pagina_px"][1]
    por_face = {}
    for t in rel["medicao"]["textos"]:
        k = int((t["y"] + t["a"] / 2) // ph)
        if not 0 <= k < len(rel["areas"]):
            falhas.append("texto vazou para fora da peça: %s" % t["nome"])
            continue
        y = t["y"] - k * ph
        por_face.setdefault(k, []).append(t["fs"])
        tv = max(1, t["fs"] * .15)  # a caixa da linha passa da letra (ascendente/descendente da fonte) em entrelinha curta
        dentro = any(t["x"] >= x - 1 and y >= yy - tv and t["x"] + t["l"] <= x + w + 1 and y + t["a"] <= yy + h + tv
                     for x, yy, w, h in rel["areas"][k])
        if not dentro:
            falhas.append("face %d: texto na faixa de segurança, no vinco ou fora do corte: %s" % (k + 1, t["nome"]))
    for k, tams in sorted(por_face.items()):
        lv = niveis(tams)
        if len(lv) > 3:
            falhas.append("face %d: %d níveis de texto (%s px); máximo 3" % (k + 1, len(lv), ", ".join("%g" % x for x in lv)))
        for i in range(min(len(lv), 3) - 1):
            if lv[i] / lv[i + 1] < 1.48:
                falhas.append("face %d: salto do nível %d para o %d é %.2fx (mínimo 1,5x)" % (k + 1, i + 1, i + 2, lv[i] / lv[i + 1]))
    return falhas


def checar_vazios(rel: dict) -> list:
    """Painel (folder) com vão vertical > 35% da altura sem texto nem foto: aviso (o olho lê como inacabado)."""
    avisos, ph = [], rel["pagina_px"][1]
    caixas = [(t["x"], t["y"], t["l"], t["a"]) for t in rel["medicao"]["textos"]]
    caixas += [(i["x"], i["y"], i["caixa"][0], i["caixa"][1]) for i in rel["medicao"]["imagens"]]
    for k, areas in enumerate(rel["areas"]):
        if len(areas) < 2:
            continue
        for n, (x, y, w, h) in enumerate(areas, 1):
            ocup = sorted((max(by - k * ph, y), min(by - k * ph + ba, y + h)) for bx, by, bl, ba in caixas
                          if x <= bx + bl / 2 <= x + w and by - k * ph < y + h and by - k * ph + ba > y)
            vao, fim = 0, y
            for ini, fi in ocup + [(y + h, y + h)]:
                vao, fim = max(vao, ini - fim), max(fim, fi)
            if vao > .35 * h:
                avisos.append("face %d, painel %d: %d%% da altura vazio; distribua (foto, lista, texto maior) ou junte o conteúdo"
                              % (k + 1, n, 100 * vao / h))
    return avisos


def checar_peso(arquivo, pc: dict) -> list:
    kb = Path(arquivo).stat().st_size / 1024
    return (["%s pesa %.0f KB (limite %g KB)" % (Path(arquivo).name, kb, pc["peso_kb"])]
            if pc["peso_kb"] and kb > pc["peso_kb"] else [])


def provar_gerada(pasta: Path) -> tuple:
    rel = json.loads((pasta / "_html" / "relatorio.json").read_text(encoding="utf-8"))
    pc, falhas, avisos = rel["spec"], [], []
    impresso = pc["unidade"] == "mm"
    med = rel["medicao"]
    falhas += [f for f in med["falhas"] if "fora da área segura" not in f]
    avisos += med["avisos"]
    falhas += checar_textos(rel)
    avisos += checar_vazios(rel)
    f, a = checar_imagens(med["imagens"], impresso, pc)
    falhas, avisos = falhas + f, avisos + a
    if impresso:
        pdf = pasta / rel["pdf"]
        esperado = rel["pagina_mm_marcas"]
        l, h = R.tamanho_pdf_mm(pdf)
        if abs(l - esperado[0]) > 0.5 or abs(h - esperado[1]) > 0.5:
            falhas.append("PDF com %gx%g mm; esperado %gx%g mm (final + sangria%s)" % (l, h, esperado[0], esperado[1],
                                                                                       " + marcas" if rel["marcas"] else ""))
        if R.paginas_pdf(pdf) != pc["faces"]:
            falhas.append("PDF com %d páginas; a peça tem %d faces" % (R.paginas_pdf(pdf), pc["faces"]))
        if pc["sangria"] and b"/TrimBox" not in pdf.read_bytes():
            avisos.append("PDF sem TrimBox/BleedBox (instale pypdf: pip install pypdf); a gráfica mede pelo tamanho")
        f, a = checar_fontes_pdf(pdf)
        falhas, avisos = falhas + f, avisos + a
        for i, png in enumerate(rel["provas"], 1):
            falhas += ["face %d: %s" % (i, x) for x in checar_borda(pasta / png, pc["sangria"], rel["pagina_mm"])]
    for arq in rel["finais"]:
        falhas += checar_peso(pasta / arq, pc) if not impresso else []
        if not (pasta / arq).is_file():
            falhas.append("arquivo final não existe: %s" % arq)
    menor = med["menor_fonte"]
    info = "menor letra %s" % ("%.1f pt" % (menor * 72 / 96) if impresso else "%g px" % menor) if menor else "sem texto"
    return falhas, avisos, info


def provar_arquivo(arq: Path, pc: dict) -> tuple:
    falhas, avisos = [], ["texto, contraste e área segura só são medidos nas peças do arte.py: olhe a imagem"]
    impresso, s = pc["unidade"] == "mm", pc["sangria"]
    com = [(w + 2 * s, h + 2 * s) for w, h in pc["tamanhos"]]
    def casa(lh, lista):
        return any(abs(lh[0] - w) <= 0.5 and abs(lh[1] - a) <= 0.5 for w, a in lista)
    if arq.suffix.lower() == ".pdf":
        l, h = R.tamanho_pdf_mm(arq)
        trim, marcas = caixa_mm(arq, b"TrimBox"), 0
        if trim:  # com TrimBox: o corte manda; o que sobra em volta é sangria (+ marcas de corte)
            sobra = min(l - trim[0], h - trim[1]) / 2
            marcas = max(0, sobra - s)
            if not casa(trim, pc["tamanhos"]):
                falhas.append("corte (TrimBox) com %gx%g mm; esperado %gx%g mm" % (trim + pc["tamanhos"][0]))
            elif sobra < s - 0.3:
                falhas.append("só %.1f mm em volta do corte; a peça pede %g mm de sangria" % (sobra, s))
        elif casa((l, h), pc["tamanhos"]) and s:
            falhas.append("PDF no tamanho final, sem os %g mm de sangria (esperado %gx%g mm)" % (s, com[0][0], com[0][1]))
        elif not casa((l, h), com):
            falhas.append("PDF com %gx%g mm; esperado %gx%g mm (final + sangria)" % (l, h, com[0][0], com[0][1]))
        if s and not trim:
            avisos.append("PDF sem TrimBox (a gráfica mede pelo tamanho da página)")
        f, a = checar_fontes_pdf(arq)
        falhas, avisos = falhas + f, avisos + a
        lst = _poppler(["pdfimages", "-list", str(arq)])
        ppis = [int(c[12]) for c in (l.split() for l in (lst or "").splitlines()[2:]) if len(c) > 13 and c[12].isdigit()]
        if lst is None:
            avisos.append("dpi das imagens não conferido (instale Poppler: pdfimages)")
        elif impresso and ppis and min(ppis) < pc["dpi_min"]:
            falhas.append("imagem com %d dpi efetivos no PDF (mínimo %d)" % (min(ppis), pc["dpi_min"]))
        with tempfile.TemporaryDirectory() as d:
            if s and _poppler(["pdftoppm", "-r", "30", "-png", str(arq), str(Path(d) / "p")]) is not None:
                for i, png in enumerate(sorted(Path(d).glob("p*.png")), 1):
                    falhas += ["página %d: %s" % (i, x) for x in checar_borda(png, s, (l, h), marcas)]
    else:
        w, h = R.tamanho_png(arq) if arq.suffix.lower() == ".png" else tamanho_jpg(arq)
        if impresso:
            dpi = min(w / (com[0][0] / 25.4), h / (com[0][1] / 25.4))
            if dpi < pc["dpi_min"] - 1:  # -1: o PNG do arte.py arredonda a página em até 1 px
                falhas.append("imagem com %d dpi para %gx%g mm com sangria (mínimo %d)" % (dpi, com[0][0], com[0][1], pc["dpi_min"]))
        elif (w, h) not in pc["tamanhos"]:
            falhas.append("imagem com %dx%d px; esperado %s" % (w, h, " ou ".join("%dx%d" % t for t in pc["tamanhos"])))
    falhas += checar_peso(arq, pc)
    return falhas, avisos, "%s conferido contra %s" % (arq.name, pc["id"])


def caixa_mm(pdf, nome: bytes):
    """(largura, altura) em mm da caixa /TrimBox (ou outra) da 1ª página, ou None."""
    m = re.search(rb"/" + nome + rb"\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", Path(pdf).read_bytes())
    if not m:
        return None
    x0, y0, x1, y1 = map(float, m.groups())
    return round((x1 - x0) / R.MM_PT, 2), round((y1 - y0) / R.MM_PT, 2)


def tamanho_jpg(arq) -> tuple:
    d = Path(arq).read_bytes()
    for m in re.finditer(rb"\xff[\xc0-\xc3]", d):
        h, w = struct.unpack(">HH", d[m.start() + 5:m.start() + 9])
        return w, h
    raise ErroProva("JPG sem cabeçalho de tamanho: %s" % arq)


def imprimir(falhas: list, avisos: list, info: str) -> int:
    for a in dict.fromkeys(avisos):
        print("AVISO " + a)
    for f in dict.fromkeys(falhas):
        print("FALHA " + f)
    print(("REPROVADO (%d falhas; %s)" % (len(set(falhas)), info)) if falhas else "APROVADO (%s)" % info)
    return 1 if falhas else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("alvo", nargs="?", help="pasta da peça (arte.py) ou arquivo PDF/PNG/JPG")
    ap.add_argument("--peca", help="id da peça (obrigatório para arquivo de fora)")
    ap.add_argument("--listar", action="store_true", help="lista os ids de peça e sai")
    a = ap.parse_args(argv)
    try:
        if a.listar:
            for k, v in formatos().items():
                print("%-20s %s (%s)" % (k, v["nome"], "x".join(map(str, (v["W"], v["H"]))) + " " + v["unidade"]))
            return 0
        if not a.alvo:
            ap.error("informe a pasta da peça ou o arquivo")
        alvo = Path(a.alvo)
        if alvo.is_dir():
            return imprimir(*provar_gerada(alvo))
        if not a.peca:
            raise ErroProva("arquivo de fora precisa de --peca <id> (veja --listar)")
        return imprimir(*provar_arquivo(alvo, peca(a.peca)))
    except (ErroProva, R.ErroRender, OSError, ValueError, KeyError) as e:
        print("ERRO: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
