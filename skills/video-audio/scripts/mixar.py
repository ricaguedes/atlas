#!/usr/bin/env python3
"""mixar.py: única fonte de som do vídeo. Voz + trilha (ducking) + sfx -> audio/mix.wav, loudnorm 2 passes (-14 LUFS / -1 dBTP).

Uso: mixar.py [--projeto DIR] [--narracao audio/narracao.wav] [--trilha ARQ] [--sfx-dir audio/sfx]
              [--shotlist plano/shotlist.json] [--saida audio/mix.wav] [--lufs -14] [--tp -1] [--duck-db 12]
              [--trilha-lufs -22] [--sfx-db -12] [--recuo-db 6] [--limpar-voz] [--duracao-s S] [--relatorio ARQ.json]
              [--trilha-licenca "<licença> — <url>"] [--sfx-licenca "<licença> — <url>"]
SFX do shotlist: "nome" (entra no início do plano), "nome@fim" (ancorado no fim do plano), "nome@2.5" (2,5 s depois
do início). Nomes canônicos: whoosh whip hit riser pop ding click sub-drop; outro nome é erro. Sem arquivo em
<sfx-dir>/nome.* o som é sintetizado (audio/.cache/sfx). Whoosh em transicao_saida whip/zoom é automático, centrado
na emenda (início do plano seguinte + T/2, T=10). A trilha recua 6 dB nos 5 frames antes de cada hit/sub-drop.
Os sintéticos têm 3 tomadas por nome, reveladas em ordem (a n-ésima vez que o nome aparece usa a tomada n mod 3). O
ataque de cada som de impacto é medido (1ª amostra a -30 dB do pico) e o transiente cai no instante do evento.
Sem audio/narracao.wav usa audio/voz_editada.wav (caminho editar); sem nenhuma o mix sai só com trilha e sfx.
Requer ffmpeg e Python 3.9+ (só stdlib). Saída: medidas no terminal (e JSON com --relatorio).
"""
from __future__ import annotations

import argparse
import array
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import _sfx

EXTS = _sfx.EXTS
LIMITE_SFX_S = 2.5        # mais de 1 sfx a cada 2,5 s soa genérico (o whoosh automático conta): aviso
RECUO_FRAMES = 5          # a trilha recua nos 5 frames antes de cada impacto (hit, sub-drop)
T_TRANSICAO = 10          # frames de whip/zoom (contrato do shotlist)
ff, duracao = _sfx.ffmpeg, _sfx.duracao


def loudnorm_json(entrada: List[str], filtro: str, alvo: float = -16.0, tp: float = -1.5) -> dict:
    err = ff(entrada + ["-af", "%s,loudnorm=I=%s:TP=%s:LRA=11:print_format=json" % (filtro, alvo, tp), "-f", "null", "-"])
    return json.loads(err[err.rindex("{"):err.rindex("}") + 1])


def achar_trilha(base: Path, arg: Optional[str]) -> Optional[Path]:
    if arg:
        p = (base / arg) if not Path(arg).is_absolute() else Path(arg)
        if not p.exists():
            sys.exit("erro: trilha não encontrada: %s" % p)
        return p
    for e in EXTS:
        if (base / "audio" / ("trilha" + e)).exists():
            return base / "audio" / ("trilha" + e)
    return None


def media_db(arq: Path, janelas: List[Tuple[float, float]]) -> Optional[float]:
    if not janelas:
        return None
    expr = "+".join("between(t,%.3f,%.3f)" % j for j in janelas)
    err = ff(["-i", str(arq), "-af", "aselect='%s',volumedetect" % expr, "-f", "null", "-"])
    m = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else None


def medir_final(arq: Path) -> Dict[str, float]:
    err = ff(["-i", str(arq), "-af", "ebur128=peak=true", "-f", "null", "-"])
    resumo = err[err.rindex("Summary:"):]
    pega = lambda rx: float(re.search(rx, resumo).group(1))  # noqa: E731
    return {"lufs": pega(r"I:\s+(-?[\d.]+) LUFS"), "lra": pega(r"LRA:\s+([\d.]+) LU"), "true_peak_dbtp": pega(r"Peak:\s+(-?[\d.]+) dBFS")}




def eventos_sfx(shot: dict, sfx_dir: Path, cache_dir: Path, t_trans: int, avisos: List[str]) -> List[dict]:
    """Eventos de som do shotlist: {nome, arquivo, t (s, início da reprodução), externo, auto, plano}."""
    fps = float(shot["fps"])
    planos = shot["planos"]
    ev: List[dict] = []
    vez: Dict[str, int] = {}                 # quantas vezes cada nome já apareceu: escolhe a tomada sintética
    atq: Dict[Path, float] = {}

    def som(nome: str) -> Tuple[Path, bool]:
        vez[nome] = vez.get(nome, 0) + 1
        return _sfx.obter(nome, sfx_dir, cache_dir, (vez[nome] - 1) % _sfx.VARIACOES)
    for i, p in enumerate(planos):
        if p.get("inicio_frame") is None:
            avisos.append("plano %s sem inicio_frame (rode cronometrar.py); sfx ignorados" % p["id"])
            continue
        ini, fim = p["inicio_frame"] / fps, (p["inicio_frame"] + p["duracao_frames"]) / fps
        for item in p.get("sfx") or []:
            nome, _, quando = item.partition("@")
            arq, externo = som(nome)
            if quando == "fim":
                t = fim - (duracao(arq) if nome in _sfx.TERMINAM_NO_FIM else 0.0)
            elif quando:
                try:
                    t = ini + float(quando)
                except ValueError:
                    sys.exit("erro: sfx '%s' (plano %s): depois de @ use 'fim' ou segundos (ex.: 2.5)" % (item, p["id"]))
            else:
                t = ini
            if nome not in _sfx.TERMINAM_NO_FIM:     # impacto/ponto: o transiente (não o início do arquivo) cai no instante pedido
                t -= atq.setdefault(arq, _sfx.ataque(arq))
            ev.append({"nome": nome, "arquivo": arq, "t": max(0.0, t), "externo": externo, "auto": False, "plano": p["id"]})
        seguinte = planos[i + 1] if i + 1 < len(planos) else None
        if p.get("transicao_saida") in ("whip", "zoom") and seguinte is not None:
            if seguinte.get("inicio_frame") is None:
                continue
            arq, externo = som("whoosh")
            centro = (seguinte["inicio_frame"] + t_trans / 2.0) / fps       # a emenda: o plano seguinte começa em inicio_frame
            ev.append({"nome": "whoosh", "arquivo": arq, "t": max(0.0, centro - duracao(arq) / 2), "externo": externo, "auto": True, "plano": p["id"]})
    return ev


def janelas_recuo(ev: List[dict], fps: float) -> List[Tuple[float, float]]:
    """[início, fim] em s dos RECUO_FRAMES antes de cada hit/sub-drop."""
    return sorted((max(0.0, e["t"] - RECUO_FRAMES / fps), e["t"]) for e in ev if e["nome"] in _sfx.IMPACTOS)


def expr_recuo(janelas: List[Tuple[float, float]], db: float, rampa: float = 0.02) -> str:
    """Ganho (expressão do ffmpeg) com rampa de 20 ms em cada ponta: 1 fora das janelas, -db dentro."""
    g = 10 ** (-abs(db) / 20.0)
    soma = "+".join("clip(min((t-%.4f)/%.3f,(%.4f-t)/%.3f),0,1)" % (a, rampa, b, rampa) for a, b in janelas)
    return "1-%.4f*min(1,%s)" % (1 - g, soma)


def piso_ruido_db(arq: Path) -> float:
    """Piso de ruído: percentil 10 do nível em janelas de 50 ms. Sem pausas de verdade (acima de -45 dBFS) devolve -50; mínimo -70."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-ac", "1", "-ar", "48000", "-f", "f32le", "pipe:1"], capture_output=True).stdout   # 48 kHz: o nf do afftdn é de banda cheia
    a = array.array("f")
    a.frombytes(raw[: len(raw) // 4 * 4])
    niveis = sorted(10 * math.log10(sum(v * v for v in a[i:i + 2400]) / 2400 + 1e-12) for i in range(0, len(a) - 2400, 2400))
    p10 = niveis[len(niveis) // 10] if niveis else -50.0
    return -50.0 if p10 > -45.0 else max(-70.0, p10)       # sem pausas de verdade: valor conservador


def cadeia_voz(limpar: bool, piso_db: float = -50.0) -> str:
    base = "acompressor=threshold=-20dB:ratio=2:attack=10:release=120"
    if not limpar:
        return "highpass=f=80," + base
    modelo = os.environ.get("ARNNDN_MODELO", "")
    rede = "arnndn=m=%s," % modelo.replace("\\", "/").replace(":", "\\:") if modelo and Path(modelo).is_file() else ""
    # voz de celular: corta rumble, tira chiado (rede neural se houver modelo, senão FFT), de-esser, presença, compressão mais firme
    return ("highpass=f=100," + rede + "afftdn=nr=14:nf=%.0f," % piso_db + "deesser=i=0.4:m=0.5:f=0.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
            "acompressor=threshold=-22dB:ratio=3:attack=8:release=120")


def registrar_licenca(base: Path, arq: Path, texto: Optional[str], padrao: str, avisos: List[str]) -> bool:
    """licencas.md: `- <caminho>: <licença> — <fonte>`. Linha que já existe (ex.: gravada pelo acervo, com autor e crédito) nunca
    é trocada, só o marcador "A CONFIRMAR" é: a flag de licença vale para arquivo de fora do acervo.
    Devolve True se a linha segue "A CONFIRMAR"."""
    try:
        caminho = arq.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        caminho = str(arq)
    f = base / "licencas.md"
    linhas = [x for x in f.read_text(encoding="utf-8").split("\n") if x] if f.exists() else []
    i = next((k for k, x in enumerate(linhas) if x.startswith("- %s:" % caminho)), -1)
    if i >= 0 and "A CONFIRMAR" not in linhas[i]:
        if texto and linhas[i] != "- %s: %s" % (caminho, texto):
            avisos.append("licencas.md já tem a linha de %s; mantida (a flag de licença é só para arquivo de fora do acervo)" % caminho)
        return False
    nova = "- %s: %s" % (caminho, texto or padrao)
    if i >= 0:
        linhas[i] = nova
    else:
        linhas.append(nova)
    f.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return "A CONFIRMAR" in nova


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Mix final: voz + trilha com ducking + sfx, loudnorm 2 passes.")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--narracao", default="audio/narracao.wav", help="caminho editar: audio/voz_editada.wav; ausente = sem voz")
    ap.add_argument("--trilha", help="padrão: audio/trilha.(wav|mp3|m4a|ogg|flac); sem arquivo = mix só de voz e sfx")
    ap.add_argument("--sfx-dir", default="audio/sfx", help="arquivos aqui (nome canônico) vencem o som sintético")
    ap.add_argument("--shotlist", default="plano/shotlist.json")
    ap.add_argument("--palavras", default="audio/palavras.json", help="janelas de fala para medir o ducking")
    ap.add_argument("--saida", default="audio/mix.wav")
    ap.add_argument("--lufs", type=float, default=-14.0, help="alvo integrado (-14 redes; -16 YouTube/podcast)")
    ap.add_argument("--tp", type=float, default=-1.0, help="true peak máximo, dBTP")
    ap.add_argument("--voz-lufs", type=float, default=-16.0, help="nível da voz antes do mix final")
    ap.add_argument("--trilha-lufs", type=float, default=-22.0, help="nível da trilha onde não há voz")
    ap.add_argument("--duck-db", type=float, default=12.0, help="quanto a trilha abaixa sob a voz")
    ap.add_argument("--sfx-db", type=float, default=-12.0, help="nível base dos sfx (cada som soma o seu ajuste relativo)")
    ap.add_argument("--recuo-db", type=float, default=6.0, help="recuo da trilha antes de hit/sub-drop (0 desliga)")
    ap.add_argument("--limpar-voz", action="store_true", help="voz de celular: chiado, de-esser, presença, compressão firme")
    ap.add_argument("--fade-in-s", type=float, default=0.5)
    ap.add_argument("--fade-out-s", type=float, default=1.5)
    ap.add_argument("--duracao-s", type=float, help="padrão: max(narração, fim do shotlist)")
    ap.add_argument("--trilha-licenca", help='"<licença> — <url>" gravado em licencas.md; só para trilha de fora do acervo (linha existente não é trocada)')
    ap.add_argument("--sfx-licenca", help='"<licença> — <url>" dos arquivos de sfx do usuário')
    ap.add_argument("--relatorio", help="grava as medidas em JSON")
    a = ap.parse_args(argv)
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg não encontrado (mac: brew install ffmpeg | Windows: winget install Gyan.FFmpeg)")
    base = Path(a.projeto)
    narr = base / a.narracao
    avisos: List[str] = []
    voz_cortada = base / "audio" / "voz_editada.wav"
    if not narr.exists() and a.narracao == ap.get_default("narracao") and voz_cortada.exists():   # caminho editar / vfx com fala do material
        narr = voz_cortada
        avisos.append("sem audio/narracao.wav: usei audio/voz_editada.wav como voz")
    shot = json.loads((base / a.shotlist).read_text(encoding="utf-8")) if (base / a.shotlist).exists() else None
    fps = float(shot["fps"]) if shot else 30.0
    dur = duracao(narr) if narr.exists() else 0.0
    if shot and shot["planos"] and shot["planos"][-1].get("inicio_frame") is not None:
        u = shot["planos"][-1]
        dur = max(dur, (u["inicio_frame"] + u["duracao_frames"]) / fps)
    dur = a.duracao_s or dur
    trilha = achar_trilha(base, a.trilha)
    ev = eventos_sfx(shot, base / a.sfx_dir, base / "audio" / ".cache" / "sfx", T_TRANSICAO, avisos) if shot else []
    if ev and dur / len(ev) < LIMITE_SFX_S:
        avisos.append("%d sfx em %.0f s (1 a cada %.1f s): mais de 1 a cada %.1f s soa genérico; tire os que não têm causa na tela" % (len(ev), dur, dur / len(ev), LIMITE_SFX_S))
    if not narr.exists():
        avisos.append("sem narração (%s): mix só de trilha e sfx" % narr.name)
    if dur <= 0 or not (narr.exists() or trilha or ev):
        sys.exit("erro: nada para mixar (sem narração, trilha ou sfx; rode cronometrar.py ou informe --duracao-s)")
    rel: Dict[str, object] = {"duracao_s": round(dur, 2), "trilha": str(trilha) if trilha else None, "voz": None}
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        entradas: List[Path] = []
        # 1) voz: limpeza, ganho para voz-lufs, estéreo, dura até o fim
        if narr.exists():
            cadeia = cadeia_voz(a.limpar_voz, piso_ruido_db(narr) if a.limpar_voz else -50.0)
            m = loudnorm_json(["-i", str(narr)], cadeia, a.voz_lufs)
            g_voz = a.voz_lufs - float(m["input_i"])
            ff(["-i", str(narr), "-af", "%s,volume=%.2fdB,pan=stereo|c0=c0|c1=c0,apad=whole_dur=%.3f" % (cadeia, g_voz, dur), "-t", "%.3f" % dur, "-c:a", "pcm_f32le", str(T / "voz.wav")])
            rel["voz"] = {"lufs_original": round(float(m["input_i"]), 1), "ganho_db": round(g_voz, 1), "lufs_apos": a.voz_lufs, "limpar_voz": a.limpar_voz}
            entradas.append(T / "voz.wav")
        # 2) trilha: loop, fades, ganho, ducking sob a voz, recuo antes dos impactos
        if trilha:
            fi, fo = a.fade_in_s, max(0.0, dur - a.fade_out_s)
            pre = ["-stream_loop", "-1", "-i", str(trilha), "-t", "%.3f" % dur]
            f0 = "aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=%.2f,afade=t=out:st=%.2f:d=%.2f" % (fi, fo, a.fade_out_s)
            alvo_t = a.trilha_lufs if narr.exists() else a.lufs - 2.0      # sem voz a trilha é o corpo do mix: -2 LU do alvo
            mt = loudnorm_json(pre, f0, alvo_t)
            g_t = alvo_t - float(mt["input_i"])
            ff(pre + ["-af", "%s,volume=%.2fdB" % (f0, g_t), "-c:a", "pcm_f32le", str(T / "mus.wav")])
            info = {"lufs_original": round(float(mt["input_i"]), 1), "ganho_db": round(g_t, 1), "lufs_sem_voz": alvo_t}
            fim = T / "mus.wav"
            if narr.exists():
                razao = 4.0
                thr = min(1.0, max(0.000976563, 10 ** ((-20.0 - a.duck_db / (1 - 1 / razao)) / 20)))
                ff(["-i", str(T / "mus.wav"), "-i", str(T / "voz.wav"), "-filter_complex",
                    "[0:a][1:a]sidechaincompress=threshold=%.5f:ratio=%s:attack=60:release=350:knee=2.8:detection=rms[o]" % (thr, razao),
                    "-map", "[o]", "-c:a", "pcm_f32le", str(T / "mus_d.wav")])
                fim = T / "mus_d.wav"
                jan: List[Tuple[float, float]] = []
                pj = base / a.palavras
                if pj.exists():
                    jan = [(f["inicio_ms"] / 1000 + 0.15, f["fim_ms"] / 1000 - 0.15) for f in json.loads(pj.read_text(encoding="utf-8"))["falas"] if f["fim_ms"] - f["inicio_ms"] > 900]
                sem, com = media_db(T / "mus.wav", jan), media_db(T / "mus_d.wav", jan)
                info.update({"ducking_medido_db": round(sem - com, 1) if sem is not None and com is not None else None, "ducking_pedido_db": a.duck_db})
            rec = janelas_recuo(ev, fps) if a.recuo_db > 0 else []
            if rec:
                ff(["-i", str(fim), "-af", "asetnsamples=n=256:p=0,volume='%s':eval=frame" % expr_recuo(rec, a.recuo_db), "-c:a", "pcm_f32le", str(T / "mus_r.wav")])
                fim = T / "mus_r.wav"
                info["recuos"] = [{"de_s": round(x, 3), "ate_s": round(y, 3)} for x, y in rec]
            rel["trilha_info"] = info
            entradas.append(fim)
            if registrar_licenca(base, trilha, a.trilha_licenca, "A CONFIRMAR — trilha sem licença registrada (use --trilha-licenca)", avisos):
                avisos.append("trilha sem licença confirmada em licencas.md; sem licença clara, não publique")
        # 3) sfx: um adelay por evento
        if ev:
            ins, filtros, rots = [], [], []
            for k, e in enumerate(ev):
                ins += ["-i", str(e["arquivo"])]
                ms = int(round(e["t"] * 1000))
                filtros.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,volume=%.1fdB,adelay=%d|%d[s%d]" % (k, a.sfx_db + _sfx.NIVEL_REL[e["nome"]], ms, ms, k))
                rots.append("[s%d]" % k)
            filtros.append("%samix=inputs=%d:normalize=0:duration=longest,apad=whole_dur=%.3f[o]" % ("".join(rots), len(ev), dur))
            ff(ins + ["-filter_complex", ";".join(filtros), "-map", "[o]", "-t", "%.3f" % dur, "-c:a", "pcm_f32le", str(T / "sfx.wav")])
            entradas.append(T / "sfx.wav")
            rel["sfx"] = [{"nome": e["nome"], "inicio_s": round(e["t"], 3), "plano": e["plano"], "origem": "automático" if e["auto"] else "shotlist",
                           "som": "arquivo" if e["externo"] else "sintético"} for e in sorted(ev, key=lambda x: x["t"])]
            for arq in sorted({e["arquivo"] for e in ev if e["externo"]}):
                if registrar_licenca(base, arq, a.sfx_licenca, "A CONFIRMAR — sfx do usuário sem licença registrada (use --sfx-licenca)", avisos):
                    avisos.append("sfx %s sem licença confirmada em licencas.md" % arq.name)
        # 4) soma e loudnorm em 2 passes
        ins = [x for e in entradas for x in ("-i", str(e))]
        ff(ins + ["-filter_complex", "amix=inputs=%d:normalize=0:duration=longest,atrim=0:%.3f[o]" % (len(entradas), dur), "-map", "[o]", "-c:a", "pcm_f32le", str(T / "bus.wav")])
        alvo = "I=%s:TP=%s:LRA=11" % (a.lufs, a.tp)
        medir = lambda arq: json.loads((lambda e: e[e.rindex("{"):e.rindex("}") + 1])(ff(["-i", str(arq), "-af", "loudnorm=%s:print_format=json" % alvo, "-f", "null", "-"])))  # noqa: E731
        p1 = medir(T / "bus.wav")
        falta = a.lufs - float(p1["input_i"])
        if float(p1["input_tp"]) + falta > a.tp:      # os picos (sfx, graves) não deixam chegar ao alvo: sobe o ganho e limita antes do loudnorm
            teto = 10 ** ((a.tp - 0.7) / 20.0)
            ff(["-i", str(T / "bus.wav"), "-af", "volume=%.2fdB,alimiter=limit=%.4f:attack=5:release=60:level=disabled" % (falta, teto), "-c:a", "pcm_f32le", str(T / "bus_l.wav")])
            (T / "bus_l.wav").replace(T / "bus.wav")
            rel["limitador_db"] = round(falta, 1)
            p1 = medir(T / "bus.wav")
        med = "measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s" % (p1["input_i"], p1["input_tp"], p1["input_lra"], p1["input_thresh"], p1["target_offset"])
        saida = base / a.saida
        saida.parent.mkdir(parents=True, exist_ok=True)
        ff(["-i", str(T / "bus.wav"), "-af", "loudnorm=%s:%s:linear=true,aresample=48000" % (alvo, med), "-c:a", "pcm_s16le", "-ar", "48000", str(saida)])
        rel["passe1"] = {"lufs": float(p1["input_i"]), "true_peak_dbtp": float(p1["input_tp"]), "lra": float(p1["input_lra"])}
    final = medir_final(saida)
    rel["final"] = final
    rel["aprovado"] = abs(final["lufs"] - a.lufs) <= 1.0 and final["true_peak_dbtp"] <= a.tp + 0.1
    rel["avisos"] = avisos
    imprimir(rel, a, saida)
    if a.relatorio:
        Path(a.relatorio).write_text(json.dumps(rel, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if rel["aprovado"] else 3


def imprimir(rel: dict, a: argparse.Namespace, saida: Path) -> None:
    f, v = rel["final"], rel["voz"]
    print("mix: %s (%.2fs, 48 kHz estéreo 16 bit)" % (saida, rel["duracao_s"]))
    if v:
        print("voz: %.1f LUFS -> %+.1f dB -> %.1f LUFS%s" % (v["lufs_original"], v["ganho_db"], v["lufs_apos"], " (limpeza de voz ligada)" if v["limpar_voz"] else ""))
    if "trilha_info" in rel:
        t = rel["trilha_info"]
        duck = "; ducking pedido %.0f dB, medido %s dB" % (t["ducking_pedido_db"], t["ducking_medido_db"]) if "ducking_pedido_db" in t else ""
        print("trilha: %.1f LUFS -> %+.1f dB -> %.1f LUFS sem voz%s; %d recuo(s) antes de impactos" % (t["lufs_original"], t["ganho_db"], t["lufs_sem_voz"], duck, len(t.get("recuos", []))))
    for s in rel.get("sfx", []):
        print("sfx: %-9s em %.3fs (plano %s, %s, %s)" % (s["nome"], s["inicio_s"], s["plano"], s["origem"], s["som"]))
    p = rel["passe1"]
    if "limitador_db" in rel:
        print("limitador: ganho de %+.1f dB com teto em %.1f dBTP (os picos não deixavam chegar ao alvo)" % (rel["limitador_db"], a.tp - 0.7))
    print("loudnorm passe 1 (antes): %.1f LUFS, pico %.1f dBTP, LRA %.1f" % (p["lufs"], p["true_peak_dbtp"], p["lra"]))
    print("FINAL medido: %.1f LUFS (alvo %.0f), true peak %.1f dBTP (limite %.0f), LRA %.1f LU -> %s" % (f["lufs"], a.lufs, f["true_peak_dbtp"], a.tp, f["lra"], "APROVADO" if rel["aprovado"] else "FORA DO ALVO"))
    for w in rel["avisos"]:
        print("aviso: " + w)


if __name__ == "__main__":
    sys.exit(main())
