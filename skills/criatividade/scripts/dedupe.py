#!/usr/bin/env python3
"""Acha ideias repetidas por similaridade simples (Jaccard de palavras + trigramas de letras).
Entrada: ideias.json (usa "ideias" e, se houver, "cliches") ou .txt com 1 ideia por linha.
Saída: pares parecidos acima do limiar e ideias que batem com os clichês. Sai com 2 se achar.

Exemplo:
  python3 dedupe.py ideias.json --limiar 0.35
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

PARADAS = set("""a o as os um uma uns umas de da do das dos e em no na nos nas
para pra por com sem que se ao aos à às ou seu sua seus suas mais muito cada
como ela ele elas eles isso esse essa este esta é ser ter faz fazer""".split())


def normalizar(texto):
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", t)


def tokens(texto):
    # radical simples: 5 primeiras letras junta plural/flexão ("mães"/"mãe", "bolos"/"bolo")
    return {p[:5] for p in normalizar(texto).split() if p not in PARADAS and len(p) > 2}


def trigramas(texto):
    t = " ".join(sorted(tokens(texto)))
    return {t[i:i + 3] for i in range(len(t) - 2)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def similaridade(x, y):
    return 0.6 * jaccard(tokens(x), tokens(y)) + 0.4 * jaccard(trigramas(x), trigramas(y))


def carregar(caminho):
    if caminho.suffix == ".json":
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        ideias = [(str(i.get("id", n)), i.get("texto", "")) for n, i in enumerate(dados.get("ideias", []), 1)]
        return ideias, list(dados.get("cliches", []))
    linhas = [l.strip() for l in caminho.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [(str(n), l) for n, l in enumerate(linhas, 1)], []


def achar(ideias, cliches, limiar):
    pares = []
    for i in range(len(ideias)):
        for j in range(i + 1, len(ideias)):
            s = similaridade(ideias[i][1], ideias[j][1])
            if s >= limiar:
                pares.append((s, ideias[i][0], ideias[j][0]))
    batem = []
    for ident, texto in ideias:
        for c in cliches:
            s = similaridade(texto, c)
            if s >= limiar:
                batem.append((s, ident, c))
    return sorted(pares, reverse=True), sorted(batem, reverse=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo", type=Path, help="ideias.json ou .txt (1 ideia por linha)")
    ap.add_argument("--limiar", type=float, default=0.35, help="0–1; acima disso é repetida (padrão 0.35, calibrado em sessão real)")
    a = ap.parse_args(argv)
    try:
        ideias, cliches = carregar(a.arquivo)
    except (OSError, ValueError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    pares, batem = achar(ideias, cliches, a.limiar)
    textos = dict(ideias)
    for s, x, y in pares:
        print(f"parecidas {s:.2f}: {x} «{textos[x]}» × {y} «{textos[y]}»")
    for s, x, c in batem:
        print(f"bate com clichê {s:.2f}: {x} «{textos[x]}» × «{c}»")
    print(f"# {len(ideias)} ideias, {len(pares)} pares parecidos, {len(batem)} batem com clichês (limiar {a.limiar})")
    return 2 if pares or batem else 0


if __name__ == "__main__":
    sys.exit(main())
