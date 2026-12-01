#!/usr/bin/env python3
"""Propõe cortes a partir da transcrição (e dos silêncios) e escreve a proposta (.json e .md).

Uso: propor_cortes.py <transcricao.json> [--silencios <silencios.json>] [--midia <arquivo>] [--saida <prefixo>] [opções]
A transcrição é a Caption[] de video-audio/scripts/whisper.mjs (cache em _organizacao/transcricoes/<nome>.json).
A duração vem do arquivo de brutos/ com o mesmo nome (ou de --midia, ou do silencios.json). Padrão do prefixo:
plano/cortes-proposta-<nome> no projeto. Nada sai do bruto: o EDL é montado depois por montar_edl.py.

Candidatos c01...: risco baixo (pausa longa, silêncio de ponta, vício isolado por silêncio, nota de edição, take escolhido
por nota) = o 1º corte aplica sozinho (montar_edl.py --auto); medio/alto (repetição, refação) ficam marcados.
`marcadores[]` (id k01..., tempo da fonte): dúvida de take, hesitação colada à fala, nota de confiança baixa, fala engolida
(som sem palavra: traz o comando que retranscreve só aquele trecho). `notas[]`: instruções faladas ("nota de edição ... fim da nota").
"""
import argparse
import os
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _cortes as C  # noqa: E402

VICIOS = "ahn,hum,hmm,uhm,eh,éé,ééé,ãh,hã,é"
TRANSCREVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "transcrever.py")


def uniao_ms(lista):
    total, fim = 0, -1
    for a, b in sorted(lista):
        total += max(0, b - max(a, fim))
        fim = max(fim, b)
    return total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcricao")
    ap.add_argument("--silencios", help="JSON de silencios.py (sem ele: sem pausas, sem fala engolida, vício isolado só por vão entre palavras)")
    ap.add_argument("--midia", help="vídeo/áudio da fonte (padrão: brutos/video|audio/<nome da transcrição>.*)")
    ap.add_argument("--saida", help="prefixo de saída (padrão: <projeto>/plano/cortes-proposta-<nome>)")
    ap.add_argument("--folga-ms", type=int, default=100, help="folga nas bordas, 30 a 200 (padrão 100)")
    ap.add_argument("--pausa-min-ms", type=int, default=400, help="pausa a partir da qual vale encurtar (padrão 400)")
    ap.add_argument("--pausa-fica-ms", type=int, default=150, help="quanto da pausa fica (padrão 150)")
    ap.add_argument("--vicios", default=VICIOS, help="vícios a tratar, separados por vírgula (padrão: %s)" % VICIOS)
    ap.add_argument("--vicio-e-min-ms", type=int, default=350, help="'é' sozinho só conta como vício se durar isto")
    ap.add_argument("--engolida-min-ms", type=int, default=C.ENGOLIDA_MIN_MS, help="som sem palavra a partir daqui vira alerta (padrão 800)")
    a = ap.parse_args()
    C.checar_folga(a.folga_ms)
    nome = os.path.splitext(os.path.basename(a.transcricao))[0]
    raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(a.transcricao))))
    caps = C.ler_captions(a.transcricao)
    pals = C.palavras(caps)
    sdoc = C.ler_json(a.silencios) if a.silencios else None
    midia = a.midia or C.achar_fonte(raiz, nome)
    dur = (C.duracao_midia_ms(midia) if midia else None) or (sdoc or {}).get("duracao_ms") or (caps[-1]["endMs"] if caps else 0)
    sils = C.silencios(sdoc) if sdoc else []
    vicios = set(v.strip().lower() for v in a.vicios.split(",") if v.strip())  # com acento: "é" não é o "e" de lista
    cands, marcas = [], []

    def novo(tipo, ini, fim, risco, motivo, trecho=""):
        par = C.ajustar_corte(ini, fim, pals, sils, dur, a.folga_ms)
        if not par:
            return None
        emenda = C.pior(C.classe_emenda(par[0], sils) if par[0] > 0 else "ok", C.classe_emenda(par[1], sils) if par[1] < dur else "ok")
        c = {"tipo": tipo, "inicio_ms": par[0], "fim_ms": par[1], "duracao_ms": par[1] - par[0],
             "emenda": emenda, "risco": risco, "motivo": motivo, "trecho": trecho}
        cands.append(c)
        return c

    def marca(ms, tipo, texto, cand=None, ate=None, **extra):
        marcas.append(dict({"ms": int(ms), "ate_ms": int(ate) if ate else None, "tipo": tipo, "texto": texto, "cand": cand}, **extra))

    # 1) notas de edição faladas: o trecho inteiro (expressões incluídas) sai; a instrução vai para notas[]
    notas = C.achar_notas(pals, sils)
    for n in notas:
        n["etapa"], n["interpretacao"], n["take"] = C.interpretar_nota(n["texto"])
        duvida = n["confianca"] == "baixa" or n["etapa"] == "outra"  # sem fechamento ou não entendida: não corta sozinho
        n["cand"] = novo("nota", n["ini"], n["fim"], "alto" if duvida else "baixo", "nota de edição falada (%s)" % n["etapa"], n["texto"])
        if duvida:
            marca(n["ini"], "nota", 'nota %s: "%s"' % ("sem fechamento (terminou na pausa)" if n["confianca"] == "baixa" else "não entendida", n["texto"]),
                  n["cand"], n["fim"])
    dentro = lambda w: any(n["ini"] <= (w["ini"] + w["fim"]) // 2 <= n["fim"] for n in notas)  # noqa: E731
    pl = [w for w in pals if not dentro(w)]  # palavras fora das notas: o resto da análise só lê estas

    # 2) pausas longas (e silêncio no começo/fim)
    for s0, s1 in sils:
        if s1 - s0 < a.pausa_min_ms:
            continue
        if s0 <= 30:
            novo("silencio", 0, s1 - a.pausa_fica_ms, "baixo", "silêncio no começo (%s s)" % C.segundos(s1 - s0))
        elif s1 >= dur - 30:
            novo("silencio", s0 + a.pausa_fica_ms, dur, "baixo", "silêncio no fim (%s s)" % C.segundos(s1 - s0))
        else:
            meio = a.pausa_fica_ms // 2
            novo("silencio", s0 + meio, s1 - meio, "baixo", "pausa de %s s, fica %d ms" % (C.segundos(s1 - s0), a.pausa_fica_ms))
    # 3) vícios: isolado por silêncio dos dois lados = corte; colado na fala = fica e vira marcador
    for i, w in enumerate(pals):
        n = w["t"].lower().strip(".,;:!?…-\"'")
        if dentro(w) or n not in vicios or (n == "é" and w["fim"] - w["ini"] < a.vicio_e_min_ms):
            continue
        if C.vicio_isolado(pals, i, sils):
            novo("vicio", w["ini"], w["fim"], "baixo", 'vício "%s" isolado por silêncio' % w["t"], w["t"])
        else:
            marca(w["ini"], "hesitacao", 'vício "%s" colado na fala; não cortei' % w["t"], ate=w["fim"])
    # 4) palavra ou trecho repetido em seguida ("vou vou explicar"): risco médio, fica marcado
    i = 0
    while i < len(pl):
        achou = False
        for k in (4, 3, 2, 1):
            blk, nxt = pl[i:i + k], pl[i + k:i + 2 * k]
            if len(nxt) == k and all(C.norm(x["t"]) == C.norm(y["t"]) and C.norm(x["t"]) for x, y in zip(blk, nxt)) \
                    and (k > 1 or len(C.norm(blk[0]["t"])) >= 2):
                novo("repeticao", blk[0]["ini"], nxt[0]["ini"], "medio", "repetiu %d palavra(s); fica a última vez" % k,
                     " ".join(x["t"] for x in blk))
                i += 2 * k
                achou = True
                break
        if not achou:
            i += 1
    # 5) refação: o mesmo trecho dito mais de uma vez. Nota que escolhe o take (risco baixo) vence a regra; sem nota, risco alto
    fr = C.frases(pl, sils)
    eng = C.engolidos(pals, sils, dur, a.engolida_min_ms)
    grupos = C.grupos_de_takes(fr)

    def frase_da_nota(n):
        if n["take"] == "proximo":
            return next((k for k, f in enumerate(fr) if f["inicio_ms"] >= n["fim"] - 300), None)
        ks = [k for k, f in enumerate(fr) if f["fim_ms"] <= n["ini"] + 300]
        return ks[-1] if ks else None

    pedidos = {}
    for n in notas:
        if n["confianca"] == "alta" and n["take"]:
            ref = frase_da_nota(n)
            gi = next((i for i, g in enumerate(grupos) if ref in g), None)
            if gi is None:
                marca(n["ini"], "nota", 'nota de take sem take repetido achado: "%s"; confira' % n["texto"], n["cand"], n["fim"])
            else:
                pedidos[gi] = (n["take"], ref)
    for gi, g in enumerate(grupos):
        pedido = pedidos.get(gi)
        fica, motivo, outro = C.escolher_take(g, fr, vicios, pedido)
        pos, regioes = g.index(fica), []
        if pos > 0:
            regioes.append((fr[g[0]]["inicio_ms"], fr[fica]["inicio_ms"], fr[g[0]]["texto"]))
        if pos < len(g) - 1:
            regioes.append((fr[g[pos + 1]]["inicio_ms"], fr[g[-1]]["fim_ms"], fr[g[pos + 1]]["texto"]))
        for ini, fim, txt in regioes:
            sobra = any(e[0] < fim and e[1] > ini for e in eng)  # antes de descartar: pode haver outro take sem transcrição
            novo("refacao", ini, fim, "baixo" if pedido and not sobra else "alto",
                 "%s (fica o take de %s s)" % (motivo, C.segundos(fr[fica]["inicio_ms"])) + ("; dois takes bons, confira" if outro else ""), txt)
    # 6) fala engolida: som sem palavra (o ASR pulou um take?) -> alerta com o comando que retranscreve só o trecho
    rel = os.path.relpath(midia, raiz) if midia else nome
    for e0, e1 in eng:
        cmd = "python3 %s %s --projeto %s --trecho %.2f-%.2f" % (shlex.quote(TRANSCREVER), shlex.quote(rel), shlex.quote(raiz),
                                                               max(0, e0 - 100) / 1000.0, min(dur, e1 + 100) / 1000.0)
        marca(e0, "alerta", "%s s de som sem nenhuma palavra: pode ser fala engolida pela transcrição. Retranscreva (sem glossário) e "
              "rode propor_cortes de novo" % C.segundos(e1 - e0), ate=e1, comando=cmd)

    # ids e deduplicação. Risco baixo: some só o corte que cabe inteiro dentro de outro (cortes que se tocam ficam e o
    # montar_edl.py os junta). Médio/alto: some o que está >= 50% coberto por outro; nota e refação têm prioridade
    def coberto(c, k):
        ov = min(c["fim_ms"], k["fim_ms"]) - max(c["inicio_ms"], k["inicio_ms"])
        return ov >= (c["duracao_ms"] if c["risco"] == "baixo" else 0.5 * c["duracao_ms"])
    limpo = []
    for c in sorted(cands, key=lambda c: (c["tipo"] not in ("nota", "refacao"), c["inicio_ms"], -c["fim_ms"])):
        if not any((k["risco"] == "baixo") == (c["risco"] == "baixo") and coberto(c, k) for k in limpo):
            limpo.append(c)
    limpo.sort(key=lambda c: (c["inicio_ms"], -c["fim_ms"]))
    for c in limpo:  # corte que pode comer fala sem transcrição: avisa antes de aprovar
        if c["risco"] != "baixo" and any(e[0] < c["fim_ms"] and e[1] > c["inicio_ms"] for e in eng):
            c["motivo"] += "; há fala sem transcrição aí: retranscreva antes de aprovar"
    for n, c in enumerate(limpo, 1):
        c["id"] = "c%02d" % n
    for c in limpo:
        if c["risco"] != "baixo":
            marca(c["inicio_ms"], "duvida-take" if c["tipo"] == "refacao" else "sugestao", c["motivo"], c, c["fim_ms"])
    ids = {id(c): c["id"] for c in limpo}
    marcas.sort(key=lambda m: m["ms"])
    for n, m in enumerate(marcas, 1):
        m["id"] = "k%02d" % n
        m["candidato"] = ids.get(id(m.pop("cand")))
    for n, nt in enumerate(sorted(notas, key=lambda x: x["ini"]), 1):
        nt["id"], nt["candidato"] = "n%02d" % n, ids.get(id(nt.pop("cand")))

    prefixo = a.saida or os.path.join(raiz, "plano", "cortes-proposta-" + nome)
    saida_notas = [{"id": n["id"], "inicio_ms": n["ini"], "fim_ms": n["fim"], "texto": n["texto"], "interpretacao": n["interpretacao"],
                    "etapa": n["etapa"], "confianca": n["confianca"], "candidato": n["candidato"]} for n in sorted(notas, key=lambda x: x["id"])]
    C.gravar_json(prefixo + ".json", {"versao": 2, "fonte": nome, "duracao_ms": dur, "folga_ms": a.folga_ms, "candidatos": limpo,
                                     "marcadores": marcas, "notas": saida_notas})
    escrever_md(prefixo + ".md", nome, dur, limpo, marcas, saida_notas, fr)
    auto = uniao_ms([(c["inicio_ms"], c["fim_ms"]) for c in limpo if c["risco"] == "baixo"])
    print("%d cortes sugeridos (%d de risco baixo, %s s) + %d marcador(es), %d nota(s) -> %s.md / .json"
          % (len(limpo), sum(1 for c in limpo if c["risco"] == "baixo"), C.segundos(auto), len(marcas), len(notas), prefixo))


def escrever_md(caminho, nome, dur, limpo, marcas, notas, fr):
    baixo = [c for c in limpo if c["risco"] == "baixo"]
    resto = [c for c in limpo if c["risco"] != "baixo"]
    t_baixo = uniao_ms([(c["inicio_ms"], c["fim_ms"]) for c in baixo])
    t_todos = uniao_ms([(c["inicio_ms"], c["fim_ms"]) for c in limpo])
    L = ["# Proposta de cortes: %s" % nome, "",
         "Duração %s s. 1º corte automático (risco baixo): tira %s s e fica com %s s. Se aprovar também os marcados: tira %s s, fica com %s s."
         % (C.segundos(dur), C.segundos(t_baixo), C.segundos(dur - t_baixo), C.segundos(t_todos), C.segundos(dur - t_todos)), "",
         "Emenda: ok = silêncio >= 400 ms; checar = silêncio curto, olhar o vídeo; inseguro = no meio da fala, ouvir antes.", ""]

    def tabela(titulo, cs):
        L.extend(["## " + titulo, "", "| id | tipo | de - até (s) | tira | emenda | o que é |", "|---|---|---|---|---|---|"])
        for c in cs:
            L.append("| %s | %s | %s - %s | %s s | %s | %s |" % (c["id"], c["tipo"], C.segundos(c["inicio_ms"]), C.segundos(c["fim_ms"]),
                     C.segundos(c["duracao_ms"]), c["emenda"], c["motivo"] + (' "%s"' % c["trecho"] if c["trecho"] and c["tipo"] != "vicio" else "")))
        if not cs:
            L.append("| - | - | - | - | - | nada |")
        L.append("")
    tabela("Aplicados no 1º corte (risco baixo)", baixo)
    tabela("Marcados para decidir (risco médio ou alto; nada é cortado sem OK)", resto)
    outros = [m for m in marcas if not m["candidato"] or m["tipo"] in ("nota", "alerta", "hesitacao")]
    if outros:
        L += ["## Marcadores", ""]
        L += ["- %s [%s] %s s: %s%s" % (m["id"], m["tipo"], C.segundos(m["ms"]), m["texto"], ("\n  `%s`" % m["comando"]) if m.get("comando") else "")
              for m in outros]
        L.append("")
    if notas:
        L += ["## Notas de edição faladas", ""]
        L += ["- %s %s s (%s, confiança %s): \"%s\" -> %s" % (n["id"], C.segundos(n["inicio_ms"]), n["etapa"], n["confianca"], n["texto"], n["interpretacao"])
              for n in notas]
        L.append("")
    L += ["## Falas (takes)", "", "Leia tudo: erros de fala, tropeços e trechos fracos que a regra não pega entram com `--cortar`.", ""]
    L += ["- [%s - %s] %s" % (C.segundos(f["inicio_ms"]), C.segundos(f["fim_ms"]), f["texto"]) for f in fr]
    with open(caminho, "w", encoding="utf-8") as fo:
        fo.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
