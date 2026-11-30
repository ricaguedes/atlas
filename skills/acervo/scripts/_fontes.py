"""_fontes.py: base das fontes, filtros centrais e busca em várias fontes (round-robin)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from _licenca import normalizar, permitido
from _util import ErroAcervo, ESTADO, Simulado, aviso, orientacao_de

TIPOS = ("imagem", "video", "musica", "sfx", "icones", "fontes", "3d", "texturas", "hdri", "luts", "lottie")
PASTA_TIPO = {"hdri": "texturas"}  # hdri mora junto das texturas em acervo/
CHAVES_ORIENT = {"vertical": "vertical", "horizontal": "horizontal", "quadrado": "quadrado"}


@dataclass
class Filtros:
    n: int = 12
    orientacao: str = ""
    min_duracao: float = 0
    max_duracao: float = 0
    licenca: str = "comercial"
    resolucao: str = ""
    qualidade: str = "hd"
    largura: int = 2560
    pesos: str = ""
    italico: bool = False
    prefixos: str = ""
    cor: str = ""


def item(fonte, id_, tipo, titulo="", autor="", licenca_bruta="", versao="", url="", previa="", largura=0, altura=0,
         duracao=0.0, dl=None, extra=None) -> dict:
    return {"fonte": fonte, "id": str(id_), "tipo": tipo, "titulo": (titulo or "").strip()[:120], "autor": (autor or "").strip()[:80],
            "licenca": normalizar(licenca_bruta, versao), "url": url, "previa": previa, "largura": int(largura or 0),
            "altura": int(altura or 0), "duracao": float(duracao or 0), "dl": dl or {}, "extra": extra or {}}


class Fonte:
    nome = ""
    tipos: tuple = ()
    chave: Optional[str] = None  # variável de ambiente
    chave_url = ""
    chave_ajuda = ""
    limites = ""

    def tem_chave(self) -> bool:
        return not self.chave or bool(os.environ.get(self.chave)) or ESTADO["simular"]

    def segredo(self) -> str:
        return os.environ.get(self.chave or "") or "<SUA_CHAVE>"

    def como_criar_chave(self) -> str:
        return ("%s: sem chave. Crie em %s e defina %s (mac/linux: export %s=...; Windows: setx %s ...)"
                % (self.nome, self.chave_url, self.chave, self.chave, self.chave))

    def buscar(self, tipo: str, termos: str, f: Filtros) -> list:
        raise NotImplementedError

    def obter(self, tipo: str, id_: str, f: Filtros) -> dict:
        raise NotImplementedError


REGISTRO: dict = {}


def registrar(cls):
    REGISTRO[cls.nome] = cls()
    return cls


def carregar():
    import _fontes_abertas, _fontes_assets, _fontes_design  # noqa: F401
    import _fontes_chave  # noqa: F401
    return REGISTRO


def passa_filtros(it: dict, tipo: str, f: Filtros):
    """(ok, motivo). Licença sempre; orientação e duração só quando a fonte informou o dado."""
    ok, motivo = permitido(it["licenca"], f.licenca)
    if not ok:
        return False, motivo
    if f.orientacao and it["largura"] and it["altura"]:
        if orientacao_de(it["largura"], it["altura"]) != f.orientacao and tipo in ("imagem", "video"):
            return False, "orientação"
    d = it["duracao"]
    if d and tipo == "sfx" and not f.max_duracao and d > 20:
        return False, "duração"  # sfx: curto por padrão
    if d and tipo == "musica" and not f.min_duracao and d < 30:
        return False, "duração"  # trilha: ao menos 30 s por padrão
    if d and f.min_duracao and d < f.min_duracao:
        return False, "duração"
    if d and f.max_duracao and d > f.max_duracao:
        return False, "duração"
    return True, ""


def buscar_todas(tipo: str, termos: str, f: Filtros, nomes: Optional[list] = None):
    """Devolve (resultados, relatorio). relatorio: puladas (sem chave), bloqueados por licença, erros."""
    reg = carregar()
    rel = {"puladas": [], "bloqueados": 0, "filtrados": 0, "erros": [], "usadas": []}
    if nomes:
        for n in nomes:
            if n not in reg:
                raise ErroAcervo("fonte desconhecida: %s (use `fontes`)" % n)
            if tipo not in reg[n].tipos:
                raise ErroAcervo("%s não tem %s (tem: %s)" % (n, tipo, ", ".join(reg[n].tipos)))
            if not reg[n].tem_chave():
                raise ErroAcervo(reg[n].como_criar_chave())
        cand = [reg[n] for n in nomes]
    else:
        cand = [x for x in reg.values() if tipo in x.tipos]
        if not cand:
            raise ErroAcervo("sem fonte automática para %s (LUTs e pacotes manuais: baixe e use `registrar`)" % tipo)
    listas = []
    for fonte in cand:
        if not fonte.tem_chave():
            rel["puladas"].append("%s (%s -> %s)" % (fonte.nome, fonte.chave_url.split(" ")[0], fonte.chave))
            continue
        try:
            brutos = fonte.buscar(tipo, termos, f) or []
        except Simulado:
            rel["usadas"].append(fonte.nome + " (simulado)")
            continue
        except ErroAcervo as e:
            rel["erros"].append("%s: %s" % (fonte.nome, e))
            continue
        bons = []
        for it in brutos:
            ok, motivo = passa_filtros(it, tipo, f)
            if ok:
                bons.append(it)
            elif motivo in ("orientação", "duração"):
                rel["filtrados"] += 1
            else:
                rel["bloqueados"] += 1
        rel["usadas"].append("%s (%d)" % (fonte.nome, len(bons)))
        listas.append(bons)
    saida = []
    i = 0
    while len(saida) < f.n and any(i < len(l) for l in listas):
        for l in listas:
            if i < len(l) and len(saida) < f.n:
                saida.append(l[i])
        i += 1
    return saida, rel
