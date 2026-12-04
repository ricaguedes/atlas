#!/usr/bin/env python3
"""Monta e valida a timeline de cortes (plano/edl.json) a partir dos cortes aprovados. Não altera nenhum vídeo.

Montar (uma fonte por chamada; fontes seguintes entram com --acrescentar, na ordem da chamada; refazer uma fonte que já
está no EDL troca só os trechos dela, no mesmo lugar; o EDL anterior fica em plano/edl.json.bak):
  montar_edl.py <projeto> --fonte brutos/video/x.mp4 --auto                      (1º corte: aplica os de risco baixo da proposta)
  montar_edl.py <projeto> --fonte brutos/video/x.mp4 --auto --aprovar c05         (... e mais o c05, que estava marcado)
  montar_edl.py <projeto> --fonte brutos/video/x.mp4 --proposta plano/cortes-proposta-x.json --aprovar c01,c03   (modo lista: só o aprovado)
  montar_edl.py <projeto> --fonte brutos/video/x.mp4 --aprovar todos --cortar 12.3-14.1 --cortar 30-31.5
  montar_edl.py <projeto> --fonte brutos/video/y.mp4 --usar 4.0-9.5 --acrescentar     (só esse trecho da fonte)
Validar: montar_edl.py <projeto> --validar [plano/edl.json]
Sem --proposta, usa plano/cortes-proposta-<nome>.json. Com proposta, imprime o relatório: o que foi cortado, os marcadores
(tempo da fonte e no vídeo final) e as notas de edição. Tempos de --cortar/--usar em segundos da fonte. Cada corte é ajustado para não cair dentro de palavra e para
ter folga (30 a 200 ms). Transcrição = Caption[] em _organizacao/transcricoes/. Formato do arquivo: references/corte-transcricao.md.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _cortes as C  # noqa: E402

FADE_MS = 30


def faixa(txt):
    try:
        a, b = txt.split("-", 1)
        return int(round(float(a) * 1000)), int(round(float(b) * 1000))
    except ValueError:
        raise SystemExit("ERRO: faixa inválida '%s' (use INI-FIM em segundos, ex.: 12.3-14.1)." % txt)


def caminhos(projeto, fonte):
    base = os.path.splitext(os.path.basename(fonte))[0]
    proxy = os.path.join("proxies", base + ".mp4")
    return base, os.path.join("_organizacao", "transcricoes", base + ".json"), os.path.join("_organizacao", "silencios", base + ".json"), \
        proxy if os.path.exists(os.path.join(projeto, proxy)) else None


def tempo(ms):
    return ("%d:%04.1f" % (ms // 60000, (ms % 60000) / 1000.0)).replace(".", ",")


def para_final(ms, trechos, base):
    """Posição (ms) no vídeo final de um tempo da fonte; segundo valor True se esse ponto foi cortado (devolve a emenda)."""
    acum = base
    for t in trechos:
        if ms < t["inicio_ms"]:
            return acum, True
        if ms <= t["fim_ms"]:
            return acum + ms - t["inicio_ms"], False
        acum += t["fim_ms"] - t["inicio_ms"]
    return acum, True


def relatorio(prop, ids, trechos, base, dur):
    """Lista curta: o que saiu, o que ficou marcado para o usuário decidir (tempos da fonte e do vídeo final), notas."""
    cand = {c["id"]: c for c in prop["candidatos"]}
    cortados = sorted((cand[i] for i in ids), key=lambda c: c["inicio_ms"])
    tira = dur - sum(t["fim_ms"] - t["inicio_ms"] for t in trechos)
    print("\nCortado (%d corte(s), tira %s s; fonte %s s -> %s s):" % (len(cortados), C.segundos(tira), C.segundos(dur), C.segundos(dur - tira)))
    for c in cortados:
        print("  %s %s [%s] fonte %s -> vídeo %s" % (c["id"], c["motivo"], c["tipo"], tempo(c["inicio_ms"]), tempo(para_final(c["inicio_ms"], trechos, base)[0])))
    if not cortados:
        print("  nada")
    marcas = prop.get("marcadores", [])
    print("\nMarcado para você decidir (%d; o que tem \"para cortar\" continua no vídeo):" % len(marcas))
    for m in marcas:
        pf, cort = para_final(m["ms"], trechos, base)
        dica = "  | para cortar: --auto --aprovar " + m["candidato"] if m.get("candidato") and m["candidato"] not in ids else ""
        onde = ("já cortado, emenda em vídeo " if cort else "vídeo ") + tempo(pf)
        print("  %s [%s] fonte %s -> %s: %s%s%s" % (m["id"], m["tipo"], tempo(m["ms"]), onde, m["texto"], dica,
                                                     ("\n      " + m["comando"]) if m.get("comando") else ""))
    if not marcas:
        print("  nenhum")
    for n in prop.get("notas", []):
        print("\nNota %s [%s, confiança %s] fonte %s -> emenda em vídeo %s: \"%s\" (%s)" % (n["id"], n["etapa"], n["confianca"], tempo(n["inicio_ms"]),
              tempo(para_final(n["inicio_ms"], trechos, base)[0]), n["texto"], n["interpretacao"]))


def montar(a):
    C.checar_folga(a.folga_ms)
    cand_f = a.fonte if os.path.isabs(a.fonte) else (os.path.join(a.projeto, a.fonte) if os.path.exists(os.path.join(a.projeto, a.fonte)) else a.fonte)
    if not os.path.exists(cand_f):
        raise SystemExit("ERRO: fonte não existe: " + a.fonte)
    fonte = os.path.relpath(os.path.abspath(cand_f), os.path.abspath(a.projeto))
    sid, rel_tr, rel_sil, proxy = caminhos(a.projeto, fonte)
    if not os.path.exists(os.path.join(a.projeto, rel_tr)):
        raise SystemExit("ERRO: sem transcrição em %s (rode transcrever.py antes)." % rel_tr)
    sils = C.silencios(C.ler_json(os.path.join(a.projeto, rel_sil))) if os.path.exists(os.path.join(a.projeto, rel_sil)) else []
    pals = C.palavras(C.ler_captions(os.path.join(a.projeto, rel_tr)))
    dur = C.duracao_midia_ms(cand_f)
    if not dur:
        raise SystemExit("ERRO: ffprobe não mediu a duração de " + cand_f)
    cortes, prop, ids = [], None, []
    if a.aprovar or a.auto:
        pj = a.proposta or os.path.join("plano", "cortes-proposta-%s.json" % sid)
        if not os.path.exists(os.path.join(a.projeto, pj)):
            raise SystemExit("ERRO: --aprovar/--auto precisa da proposta (%s): rode propor_cortes.py ou use --proposta." % pj)
        prop = C.ler_json(os.path.join(a.projeto, pj))
        if prop.get("fonte") not in (None, sid):
            raise SystemExit("ERRO: a proposta é de '%s', não de '%s'." % (prop["fonte"], sid))
        cand = prop["candidatos"]
        if a.auto:  # 1º corte: só risco baixo; o que é médio/alto fica marcado até o usuário aprovar
            ids = [c["id"] for c in cand if c.get("risco", "baixo") == "baixo"]
        if a.aprovar:
            ids += [c["id"] for c in cand] if a.aprovar == "todos" else [x.strip() for x in a.aprovar.split(",") if x.strip()]
        ids = list(dict.fromkeys(ids))
        faltam = [i for i in ids if i not in [c["id"] for c in cand]]
        if faltam:
            raise SystemExit("ERRO: ids que não existem na proposta: " + ", ".join(faltam))
        for c in cand:
            if c["id"] in ids:
                cortes.append((c["inicio_ms"], c["fim_ms"], c["tipo"], c["motivo"], c["id"]))
    for txt in a.cortar or []:
        cortes.append(faixa(txt) + ("manual", "corte pedido", ""))
    if a.usar:  # --usar mantém só estas faixas: vira corte do que fica de fora
        mant = sorted(faixa(t) for t in a.usar)
        cur = 0
        for ini, fim in mant:
            if ini > cur:
                cortes.append((cur, ini, "manual", "fora do trecho escolhido", ""))
            cur = max(cur, fim)
        if cur < dur:
            cortes.append((cur, dur, "manual", "fora do trecho escolhido", ""))
    ajustados = []
    for ini, fim, tipo, motivo, cid in sorted(cortes):
        par = C.ajustar_corte(max(0, ini), min(dur, fim), pals, sils, dur, a.folga_ms)
        if not par:
            print("aviso: corte %s-%s s some depois do ajuste (curto demais); ignorado" % (C.segundos(ini), C.segundos(fim)))
            continue
        if ajustados and par[0] < ajustados[-1]["fim_ms"]:  # junta cortes que se tocam
            ajustados[-1]["fim_ms"] = max(ajustados[-1]["fim_ms"], par[1])
            continue
        ajustados.append({"id": cid or "m%02d" % (len(ajustados) + 1), "fonte": sid, "inicio_ms": par[0], "fim_ms": par[1],
                          "tipo": tipo, "motivo": motivo})
    trechos, cur = [], 0
    for c in ajustados + [{"inicio_ms": dur, "fim_ms": dur}]:
        if c["inicio_ms"] > cur:
            ini, fim = cur, c["inicio_ms"]
            texto = " ".join(w["t"] for w in pals if ini <= (w["ini"] + w["fim"]) // 2 < fim)
            trechos.append({"fonte": sid, "inicio_ms": ini, "fim_ms": fim, "fade_ms": FADE_MS, "texto": texto})
        cur = c["fim_ms"]
    for c in ajustados:
        ec = C.classe_emenda(c["inicio_ms"], sils) if c["inicio_ms"] > 0 else "ok"
        ed = C.classe_emenda(c["fim_ms"], sils) if c["fim_ms"] < dur else "ok"
        c["emenda"] = C.pior(ec, ed)
    atual = os.path.join(a.projeto, a.saida)
    existente = C.ler_json(atual) if os.path.exists(atual) else None
    # --acrescentar soma uma fonte; refazer uma fonte que já está no EDL troca só os trechos dela, no mesmo lugar
    edl = existente if existente and (a.acrescentar or sid in existente.get("fontes", {})) else \
        {"versao": 1, "fps": a.fps, "largura": a.largura, "altura": a.altura, "fontes": {}, "trechos": [], "cortes": []}
    edl["fontes"][sid] = {"arquivo": fonte.replace(os.sep, "/"), "proxy": proxy.replace(os.sep, "/") if proxy else None,
                          "transcricao": rel_tr.replace(os.sep, "/"), "duracao_ms": dur}
    pos = next((i for i, t in enumerate(edl["trechos"]) if t["fonte"] == sid), len(edl["trechos"]))
    resto = [t for t in edl["trechos"] if t["fonte"] != sid]
    edl["trechos"] = resto[:pos] + trechos + resto[pos:]
    edl["cortes"] = [c for c in edl["cortes"] if c["fonte"] != sid] + ajustados
    for n, t in enumerate(edl["trechos"], 1):
        t["id"] = "t%02d" % n
    edl["duracao_ms"] = sum(t["fim_ms"] - t["inicio_ms"] for t in edl["trechos"])
    if existente:
        C.gravar_json(atual + ".bak", existente)  # versão anterior do corte, para voltar
    C.gravar_json(atual, edl)
    n_ruins = sum(1 for c in ajustados if c["emenda"] != "ok")
    print("%s: %d trechos, %d cortes; timeline total %s s -> %s" % (sid, len(trechos), len(ajustados), C.segundos(edl["duracao_ms"]), a.saida))
    if prop:
        relatorio(prop, ids, trechos, edl["duracao_ms"] - sum(t["fim_ms"] - t["inicio_ms"] for t in trechos), dur)
    if n_ruins:
        print("atenção: %d emenda(s) fora de silêncio longo (checar/inseguro); a video-revisao precisa olhar essas." % n_ruins)


def validar(a):
    caminho = os.path.join(a.projeto, a.validar)
    edl = C.ler_json(caminho)
    erros, avisos = [], []
    total = 0
    for t in edl["trechos"]:
        f = edl["fontes"].get(t["fonte"])
        if not f:
            erros.append("%s: fonte '%s' não existe em fontes" % (t.get("id"), t["fonte"]))
            continue
        if not 0 <= t["inicio_ms"] < t["fim_ms"] <= f["duracao_ms"]:
            erros.append("%s: faixa %s-%s fora da fonte (%s ms)" % (t["id"], t["inicio_ms"], t["fim_ms"], f["duracao_ms"]))
        if t.get("fade_ms", 0) < 30:
            erros.append("%s: fade_ms < 30" % t["id"])
        total += t["fim_ms"] - t["inicio_ms"]
        tp = os.path.join(a.projeto, f["transcricao"]) if f.get("transcricao") else None
        pals = C.palavras(C.ler_captions(tp)) if tp and os.path.exists(tp) else []
        sp = os.path.join(a.projeto, "_organizacao", "silencios", t["fonte"] + ".json")
        sils = C.silencios(C.ler_json(sp)) if os.path.exists(sp) else []
        for ponto, nome in ((t["inicio_ms"], "início"), (t["fim_ms"], "fim")):
            if 0 < ponto < f["duracao_ms"]:
                if not C.silencio_em(ponto, sils) and any(w["ini"] < ponto < w["fim"] for w in pals):
                    erros.append("%s: %s em %s s cai dentro de palavra" % (t["id"], nome, C.segundos(ponto)))
                elif C.classe_emenda(ponto, sils) != "ok":
                    avisos.append("%s: %s em %s s fora de silêncio >= 400 ms (%s)" % (t["id"], nome, C.segundos(ponto), C.classe_emenda(ponto, sils)))
    if abs(total - edl.get("duracao_ms", -1)) > 1:
        erros.append("duracao_ms (%s) difere da soma dos trechos (%s)" % (edl.get("duracao_ms"), total))
    fps, acum, ant, marcas = edl["fps"], 0, 0, []
    for t in edl["trechos"]:  # frame da timeline em que cada trecho começa (mesma conta do assets/edl.ts)
        marcas.append("%s@%d" % (t["id"], ant))
        acum += t["fim_ms"] - t["inicio_ms"]
        ant = max(ant + 1, int(acum * fps / 1000.0 + 0.5))
    print("início de cada trecho (frame da timeline, para olhar as emendas): " + " ".join(marcas[1:] or marcas))
    for av in avisos:
        print("aviso:", av)
    for er in erros:
        print("ERRO:", er)
    print("%s: %d trechos, %s s, %d erro(s), %d aviso(s)" % (a.validar, len(edl["trechos"]), C.segundos(total), len(erros), len(avisos)))
    sys.exit(1 if erros else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--fonte", help="vídeo (em brutos/video/) que entra na timeline")
    ap.add_argument("--proposta", help="cortes-proposta-<nome>.json (relativo ao projeto)")
    ap.add_argument("--auto", action="store_true", help="1º corte automático: aplica os candidatos de risco baixo da proposta")
    ap.add_argument("--aprovar", help="ids aprovados (c01,c03) ou 'todos'; sem --auto vale só o que for listado, com --auto soma ao automático")
    ap.add_argument("--cortar", action="append", help="INI-FIM em s da fonte; pode repetir")
    ap.add_argument("--usar", action="append", help="INI-FIM em s: usar só esta faixa da fonte; pode repetir")
    ap.add_argument("--acrescentar", action="store_true", help="soma ao edl.json existente em vez de recomeçar")
    ap.add_argument("--saida", default=os.path.join("plano", "edl.json"))
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--largura", type=int, default=1080)
    ap.add_argument("--altura", type=int, default=1920)
    ap.add_argument("--folga-ms", type=int, default=100)
    ap.add_argument("--validar", nargs="?", const=os.path.join("plano", "edl.json"), help="só valida o edl.json")
    a = ap.parse_args()
    if a.validar:
        validar(a)
    elif a.fonte:
        montar(a)
    else:
        ap.error("informe --fonte (montar) ou --validar")


if __name__ == "__main__":
    main()
