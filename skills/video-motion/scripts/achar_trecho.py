#!/usr/bin/env python3
"""achar_trecho.py — onde está um trecho de texto num print (notícia, site, post): caixas por linha, em frações da imagem,
prontas para `dados.destaques` / `dados.circulo` do componente Print (mapa.md §16).

  achar_trecho.py <imagem> "<trecho>" [--json] [--n 2]   (--n: qual ocorrência, se o trecho aparece mais de uma vez)

OCR do Apple Vision com a caixa exata de cada trecho (macOS; o pacote `ocrmac` traz o Vision; instale no venv do estúdio:
  python3 -m venv ~/.cache/estudio/ocr-venv && ~/.cache/estudio/ocr-venv/bin/pip install -U pip && ~/.cache/estudio/ocr-venv/bin/pip install ocrmac
e rode com ~/.cache/estudio/ocr-venv/bin/python). Trecho que atravessa linhas sai com uma caixa por linha. Confira no still.
Sem macOS: meça no editor de imagem.
"""
import json
import sys
import unicodedata


def norm_idx(s):
    """Texto normalizado (minúsculo, sem acento, espaços únicos) + o índice no original de cada caractere."""
    out, idx = [], []
    for i, ch in enumerate(s or ""):
        base = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c)).lower()
        for c in base:
            if c.isspace():
                if out and out[-1] != " ":
                    out.append(" "); idx.append(i)
            else:
                out.append(c); idx.append(i)
    while out and out[-1] == " ":  # espaço no fim: tira do texto e dos índices juntos
        out.pop(); idx.pop()
    while out and out[0] == " ":
        out.pop(0); idx.pop(0)
    return "".join(out), idx


def ocorrencias(junto, alvo):
    """Posições do trecho com limite de palavra ("80" não casa dentro de "1980")."""
    out, a = [], junto.find(alvo)
    while a >= 0:
        antes, depois = junto[a - 1] if a else " ", junto[a + len(alvo)] if a + len(alvo) < len(junto) else " "
        if not (antes.isalnum() and alvo[0].isalnum()) and not (depois.isalnum() and alvo[-1].isalnum()):
            out.append(a)
        a = junto.find(alvo, a + 1)
    return out


def caixas(linhas, trecho, caixa_de, n=1, avisos=None):
    """linhas = [texto] na ordem de leitura; caixa_de(i, ini, fim) = (x, y, w, h) do intervalo de caracteres [ini, fim)
    da linha i, em frações com origem embaixo (Vision). Devolve [{x, y, w, h}] com origem em cima, uma por linha tocada."""
    alvo, _ = norm_idx(trecho)
    junto, mapa = "", []
    for i, txt in enumerate(linhas):
        t, idx = norm_idx(txt)
        if junto and junto.endswith("-") and t[:1].isalpha():  # palavra quebrada com hífen no fim da linha: junta sem o hífen
            junto, mapa = junto[:-1], mapa[:-1]
        elif junto:
            junto += " "; mapa.append(None)
        junto += t; mapa += [(i, k) for k in idx]
    achadas = ocorrencias(junto, alvo)
    if len(achadas) < n:
        return []
    if len(achadas) > 1 and avisos is not None:
        avisos.append("o trecho aparece %d vezes no print; usei a %dª (escolha com --n)" % (len(achadas), n))
    a = achadas[n - 1]
    por_linha = {}
    for pos in range(a, a + len(alvo)):
        if mapa[pos]:
            i, k = mapa[pos]
            lo, hi = por_linha.get(i, (k, k))
            por_linha[i] = (min(lo, k), max(hi, k))
    out = []
    for i, (lo, hi) in sorted(por_linha.items()):
        x, y, w, h = caixa_de(i, lo, hi + 1)
        out.append({"x": round(x, 4), "y": round(1 - y - h, 4), "w": round(w, 4), "h": round(h, 4)})
    return out


def ler_linhas(caminho):
    """OCR do Apple Vision com a caixa exata de cada intervalo de caracteres (boundingBoxForRange)."""
    import Foundation
    import Vision
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(0)
    req.setRecognitionLanguages_(["pt-BR", "en-US"])
    h = Vision.VNImageRequestHandler.alloc().initWithURL_options_(Foundation.NSURL.fileURLWithPath_(caminho), None)
    h.performRequests_error_([req], None)
    obs = []
    for o in req.results() or []:
        c = o.topCandidates_(1)[0]
        b = o.boundingBox()
        obs.append((c, b.origin.x, b.origin.y, b.size.height))
    obs.sort(key=lambda x: (-(x[2] + x[3]), x[1]))  # leitura: de cima para baixo, da esquerda para a direita

    def caixa_de(i, ini, fim):
        r, _ = obs[i][0].boundingBoxForRange_error_(Foundation.NSMakeRange(ini, fim - ini), None)
        bb = r.boundingBox()
        return bb.origin.x, bb.origin.y, bb.size.width, bb.size.height
    return [o[0].string() for o in obs], caixa_de


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    try:
        linhas, caixa_de = ler_linhas(sys.argv[1])
    except ImportError:
        sys.exit("erro: falta o Vision do macOS (pacote ocrmac). Instale como no topo deste arquivo e rode com ~/.cache/estudio/ocr-venv/bin/python")
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 1
    avisos = []
    cx = caixas(linhas, sys.argv[2], caixa_de, n, avisos)
    for a in avisos:
        print("aviso: " + a, file=sys.stderr)
    if not cx:
        sys.exit("erro: trecho não encontrado no print (OCR leu %d linhas); confira a grafia ou meça à mão" % len(linhas))
    print(json.dumps(cx, ensure_ascii=False) if "--json" in sys.argv else "\n".join("linha %d: x %.4f y %.4f w %.4f h %.4f" % (i + 1, c["x"], c["y"], c["w"], c["h"]) for i, c in enumerate(cx)))


if __name__ == "__main__":
    main()
