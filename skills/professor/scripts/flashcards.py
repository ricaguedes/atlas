#!/usr/bin/env python3
"""Gera flashcards importáveis no Anki (TSV/CSV com cabeçalho) a partir de um markdown de perguntas e respostas.

Entrada (uma carta por bloco; resposta pode ter várias linhas, até a próxima pergunta ou linha em branco dupla):
    P: O que é a chave Pix?
    R: Um apelido para a sua conta: CPF, celular, e-mail ou chave aleatória.
Aceita também Q:/A: e marcadores no início ("- ", "1. "). Título (`# ` com espaço) fecha a carta e é ignorado; bloco ``` dentro da resposta é mantido.

Uso:
    python3 flashcards.py perguntas.md -o pix.txt --deck "Pix" --tags "pix financas"
    python3 flashcards.py perguntas.md -o pix.csv --sep virgula
No Anki: Arquivo > Importar > escolha o arquivo (o cabeçalho já define separador, HTML, baralho e etiquetas).
Só biblioteca padrão (Python 3.9+). Windows: use `python` ou `py` no lugar de `python3`.
"""
import argparse
import csv
import html
import re
import sys
from io import StringIO
from pathlib import Path

RE_P = re.compile(r"^\s*(?:[-*]\s+|\d+[.)]\s+)?\**(P|Q)\**\s*:\**\s*(.*)$", re.I)
RE_R = re.compile(r"^\s*(?:[-*]\s+|\d+[.)]\s+)?\**(R|A)\**\s*:\**\s*(.*)$", re.I)
RE_TITULO = re.compile(r"^\s*#{1,6}\s")
SEPS = {"tab": ("\t", "tab"), "virgula": (",", "comma"), "ponto-e-virgula": (";", "semicolon")}


def ler_cartas(texto: str):
    """Devolve (cartas, erros). Carta = (pergunta, resposta, linha da pergunta)."""
    cartas, erros = [], []
    perg, resp, lin, modo, brancos, cerca = None, [], 0, None, 0, False

    def fechar():
        if perg is None:
            return
        r = "\n".join(resp).strip()
        if not perg.strip():
            erros.append("linha %d: pergunta vazia" % lin)
        elif not r:
            erros.append("linha %d: pergunta sem resposta (R:)" % lin)
        else:
            cartas.append((perg.strip(), r, lin))

    for n, l in enumerate(texto.splitlines(), 1):
        if modo == "r" and (cerca or l.lstrip().startswith("```")):
            if l.lstrip().startswith("```"):
                cerca = not cerca
            resp.extend([""] * brancos + [l.rstrip()])
            brancos = 0
            continue
        mp, mr = RE_P.match(l), RE_R.match(l)
        if RE_TITULO.match(l) or mp:
            fechar()
            perg, modo = None, None
            if mp:
                perg, resp, lin, modo, brancos = mp.group(2), [], n, "p", 0
        elif mr and modo == "p":
            resp, modo, brancos = [mr.group(2)], "r", 0
        elif mr and modo is None:
            erros.append("linha %d: resposta sem pergunta antes" % n)
        elif modo == "p" and l.strip():
            perg += " " + l.strip()
        elif modo == "r":
            if not l.strip():
                brancos += 1
                if brancos >= 2:
                    fechar()
                    perg, modo = None, None
                continue
            resp.extend([""] * brancos + [l.rstrip()])
            brancos = 0
    fechar()
    return cartas, erros


def para_html(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!`)`([^`\n]+)`(?!`)", r"<code>\1</code>", t)
    return t.replace("\n", "<br>")


def gerar(cartas, sep="tab", deck=None, tags=None, cabecalho=True) -> str:
    car, nome = SEPS[sep]
    linhas = []
    if cabecalho:
        linhas += ["#separator:%s" % nome, "#html:true", "#columns:Frente%sVerso" % car]
        if deck:
            linhas.append("#deck:%s" % deck)
        if tags:
            linhas.append("#tags:%s" % " ".join(tags.split()))
    buf = StringIO()
    w = csv.writer(buf, delimiter=car, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    for p, r, _ in cartas:
        w.writerow([para_html(p) if cabecalho else p, para_html(r) if cabecalho else r])
    return "\n".join(linhas + [""]) + buf.getvalue() if linhas else buf.getvalue()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Markdown de perguntas e respostas -> arquivo de importação do Anki.",
                                 epilog="Formato da entrada: linhas 'P: ...' seguidas de 'R: ...'.")
    ap.add_argument("entrada", help="markdown com P:/R: (ou Q:/A:)")
    ap.add_argument("-o", "--saida", help="arquivo de saída (padrão: <entrada>.txt)")
    ap.add_argument("--sep", choices=sorted(SEPS), default="tab", help="separador (padrão tab)")
    ap.add_argument("--deck", help="nome do baralho no Anki (use :: para sub-baralho)")
    ap.add_argument("--tags", help="etiquetas separadas por espaço")
    ap.add_argument("--sem-cabecalho", action="store_true",
                    help="texto puro, sem linhas # do Anki (para planilha ou outro app)")
    a = ap.parse_args(argv)
    ent = Path(a.entrada)
    if not ent.is_file():
        print("erro: não achei %s" % ent, file=sys.stderr)
        return 2
    cartas, erros = ler_cartas(ent.read_text(encoding="utf-8-sig"))
    for e in erros:
        print("erro: " + e, file=sys.stderr)
    if erros or not cartas:
        if not cartas and not erros:
            print("erro: nenhuma carta (use linhas 'P:' e 'R:')", file=sys.stderr)
        return 1
    vistas = {}
    for p, _, n in cartas:
        if p.lower() in vistas:
            print("aviso: pergunta repetida nas linhas %d e %d" % (vistas[p.lower()], n), file=sys.stderr)
        vistas.setdefault(p.lower(), n)
    saida = Path(a.saida) if a.saida else ent.with_suffix(".txt")
    if saida.resolve() == ent.resolve():
        print("erro: a saída seria o próprio arquivo de entrada; use -o", file=sys.stderr)
        return 2
    saida.write_text(gerar(cartas, a.sep, a.deck, a.tags, not a.sem_cabecalho), encoding="utf-8")
    print("%d cartas -> %s" % (len(cartas), saida))
    return 0


if __name__ == "__main__":
    sys.exit(main())
