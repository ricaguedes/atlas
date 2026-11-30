#!/usr/bin/env python3
"""Cálculo e formatação pt-BR dos documentos comerciais (só biblioteca padrão, Python 3.9+).

Tudo em Decimal com arredondamento comercial (meio para cima, 2 casas): nunca float.
Uso solto:  python3 calculo.py entrada.json   (imprime a tabela de totais para conferir à mão)
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

NBSP = " "
CENT = Decimal("0.01")
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]


class Erro(Exception):
    pass


def dec(v, onde: str = "valor") -> Decimal:
    """número, '1234.5' ou '1.234,56' (pt-BR) → Decimal."""
    if isinstance(v, bool):
        raise Erro("%s inválido: %r" % (onde, v))
    if isinstance(v, (int, float)):
        return Decimal(str(v))
    s = str(v).strip().replace("R$", "").replace(NBSP, "").replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation:
        raise Erro("%s inválido: %r" % (onde, v))


def q2(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _milhar(n: int) -> str:
    return "{:,}".format(n).replace(",", ".")


def brl(x) -> str:
    """R$ 1.234,56 (mesmo texto de Intl.NumberFormat('pt-BR', {style:'currency', currency:'BRL'}))."""
    x = q2(dec(x))
    sinal = "-" if x < 0 else ""
    inteiro, cent = divmod(abs(int(x * 100)), 100)
    return "%sR$%s%s,%02d" % (sinal, NBSP, _milhar(inteiro), cent)


def numero_br(x, casas_max: int = 3) -> str:
    """Quantidade: 2 → '2'; 1.5 → '1,5'."""
    x = dec(x)
    t = ("{:." + str(casas_max) + "f}").format(x).rstrip("0").rstrip(".")
    ent, _, fra = t.partition(".")
    ent = _milhar(int(ent))
    return ent + ("," + fra if fra else "")


def pct_br(x) -> str:
    return numero_br(x, 2) + "%"


# ---------- datas ----------

def ler_data(v) -> date:
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        raise Erro("data inválida (use AAAA-MM-DD): %r" % v)


def data_br(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def data_extenso(d: date) -> str:
    return "%d de %s de %d" % (d.day, MESES[d.month - 1], d.year)


def mais_dias(d: date, dias: int) -> date:
    return d + timedelta(days=int(dias))


# ---------- valor por extenso ----------

_U = ["zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze",
      "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
_D = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]
_C = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos",
      "oitocentos", "novecentos"]


def _ate999(n: int) -> str:
    if n == 100:
        return "cem"
    p = []
    c, r = divmod(n, 100)
    if c:
        p.append(_C[c])
    if r:
        if r < 20:
            p.append(_U[r])
        else:
            d, u = divmod(r, 10)
            p.append(_D[d] + (" e " + _U[u] if u else ""))
    return " e ".join(p)


def _inteiro_extenso(n: int) -> str:
    if n == 0:
        return "zero"
    nomes = [("", ""), ("mil", "mil"), ("milhão", "milhões"), ("bilhão", "bilhões")]
    grupos = []
    for sing, plur in nomes:
        n, g = divmod(n, 1000)
        grupos.append((g, sing, plur))
    if n:
        raise Erro("valor grande demais para extenso")
    blocos = []  # (valor do grupo, texto), do maior para o menor
    for i in range(len(grupos) - 1, -1, -1):
        g, sing, plur = grupos[i]
        if not g:
            continue
        if i == 0:
            txt = _ate999(g)
        elif i == 1:
            txt = "mil" if g == 1 else _ate999(g) + " mil"
        else:
            txt = _ate999(g) + " " + (sing if g == 1 else plur)
        blocos.append((g, txt))
    out = blocos[0][1]
    for k in range(1, len(blocos)):
        g, txt = blocos[k]
        liga = " e " if k == len(blocos) - 1 and (g < 100 or g % 100 == 0) else " "
        out += liga + txt
    return out


def extenso_brl(x) -> str:
    """1500.50 → 'mil e quinhentos reais e cinquenta centavos'."""
    x = q2(dec(x))
    if x < 0:
        raise Erro("extenso de valor negativo")
    reais, cent = divmod(int(x * 100), 100)
    r = ""
    if reais:
        sufixo = "real" if reais == 1 else ("reais" if reais % 1_000_000 else "de reais")
        r = _inteiro_extenso(reais) + " " + sufixo
    if cent:
        c = _inteiro_extenso(cent) + (" centavo" if cent == 1 else " centavos")
        r = (r + " e " + c) if r else c
    return r or "zero reais"


# ---------- totais ----------

def _pct(v, onde: str) -> Decimal:
    p = dec(v, onde)
    if p < 0 or p > 100:
        raise Erro("%s fora de 0–100: %s" % (onde, v))
    return p


def normalizar_itens(d: dict) -> list:
    """Aceita 'itens' ou o atalho 'valor' (1 item = objeto)."""
    itens = d.get("itens")
    if not itens and d.get("valor") is not None:
        itens = [{"descricao": d.get("objeto") or d.get("referente") or "Total", "qtd": 1, "preco": d["valor"]}]
    if not itens:
        raise Erro("faltam 'itens' (ou 'valor') para calcular")
    return itens


def calcular(d: dict) -> dict:
    """Entrada: itens, desconto, impostos, pagamento. Saída: Decimals em 'v' e textos em pt-BR em 'fmt'."""
    linhas, subtotal = [], Decimal(0)
    for i, it in enumerate(normalizar_itens(d), 1):
        qtd, preco = dec(it.get("qtd", 1), "qtd do item %d" % i), dec(it.get("preco"), "preço do item %d" % i)
        if qtd <= 0 or preco < 0:
            raise Erro("item %d: qtd deve ser > 0 e preço >= 0" % i)
        dp = _pct(it.get("desconto_pct", 0), "desconto do item %d" % i)
        total = q2(qtd * preco * (1 - dp / 100))
        subtotal += total
        linhas.append({"descricao": it.get("descricao", ""), "detalhe": it.get("detalhe", ""),
                       "unidade": it.get("unidade", ""), "qtd": qtd, "preco": q2(preco), "desconto_pct": dp,
                       "total": total})
    desc_cfg = d.get("desconto") or {}
    desc = Decimal(0)
    if desc_cfg.get("percentual") is not None:
        desc = q2(subtotal * _pct(desc_cfg["percentual"], "desconto") / 100)
    elif desc_cfg.get("valor") is not None:
        desc = q2(dec(desc_cfg["valor"], "desconto"))
        if desc < 0 or desc > subtotal:
            raise Erro("desconto (%s) maior que o subtotal (%s)" % (brl(desc), brl(subtotal)))
    base = subtotal - desc
    impostos, somados = [], Decimal(0)
    for imp in d.get("impostos") or []:
        modo = imp.get("modo", "incluso")
        if modo not in ("incluso", "somar"):
            raise Erro("imposto '%s': modo deve ser 'incluso' ou 'somar'" % imp.get("nome"))
        p = _pct(imp.get("percentual"), "percentual de " + str(imp.get("nome")))
        v = q2(base * p / 100)
        if modo == "somar":
            somados += v
        impostos.append({"nome": imp.get("nome", "Imposto"), "percentual": p, "valor": v, "modo": modo})
    total = base + somados
    pg = d.get("pagamento") or {}
    parcelas = calcular_parcelas(total, int(pg.get("parcelas", 1)), _pct(pg.get("entrada_pct", 0), "entrada_pct"))
    av = pg.get("a_vista_desconto_pct")
    a_vista = q2(total * (1 - _pct(av, "a_vista_desconto_pct") / 100)) if av else None
    out = {"itens": linhas, "subtotal": subtotal, "desconto": desc, "base": base, "impostos": impostos,
           "total": total, "parcelas": parcelas, "a_vista": a_vista}
    out["desconto_pct"] = _pct(desc_cfg["percentual"], "desconto") if desc_cfg.get("percentual") is not None else None
    if desc_cfg.get("percentual") is not None:
        out["desconto_rotulo"] = "Desconto (%s)" % pct_br(desc_cfg["percentual"])
    else:
        out["desconto_rotulo"] = "Desconto"
    conferir(out)
    return out


def calcular_parcelas(total: Decimal, n: int, entrada_pct: Decimal) -> list:
    if n < 1 or n > 60:
        raise Erro("parcelas deve ficar entre 1 e 60")
    entrada = q2(total * entrada_pct / 100)
    resto = total - entrada
    lista = [("Entrada", entrada)] if entrada > 0 else []
    base = q2(resto / n)
    for k in range(1, n + 1):
        v = base if k < n else resto - base * (n - 1)  # a última absorve a diferença de centavos
        lista.append(("Parcela %d/%d" % (k, n) if n > 1 else "Pagamento único", v))
    return lista


def conferir(c: dict) -> None:
    """Prova interna: as somas fecham ao centavo. Falha alto em vez de gerar documento errado."""
    extra = sum(i["valor"] for i in c["impostos"] if i["modo"] == "somar")
    provas = [("soma dos itens", sum(l["total"] for l in c["itens"]) == c["subtotal"]),
              ("subtotal - desconto", c["subtotal"] - c["desconto"] == c["base"]),
              ("base + impostos somados", c["base"] + extra == c["total"]),
              ("soma das parcelas", sum(v for _, v in c["parcelas"]) == c["total"])]
    for nome, ok in provas:
        if not ok:
            raise Erro("conferência falhou: " + nome)


def formatar(c: dict) -> dict:
    """Mesma estrutura com textos prontos (R$ 1.234,56) para os modelos."""
    f = dict(c)
    f["itens"] = [dict(l, qtd_fmt=numero_br(l["qtd"]), preco_fmt=brl(l["preco"]), total_fmt=brl(l["total"]),
                       desconto_fmt=pct_br(l["desconto_pct"]) if l["desconto_pct"] else "") for l in c["itens"]]
    f["tem_desconto_item"] = any(l["desconto_pct"] for l in c["itens"])
    f["tem_desconto"] = c["desconto"] > 0
    f["subtotal_fmt"], f["desconto_fmt"], f["base_fmt"] = brl(c["subtotal"]), brl(c["desconto"]), brl(c["base"])
    f["total_fmt"], f["total_extenso"] = brl(c["total"]), extenso_brl(c["total"])
    f["impostos"] = [dict(i, percentual_fmt=pct_br(i["percentual"]), valor_fmt=brl(i["valor"]),
                          somar=i["modo"] == "somar", incluso=i["modo"] == "incluso") for i in c["impostos"]]
    f["tem_imposto_somado"] = any(i["somar"] for i in f["impostos"])
    f["parcelas"] = [{"rotulo": r, "valor": v, "valor_fmt": brl(v)} for r, v in c["parcelas"]]
    f["parcelado"] = len(c["parcelas"]) > 1
    f["a_vista_fmt"] = brl(c["a_vista"]) if c["a_vista"] is not None else ""
    return f


def imprimir(dados: dict) -> None:
    r = calcular(dados)
    for l in r["itens"]:
        print("%-40s %8s x %12s = %14s" % (l["descricao"][:40], numero_br(l["qtd"]), brl(l["preco"]), brl(l["total"])))
    print("subtotal %s | desconto %s | base %s | total %s" % (
        brl(r["subtotal"]), brl(r["desconto"]), brl(r["base"]), brl(r["total"])))
    for i in r["impostos"]:
        print("  %s %s = %s (%s)" % (i["nome"], pct_br(i["percentual"]), brl(i["valor"]), i["modo"]))
    for rot, v in r["parcelas"]:
        print("  %s: %s" % (rot, brl(v)))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 2)
    try:
        imprimir(json.load(open(sys.argv[1], encoding="utf-8")))
    except (Erro, OSError, ValueError) as e:
        sys.exit("erro: %s" % e)
