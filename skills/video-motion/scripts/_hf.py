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
            lay = layout_edl(ctx)
            vids, extra = {"": [], "c": [], "f": []}, {"": "", "c": "", "f": ""}
            if lay["tipo"] == "dividido":
                extra = {"": recorte_css(lay["jogo"]), "c": recorte_css(lay["cam"]), "f": ""}
            elif lay["tipo"] == "desfocado":
                extra = {"": ' style="object-fit:contain"', "c": "", "f": ' style="filter:blur(%dpx) brightness(.55);transform:scale(1.15)"' % round(40 * ctx["W"] / 1080)}
            camadas = {"cheio": [""], "dividido": ["", "c"], "desfocado": ["", "f"]}[lay["tipo"]]
            for t in tl["trechos"]:
                f = ctx["edl"]["fontes"][t["fonte"]]
                src = f.get("proxy") or f["arquivo"]
                dur = t["dur"] + (p["T"] if t is tl["trechos"][-1] else 0)
                for c in camadas:  # mesma fonte, mesmo tempo: só o recorte muda (câmera do rosto, jogo, fundo desfocado)
                    vids[c].append('<video id="v-%s-%s%s" class="mat" src="%s" data-start="%s" data-duration="%s" data-media-start="%s" data-track-index="0" muted playsinline%s></video>'
                                   % (pid, t["id"], "-" + c if c else "", html.escape(src), seg(ini + t["inicio"], fps), seg(dur, fps), seg(t["fonte_inicio"], fps), extra[c]))
            cena = '<div class="cena" id="cena" style="position:absolute;inset:0;z-index:5"></div>' if not ctx.get("tem_cena") else ""
            ctx["tem_cena"] = True  # objetos "na cena" e legenda ao lado do rosto moram aqui: andam com a câmera
            corpo = '<div class="cam" id="cam-%s">%s%s</div>' % (pid, "".join(vids[""]), cena)
            if lay["tipo"] == "dividido":  # rosto em cima, jogo embaixo; a câmera (punch) mexe só no jogo
                hc, fio = lay["altura_cam"], max(2, round(4 * ctx["W"] / 1080))
                corpo = ('<div class="painel" style="top:0;height:%dpx">%s</div><div class="painel" style="top:%dpx;height:%dpx">%s</div>'
                         '<div style="position:absolute;left:0;right:0;top:%dpx;height:%dpx;background:var(--destaque);z-index:2"></div>'
                         % (hc, "".join(vids["c"]), hc, ctx["H"] - hc, corpo, hc - fio // 2, fio))
            elif lay["tipo"] == "desfocado":
                corpo = '<div class="painel" style="top:0;height:100%%">%s</div>%s' % ("".join(vids["f"]), corpo)
            if cena:  # Encolhe e Efeito têm cada um a sua camada (um dono por propriedade; a transição mexe no .plano)
                corpo = '<div id="fx-enc" style="position:absolute;inset:0"><div id="fx-ef" style="position:absolute;inset:0">%s</div></div>' % corpo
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


def layout_edl(ctx):
    """`layout` do edl.json (video-gameplay): cheio (padrão), dividido (câmera do rosto em cima, jogo embaixo) ou desfocado
    (jogo inteiro no centro sobre ele mesmo desfocado). Retângulos em frações da fonte, já na proporção do painel."""
    lay = dict((ctx["edl"] or {}).get("layout") or {})
    lay.setdefault("tipo", "cheio")
    if lay["tipo"] not in ("cheio", "dividido", "desfocado"):
        sys.exit("erro: edl.json layout.tipo '%s' (use cheio, dividido ou desfocado)" % lay["tipo"])
    if lay["tipo"] == "dividido":
        if not (lay.get("cam") and lay.get("jogo")):
            sys.exit("erro: layout dividido sem os retângulos cam e jogo (rode video-gameplay/scripts/layout.py)")
        lay["altura_cam"] = round(ctx["H"] * float(lay.get("proporcao", 0.4)))
    return lay


def recorte_css(r):
    """Mostra só o retângulo [x, y, w, h] (frações da fonte) da fonte inteira dentro do painel."""
    x, y, w, h = (float(v) for v in r)
    return ' style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;object-fit:fill"' % (-x / w * 100, -y / h * 100, 100 / w, 100 / h)


def camera(ctx):
    cam, alvo = ctx["camera"], ctx.get("cam_plano")
    if not (cam and alvo):
        return []
    pid, ini = alvo
    q = [[round(e, 5), round(x, 5), round(y, 5)] for e, x, y in cam["quadros"]]
    fps = ctx["fps"]
    return ["""const CAM = %s, camEl = document.getElementById("cam-%s"), CAM0 = %d;
          const cw = camEl.offsetWidth || W, ch = camEl.offsetHeight || H;  // o painel do jogo no layout dividido; senão o quadro todo
          const aplicaCam = (f) => { const [e, cx, cy] = CAM[Math.min(Math.max(f - CAM0, 0), CAM.length - 1)];
            camEl.style.transform = `translate(${cw / 2}px, ${ch / 2}px) scale(${e}) translate(${-cx * cw}px, ${-cy * ch}px)`; };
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
        anc = "rosto" if (it.get("ancora") == "rosto" or it.get("componente") == "Credito") and ctx.get("tem_cena") else None  # o Credito sempre segue o rosto
        if it.get("componente") == "Print":
            it = dict(it, dados=dict(it.get("dados") or {}, **tamanho_imagem(ctx, it)))
        itens.append({"id": it["id"], "formato": it["formato"], "componente": it.get("componente"), "saida": it.get("saida", "corte"),
                      "dados": it.get("dados") or {}, "na_cena": bool(it.get("na_cena") or anc) and bool(ctx.get("tem_cena")), "ancora": anc,
                      "ini": t(it["inicio_ms"]), "fim": t(it["fim_ms"]), "palavras": ws[:ult + 1] if ult >= 0 else ws,
                      "gatilhos": [{"palavra": x.get("palavra", ""), "t": t(x["ms"])} for x in gs]})
        c = it.get("componente") or ""
        if c.startswith("hf:"):  # bloco pronto do catálogo: sub-composição no tempo do item, fora do mapa.js
            itens.pop()
            out_h.append(pronto(ctx, "hf-" + it["id"], c[3:], t(it["inicio_ms"]), t(it["fim_ms"]) - t(it["inicio_ms"]), it.get("variaveis")))
            ctx["prontos"].append(it["id"])
        elif c in DO_MOTOR:
            if c == "Onda":
                ctx["onda"] = True
            if c == "Encolhe" and not ctx.get("tem_cena"):
                ctx["avisos"].append("%s: Encolhe precisa do plano gravado (EDL); não faz nada" % it["id"])
        elif c:
            proprios.append(c)
    ctx["sem_legenda_ms"] = [(it["inicio_ms"], it["fim_ms"]) for it in m["itens"] if it["formato"] == "enfase"]
    out_h.append('<div id="mapa" style="position:absolute;inset:0;z-index:40;pointer-events:none"></div><script src="assets/mapa.js"></script><script src="assets/youtube.js"></script>')
    pre = ["window.NIVEIS = %s;" % json.dumps(niveis_audio(ctx))] if ctx.get("onda") else []
    if any(it.get("ancora") == "rosto" or it.get("componente") == "Credito" for it in m["itens"]):
        ro = rosto_preenchido(ctx) if rosto_usavel(ctx, "item preso ao rosto / Credito") else None
        if ro:  # rosto por quadro, em px do material (antes da câmera): itens presos ao rosto e o Credito
            pre.append("window.ROSTO = %s; window.ROSTO0 = %d;" % (json.dumps([[round(r[0] * ctx["W"], 1), round(r[1] * ctx["H"], 1), round(r[2] * ctx["H"], 1)] for r in ro], separators=(",", ":")), ctx["cam_plano"][1]))
        else:
            ctx["avisos"].append("item preso ao rosto ou Credito sem rosto no camera.json (rode camera.py com o rosto): fica parado")
    for c in dict.fromkeys(proprios):
        out_h.append('<script src="mapa/%s.js"></script>' % c)
    return pre + ["const ITENS = %s;" % json.dumps(itens, ensure_ascii=False),
            "%s ITENS.forEach((it) => { if (it.componente && !window[it.componente]) throw new Error('mapa: componente ' + it.componente + ' não carregou (hf/mapa/' + it.componente + '.js)');"
            " const C = (it.componente && window[it.componente]) || HFMapa.PADRAO[it.formato];"
            " if (!C) throw new Error('mapa: sem componente para ' + it.id); C(tl, it); window.__atlas.camadas.push(it.id); });"
            % "".join("window.__atlas.camadas.push(%s);" % json.dumps(x) for x in ctx["prontos"])]


def tamanho_imagem(ctx, it):
    """{_w, _h} da imagem do Print (ffprobe), para o motor posicionar destaques e câmera; imagem que falta vai para as faltas."""
    img = (it.get("dados") or {}).get("imagem")
    arq = ctx["proj"] / img if img else None
    if not (arq and arq.is_file()):
        ctx["faltando"].append("%s: imagem do Print %s" % (it["id"], img or "(sem dados.imagem)"))
        return {}
    if Path(img).parts[0] not in LIGAR:  # o navegador só vê as pastas ligadas em hf/
        ctx["faltando"].append("%s: a imagem do Print precisa estar numa destas pastas do projeto: %s" % (it["id"], ", ".join(LIGAR)))
        return {}
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(arq)],
                       capture_output=True, text=True)
    try:
        w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
        return {"_w": w, "_h": h}
    except ValueError:
        ctx["avisos"].append("%s: não li o tamanho de %s (ffprobe); o Print usa 1600x1000 e pode sair esticado" % (it["id"], img))
        return {}


DO_MOTOR = ("Pauta", "Onda", "Credito", "Print",  # componentes do mapa que já vêm em assets/hf/mapa.js e youtube.js (sem hf/mapa/<Nome>.js)
            "Contador", "Capitulo", "Conceito", "Flash", "Encolhe", "Tensao", "Tarjas", "Comentario", "Destaque", "Efeito")


def niveis_audio(ctx):
    """Nível do som (0 a 1) por quadro do vídeo, para o componente Onda: mix, senão voz editada, senão narração."""
    arq = next((ctx["proj"] / a for a in ("audio/mix.wav", "audio/voz_editada.wav", "audio/narracao.wav") if (ctx["proj"] / a).is_file()), None)
    if not arq:
        ctx["avisos"].append("Onda sem áudio (audio/mix.wav, voz_editada.wav ou narracao.wav): linha parada")
        return []
    n = max(1, round(48000 / ctx["fps"]))
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-ac", "1", "-ar", "48000", "-af",
                        "asetnsamples=n=%d:p=0,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-" % n,
                        "-f", "null", "-"], capture_output=True, text=True)
    out = []
    for m in re.finditer(r"RMS_level=(-?[\d.]+|-inf)", r.stdout):
        db = -100.0 if m.group(1) == "-inf" else float(m.group(1))
        out.append(round(min(1.0, max(0.0, (db + 45) / 35)), 2))  # fala típica −20 dB ≈ 0,7; silêncio 0
    return out


def rosto_preenchido(ctx):
    """`rosto` do camera.json por quadro, sem buracos (quadro sem rosto fica onde estava; antes do 1º, no 1º), ou None."""
    ro = ((ctx["camera"] or {}).get("rosto")) if ctx.get("cam_plano") else None
    if not (ro and any(ro)):
        return None
    ult, out = next(r for r in ro if r), []
    for r in ro:
        ult = r or ult
        out.append(ult)
    return out


def rosto_usavel(ctx, motivo):
    """O rosto do camera.json só vale para prender coisas na tela no layout cheio e sem reenquadro (focos)."""
    edl = ctx["edl"] or {}
    if (edl.get("layout") or {}).get("tipo", "cheio") != "cheio" or any(t.get("focos") for t in edl.get("trechos", [])):
        ctx["avisos"].append("%s: só no layout cheio e sem reenquadro (focos); ignorado" % motivo)
        return False
    return True


def legenda_rosto(ctx):
    """brief.legenda_posicao = "rosto": a legenda fica ao lado do rosto de quem fala, girada para ele, e anda com o rosto
    e com a câmera. Por quadro da câmera: [x, y, lado, largura, escala] já na tela (câmera aplicada e dentro da margem),
    ou None onde não há rosto (> 10 quadros) ou não cabe (a legenda volta para baixo). Precisa do `rosto` do camera.json."""
    if ctx["brief"].get("legenda_posicao") != "rosto":
        return None
    cam = ctx["camera"] or {}
    ro, q = cam.get("rosto"), cam.get("quadros") or []
    if not (ro and any(ro) and q and ctx.get("cam_plano")):
        ctx["avisos"].append("legenda ao lado do rosto pedida, mas o camera.json não tem rosto (rode camera.py com o rosto): legenda embaixo")
        return None
    if not rosto_usavel(ctx, "legenda ao lado do rosto"):
        return None
    W, H, m = ctx["W"], ctx["H"], 0.03 * ctx["W"]
    cheio, ult, buraco = [], None, 0
    for r in ro:  # buraco curto (piscada do detector) fica no lugar; longo = sem rosto
        buraco = 0 if r else buraco + 1
        ult = r or (ult if buraco <= 10 else None)
        cheio.append(r or ult)
    pede = ctx["brief"].get("legenda_lado", "auto")
    fps, base = ctx["fps"], ctx["cam_plano"][1]
    credito = [(tempo.ms2f(i["inicio_ms"], fps) - base, tempo.ms2f(i["fim_ms"], fps) - base)  # o crédito usa o lado livre: a legenda vai para o outro
               for i in (ctx["mapa"] or {}).get("itens", []) if i.get("componente") == "Credito"]
    out = [None] * len(ro)
    for t in cam.get("trechos", []):
        fr = [f for f in range(t["inicio_frame"], min(t["fim_frame"], len(ro))) if cheio[f]]
        if not fr:
            continue
        fxs = sorted(cheio[f][0] for f in fr)
        livre = {"dir": 1, "esq": -1}.get(pede) or (1 if fxs[len(fxs) // 2] < 0.5 else -1)  # o lado com mais espaço
        grupos = {}
        for f in fr:
            lado = -livre if any(a <= f < b for a, b in credito) else livre
            fx, fy, fh = cheio[f]
            e, cx, cy = q[min(f, len(q) - 1)]
            sx = (fx * W + lado * fh * H * 0.7 - cx * W) * e + W / 2
            sy = (fy * H - cy * H) * e + H / 2
            grupos.setdefault(lado, []).append((f, sx, sy, e, ((W - m - sx) if lado > 0 else (sx - m)) / e))
        for lado, tela in grupos.items():
            larg = min(W * 0.34, min(x[4] for x in tela))
            if larg < W * 0.16:  # não cabe ao lado do rosto: legenda de baixo nesses quadros
                continue
            for f, sx, sy, e, _ in tela:
                out[f] = [round(sx, 1), round(sy, 1), lado, round(larg), round(e, 4)]
    if not any(out):
        ctx["avisos"].append("legenda ao lado do rosto não coube em nenhum trecho: legenda embaixo")
        return None
    return out


def base_legenda(ctx):
    """Distância da legenda à base do quadro: ~73% da altura; no layout dividido, sobre a emenda rosto/jogo."""
    H = ctx["H"]
    lay = (ctx["edl"] or {}).get("layout") or {}
    if lay.get("tipo") == "dividido" and lay.get("legenda", "emenda") == "emenda":
        return H - round(H * float(lay.get("proporcao", 0.4))) - round(60 * ctx["W"] / 1080)
    return H - round(1400 / 1920 * H)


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
               % (base_legenda(ctx), round(880 * e), round(72 * e), 10 * e))
    js = []
    pos = legenda_rosto(ctx)
    if pos:
        css.append("#legenda.rosto{position:absolute;left:0;top:0;right:auto;width:%dpx;height:0;z-index:50}"
                   "#legenda.rosto .leg{bottom:auto;top:0;transform:translateY(-50%%);justify-content:flex-start}"
                   "#legenda.rosto .leg>div{font-size:%dpx;text-align:left}"
                   "#legenda.rosto.esq .leg{justify-content:flex-end}#legenda.rosto.esq .leg>div{text-align:right}"
                   % (round(W * 0.34), round(58 * e)))
        try:
            ang = float(ctx["brief"].get("legenda_angulo", 14))
        except (TypeError, ValueError):
            ang = 14.0
            ctx["avisos"].append("legenda_angulo inválido: usei 14")
        js.append("""const LEGP = %s, LEG0 = %d, legEl = document.getElementById("legenda");
          const poeLeg = (f) => { const p = LEGP[f - LEG0];  // fora do plano gravado ou sem rosto: legenda de baixo
            if (!p) { legEl.classList.remove("rosto", "esq"); legEl.style.transform = ""; legEl.style.width = ""; return; }
            const [x, y, lado, w, e] = p;
            legEl.classList.add("rosto"); legEl.classList.toggle("esq", lado < 0); legEl.style.width = w + "px";
            legEl.style.transformOrigin = lado > 0 ? "0 0" : "100%% 0";
            legEl.style.transform = `translate(${lado > 0 ? x : x - w}px, ${y}px) perspective(${900 * W / 1080}px) rotateY(${-lado * %s}deg) scale(${e})`; };
          const legT = { f: 0 };
          tl.to(legT, { f: %d, duration: %s, ease: "none", onUpdate: () => poeLeg(Math.round(legT.f)) }, 0);
          poeLeg(0);""" % (json.dumps(pos, separators=(",", ":")), ctx["cam_plano"][1], ang, ctx["tl"]["duracao_frames"], seg(ctx["tl"]["duracao_frames"], ctx["fps"])))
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
    for nome in ("mapa.js", "receitas.js", "youtube.js"):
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
