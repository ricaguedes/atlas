#!/usr/bin/env python3
"""layout.py — como a gravação de jogo ocupa o vídeo vertical; grava `layout` no plano/edl.json e uma prévia.

Uso: layout.py <projeto> [--tipo dividido|desfocado|cheio] [--cam x,y,w,h] [--proporcao 0.4] [--foco 0.5]
               [--legenda emenda|baixo] [--prevista 12.5]

- dividido (padrão com câmera do rosto): rosto em cima (`--proporcao` da altura, padrão 0,4) e jogo embaixo; um fio da cor
  de destaque na emenda e a legenda sobre ela. A câmera do rosto é achada sozinha (track_rosto.py da video-vfx em 3 janelas
  de 2 s; fica o rosto pequeno que não sai do lugar, não o do personagem do jogo) ou dada em --cam (pixels da gravação ou frações).
- desfocado (sem câmera do rosto): o quadro inteiro no centro sobre ele mesmo ampliado e desfocado.
- cheio: a gravação ocupa o quadro (vídeo horizontal, ou recorte vertical pelo reenquadro da video-editar).
O jogo é recortado na proporção do painel, na altura toda, centrado na mira (`--foco` = centro x, fração da largura).
Prévia: plano/gameplay/layout.jpg (quadro em --prevista s da gravação, padrão o meio) — mostre ao usuário antes de seguir.
O HyperFrames (montar_hf.py) monta pelo `layout`; a câmera (punch) mexe só no painel do jogo.
"""
import argparse
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TRACK = AQUI.parents[1] / "video-vfx" / "scripts" / "track_rosto.py"
JANELA_S = 2.0
ROSTO_MAX = 0.3      # rosto mais largo que 30% da gravação não é a câmera do canto (é o jogo ou câmera em tela cheia)
FOLGA_ROSTO = 2.4    # altura do recorte da câmera = 2,4 × a altura do rosto


def ler(c):
    try:
        return json.loads(Path(c).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def tamanho(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "json", str(arq)], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    s = (d.get("streams") or [{}])[0]
    if not s.get("width"):
        sys.exit("erro: não li o tamanho de %s" % arq)
    return s["width"], s["height"], float((d.get("format") or {}).get("duration") or 0)


def encaixar(cx, cy, w, h, SW, SH):
    """Retângulo (px) centrado em cx, cy, na proporção w/h, encolhido e deslocado para caber na gravação."""
    k = min(1.0, SW / w, SH / h)
    w, h = w * k, h * k
    x = min(max(cx - w / 2, 0), SW - w)
    y = min(max(cy - h / 2, 0), SH - h)
    return x, y, w, h


def fracoes(r, SW, SH):
    x, y, w, h = r
    return [round(x / SW, 5), round(y / SH, 5), round(w / SW, 5), round(h / SH, 5)]


def recorte_jogo(SW, SH, painel_aspecto, foco=0.5):
    """Jogo: altura toda, largura na proporção do painel, centrado em `foco` (fração da largura)."""
    return encaixar(foco * SW, SH / 2, SH * painel_aspecto, SH, SW, SH)


def recorte_cam(rosto, SW, SH, painel_aspecto):
    """rosto = (cx, cy, h) em px -> recorte da câmera na proporção do painel de cima."""
    cx, cy, h = rosto
    altura = h * FOLGA_ROSTO
    return encaixar(cx, cy, altura * painel_aspecto, altura, SW, SH)


def rosto_parado(caixas, SW):
    """A câmera do canto: rosto pequeno que fica no mesmo lugar (≥ 60% das detecções a menos de 8% da largura da mediana).
    Caixas (x, y, w, h em px) -> (cx, cy, h) ou None. Rosto de personagem do jogo anda e fica de fora."""
    ok = [(c[0] + c[2] / 2, c[1] + c[3] / 2, c[3]) for c in caixas if 0 < c[2] < ROSTO_MAX * SW]
    if len(ok) < 5:
        return None
    mx, my = statistics.median(c[0] for c in ok), statistics.median(c[1] for c in ok)
    perto = [c for c in ok if abs(c[0] - mx) <= 0.08 * SW and abs(c[1] - my) <= 0.08 * SW]
    if len(perto) < 0.6 * len(ok):
        return None
    return (statistics.median(c[0] for c in perto), statistics.median(c[1] for c in perto), statistics.median(c[2] for c in perto))


def achar_rosto(proj, arq, dur):
    if not TRACK.is_file():
        sys.exit("erro: video-vfx/scripts/track_rosto.py não encontrado; instale a video-vfx ou passe --cam x,y,w,h")
    caixas, falhas = [], []
    for frac in (0.2, 0.5, 0.8):
        ini = max(0.0, dur * frac - JANELA_S / 2)
        try:
            r = subprocess.run([sys.executable, str(TRACK), "%s#%.2f-%.2f" % (arq, ini, ini + JANELA_S), "--modo", "rosto",
                                "--projeto", str(proj), "--plano", "gameplay_cam%02d" % int(frac * 100)], capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired:
            falhas.append("track_rosto passou de 15 min")
            continue
        linhas = r.stdout.strip().splitlines()
        m = re.search(r"(?:ok:|Já existe \(mesma entrada\):) (.+?)(?: \(\d+ quadros.*)?$", linhas[-1] if linhas else "")
        t = ler(m.group(1).strip()) if m and not r.returncode else None
        if t is None:
            falhas.append((r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["sem mensagem"])[-1][:160])
        caixas += [(p["x"], p["y"], p["w"], p["h"]) for p in (t or {}).get("track", []) if p.get("ok")]
    if len(falhas) == 3:
        sys.exit("erro: o detector de rosto falhou (%s). Rode `python3 <skills>/video-vfx/scripts/vfx_doctor.py`, ou passe --cam x,y,w,h" % falhas[0])
    return caixas


def ler_cam(txt, SW, SH):
    v = [float(x) for x in txt.split(",")]
    if len(v) != 4:
        sys.exit("erro: --cam pede x,y,w,h")
    return v if all(x <= 1.0 for x in v) else [v[0] / SW, v[1] / SH, v[2] / SW, v[3] / SH]


def previa(arq, t, lay, SW, SH, W, H, saida):
    """Quadro composto pelo ffmpeg (só para conferir o recorte; o vídeo é montado pelo HyperFrames)."""
    px = lambda r: "crop=%d:%d:%d:%d" % (r[2] * SW, r[3] * SH, r[0] * SW, r[1] * SH)  # noqa: E731
    if lay["tipo"] == "dividido":
        hc = round(H * lay["proporcao"])
        fc = "[0:v]split[a][b];[a]%s,scale=%d:%d[c];[b]%s,scale=%d:%d[j];[c][j]vstack,drawbox=y=%d:w=iw:h=4:color=yellow:t=fill" % (
            px(lay["cam"]), W, hc, px(lay["jogo"]), W, H - hc, hc - 2)
    elif lay["tipo"] == "desfocado":
        fc = "[0:v]split[a][b];[a]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,boxblur=30,eq=brightness=-0.25[f];[b]scale=%d:-2[j];[f][j]overlay=(W-w)/2:(H-h)/2" % (W, H, W, H, W)
    else:
        fc = "[0:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % t, "-i", str(arq), "-frames:v", "1", "-filter_complex", fc, "-q:v", "3", str(saida)], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--tipo", choices=("dividido", "desfocado", "cheio"), default="dividido")
    ap.add_argument("--cam", help="câmera do rosto: x,y,w,h em pixels da gravação ou frações")
    ap.add_argument("--proporcao", type=float, default=0.4, help="altura do painel do rosto (0,2–0,6; usual 0,28–0,4)")
    ap.add_argument("--foco", type=float, default=0.5, help="centro do recorte do jogo (fração da largura)")
    ap.add_argument("--legenda", choices=("emenda", "baixo"), default="emenda")
    ap.add_argument("--prevista", type=float, help="segundo da gravação para a prévia (padrão: o meio)")
    a = ap.parse_args()
    proj = Path(a.projeto)
    edl = ler(proj / "plano/edl.json")
    if not edl:
        sys.exit("erro: sem plano/edl.json (rode cortar.py antes)")
    fontes = list(edl["fontes"].values())
    if len(fontes) > 1:
        print("aviso: %d gravações no corte; o layout usa a 1ª (%s) para achar a câmera e vale para todas" % (len(fontes), fontes[0]["arquivo"]))
    arq = proj / (fontes[0].get("proxy") or fontes[0]["arquivo"])
    SW, SH, dur = tamanho(arq)
    W, H = edl["largura"], edl["altura"]
    if not 0.2 <= a.proporcao <= 0.6:
        sys.exit("erro: --proporcao entre 0,2 e 0,6")
    lay = {"tipo": a.tipo}
    if a.tipo == "dividido":
        hc = round(H * a.proporcao)
        asp_cam, asp_jogo = W / hc, W / (H - hc)
        if a.cam:
            x, y, w, h = ler_cam(a.cam, SW, SH)
            w, h = w * SW, h * SH
            cw, ch = (h * asp_cam, h) if w / h > asp_cam else (w, w / asp_cam)  # por dentro do retângulo dado: nada do jogo entra
            cam = encaixar(x * SW + w / 2, y * SH + h / 2, cw, ch, SW, SH)
        else:
            ros = rosto_parado(achar_rosto(proj, arq, dur), SW)
            if not ros:
                sys.exit("erro: não achei uma câmera de rosto parada na gravação. Sem câmera: --tipo desfocado; ou passe --cam x,y,w,h")
            cam = recorte_cam(ros, SW, SH, asp_cam)
        lay.update({"proporcao": a.proporcao, "cam": fracoes(cam, SW, SH), "jogo": fracoes(recorte_jogo(SW, SH, asp_jogo, a.foco), SW, SH),
                    "legenda": a.legenda, "fonte_px": [SW, SH]})
        if cam[2] < W * 0.4:
            print("aviso: a câmera do rosto tem %d px de largura e vai ampliar %.1fx: fica menos nítida que o jogo" % (cam[2], W / cam[2]))
    edl["layout"] = lay
    (proj / "plano/edl.json").write_text(json.dumps(edl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    saida = proj / "plano/gameplay/layout.jpg"
    saida.parent.mkdir(parents=True, exist_ok=True)
    previa(arq, a.prevista if a.prevista is not None else dur / 2, lay, SW, SH, W, H, saida)
    print("layout %s gravado no plano/edl.json%s" % (a.tipo, "; câmera %s, jogo %s (frações)" % (lay["cam"], lay["jogo"]) if a.tipo == "dividido" else ""))
    print("prévia: %s (mostre ao usuário; ajuste com --cam, --proporcao ou --foco)" % saida)


if __name__ == "__main__":
    main()
