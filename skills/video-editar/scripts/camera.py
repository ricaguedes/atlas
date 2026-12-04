#!/usr/bin/env python3
"""Câmera do material gravado: escala e posição da imagem por frame da linha do tempo final -> plano/camera.json.

Uso: camera.py <projeto> [--sem-rosto] [--fechado 1.18] [--aberto 1.0] [--lateral 1.4] [--validar]
Lê plano/edl.json, plano/mapa.json (opcional: itens e camera[]), audio/palavras.json (opcional: alinha punch e zoom à palavra)
e o rosto (video-vfx/scripts/track_rosto.py, MediaPipe, cache em gerado/vfx). Sem rosto: centro do quadro, com aviso.
Base: a cada corte alterna aberto/fechado pelo ponto onde a câmera terminou o trecho anterior (mudança >= 5%), mais uma
aproximação lenta numa camada própria. Do mapa: punch, trava, zoom, foco (zoom seco num ponto: HUD, contador), lateral-*, aceleração antes de item que entra num corte,
chegada depois de item com `saida`. Nada sob tela-cheia. Formato e curvas: references/camera.md. Código 1 se a validação falhar."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import subprocess
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import _cortes as C  # noqa: E402
from palavras_json import meio_para_cima, tempo, timeline  # noqa: E402,F401

CFG = dict(aberto=1.0, fechado=1.18, olhos_y=0.35, deriva_min=0.03, deriva_max=0.06, deriva_por_s=0.012,
           punch_pct=0.08, punch_sobe=0.06, punch_sobe_s=0.1, punch_assenta_s=0.3, punch_solta_s=0.4,
           trava_min=1.2, trava_entra_s=0.3, trava_solta_s=0.4, zoom_pct=1.25, zoom_pico=0.3,
           lateral=1.4, lateral_antes_s=0.3, lateral_volta_s=0.7, entrada_s=0.22, chegada_s=0.5,
           chegada_escala=1.10, chegada_desloc=0.05, escala_max=1.6, corte_min=0.05, salto_max=0.15,
           olhos_tol=0.07, tol_corte_f=2)
ENTRADA_PCT = {"tela-cheia": 0.18, "enfase": 0.14, "lateral-esq": 0.12, "lateral-dir": 0.12, "sobreposicao": 0.10}


# ---- curvas (nomes do GSAP) e estados (escala, cx, cy) ---------------------------------------------------------
def curva(nome, u):
    u = min(1.0, max(0.0, u))
    if nome == "linear":
        return u
    if nome == "expo.out":
        return (1 - 2 ** (-10 * u)) / (1 - 2 ** -10)
    n, modo = int(nome[5]) + 1, nome.split(".")[1]
    if modo == "in":
        return u ** n
    if modo == "out":
        return 1 - (1 - u) ** n
    return 0.5 * (2 * u) ** n if u < 0.5 else 1 - 0.5 * (2 * (1 - u)) ** n


def rampa(u, u0, k=3.0):
    """Speed ramp: acelera até u0 (velocidade máxima) e freia depois; as duas pontas têm a mesma velocidade de pico."""
    u = min(1.0, max(0.0, u))
    return u0 * (u / u0) ** k if u <= u0 else u0 + (1 - u0) * (1 - (1 - (u - u0) / (1 - u0)) ** k)


def mix(a, b, e):
    """Escala em proporção (zoom constante), posição linear."""
    return (a[0] * (b[0] / a[0]) ** e, a[1] + (b[1] - a[1]) * e, a[2] + (b[2] - a[2]) * e)


def margem(s):
    return max(0.0, (1 - 1 / s) / 2)  # quanto o centro pode andar sem mostrar a borda


def limitar(s, cx, cy):
    m = margem(s)
    return (s, min(0.5 + m, max(0.5 - m, cx)), min(0.5 + m, max(0.5 - m, cy)))


def enquadrar(s, face, sx=0.5, sy=None, cfg=CFG):
    """Estado de escala `s` com o rosto na tela em x=sx e os olhos em y=sy (padrão 35%). Sem olhos: centro."""
    if s <= 1.0001 or face is None:
        return (s, 0.5, 0.5)
    fx, _, ey = face
    cy = 0.5 if ey is None else ey + (0.5 - (cfg["olhos_y"] if sy is None else sy)) / s
    return limitar(s, fx - (sx - 0.5) / s, cy)


# ---- geometria e rosto -----------------------------------------------------------------------------------------
def _foco_centro(focos, i):
    lista = sorted(focos, key=lambda f: f["frame"])
    if len(lista) == 1 or i <= lista[0]["frame"]:
        return lista[0]["x"]
    for a, b in zip(lista, lista[1:]):
        if i < b["frame"]:
            return a["x"] + (b["x"] - a["x"]) * _cubica((i - a["frame"]) / (b["frame"] - a["frame"]))
    return lista[-1]["x"]


def _cubica(t):  # Easing.inOut(Easing.cubic) do Reenquadro.tsx
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def projetar(W, H, sw, sh, focos):
    """(nx, ny, frame_local) na fonte (0 a 1) -> (x, y) no quadro de saída (0 a 1), igual ao cover / ao Reenquadro."""
    if focos and H > W:  # Reenquadro: 16:9 escalado pela altura, janela deslizante
        vw, vh = round(H * 1920 / 1080), H
        return lambda nx, ny, i: ((nx * vw - min(max(_foco_centro(focos, i) * vw - W / 2, 0), vw - W)) / W, ny)
    sc = max(W / sw, H / sh)
    vw, vh = sw * sc, sh * sc
    return lambda nx, ny, i: ((nx * vw - (vw - W) / 2) / W, (ny * vh - (vh - H) / 2) / H)


def suavizar(v, j=4):
    return [sum(v[max(0, i - j): i + j + 1]) / len(v[max(0, i - j): i + j + 1]) for i in range(len(v))]


def rosto_do_track(track, W, H, fps, d, focos=None):
    """Track do track_rosto.py (pixels da fonte) -> {fx, fy, ey: listas por frame local, med: (fx, fy, ey)} no quadro de saída."""
    pts = track.get("track", [])
    if not pts or not any(p.get("ok") for p in pts):
        return None
    sw, sh, tfps = track["width"], track["height"], track.get("fps") or fps
    proj = projetar(W, H, sw, sh, focos)
    ok = [i for i, p in enumerate(pts) if p.get("ok")]
    fx, fy, ey, fh = [], [], [], []
    for i in range(d):
        k = min(len(pts) - 1, int(round(i * tfps / fps)))
        p = pts[k] if pts[k].get("ok") else pts[min(ok, key=lambda j: abs(j - k))]
        anc = p.get("ancoras") or {}
        eyes = ((anc["olho_e"][1] + anc["olho_d"][1]) / 2) if "olho_e" in anc and "olho_d" in anc else p["y"] + 0.38 * p["h"]
        x, y = proj((p["x"] + p["w"] / 2) / sw, (p["y"] + p["h"] / 2) / sh, i)
        _, e = proj(0.5, eyes / sh, i)
        _, y1 = proj(0.5, p["y"] / sh, i)
        _, y2 = proj(0.5, (p["y"] + p["h"]) / sh, i)
        fx.append(min(1, max(0, x))), fy.append(min(1, max(0, y))), ey.append(min(1, max(0, e))), fh.append(max(0.0, y2 - y1))
    return {"fx": suavizar(fx), "fy": suavizar(fy), "ey": suavizar(ey), "fh": suavizar(fh),
            "med": (statistics.median(fx), statistics.median(fy), statistics.median(ey))}


def rostos_por_track(projeto, edl, avisos):
    """Roda track_rosto.py (video-vfx) em cada trecho, no proxy quando existe; cache em gerado/vfx (o próprio script)."""
    skills = os.path.dirname(os.path.dirname(AQUI))
    script = os.path.join(skills, "video-vfx", "scripts", "track_rosto.py")
    if not os.path.isfile(script):
        avisos.append("sem rosto: video-vfx/scripts/track_rosto.py não encontrado (instale a skill video-vfx); usei o centro do quadro")
        return {}
    fps, W, H, saida = edl["fps"], edl["largura"], edl["altura"], {}
    for t, a, b, _ in _trechos(edl):
        f = edl["fontes"][t["fonte"]]
        arq = os.path.join(projeto, f.get("proxy") or f["arquivo"])
        ini = meio_para_cima(t["inicio_ms"] * fps / 1000.0) / fps
        cmd = [sys.executable, script, "%s#%.3f-%.3f" % (arq, ini, ini + (b - a) / fps), "--modo", "rosto",
               "--projeto", projeto, "--plano", "cam_" + t["id"]]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        m = re.search(r"(?:ok:|Já existe \(mesma entrada\):) (.+?)(?: \(\d+ quadros.*)?$", r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")
        if r.returncode or not m or not os.path.isfile(m.group(1).strip()):
            avisos.append("sem rosto no trecho %s (track_rosto falhou: %s); usei o centro do quadro" %
                          (t["id"], (r.stderr.strip().splitlines() or ["sem mensagem"])[-1][:140]))
            continue
        ros = rosto_do_track(C.ler_json(m.group(1).strip()), W, H, fps, b - a, t.get("focos"))
        if ros:
            saida[t["id"]] = ros
        else:
            avisos.append("nenhum rosto detectado no trecho %s; usei o centro do quadro" % t["id"])
    return saida


def _trechos(edl):
    """[(trecho, frame inicial, frame final exclusivo, ms inicial)] pela conta de frames do edl.ts."""
    fps = edl["fps"]
    return [(t, tf["inicio"], tf["fim"], tf["inicio"] * 1000.0 / fps) for t, tf in zip(edl["trechos"], tempo.trechos_em_frames(edl))]


# ---- planejamento ----------------------------------------------------------------------------------------------
def _norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def _alinhar(c, palavras, avisos):
    """Leva o tempo do punch/zoom ao início da palavra (±0,6 s) quando o item traz `palavra`."""
    alvo, ms = _norm(c.get("palavra") or ""), c["ms"]
    if not alvo or not palavras:
        return ms
    ach = [p["inicio_ms"] for f in palavras.get("falas", []) for p in f["palavras"]
           if _norm(p["texto"]) == alvo and abs(p["inicio_ms"] - ms) <= 600]
    if not ach:
        avisos.append("%s: palavra '%s' não achada perto de %d ms em palavras.json; mantive o tempo do mapa" % (c["id"], c["palavra"], ms))
        return ms
    return min(ach, key=lambda x: abs(x - ms))


def avaliar(segs, f):
    """Estado (escala, cx, cy) no frame f de uma lista de trechos de curva (f0, f1, de, para, curva)."""
    s = next((x for x in segs if x[0] <= f < x[1]), None)
    if s is None:
        s, f = segs[-1], segs[-1][1]
    f0, f1, de, para = s[:4]
    return mix(de, para(f) if callable(para) else para, s[4]((f - f0) / max(1, f1 - f0)))


def _c(nome):
    return lambda u: curva(nome, u)


def planejar(edl, mapa, palavras, rostos, cfg=None):
    """Devolve o dicionário do camera.json (sem validar). `rostos`: {id do trecho: rosto_do_track(...)}."""
    cfg = {**CFG, **(cfg or {})}
    fps, W, H = edl["fps"], edl["largura"], edl["altura"]
    TR = _trechos(edl)
    N = TR[-1][2]
    fr = lambda ms: int(meio_para_cima(ms * fps / 1000.0))  # noqa: E731
    sec = lambda x: max(1, int(round(x * fps)))  # noqa: E731
    avisos, eventos, movs_json, trechos_json = [], [], [], []
    itens = [{**i, "f0": fr(i["inicio_ms"]), "f1": fr(i["fim_ms"])} for i in (mapa or {}).get("itens", [])]
    esconde = [(i["f0"], i["f1"]) for i in itens if i["formato"] == "tela-cheia"]
    cams, saltos = [], []  # saltos: janelas em que o salto brusco é o efeito (foco)
    for c in (mapa or {}).get("camera", []):
        c = {**c, "ms": _alinhar(c, palavras, avisos)}
        c["f0"], c["f1"] = fr(c["ms"]), fr(c.get("fim_ms", c["ms"]))
        oculto = next((e for e in esconde if c["f0"] < e[1] and max(c["f1"], c["f0"] + 1) > e[0]), None)
        if oculto:
            avisos.append("%s (%s) cai sob tela-cheia: ignorado, a câmera não aparece ali" % (c["id"], c["tipo"]))
        else:
            cams.append(c)
    for it in itens:  # `saida` só vale se o item termina num corte (a chegada parte do corte)
        if it.get("saida") in ("cima", "baixo", "esq", "dir") and not any(abs(it["f1"] - a) <= cfg["tol_corte_f"] for _, a, _, _ in TR[1:]):
            avisos.append("%s: saida=%s mas o item não termina num corte (frame %d): sem chegada da câmera" % (it["id"], it["saida"], it["f1"]))
    M, S, CX, CY, Tipo = [None] * N, [1.0] * N, [0.5] * N, [0.5] * N, [None] * N
    ROSTO = [None] * N  # rosto por quadro no material (antes da câmera): legenda e objetos presos ao rosto (video-motion)
    for t, a, b, _ in TR:
        r = rostos.get(t["id"])
        if r and r.get("fh"):
            for i in range(b - a):
                ROSTO[a + i] = [round(r["fx"][i], 4), round(r["fy"][i], 4), round(r["fh"][i], 4)]
    sem_rosto, limitados = [], {}
    pe = prev_plano = prev_fonte = None
    for k, (t, a, b, pos) in enumerate(TR):
        d, ros = b - a, rostos.get(t["id"])
        face = ros["med"] if ros else None
        if not ros:
            sem_rosto.append(t["id"])
        plano = "aberto" if k == 0 or t["fonte"] != prev_fonte else max(
            ("aberto", "fechado"), key=lambda p: (round(abs(math.log(cfg[p] / pe)), 6), p != prev_plano))
        base = enquadrar(cfg[plano], face, cfg=cfg)
        p = min(cfg["deriva_max"], max(cfg["deriva_min"], cfg["deriva_por_s"] * d / fps))
        der = lambda f, a=a, d=d, p=p: 1 + p * (f - a) / max(1, d - 1)  # noqa: E731
        cur, cand, tol = base, [], cfg["tol_corte_f"]

        def lat(it):
            return enquadrar(cfg["lateral"], face, 2 / 3 if it["formato"] == "lateral-esq" else 1 / 3, cfg=cfg)

        def mv(id, tipo, prio, occ, build, ev=None):
            cand.append({"id": id, "tipo": tipo, "prio": prio, "occ": occ, "build": build, "ev": ev})

        for it in itens:
            fmt = it["formato"]
            if it.get("saida") in ("cima", "baixo", "esq", "dir") and k > 0 and abs(it["f1"] - a) <= tol:
                arr, dd = sec(cfg["chegada_s"]), cfg["chegada_desloc"]
                dx, dy = {"cima": (0, dd), "baixo": (0, -dd), "esq": (dd, 0), "dir": (-dd, 0)}[it["saida"]]
                mv(it["id"] + "-chegada", "chegada", 0, (a, min(b, a + arr)),
                   lambda at, arr=arr, dx=dx, dy=dy, a=a: [(a, a + arr, limitar(at[0] * cfg["chegada_escala"], at[1] + dx, at[2] + dy), at, _c("expo.out"), "expo.out")],
                   ("chegada", a, "forte"))
            if fmt.startswith("lateral") and it["f0"] < b and it["f1"] > a:
                L, ap = lat(it), sec(cfg["lateral_antes_s"])
                if it["f0"] - a < ap:
                    cur = L  # não cabe a aproximação inteira neste trecho: o corte esconde a chegada ao terço
                elif it["f0"] < b - tol:
                    mv(it["id"], "lateral", 1, (max(a, it["f0"] - ap), it["f0"]),
                       lambda at, L=L, f0=it["f0"], ap=ap: [(f0 - ap, f0, at, L, _c("power2.inOut"), "power2.inOut")])
                if a < it["f1"] < b - tol:
                    vo = sec(cfg["lateral_volta_s"])
                    mv(it["id"] + "-volta", "lateral", 1, (it["f1"], min(b, it["f1"] + vo)),
                       lambda at, f1=it["f1"], vo=vo, base=base: [(f1, f1 + vo, at, base, _c("power2.inOut"), "power2.inOut")])
            if k < len(TR) - 1 and abs(it["f0"] - b) <= tol:
                acc, pct = sec(cfg["entrada_s"]), ENTRADA_PCT.get(fmt, 0.12)

                def build_en(at, b=b, acc=acc, pct=pct):
                    s2 = min(cfg["escala_max"], at[0] * (1 + pct))
                    f2 = enquadrar(s2, face, cfg=cfg)
                    return [(b - acc, b, at, (s2, at[1] + 0.5 * (f2[1] - at[1]), at[2] + 0.5 * (f2[2] - at[2])), _c("power4.in"), "power4.in")]
                mv(it["id"] + "-entrada", "entrada", 3, (max(a, b - acc), b), build_en, ("rampa", b, "forte" if pct >= 0.14 else "media" if pct >= 0.1 else "leve"))
        for c in cams:
            f0, f1 = c["f0"], c["f1"]
            if c["tipo"] == "punch" and a <= f0 < b:
                rise, sett, rel = sec(cfg["punch_sobe_s"]), sec(cfg["punch_assenta_s"]), sec(cfg["punch_solta_s"])
                fim = max(f1, f0 + sett)

                def build_pu(at, f0=f0, rise=rise, sett=sett, rel=rel, fim=fim):
                    tg = min(at[0] * (1 + cfg["punch_pct"]), cfg["escala_max"] / (1 + cfg["punch_sobe"]))
                    tgt, pk = (max(tg, at[0]), at[1], at[2]), (max(tg, at[0]) * (1 + cfg["punch_sobe"]), at[1], at[2])
                    return [(f0 - rise, f0, at, pk, _c("power2.out"), "power2.out"), (f0, f0 + sett, pk, tgt, _c("power2.out"), "power2.out"),
                            (f0 + sett, fim, tgt, tgt, _c("linear"), "linear"), (fim, fim + rel, tgt, at, _c("power2.inOut"), "power2.inOut")]
                mv(c["id"], "punch", 2, (max(a, f0 - rise), min(b, fim + rel)), build_pu, ("punch", f0, "forte" if cfg["punch_pct"] >= 0.15 else "media"))
            elif c["tipo"] == "foco" and a <= f0 < b:
                # zoom seco num ponto (HUD, contador, item): entra e sai em 2 quadros, segura até fim_ms; o salto é o efeito
                fim = min(b, max(f1, f0 + sec(1.0)))
                alvo, esc = c.get("alvo") or [0.5, 0.5], min(cfg["escala_max"] * 2.5, float(c.get("escala", 2.5)))
                ent = max(2, min(fim - f0 - 1, sec(float(c.get("entrada", 0)) or 0.01)))  # 2 quadros = seco; 0,3–1 s = zoom rápido até o alvo
                if sec(float(c.get("entrada", 0)) or 0.01) >= fim - f0 - 1 > 2:
                    avisos.append("%s: entrada do foco ocupa o foco inteiro (aumente fim_ms): o zoom quase não segura" % c["id"])

                def build_fo(at, f0=f0, fim=fim, alvo=alvo, esc=esc, ent=ent):
                    tgt = limitar(esc, float(alvo[0]), float(alvo[1]))
                    saltos.extend([(f0, f0 + min(ent, 6) + 1), (fim, fim + 3)])  # só quando o foco entra de fato (pode perder para outro movimento)
                    return [(f0, f0 + ent, at, tgt, _c("power3.out"), "power3.out"), (f0 + ent, fim, tgt, tgt, _c("linear"), "linear"),
                            (fim, fim + 2, tgt, at, _c("power3.in"), "power3.in")]
                mv(c["id"], "foco", 2, (f0, min(b, fim + 2)), build_fo, ("punch", f0, "forte"))
            elif c["tipo"] == "zoom" and a <= f0 < b:
                L = max(3, f1 - f0)
                ini = max(a, int(round(f0 - cfg["zoom_pico"] * L / (1 - cfg["zoom_pico"]))))
                fim, u0 = min(b, ini + (f0 - ini) + L), max(0.05, (f0 - ini) / max(1, f0 - ini + L))
                mv(c["id"], "zoom", 2, (ini, fim),
                   lambda at, ini=ini, fim=fim, u0=u0: [(ini, fim, at, enquadrar(min(cfg["escala_max"], at[0] * cfg["zoom_pct"]), face, cfg=cfg),
                                                       lambda u, u0=u0: rampa(u, u0), "rampa(pico=%.2f)" % u0)],
                   ("rampa", f0, "forte"))
            elif c["tipo"] == "trava" and f0 < b and f1 > a:
                entra, rel, ini = sec(cfg["trava_entra_s"]), sec(cfg["trava_solta_s"]), max(a, f0)
                fim = min(b, f1)
                entra = min(entra, max(1, fim - ini))

                def build_tr(at, ini=ini, fim=fim, f1=f1, entra=entra, rel=rel, f0=f0):
                    st = min(cfg["escala_max"], max(at[0], cfg["trava_min"]))
                    sx = 0.5
                    if ros and f0 >= a:
                        sx = 0.5 + at[0] * der(ini) * (ros["fx"][ini - a] - at[1])
                    if ros:
                        lock = lambda f: (st, ros["fx"][min(d - 1, f - a)] - (sx - 0.5) / (st * der(f)),  # noqa: E731
                                          ros["ey"][min(d - 1, f - a)] + (0.5 - cfg["olhos_y"]) / (st * der(f)))
                    else:
                        lock = lambda f: (st, 0.5, 0.5)  # noqa: E731
                    segs = []
                    if f0 >= a:
                        segs.append((ini, ini + entra, at, lock, _c("power2.out"), "power2.out"))
                    segs.append((ini + entra if f0 >= a else ini, fim, at, lock, lambda u: 1.0, "segue o rosto"))
                    if f1 < b:
                        segs.append((fim, fim + rel, lock(fim), at, _c("power2.inOut"), "power2.inOut"))
                    return segs
                mv(c["id"], "trava", 2, (ini, min(b, fim + (rel if f1 < b else 0))), build_tr, ("trava", ini, "media") if f0 >= a else None)
        aceitos = []
        for m in sorted(cand, key=lambda m: (m["prio"], m["occ"][0])):
            o0, o1 = m["occ"]
            bate = next((x for x in aceitos if o0 < x["occ"][1] and x["occ"][0] < o1), None)
            if o1 <= o0:
                continue
            if bate:
                avisos.append("%s (%s) sobrepõe %s no tempo: ignorado (dois movimentos na mesma propriedade brigam)" % (m["id"], m["tipo"], bate["id"]))
            else:
                aceitos.append(m)
        ptr = a
        for m in sorted(aceitos, key=lambda m: m["occ"][0]):
            o0, o1 = m["occ"]
            for f in range(ptr, o0):
                M[f] = cur
            segs = m["build"](cur)
            for f in range(o0, o1):
                M[f], Tipo[f] = avaliar(segs, f), m["tipo"]
            movs_json.append({"id": m["id"], "tipo": m["tipo"], "inicio_frame": o0, "fim_frame": o1, "curva": segs[0][5],
                              "de": [round(x, 4) for x in avaliar(segs, o0)], "para": [round(x, 4) for x in avaliar(segs, o1)]})
            if m["ev"]:
                eventos.append({"id": m["id"], "ms": int(round(m["ev"][1] * 1000 / fps)), "tipo": m["ev"][0], "forca": m["ev"][2]})
            cur, ptr = avaliar(segs, o1), o1
        for f in range(ptr, b):
            M[f] = cur
        for f in range(a, b):
            s0, cx0, cy0 = M[f]
            S[f], CX[f], CY[f] = limitar(s0 * der(f), cx0, cy0)
            if abs(CX[f] - cx0) > 0.01 or abs(CY[f] - cy0) > 0.01:
                limitados[Tipo[f] or "base"] = limitados.get(Tipo[f] or "base", 0) + 1
        if k > 0 and abs(math.log(S[a] / pe)) >= cfg["corte_min"]:
            dl = abs(math.log(S[a] / pe))
            eventos.append({"id": "alt%02d" % k, "ms": int(round(a * 1000 / fps)), "tipo": "alternancia", "forca": "forte" if dl >= 0.2 else "media" if dl >= 0.1 else "leve"})
        trechos_json.append({"id": t["id"], "fonte": t["fonte"], "inicio_frame": a, "fim_frame": b, "plano": plano,
                             "escala_base": cfg[plano], "deriva": round(p, 4)})
        pe, prev_plano, prev_fonte = S[b - 1], plano, t["fonte"]
    avisos += _olhos(TR, rostos, S, CY, Tipo, cfg)
    if sem_rosto:
        avisos.append("sem rosto em %d de %d trecho(s) (%s): centro do quadro, olhos a 35%% não conferidos" % (len(sem_rosto), len(TR), ", ".join(sem_rosto[:8])))
    for tp, n in limitados.items():
        avisos.append("%d quadro(s) de '%s' com o enquadramento ideal limitado pela margem da escala (rosto perto da borda)" % (n, tp))
    return {"versao": 1, "fps": fps, "largura": W, "altura": H, "duracao_frames": N,
            "quadros": [[round(S[f], 4), round(CX[f], 5), round(CY[f], 5)] for f in range(N)],
            "rosto": ROSTO if any(ROSTO) else None,
            "trechos": trechos_json, "movimentos": movs_json, "escondido": [list(e) for e in esconde] + [list(e) for e in saltos],
            "eventos": sorted(eventos, key=lambda e: e["ms"]), "avisos": avisos}


# ---- checagens -------------------------------------------------------------------------------------------------
def _olhos(TR, rostos, S, CY, Tipo, cfg):
    """Nos quadros em repouso com plano fechado (escala >= 1,1) os olhos ficam a ~35% da altura da tela."""
    fora, tot, ex = 0, 0, None
    for t, a, b, _ in TR:
        r = rostos.get(t["id"])
        for f in range(a, b if r else a):
            if Tipo[f] is None and S[f] >= 1.1:
                y = 0.5 + S[f] * (r["ey"][f - a] - CY[f])
                tot += 1
                if abs(y - cfg["olhos_y"]) > cfg["olhos_tol"]:
                    fora, ex = fora + 1, ex or (t["id"], f, y)
    if tot and fora / tot > 0.05:
        return ["olhos fora de ~%d%% da altura em %d de %d quadros de plano fechado (ex.: %s, frame %d, %.0f%%): confira o still" %
                (cfg["olhos_y"] * 100, fora, tot, ex[0], ex[1], ex[2] * 100)]
    return []


def checar_quadros(cam, cfg=None):
    """(erros, avisos) de um camera.json: borda, salto de escala/posição, sobreposição, corte com pouca mudança."""
    cfg = {**CFG, **(cfg or {})}
    q, erros, avisos = cam["quadros"], [], []
    if len(q) != cam["duracao_frames"]:
        return ["quadros (%d) != duracao_frames (%d)" % (len(q), cam["duracao_frames"])], []
    if any(len(x) != 3 or not all(math.isfinite(v) for v in x) or x[0] < 1 for x in q):
        return ["quadro inválido: esperado [escala >= 1, cx, cy] finitos"], []
    for f, (s, cx, cy) in enumerate(q):
        m = margem(s) + 1e-4
        if abs(cx - 0.5) > m or abs(cy - 0.5) > m:
            erros.append("mostra a borda do quadro no frame %d (escala %.3f, cx %.3f, cy %.3f)" % (f, s, cx, cy))
            break
    iniciais = {t["inicio_frame"] for t in cam["trechos"]}
    oculto = lambda f: any(e[0] <= f < e[1] for e in cam.get("escondido", []))  # noqa: E731
    for f in range(1, len(q)):
        if f in iniciais or oculto(f) or oculto(f - 1):
            continue
        ds, dp = abs(q[f][0] / q[f - 1][0] - 1), max(abs(q[f][1] - q[f - 1][1]), abs(q[f][2] - q[f - 1][2]))
        if ds > cfg["salto_max"] or dp > 0.06:
            erros.append("salto no meio do trecho no frame %d (escala %.0f%%, posição %.0f%% num quadro): só no corte ou sob tela-cheia" % (f, ds * 100, dp * 100))
            break
    mv = sorted(cam.get("movimentos", []), key=lambda m: m["inicio_frame"])
    for x, y in zip(mv, mv[1:]):
        if y["inicio_frame"] < x["fim_frame"]:
            erros.append("movimentos %s e %s se sobrepõem na mesma propriedade (frames %d-%d)" % (x["id"], y["id"], y["inicio_frame"], x["fim_frame"]))
    for k, t in enumerate(cam["trechos"][1:], 1):
        a, ant = t["inicio_frame"], cam["trechos"][k - 1]
        dl = abs(q[a][0] / q[a - 1][0] - 1)
        if t["fonte"] == ant["fonte"] and dl < cfg["corte_min"]:
            avisos.append("corte em %s (frame %d) muda o plano só %.1f%%: o jump cut fica à mostra (mín. %.0f%%)" % (t["id"], a, dl * 100, cfg["corte_min"] * 100))
    foco = lambda f: any(m.get("tipo") == "foco" and m["inicio_frame"] <= f < m["fim_frame"] for m in cam.get("movimentos", []))  # noqa: E731
    if any(x[0] > cfg["escala_max"] + 1e-6 and not foco(f) for f, x in enumerate(q)):  # o foco no HUD é zoom grande de propósito
        avisos.append("escala acima de %.2f: a imagem perde nitidez" % cfg["escala_max"])
    return erros, avisos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--edl", default="plano/edl.json"), ap.add_argument("--mapa", default="plano/mapa.json")
    ap.add_argument("--palavras", default="audio/palavras.json"), ap.add_argument("--saida", default="plano/camera.json")
    ap.add_argument("--sem-rosto", action="store_true", help="não roda o detector: centro do quadro (teste)")
    ap.add_argument("--validar", action="store_true", help="só confere o camera.json existente")
    for k, v in (("aberto", CFG["aberto"]), ("fechado", CFG["fechado"]), ("lateral", CFG["lateral"])):
        ap.add_argument("--" + k, type=float, default=v, help="escala (padrão %.2f)" % v)
    a = ap.parse_args()
    j = lambda p: os.path.join(a.projeto, p)  # noqa: E731
    cfg = {k: getattr(a, k) for k in ("aberto", "fechado", "lateral")}
    if a.validar:
        cam = C.ler_json(j(a.saida))
        erros, avisos = checar_quadros(cam, cfg)
    else:
        if not os.path.isfile(j(a.edl)):
            sys.exit("ERRO: sem %s (rode montar_edl.py antes)." % a.edl)
        edl = C.ler_json(j(a.edl))
        mapa = C.ler_json(j(a.mapa)) if os.path.isfile(j(a.mapa)) else None
        if mapa and mapa.get("edl_duracao_ms") is not None and abs(mapa["edl_duracao_ms"] - edl.get("duracao_ms", 0)) > 1:
            sys.exit("ERRO: " + "o corte (plano/edl.json) mudou depois do mapa: retemporize o mapa (mapa.py falas) e grave edl_duracao_ms de novo")
        palavras = C.ler_json(j(a.palavras)) if os.path.isfile(j(a.palavras)) else None
        pre = []
        rostos = {} if a.sem_rosto else rostos_por_track(os.path.abspath(a.projeto), edl, pre)
        cam = planejar(edl, mapa, palavras, rostos, cfg)
        cam["avisos"] = pre + cam["avisos"]
        erros, av2 = checar_quadros(cam, cfg)
        cam["avisos"] += av2
        avisos = cam["avisos"]
        if not mapa:
            avisos.append("sem plano/mapa.json: só a base automática (alternância e aproximação lenta)")
        if not erros:
            C.gravar_json(j(a.saida), cam)
    for e in erros:
        print("ERRO:", e)
    for w in avisos:
        print("aviso:", w)
    if erros:
        sys.exit(1)
    if not a.validar:
        print("%s: %d quadros, %d movimentos, %d eventos para o som" % (a.saida, cam["duracao_frames"], len(cam["movimentos"]), len(cam["eventos"])))


if __name__ == "__main__":
    main()
