#!/usr/bin/env python3
"""eventos_sfx.py: junta no tempo do vídeo final os eventos VISÍVEIS e propõe os sfx (plano/sfx-proposta.md, numerada sfx01...).

Uso: eventos_sfx.py <projeto> [--aplicar] [--ajustar "sfx05 tira" "sfx03 um frame antes" "sfx07 troca" ...] [--indexar PASTA] [--buscar "texto" [-n N]]
Lê plano/shotlist.json (com inicio_frame: rode cronometrar.py) e, se existirem, plano/edl.json, plano/mapa.json, plano/camera.json.
Eventos: cortes do EDL só COM mudança de enquadramento (camera.json `alternancia`; jump cut sem mudança = sem som), câmera
(chegada/rampa -> whoosh, punch -> hit; trava e aproximação lenta = nada), entradas, saídas e gatilhos do mapa, transições do
shotlist. Câmera sob animação de tela cheia não soa. Um protagonista por evento, até 3 camadas (principal, grave = sub-drop
nos fortes, apoio = riser que termina no evento, doce = clique curto), escalada (maior impacto no ápice do gancho, nada maior
no corpo), respiro de 0,5 s antes de impacto com riser, densidade da regra única (gancho 1 momento a cada 1,2 s, corpo a cada
2,5 s) e o mesmo arquivo não volta em 20 s. Escreve plano/sfx-proposta.md e .json. --aplicar grava `nome@segundos` no `sfx` dos
planos (o que já estava lá sem ter vindo daqui fica e conta como fixo). --ajustar corrige por número (tira, N frame antes/depois,
troca) e guarda o ajuste, que sobrevive a nova rodada. --indexar PASTA: duração útil, tempo até o pico e forma de cada som
-> audio/sfx/indice.json (escolha por evento: pendente, pede sintaxe `nome#arquivo` no contrato); com CLAP instalado grava também
os embeddings (audio/sfx/indice-clap.json) e --buscar "deep long whoosh" ordena os sons da biblioteca por semelhança com a
descrição em inglês (clap_sfx.py). Sem CLAP nada muda. Requer ffmpeg, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

import _sfx as S

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "video" / "scripts"))
import tempo as TL  # noqa: E402  linha do tempo única (video/scripts/tempo.py)

PESO = {"leve": 1, "media": 2, "forte": 3}
ALT = {"whoosh": "whip", "whip": "whoosh", "pop": "click", "click": "pop"}      # mesmo papel, outro arquivo
RISER_S = 2.0
RESPIRO_S = 0.5
SAIDAS_COM_MOVIMENTO = ("cima", "baixo", "esq", "dir", "vira")  # vira = o elemento voa e vira o próximo (plano contínuo)
NUMEROS = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "três": 3}


def ler(p: Path) -> Optional[dict]:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def virg(x: float) -> str:
    return ("%.1f" % x).replace(".", ",")


def tempo(ms: float) -> str:
    return "%d:%05.2f" % (int(ms // 60000), (ms % 60000) / 1000)


def inicio_ms(p: dict, fps: float) -> float:
    return p["inicio_frame"] * 1000.0 / fps


def ancora_ms(p: dict, item: str, fps: float) -> float:
    """Instante (ms) de um item `nome[@fim|@s]` do shotlist, igual ao do mixar.py."""
    _, _, q = item.partition("@")
    ini = inicio_ms(p, fps)
    return ini + p["duracao_frames"] * 1000.0 / fps if q == "fim" else ini + (float(q) * 1000 if q else 0.0)


def emendas_edl(shot: dict, edl: Optional[dict]) -> List[float]:
    """ms, no vídeo final, de cada emenda do EDL (posições acumuladas e arredondadas, como edl.ts)."""
    fps = float(shot["fps"])
    p = next((x for x in shot["planos"] if x.get("midia") == "plano/edl.json" and x.get("inicio_frame") is not None), None)
    if not (p and edl):
        return []
    return [(p["inicio_frame"] + t["fim"]) * 1000.0 / fps for t in TL.trechos_em_frames(dict(edl, fps=fps))[:-1]]


def candidatos(d: dict, aplicado: Dict[str, List[str]], notas: List[str]) -> List[dict]:
    """Eventos brutos: {chave, ms, origem, causa, tipo (whoosh|hit|pop), peso, cam (vem da câmera), fixo, auto}."""
    shot, mapa, camera = d["shot"], d["mapa"] or {}, d["camera"]
    fps = float(shot["fps"])
    c: List[dict] = []

    def add(origem: str, ms: float, tipo: str, peso: int, causa: str, chave: str, cam: bool = False, **kw) -> None:
        c.append({"chave": "%s:%s:%d" % (origem, chave, round(ms)), "ms": ms, "origem": origem, "tipo": tipo, "peso": peso, "causa": causa, "cam": cam, "fixo": False, "auto": False, **kw})
    emendas = emendas_edl(shot, d["edl"])
    if camera is None:
        notas.append("sem plano/camera.json: não sei quais cortes mudam o enquadramento, então os cortes do EDL ficam sem som")
    eventos = (camera or {}).get("eventos")
    if eventos is None:      # sem camera.json: só o punch que o mapa pediu
        eventos = [{"id": x["id"], "ms": x["ms"], "tipo": x["tipo"], "forca": "media"} for x in mapa.get("camera", []) if x.get("tipo") == "punch"]
    usados = set()
    for e in eventos:
        peso, tipo = PESO.get(e.get("forca"), 2), e["tipo"]
        if tipo == "alternancia":
            k = min(range(len(emendas)), key=lambda i: abs(emendas[i] - e["ms"]), default=None)
            ms = emendas[k] if k is not None and abs(emendas[k] - e["ms"]) <= 150 else e["ms"]
            if k is not None and ms == emendas[k]:
                usados.add(k)
            add("corte", ms, "corte", peso, "corte com mudança de enquadramento (%s)" % e["id"], e["id"], True)
        elif tipo == "punch":
            add("camera", e["ms"], "hit", peso, "punch %s (%s)" % (e.get("forca", "media"), e["id"]), e["id"], True)
        elif tipo in ("chegada", "rampa"):
            add("camera", e["ms"], "whoosh", peso, "câmera: %s %s (%s)" % (tipo, e.get("forca", "media"), e["id"]), e["id"], True)
    sem = len(emendas) - len(usados)
    if sem > 0 and camera is not None:
        notas.append("%d corte(s) do EDL sem mudança de enquadramento (jump cut): sem som" % sem)
    for it in mapa.get("itens", []):
        f, nome = it.get("formato"), it.get("id", "?")
        if f in ("tela-cheia", "lateral-esq", "lateral-dir"):
            add("mapa", it["inicio_ms"], "whoosh", 3 if f == "tela-cheia" else 2, "entrada %s (%s)" % (f, nome), nome + "a")
        elif f == "sobreposicao":
            add("mapa", it["inicio_ms"], "whoosh", 1, "entrada sobreposição (%s)" % nome, nome + "a")
        elif f == "enfase":
            add("mapa", it["inicio_ms"], "pop", 1, "entrada ênfase (%s)" % nome, nome + "a")
        if it.get("saida") in SAIDAS_COM_MOVIMENTO:
            add("mapa", it["fim_ms"], "whoosh", 2 if f == "tela-cheia" else 1, "saída %s (%s)" % (it["saida"], nome), nome + "s")
        for g in it.get("gatilhos", []):
            add("mapa", g["ms"], "pop", 1, "gatilho \"%s\" (%s)" % (g.get("palavra", ""), nome), nome + "g")
        for k, bt in enumerate((it.get("storyboard") or {}).get("batidas", [])):
            forte = bt.get("forca") == "forte"
            add("mapa", bt["ms"], "hit" if forte else "pop", {"leve": 1, "media": 2, "forte": 3}.get(bt.get("forca"), 1),
                "batida %s (%s)" % (bt.get("evento", ""), nome), "%sb%d" % (nome, k))
    planos = [p for p in shot["planos"] if p.get("inicio_frame") is not None]
    for i, p in enumerate(planos):
        seg = planos[i + 1] if i + 1 < len(planos) else None
        if seg and p.get("transicao_saida") in ("whip", "zoom"):
            add("transicao", (seg["inicio_frame"] + 5) * 1000.0 / fps, "whoosh", 2, "transição %s %s->%s (automática no mix)" % (p["transicao_saida"], p["id"], seg["id"]), p["id"], auto=True, fixo=True, nome="whoosh")
        elif seg and p.get("transicao_saida", "corte") == "corte" and p.get("rota") != seg.get("rota"):
            add("transicao", inicio_ms(seg, fps), "whoosh", 1, "troca de plano %s->%s (%s para %s)" % (p["id"], seg["id"], p.get("rota"), seg.get("rota")), p["id"])
        for item in p.get("sfx") or []:
            if item not in aplicado.get(p["id"], []):
                add("fixo", ancora_ms(p, item, fps), "fixo", 9, "já no shotlist (%s, plano %s)" % (item, p["id"]), item, fixo=True, nome=item.partition("@")[0])
    return c


def sob_tela_cheia(ms: float, mapa: dict) -> bool:
    return any(it.get("formato") == "tela-cheia" and it["inicio_ms"] <= ms < it["fim_ms"] for it in mapa.get("itens", []))


def planejar(d: dict, aplicado: Dict[str, List[str]], sfx_dir: Path, notas: List[str], descartados: List[str]) -> List[dict]:
    """Escolhe os eventos que recebem som e monta as camadas de cada um."""
    mapa = d["mapa"] or {}
    fps = float(d["shot"]["fps"])
    gancho = float(mapa.get("gancho_fim_ms", S.GANCHO_PADRAO_MS))
    cands = []
    for e in candidatos(d, aplicado, notas):
        if e["cam"] and sob_tela_cheia(e["ms"], mapa):
            descartados.append("%s em %s: câmera sob tela cheia não aparece" % (e["causa"], tempo(e["ms"])))
        else:
            cands.append(e)
    livres = [e for e in cands if not e["fixo"]]
    no_gancho = [e for e in livres if e["ms"] <= gancho and e["peso"] >= 2]
    apice = max(no_gancho, key=lambda e: (e["peso"], e["ms"]), default=None)      # a frase-chave costuma ser a última do gancho
    for e in livres:                                                               # escalada
        if e is apice:
            e["peso"], e["tipo"], e["apice"] = 4, "hit", True
        elif e["ms"] <= gancho:
            e["peso"] = min(e["peso"], 2 if apice and e["ms"] < apice["ms"] else 3)
        else:
            e["peso"] = min(e["peso"], 3)
    aceitos: List[dict] = []
    risers: List[float] = []
    graves: List[float] = []

    def gap(a: float, b: float) -> float:
        return (S.LIMITE_GANCHO_S if max(a, b) <= gancho else S.LIMITE_CORPO_S) * 1000
    for e in sorted(cands, key=lambda e: (not e["fixo"], -e["peso"], e["ms"])):
        perto = next((a for a in aceitos if abs(a["ms"] - e["ms"]) < gap(a["ms"], e["ms"])), None)
        resp = next((a for a in aceitos if a.get("riser") and a["ms"] - RESPIRO_S * 1000 <= e["ms"] < a["ms"]), None)
        if not e["fixo"] and (perto or resp):
            o = perto or resp
            descartados.append("%s em %s: %s" % (e["causa"], tempo(e["ms"]), "perto de %s (1 protagonista por momento; densidade)" % o["causa"] if perto else "respiro antes do impacto de %s" % o["causa"]))
            continue
        e["camadas"] = [("principal", principal(e), 0)]
        if not e["fixo"] and e["peso"] >= 3:
            if all(abs(t - e["ms"]) >= S.REPETE_S * 1000 for t in graves):
                e["camadas"].append(("grave", "sub-drop", 1)); graves.append(e["ms"])
            else:
                e["camadas"].append(("doce", "click", -1))
            queremos = e.get("apice") or e["tipo"] == "hit"
            livre = not any(e["ms"] - RESPIRO_S * 1000 <= a["ms"] < e["ms"] for a in aceitos)
            if queremos and livre and e["ms"] >= RISER_S * 1000 and all(abs(t - e["ms"]) >= S.REPETE_S * 1000 for t in risers):
                e["camadas"].append(("apoio", "riser", 0)); risers.append(e["ms"]); e["riser"] = True
            elif queremos:
                notas.append("sem riser em %s (%s): sem respiro livre de 0,5 s, sem 2 s antes ou outro riser a menos de 20 s" % (tempo(e["ms"]), e["causa"]))
        aceitos.append(e)
    aceitos.sort(key=lambda e: e["ms"])
    return repetidos(aceitos, sfx_dir, fps, descartados)


def principal(e: dict) -> str:
    """Som protagonista do evento pelo tipo e peso (o apice virou `hit`)."""
    t, p = e["tipo"], e["peso"]
    if e["fixo"]:
        return e["nome"]
    if t == "hit":
        return "hit" if p >= 2 else "pop"
    if t == "pop":
        return "pop"
    if t == "corte":
        return "whoosh" if p >= 3 else "whip"
    return "whip" if p == 1 else "whoosh"


def variacoes(nome: str, sfx_dir: Path) -> int:
    return 1 if any((sfx_dir / (nome + x)).exists() for x in S.EXTS) else S.VARIACOES


def repetidos(eventos: List[dict], sfx_dir: Path, fps: float, descartados: List[str]) -> List[dict]:
    """Em ordem de tempo: o mesmo arquivo não volta em REPETE_S (3 tomadas sintéticas, 1 arquivo se o usuário pôs o seu); troca pelo
    nome do mesmo papel (whoosh<->whip, pop<->click) ou, sem saída, tira a camada (a principal tira o evento)."""
    hist: Dict[str, List[float]] = {}
    saida = []
    for e in eventos:
        camadas, ok = [], True
        for papel, nome, off in e["camadas"]:
            ms = e["ms"] + off * 1000.0 / fps

            def cheio(n: str) -> bool:
                return sum(1 for t in hist.get(n, []) if ms - t < S.REPETE_S * 1000) >= variacoes(n, sfx_dir)
            if cheio(nome) and not e["fixo"]:
                nome = ALT.get(nome) if ALT.get(nome) and not cheio(ALT[nome]) else None
            if nome is None:
                if papel == "principal":
                    ok = False
                    break
                continue
            hist.setdefault(nome, []).append(ms)
            camadas.append((papel, nome, off))
        if ok:
            e["camadas"] = camadas
            saida.append(e)
        else:
            descartados.append("%s em %s: repetiria o mesmo arquivo em menos de %.0f s" % (e["causa"], tempo(e["ms"]), S.REPETE_S))
    return saida


def numerar(eventos: List[dict]) -> None:
    for i, e in enumerate(eventos, 1):
        e["id"] = "sfx%02d" % i


def ajustar(eventos: List[dict], ajustes: List[dict], fps: float, descartados: List[str]) -> List[dict]:
    """Aplica os ajustes guardados (chave estável do evento): tira, frames (N, negativo = antes), troca."""
    por = {e["chave"]: e for e in eventos}
    for a in ajustes:
        e = por.get(a["chave"])
        if not e:
            continue
        if a["acao"] == "tira":
            eventos.remove(e)
            descartados.append("%s em %s: tirado por você" % (e["causa"], tempo(e["ms"])))
        elif a["acao"] == "frames":
            e["ms"] += a["n"] * 1000.0 / fps
        elif a["acao"] == "troca":
            p, n, o = e["camadas"][0]
            if n in ALT:
                e["camadas"][0] = (p, ALT[n], o)
    return eventos


def ler_ajuste(txt: str, ids: Dict[str, str]) -> dict:
    m = re.match(r"\s*(sfx\d+)\s+(.*)$", txt.strip().lower())
    if not m or m.group(1) not in ids:
        sys.exit("erro: ajuste '%s': número desconhecido (use um dos números de plano/sfx-proposta.md)" % txt)
    chave, resto = ids[m.group(1)], m.group(2)
    if resto.startswith("tira"):
        return {"chave": chave, "acao": "tira"}
    if resto.startswith("troca"):
        return {"chave": chave, "acao": "troca"}
    f = re.match(r"(\d+|um|uma|dois|duas|tres|três)?\s*frames?\s+(antes|depois)", resto)
    if f:
        n = int(f.group(1)) if f.group(1) and f.group(1).isdigit() else NUMEROS.get(f.group(1) or "um", 1)
        return {"chave": chave, "acao": "frames", "n": -n if f.group(2) == "antes" else n}
    sys.exit("erro: ajuste '%s' não entendido. Aceito: 'sfx05 tira', 'sfx03 um frame antes', 'sfx03 2 frames depois', 'sfx07 troca'. "
             "Nível (dB) não é do shotlist: use --sfx-db do mixar.py." % txt)


def escrever_md(base: Path, d: dict, eventos: List[dict], notas: List[str], descartados: List[str]) -> Path:
    fps = float(d["shot"]["fps"])
    gancho = float((d["mapa"] or {}).get("gancho_fim_ms", S.GANCHO_PADRAO_MS))
    n_g = sum(1 for e in eventos if e["ms"] <= gancho)
    L = ["# Proposta de sfx", "",
         "%d eventos (%d no gancho, até %s s; %d no corpo). Regra: gancho 1 momento a cada %s s, corpo a cada %s s; camadas do mesmo evento contam 1." % (
             len(eventos), n_g, virg(gancho / 1000), len(eventos) - n_g, virg(S.LIMITE_GANCHO_S), virg(S.LIMITE_CORPO_S)),
         'Responda por número: "sfx05 tira", "sfx03 um frame antes", "sfx07 troca". Depois: `eventos_sfx.py <projeto> --aplicar`.', "",
         "| nº | instante | evento | camadas | nota |", "|---|---|---|---|---|"]
    for e in eventos:
        cam = " + ".join("%s (%s)" % (n, p) for p, n, _ in e["camadas"])
        nota = ["ápice do gancho"] if e.get("apice") else []
        for _, n, off in e["camadas"][:1]:
            arq, ext = S.obter(n, base / "audio" / "sfx", base / "audio" / ".cache" / "sfx")
            desl = S.deslocamento(n, arq, ext)
            if e["ms"] / 1000 < desl:
                nota.append("o %s do %s (%.2f s) não cabe antes do evento" % ("pico" if S.ALINHA.get(n) == "pico" else "ataque", n, desl))
        if e["auto"]:
            nota.append("entra sozinho no mix (não vai para o shotlist)")
        if e["fixo"] and not e["auto"]:
            nota.append("já estava no shotlist; fixo")
        L.append("| %s | %s | %s | %s | %s |" % (e["id"], tempo(e["ms"]), e["causa"], cam, "; ".join(nota)))
    for titulo, itens in (("Notas", notas), ("Descartados", descartados)):
        if itens:
            L += ["", "## " + titulo] + ["- " + x for x in itens[:25]] + (["- ... mais %d" % (len(itens) - 25)] if len(itens) > 25 else [])
    f = base / "plano" / "sfx-proposta.md"
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    return f


def aplicar(base: Path, d: dict, eventos: List[dict], aplicado_antes: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """Grava `nome@segundos` (desde o início do plano) no sfx dos planos; o que veio de rodada anterior sai, o resto fica."""
    shot, fps = d["shot"], float(d["shot"]["fps"])
    planos = sorted((p for p in shot["planos"] if p.get("inicio_frame") is not None), key=lambda p: p["inicio_frame"])
    novos: Dict[str, List[str]] = {}
    for e in eventos:
        if e["fixo"]:
            continue
        for _, nome, off in e["camadas"]:
            ms = e["ms"] + off * 1000.0 / fps
            p = next((x for x in reversed(planos) if inicio_ms(x, fps) <= ms + 1e-6), planos[0])
            novos.setdefault(p["id"], []).append("%s@%.3f" % (nome, max(0.0, (ms - inicio_ms(p, fps)) / 1000)))
    for p in shot["planos"]:
        mantidos = [x for x in (p.get("sfx") or []) if x not in aplicado_antes.get(p["id"], [])]
        p["sfx"] = mantidos + novos.get(p["id"], [])
    (base / "plano" / "shotlist.json").write_text(json.dumps(shot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return novos


def clap(args: List[str]) -> Optional[int]:
    """Delega ao clap_sfx.py no ambiente isolado. None = CLAP indisponível (nada instalado: o resto funciona igual)."""
    import subprocess
    import _venv as V
    script = Path(__file__).resolve().parent / "clap_sfx.py"
    if not V.PY.exists() or subprocess.run([str(V.PY), str(script), "disponivel"], capture_output=True).returncode != 0:
        return None
    return subprocess.run([str(V.PY), str(script)] + args).returncode


def indexar(pasta: Path, saida: Path) -> int:
    """Índice da biblioteca do usuário: duração útil (sem o silêncio do começo), tempo até o pico e forma."""
    itens = []
    for f in sorted(pasta.rglob("*")):
        if f.suffix.lower() in S.EXTS:
            ata, dur, pico = S.ataque(f), S.duracao(f), S.pico(f)
            util, pico_s = max(0.0, dur - ata), max(0.0, pico - ata)
            forma = "seco" if pico_s <= 0.06 else ("crescendo" if pico_s >= 0.6 * util else "sino")
            itens.append({"arquivo": str(f.relative_to(pasta)), "duracao_s": round(dur, 3), "util_s": round(util, 3), "pico_s": round(pico_s, 3), "forma": forma})
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({"pasta": pasta.name, "sons": itens}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("indexados %d sons -> %s" % (len(itens), saida))
    if clap(["indexar", str(pasta), "--projeto", str(saida.parent.parent.parent)]) is None:
        print("busca por descrição (CLAP) não instalada: python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar clap")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Propõe os sfx a partir dos eventos visíveis (corte, câmera, mapa, transições).")
    ap.add_argument("projeto", nargs="?", default=".")
    ap.add_argument("--aplicar", action="store_true", help="grava a proposta no `sfx` dos planos do shotlist")
    ap.add_argument("--ajustar", nargs="+", metavar="'sfx05 tira'", help="ajustes por número (tira, N frame antes/depois, troca)")
    ap.add_argument("--indexar", metavar="PASTA", help="indexa a biblioteca de sons do usuário em audio/sfx/indice.json")
    ap.add_argument("--buscar", metavar="TEXTO", help="ordena a biblioteca indexada por semelhança com a descrição (em inglês; exige CLAP)")
    ap.add_argument("-n", type=int, default=5, help="quantos resultados do --buscar")
    a = ap.parse_args(argv)
    base = Path(a.projeto)
    if a.buscar:
        r = clap(["buscar", a.buscar, "-n", str(a.n), "--projeto", str(base)])
        if r is None:
            sys.exit("erro: CLAP não instalado (python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar clap)")
        return r
    if a.indexar:
        return indexar(Path(a.indexar), base / "audio" / "sfx" / "indice.json")
    shot = ler(base / "plano" / "shotlist.json")
    if not shot:
        sys.exit("erro: sem plano/shotlist.json")
    if any(p.get("inicio_frame") is None for p in shot["planos"]):
        sys.exit("erro: shotlist sem inicio_frame (rode cronometrar.py antes)")
    d = {"shot": shot, "edl": ler(base / "plano" / "edl.json"), "mapa": ler(base / "plano" / "mapa.json"), "camera": ler(base / "plano" / "camera.json")}
    m, e = d["mapa"] or {}, d["edl"] or {}
    if m.get("edl_duracao_ms") is not None and e.get("duracao_ms") is not None and abs(m["edl_duracao_ms"] - e["duracao_ms"]) > 1:
        sys.exit("erro: o corte (plano/edl.json) mudou depois do mapa: refaça mapa, camera.py e só então os sfx")
    antes = ler(base / "plano" / "sfx-proposta.json") or {}
    ajustes = list(antes.get("ajustes", []))
    if a.ajustar:
        ids = {e["id"]: e["chave"] for e in antes.get("eventos", [])}
        if not ids:
            sys.exit("erro: sem proposta anterior para ajustar (rode eventos_sfx.py antes)")
        ajustes += [ler_ajuste(x, ids) for x in a.ajustar]
    fps = float(shot["fps"])
    notas: List[str] = []
    descartados: List[str] = []
    eventos = planejar(d, antes.get("aplicado", {}), base / "audio" / "sfx", notas, descartados)
    eventos = ajustar(eventos, ajustes, fps, descartados)
    eventos.sort(key=lambda e: e["ms"])
    numerar(eventos)
    aplicado = antes.get("aplicado", {})
    if a.aplicar:
        aplicado = aplicar(base, d, eventos, aplicado)
    reg = [{k: (list(map(list, v)) if k == "camadas" else v) for k, v in e.items() if k in ("id", "chave", "ms", "causa", "peso", "auto", "fixo", "camadas", "apice")} for e in eventos]
    (base / "plano" / "sfx-proposta.json").write_text(json.dumps({"versao": 1, "eventos": reg, "ajustes": ajustes, "aplicado": aplicado}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    f = escrever_md(base, d, eventos, notas, descartados)
    print("%d eventos -> %s%s" % (len(eventos), f, " (aplicado no shotlist)" if a.aplicar else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
