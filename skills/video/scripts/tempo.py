#!/usr/bin/env python3
"""tempo.py — linha do tempo do vídeo, calculada UMA vez (fonte única para scripts e motores de render).

  tempo.py <projeto>            grava plano/timeline.json e imprime o resumo
  tempo.py <projeto> --mostrar  só imprime

Regras (iguais às do contrato e do edl.ts):
- arredondamento = Math.round (floor(x + 0,5)); o round() do Python vai ao par e diverge em x,5;
- trechos do EDL: posições acumuladas e arredondadas (sem deriva), cada trecho com ≥ 1 frame;
- planos: inicio_frame/duracao_frames do cronometrar.py; null encadeia pelo EDL ou round(duracao_s_estimada × fps);
  o plano dura até o início do seguinte; o de saída fica T frames a mais por dentro (transição);
- T: corte 0, whip 10, zoom 10, fade 12.
Importável: `sys.path.insert(0, "<skills>/video/scripts"); import tempo`.
"""
import argparse
import json
import math
import sys
from pathlib import Path

T_TRANSICAO = {"corte": 0, "whip": 10, "zoom": 10, "fade": 12}
MIDIA_EDL = "plano/edl.json"


def arred(x):
    """Math.round do JavaScript."""
    return int(math.floor(x + 0.5))


def ms2f(ms, fps):
    return arred(ms * fps / 1000.0)


def f2ms(f, fps):
    return f * 1000.0 / fps


def t_transicao(nome):
    return T_TRANSICAO.get(nome or "corte", 0)


def trechos_em_frames(edl):
    """Por trecho do EDL: frame inicial e final no vídeo do EDL, recorte na fonte e fade, como o edl.ts."""
    fps, acum, fim_ant, out = edl["fps"], 0, 0, []
    for t in edl["trechos"]:
        acum += t["fim_ms"] - t["inicio_ms"]
        fim = max(fim_ant + 1, ms2f(acum, fps))
        out.append({"id": t.get("id"), "fonte": t.get("fonte"), "inicio": fim_ant, "fim": fim, "dur": fim - fim_ant,
                    "fonte_inicio": ms2f(t["inicio_ms"], fps), "fade": max(1, ms2f(t.get("fade_ms", 30), fps))})
        fim_ant = fim
    return out


def edl_frames(edl):
    tr = trechos_em_frames(edl) if edl and edl.get("trechos") else []
    return tr[-1]["fim"] if tr else None


def usa_edl(p):
    """Plano que mostra a timeline do EDL: midia = plano/edl.json, ou rota material sem midia (como no motor Remotion)."""
    return p.get("midia") == MIDIA_EDL or (p.get("rota") == "material" and not p.get("midia"))


def temporizar(shot, edl=None):
    """Planos com inicio, dur (até o próximo), saida, T e entradaT, como o contrato.ts."""
    fps, ef, acc, base = shot.get("fps") or 30, edl_frames(edl), 0, []
    for p in shot.get("planos", []):
        ini = p["inicio_frame"] if p.get("inicio_frame") is not None else acc
        if p.get("duracao_frames") is not None:
            dur = p["duracao_frames"]
        elif usa_edl(p) and ef:
            dur = ef
        else:
            dur = arred((p.get("duracao_s_estimada") or 3) * fps)
        acc = ini + dur
        base.append({"id": p.get("id"), "rota": p.get("rota"), "inicio": ini, "dur": dur, "edl": usa_edl(p),
                     "pedida": p.get("transicao_saida") or "corte"})
    for i, b in enumerate(base):
        prox = base[i + 1] if i + 1 < len(base) else None
        pedida = b.pop("pedida")
        b["saida"] = pedida if prox else "corte"
        b["dur"] = prox["inicio"] - b["inicio"] if prox else b["dur"]
        b["T"] = t_transicao(b["saida"])
        b["entradaT"] = base[i - 1]["T"] if i else 0
    return base


def duracao_total(planos):
    return planos[-1]["inicio"] + planos[-1]["dur"] if planos else 1


def emendas(shot, edl):
    """Frame, no vídeo final, de cada emenda do EDL (entre trechos), somado ao início do plano com o EDL."""
    if not (edl and edl.get("trechos")):
        return []
    p = next((x for x in temporizar(shot, edl) if x["edl"]), None)
    base = p["inicio"] if p else 0
    return [base + t["fim"] for t in trechos_em_frames(edl)[:-1]]


def ler(c):
    try:
        return json.loads(Path(c).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def timeline(proj):
    proj = Path(proj)
    shot, edl, mapa = ler(proj / "plano/shotlist.json"), ler(proj / "plano/edl.json"), ler(proj / "plano/mapa.json")
    if not shot and edl:
        shot = {"fps": edl["fps"], "largura": edl.get("largura"), "altura": edl.get("altura"),
                "planos": [{"id": "p01", "rota": "material", "midia": MIDIA_EDL, "inicio_frame": 0}]}
    if not shot:
        sys.exit("erro: sem plano/shotlist.json nem plano/edl.json")
    fps = shot.get("fps") or 30
    if edl and edl.get("fps") and edl["fps"] != fps:
        sys.exit("erro: plano/edl.json a %s fps e shotlist a %s fps: use o mesmo fps nos dois (o vídeo sai num só)" % (edl["fps"], fps))
    planos = temporizar(shot, edl)
    out = {"versao": 1, "fps": fps, "largura": shot.get("largura"), "altura": shot.get("altura"),
           "duracao_frames": duracao_total(planos), "planos": planos,
           "trechos": trechos_em_frames(edl) if edl and edl.get("trechos") else [], "emendas": emendas(shot, edl),
           "edl_duracao_ms": (edl or {}).get("duracao_ms")}
    if mapa:
        out["mapa"] = [{"id": it.get("id"), "formato": it.get("formato"), "componente": it.get("componente"),
                        "inicio": ms2f(it["inicio_ms"], fps), "fim": ms2f(it["fim_ms"], fps),
                        "gatilhos": [ms2f(g["ms"], fps) for g in it.get("gatilhos", [])]} for it in mapa.get("itens", [])]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--mostrar", action="store_true")
    a = ap.parse_args()
    tl = timeline(a.projeto)
    print("%d planos, %d trechos do EDL, %d emendas, %d frames (%.2f s a %g fps)" % (
        len(tl["planos"]), len(tl["trechos"]), len(tl["emendas"]), tl["duracao_frames"], tl["duracao_frames"] / tl["fps"], tl["fps"]))
    if not a.mostrar:
        destino = Path(a.projeto) / "plano/timeline.json"
        destino.write_text(json.dumps(tl, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("gravado: plano/timeline.json")


if __name__ == "__main__":
    main()
