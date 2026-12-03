#!/usr/bin/env python3
"""QA autônomo de um vídeo renderizado: mede, procura defeitos, gera folha de contato
e stills e escreve saidas/revisao/relatorio.md (formato em video/references/contratos.md).

Uso:
  qa.py VIDEO.mp4 [--shotlist plano/shotlist.json] [--palavras audio/palavras.json]
                   [--brief plano/brief.json] [--edl plano/edl.json] [--saida saidas/revisao]
  qa.py VIDEO.mp4 --passe 1 --reusar --critico critico_p01.md   (só refaz o relatório)
Cada passe grava pNN_critico_prompt.md (prompt pronto do agente crítico, montado de references/critico.md).
Passes: o 1º e o do render final (nome AAAA-MM-DD_<projeto>_<formato>_vNN.mp4) não contam como correção; o render
final é retranscrito (whisper da video-audio, se já instalado) e comparado com palavras.json.
Exit: 0 aprovado, 1 corrigir, 2 erro de uso/arquivo, 3 limite de passes.
Com palavras.json, também confere se alguma fala termina cortada no meio da palavra (energia da voz no fim da fala).
Precisa de ffmpeg e ffprobe no PATH (mac: brew install ffmpeg; Windows: winget install Gyan.FFmpeg).
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from array import array
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

MAX_CORRECOES = 3
MAX_STILLS = 40
MAX_EMENDAS = 20       # stills de emendas checar|inseguro do edl.json
MAX_TIRAS = 12         # tiras de movimento (além da do gancho)
TIRA_QUADROS = 8
MIDIAS = (".mp4", ".mov", ".webm", ".mkv", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".wav", ".mp3", ".m4a", ".glb", ".vrm")
EDL = "plano/edl.json"
SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOME_FINAL = re.compile(r"^\d{4}-\d{2}-\d{2}_[a-z0-9-]+_[a-z0-9-]+_v(\d{2})\.mp4$")
TIPO_FINAL = "Tipo: render final"
JANELA_EMENDA = 0.3    # palavra perdida a ±0,3 s de uma emenda = erro
JANELA_PALAVRA = 1.0   # a palavra ouvida pode estar até 1 s do tempo do palavras.json
TAXA_PCM = 16000       # amostragem para medir a energia da voz (a energia é guardada por bloco de 1 ms)
QUADRO_S = 0.005       # a voz é medida em quadros de 5 ms
SILENCIO_DB = -45.0    # abaixo disto por 40 ms seguidos a voz acabou
FIM_ALTO_DB = -35.0    # palavra cortada: nos últimos 20 ms antes do silêncio a voz ainda está acima disto...
FIM_CORPO_DB = 10.0    # ...e a menos de 10 dB do volume da fala (fim natural já decaiu 15 a 29 dB, o cortado fica a 0 a 12)
PAUSA_FALA_S = 0.25    # pausa entre palavras que também fecha uma fala


def sair(msg, cod=2):
    sys.stderr.write("qa.py: %s\n" % msg)
    sys.exit(cod)


def rodar(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, encoding="utf-8", errors="replace")


def exigir_ffmpeg():
    for n in ("ffmpeg", "ffprobe"):
        if not shutil.which(n):
            sair("%s não encontrado. Instale: mac `brew install ffmpeg`; Windows `winget install Gyan.FFmpeg`." % n)


def fracao(s):
    try:
        a, b = s.split("/")
        return float(a) / float(b) if float(b) else 0.0
    except (ValueError, AttributeError):
        return 0.0


def sondar(path):
    r = rodar(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path])
    if r.returncode != 0:
        sair("ffprobe não leu %s: %s" % (path, r.stderr.strip()[-200:]))
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not v:
        sair("%s não tem trilha de vídeo" % path)
    fmt = d.get("format", {})
    dur = float(fmt.get("duration") or v.get("duration") or 0)
    return {
        "duracao": dur, "largura": int(v["width"]), "altura": int(v["height"]),
        "fps": fracao(v.get("avg_frame_rate")) or fracao(v.get("r_frame_rate")),
        "codec_v": v.get("codec_name"), "pix_fmt": v.get("pix_fmt"),
        "audio": a is not None, "codec_a": a.get("codec_name") if a else None,
        "tamanho_mb": round(int(fmt.get("size") or os.path.getsize(path)) / 1048576.0, 2),
    }


def pares(inicios, fins, dur):
    return [(float(s), float(fins[i]) if i < len(fins) else dur) for i, s in enumerate(inicios)]


def analisar(path, info):
    """Uma única passada do ffmpeg: preto, congelado, silêncio e loudness."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf",
           "blackdetect=d=0.25:pix_th=0.10,freezedetect=n=-60dB:d=1.0"]
    if info["audio"]:
        cmd += ["-af", "silencedetect=n=-50dB:d=0.5,ebur128=peak=true:framelog=quiet"]
    else:
        cmd += ["-an"]
    r = rodar(cmd + ["-f", "null", "-"])
    if r.returncode != 0:
        sair("ffmpeg falhou na análise: %s" % r.stderr.strip()[-300:])
    log, dur = r.stderr, info["duracao"]
    res = {
        "pretos": [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", log)],
        "congelados": pares(re.findall(r"freeze_start: ([\d.]+)", log), re.findall(r"freeze_end: ([\d.]+)", log), dur),
        "silencios": [(max(0.0, a), b) for a, b in pares(re.findall(r"silence_start: (-?[\d.]+)", log),
                                                         re.findall(r"silence_end: ([\d.]+)", log), dur)],
        "lufs": None, "lra": None, "pico": None,
    }
    if info["audio"]:
        resumo = log.split("Summary:")[-1]
        def num(rx):
            m = re.search(rx, resumo)
            if not m:
                return None
            return -99.0 if "inf" in m.group(1) else float(m.group(1))
        res["lufs"] = num(r"\bI:\s+(-?[\d.]+|-inf) LUFS")
        res["lra"] = num(r"LRA:\s+(-?[\d.]+|-inf) LU")
        res["pico"] = num(r"Peak:\s+(-?[\d.]+|-inf) dBFS")
    return res


def cortes_por_cena(path):
    """Sem shotlist com frames: acha trocas de cena (aproximado)."""
    r = rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an", "-vf",
               "scale=160:-2,select='gt(scene,0.30)',showinfo", "-f", "null", "-"])
    return sorted(set(round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)))


def carregar_json(path, nome):
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        sair("não consegui ler %s (%s): %s" % (nome, path, e))


def fmt_t(t):
    return "%d:%04.1f" % (int(t // 60), t % 60)


def linha_planos(shot, fps, dur, path, info_cortes):
    """Lista de (id, ini_s, fim_s, falas) e se os tempos são exatos (frames) ou aproximados."""
    if shot and shot.get("planos"):
        pl = shot["planos"]
        f = shot.get("fps") or fps
        if all(isinstance(p.get("inicio_frame"), int) and isinstance(p.get("duracao_frames"), int) for p in pl):
            return [(p.get("id"), p["inicio_frame"] / float(f), (p["inicio_frame"] + p["duracao_frames"]) / float(f),
                     p.get("falas") or []) for p in pl], True
        t, out = 0.0, []
        for p in pl:
            d = p.get("duracao_s_estimada") or 0
            out.append((p.get("id"), t, t + d, p.get("falas") or []))
            t += d
        return out, False
    cortes = info_cortes()
    marcas = [0.0] + [c for c in cortes if 0.3 < c < dur - 0.3] + [dur]
    return [("c%02d" % (i + 1), marcas[i], marcas[i + 1], []) for i in range(len(marcas) - 1)], False


def plano_de(t, linha):
    for pid, ini, fim, _ in linha:
        if ini - 1e-6 <= t < fim:
            return pid
    return linha[-1][0] if linha and t >= linha[-1][2] else None


def _simulado(j):
    try:
        if os.path.getsize(j) > 262144:
            return False
        d = json.load(open(j, encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and d.get("simulado") is True


def achar_simulados(raiz, shot):
    """Mídia gerada em modo simulado (placeholder): `<arquivo>.json` ou `<nome>.json` ao lado com "simulado": true.
    Olha o `midia` de cada plano do shotlist e o que os motores veem: hf/** e remotion/public/** (segue os links). Devolve caminhos relativos à raiz."""
    if not raiz:
        return []
    achados = {}

    def checa(media, mostrar):
        real = os.path.realpath(media)
        if real in achados or not os.path.isfile(media):
            return
        for j in (media + ".json", os.path.splitext(media)[0] + ".json"):
            if os.path.isfile(j) and _simulado(j):
                achados[real] = os.path.relpath(mostrar, raiz).replace(os.sep, "/")
                return

    for p in (shot or {}).get("planos") or []:
        m = p.get("midia")
        if isinstance(m, str) and m and m != EDL:
            checa(os.path.join(raiz, m.split("#")[0]), os.path.join(raiz, m.split("#")[0]))
    vistos = set()
    for base in (os.path.join(raiz, "hf"), os.path.join(raiz, "remotion", "public")):
        for dp, dn, fn in os.walk(base, followlinks=True):
            real = os.path.realpath(dp)
            if real in vistos:
                dn[:] = []
                continue
            vistos.add(real)
            dn[:] = [d for d in dn if d not in ("node_modules", ".git") and not d.startswith(".")]
            for f in fn:
                if os.path.splitext(f)[1].lower() in MIDIAS:
                    checa(os.path.join(dp, f), os.path.join(dp, f))
    return sorted(achados.values())


def edl_do_plano(shot, linha):
    """Início (s) da timeline do edl.json na composição: o plano com midia plano/edl.json (0 sem shotlist)."""
    for p in (shot or {}).get("planos") or []:
        if p.get("midia") == EDL:
            return next((ini for pid, ini, _, _ in linha if pid == p.get("id")), 0.0)
    return 0.0


def emendas_do_edl(edl, inicio):
    """Emendas checar|inseguro entre trechos consecutivos da timeline: [{t, classe, de, para}] (t em s na composição).
    A classe vem do corte registrado em `cortes` cujo ponto bate com o fim do trecho de antes (ou o início do de depois)."""
    ordem, out, acc = ("ok", "checar", "inseguro"), [], 0
    tr = (edl or {}).get("trechos") or []
    for a, b in zip(tr, tr[1:]):
        acc += a["fim_ms"] - a["inicio_ms"]
        cls = "ok"
        for c in edl.get("cortes") or []:
            bate = (c.get("fonte") == a.get("fonte") and abs(c.get("inicio_ms", -9) - a["fim_ms"]) <= 1) or \
                   (c.get("fonte") == b.get("fonte") and abs(c.get("fim_ms", -9) - b["inicio_ms"]) <= 1)
            if bate and c.get("emenda") in ordem and ordem.index(c["emenda"]) > ordem.index(cls):
                cls = c["emenda"]
        if cls != "ok":
            out.append({"t": round(inicio + acc / 1000.0, 3), "classe": cls, "de": a.get("id"), "para": b.get("id")})
    return out


def esperados(a, info, shot, palavras, brief, edl=None):
    e = {"largura": None, "altura": None, "fps": None, "duracao": None, "tol": None, "fonte": None, "minimo": None}
    for k in ("largura", "altura", "fps"):
        for fonte in (getattr(a, k), (shot or {}).get(k), (brief or {}).get(k)):
            if fonte:
                e[k] = fonte
                break
    if a.escala and e["largura"] and e["altura"]:
        e["largura"] = int(round(e["largura"] * a.escala / 2.0) * 2)
        e["altura"] = int(round(e["altura"] * a.escala / 2.0) * 2)
    fps = e["fps"] or info["fps"] or 30
    pl = (shot or {}).get("planos") or []
    if a.duracao:
        e["duracao"], e["tol"], e["fonte"] = a.duracao, 2.0 / fps, "--duracao"
    elif pl and all(isinstance(p.get("inicio_frame"), int) and isinstance(p.get("duracao_frames"), int) for p in pl):
        ult = pl[-1]
        e["duracao"], e["tol"], e["fonte"] = (ult["inicio_frame"] + ult["duracao_frames"]) / float(fps), 2.0 / fps, "shotlist (frames)"
    elif edl and isinstance(edl.get("duracao_ms"), (int, float)) and (not pl or all(
            p.get("midia") == EDL or isinstance(p.get("duracao_s_estimada"), (int, float)) for p in pl)):
        # sem frames no shotlist: a timeline do edl.json vale pelo plano que a usa (ou pelo vídeo todo)
        s = edl["duracao_ms"] / 1000.0 + sum(p["duracao_s_estimada"] for p in pl if p.get("midia") != EDL)
        so_edl = all(p.get("midia") == EDL for p in pl)
        e["duracao"], e["tol"], e["fonte"] = s, (2.0 / fps if so_edl else s * 0.15), "edl.json (duracao_ms)" + ("" if so_edl else " + planos, ±15%")
    elif pl and all(isinstance(p.get("duracao_s_estimada"), (int, float)) for p in pl):
        s = sum(p["duracao_s_estimada"] for p in pl)
        e["duracao"], e["tol"], e["fonte"] = s, s * 0.15, "shotlist (estimado, ±15%)"
    elif brief and brief.get("duracao_alvo_s"):
        e["duracao"], e["tol"], e["fonte"] = brief["duracao_alvo_s"], brief["duracao_alvo_s"] * 0.15, "brief (alvo, ±15%)"
    if palavras and palavras.get("falas"):
        fim = max(f.get("fim_ms", 0) for f in palavras["falas"]) / 1000.0 + a.offset_audio_s
        e["minimo"] = fim
        if e["duracao"] is None:
            e["duracao"], e["tol"], e["fonte"] = None, None, "palavras (fim da última fala)"
    return e


def sem_audio_ok(a, brief):
    if a.sem_audio:
        return True
    if brief:
        voz = (brief.get("voz") or {}).get("provedor")
        return voz == "nenhuma" and "sem" in str(brief.get("musica", "")).lower()
    return False


def checar(a, info, ana, esp, linha, exato, shot, palavras, brief):
    M, P = [], []   # medidas, problemas

    def med(nome, valor, esperado, ok):
        M.append({"nome": nome, "valor": valor, "esperado": esperado, "ok": ok})

    def prob(grav, tipo, ini, fim, texto, correcao):
        P.append({"gravidade": grav, "tipo": tipo, "t_ini": ini, "t_fim": fim, "texto": texto, "correcao": correcao,
                  "plano": plano_de(ini, linha) if ini is not None else None, "imagem": None})

    fps = info["fps"] or 30
    dur = info["duracao"]
    # --- arquivo
    if esp["largura"] and esp["altura"]:
        ok = (info["largura"], info["altura"]) == (esp["largura"], esp["altura"])
        med("resolução", "%dx%d" % (info["largura"], info["altura"]), "%dx%d" % (esp["largura"], esp["altura"]), ok)
        if not ok:
            prob("ERRO", "resolucao", None, None, "resolução %dx%d, esperado %dx%d" % (info["largura"], info["altura"], esp["largura"], esp["altura"]),
                 "ajuste width/height da composição Remotion e renderize de novo")
    else:
        med("resolução", "%dx%d" % (info["largura"], info["altura"]), "sem referência", None)
    if esp["fps"]:
        ok = abs(info["fps"] - esp["fps"]) < 0.01
        med("fps", "%.2f" % info["fps"], str(esp["fps"]), ok)
        if not ok:
            prob("ERRO", "fps", None, None, "fps %.2f, esperado %s" % (info["fps"], esp["fps"]), "ajuste fps da composição e renderize de novo")
    else:
        med("fps", "%.2f" % info["fps"], "sem referência", None)
    if esp["duracao"]:
        ok = abs(dur - esp["duracao"]) <= esp["tol"] + 1e-6
        med("duração", "%.2f s" % dur, "%.2f s ±%.2f (%s)" % (esp["duracao"], esp["tol"], esp["fonte"]), ok)
        if not ok:
            prob("ERRO", "duracao", None, None, "duração %.2f s, esperado %.2f s ±%.2f" % (dur, esp["duracao"], esp["tol"]),
                 "confira durationInFrames da composição e a soma dos planos do shotlist")
    else:
        med("duração", "%.2f s" % dur, "sem referência", None)
    if esp["minimo"] is not None:
        ok = dur >= esp["minimo"] - 1.0 / fps
        med("cobre a narração", "%.2f s" % dur, "≥ %.2f s (fim da última fala)" % esp["minimo"], ok)
        if not ok:
            prob("ERRO", "duracao", esp["minimo"], None, "vídeo termina antes da narração (%.2f s < %.2f s)" % (dur, esp["minimo"]),
                 "estenda a composição até o fim da última fala + respiro")
        elif dur - esp["minimo"] > 4.0:
            prob("AVISO", "duracao", esp["minimo"], dur, "%.1f s de vídeo depois da última fala" % (dur - esp["minimo"]), "encurte a cartela final ou confirme que é intencional")
    for nome, val, ideal in (("codec de vídeo", info["codec_v"], "h264"), ("pixel format", info["pix_fmt"], "yuv420p")):
        med(nome, str(val), ideal, val == ideal)
        if val != ideal:
            prob("AVISO", "formato", None, None, "%s é %s (esperado %s)" % (nome, val, ideal), "renderize com --codec=h264 --pixel-format=yuv420p")
    # --- áudio
    if not info["audio"]:
        permitido = sem_audio_ok(a, brief)
        med("áudio", "ausente", "presente", True if permitido else False)
        if not permitido:
            prob("ERRO", "audio", None, None, "o arquivo não tem trilha de áudio", "confira se audio/mix.wav entrou na composição (<Audio>) e renderize de novo")
    else:
        med("codec de áudio", str(info["codec_a"]), "aac", info["codec_a"] == "aac")
        L, T = ana["lufs"], ana["pico"]
        if L is None or L <= -69:
            med("loudness integrado", "sem sinal", "%.0f LUFS" % a.lufs, False)
            prob("ERRO", "loudness", None, None, "áudio sem sinal audível (mudo)", "refaça o mix (video-audio) e confira o volume dos <Audio> na composição")
        else:
            ok = abs(L - a.lufs) <= a.tol_lufs
            med("loudness integrado", "%.1f LUFS" % L, "%.0f ±%g LUFS" % (a.lufs, a.tol_lufs), ok)
            if not ok:
                prob("ERRO", "loudness", None, None, "loudness %.1f LUFS (alvo %.0f ±%g): %s" % (L, a.lufs, a.tol_lufs, "alto demais" if L > a.lufs else "baixo demais"),
                     "refaça o mix com loudnorm de 2 passes (video-audio); não use só o volume do Remotion")
        if T is not None:
            ok = T <= a.pico
            med("pico (true peak)", "%.1f dBTP" % T, "≤ %.0f dBTP" % a.pico, ok)
            if not ok:
                prob("ERRO", "pico", None, None, "true peak %.1f dBTP acima de %.0f" % (T, a.pico), "aplique limitador/loudnorm com TP=-1.5 no mix (video-audio)")
        if ana["lra"] is not None and ana["lra"] > 14:
            prob("AVISO", "loudness", None, None, "variação de volume (LRA) %.1f LU: trechos muito altos e muito baixos" % ana["lra"], "equalize narração e trilha (ducking)")
        for ini, fim in ana["silencios"]:
            if fim - ini >= a.silencio_max:
                prob("ERRO", "silencio", ini, fim, "silêncio de %.1f s" % (fim - ini), "preencha com trilha/narração ou corte o trecho (video-audio)")
            elif fim - ini >= 1.0:
                prob("AVISO", "silencio", ini, fim, "silêncio de %.1f s" % (fim - ini), "confirme se é pausa intencional")
        if palavras:
            for f in palavras.get("falas", []):
                i0, i1 = f["inicio_ms"] / 1000.0 + a.offset_audio_s, f["fim_ms"] / 1000.0 + a.offset_audio_s
                cob = sum(max(0.0, min(i1, fim) - max(i0, ini)) for ini, fim in ana["silencios"])
                if i1 > i0 and cob / (i1 - i0) > 0.5:
                    prob("ERRO", "fala_muda", i0, i1, "fala %s cai em silêncio (%.0f%% do trecho)" % (f.get("id"), 100 * cob / (i1 - i0)),
                         "narração faltando ou desalinhada: confira o <Audio> da narração e o offset")
    # --- imagem
    for ini, fim in ana["pretos"]:
        d = fim - ini
        borda = ini <= 0.05 or fim >= dur - 0.1
        if (borda and d > 0.6) or (not borda and d >= 0.3):
            prob("ERRO", "preto", ini, fim, "tela preta por %.1f s" % d, "plano sem mídia ou render falhou: confira o Sequence e a mídia desse plano")
        else:
            prob("AVISO", "preto", ini, fim, "preto de %.2f s%s" % (d, " na borda (fade?)" if borda else ""), "confirme que é fade intencional")
    for ini, fim in ana["congelados"]:
        d = fim - ini
        if any(min(fim, f2) - max(ini, i2) >= 0.8 * d for i2, f2 in ana["pretos"]):
            continue   # preto sólido também "congela": já reportado como preto
        grav = "ERRO" if d >= a.congelado_max else "AVISO"
        prob(grav, "congelado", ini, fim, "imagem congelada por %.1f s" % d, "adicione movimento (zoom lento, parallax, texto animado) ou troque a mídia (video-motion)")
    # --- fala x plano (só com tempos exatos)
    if shot and palavras and exato:
        mapa = dict((f.get("id"), f) for f in palavras.get("falas", []))
        for pid, ini, fim, falas in linha:
            for fid in falas:
                f = mapa.get(fid)
                if not f:
                    continue
                t0 = f["inicio_ms"] / 1000.0 + a.offset_audio_s
                if not (ini - 0.35 <= t0 < fim):
                    prob("ERRO", "dessincronia", t0, None, "fala %s começa em %s, fora do plano %s (%s a %s)" % (fid, fmt_t(t0), pid, fmt_t(ini), fmt_t(fim)),
                         "recalcule inicio_frame/duracao_frames a partir de palavras.json (video-audio)")
    P.sort(key=lambda p: (p["t_ini"] is not None, p["t_ini"] or 0.0))
    return M, P


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:24] or "x"


def pontos_stills(info, linha, problemas, emendas=()):
    """Instantes a olhar, em ordem de prioridade: problemas, gancho, final, CTA, trocas de plano."""
    dur = info["duracao"]
    cand = []
    for p in problemas:
        if p["t_ini"] is not None:
            fim = p["t_fim"] if p["t_fim"] else p["t_ini"]
            cand.append((min(dur - 0.05, (p["t_ini"] + fim) / 2.0), "problema-" + p["tipo"]))
    cand += [(t, "gancho") for t in (0.0, 0.5, 1.0, 1.5) if t < dur]
    cand += [(max(0.0, dur - 1.0), "final"), (max(0.0, dur - 0.1), "ultimo")]
    if linha:
        pid, ini, fim, _ = linha[-1]
        cand.append(((ini + fim) / 2.0, "cta-" + slug(str(pid))))
    for e in sorted(emendas, key=lambda e: e["classe"] != "inseguro")[:MAX_EMENDAS]:
        cand.append((min(dur - 0.05, e["t"] + 0.1), "emenda-%s-%s" % (e["classe"], slug(str(e["para"])))))
    if linha:
        for pid, ini, fim, _ in linha[1:]:
            cand.append((min(dur - 0.05, ini + min(0.25, (fim - ini) / 2.0)), "troca-" + slug(str(pid))))
    out = []
    for t, r in cand:
        if t < 0 or any(abs(t - t2) < 0.2 for t2, _ in out):
            continue
        out.append((round(t, 2), r))
        if len(out) >= MAX_STILLS:
            break
    return sorted(out)


def gerar_stills(path, pontos, saida, pre):
    feitos = []
    for t, rot in pontos:
        arq = "%s_still_%06.2f_%s.jpg" % (pre, t, rot)
        r = rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1",
                   "-vf", "scale='if(gte(iw,ih),960,540)':-2", "-q:v", "3", os.path.join(saida, arq)])
        if r.returncode == 0 and os.path.isfile(os.path.join(saida, arq)):
            feitos.append({"t": t, "motivo": rot, "arquivo": arq})
    return feitos


def transicoes_do_shot(shot, linha):
    """[(t, id do plano que entra, tipo)] nas emendas entre planos. Com shotlist só as com transição (whip, fade, zoom);
    sem transição declarada (cenas detectadas), todas."""
    tipos = dict((p.get("id"), p.get("transicao_saida") or "corte") for p in (shot or {}).get("planos") or [])
    out = []
    for ant, atual in zip(linha, linha[1:]):
        tipo = tipos.get(ant[0], "corte") if tipos else "corte"
        if tipo != "corte" or not tipos:
            out.append((atual[1], atual[0], tipo))
    return out


def gerar_tiras(path, info, linha, transicoes, saida, pre):
    """Tiras de movimento: TIRA_QUADROS quadros seguidos em uma imagem (4 por linha, 2 linhas), no 1º 1,5 s e em cada
    transição (de 0,1 s antes até 0,5 s depois da emenda). Para o crítico ver o movimento, que um still não mostra."""
    dur, feitas = info["duracao"], []
    jan = [(0.0, 1.5, "gancho")] + [(max(0.0, t - 0.1), t + 0.5, "%s-%s" % (tipo, slug(str(pid)))) for t, pid, tipo in transicoes[:MAX_TIRAS]]
    larg = "if(gte(iw,ih),320,240)"
    for ini, fim, rot in jan:
        fim = min(fim, dur - 0.05)
        if fim <= ini:
            continue
        arq = "%s_tira_%06.2f_%s.jpg" % (pre, ini, rot)
        vf = "fps=%.5f,scale='%s':-2,tile=4x2:padding=4:color=black" % ((TIRA_QUADROS - 1.0) / (fim - ini), larg)
        r = rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % ini, "-t", "%.3f" % (fim - ini + 0.3),
                   "-i", path, "-vf", vf, "-frames:v", "1", "-q:v", "3", os.path.join(saida, arq)])
        if r.returncode == 0 and os.path.isfile(os.path.join(saida, arq)):
            feitas.append({"inicio": round(ini, 2), "fim": round(fim, 2), "motivo": rot, "arquivo": arq})
    return feitas


def folha_contato(path, info, saida, pre):
    """Grade de ~24 quadros em uma imagem. Devolve (arquivo, intervalo_s, colunas) ou None."""
    dur = info["duracao"]
    vertical = info["altura"] >= info["largura"]
    cols, larg = (6, 180) if vertical else (4, 320)
    inter = max(0.5, round(dur / 24.0 + 0.04, 1))
    n = int(math.ceil(dur / inter))
    linhas = max(1, int(math.ceil(n / float(cols))))
    arq = pre + "_folha.jpg"
    base = "fps=1/%s,scale=%d:-2" % (inter, larg)
    rodape = "tile=%dx%d:padding=4:color=black" % (cols, linhas)
    rotulo = ",drawtext=text='%{pts\\:flt}s':x=4:y=4:fontsize=16:fontcolor=white:box=1:boxcolor=0x00000099"
    for vf in (base + rotulo + "," + rodape, base + "," + rodape):
        r = rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-vf", vf,
                   "-frames:v", "1", "-q:v", "3", os.path.join(saida, arq)])
        if r.returncode == 0 and os.path.isfile(os.path.join(saida, arq)):
            return {"arquivo": arq, "intervalo_s": inter, "colunas": cols, "rotulos": vf != base + "," + rodape}
    return None


def normalizar(txt):
    t = unicodedata.normalize("NFD", txt.lower())
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in t if not unicodedata.combining(c)))


def retranscrever(video):
    """Caption[] do whisper da video-audio (large-v3-turbo, senão small) ou (None, motivo). Nunca instala nada."""
    w = os.path.join(SKILLS, "video-audio", "scripts", "whisper.mjs")
    if not (os.path.isfile(w) and shutil.which("node")):
        return None, "sem node ou sem a skill video-audio"
    js = ("const m = await import(process.env.QA_W); const mod = ['large-v3-turbo', 'small'].find((x) => m.whisperPronto(x));"
          "if (!mod) { console.log('NAO'); process.exit(0); }"
          "const r = await m.transcreverArquivo(process.env.QA_V, {modelo: mod}); console.log(JSON.stringify(r.captions));")
    r = subprocess.run(["node", "--input-type=module", "-e", js], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
                       encoding="utf-8", errors="replace", env=dict(os.environ, QA_W=Path(w).as_uri(), QA_V=os.path.abspath(video)))
    out = (r.stdout or "").strip().splitlines()
    if r.returncode != 0 or not out:
        return None, "whisper falhou: " + (r.stderr or "").strip()[-150:]
    if out[-1] == "NAO":
        return None, "whisper não instalado (node <skills>/video-audio/scripts/whisper.mjs instalar)"
    return json.loads(out[-1]), None


def palavras_perdidas(palavras, captions, desloc):
    """Palavras de palavras.json sem palavra parecida (>= 60%) na transcrição do arquivo a até 1 s do seu tempo. Fora:
    nomes/marcas (maiúscula fora do início da fala) e palavras de até 2 letras. Só as palavras ESPERADAS são procuradas:
    palavra a mais na transcrição (whisper inventa "tchau" por cima da música depois da última fala) nunca é problema.
    Devolve (conferidas, [(t, texto)])."""
    esp = []
    for f in palavras.get("falas") or []:
        for i, w in enumerate(f.get("palavras") or []):
            txt = w.get("texto", "")
            n = normalizar(txt)
            if len(n) > 2 and not (i and re.search(r"[A-ZÀ-Ý]", txt)):
                esp.append((n, w.get("inicio_ms", 0) / 1000.0 + desloc, txt))
    ouv = [(x, c.get("startMs", 0) / 1000.0) for c in captions for x in normalizar(c.get("text", "")).split()]
    perdidas = [(t, txt) for n, t, txt in esp if not any(
        abs(t - t2) <= JANELA_PALAVRA and (n in o or SequenceMatcher(None, n, o).ratio() >= 0.6) for o, t2 in ouv)]
    return len(esp), perdidas


def deslocamento(palavras, offset, inicio_edl):
    """Segundos a somar ao tempo do palavras.json para achar a palavra no vídeo."""
    return offset + (inicio_edl if palavras.get("fonte") == "audio/voz_editada.wav" else 0.0)


def ler_pcm(path):
    """Soma acumulada da energia (quadrado das amostras) por bloco de 1 ms do áudio de `path` (mono, TAXA_PCM): array('d'), lido do
    ffmpeg em pedaços (memória proporcional a 8 KB por segundo de áudio). None se o ffmpeg não leu."""
    por_ms = TAXA_PCM // 1000
    p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(TAXA_PCM), "-f", "s16le", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    acc, total, sobra = array("d", [0.0]), 0.0, array("h")
    while True:
        b = p.stdout.read(65536)
        if not b:
            break
        x = array("h")
        x.frombytes(b[:len(b) // 2 * 2])
        if sys.byteorder == "big":
            x.byteswap()
        sobra.extend(x)
        for i in range(0, len(sobra) - por_ms + 1, por_ms):
            total += sum(v * v for v in sobra[i:i + por_ms])
            acc.append(total)
        sobra = sobra[len(sobra) // por_ms * por_ms:]
    p.stdout.close()
    if sobra:
        total += sum(v * v for v in sobra)
        acc.append(total)
    return acc if p.wait() == 0 and len(acc) > 1 else None


def nivel_db(acc, t0, t1):
    """RMS (dBFS) de [t0, t1] s; -100 se a janela é vazia ou cai fora do arquivo."""
    i0, i1 = max(0, int(round(t0 * 1000))), min(len(acc) - 1, int(round(t1 * 1000)))
    if i1 <= i0:
        return -100.0
    rms = math.sqrt((acc[i1] - acc[i0]) / float((i1 - i0) * (TAXA_PCM // 1000))) / 32768.0
    return 20 * math.log10(rms) if rms > 1e-5 else -100.0


def fins_de_fala(palavras):
    """[(fim_s, id da fala, últimas palavras)]: o fim de cada fala e o de cada frase dentro dela (pausa >= PAUSA_FALA_S)."""
    out = []
    for f in palavras.get("falas") or []:
        ws = f.get("palavras") or []
        if not ws:
            if f.get("fim_ms") is not None:
                out.append((f["fim_ms"] / 1000.0, f.get("id"), ""))
            continue
        for i, w in enumerate(ws):
            if i == len(ws) - 1 or ws[i + 1].get("inicio_ms", 0) - w.get("fim_ms", 0) >= PAUSA_FALA_S * 1000:
                out.append((w.get("fim_ms", 0) / 1000.0, f.get("id"), " ".join(x.get("texto", "") for x in ws[max(0, i - 2):i + 1])))
    return out


def fim_cortado(acc, fim):
    """(E, corpo) em dB se a voz acaba de repente perto de `fim` (s): acha, de fim-100 ms a fim+200 ms, o 1º silêncio (40 ms abaixo
    de SILENCIO_DB); E = energia dos 20 ms antes dele, corpo = volume da fala (percentil 90 do último 1,5 s). Cortada = E > FIM_ALTO_DB
    e a menos de FIM_CORPO_DB do corpo. Voz que decai antes do silêncio, que continua depois da janela ou que já tinha acabado
    não acusa. Calibrado em narração TTS real: fim natural fica 15 a 29 dB abaixo do corpo, corte seco 0 a 12 dB."""
    t0 = max(0.0, fim - 0.10)
    f = [nivel_db(acc, t0 + k * QUADRO_S, t0 + (k + 1) * QUADRO_S) for k in range(int(round(0.30 / QUADRO_S)))]
    k0 = next((k for k in range(len(f) - 7) if all(x < SILENCIO_DB for x in f[k:k + 8])), None)
    if not k0:
        return None
    ult = f[max(0, k0 - 4):k0]
    e = 10 * math.log10(sum(10 ** (x / 10.0) for x in ult) / len(ult))
    h0 = max(0.0, fim - 1.5)
    h = sorted(nivel_db(acc, h0 + k * QUADRO_S, h0 + (k + 1) * QUADRO_S) for k in range(int(round((fim - h0) / QUADRO_S))))
    corpo = h[int(len(h) * 0.9)] if h else -100.0
    return (e, corpo) if e > FIM_ALTO_DB and e > corpo - FIM_CORPO_DB else None


def falas_cortadas(audio, palavras, desloc, na_voz=True):
    """Fala cortada no meio da palavra: ver `fim_cortado`. `na_voz`: o arquivo é a fonte do palavras.json (tempos dela); senão é
    o mix ou o vídeo, e o tempo é o do vídeo (palavras + desloc). Devolve (conferidas, [(t no vídeo, id, E, corpo, texto)]) ou None
    se não conseguiu ler o áudio."""
    acc = ler_pcm(audio)
    if acc is None:
        return None
    fins = fins_de_fala(palavras)
    cortadas = []
    for t, fid, txt in fins:
        r = fim_cortado(acc, t if na_voz else t + desloc)
        if r:
            cortadas.append((t + desloc, fid, r[0], r[1], txt))
    return len(fins), cortadas


def checar_fala_cortada(video, raiz, palavras, desloc, linha, medidas, problemas):
    """Mede o fim de cada fala na voz (fonte do palavras.json; senão narracao.wav ou voz_editada.wav) ou, na falta dela, no
    audio/mix.wav ou no áudio do vídeo."""
    def aqui(rel):
        p = os.path.join(raiz, rel) if raiz else None
        return p if p and os.path.isfile(p) else None
    fonte = palavras.get("fonte")
    voz = aqui(fonte) if fonte else (aqui("audio/narracao.wav") or aqui("audio/voz_editada.wav"))
    alvos = ([(voz, True)] if voz else []) + [(aqui("audio/mix.wav"), False), (video, False)]
    for arq, na_voz in alvos:
        res = falas_cortadas(arq, palavras, desloc, na_voz) if arq else None
        if res is not None:
            break
    else:
        medidas.append({"nome": "fim das falas", "valor": "não medido", "esperado": "áudio ilegível", "ok": None})
        return
    n, cortadas = res
    if not cortadas and arq != voz:
        # no mix a trilha cobre o silêncio depois do corte: sem corte achado não prova que não há
        medidas.append({"nome": "fim das falas", "valor": "não medido (sem voz isolada)", "esperado": "voz decai antes do silêncio", "ok": None})
        problemas.append({"gravidade": "AVISO", "tipo": "fala_cortada", "t_ini": None, "t_fim": None, "plano": None, "imagem": None,
                          "texto": "fim das falas não medido: sem a voz isolada (fonte do palavras.json) só há o mix, onde a trilha esconde o corte",
                          "correcao": "mantenha audio/narracao.wav ou audio/voz_editada.wav no projeto e rode o QA de novo; confira a última palavra de cada fala de ouvido"})
    else:
        medidas.append({"nome": "fim das falas", "valor": "%d de %d sem corte" % (n - len(cortadas), n),
                        "esperado": "voz decai antes do silêncio (%s)" % os.path.basename(arq), "ok": not cortadas})
    for t, fid, e, corpo, txt in cortadas:
        problemas.append({"gravidade": "ERRO", "tipo": "fala_cortada", "t_ini": t, "t_fim": None, "plano": plano_de(t, linha), "imagem": None,
                          "texto": "fala %s termina cortada: a voz está a %.0f dBFS (volume da fala %.0f) até o silêncio, sem decair: palavra cortada (últimas palavras: %r)" % (fid, e, corpo, txt),
                          "correcao": "estenda o fim do trecho ou da faixa de voz até a palavra acabar (+ respiro): fonte da narração/edl.json (video-audio / video-editar), não no mix"})


def cortes_do_edl(edl, inicio):
    acc, out = 0, []
    for t in ((edl or {}).get("trechos") or [])[:-1]:
        acc += t["fim_ms"] - t["inicio_ms"]
        out.append(inicio + acc / 1000.0)
    return out


def checar_retranscricao(video, palavras, edl, inicio_edl, offset, medidas, problemas):
    caps, motivo = retranscrever(video)
    if caps is None:
        medidas.append({"nome": "retranscrição", "valor": "não feita", "esperado": motivo, "ok": None})
        return
    desloc = deslocamento(palavras, offset, inicio_edl)
    n, perdidas = palavras_perdidas(palavras, caps, desloc)
    cortes = cortes_do_edl(edl, inicio_edl) if edl else []
    perto = [any(abs(t - c) <= JANELA_EMENDA for c in cortes) for t, _ in perdidas]
    medidas.append({"nome": "retranscrição", "valor": "%d de %d achadas" % (n - len(perdidas), n), "esperado": "todas (fora nomes)",
                    "ok": False if any(perto) else (None if perdidas else True)})
    for (t, txt), perto in zip(perdidas, perto):
        problemas.append({"gravidade": "ERRO" if perto else "AVISO", "tipo": "palavra_perdida", "t_ini": t, "t_fim": None, "plano": None, "imagem": None,
                          "texto": "palavra %r não aparece na transcrição do arquivo%s" % (txt, " (junto de uma emenda)" if perto else ""),
                          "correcao": "emenda cortando a palavra: mova o corte no edl.json (video-editar)" if perto else "ouça o trecho: mix baixo, fala engolida ou erro do whisper"})


def prompt_critico(raiz, saida, pre):
    """Monta pNN_critico_prompt.md do modelo e do checklist de references/critico.md e da zona segura do contrato."""
    ref = open(os.path.join(SKILLS, "video-revisao", "references", "critico.md"), encoding="utf-8").read()
    modelo = re.search(r"```\n(.*?)```", ref, re.S).group(1)
    checklist = ref.split("## Checklist", 1)[1].strip()
    c = os.path.join(SKILLS, "video", "references", "contratos.md")
    zona = next((l[2:].strip() for l in open(c, encoding="utf-8") if l.startswith("- Zona segura")), "") if os.path.isfile(c) else ""
    txt = modelo.replace("<checklist>", checklist).replace("<zona>", zona or "ver contratos.md da skill video")
    txt = txt.replace("<projeto>", raiz or ".").replace("pNN", pre)
    arq = os.path.join(saida, pre + "_critico_prompt.md")
    open(arq, "w", encoding="utf-8").write(txt)
    return arq


def raiz_projeto(path):
    d = os.path.dirname(os.path.abspath(path))
    while True:
        if os.path.isdir(os.path.join(d, "plano")) or os.path.isfile(os.path.join(d, "projeto.md")):
            return d
        pai = os.path.dirname(d)
        if pai == d:
            return None
        d = pai


def secoes_antigas(rel_path):
    """{numero_do_passe: texto} do relatório existente."""
    if not os.path.isfile(rel_path):
        return {}
    txt = open(rel_path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"^## Passe (\d+)\b.*?(?=^## Passe \d+\b|\Z)", txt, re.S | re.M):
        out[int(m.group(1))] = m.group(0).rstrip() + "\n"
    return out


def imagem_do_problema(p, stills):
    if p["t_ini"] is None or not stills:
        return None
    mid = (p["t_ini"] + (p["t_fim"] or p["t_ini"])) / 2.0
    cand = [s for s in stills if s["motivo"] == "problema-" + p["tipo"] and abs(s["t"] - mid) < 0.3]
    cand = cand or [s for s in stills if abs(s["t"] - mid) < 0.5]
    return cand[0]["arquivo"] if cand else None


def tempo_txt(p, fps):
    if p["t_ini"] is None:
        return "arquivo todo", "-"
    fr = "%d" % round(p["t_ini"] * fps)
    if p["t_fim"] and p["t_fim"] - p["t_ini"] > 0.05:
        return "%s a %s" % (fmt_t(p["t_ini"]), fmt_t(p["t_fim"])), "%s a %d" % (fr, round(p["t_fim"] * fps))
    return fmt_t(p["t_ini"]), fr


def secao(passe, d, corrigidos, critico, veredito, tipo):
    info, fps = d["info"], d["info"]["fps"] or 30
    L = ["## Passe %d — Veredito: %s" % (passe, veredito), "", tipo + ".", ""]
    L.append("Arquivo: `%s` — %.2f s, %dx%d, %.2f fps, %s MB." % (d["arquivo"], info["duracao"], info["largura"], info["altura"], info["fps"], info["tamanho_mb"]))
    f = d.get("folha")
    if f:
        L.append("Folha de contato: `%s` (%d colunas, 1 quadro a cada %s s, leitura da esquerda para a direita e de cima para baixo%s)." % (
            f["arquivo"], f["colunas"], f["intervalo_s"], "" if f["rotulos"] else "; sem rótulo de tempo: quadro n = (n-1) x intervalo"))
    if d.get("tiras"):
        L.append("Tiras de movimento: %s (8 quadros seguidos por imagem, leitura da esquerda para a direita e de cima para baixo; `gancho` = 1º 1,5 s, as outras cobrem de 0,1 s antes a 0,5 s depois da transição)." % ", ".join(
            "`%s`" % t["arquivo"] for t in d["tiras"]))
    if d.get("emendas"):
        L.append("Emendas do `edl.json` a olhar (still `emenda-*`): %s." % ", ".join(
            "%s→%s em %s (%s)" % (e["de"], e["para"], fmt_t(e["t"]), e["classe"]) for e in d["emendas"]))
    L += ["", "### Problemas", ""]
    if not d["problemas"]:
        L.append("Nenhum nas checagens objetivas.")
    else:
        L += ["| # | gravidade | tempo | frame | plano | problema | correção sugerida | imagem |", "|---|---|---|---|---|---|---|---|"]
        for i, p in enumerate(d["problemas"], 1):
            t, fr = tempo_txt(p, fps)
            L.append("| %d | %s | %s | %s | %s | %s | %s | %s |" % (i, p["gravidade"], t, fr, p.get("plano") or "-", p["texto"], p["correcao"],
                                                                   "`%s`" % p["imagem"] if p.get("imagem") else "-"))
    L += ["", "### Medidas", "", "| medida | valor | esperado | ok |", "|---|---|---|---|"]
    for m in d["medidas"]:
        L.append("| %s | %s | %s | %s |" % (m["nome"], m["valor"], m["esperado"], {True: "sim", False: "NÃO", None: "-"}[m["ok"]]))
    L += ["", "### Corrigido desde o passe anterior", ""]
    L += ["- " + c for c in corrigidos] if corrigidos else ["- (nada registrado)" if passe > 1 else "- (primeiro passe)"]
    if critico:
        L += ["", "### Agente crítico", "", critico.strip()]
    L += ["", "### Limites", "",
          "Não consigo ouvir o áudio: ele foi avaliado só pelos números acima (loudness, pico, silêncio, fala x silêncio). "
          "Quadros foram vistos em stills e folha de contato, não em movimento. Uma pessoa deve ouvir e assistir antes de publicar.", ""]
    return "\n".join(L) + "\n"


def veredito_final(d, critico):
    v = "corrigir" if any(p["gravidade"] == "ERRO" for p in d["problemas"]) else "aprovado"
    if critico is not None:
        m = re.search(r"VEREDITO:\s*(aprovado|corrigir)", critico, re.I)
        if not m or m.group(1).lower() == "corrigir":
            v = "corrigir"
    return v


def main():
    ap = argparse.ArgumentParser(description="QA de um vídeo renderizado: medidas, defeitos, folha de contato, stills e relatorio.md.")
    ap.add_argument("video")
    ap.add_argument("--shotlist", help="plano/shotlist.json (padrão: o do projeto, se existir)")
    ap.add_argument("--palavras", help="audio/palavras.json (padrão: o do projeto, se existir)")
    ap.add_argument("--brief", help="plano/brief.json (padrão: o do projeto, se existir)")
    ap.add_argument("--edl", help="plano/edl.json (padrão: o do projeto, se existir): emendas e duração esperada")
    ap.add_argument("--duracao", type=float, help="duração esperada em segundos (sobrepõe o shotlist)")
    ap.add_argument("--largura", type=int)
    ap.add_argument("--altura", type=int)
    ap.add_argument("--fps", type=float)
    ap.add_argument("--escala", type=float, help="prévia em escala menor, ex.: 0.5 (a resolução esperada é multiplicada)")
    ap.add_argument("--saida", help="pasta de saída (padrão: <projeto>/saidas/revisao)")
    ap.add_argument("--passe", type=int, help="número do passe (padrão: próximo do relatorio.md)")
    ap.add_argument("--corrigido", action="append", default=[], help="o que foi corrigido desde o passe anterior (repetível)")
    ap.add_argument("--critico", help="arquivo do agente crítico (precisa de uma linha 'VEREDITO: aprovado|corrigir')")
    ap.add_argument("--reusar", action="store_true", help="não roda o ffmpeg: refaz o relatório do passe com os dados salvos")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--tol-lufs", type=float, default=1.0)
    ap.add_argument("--pico", type=float, default=-1.0, help="true peak máximo em dBTP")
    ap.add_argument("--silencio-max", type=float, default=1.5, help="silêncio a partir do qual é erro (s)")
    ap.add_argument("--congelado-max", type=float, default=2.0, help="imagem congelada a partir da qual é erro (s)")
    ap.add_argument("--offset-audio-s", type=float, default=0.0, help="atraso do áudio no vídeo, para cruzar com palavras.json")
    ap.add_argument("--sem-audio", action="store_true", help="o vídeo não deve ter áudio")
    ap.add_argument("--so-medidas", action="store_true", help="não gera folha nem stills")
    ap.add_argument("--forcar", action="store_true", help="ignora o limite de passes")
    ap.add_argument("--retranscrever", action="store_true", help="retranscreve e compara com palavras.json também fora do render final")
    ap.add_argument("--json", action="store_true", help="imprime os dados em JSON")
    a = ap.parse_args()
    exigir_ffmpeg()
    if not os.path.isfile(a.video):
        sair("vídeo não encontrado: %s" % a.video)
    raiz = raiz_projeto(a.video)
    saida = a.saida or os.path.join(raiz or os.getcwd(), "saidas", "revisao")
    os.makedirs(saida, exist_ok=True)
    rel_path = os.path.join(saida, "relatorio.md")
    antigas = secoes_antigas(rel_path)
    passe = a.passe or ((max(antigas) + 1) if antigas else 1)
    final = bool(NOME_FINAL.match(os.path.basename(a.video)))
    previas = sorted(n for n, t in antigas.items() if n != passe and TIPO_FINAL not in t)
    if not final and len(previas) > MAX_CORRECOES and not a.forcar:
        print("LIMITE: já foram %d passes de correção. Pare e mostre ao usuário o que falta (relatorio.md)." % MAX_CORRECOES)
        sys.exit(3)
    if not final:
        previas = sorted(previas + [passe])
    correcoes = max(0, len(previas) - 1)
    k = previas.index(passe) if passe in previas else None
    tipo = (TIPO_FINAL + " (não conta como correção)") if final else ("Tipo: 1º passe (não conta como correção)" if k == 0 else
                                                                      "Tipo: prévia, correção %d de %d" % (k, MAX_CORRECOES))
    pre = "p%02d" % passe
    dados_path = os.path.join(saida, pre + "_dados.json")
    if a.reusar:
        if not os.path.isfile(dados_path):
            sair("sem dados salvos do passe %d (%s): rode sem --reusar" % (passe, dados_path))
        d = json.load(open(dados_path, encoding="utf-8"))
    else:
        def achar(arg, rel):
            if arg:
                return arg
            p = os.path.join(raiz, rel) if raiz else None
            return p if p and os.path.isfile(p) else None
        shot = carregar_json(achar(a.shotlist, "plano/shotlist.json"), "shotlist")
        pal = carregar_json(achar(a.palavras, "audio/palavras.json"), "palavras")
        brief = carregar_json(achar(a.brief, "plano/brief.json"), "brief")
        edl = carregar_json(achar(a.edl, EDL), "edl")
        info = sondar(a.video)
        ana = analisar(a.video, info)
        esp = esperados(a, info, shot, pal, brief, edl)
        linha, exato = linha_planos(shot, info["fps"], info["duracao"], a.video, lambda: cortes_por_cena(a.video))
        medidas, problemas = checar(a, info, ana, esp, linha, exato, shot, pal, brief)
        if pal and info["audio"]:
            checar_fala_cortada(a.video, raiz, pal, deslocamento(pal, a.offset_audio_s, edl_do_plano(shot, linha)), linha, medidas, problemas)
        if pal and (final or a.retranscrever):
            checar_retranscricao(a.video, pal, edl, edl_do_plano(shot, linha), a.offset_audio_s, medidas, problemas)
        simulados = achar_simulados(raiz, shot)
        for m in simulados:
            problemas.append({"gravidade": "AVISO", "tipo": "simulado", "t_ini": None, "t_fim": None, "plano": None, "imagem": None,
                              "texto": "mídia simulada (placeholder, não é conteúdo real): %s" % m,
                              "correcao": "gere de verdade (com a chave de API) e escolha de novo; o entrega.py recusa a entrega"})
        problemas.sort(key=lambda p: (p["t_ini"] is not None, p["t_ini"] or 0.0))
        emendas = emendas_do_edl(edl, edl_do_plano(shot, linha)) if edl else []
        stills, folha, tiras = [], None, []
        if not a.so_medidas:
            stills = gerar_stills(a.video, pontos_stills(info, linha, problemas, emendas), saida, pre)
            folha = folha_contato(a.video, info, saida, pre)
            tiras = gerar_tiras(a.video, info, linha, transicoes_do_shot(shot, linha), saida, pre)
            for p in problemas:
                p["imagem"] = imagem_do_problema(p, stills)
        d = {"arquivo": os.path.basename(a.video), "info": info, "esperado": esp, "medidas": medidas, "problemas": problemas,
             "stills": stills, "folha": folha, "tiras": tiras, "emendas": emendas, "simulados": simulados, "planos_exatos": exato,
             "planos": [{"id": x[0], "ini": round(x[1], 3), "fim": round(x[2], 3)} for x in linha], "analise": ana}
        json.dump(d, open(dados_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    prompt = prompt_critico(raiz, saida, pre)
    critico = open(a.critico, encoding="utf-8").read() if a.critico else None
    veredito = veredito_final(d, critico)
    d["veredito"] = veredito
    antigas.pop(passe, None)
    cab = "# Relatório de revisão\n\nCorreções usadas: %d de %d (o 1º passe e o QA do render final não contam). Passe mais recente primeiro.\n\n" % (
        correcoes, MAX_CORRECOES)
    corpo = secao(passe, d, a.corrigido, critico, veredito, tipo) + "\n" + "\n".join(antigas[k] for k in sorted(antigas, reverse=True))
    with open(rel_path, "w", encoding="utf-8") as f:
        f.write(cab + corpo)
    if a.json:
        print(json.dumps(d, ensure_ascii=False, indent=1))
    else:
        info = d["info"]
        print("%s: %.2f s, %dx%d, %.2f fps, audio %s" % (d["arquivo"], info["duracao"], info["largura"], info["altura"], info["fps"], "sim" if info["audio"] else "NÃO"))
        for m in d["medidas"]:
            print("  %-20s %-14s esperado %-34s %s" % (m["nome"], m["valor"], m["esperado"], {True: "ok", False: "FALHA", None: "-"}[m["ok"]]))
        for p in d["problemas"]:
            print("%s [%s] %s -> %s" % (p["gravidade"], tempo_txt(p, info["fps"] or 30)[0], p["texto"], p["correcao"]))
        print("passe %d (%s): VEREDITO %s | relatório: %s" % (passe, tipo[6:], veredito.upper(), rel_path))
        if not critico:
            print("prompt do crítico: %s" % prompt)
    sys.exit(0 if veredito == "aprovado" else 1)


if __name__ == "__main__":
    main()
