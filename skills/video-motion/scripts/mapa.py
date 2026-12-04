#!/usr/bin/env python3
"""Mapa de animação (plano/mapa.json, contratos.md): a fala no tempo do vídeo final e a conferência do mapa.

Uso:
  mapa.py falas <projeto> [--palavras INI-FIM]
      uma frase por linha com o tempo do vídeo final; cada corte (troca de plano do shotlist, emenda do edl) com o tempo exato.
      --palavras 2.0-5.5 (segundos): cada palavra do trecho com o ms (para os gatilhos).
  mapa.py validar <projeto> [--antes ARQ] [--final]
      confere o mapa; código 1 se houver erro. --antes: a versão anterior (copie antes de regravar): status aprovado preservado,
      ids estáveis. --final: todo item precisa estar `feito` (antes do render final).
  mapa.py conceitos <projeto>
      linha curta com os conceitos do mapa, para `estudio.py entregue` (anti-repetição entre vídeos do mesmo cliente).

O `validar` lê (só lê) o historico.md do cliente ativo do estúdio (ESTUDIO_DIR, padrão ~/.config/estudio) e avisa conceito
parecido com um vídeo anterior. Só biblioteca padrão do Python 3.8+ (mac e Windows: nada a instalar).
"""
import argparse
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "video", "scripts"))
import tempo  # noqa: E402  linha do tempo única

FORMATOS = {"tela-cheia", "sobreposicao", "lateral-esq", "lateral-dir", "enfase"}
SAIDAS = {"corte", "cima", "baixo", "esq", "dir", "vira"}
STATUS = {"proposto", "aprovado", "feito"}
CAMERA = {"punch", "trava", "zoom", "foco"}
PADRAO = {"enfase": "Enfase", "sobreposicao": "Card", "lateral-esq": "Card", "lateral-dir": "Card", "tela-cheia": "TelaCheia"}
STORY = ("camadas", "camera", "batidas", "heroi", "vida", "saida")
PERTO_CORTE_MS = 400  # borda a menos disto de um corte deveria estar NO corte


def ler(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def arred(x):
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)  # igual ao Math.round do JS para positivos


def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def tc(ms):
    ms = max(0, int(round(ms)))
    return "%02d:%02d.%03d" % (ms // 60000, ms // 1000 % 60, ms % 1000)


def frames_edl(edl):
    """Início (frame) de cada trecho e total, pela mesma conta do edl.ts (sem deriva de arredondamento)."""
    tf = tempo.trechos_em_frames(edl)
    return [(t["id"], x["inicio"]) for t, x in zip(edl["trechos"], tf)], (tf[-1]["fim"] if tf else 0)


def linha_do_tempo(proj):
    """fps, duração (ms) e cortes [(ms, rótulo)] do vídeo final: trocas de plano (temporizar do contrato.ts) + emendas do edl."""
    shot = ler(os.path.join(proj, "plano", "shotlist.json"))
    edl = ler(os.path.join(proj, "plano", "edl.json"))
    pal = ler(os.path.join(proj, "audio", "palavras.json"))
    fps = (shot or edl or pal or {}).get("fps") or 30
    ms = lambda f: f * 1000.0 / fps
    edl_frames = frames_edl(edl) if edl and edl.get("trechos") else None
    planos = (shot or {}).get("planos") or ([{"id": "p01", "midia": "plano/edl.json"}] if edl_frames else [])
    acc, base = 0, []
    for p in planos:
        ini = p.get("inicio_frame") if p.get("inicio_frame") is not None else acc
        if p.get("duracao_frames") is not None:
            dur = p["duracao_frames"]
        elif (p.get("midia") or "") == "plano/edl.json" and edl_frames:
            dur = edl_frames[1]
        else:
            dur = arred((p.get("duracao_s_estimada") or 3) * fps)
        acc = ini + dur
        base.append((p, ini, dur))
    cortes = []
    for i, (p, ini, dur) in enumerate(base):
        if i:
            cortes.append((ms(ini), "%s→%s (%s)" % (base[i - 1][0]["id"], p["id"], base[i - 1][0].get("transicao_saida") or "corte")))
        if (p.get("midia") or "") == "plano/edl.json" and edl_frames:
            ids = edl_frames[0]
            cortes += [(ms(ini + f), "emenda %s→%s" % (ids[k - 1][0], t)) for k, (t, f) in enumerate(ids) if k]
    dur_ms = ms(base[-1][1] + base[-1][2]) if base else max([w["fim_ms"] for w in palavras(pal)] or [0])
    return fps, dur_ms, sorted(cortes), pal


def palavras(pal):
    return sorted((w for f in (pal or {}).get("falas", []) for w in f.get("palavras", [])), key=lambda w: w["inicio_ms"])


def cmd_falas(a):
    fps, dur, cortes, pal = linha_do_tempo(a.projeto)
    ws = palavras(pal)
    if not ws:
        sys.exit("sem audio/palavras.json com palavras: transcreva ou alinhe a fala antes (video-audio / video-editar)")
    if a.palavras:
        ini, fim = (float(x) * 1000 for x in a.palavras.split("-"))
        for w in ws:
            if ini <= w["inicio_ms"] <= fim:
                print("%7d  %s" % (w["inicio_ms"], w["texto"]))
        return
    print("duração %s · %s fps · %d corte(s)" % (tc(dur), fps, len(cortes)))
    pend, frase = list(cortes), []

    def solta():
        if frase:
            print("%s–%s  %s" % (tc(frase[0]["inicio_ms"]), tc(frase[-1]["fim_ms"]), " ".join(w["texto"] for w in frase)))
            del frase[:]

    for i, w in enumerate(ws):
        while pend and pend[0][0] <= w["inicio_ms"] + 1:
            solta()
            c = pend.pop(0)
            print("── corte %s  %s" % (tc(c[0]), c[1]))
        frase.append(w)
        prox = ws[i + 1] if i + 1 < len(ws) else None
        if re.search(r"[.!?…]$", w["texto"]) or not prox or prox["inicio_ms"] - w["fim_ms"] >= 600:
            solta()
    solta()
    for c in pend:
        print("── corte %s  %s" % (tc(c[0]), c[1]))


def registrados(proj):
    """Nomes em MAPA de remotion/src/motion/mapa.tsx; None se o arquivo não existe."""
    try:
        with open(os.path.join(proj, "remotion", "src", "motion", "mapa.tsx"), encoding="utf-8") as f:
            src = f.read()
    except OSError:
        return None
    m = re.search(r"export const MAPA[^=]*=\s*\{(.*?)\};", src, re.S)
    corpo = re.sub(r"//[^\n]*|/\*.*?\*/", "", m.group(1), flags=re.S) if m else ""
    return {re.split(r"\s*:", x.strip())[0].strip("'\" ") for x in corpo.split(",") if x.strip()}


def dir_estudio():
    return os.path.expanduser(os.environ.get("ESTUDIO_DIR") or os.path.join("~", ".config", "estudio"))


def historico():
    """Conceitos de vídeos anteriores do cliente ativo: linhas do historico.md com 'mapa:' (gravadas via `conceitos`)."""
    d = dir_estudio()
    try:
        with open(os.path.join(d, "ativo.txt"), encoding="utf-8") as f:
            cli = f.read().strip()
        with open(os.path.join(d, "clientes", cli, "historico.md"), encoding="utf-8") as f:
            ls = f.read().splitlines()
    except OSError:
        return []
    out = []
    for l in ls:
        if "mapa:" in l:
            data = l[2:12]
            out += [(data, c.strip()) for c in l.split("mapa:", 1)[1].split(";") if c.strip()]
    return out


def chave(texto):
    return {w for w in norm(texto).split() if len(w) >= 5}


def cmd_conceitos(a):
    m = ler(os.path.join(a.projeto, "plano", "mapa.json"))
    if not m:
        sys.exit("sem plano/mapa.json")
    itens = sorted(m.get("itens", []), key=lambda i: i.get("inicio_ms", 0))
    curto = lambda t: t if len(t) <= 60 else t[:60].rsplit(" ", 1)[0] + "…"
    print("mapa: " + "; ".join(curto((i.get("conceito") or "").replace(";", ",")) for i in itens))


def validar(proj, antes=None, final=False):
    """(erros, avisos) do plano/mapa.json do projeto."""
    E, A = [], []
    m = ler(os.path.join(proj, "plano", "mapa.json"))
    if not isinstance(m, dict):
        return ["plano/mapa.json ausente ou inválido"], A
    fps, dur, cortes, pal = linha_do_tempo(proj)
    edl = ler(os.path.join(proj, "plano", "edl.json"))
    if edl and edl.get("duracao_ms") is not None:
        if m.get("edl_duracao_ms") is None:
            E.append("edl_duracao_ms ausente: grave a duração do plano/edl.json de onde o mapa foi tirado")
        elif abs(m["edl_duracao_ms"] - edl["duracao_ms"]) > 1:
            E.append("o corte (plano/edl.json) mudou depois do mapa: retemporize o mapa (mapa.py falas) e grave edl_duracao_ms de novo")
    meio = 500.0 / fps + 1  # meio frame: "no corte"
    ws = palavras(pal)
    g_fim, fecha = m.get("gancho_fim_ms"), m.get("fechamento_ms")
    if not all(isinstance(x, (int, float)) for x in (g_fim, fecha)) or not 0 < g_fim < fecha <= dur + meio:
        E.append("gancho_fim_ms e fechamento_ms: números com 0 < gancho_fim < fechamento ≤ duração (%d ms)" % dur)
        g_fim = g_fim if isinstance(g_fim, (int, float)) else 0
    itens, ids = m.get("itens") or [], set()
    reg = registrados(proj)
    for it in itens:
        i = it.get("id", "?")
        if not re.match(r"^mo\d{2,}$", str(i)) or i in ids:
            E.append("%s: id deve ser mo01, mo02… e único" % i)
        ids.add(i)
        for campo, ok in (("formato", FORMATOS), ("saida", SAIDAS), ("status", STATUS)):
            if it.get(campo) not in ok:
                E.append("%s: %s '%s' fora de %s" % (i, campo, it.get(campo), "|".join(sorted(ok))))
        if not (it.get("conceito") or "").strip():
            E.append("%s: sem conceito (a ideia visual nascida desta fala)" % i)
        ini, fim = it.get("inicio_ms"), it.get("fim_ms")
        if not isinstance(ini, (int, float)) or not isinstance(fim, (int, float)) or not 0 <= ini < fim <= dur + meio:
            E.append("%s: tempos fora do vídeo (0–%d ms) ou fim ≤ início" % (i, dur))
            continue
        d = fim - ini
        if d < 1000:
            E.append("%s: %d ms; mínimo ~2 s (abaixo de 1 s não se lê)" % (i, d))
        elif d < 2000:
            A.append("%s: %d ms; mínimo ~2 s" % (i, d))
        elif d > 12000:
            A.append("%s: %.1f s; acima de ~12 s divida em cenas com trocas" % (i, d / 1000.0))
        gat = it.get("gatilhos") or []
        for gt in gat:
            ms, pal_g = gt.get("ms"), gt.get("palavra", "")
            if not isinstance(ms, (int, float)) or not ini <= ms < fim:
                E.append("%s: gatilho '%s' em %s fora do item (%d–%d)" % (i, pal_g, ms, ini, fim))
            elif ws:
                perto = min(ws, key=lambda w: abs(w["inicio_ms"] - ms))
                fala = norm(perto["texto"])  # o rótulo pode ter mais palavras ("3 tipos"): basta uma bater (número vale)
                if abs(perto["inicio_ms"] - ms) > 250 or not any(t.isdigit() or t in fala for t in norm(pal_g).split()):
                    A.append("%s: gatilho '%s' em %d não bate com a fala (mais perto: '%s' em %d)" % (i, pal_g, ms, perto["texto"], perto["inicio_ms"]))
        prim = min([x.get("ms") for x in gat if isinstance(x.get("ms"), (int, float))] or [ini])
        if it.get("formato") != "enfase" and prim - ini > 600 and not any(abs(ini - c) <= meio for c, _ in cortes):
            A.append("%s: 1º gatilho %d ms depois do início: a tela fica vazia esperando; comece no gatilho (%d)" % (i, prim - ini, prim))
        for borda, nome in ((ini, "começa"), (fim, "termina")):
            for c, rot in cortes:
                if meio < abs(borda - c) <= PERTO_CORTE_MS:
                    msg = "%s: %s %d ms %s do corte %s (%s): use o tempo do corte, %d" % (
                        i, nome, abs(borda - c), "antes" if borda < c else "depois", tc(c), rot, arred(c))
                    (E if it.get("formato") == "tela-cheia" else A).append(msg)
        no_corte = any(abs(fim - c) <= meio for c, _ in cortes) or fim >= dur - meio
        if gat and not no_corte:
            ult = max(gat, key=lambda x: x.get("ms") or 0)
            w = min(ws, key=lambda w: abs(w["inicio_ms"] - (ult.get("ms") or 0))) if ws else None
            fim_fala = w["fim_ms"] if w and abs(w["inicio_ms"] - ult.get("ms", 0)) <= 250 else (ult.get("ms") or 0) + 300
            if fim - fim_fala < 1000:
                A.append("%s: sai %d ms depois da última palavra ('%s'); segure ~1–1,5 s para ler" % (i, fim - fim_fala, ult.get("palavra")))
        if ini < g_fim:
            sb = it.get("storyboard") or {}
            falta = [k for k in STORY if not sb.get(k)]
            if falta:
                E.append("%s: no gancho, storyboard obrigatório; falta %s" % (i, ", ".join(falta)))
            for b in sb.get("batidas") or []:
                if not isinstance(b, dict) or not ini <= (b.get("ms") or -1) <= fim or not b.get("evento"):
                    E.append("%s: batida do storyboard precisa de ms dentro do item e evento (%s)" % (i, b))
        nome = it.get("componente") or PADRAO.get(it.get("formato"), "?")
        if it.get("status") == "feito" and (reg is None or nome not in reg):
            E.append("%s: feito, mas '%s' não está em MAPA de remotion/src/motion/mapa.tsx" % (i, nome))
        elif reg is not None and it.get("componente") and nome not in reg:
            A.append("%s: componente '%s' ainda não registrado em MAPA (a Video recusa)" % (i, nome))
        if final and it.get("status") != "feito":
            E.append("%s: status '%s'; o render final pede todo item feito (ou riscado)" % (i, it.get("status")))
    validos = sorted((x for x in itens if isinstance(x.get("inicio_ms"), (int, float)) and isinstance(x.get("fim_ms"), (int, float))), key=lambda x: x["inicio_ms"])
    for k, x in enumerate(validos):
        for y in validos[k + 1:]:
            if y["inicio_ms"] < x["fim_ms"] - meio:
                msg = "%s e %s ao mesmo tempo (%s–%s): 1 protagonista por vez" % (x.get("id"), y.get("id"), tc(y["inicio_ms"]), tc(min(x["fim_ms"], y["fim_ms"])))
                (E if x.get("formato") == y.get("formato") == "tela-cheia" else A).append(msg)
    for x, y in zip(validos, validos[1:]):
        if x.get("componente") and x.get("componente") == y.get("componente"):
            A.append("%s e %s seguidos com o mesmo componente '%s': varie" % (x.get("id"), y.get("id"), x["componente"]))
    for x, y, z in zip(validos, validos[1:], validos[2:]):
        if len({(v.get("componente") or PADRAO.get(v.get("formato")), v.get("saida")) for v in (x, y, z)}) == 1:
            A.append("%s, %s e %s com a mesma fórmula (componente e saída): repetindo" % (x.get("id"), y.get("id"), z.get("id")))
    for it in itens:  # dados dos componentes do motor (erro de unidade vira tela branca sem aviso)
        c, d, ii = it.get("componente"), it.get("dados") or {}, it.get("id", "?")
        fr = lambda q: isinstance(q, dict) and all(isinstance(q.get(k), (int, float)) for k in "xywh") and 0 <= q["x"] and 0 <= q["y"] and q["x"] + q["w"] <= 1.001 and q["y"] + q["h"] <= 1.001 and q["w"] > 0 and q["h"] > 0  # noqa: E731
        if c == "Print":
            if not d.get("imagem"):
                E.append("%s: Print sem dados.imagem" % ii)
            if any(not fr(q) for q in d.get("destaques", []) + ([d["circulo"]] if d.get("circulo") else [])):
                E.append("%s: destaques/circulo do Print em frações da imagem (0 a 1; use achar_trecho.py), não em pixels" % ii)
            if "zoom" in d and not (isinstance(d["zoom"], (int, float)) and d["zoom"] > 1):
                E.append("%s: zoom do Print maior que 1" % ii)
            if d.get("modo", "tela") not in ("tela", "cartao") or d.get("fundo", "branco") not in ("branco", "preto", "nenhum"):
                E.append("%s: Print modo tela|cartao e fundo branco|preto|nenhum" % ii)
            if it.get("fim_ms", 0) - it.get("inicio_ms", 0) < 600 + 1100 * max(1, len(d.get("destaques", []))):
                A.append("%s: Print curto para o mergulho e a varredura (~0,6 s + ~1 s por linha): o marca-texto pode não aparecer inteiro" % ii)
        elif c == "Efeito" and d.get("tipo", "pb") not in ("pb", "alarme", "lavada", "negativo", "frito", "tremida", "bordas"):
            E.append("%s: Efeito tipo pb|alarme|lavada|negativo|frito|tremida|bordas" % ii)
        elif c == "Encolhe" and any(not (isinstance(d.get(k, 0.8), (int, float)) and 0 < d.get(k, 0.8) <= 1) for k in ("escala", "ate")):
            E.append("%s: escala/ate do Encolhe entre 0 e 1" % ii)
    cams, cids = m.get("camera") or [], set()
    for c in cams:
        ci = c.get("id", "?")
        if not re.match(r"^cam\d{2,}$", str(ci)) or ci in cids:
            E.append("%s: id de câmera deve ser cam01, cam02… e único" % ci)
        cids.add(ci)
        if c.get("tipo") not in CAMERA:
            E.append("%s: tipo '%s' fora de %s" % (ci, c.get("tipo"), "|".join(sorted(CAMERA))))
        if c.get("tipo") == "foco":
            al, es = c.get("alvo"), c.get("escala", 2.5)
            if not (isinstance(al, list) and len(al) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in al)):
                E.append("%s: foco precisa de alvo [x, y] entre 0 e 1 (ponto do quadro)" % ci)
            if not (isinstance(es, (int, float)) and 1 < es <= 4):
                E.append("%s: escala do foco entre 1 e 4" % ci)
            if not isinstance(c.get("entrada", 0), (int, float)) or not 0 <= c.get("entrada", 0) <= 1.5:
                E.append("%s: entrada do foco em segundos, de 0 (seco) a 1,5" % ci)
        a0 = c.get("ms")
        a1 = c.get("fim_ms") if c.get("fim_ms") is not None else a0
        if not isinstance(a0, (int, float)) or not isinstance(a1, (int, float)) or not 0 <= a0 <= a1 <= dur + meio:
            E.append("%s: tempos fora do vídeo ou fim_ms antes de ms" % ci)
            continue
        for x in validos:
            if x.get("formato") == "tela-cheia" and a0 < x["fim_ms"] and a1 >= x["inicio_ms"]:
                E.append("%s: câmera sob a tela-cheia %s (ela esconde a câmera): mova para fora" % (ci, x.get("id")))
    if antes:
        velho = {x.get("id"): x for x in (ler(antes) or {}).get("itens", [])}
        maior = max([int(k[2:]) for k in velho if re.match(r"^mo\d+$", str(k))] or [0])
        for it in itens:
            v = velho.get(it.get("id"))
            if v is None:
                if re.match(r"^mo\d+$", str(it.get("id"))) and int(it["id"][2:]) <= maior:
                    A.append("%s: id novo que já foi usado; continue a numeração (mo%02d)" % (it["id"], maior + 1))
            elif v.get("status") in ("aprovado", "feito") and it.get("status") == "proposto" and v.get("conceito") == it.get("conceito"):
                E.append("%s: estava %s e voltou para proposto sem mudar: preserve o status" % (it["id"], v["status"]))
    for data, c in historico():
        for it in itens:
            k1, k2 = chave(it.get("conceito", "")), chave(c)
            if k1 and k2 and len(k1 & k2) >= max(2, min(len(k1), len(k2)) // 2):
                A.append("%s: conceito parecido com o de um vídeo de %s ('%s'): fuja da repetição" % (it.get("id"), data, c))
    return E, A


def cmd_validar(a):
    E, A = validar(a.projeto, a.antes, a.final)
    for x in E:
        print("ERRO  " + x)
    for x in A:
        print("AVISO " + x)
    print("%s: %d erro(s), %d aviso(s)" % ("mapa reprovado" if E else "mapa ok", len(E), len(A)))
    sys.exit(1 if E else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("falas", help="a fala por frase, no tempo do vídeo final, com os cortes")
    f.add_argument("projeto")
    f.add_argument("--palavras", help="INI-FIM em segundos: cada palavra com o ms")
    v = sub.add_parser("validar", help="confere plano/mapa.json")
    v.add_argument("projeto")
    v.add_argument("--antes", help="mapa.json anterior (status e ids)")
    v.add_argument("--final", action="store_true", help="todo item precisa estar feito")
    c = sub.add_parser("conceitos", help="linha para estudio.py entregue")
    c.add_argument("projeto")
    a = ap.parse_args(argv)
    {"falas": cmd_falas, "validar": cmd_validar, "conceitos": cmd_conceitos}[a.cmd](a)


if __name__ == "__main__":
    main()
