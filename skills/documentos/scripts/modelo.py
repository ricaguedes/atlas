"""Motor mínimo de modelos HTML (estilo mustache, só biblioteca padrão).

  {{a.b}}        valor escapado ('' se não existir)       {{{a.b}}}   HTML cru (já escapado por quem gerou)
  {{?x}}..{{/x}} se x não for vazio/falso: 1 vez, sem repetir nem entrar (use antes de uma lista)
  {{#x}}..{{/x}} lista: repete; objeto: entra nele; verdadeiro: 1 vez; vazio/falso: nada
  {{^x}}..{{/x}} só se x for vazio/falso                  {{.}}       item atual (lista de textos)
  {{> nome}}     parcial: assets/_nome.html
"""
from __future__ import annotations

import html
import re
from pathlib import Path

TOKEN = re.compile(r"\{\{\{\s*([^}]+?)\s*\}\}\}|\{\{\s*([#^/>?]?)\s*([^}]*?)\s*\}\}")


class ErroModelo(Exception):
    pass


def _tokens(texto: str):
    pos = 0
    for m in TOKEN.finditer(texto):
        if m.start() > pos:
            yield ("txt", texto[pos:m.start()])
        yield ("cru", m.group(1)) if m.group(1) else (m.group(2) or "var", m.group(3))
        pos = m.end()
    if pos < len(texto):
        yield ("txt", texto[pos:])


def _arvore(texto: str, pasta: Path, fim: str = None, it=None, prof: int = 0):
    if prof > 8:
        raise ErroModelo("parciais aninhadas demais")
    nos = []
    it = it if it is not None else _tokens(texto)
    for tipo, val in it:
        if tipo == "/":
            if val != fim:
                raise ErroModelo("fecha {{/%s}} mas esperava {{/%s}}" % (val, fim))
            return nos
        if tipo in ("#", "^", "?"):
            nos.append((tipo, val, _arvore(texto, pasta, val, it, prof)))
        elif tipo == ">":
            arq = pasta / ("_%s.html" % val)
            if not arq.is_file():
                raise ErroModelo("parcial não encontrada: %s" % arq.name)
            nos.append(("sub", val, _arvore(arq.read_text(encoding="utf-8"), pasta, None, None, prof + 1)))
        else:
            nos.append((tipo, val, None))
    if fim is not None:
        raise ErroModelo("faltou {{/%s}}" % fim)
    return nos


def _busca(pilha: list, caminho: str):
    if caminho == ".":
        return pilha[-1]
    partes = caminho.split(".")
    for ctx in reversed(pilha):
        if isinstance(ctx, dict) and partes[0] in ctx:
            v = ctx
            for p in partes:
                if isinstance(v, dict) and p in v:
                    v = v[p]
                else:
                    return None
            return v
    return None


def _vazio(v) -> bool:
    return v is None or v is False or v == "" or v == [] or v == {}


def _render(nos, pilha: list, saida: list) -> None:
    for tipo, val, filhos in nos:
        if tipo == "txt":
            saida.append(val)
        elif tipo in ("var", "cru"):
            v = _busca(pilha, val)
            v = "" if v is None else str(v)
            saida.append(html.escape(v) if tipo == "var" else v)
        elif tipo == "sub":
            _render(filhos, pilha, saida)
        else:
            v = _busca(pilha, val)
            if tipo == "^":
                if _vazio(v):
                    _render(filhos, pilha, saida)
            elif tipo == "?":
                if not _vazio(v):
                    _render(filhos, pilha, saida)
            elif isinstance(v, list):
                for k, item in enumerate(v):
                    ctx = dict(item) if isinstance(item, dict) else item
                    if isinstance(ctx, dict):
                        ctx.update({"_n": k + 1, "_primeiro": k == 0, "_ultimo": k == len(v) - 1})
                    _render(filhos, pilha + [ctx], saida)
            elif not _vazio(v):
                _render(filhos, pilha + [v] if isinstance(v, dict) else pilha, saida)


def renderizar(texto: str, dados: dict, pasta: Path) -> str:
    saida: list = []
    _render(_arvore(texto, pasta), [dados], saida)
    return "".join(saida)


def paragrafos(txt: str) -> str:
    """Texto com linhas em branco → <p> escapados; quebra simples vira <br>."""
    blocos = [b.strip() for b in re.split(r"\n\s*\n", str(txt)) if b.strip()]
    return "".join("<p>%s</p>" % html.escape(b).replace("\n", "<br>") for b in blocos)
