#!/usr/bin/env python3
"""Paleta de marca em OKLCH a partir de 1 ou 2 cores base: harmonias, escalas clara e escura, 60-30-10 e contraste.

Harmonias (mesma luminosidade e croma da base, croma reduzido até caber no sRGB):
  complementar +180° | analoga ±30° | triade +120°/+240° | dividida +150°/+210°
Com 2 cores, diz qual harmonia elas formam. A 2ª cor vira o destaque; sem ela, o destaque é a complementar.
Escalas de 12 passos (marca e neutro tingido), clara e escura em separado, na lógica da skill design.
Contraste WCAG dos pares texto/fundo (texto ≥ 4.5:1; elemento e gráfico ≥ 3:1), com a cor da mesma matiz que passa.

Exemplos:
  python3 paleta.py "#6b3e26"
  python3 paleta.py "#6b3e26" "#d9a441" --html paleta.html --json paleta.json --nome "Direção A"
  python3 paleta.py "oklch(0.45 0.09 50)" --tokens design/tokens.json --marca "Nome" --fonte-titulo "Fraunces:600,700,800:serif"
--tokens grava um rascunho de tokens.json (modelo da skill design) com as cores daqui: confira com tokens.py.
Sai com 1 se algum par reprovar. Só biblioteca padrão (Python 3.9+); usa as funções de cor de <skills>/design/scripts/tokens.py.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parent.parent.parent / "design"
if not (DESIGN / "scripts" / "tokens.py").is_file():
    sys.exit("Skill irmã ausente: %s. O pacote Atlas completo precisa estar instalado." % DESIGN)
sys.path.insert(0, str(DESIGN / "scripts"))
import tokens as T  # noqa: E402

HARMONIAS = {"complementar": (180,), "analoga": (-30, 30), "triade": (120, 240), "dividida": (150, 210)}
# Luminosidade por passo (None = passo da própria cor) e fração do croma da base, claro e escuro.
L_CLARO = [0.99, 0.98, 0.96, 0.94, 0.92, 0.89, 0.85, 0.78, None, None, 0.50, 0.24]
L_ESCURO = [0.16, 0.19, 0.23, 0.26, 0.29, 0.33, 0.38, 0.46, None, None, 0.80, 0.95]
C_FRAC = [0.04, 0.08, 0.15, 0.22, 0.30, 0.38, 0.50, 0.70, 1.0, 1.0, 0.85, 0.45]
C_NEUTRO = 0.012
BRANCO = "#ffffff"


def hexa(L: float, C: float, H: float) -> str:
    L = min(1.0, max(0.0, L))
    return T.para_hex(T.oklch_rgb(L, no_gamut(L, C, H), H) + (1.0,))


def no_gamut(L: float, C: float, H: float) -> float:
    """Maior croma ≤ C que cabe no sRGB (ida e volta OKLCH→RGB→OKLCH sem corte)."""
    def cabe(c):
        l2, c2, _ = T.rgb_oklch(T.oklch_rgb(L, c, H) + (1.0,))
        return abs(l2 - L) < 0.004 and abs(c2 - c) < 0.004
    if cabe(C):
        return C
    lo, hi = 0.0, C
    for _ in range(30):
        meio = (lo + hi) / 2
        lo, hi = (meio, hi) if cabe(meio) else (lo, meio)
    return lo


def lch(cor: str):
    return T.rgb_oklch(T.ler_cor(cor, "cor base"))


def harmonias(base: str) -> dict:
    L, C, H = lch(base)
    return {n: [hexa(L, C, (H + d) % 360) for d in ds] for n, ds in HARMONIAS.items()}


def relacao(a: str, b: str) -> str:
    """Nome da harmonia que duas cores formam, pela diferença de matiz."""
    (_, ca, ha), (_, cb, hb) = lch(a), lch(b)
    if min(ca, cb) < 0.03:
        return "uma das cores é quase neutra: combina com qualquer matiz"
    d = abs((hb - ha + 180) % 360 - 180)
    alvo = [("monocromática", 0), ("análoga", 30), ("tríade", 120), ("complementar dividida", 150), ("complementar", 180)]
    nome, ref = min(alvo, key=lambda x: abs(d - x[1]))
    return "%s (%.0f° de diferença)%s" % (nome, d, "" if abs(d - ref) <= 15 else "; fora de harmonia clássica")


def escala(base: str, escuro: bool = False, neutro: bool = False) -> list:
    L, C, H = lch(base)
    Ls = L_ESCURO if escuro else L_CLARO
    if escuro:
        L9, C9 = min(0.80, max(0.70, L)), C * 0.85
    else:
        L9, C9 = L, C
    out = []
    for i, (l, f) in enumerate(zip(Ls, C_FRAC)):
        if l is None:
            l = L9 if i == 8 else L9 + (0.05 if escuro else -0.05)
        elif i == 10 and not neutro:  # texto da marca: sempre mais contrastado que a cor sólida
            l = max(l, L9 + 0.10) if escuro else min(l, L9 - 0.10)
        out.append(hexa(l, C_NEUTRO if neutro else C9 * f, H))
    return out


def razao(a: str, b: str) -> float:
    return T.razao(T.ler_cor(a), T.ler_cor(b))


def melhor_texto(fundo: str, escuro: str) -> str:
    return max((BRANCO, escuro), key=lambda t: razao(t, fundo))


def montar(bases: list, nome: str) -> dict:
    marca = T.para_hex(T.ler_cor(bases[0], "cor base"))
    harm = harmonias(marca)
    destaque = T.para_hex(T.ler_cor(bases[1], "2ª cor")) if len(bases) > 1 else harm["complementar"][0]
    m_cl, m_es = escala(marca), escala(marca, escuro=True)
    n_cl, n_es = escala(marca, neutro=True), escala(marca, escuro=True, neutro=True)
    d_es = escala(destaque, escuro=True)
    texto = n_cl[11]
    botao = marca
    if max(razao(BRANCO, marca), razao(texto, marca)) < 4.5:  # tom médio: escurece para texto branco
        botao = T.para_hex(T.ajustar(T.ler_cor(marca), T.ler_cor(BRANCO), 4.5) or T.ler_cor(m_cl[10]))
    p = {"claro": {"fundo": n_cl[0], "texto": texto, "apoio": n_cl[10], "marca": marca, "botao": botao,
                   "sobre-botao": melhor_texto(botao, texto), "destaque": destaque,
                   "sobre-destaque": melhor_texto(destaque, texto)},
         "escuro": {"fundo": n_es[0], "texto": n_es[11], "apoio": n_es[10], "marca": m_es[8],
                    "sobre-marca": melhor_texto(m_es[8], n_es[0]), "destaque": d_es[8]}}
    pares = [("claro", "texto", "fundo", 4.5, "texto"), ("claro", "apoio", "fundo", 4.5, "texto de apoio"),
             ("claro", "sobre-botao", "botao", 4.5, "texto no botão"), ("claro", "marca", "fundo", 3.0, "ícone/borda/gráfico"),
             ("claro", "destaque", "fundo", 3.0, "destaque como gráfico/texto grande"),
             ("claro", "sobre-destaque", "destaque", 4.5, "texto sobre o destaque"),
             ("escuro", "texto", "fundo", 4.5, "texto"), ("escuro", "apoio", "fundo", 4.5, "texto de apoio"),
             ("escuro", "sobre-marca", "marca", 4.5, "texto no botão"), ("escuro", "marca", "fundo", 3.0, "ícone/gráfico"),
             ("escuro", "destaque", "fundo", 3.0, "destaque")]
    contraste = []
    for modo, a, b, m, uso in pares:
        r = razao(p[modo][a], p[modo][b])
        sug = None
        if r < m:
            s = T.ajustar(T.ler_cor(p[modo][a]), T.ler_cor(p[modo][b]), m)
            sug = T.para_hex(s) if s else None
        contraste.append({"modo": modo, "cor": a, "fundo": b, "razao": round(r, 2), "minimo": m, "uso": uso,
                          "ok": r >= m - 1e-9, "sugestao": sug})
    return {"nome": nome, "bases": [marca] + ([destaque] if len(bases) > 1 else []),
            "oklch": {c: [round(x, 3) for x in lch(c)] for c in (marca, destaque)},
            "relacao": relacao(marca, destaque) if len(bases) > 1 else None, "harmonias": harm,
            "escalas": {"marca-claro": m_cl, "marca-escuro": m_es, "neutro-claro": n_cl, "neutro-escuro": n_es},
            "papeis": p, "proporcao_60_30_10": {"60": p["claro"]["fundo"], "30": marca, "10": destaque},
            "contraste": contraste}


def relatorio(d: dict) -> str:
    o = d["oklch"]
    ls = ["# Paleta: %s" % d["nome"], ""]
    for c in d["bases"]:
        ls.append("- base %s = oklch(%.3f %.3f %.1f)" % ((c,) + tuple(o[c])))
    if d["relacao"]:
        ls.append("- as duas cores formam: %s" % d["relacao"])
    ls += ["", "## Harmonias (da 1ª cor)", ""] + ["- %s: %s" % (n, ", ".join(v)) for n, v in d["harmonias"].items()]
    ls += ["", "## Escalas (passos 1–12)", ""] + ["- %s: %s" % (n, " ".join(v)) for n, v in d["escalas"].items()]
    p = d["proporcao_60_30_10"]
    ls += ["", "## 60-30-10", "", "- 60%% fundo/neutro %s · 30%% marca %s · 10%% destaque %s (só CTA, preço, palavra-chave)"
           % (p["60"], p["30"], p["10"])]
    if d["papeis"]["claro"]["botao"] != d["papeis"]["claro"]["marca"]:
        ls.append("- a marca não segura texto: botão com texto branco usa %s (mesma matiz)" % d["papeis"]["claro"]["botao"])
    ls += ["", "## Contraste", "", "| modo | par | razão | mín. | uso | resultado |", "|---|---|---|---|---|---|"]
    for c in d["contraste"]:
        pc = d["papeis"][c["modo"]]
        ls.append("| %s | %s %s sobre %s %s | %.2f | %g | %s | %s |" % (
            c["modo"], c["cor"], pc[c["cor"]], c["fundo"], pc[c["fundo"]], c["razao"], c["minimo"], c["uso"],
            "ok" if c["ok"] else "**FALHA**" + (" → use %s" % c["sugestao"] if c["sugestao"] else "")))
    return "\n".join(ls) + "\n"


def pagina(d: dict) -> str:
    """Folha visual da paleta para mostrar ao usuário (moodboard de cor)."""
    def amostras(cores, alto=56):
        return "".join('<div style="flex:1;min-width:0"><div style="height:%dpx;background:%s"></div><small>%s</small></div>'
                       % (alto, c, c) for c in cores)
    pc, pe = d["papeis"]["claro"], d["papeis"]["escuro"]
    faixa = "".join('<div style="flex:%s;background:%s;color:%s;padding:10px;font-weight:600;border:1px solid #0001">'
                    '%s%%<br>%s</div>' % (k[0], c, melhor_texto(c, "#1a1a1a"), k, c)
                    for k, c in d["proporcao_60_30_10"].items())
    blocos = ['<h1>%s</h1>' % html.escape(d["nome"]),
              '<h2>60-30-10</h2><div style="display:flex;height:90px">%s</div>' % faixa]
    for n, v in d["escalas"].items():
        blocos.append('<h2>%s</h2><div class="l">%s</div>' % (n, amostras(v)))
    for n, v in d["harmonias"].items():
        blocos.append('<h2>%s</h2><div class="l">%s</div>' % (n, amostras([d["bases"][0]] + v, 40)))
    for modo, pp in (("claro", pc), ("escuro", pe)):
        btn = pp.get("botao", pp["marca"])
        blocos.append('<div style="background:%s;color:%s;padding:24px;margin-top:16px"><b style="font-size:28px">Título '
                      'de exemplo</b><p style="color:%s">Texto de apoio com o tom da marca.</p><span style="background:%s;'
                      'color:%s;padding:10px 18px;display:inline-block">Ação principal</span> <span style="color:%s;'
                      'font-weight:700;font-size:20px">destaque</span></div>' % (pp["fundo"], pp["texto"], pp["apoio"], btn,
                                                                 pp.get("sobre-botao", pp.get("sobre-marca")), pp["destaque"]))
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Paleta</title><style>body{font:14px/1.4 '
            'system-ui,sans-serif;margin:24px;max-width:900px;background:#fff;color:#222}.l{display:flex;gap:4px}'
            'small{font-size:11px}h2{font-size:13px;margin:16px 0 6px}</style></head><body>%s</body></html>\n'
            % "".join(blocos))


def passa(cor: str, fundo: str, minimo: float) -> str:
    """A própria cor se já passa; senão a da mesma matiz mais próxima que passa."""
    if razao(cor, fundo) >= minimo:
        return cor
    s = T.ajustar(T.ler_cor(cor), T.ler_cor(fundo), minimo)
    return T.para_hex(s) if s else cor


def rascunho_tokens(d: dict, marca: str, titulo: str, corpo: str) -> dict:
    """tokens.json da skill design preenchido com esta paleta (o resto fica como no modelo)."""
    t = json.loads((DESIGN / "assets" / "tokens.modelo.json").read_text(encoding="utf-8"))
    e = d["escalas"]
    mc, me, nc, ne = e["marca-claro"], e["marca-escuro"], e["neutro-claro"], e["neutro-escuro"]
    pc, pe = d["papeis"]["claro"], d["papeis"]["escuro"]
    t["$extensions"]["estudio.design"].update({"nome": marca or d["nome"], "versao": "v1"})
    t["marca"]["nome"]["$value"] = marca
    t["marca"]["primaria"]["$value"] = pc["marca"]
    t["marca"]["destaque"]["$value"] = pc["destaque"]
    claro = {"background": nc[0], "foreground": nc[11], "card": "#ffffff", "primary": pc["botao"],
             "primary-foreground": pc["sobre-botao"], "secondary": mc[2], "secondary-foreground": mc[11],
             "muted": nc[2], "muted-foreground": nc[10], "accent": mc[3], "accent-foreground": mc[11],
             "border": nc[5], "input": nc[7], "chart-2": pc["destaque"]}
    escuro = {"background": ne[0], "foreground": ne[11], "card": ne[1], "primary": me[8],
              "primary-foreground": pe["sobre-marca"], "secondary": me[2], "secondary-foreground": ne[11],
              "muted": ne[1], "muted-foreground": ne[10], "accent": me[3], "accent-foreground": ne[11],
              "border": ne[5], "input": ne[7], "ring": me[8], "chart-1": me[8], "chart-2": pe["destaque"]}
    claro["input"], escuro["input"] = passa(nc[7], nc[0], 3.0), passa(ne[7], ne[0], 3.0)
    claro["chart-2"], escuro["chart-2"] = passa(pc["destaque"], "#ffffff", 3.0), passa(pe["destaque"], ne[1], 3.0)
    v = t["$extensions"]["estudio.video"]  # vídeo no modo escuro do modelo: cores do modo escuro daqui
    v.update({"marca": pe["marca"], "textoSobreMarca": pe["sobre-marca"], "destaque": pe["destaque"]})
    for modo, cores in (("claro", claro), ("escuro", escuro)):
        for k, v in cores.items():
            t["cor"][modo][k] = {"$value": v}
    for papel, arg in (("titulo", titulo), ("corpo", corpo)):
        if arg:
            fam, pesos, generica = (arg.split(":") + ["", ""])[:3]
            generica = generica.strip() or "sans-serif"
            t["fonte"][papel] = {"$value": [fam.strip(), generica],
                                 "$extensions": {"estudio.pesos": [int(x) for x in (pesos or "400,700").split(",")]}}
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cores", nargs="+", help="1 ou 2 cores base (hex, oklch() ou rgb()); a 2ª vira o destaque")
    ap.add_argument("--nome", default="paleta", help="nome da direção (aparece no relatório e na folha)")
    ap.add_argument("--json", help="grava tudo em JSON")
    ap.add_argument("--html", help="grava a folha visual (abra no navegador ou tire screenshot)")
    ap.add_argument("--tokens", help="grava um rascunho de tokens.json para a skill design")
    ap.add_argument("--marca", default="", help="nome da marca no rascunho de tokens")
    ap.add_argument("--fonte-titulo", help='Família:pesos[:genérica], ex.: "Fraunces:600,700,800:serif"')
    ap.add_argument("--fonte-corpo", help='Família:pesos[:genérica], ex.: "Work Sans:400,600" (genérica padrão sans-serif)')
    a = ap.parse_args(argv)
    if len(a.cores) > 2:
        ap.error("no máximo 2 cores base")
    try:
        d = montar(a.cores, a.nome)
    except T.Erro as e:
        print("ERRO " + str(e), file=sys.stderr)
        return 2
    print(relatorio(d), end="")
    for arq, txt in ((a.json, lambda: json.dumps(d, ensure_ascii=False, indent=2)), (a.html, lambda: pagina(d)),
                     (a.tokens, lambda: json.dumps(rascunho_tokens(d, a.marca, a.fonte_titulo, a.fonte_corpo),
                                                   ensure_ascii=False, indent=2))):
        if arq:
            Path(arq).parent.mkdir(parents=True, exist_ok=True)
            Path(arq).write_text(txt() + "\n" if not arq.endswith(".html") else txt(), encoding="utf-8")
            print("Gravei %s" % arq)
    falhas = [c for c in d["contraste"] if not c["ok"]]
    print("Contraste: %d par(es), %d falha(s)." % (len(d["contraste"]), len(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
