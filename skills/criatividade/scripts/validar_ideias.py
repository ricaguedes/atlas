#!/usr/bin/env python3
"""Confere o contrato do ideias.json da skill criatividade. Saída 0 = ok; 1 = lista de erros.

Exemplo:
  python3 validar_ideias.py ideias/2027-04-20_dia-das-maes/ideias.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

BRIEF = ["objetivo", "publico", "get_to_by", "hoje_x_queremos", "insight", "proposta",
         "razao_para_crer", "tom", "obrigatorios_proibidos", "canais_verba_prazo", "como_medir"]
NIVEIS = {"seguro", "intermediario", "ousado"}
CAMPOS_CONCEITO = ["nivel", "nome", "frase", "insight", "post", "reels_gancho", "offline",
                   "por_que_marca", "custo", "risco"]
CRITERIOS = ["relevante", "original", "de_marca", "memoravel", "executavel"]
FILTROS = ["etica_conar", "orcamento_prazo", "executavel", "sem_terceiros"]
LIMITES = {  # modo: (fatos, insights, ideias, temas)
    "completo": ((15, 25), (3, 5), (30, 50), (5, 8)),
    "rapido": ((8, 25), (1, 5), (15, 50), (0, 8)),
}


def entre(erros, nome, n, faixa):
    if not faixa[0] <= n <= faixa[1]:
        erros.append(f"{nome}: {n} (esperado {faixa[0]}–{faixa[1]})")


def preenchido(v):
    return isinstance(v, str) and v.strip() != ""


def validar(d):
    e = []
    modo = d.get("modo")
    if modo not in LIMITES:
        return [f"modo: '{modo}' (esperado completo ou rapido)"]
    lim_fatos, lim_ins, lim_ideias, lim_temas = LIMITES[modo]
    if d.get("versao") != 1:
        e.append("versao: esperado 1")
    for campo in ("cliente", "tema"):
        if not preenchido(d.get(campo)):
            e.append(f"{campo}: vazio")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d.get("data", ""))):
        e.append("data: esperado AAAA-MM-DD")

    brief = d.get("brief") or {}
    for campo in BRIEF:
        if not preenchido(brief.get(campo)):
            e.append(f"brief.{campo}: vazio")
    if modo == "completo":
        entre(e, "brief.perguntas", len(brief.get("perguntas") or []), (3, 5))

    fatos = d.get("fatos") or []
    entre(e, "fatos", len(fatos), lim_fatos)
    insights = d.get("insights") or []
    entre(e, "insights", len(insights), lim_ins)
    if insights and not any(i.get("escolhido") for i in insights):
        e.append("insights: nenhum escolhido")
    if not d.get("cliches"):
        e.append("cliches: vazio (o 1º lote vira a lista de proibidos)")

    ideias = d.get("ideias") or []
    entre(e, "ideias", len(ideias), lim_ideias)
    ids = [i.get("id") for i in ideias]
    if len(set(ids)) != len(ids):
        e.append("ideias: id repetido")
    lotes = {i.get("lote") for i in ideias}
    if len(lotes) < (5 if modo == "completo" else 3):
        e.append(f"ideias: {len(lotes)} lotes (mínimo {5 if modo == 'completo' else 3})")
    for i in ideias:
        ref = i.get("id", "?")
        if not preenchido(i.get("texto")) or not preenchido(i.get("tecnica")):
            e.append(f"ideia {ref}: texto ou tecnica vazio")
        if not (isinstance(i.get("fato"), int) and 0 <= i["fato"] < len(fatos)):
            e.append(f"ideia {ref}: fato inválido (índice em fatos)")
        p = i.get("prob")
        if not (isinstance(p, (int, float)) and 0 <= p <= 1):
            e.append(f"ideia {ref}: prob fora de 0–1")

    temas = d.get("temas") or []
    entre(e, "temas", len(temas), lim_temas)
    for t in temas:
        for k in ("mais_forte", "mais_estranha"):
            if t.get(k) and t[k] not in ids:
                e.append(f"tema {t.get('nome')}: {k} não é id de ideia")

    conceitos = d.get("conceitos") or []
    nomes = [c.get("nome") for c in conceitos]
    if len(conceitos) != 3 or {c.get("nivel") for c in conceitos} != NIVEIS:
        e.append("conceitos: exatamente 3, um seguro, um intermediario e um ousado")
    for c in conceitos:
        for campo in CAMPOS_CONCEITO:
            if not preenchido(c.get(campo)):
                e.append(f"conceito {c.get('nome')}: {campo} vazio")
        if len(str(c.get("frase", "")).split()) > 12:
            e.append(f"conceito {c.get('nome')}: frase com mais de 12 palavras")
        for ref in c.get("ideias") or []:
            if ref not in ids:
                e.append(f"conceito {c.get('nome')}: ideia {ref} não existe")

    e += validar_avaliacao(d.get("avaliacao") or {}, nomes)
    esc = d.get("escolhido")
    if esc is not None and esc not in nomes:
        e.append("escolhido: null ou nome de um conceito")
    pecas = d.get("pecas") or []
    if esc is not None:
        entre(e, "pecas", len(pecas), (5, 12))
    for p in pecas:
        if not all(preenchido(p.get(k)) for k in ("tipo", "objetivo", "chamada", "skill")):
            e.append(f"peca {p.get('tipo')}: tipo, objetivo, chamada e skill obrigatórios")
    return e


def validar_avaliacao(av, nomes):
    e = []
    if not av:
        return ["avaliacao: vazia"]
    pesos = av.get("pesos") or {}
    if set(pesos) != set(CRITERIOS) or abs(sum(pesos.values()) - 1) > 0.01:
        e.append(f"avaliacao.pesos: critérios {CRITERIOS} somando 1")
    filtros, notas = av.get("filtros") or {}, av.get("notas") or {}
    for n in nomes:
        f = filtros.get(n)
        if not f or set(f) != set(FILTROS):
            e.append(f"avaliacao.filtros[{n}]: precisa de {FILTROS}")
        nt = notas.get(n)
        if f and all(f.get(k) for k in FILTROS):
            if not nt or set(nt) != set(CRITERIOS) or not all(isinstance(v, int) and 1 <= v <= 5 for v in nt.values()):
                e.append(f"avaliacao.notas[{n}]: notas inteiras 1–5 em {CRITERIOS}")
        if not preenchido((av.get("testes") or {}).get(n)):
            e.append(f"avaliacao.testes[{n}]: vazio")
    rec = av.get("recomendado")
    if rec not in nomes:
        e.append("avaliacao.recomendado: nome de um conceito")
    else:
        if not all((filtros.get(rec) or {}).get(k) for k in FILTROS):
            e.append("avaliacao.recomendado: não passou nos filtros eliminatórios")
        if (notas.get(rec) or {}).get("original", 0) < 3:
            e.append("avaliacao.recomendado: original < 3")
    if not preenchido(av.get("avaliador")):
        e.append("avaliacao.avaliador: diga quem avaliou (outro agente ou contexto limpo)")
    return e


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo", type=Path)
    a = ap.parse_args(argv)
    try:
        dados = json.loads(a.arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        print(f"erro: {ex}", file=sys.stderr)
        return 1
    erros = validar(dados)
    for x in erros:
        print("ERRO " + x)
    print("ok" if not erros else f"# {len(erros)} erro(s)")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
