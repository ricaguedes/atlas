#!/usr/bin/env python3
"""Propõe cortes a partir da transcrição (e dos silêncios) e escreve a proposta para o usuário aprovar.

Uso: propor_cortes.py <transcricao.json> [--silencios <silencios.json>] [--midia <arquivo>] [--saida <prefixo>] [opções]
A transcrição é a Caption[] de video-audio/scripts/whisper.mjs (cache em _organizacao/transcricoes/<nome>.json).
A duração vem do arquivo de brutos/ com o mesmo nome (ou de --midia, ou do silencios.json). Gera <prefixo>.json (candidatos com id c01, c02...) e <prefixo>.md (cortes + "takes" numerados por frase
para o agente ler a fala inteira e achar erros que a regra não pega). Padrão do prefixo: plano/cortes-proposta
no projeto. Nada é cortado aqui: o corte só vale depois do OK do usuário (montar_edl.py --aprovar).
Detecta: pausas longas, vícios de fala, palavra/trecho repetido e refação (a mesma frase dita de novo).
"""
import argparse
import difflib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _cortes as C  # noqa: E402

VICIOS = "ahn,hum,hmm,uhm,eh,éé,ééé,ãh,hã,é"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcricao")
    ap.add_argument("--silencios", help="JSON de silencios.py (sem ele só acha vícios/repetições)")
    ap.add_argument("--midia", help="vídeo/áudio da fonte (padrão: brutos/video|audio/<nome da transcrição>.*)")
    ap.add_argument("--saida", help="prefixo de saída (padrão: <projeto>/plano/cortes-proposta-<nome>)")
    ap.add_argument("--folga-ms", type=int, default=100, help="folga nas bordas, 30 a 200 (padrão 100)")
    ap.add_argument("--pausa-min-ms", type=int, default=400, help="pausa a partir da qual vale encurtar (padrão 400)")
    ap.add_argument("--pausa-fica-ms", type=int, default=150, help="quanto da pausa fica (padrão 150)")
    ap.add_argument("--vicios", default=VICIOS, help="vícios a marcar, separados por vírgula (padrão: %s)" % VICIOS)
    ap.add_argument("--vicio-e-min-ms", type=int, default=350, help="'é' sozinho só conta como vício se durar isto")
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
    cands = []

    def novo(tipo, ini, fim, risco, motivo, trecho=""):
        par = C.ajustar_corte(ini, fim, pals, sils, dur, a.folga_ms)
        if not par:
            return
        emenda = C.pior(C.classe_emenda(par[0], sils) if par[0] > 0 else "ok", C.classe_emenda(par[1], sils) if par[1] < dur else "ok")
        cands.append({"tipo": tipo, "inicio_ms": par[0], "fim_ms": par[1], "duracao_ms": par[1] - par[0],
                      "emenda": emenda, "risco": risco, "motivo": motivo, "trecho": trecho})

    # 1) pausas longas (e silêncio no começo/fim)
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
    # 2) vícios de fala
    for w in pals:
        n = w["t"].lower().strip(".,;:!?…-\"'")
        if n in vicios and (n != "é" or w["fim"] - w["ini"] >= a.vicio_e_min_ms):
            novo("vicio", w["ini"], w["fim"], "medio", 'vício "%s"' % w["t"], w["t"])
    # 3) palavra ou trecho repetido em seguida ("vou vou explicar")
    i = 0
    while i < len(pals):
        achou = False
        for k in (4, 3, 2, 1):
            blk, nxt = pals[i:i + k], pals[i + k:i + 2 * k]
            if len(nxt) == k and all(C.norm(x["t"]) == C.norm(y["t"]) and C.norm(x["t"]) for x, y in zip(blk, nxt)) \
                    and (k > 1 or len(C.norm(blk[0]["t"])) >= 2):
                novo("repeticao", blk[0]["ini"], nxt[0]["ini"], "medio", "repetiu %d palavra(s); fica a última vez" % k,
                     " ".join(x["t"] for x in blk))
                i += 2 * k
                achou = True
                break
        if not achou:
            i += 1
    # 4) refação: frase parecida com uma das 2 seguintes (a pessoa repetiu depois de errar)
    fr = C.frases(pals, sils)
    for i, f in enumerate(fr):
        ni = C.norm(f["texto"])
        if len(f["palavras"]) < 3:
            continue
        for j in (i + 1, i + 2):
            if j < len(fr) and difflib.SequenceMatcher(None, ni, C.norm(fr[j]["texto"])).ratio() >= 0.6:
                novo("refacao", f["inicio_ms"], fr[j]["inicio_ms"], "alto",
                     "frase dita de novo logo depois; ouça os dois takes antes de aprovar", f["texto"])
                break

    cands.sort(key=lambda c: c["inicio_ms"])
    # sobreposição: mantém o primeiro e descarta o que cai por cima
    limpo = []
    for c in cands:
        if limpo and c["inicio_ms"] < limpo[-1]["fim_ms"]:
            continue
        limpo.append(c)
    for n, c in enumerate(limpo, 1):
        c["id"] = "c%02d" % n

    prefixo = a.saida or os.path.join(raiz, "plano", "cortes-proposta-" + nome)
    C.gravar_json(prefixo + ".json", {"versao": 1, "fonte": nome, "duracao_ms": dur, "folga_ms": a.folga_ms,
                                     "candidatos": limpo})
    total = sum(c["duracao_ms"] for c in limpo)
    L = ["# Proposta de cortes: %s" % nome, "",
         "Duração %s s. Se aprovar todos: tira %s s e fica com %s s." % (C.segundos(dur), C.segundos(total), C.segundos(dur - total)), "",
         "Emenda: ok = silêncio >= 400 ms; checar = silêncio curto, olhar o vídeo; inseguro = no meio da fala, ouvir antes.", "",
         "## Cortes sugeridos", "", "| id | tipo | de - até (s) | tira | emenda | risco | o que é |", "|---|---|---|---|---|---|---|"]
    for c in limpo:
        L.append("| %s | %s | %s - %s | %s s | %s | %s | %s |" % (c["id"], c["tipo"], C.segundos(c["inicio_ms"]), C.segundos(c["fim_ms"]),
                 C.segundos(c["duracao_ms"]), c["emenda"], c["risco"], c["motivo"] + (' "%s"' % c["trecho"] if c["trecho"] and c["tipo"] != "vicio" else "")))
    if not limpo:
        L.append("| - | - | - | - | - | - | nada a cortar pelas regras automáticas |")
    L += ["", "## Falas (takes)", "", "Leia tudo: erros de fala, tropeços e trechos fracos que a regra não pega entram com `--cortar`.", ""]
    for f in fr:
        L.append("- [%s - %s] %s" % (C.segundos(f["inicio_ms"]), C.segundos(f["fim_ms"]), f["texto"]))
    with open(prefixo + ".md", "w", encoding="utf-8") as fo:
        fo.write("\n".join(L) + "\n")
    print("%d cortes sugeridos (%s s) -> %s.md / .json" % (len(limpo), C.segundos(total), prefixo))


if __name__ == "__main__":
    main()
