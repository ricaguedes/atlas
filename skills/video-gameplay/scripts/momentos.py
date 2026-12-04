#!/usr/bin/env python3
"""Acha os melhores momentos de uma gravação longa de gameplay e propõe uma lista numerada para aprovar.

Uso:
  momentos.py <projeto> <video> [--perfil fortnite|generico|<arquivo.json>] [--ocr] [--max 12] [--antes 4]
              [--depois 2.5] [--juntar 10] [--sem-folhas] [--calibrar <segundos>]
Perfis ficam em ../assets/perfis/<nome>.json (padrão: generico). Só stdlib + ffmpeg/ffprobe.

Sinais (cada um vira um evento {t, tipo, forca, texto?}):
  pico_audio  volume 9 dB acima da mediana móvel (±15 s) e acima de -40 dBFS (janelas de 0,25 s)
  cena        troca de cena (ffmpeg scene > 0.3), peso baixo
  <região>    com --ocr: texto/contador lidos nas regiões do perfil (eliminação, vitória, contador...)
  fala        palavras do perfil em _organizacao/transcricoes/<nome do vídeo>.json (se existir)
Eventos a até --juntar s um do outro viram um momento; nota = soma dos pesos (+2 por eliminação extra).

Saída em <projeto>/plano/gameplay/: momentos.json, momentos.md (tabela p/ o usuário aprovar) e
folhas/m01.jpg... (4 quadros por momento; --sem-folhas pula). --calibrar T grava calibrar.png (quadro em T
com as regiões do perfil desenhadas) e sai: use para ajustar x/y/w/h do perfil numa gravação real.

OCR (macOS, ocrmac): python3 -m venv ~/.cache/estudio/ocr-venv && ~/.cache/estudio/ocr-venv/bin/pip install -U pip
&& ~/.cache/estudio/ocr-venv/bin/pip install ocrmac. Sem o pacote, o script usa o python desse venv sozinho se
ele existir; senão avisa e segue sem OCR.
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import unicodedata

PASTA = os.path.dirname(os.path.abspath(__file__))
PERFIS = os.path.join(os.path.dirname(PASTA), "assets", "perfis")
OCR_VENV_PY = os.path.expanduser("~/.cache/estudio/ocr-venv/bin/python")
OCR_COMANDO = ("python3 -m venv ~/.cache/estudio/ocr-venv && ~/.cache/estudio/ocr-venv/bin/pip install -U pip "
               "&& ~/.cache/estudio/ocr-venv/bin/pip install ocrmac")

PESOS_PADRAO = {"eliminacao": 3.0, "vitoria": 6.0, "contador": 3.0, "fala": 2.0, "pico_audio": 1.0, "cena": 0.3}
PASSO_AUDIO = 0.25      # s por janela de RMS
DELTA_DB = 9.0          # pico: acima da mediana móvel por pelo menos isso
PISO_DBFS = -40.0       # pico: e acima deste nível
MEIA_JANELA_S = 15.0    # mediana móvel: ±15 s
LIMIAR_CENA = 0.3
JANELA_MIN_S = 5.0
JANELA_MAX_S = 60.0
BONUS_MULTI = 2.0
DEDUP_REGIAO_S = 3.0
CORES_REGIOES = ["red", "lime", "yellow", "cyan", "magenta", "orange"]

def rodar(cmd):
    """Roda um comando e devolve (stdout, stderr). Erro curto se o programa não existir."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    except FileNotFoundError:
        sys.exit("erro: %s não encontrado (mac: brew install ffmpeg)" % cmd[0])
    return r.returncode, r.stdout, r.stderr


def ffmpeg(args):
    """ffmpeg silencioso; sai com erro curto se falhar."""
    cod, _, err = rodar(["ffmpeg", "-v", "error", "-nostats", "-y"] + args)
    if cod != 0:
        sys.exit("erro: ffmpeg falhou: " + err.strip()[-300:])


def duracao(arq):
    _, out, _ = rodar(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq])
    try:
        d = float(out.strip())
    except ValueError:
        sys.exit("erro: não consegui ler a duração de " + arq)
    if d <= 0:
        sys.exit("erro: vídeo sem duração: " + arq)
    return d


def tem_audio(arq):
    _, out, _ = rodar(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                       "-of", "csv=p=0", arq])
    return bool(out.strip())


def normalizar(txt):
    """Sem acento, maiúscula, só letras/dígitos/# separados por 1 espaço. 'Vitória #1!' -> 'VITORIA #1'."""
    sem = "".join(c for c in unicodedata.normalize("NFKD", txt or "") if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^A-Z0-9#]+", " ", sem.upper()).split())


def fmt_t(s):
    """Segundos -> m:ss,d (ex.: 83.4 -> 1:23,4)."""
    d = int(round(max(0.0, s) * 10))
    return "%d:%02d,%d" % (d // 600, (d // 10) % 60, d % 10)


def carregar_perfil(arg):
    """Perfil por nome (../assets/perfis/<nome>.json) ou caminho de arquivo. Completa os pesos que faltam."""
    if os.path.isfile(arg):
        caminho = arg
    else:
        caminho = os.path.join(PERFIS, arg + ".json")
        if not os.path.isfile(caminho):
            nomes = sorted(f[:-5] for f in os.listdir(PERFIS) if f.endswith(".json")) if os.path.isdir(PERFIS) else []
            sys.exit("erro: perfil '%s' não existe (disponíveis: %s; ou passe um arquivo .json)" % (arg, ", ".join(nomes) or "nenhum"))
    try:
        with open(caminho, encoding="utf-8") as f:
            p = json.load(f)
    except ValueError as e:
        sys.exit("erro: perfil inválido (%s): %s" % (caminho, e))
    p.setdefault("nome", os.path.splitext(os.path.basename(caminho))[0])
    p["regioes"] = p.get("regioes") or []
    p["falas"] = p.get("falas") or []
    p["pesos"] = dict(PESOS_PADRAO, **(p.get("pesos") or {}))
    for r in p["regioes"]:
        faltam = [k for k in ("nome", "x", "y", "w", "h", "evento") if k not in r]
        if faltam:
            sys.exit("erro: região do perfil sem %s: %s" % (", ".join(faltam), r))
    return p

def ler_niveis(txt):
    """Saída do ametadata (pts_time + RMS_level) -> [(t_inicio_da_janela, dBFS)]. Silêncio digital (-inf) = -100."""
    niveis, t = [], None
    for linha in txt.splitlines():
        m = re.search(r"pts_time:(-?[\d.]+)", linha)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"RMS_level=(\S+)", linha)
        if m and t is not None:
            try:
                db = max(-100.0, float(m.group(1)))
            except ValueError:
                db = -100.0
            niveis.append((t, db if db == db else -100.0))  # nan -> -100
            t = None
    return niveis


def medir_audio(arq):
    """RMS (dBFS) a cada 0,25 s do áudio mono 16 kHz."""
    n = int(16000 * PASSO_AUDIO)
    filtro = ("aresample=16000,aformat=channel_layouts=mono,asetnsamples=n=%d:p=0,astats=metadata=1:reset=1,"
              "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-" % n)
    cod, out, err = rodar(["ffmpeg", "-v", "error", "-nostats", "-i", arq, "-vn", "-map", "0:a:0", "-af", filtro, "-f", "null", "-"])
    if cod != 0:
        sys.exit("erro: não consegui medir o áudio: " + err.strip()[-300:])
    return ler_niveis(out)


def picos_audio(niveis, passo=PASSO_AUDIO, delta=DELTA_DB, piso=PISO_DBFS, meia=MEIA_JANELA_S, juntar_s=1.0):
    """Picos de volume: nível - mediana móvel (±meia s) >= delta e nível > piso. Devolve eventos pico_audio.

    A mediana é calculada 1 vez por segundo (bloco). Janelas vizinhas (< juntar_s entre uma e outra) viram um pico só:
    forca = a do maior (excesso em dB sobre a mediana) e t = início do trecho alto (o ataque do som).
    """
    if not niveis:
        return []
    vals = [db for _, db in niveis]
    n = len(vals)
    lado = max(1, int(round(meia / passo)))
    bloco = max(1, int(round(1.0 / passo)))
    medianas = {}
    cand = []
    for i, (t, db) in enumerate(niveis):
        if db <= piso:
            continue
        b = i // bloco
        if b not in medianas:
            c = b * bloco + bloco // 2
            medianas[b] = statistics.median(vals[max(0, c - lado):min(n, c + lado + 1)])
        excesso = db - medianas[b]
        if excesso >= delta:
            cand.append((t, excesso))
    eventos, grupo = [], []
    for t, ex in cand + [(None, None)]:
        if grupo and (t is None or t - grupo[-1][0] >= juntar_s):
            em = max(g[1] for g in grupo)
            eventos.append({"t": round(grupo[0][0], 3), "tipo": "pico_audio", "forca": round(em, 1)})
            grupo = []
        if t is not None:
            grupo.append((t, ex))
    return eventos

def trocas_de_cena(arq, limiar=LIMIAR_CENA):
    """Instantes (s) de troca de cena, pelo ffmpeg (quadro reduzido a 320 px)."""
    filtro = "scale=320:-2,select='gt(scene,%s)',showinfo" % limiar
    _, _, err = rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-an", "-vf", filtro, "-f", "null", "-"])
    return [{"t": round(float(x), 3), "tipo": "cena", "forca": 1.0} for x in re.findall(r"pts_time:(-?[\d.]+)", err)]

def casar_texto(texto, chaves):
    """Devolve a primeira chave (prefixo) que alguma palavra do texto COMEÇA com, ou None.

    Normaliza os dois lados (sem acento, maiúscula). O modo fast do OCR corta a última letra, por isso prefixo:
    'VITÓRIA ROYA' casa 'VITORIA'. Chave com espaço ('VOCE ELIMIN') casa palavras seguidas. Chave que termina
    em dígito ('#1') não casa '#12'.
    """
    t = normalizar(texto)
    if not t:
        return None
    for chave in chaves:
        k = normalizar(chave)
        if not k:
            continue
        fim = r"(?!\d)" if k[-1].isdigit() else ""
        if re.search(r"(?<![A-Z0-9#])" + re.escape(k) + fim, t):
            return chave
    return None


def ler_contador(texto):
    """Número lido de um recorte de contador, ou None se for lixo (sem dígito, mais de um número, mais de 3 dígitos)."""
    runs = re.findall(r"\d+", texto or "")
    if len(runs) != 1 or len(runs[0]) > 3:
        return None
    return int(runs[0])


def eventos_contador(leituras, confirmar=1, salto_max=5):
    """[(t, valor|None)] -> eventos quando o número SOBE: {t, forca = quanto subiu, valor}.

    Primeira leitura válida = base. Leitura None (lixo) é ignorada. Igual não é evento. Queda ou salto maior que
    `salto_max` só reajusta a base, sem evento. `confirmar` = quantas leituras seguidas com o mesmo valor novo
    para aceitá-lo (2 evita 1 leitura errada virar eliminação); o evento fica no tempo da 1ª dessas leituras.
    """
    eventos, atual, cand, n, t0 = [], None, None, 0, 0.0
    for t, v in leituras:
        if v is None:
            continue
        if atual is None or v == atual:
            atual, cand, n = v, None, 0
            continue
        if cand is not None and v == cand:
            n += 1
        else:
            cand, n, t0 = v, 1, t
        if n >= confirmar:
            if atual < v <= atual + salto_max:
                eventos.append({"t": t0, "forca": float(v - atual), "valor": v})
            atual, cand, n = v, None, 0
    return eventos


def juntar_proximos(eventos, janela=DEDUP_REGIAO_S, somar_forca=False):
    """Eventos do mesmo tipo a menos de `janela` s do anterior viram um só (o primeiro; forca soma ou fica a maior)."""
    saida = []
    for e in sorted(eventos, key=lambda x: x["t"]):
        if saida and e["t"] - saida[-1]["_ult"] < janela:
            ant = saida[-1]
            ant["forca"] = ant["forca"] + e["forca"] if somar_forca else max(ant["forca"], e["forca"])
            ant["_ult"] = e["t"]
        else:
            saida.append(dict(e, _ult=e["t"]))
    for e in saida:
        e.pop("_ult")
    return saida


def importar_ocrmac():
    """Importa o ocrmac ou devolve None (só dentro da função: o script roda sem ele)."""
    try:
        from ocrmac import ocrmac
        return ocrmac
    except ImportError:
        return None


def ler_imagem(ocrmac, caminho, confianca_min=0.3):
    """Texto de uma imagem pelo ocrmac (modo fast), juntando os blocos."""
    res = ocrmac.OCR(caminho, recognition_level="fast").recognize()
    return " ".join(t for t, c, _ in res if c >= confianca_min)


def extrair_recortes(video, regiao, fps, pasta):
    """PNGs do recorte da região (fps por segundo) em `pasta`. Devolve a lista ordenada de caminhos."""
    filtro = "fps=%g,crop=iw*%g:ih*%g:iw*%g:ih*%g" % (fps, regiao["w"], regiao["h"], regiao["x"], regiao["y"])
    ffmpeg(["-i", video, "-an", "-vf", filtro, os.path.join(pasta, "r_%07d.png")])
    return sorted(os.path.join(pasta, f) for f in os.listdir(pasta) if f.endswith(".png"))


def eventos_ocr(video, perfil, ocrmac):
    """Lê as regiões do perfil e devolve os eventos (um por aparição de texto / por alta do contador)."""
    fps = float(perfil.get("ocr_fps") or 2)
    eventos = []
    for reg in perfil["regioes"]:
        with tempfile.TemporaryDirectory(prefix="momentos_ocr_") as pasta:
            arqs = extrair_recortes(video, reg, fps, pasta)
            print("ocr %s: %d quadros..." % (reg["nome"], len(arqs)), flush=True)
            leituras = [(i / fps, ler_imagem(ocrmac, a)) for i, a in enumerate(arqs)]
        base = {"tipo": reg["evento"], "regiao": reg["nome"]}
        if reg.get("tipo") == "contador":
            nums = [(t, ler_contador(txt)) for t, txt in leituras]
            ev = eventos_contador(nums, confirmar=int(perfil.get("contador_confirmar", 2)))
            ev = juntar_proximos(ev, somar_forca=True)
            eventos += [dict(base, t=round(e["t"], 3), forca=e["forca"], texto="+%d" % e["forca"]) for e in ev]
        else:
            achados = []
            for t, txt in leituras:
                chave = casar_texto(txt, reg.get("chaves") or [])
                if chave:
                    achados.append(dict(base, t=t, forca=1.0, texto=normalizar(txt)[:30]))
            eventos += [dict(e, t=round(e["t"], 3)) for e in juntar_proximos(achados)]
    return eventos

def eventos_fala(captions, falas):
    """Palavras/expressões do perfil achadas na transcrição (Caption[]: text, startMs). Evento `fala` com o texto.

    Compara sem acento/maiúscula, palavra a palavra; cada palavra da fala casa se a palavra falada é igual ou
    começa com ela ('clipa' pega 'clipar'). Fala maior tem prioridade e as palavras casadas não valem de novo.
    """
    palavras = []
    for c in captions or []:
        for w in normalizar(c.get("text", "")).split():
            palavras.append((w, c.get("startMs", 0) / 1000.0))
    exprs = sorted(((normalizar(f).split(), f) for f in falas), key=lambda x: -len(x[0]))
    exprs = [(ws, f) for ws, f in exprs if ws]
    eventos, i = [], 0
    while i < len(palavras):
        for ws, original in exprs:
            trecho = palavras[i:i + len(ws)]
            if len(trecho) == len(ws) and all(p[0].startswith(w) for p, w in zip(trecho, ws)):
                eventos.append({"t": round(trecho[0][1], 3), "tipo": "fala", "forca": 1.0, "texto": original})
                i += len(ws) - 1
                break
        i += 1
    return eventos


def ler_transcricao(projeto, video):
    """Caption[] de _organizacao/transcricoes/<nome do vídeo>.json, ou None se não existir."""
    nome = os.path.splitext(os.path.basename(video))[0]
    caminho = os.path.join(projeto, "_organizacao", "transcricoes", nome + ".json")
    if not os.path.isfile(caminho):
        return None
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except ValueError:
        print("aviso: transcrição ilegível, sigo sem falas: " + caminho)
        return None
    return dados if isinstance(dados, list) else None

def peso_evento(ev, pesos):
    """Peso do evento pelo tipo. Pico de áudio ganha +0,1 por dB acima de 9, com teto de 2x o peso base."""
    base = float(pesos.get(ev["tipo"], 1.0))
    if ev["tipo"] == "pico_audio":
        return min(base * 2, base + 0.1 * max(0.0, ev.get("forca", DELTA_DB) - DELTA_DB))
    return base


def eliminacoes_extra(eventos):
    """Eliminações além da primeira no momento. O aviso e o contador contam a mesma morte: vale o maior dos dois."""
    avisos = sum(1 for e in eventos if e["tipo"] == "eliminacao")
    contador = int(round(sum(e.get("forca", 0) for e in eventos if e["tipo"] == "contador")))
    return max(0, max(avisos, contador) - 1)


def nota_momento(eventos, pesos):
    """Soma dos pesos + 2 por eliminação extra (multi)."""
    return round(sum(peso_evento(e, pesos) for e in eventos) + BONUS_MULTI * eliminacoes_extra(eventos), 2)


def agrupar(eventos, juntar):
    """Eventos (sem `cena`) a até `juntar` s do anterior formam um grupo. Troca de cena não puxa grupo nem o amarra."""
    grupos = []
    for e in sorted((x for x in eventos if x["tipo"] != "cena"), key=lambda x: x["t"]):
        if grupos and e["t"] - grupos[-1][-1]["t"] <= juntar:
            grupos[-1].append(e)
        else:
            grupos.append([e])
    out = []
    while grupos:  # grupo mais longo que a janela máxima: parte na maior lacuna (tiroteio contínuo não vira um momento só)
        g = grupos.pop(0)
        if len(g) > 1 and g[-1]["t"] - g[0]["t"] > JANELA_MAX_S:
            k = max(range(1, len(g)), key=lambda i: (round(g[i]["t"] - g[i - 1]["t"], 3), -abs(g[i]["t"] - (g[0]["t"] + g[-1]["t"]) / 2)))  # empate: a lacuna mais perto do meio
            grupos[:0] = [g[:k], g[k:]]
        else:
            out.append(g)
    return out


def janela(grupo, duracao_video, antes, depois, pesos):
    """(início, fim) do momento: [1º evento - antes, último + depois] dentro do vídeo; mínimo 5 s;
    acima de 60 s fica a janela de 60 s com a maior soma de pesos (empate: a mais cedo)."""
    ini = max(0.0, grupo[0]["t"] - antes)
    fim = min(duracao_video, grupo[-1]["t"] + depois)
    if fim - ini < JANELA_MIN_S:
        falta = JANELA_MIN_S - (fim - ini)
        ini, fim = ini - falta / 2.0, fim + falta / 2.0
        if ini < 0:
            ini, fim = 0.0, fim - ini
        if fim > duracao_video:
            ini, fim = ini - (fim - duracao_video), duracao_video
        return max(0.0, ini), fim
    if fim - ini > JANELA_MAX_S:
        lo, hi = ini, fim - JANELA_MAX_S
        cands = {lo, hi}
        for e in grupo:
            cands.add(min(hi, max(lo, e["t"] - antes)))
            cands.add(min(hi, max(lo, e["t"] + depois - JANELA_MAX_S)))
        melhor = max(sorted(cands), key=lambda s: sum(peso_evento(e, pesos) for e in grupo if s <= e["t"] <= s + JANELA_MAX_S))
        return melhor, melhor + JANELA_MAX_S
    return ini, fim


def montar_momentos(eventos, duracao_video, pesos, antes=4.0, depois=2.5, juntar=10.0, maximo=12):
    """Eventos -> momentos ordenados por nota (ids m01, m02...), no máximo `maximo`.

    Momento só com troca de cena não existe. As trocas de cena dentro da janela entram na nota (peso baixo).
    """
    cenas = sorted((e for e in eventos if e["tipo"] == "cena"), key=lambda x: x["t"])
    momentos = []
    for g in agrupar(eventos, juntar):
        ini, fim = janela(g, duracao_video, antes, depois, pesos)
        dentro = [e for e in g + cenas if ini <= e["t"] <= fim]
        dentro.sort(key=lambda x: x["t"])
        fortes = [e for e in dentro if e["tipo"] != "cena"]
        if not fortes:
            continue
        pico = max(fortes, key=lambda e: peso_evento(e, pesos))
        evs = [dict(e, peso=round(peso_evento(e, pesos), 2)) for e in dentro]
        momentos.append({"inicio_s": round(ini, 2), "fim_s": round(fim, 2), "nota": nota_momento(dentro, pesos),
                         "pico_s": pico["t"], "eventos": evs})
    momentos.sort(key=lambda m: (-m["nota"], m["inicio_s"]))
    momentos = momentos[:maximo]
    larg = 3 if len(momentos) > 99 else 2
    for i, m in enumerate(momentos, 1):
        m["id"] = "m%0*d" % (larg, i)
    return [dict({"id": m.pop("id")}, **m) for m in momentos]

def resumo_eventos(eventos):
    """'eliminacao×3, pico_audio×2 (fala "clipa", ELIMINADO)': contagem por tipo + até 3 textos curtos."""
    cont = {}
    for e in eventos:
        cont[e["tipo"]] = cont.get(e["tipo"], 0) + 1
    partes = ["%s×%d" % (t, n) for t, n in sorted(cont.items(), key=lambda x: (-x[1], x[0]))]
    textos = []
    for e in eventos:
        txt = (e.get("texto") or "").replace("|", "/").strip()[:20]
        if txt and txt not in textos:
            textos.append(txt)
    return ", ".join(partes) + (" (%s)" % ", ".join(textos[:3]) if textos else "")


def gerar_md(doc):
    linhas = ["# Momentos de gameplay: %s" % doc["video"], "",
              "Perfil %s, duração %s, OCR %s. Sinais: %s." % (
                  doc["perfil"], fmt_t(doc["duracao_s"]), "ligado" if doc["ocr"] else "desligado",
                  ", ".join("%s %d" % (k, v) for k, v in doc["sinais"].items())), "",
              "| id | início–fim | dur | nota | eventos |", "|---|---|---|---|---|"]
    for m in doc["momentos"]:
        linhas.append("| %s | %s–%s | %.1f s | %.1f | %s |" % (
            m["id"], fmt_t(m["inicio_s"]), fmt_t(m["fim_s"]), m["fim_s"] - m["inicio_s"], m["nota"], resumo_eventos(m["eventos"])))
    if not doc["momentos"]:
        linhas.append("| - | nenhum momento achado | | | |")
    linhas += ["", "Para aprovar: diga os ids que ficam (ex.: m01 m03 m05) ou `todos`; para mudar um, diga o id e o ajuste "
               "(ex.: m02 começa 3 s antes). Folhas de contato em plano/gameplay/folhas/."]
    return "\n".join(linhas) + "\n"


def gerar_folha(video, m, saida, largura=480):
    """4 quadros igualmente espaçados na janela do momento, lado a lado (hstack), 480 px cada."""
    ini, dur = m["inicio_s"], m["fim_s"] - m["inicio_s"]
    tempos = [ini + dur * (k + 0.5) / 4.0 for k in range(4)]
    args = []
    for t in tempos:
        args += ["-ss", "%.3f" % t, "-i", video]
    partes = "".join("[%d:v]scale=%d:-2[v%d];" % (k, largura, k) for k in range(4))
    filtro = partes + "[v0][v1][v2][v3]hstack=inputs=4"
    ffmpeg(args + ["-filter_complex", filtro, "-frames:v", "1", "-q:v", "3", saida])


def calibrar(video, perfil, t, saida):
    """Quadro em t com as regiões do perfil desenhadas (drawbox; sem texto). Imprime a cor de cada região."""
    if not perfil["regioes"]:
        sys.exit("erro: o perfil '%s' não tem regiões para desenhar" % perfil["nome"])
    caixas, legenda = [], []
    for i, r in enumerate(perfil["regioes"]):
        cor = CORES_REGIOES[i % len(CORES_REGIOES)]
        caixas.append("drawbox=x=iw*%g:y=ih*%g:w=iw*%g:h=ih*%g:color=%s@0.95:t=4" % (r["x"], r["y"], r["w"], r["h"], cor))
        legenda.append("  %s: %s (%s)" % (cor, r["nome"], r["evento"]))
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    ffmpeg(["-ss", "%.3f" % t, "-i", video, "-vf", ",".join(caixas), "-frames:v", "1", saida])
    print("quadro em %s com as regiões do perfil '%s' -> %s\n%s" % (fmt_t(t), perfil["nome"], saida, "\n".join(legenda)))
    print("ajuste x/y/w/h (frações do quadro) no perfil até cada caixa cobrir só o texto/número alvo.")

def preparar_ocr(perfil):
    """ocrmac pronto, ou None com aviso. Se faltar e o venv do estúdio existir, roda o script de novo com o python dele."""
    if not perfil["regioes"]:
        print("aviso: o perfil '%s' não tem regiões; --ocr ignorado" % perfil["nome"])
        return None
    ocrmac = importar_ocrmac()
    if ocrmac is None and os.path.isfile(OCR_VENV_PY) and not os.environ.get("MOMENTOS_REEXEC"):
        os.environ["MOMENTOS_REEXEC"] = "1"
        os.execv(OCR_VENV_PY, [OCR_VENV_PY] + sys.argv)
    if ocrmac is None:
        print("aviso: ocrmac não instalado (só macOS); sigo sem OCR. Para instalar:\n  " + OCR_COMANDO)
    return ocrmac


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto", help="pasta do projeto (a saída vai em plano/gameplay/)")
    ap.add_argument("video", help="gravação de gameplay")
    ap.add_argument("--perfil", default="generico", help="fortnite, generico ou caminho de um .json (padrão: generico)")
    ap.add_argument("--ocr", action="store_true", help="lê as regiões do perfil (eliminação, vitória, contador) com ocrmac")
    ap.add_argument("--max", type=int, default=12, help="máximo de momentos propostos (padrão 12)")
    ap.add_argument("--antes", type=float, default=4.0, help="segundos antes do 1º evento (padrão 4)")
    ap.add_argument("--depois", type=float, default=2.5, help="segundos depois do último evento (padrão 2.5)")
    ap.add_argument("--juntar", type=float, default=10.0, help="eventos a até N s viram um momento só (padrão 10)")
    ap.add_argument("--sem-folhas", action="store_true", help="não gera as folhas de contato")
    ap.add_argument("--calibrar", type=float, metavar="SEG", help="grava calibrar.png com as regiões do perfil no quadro em SEG e sai")
    a = ap.parse_args()
    if not os.path.isdir(a.projeto):
        sys.exit("erro: pasta do projeto não existe: " + a.projeto)
    if not os.path.isfile(a.video) and os.path.isfile(os.path.join(a.projeto, a.video)):
        a.video = os.path.join(a.projeto, a.video)  # caminho relativo ao projeto (brutos/video/...)
    if not os.path.isfile(a.video):
        sys.exit("erro: vídeo não existe: " + a.video)
    if a.max < 1 or a.antes < 0 or a.depois < 0 or a.juntar < 0:
        sys.exit("erro: --max deve ser >= 1 e --antes/--depois/--juntar >= 0")
    projeto, video = os.path.abspath(a.projeto), os.path.abspath(a.video)
    perfil = carregar_perfil(a.perfil)
    ocrmac = preparar_ocr(perfil) if a.ocr and a.calibrar is None else None  # antes da análise: o re-exec no venv não refaz nada
    dur = duracao(video)
    pasta = os.path.join(projeto, "plano", "gameplay")
    if a.calibrar is not None:
        if not 0 <= a.calibrar < dur:
            sys.exit("erro: --calibrar fora do vídeo (0 a %.1f s)" % dur)
        calibrar(video, perfil, a.calibrar, os.path.join(pasta, "calibrar.png"))
        return

    eventos = []
    if tem_audio(video):
        eventos += picos_audio(medir_audio(video))
    else:
        print("aviso: o vídeo não tem faixa de áudio; sem picos de volume")
    eventos += trocas_de_cena(video)
    ocr_feito = False
    if a.ocr:
        if ocrmac is not None:
            eventos += eventos_ocr(video, perfil, ocrmac)
            ocr_feito = True
    caps = ler_transcricao(projeto, video)
    if caps is not None:
        eventos += eventos_fala(caps, perfil["falas"])
    elif perfil["falas"]:
        print("aviso: sem transcrição em _organizacao/transcricoes/; sinal de fala desligado")

    sinais = {"pico_audio": 0, "cena": 0}
    for e in eventos:
        sinais[e["tipo"]] = sinais.get(e["tipo"], 0) + 1
    momentos = montar_momentos(eventos, dur, perfil["pesos"], a.antes, a.depois, a.juntar, a.max)
    doc = {"versao": 1, "video": os.path.relpath(video, projeto), "duracao_s": round(dur, 2), "perfil": perfil["nome"],
           "ocr": ocr_feito, "sinais": sinais, "momentos": momentos}
    if momentos and not a.sem_folhas:
        os.makedirs(os.path.join(pasta, "folhas"), exist_ok=True)
        for m in momentos:
            rel = os.path.join("plano", "gameplay", "folhas", m["id"] + ".jpg")
            gerar_folha(video, m, os.path.join(projeto, rel))
            m["folha"] = rel
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "momentos.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    md = os.path.join(pasta, "momentos.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(gerar_md(doc))
    print("sinais: " + ", ".join("%s %d" % (k, v) for k, v in sinais.items()))
    print("%d momentos achados (de %s) -> %s" % (len(momentos), fmt_t(dur), md))


if __name__ == "__main__":
    main()
