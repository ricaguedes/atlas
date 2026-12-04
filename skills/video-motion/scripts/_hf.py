"""Gera o projeto HyperFrames (hf/index.html) a partir dos JSON do contrato. Só monta texto; quem renderiza é o montar_hf.py.

Toda conta de frame vem do tempo.py (fonte única). O Python decide O QUÊ e QUANDO; o JS (GSAP) só desenha nos tempos dados.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
ASSETS = SKILLS / "video-motion" / "assets" / "hf"
sys.path.insert(0, str(SKILLS / "video" / "scripts"))
import tempo  # noqa: E402

PAGINA_MS, SILENCIO_MS, SOBRA_MS = 450, 350, 150  # paginação da legenda (igual à do motor Remotion)
LIGAR = ["brutos", "proxies", "audio", "gerado", "marca", "acervo", "elenco"]  # pastas do projeto vistas pelo hf/


def ler(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def seg(f, fps):
    return "%.6f" % (f / fps)


def tokens_da_marca(proj):
    """design/tokens.json do projeto > marca/tokens.json > marca do cliente ativo no estúdio."""
    est = Path(os.environ.get("ESTUDIO_DIR", Path.home() / ".config" / "estudio"))
    ativo = (est / "ativo.txt").read_text(encoding="utf-8").strip() if (est / "ativo.txt").is_file() else ""
    candidatos = [proj / "design/tokens.json", proj / "marca/tokens.json"] + ([est / "clientes" / ativo / "marca" / "tokens.json"] if ativo else [])
    return next((t for t in candidatos if t.is_file()), None)


def tema_css(proj, avisos):
    """Fontes (fontes.css), variáveis (tokens.css) e cores do vídeo (video.css) que o tokens.py gera; sem tokens: avisa."""
    tok = tokens_da_marca(proj)
    if not tok:
        avisos.append("sem tokens da marca (design/tokens.json, marca/tokens.json ou cliente do estúdio): cores e fonte padrão")
        return ""
    saida = proj / "hf" / ".tema"
    r = subprocess.run([sys.executable, str(SKILLS / "design/scripts/tokens.py"), str(tok), "--saida", str(saida)], capture_output=True, text=True)
    partes = [(saida / n).read_text(encoding="utf-8") for n in ("fontes.css", "tokens.css", "video.css") if (saida / n).is_file()]
    if r.returncode != 0 or not (saida / "video.css").is_file():
        avisos.append("tokens.py não gerou as cores do vídeo (%s): cores padrão. %s" % (tok, (r.stderr or r.stdout)[-300:]))
    return "\n".join(partes)


def tela_html(txt):
    """texto_tela com *palavra* em destaque; linhas por '\\n'."""
    linhas = []
    for l in (txt or "").split("\n"):
        e = html.escape(l)
        linhas.append("<div>%s</div>" % re.sub(r"\*(.+?)\*", r"<b>\1</b>", e))
    return "".join(linhas)


def ligar_pastas(proj, hf):
    for nome in LIGAR:
        alvo, link = proj / nome, hf / nome
        if alvo.exists() and not os.path.lexists(link):
            if os.name == "nt":  # junction não pede administrador (mesmo jeito do criar_projeto.py)
                subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(alvo)], capture_output=True)
            else:
                link.symlink_to(Path("..") / nome)


def planos(ctx):
    """HTML e JS de cada plano: material (EDL + câmera), ia (clipe mudo), motion (texto_tela / cartela final)."""
    tl, fps, out_h, js = ctx["tl"], ctx["fps"], [], []
    shot = ctx["shot"] or {}
    por_id = {p.get("id"): p for p in shot.get("planos", [])}
    motions = [p for p in tl["planos"] if p.get("rota") == "motion"]
    ultimo_motion = motions[-1]["id"] if motions and motions[-1] is tl["planos"][-1] else None
    for i, p in enumerate(tl["planos"]):
        sp, pid = por_id.get(p["id"], {}), p["id"]
        ini, fim = p["inicio"], p["inicio"] + p["dur"] + p["T"]
        corpo = ""
        if p.get("edl") and tl["trechos"]:
            vids = []
            for t in tl["trechos"]:
                f = ctx["edl"]["fontes"][t["fonte"]]
                src = f.get("proxy") or f["arquivo"]
                dur = t["dur"] + (p["T"] if t is tl["trechos"][-1] else 0)
                vids.append('<video id="v-%s-%s" class="mat" src="%s" data-start="%s" data-duration="%s" data-media-start="%s" data-track-index="0" muted playsinline></video>'
                            % (pid, t["id"], html.escape(src), seg(ini + t["inicio"], fps), seg(dur, fps), seg(t["fonte_inicio"], fps)))
            corpo = '<div class="cam" id="cam-%s">%s</div>' % (pid, "".join(vids))
            if ctx["camera"]:
                ctx["cam_plano"] = (pid, ini)
        elif sp.get("rota") in ("ia", "material") and sp.get("midia"):
            src, _, rec = sp["midia"].partition("#")
            if not (ctx["proj"] / src).is_file():
                ctx["faltando"].append("%s: %s" % (pid, src))
            ms = float(rec.split("-")[0]) if rec else 0.0
            corpo = '<video id="v-%s" class="mat" src="%s" data-start="%s" data-duration="%s" data-media-start="%.3f" data-track-index="1" muted playsinline loop></video>' % (
                pid, html.escape(src), seg(ini, fps), seg(fim - ini, fps), ms)
        tt = sp.get("texto_tela")
        if pid == ultimo_motion and tt:
            logo = next((x for x in sorted((ctx["proj"] / "marca").glob("logo.*"))), None) if (ctx["proj"] / "marca").is_dir() else None
            marca = '<img src="marca/%s" style="max-width:%dpx;max-height:%dpx;object-fit:contain">' % (logo.name, ctx["W"] * 0.5, ctx["H"] * 0.12) if logo \
                else '<div style="font-size:%dpx;color:var(--marca)">%s</div>' % (ctx["W"] * 0.09, html.escape(ctx["nome"]))
            corpo += '<div class="tela" id="tx-%s" style="top:30%%;font-size:%dpx">%s%s</div>' % (pid, ctx["W"] * 0.075, marca, tela_html(tt))
            js.append('tl.fromTo("#tx-%s", {scale:1.0}, {scale:1.06, duration:%s, ease:"none", immediateRender:false}, %s);' % (pid, seg(fim - ini, fps), seg(ini, fps)))
        elif tt:
            scrim = '<div class="scrim"></div>' if sp.get("rota") != "motion" else ""
            corpo += '%s<div class="tela" id="tx-%s" style="font-size:%dpx">%s</div>' % (scrim, pid, ctx["W"] * 0.07, tela_html(tt))
            a, b = ini + p["entradaT"], max(ini + p["entradaT"] + 1, ini + p["dur"] - 11)
            js.append(entrada_texto("#tx-" + pid, ctx["perfil"], a, ctx["W"], fps))
            js.append('tl.to("#tx-%s", {opacity:0, duration:%s, ease:"expo.in"}, %s);' % (pid, seg(11, fps), seg(b, fps)))
        if sp.get("pronto"):  # bloco do catálogo ocupando o plano
            pr = sp["pronto"] if isinstance(sp["pronto"], dict) else {"nome": sp["pronto"]}
            corpo += pronto(ctx, "hf-" + pid, pr["nome"], float(seg(ini, fps)), float(seg(fim - ini, fps)), pr.get("variaveis"), z=2)
        fundo = sp.get("fundo") or (ctx["brief"].get("fundo") if sp.get("rota") == "motion" else None)
        if fundo:
            o = dict(fundo) if isinstance(fundo, dict) else {"tipo": fundo}
            o.update({"ini": float(seg(ini, fps)), "dur": float(seg(fim - ini, fps))})
            js.append('Receitas.fundo(tl, document.getElementById("pl-%s"), %s);' % (pid, json.dumps(o)))
        if (ctx["proj"] / "hf/planos" / (pid + ".js")).is_file():  # cena própria do plano (como o planos.tsx do Remotion)
            ctx["planos_proprios"].append(pid)
            js.append('window["plano_%s"](tl, document.getElementById("pl-%s"), {ini: %s, fim: %s}); window.__atlas.camadas.push("plano-%s");'
                      % (pid, pid, seg(ini, fps), seg(fim, fps), pid))
        # estado inicial no HTML (um tl.set no instante 0 não aparece no quadro 0)
        out_h.append('<div class="plano" id="pl-%s" style="z-index:%d;visibility:%s">%s</div>' % (pid, i + 1, "visible" if ini == 0 else "hidden", corpo))
        if ini:
            js.append('tl.set("#pl-%s", {visibility:"visible"}, %s);' % (pid, seg(ini, fps)))
        js.append('tl.set("#pl-%s", {visibility:"hidden"}, %s);' % (pid, seg(fim, fps)))
        prox = tl["planos"][i + 1] if i + 1 < len(tl["planos"]) else None
        if prox and p["T"]:
            js.append(transicao(p, prox, fps, ctx["W"]))
    js.append('window.__atlas.camadas.push("planos");')
    return out_h, js


def entrada_texto(sel, perfil, a, W, fps):
    """Entrada do texto na tela pelo perfil da marca: impacto (sobe e foca), luxo (lento, só foco), divertido (pop + squash)."""
    if perfil == "divertido":
        return 'Receitas.popIn(tl, document.querySelector("%s"), %s, 3); Receitas.squash(tl, document.querySelector("%s"), %s);' % (
            sel, seg(a, fps), sel, seg(a + 10, fps))
    if perfil == "luxo":
        return 'tl.fromTo("%s", {opacity:0, filter:"blur(10px)"}, {opacity:1, filter:"blur(0px)", duration:%s, ease:"power2.out", immediateRender:false}, %s);' % (
            sel, seg(24, fps), seg(a, fps))
    return 'tl.fromTo("%s", {opacity:0, y:%d, filter:"blur(12px)"}, {opacity:1, y:0, filter:"blur(0px)", duration:%s, ease:"expo.out", immediateRender:false}, %s);' % (
        sel, W * 0.03, seg(16, fps), seg(a, fps))


def transicao(p, prox, fps, W):
    """whip (slide com mola seca), zoom (zoom-through) e fade, nos T frames do tempo.py, como o motor Remotion."""
    t0, td, a, b = seg(prox["inicio"], fps), seg(p["T"], fps), "#pl-" + p["id"], "#pl-" + prox["id"]
    if p["saida"] == "whip":
        return ('tl.fromTo("%s",{x:0},{x:%d,duration:%s,ease:"expo.out",immediateRender:false},%s);'
                'tl.fromTo("%s",{x:%d},{x:0,duration:%s,ease:"expo.out",immediateRender:false},%s);' % (a, -W, td, t0, b, W, td, t0))
    if p["saida"] == "zoom":
        return ('tl.fromTo("%s",{scale:1,opacity:1},{scale:2.2,opacity:0,duration:%s,ease:"none",immediateRender:false},%s);'
                'tl.fromTo("%s",{scale:0.4545,opacity:0},{scale:1,opacity:1,duration:%s,ease:"none",immediateRender:false},%s);' % (a, td, t0, b, td, t0))
    return 'tl.fromTo("%s",{opacity:0},{opacity:1,duration:%s,ease:"none",immediateRender:false},%s);' % (b, td, t0)


def camera(ctx):
    cam, alvo = ctx["camera"], ctx.get("cam_plano")
    if not (cam and alvo):
        return []
    pid, ini = alvo
    q = [[round(e, 5), round(x, 5), round(y, 5)] for e, x, y in cam["quadros"]]
    fps = ctx["fps"]
    return ["""const CAM = %s, camEl = document.getElementById("cam-%s"), CAM0 = %d;
          const aplicaCam = (f) => { const [e, cx, cy] = CAM[Math.min(Math.max(f - CAM0, 0), CAM.length - 1)];
            camEl.style.transform = `translate(${W / 2}px, ${H / 2}px) scale(${e}) translate(${-cx * W}px, ${-cy * H}px)`; };
          const camT = { f: 0 };
          tl.to(camT, { f: %d, duration: %s, ease: "none", onUpdate: () => aplicaCam(Math.round(camT.f)) }, 0);
          aplicaCam(0); window.__atlas.camadas.push("camera");""" % (
        json.dumps(q, separators=(",", ":")), pid, ini, ctx["tl"]["duracao_frames"], seg(ctx["tl"]["duracao_frames"], fps))]


def pronto(ctx, ident, nome, ini_s, dur_s, variaveis=None, z=45):
    """Bloco ou componente do catálogo do HyperFrames (instalado com `hyperframes add <nome>`), montado como
    sub-composição no tempo pedido. Não instalado: vai para a lista de faltas com o comando que instala."""
    reg = ler(ctx["proj"] / "hf/hyperframes.json") or {}
    alvo = next((x.get("target") for x in reg.get("registryItems", []) if x.get("name") == nome), None)
    if not alvo or not (ctx["proj"] / "hf" / alvo).is_file():
        ctx["faltando"].append("%s: bloco %s não instalado (em hf/: npx --yes hyperframes@VERSAO add %s)" % (ident, nome, nome))
        return ""
    vv = " data-variable-values='%s'" % html.escape(json.dumps(variaveis, ensure_ascii=False), quote=False) if variaveis else ""
    return ('<div id="%s" data-composition-id="%s" data-composition-src="%s" data-start="%.6f" data-duration="%.6f" '
            'data-track-index="5" style="position:absolute;inset:0;z-index:%d"%s></div>' % (ident, nome, alvo, ini_s, dur_s, z, vv))


def mapa(ctx, out_h):
    m, pal, fps = ctx["mapa"], ctx["palavras"], ctx["fps"]
    if not m or not m.get("itens"):
        return []
    fala = sorted((w for f in (pal or {}).get("falas", []) for w in f["palavras"]), key=lambda w: w["inicio_ms"])
    t = lambda ms: round(tempo.ms2f(ms, fps) / fps, 6)  # noqa: E731
    itens, proprios = [], []
    for it in sorted(m["itens"], key=lambda i: i["formato"] != "tela-cheia"):
        gs = it.get("gatilhos", [])
        gat = lambda w: any(abs(x["ms"] - w["inicio_ms"]) < 120 or (norm(x.get("palavra")).split(" ")[0] == norm(w["texto"]) and abs(x["ms"] - w["inicio_ms"]) < 400) for x in gs)  # noqa: E731
        ws = [{"texto": w["texto"].strip(), "t": t(w["inicio_ms"]), "gatilho": gat(w)} for w in fala if it["inicio_ms"] <= w["inicio_ms"] < it["fim_ms"]]
        ult = max((k for k, w in enumerate(ws) if w["gatilho"]), default=-1)
        itens.append({"id": it["id"], "formato": it["formato"], "componente": it.get("componente"), "saida": it.get("saida", "corte"),
                      "ini": t(it["inicio_ms"]), "fim": t(it["fim_ms"]), "palavras": ws[:ult + 1] if ult >= 0 else ws,
                      "gatilhos": [{"palavra": x.get("palavra", ""), "t": t(x["ms"])} for x in gs]})
        c = it.get("componente") or ""
        if c.startswith("hf:"):  # bloco pronto do catálogo: sub-composição no tempo do item, fora do mapa.js
            itens.pop()
            out_h.append(pronto(ctx, "hf-" + it["id"], c[3:], t(it["inicio_ms"]), t(it["fim_ms"]) - t(it["inicio_ms"]), it.get("variaveis")))
            ctx["prontos"].append(it["id"])
        elif c:
            proprios.append(c)
    ctx["sem_legenda_ms"] = [(it["inicio_ms"], it["fim_ms"]) for it in m["itens"] if it["formato"] == "enfase"]
    out_h.append('<div id="mapa" style="position:absolute;inset:0;z-index:40;pointer-events:none"></div><script src="assets/mapa.js"></script>')
    for c in dict.fromkeys(proprios):
        out_h.append('<script src="mapa/%s.js"></script>' % c)
    return ["const ITENS = %s;" % json.dumps(itens, ensure_ascii=False),
            "%s ITENS.forEach((it) => { if (it.componente && !window[it.componente]) throw new Error('mapa: componente ' + it.componente + ' não carregou (hf/mapa/' + it.componente + '.js)');"
            " const C = (it.componente && window[it.componente]) || HFMapa.PADRAO[it.formato];"
            " if (!C) throw new Error('mapa: sem componente para ' + it.id); C(tl, it); window.__atlas.camadas.push(it.id); });"
            % "".join("window.__atlas.camadas.push(%s);" % json.dumps(x) for x in ctx["prontos"])]


def legenda(ctx, out_h, css):
    pal = ctx["palavras"]
    ws = sorted((w for f in (pal or {}).get("falas", []) for w in f["palavras"]), key=lambda w: w["inicio_ms"])
    if not ws or not ctx["com_legenda"]:
        return []
    pags, atual = [], None
    for w in ws:
        if atual is None or w["inicio_ms"] - atual[0]["inicio_ms"] >= PAGINA_MS or w["inicio_ms"] - atual[-1]["fim_ms"] > SILENCIO_MS:
            atual = []
            pags.append(atual)
        atual.append(w)
    W, H = ctx["W"], ctx["H"]
    e = W / 1080
    css.append(".leg{position:absolute;left:0;right:0;bottom:%dpx;display:flex;justify-content:center;visibility:hidden;z-index:50}"
               ".leg>div{max-width:%dpx;text-align:center;font-weight:800;font-size:%dpx;line-height:1.15;text-transform:uppercase;color:var(--texto);"
               "-webkit-text-stroke:%.1fpx var(--contorno);paint-order:stroke}.leg span{display:inline-block;margin-left:.42em}.leg span:first-child{margin-left:0}"
               % (H - round(1400 / 1920 * H), round(880 * e), round(72 * e), 10 * e))
    js = []
    out_h.append('<div id="legenda">')
    for i, p in enumerate(pags):
        out_h.append('<div class="leg" id="pg%d"><div>%s</div></div>' % (i, "".join('<span id="w%d_%d">%s</span>' % (i, k, html.escape(w["texto"].strip())) for k, w in enumerate(p))))
        ini = p[0]["inicio_ms"]
        fim = max(p[-1]["fim_ms"] + SOBRA_MS, ini + 200)
        if i + 1 < len(pags):
            fim = min(fim, pags[i + 1][0]["inicio_ms"])
        js.append('tl.set("#pg%d",{visibility:"visible"},%.4f);tl.set("#pg%d",{visibility:"hidden"},%.4f);' % (i, ini / 1000, i, fim / 1000))
        for k, w in enumerate(p):
            a, b = w["inicio_ms"] / 1000, w["fim_ms"] / 1000
            js.append('tl.set("#w%d_%d",{color:"var(--destaque)"},%.4f);tl.fromTo("#w%d_%d",{scale:.94},{scale:1.06,duration:%.4f,ease:"cubic.out",immediateRender:false},%.4f);'
                      'tl.set("#w%d_%d",{color:"var(--texto)",scale:1},%.4f);' % (i, k, a, i, k, max(0.001, min(0.14, b - a - 0.001)), a, i, k, b))
    out_h.append("</div>")
    for a, b in ctx.get("sem_legenda_ms", []):
        js.append('tl.set("#legenda",{opacity:0},%.4f);tl.set("#legenda",{opacity:1},%.4f);' % (a / 1000, b / 1000))
    js.append('window.__atlas.camadas.push("legenda");')
    return js


def gerar(proj, com_legenda=True, escala=1.0):
    """Escreve hf/index.html; devolve (caminho, camadas esperadas, timeline)."""
    proj = Path(proj).resolve()
    hf = proj / "hf"
    (hf / "assets").mkdir(parents=True, exist_ok=True)
    tl = tempo.timeline(proj)
    (proj / "plano/timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    gsap = hf / "assets/gsap.min.js"
    if not gsap.is_file():
        sys.exit("erro: falta hf/assets/gsap.min.js (crie o projeto com criar_projeto.py --motor hyperframes)")
    for nome in ("mapa.js", "receitas.js"):
        shutil.copy2(ASSETS / nome, hf / "assets" / nome)
    ligar_pastas(proj, hf)
    fps = tl["fps"]
    W = int(round((tl.get("largura") or 1080) * escala))
    H = int(round((tl.get("altura") or 1920) * escala))
    brief = ler(proj / "plano/brief.json") or {}
    ctx = {"proj": proj, "tl": tl, "fps": fps, "W": W, "H": H, "shot": ler(proj / "plano/shotlist.json"), "edl": ler(proj / "plano/edl.json"),
           "camera": ler(proj / "plano/camera.json"), "mapa": ler(proj / "plano/mapa.json"), "palavras": ler(proj / "audio/palavras.json"),
           "com_legenda": com_legenda and brief.get("legenda") not in (False, "propria"),  # false = sem; "propria" = componente do mapa faz o papel (lê a variável `legenda`)
           "nome": brief.get("marca") or brief.get("nome") or "", "faltando": [], "avisos": [],
           "brief": brief, "planos_proprios": [], "prontos": []}
    tema = tema_css(proj, ctx["avisos"])
    m = re.search(r'--video-perfil:\s*"(\w+)"', tema)
    ctx["perfil"] = brief.get("perfil") or (m.group(1) if m else "impacto")
    pl_h, pl_js = planos(ctx)
    for t in tl["trechos"]:
        f = ctx["edl"]["fontes"][t["fonte"]]
        if not (proj / (f.get("proxy") or f["arquivo"])).is_file():
            ctx["faltando"].append("EDL: %s" % (f.get("proxy") or f["arquivo"]))
    extras_h, css = ['<script src="assets/receitas.js"></script>'] + ['<script src="planos/%s.js"></script>' % x for x in ctx["planos_proprios"]], []
    js = pl_js + camera(ctx) + mapa(ctx, extras_h) + legenda(ctx, extras_h, css)
    sem_midia = [p["id"] for p in (ctx["shot"] or {}).get("planos", []) if p.get("rota") == "ia" and not p.get("midia")]
    if ctx["faltando"] or sem_midia:
        sys.exit("erro: mídia ou bloco que não existe (%s)%s" % (", ".join(dict.fromkeys(ctx["faltando"])) or "-",
                 "; planos ia sem midia: %s" % ", ".join(sem_midia) if sem_midia else ""))
    esperadas = ["planos"] + ["plano-" + x for x in ctx["planos_proprios"]] + (["camera"] if ctx.get("cam_plano") else []) + [i["id"] for i in (ctx["mapa"] or {}).get("itens", [])] \
        + (["legenda"] if ctx["com_legenda"] and ctx["palavras"] else [])
    # som = só o mix.wav; antes do mix (prévia do corte), a voz editada
    som = next((n for n in ("mix.wav", "voz_editada.wav") if (proj / "audio" / n).is_file()), None)
    audio = '<audio id="mix" src="audio/%s" data-start="0" data-duration="%s" data-track-index="9"></audio>' % (som, seg(tl["duracao_frames"], fps)) if som else ""
    t = (ASSETS / "modelo.html").read_text(encoding="utf-8")
    trocas = {"W": str(W), "H": str(H), "FPS": str(fps), "DUR": seg(tl["duracao_frames"], fps), "TEMA_CSS": tema,
              "FONTE": "var(--fonte-titulo, Inter)", "X0": str(round(60 * W / 1080)), "YT": str(round(220 * H / 1920)), "PLANOS": "\n      ".join(pl_h),
              "EXTRAS_HTML": "\n".join(extras_h), "EXTRAS_CSS": "\n".join(css), "EXTRAS_JS": "\n          ".join(js), "AUDIO": audio}
    for k, v in trocas.items():
        t = t.replace("{{%s}}" % k, v)
    (hf / "index.html").write_text(t, encoding="utf-8")
    for a in ctx["avisos"]:
        print("AVISO: " + a)
    return hf / "index.html", esperadas, tl
