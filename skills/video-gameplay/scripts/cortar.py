#!/usr/bin/env python3
"""cortar.py — momentos aprovados da gravação de jogo -> plano/edl.json (o mesmo corte do resto do pacote).

Uso: cortar.py <projeto> --usar m03,m01,m07 [--formato vertical|horizontal] [--fps 30] [--gancho m03] [--mapa]

- Lê plano/gameplay/momentos.json (momentos.py). Os trechos entram NA ORDEM de --usar; cada um é a janela do momento.
- --gancho mNN: abre o vídeo com ~2,5 s em volta do pico desse momento (1,5 s antes, 1 s depois) e o momento inteiro
  volta depois, no lugar dele: o melhor da partida nos 2 primeiros segundos.
- Formato: vertical 1080x1920 (Shorts, Reels, TikTok) ou horizontal 1920x1080, a --fps (padrão 30, igual ao shotlist). Bordas
  ajustadas para não cortar palavra (transcrição da gravação, se houver). O `layout` de um edl.json anterior do mesmo formato
  é mantido (layout.py grava); o edl anterior vai para plano/edl.json.bak.
- Grava plano/gameplay/eventos.json: os eventos de jogo no tempo do vídeo final (ms). Com --mapa, põe um punch de câmera
  em cada eliminação, vitória, contador e reação forte no áudio (≥ 12 dB) (no mínimo 1,5 s entre punches) em `camera[]` do plano/mapa.json, com
  "origem": "gameplay" (refazer troca só esses; o resto do mapa fica). Os punches viram zoom (camera.py) e som (eventos_sfx.py).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "video-editar" / "scripts"))
import _cortes as C  # noqa: E402  (mesma regra de borda do 1º corte: nunca no meio de palavra)

FORMATOS = {"vertical": (1080, 1920), "horizontal": (1920, 1080)}
PUNCH = ("eliminacao", "vitoria", "contador")
PICO_PUNCH_DB = 12     # reação forte no áudio também ganha punch (sem OCR é o único sinal de jogo)
ENTRE_PUNCH_MS = 1500


def ler(c):
    try:
        return json.loads(Path(c).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def gravar(c, obj):
    Path(c).parent.mkdir(parents=True, exist_ok=True)
    Path(c).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def bordas_na_fala(projeto, stem, dur_ms):
    """Ajusta (ini, fim) em ms para não cortar palavra, pela transcrição e silêncios da fonte (se houver)."""
    tp = Path(projeto) / "_organizacao/transcricoes" / (stem + ".json")
    if not tp.is_file():
        return lambda a, b: (a, b)
    pals = C.palavras(C.ler_captions(str(tp)))
    sp = Path(projeto) / "_organizacao/silencios" / (stem + ".json")
    sils = C.silencios(C.ler_json(str(sp))) if sp.is_file() else []
    return lambda a, b: C.ajustar_corte(a, b, pals, sils, dur_ms, 100) or (a, b)


def janelas(momentos, usar, gancho):
    """[(id do trecho, momento, inicio_s, fim_s)] na ordem pedida; o gancho (se houver) primeiro."""
    por_id = {m["id"]: m for m in momentos}
    faltam = [u for u in usar + ([gancho] if gancho else []) if u not in por_id]
    if faltam:
        sys.exit("erro: momento(s) %s não existem em momentos.json (há %s)" % (", ".join(faltam), ", ".join(por_id) or "nenhum"))
    out = []
    if gancho:
        m = por_id[gancho]
        p = m.get("pico_s", (m["inicio_s"] + m["fim_s"]) / 2)
        out.append(("gancho", m, max(m["inicio_s"], p - 1.5), min(m["fim_s"], p + 1.0)))
    out += [(u, por_id[u], por_id[u]["inicio_s"], por_id[u]["fim_s"]) for u in usar]
    return out


def montar(dados, usar, formato, fps, gancho, projeto):
    """(edl, eventos no tempo final). Tempos em ms inteiros; a posição de cada trecho é a soma dos anteriores."""
    video = dados["video"]
    stem = Path(video).stem
    W, H = FORMATOS[formato]
    trans = "_organizacao/transcricoes/%s.json" % stem
    proxy = "proxies/%s.mp4" % stem
    dur_ms = int(round(dados.get("duracao_s", 0) * 1000))
    fonte = {"arquivo": video, "proxy": proxy if (Path(projeto) / proxy).is_file() else None,
             "transcricao": trans if (Path(projeto) / trans).is_file() else None, "duracao_ms": dur_ms}
    borda = bordas_na_fala(projeto, stem, dur_ms)
    trechos, eventos, pos = [], [], 0
    for i, (de, m, a, b) in enumerate(janelas(dados["momentos"], usar, gancho), 1):
        ini, fim = borda(int(round(a * 1000)), int(round(b * 1000)))
        trechos.append({"id": "t%02d" % i, "fonte": stem, "inicio_ms": ini, "fim_ms": fim, "fade_ms": 30, "texto": "", "momento": de if de != "gancho" else m["id"] + " (gancho)"})
        for e in m.get("eventos", []):
            t = int(round(e["t"] * 1000))
            if ini <= t < fim:
                eventos.append({"ms": pos + t - ini, "tipo": e["tipo"], "forca": e.get("forca"), "texto": e.get("texto"), "momento": m["id"], "trecho": "t%02d" % i})
        pos += fim - ini
    edl = {"versao": 1, "fps": fps, "largura": W, "altura": H, "fontes": {stem: fonte}, "trechos": trechos,
           "cortes": [], "duracao_ms": pos}
    return edl, eventos


def punches(eventos):
    """Eventos de jogo -> punches de câmera, no mínimo ENTRE_PUNCH_MS entre eles (fica o primeiro)."""
    out = []
    for e in sorted(eventos, key=lambda x: x["ms"]):
        forte = e["tipo"] in PUNCH or (e["tipo"] == "pico_audio" and (e.get("forca") or 0) >= PICO_PUNCH_DB)
        if forte and (not out or e["ms"] - out[-1]["ms"] >= ENTRE_PUNCH_MS):
            out.append({"tipo": "punch", "ms": e["ms"], "origem": "gameplay", "evento": e["tipo"]})
    return out


def no_mapa(mapa, novos, duracao_ms):
    """Troca os punches de origem gameplay do mapa pelos novos, continuando a numeração cam01, cam02…"""
    mapa = dict(mapa or {"versao": 1, "itens": []})
    mantidos = [c for c in mapa.get("camera", []) if c.get("origem") != "gameplay"]
    maior = max([int(c["id"][3:]) for c in mantidos if str(c.get("id", "")).startswith("cam") and c["id"][3:].isdigit()] or [0])
    for k, c in enumerate(novos, maior + 1):
        c["id"] = "cam%02d" % k
    mapa["camera"] = sorted(mantidos + novos, key=lambda c: c.get("ms", 0))
    mapa["edl_duracao_ms"] = duracao_ms
    return mapa


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--usar", required=True, help="ids dos momentos, na ordem do vídeo (ex.: m03,m01)")
    ap.add_argument("--formato", choices=sorted(FORMATOS), default="vertical")
    ap.add_argument("--fps", type=int, default=30, help="fps do vídeo (padrão 30; o mesmo do shotlist)")
    ap.add_argument("--gancho", help="momento cujo pico abre o vídeo")
    ap.add_argument("--mapa", action="store_true", help="punch de câmera em cada evento de jogo (plano/mapa.json camera[])")
    a = ap.parse_args()
    proj = Path(a.projeto)
    dados = ler(proj / "plano/gameplay/momentos.json")
    if not dados:
        sys.exit("erro: sem plano/gameplay/momentos.json (rode momentos.py antes)")
    if not (proj / dados["video"]).is_file():
        sys.exit("erro: a gravação %s não existe mais no projeto" % dados["video"])
    usar = [u.strip() for u in a.usar.split(",") if u.strip()]
    fps = a.fps
    edl, eventos = montar(dados, usar, a.formato, fps, a.gancho, proj)
    destino = proj / "plano/edl.json"
    antigo = ler(destino)
    if antigo:
        shutil.copy2(destino, str(destino) + ".bak")
        if antigo.get("layout") and (antigo.get("largura"), antigo.get("altura")) == (edl["largura"], edl["altura"]):
            edl["layout"] = antigo["layout"]
        elif antigo.get("layout"):
            print("aviso: o layout anterior era de outro formato (%sx%s); refaça com layout.py" % (antigo.get("largura"), antigo.get("altura")))
    gravar(destino, edl)
    gravar(proj / "plano/gameplay/eventos.json", {"versao": 1, "edl_duracao_ms": edl["duracao_ms"], "eventos": eventos})
    print("edl: %d trechos, %.1f s, %dx%d a %d fps%s" % (len(edl["trechos"]), edl["duracao_ms"] / 1000, edl["largura"], edl["altura"], fps,
                                                         " (layout mantido: %s)" % edl["layout"]["tipo"] if edl.get("layout") else ""))
    print("eventos de jogo no vídeo final: %d (plano/gameplay/eventos.json)" % len(eventos))
    if a.mapa:
        mapa = ler(proj / "plano/mapa.json")
        do_usuario = mapa and (mapa.get("itens") or any(c.get("origem") != "gameplay" for c in mapa.get("camera", [])))
        if do_usuario and mapa.get("edl_duracao_ms") != edl["duracao_ms"]:
            print("aviso: o corte mudou e o mapa tem itens feitos para o corte anterior: refaça o mapa (video-motion) e rode --mapa de novo")
        else:
            novos = punches(eventos)
            gravar(proj / "plano/mapa.json", no_mapa(mapa, novos, edl["duracao_ms"]))
            print("mapa: %d punch(es) de câmera de origem gameplay em camera[]" % len(novos))
    if a.formato == "vertical" and not edl.get("layout"):
        print("próximo: layout.py %s (rosto em cima e jogo embaixo, ou jogo sobre fundo desfocado)" % a.projeto)


if __name__ == "__main__":
    main()
