#!/usr/bin/env python3
"""Sorteia estímulos criativos (palavra, restrição, analogia, provocação, combinação)
das listas pt-BR em assets/. Com --semente o sorteio se repete (grave a semente no ideias.md).

Exemplos:
  python3 sortear.py --tipo palavra -n 3 --semente 42
  python3 sortear.py --tipo combinacao -n 5 --json
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ARQUIVOS = {
    "palavra": "palavras.txt",
    "restricao": "restricoes.txt",
    "analogia": "analogias.txt",
    "provocacao": "provocacoes.txt",
}


def ler_linhas(caminho):
    linhas = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#"):
            linhas.append(linha)
    return linhas


def ler_dimensoes(caminho):
    dims = []
    for linha in ler_linhas(caminho):
        nome, _, resto = linha.partition(":")
        opcoes = [o.strip() for o in resto.split("|") if o.strip()]
        if opcoes:
            dims.append((nome.strip(), opcoes))
    return dims


def sortear(tipo, n, semente, pasta=ASSETS):
    rng = random.Random(semente)
    if tipo == "combinacao":
        dims = ler_dimensoes(pasta / "combinacao.txt")
        return [{nome: rng.choice(ops) for nome, ops in dims} for _ in range(n)]
    itens = ler_linhas(pasta / ARQUIVOS[tipo])
    if n > len(itens):
        raise ValueError(f"pediu {n}, a lista '{tipo}' tem {len(itens)}")
    return rng.sample(itens, n)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tipo", required=True, choices=sorted(list(ARQUIVOS) + ["combinacao"]))
    ap.add_argument("-n", type=int, default=3, help="quantos itens (padrão 3)")
    ap.add_argument("--semente", type=int, help="semente; sem ela, usa o relógio e mostra qual foi")
    ap.add_argument("--assets", type=Path, default=ASSETS, help="pasta das listas (padrão: assets/ da skill)")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    a = ap.parse_args(argv)
    if a.n < 1:
        ap.error("-n precisa ser ≥ 1")
    semente = a.semente if a.semente is not None else int(time.time())
    try:
        itens = sortear(a.tipo, a.n, semente, a.assets)
    except (ValueError, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps({"tipo": a.tipo, "semente": semente, "itens": itens}, ensure_ascii=False, indent=2))
    else:
        print(f"# tipo={a.tipo} semente={semente}")
        for it in itens:
            print("- " + (" · ".join(f"{k}: {v}" for k, v in it.items()) if isinstance(it, dict) else it))
    return 0


if __name__ == "__main__":
    sys.exit(main())
