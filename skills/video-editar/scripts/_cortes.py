"""Funções comuns de corte (usadas por propor_cortes.py e montar_edl.py). Tempos sempre em ms, relativos à fonte.

Regras duras: nunca cortar dentro de palavra; folga de 30 a 200 ms nas bordas; preferir ponto de corte em
silêncio >= 400 ms (150 a 400: checar visual; < 150: inseguro).
Também: notas de edição faladas, vício isolado × colado, fala engolida pelo ASR, escolha do take (propor_cortes.py).
"""
import difflib
import glob
import json
import os
import re
import subprocess
import unicodedata

FOLGA_MIN, FOLGA_MAX = 30, 200
SIL_OK, SIL_CHECAR = 400, 150
PAUSA_NOTA_MS = 1000     # nota sem fechamento termina na próxima pausa deste tamanho
ENGOLIDA_MIN_MS = 800    # som sem palavra a partir daqui vira alerta


def ler_json(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def gravar_json(caminho, obj):
    os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def ler_captions(caminho):
    """Transcrição única do pacote (video-audio/scripts/whisper.mjs): lista de Caption do @remotion/captions."""
    dados = ler_json(caminho)
    if not isinstance(dados, list):
        raise SystemExit("ERRO: %s não é Caption[] (lista). Gere com whisper.mjs transcrever." % caminho)
    return dados


def palavras(captions):
    """Lista de palavras {t, ini, fim, conf} a partir de Caption[] (texto com espaço antes)."""
    return [{"t": c["text"].strip(), "ini": c["startMs"], "fim": c["endMs"], "conf": c.get("confidence")}
            for c in captions if c["text"].strip()]


def duracao_midia_ms(arquivo):
    """Duração (ms) de um vídeo/áudio via ffprobe; None se não der para medir."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arquivo],
                           capture_output=True, text=True)
        return int(round(float(r.stdout.strip()) * 1000))
    except (OSError, ValueError):
        return None


def achar_fonte(raiz, nome):
    """Arquivo de brutos/ com este nome (sem extensão), ou None."""
    for sub in ("video", "audio"):
        for f in sorted(glob.glob(os.path.join(raiz, "brutos", sub, glob.escape(nome) + ".*"))):
            return f
    return None


def silencios(doc):
    return [(s["inicio_ms"], s["fim_ms"]) for s in doc["silencios"]]


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def checar_folga(folga):
    if not FOLGA_MIN <= folga <= FOLGA_MAX:
        raise SystemExit("ERRO: folga deve ficar entre %d e %d ms (recebi %d)." % (FOLGA_MIN, FOLGA_MAX, folga))


def silencio_em(t, sils):
    for s0, s1 in sils:
        if s0 - 15 <= t <= s1 + 15:
            return (s0, s1)
    return None


def classe_emenda(t, sils):
    """ok | checar | inseguro, conforme o silêncio que contém o ponto de corte."""
    s = silencio_em(t, sils)
    if not s:
        return "inseguro"
    d = s[1] - s[0]
    return "ok" if d >= SIL_OK else ("checar" if d >= SIL_CHECAR else "inseguro")


def pior(a, b):
    ordem = ["ok", "checar", "inseguro"]
    return ordem[max(ordem.index(a), ordem.index(b))]


def _fora_de_palavra(t, pals, para):
    """Se t cai dentro de uma palavra, empurra para a borda dela (para='depois' ou 'antes')."""
    for w in pals:
        if w["ini"] < t < w["fim"]:
            return w["fim"] if para == "depois" else w["ini"]
    return t


def _com_folga(t, pals, dur, folga):
    prev = max([w["fim"] for w in pals if w["fim"] <= t] or [0])
    prox = min([w["ini"] for w in pals if w["ini"] >= t] or [dur])
    if prox - prev >= 2 * folga:
        return min(max(t, prev + folga), prox - folga)
    return (prev + prox) // 2


def _ponto(t, para, pals, sils, dur, folga):
    s = silencio_em(t, sils)
    if s:  # silêncio medido no áudio manda; a palavra do ASR pode incluir cauda de silêncio
        lo, hi = s[0] + folga, s[1] - folga
        return int(min(max(t, lo), hi)) if hi > lo else int((s[0] + s[1]) // 2)
    t = _fora_de_palavra(t, pals, para)
    return int(_com_folga(t, pals, dur, folga))


def ajustar_corte(a, b, pals, sils, dur, folga):
    """Corrige [a, b] para não cortar palavra e respeitar a folga. Devolve (a, b) ou None se sobrar < 60 ms."""
    if a > 0:
        a = _ponto(a, "depois", pals, sils, dur, folga)
    if b < dur:
        b = _ponto(b, "antes", pals, sils, dur, folga)
    return (a, b) if b - a >= 60 else None


def segundos(ms):
    return ("%.1f" % (ms / 1000.0)).replace(".", ",")


def frases(pals, sils, quebra_ms=500):
    """Agrupa palavras em frases: quebra em ponto final/interrogação/exclamação ou silêncio >= quebra_ms."""
    out, cur = [], []
    for i, w in enumerate(pals):
        cur.append(w)
        fim_frase = w["t"][-1:] in ".?!…"
        sil = any(s0 >= w["fim"] - 80 and s0 <= w["fim"] + 120 and s1 - s0 >= quebra_ms for s0, s1 in sils)
        if fim_frase or sil or i == len(pals) - 1:
            out.append({"inicio_ms": cur[0]["ini"], "fim_ms": cur[-1]["fim"], "texto": " ".join(x["t"] for x in cur),
                        "palavras": cur})
            cur = []
    return out


# ---------------------------------------------------------------- notas de edição faladas
_PART = {"de", "da", "do", "dos", "das", "pro", "pra", "para", "o", "a", "e", "um", "uma"}
_ALVO = {"edicao", "edicoes", "editor", "edit"}


def _abre(ns, i):
    """Posição logo depois de 'nota de edição' / 'nota pro editor' (tolera o ASR), ou None."""
    if ns[i] not in ("nota", "notas"):
        return None
    j = i + 1
    while j < len(ns) and j < i + 3 and ns[j] in _PART:
        j += 1
    return j + 1 if j < len(ns) and ns[j] in _ALVO else None


def _fecha(ns, i):
    """Posição logo depois de 'fim da nota' / 'fim de nota' (com 'de edição' opcional), ou None."""
    if ns[i] not in ("fim", "final"):
        return None
    j = i + 1
    while j < len(ns) and j < i + 3 and ns[j] in _PART:
        j += 1
    if j >= len(ns) or ns[j] not in ("nota", "notas"):
        return None
    j += 1
    k = j
    while k < len(ns) and k < j + 2 and ns[k] in _PART:
        k += 1
    return k + 1 if k < len(ns) and ns[k] in _ALVO else j


def _pausa_apos(pals, i, sils):
    """Índice da última palavra antes da próxima pausa >= PAUSA_NOTA_MS depois da palavra i (ou da última palavra)."""
    for k in range(i, len(pals)):
        gap = pals[k + 1]["ini"] - pals[k]["fim"] if k + 1 < len(pals) else None
        if gap is None or gap >= PAUSA_NOTA_MS or any(s1 - s0 >= PAUSA_NOTA_MS and pals[k]["fim"] - 80 <= s0 <= pals[k]["fim"] + 120
                                                      for s0, s1 in sils):
            return k
    return len(pals) - 1


def achar_notas(pals, sils=()):
    """Notas de edição faladas: [{ini, fim, texto, confianca}] (ini/fim incluem as expressões de abertura e fechamento).
    Sem fechamento: termina na próxima pausa >= 1 s, confiança baixa."""
    ns = [norm(w["t"]) for w in pals]
    out, i = [], 0
    while i < len(pals):
        j = _abre(ns, i)
        if j is None:
            i += 1
            continue
        fim_i, conf, k = None, "alta", j
        while k < len(pals) and k < j + 80 and _abre(ns, k) is None:
            f = _fecha(ns, k)
            if f is not None:
                fim_i, corpo = f - 1, k
                break
            k += 1
        if fim_i is None:
            fim_i, conf = _pausa_apos(pals, min(j, len(pals) - 1), sils), "baixa"
            corpo = fim_i + 1
        out.append({"ini": pals[i]["ini"], "fim": pals[fim_i]["fim"], "confianca": conf,
                    "texto": " ".join(w["t"] for w in pals[j:corpo]).strip(" .,;:")})
        i = fim_i + 1
    return out


def sem_acento(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


_ETAPAS = [  # (etapa, regex sobre o texto sem acento, interpretação curta); a primeira que casar vale
    ("camera", r"\b(zoom|camera|aproxim|close|enquadr|punch|afasta)", "movimento de câmera pedido"),
    ("motion", r"\b(animac|motion|titulo|lower|grafico|legenda|aparec|texto na tela|seta)", "animação ou texto na tela pedido"),
    ("som", r"\b(som|musica|trilha|efeito sonoro|sfx|volume|audio|whoosh)", "pedido de som ou música"),
]
_TAKE = [  # (take, regex, interpretação)
    ("descartar", r"\b(nao (usa|use|usar|presta|quero|vale)|descarta|ignora|joga fora|esse nao|essa nao|errei|ficou ruim)",
     "descartar o take que veio antes da nota"),
    ("proximo", r"\b(proxim[oa]|seguinte|o de depois|vem depois)", "usar o próximo take"),
    ("primeiro", r"\b(primeir[oa]) (take|tomada|vez)|\bo primeiro\b", "usar o primeiro take"),
    ("ultimo", r"\b(ultim[oa]) (take|tomada|vez)|\bo ultimo\b", "usar o último take"),
    ("anterior", r"\b(usa|use|usar|fica|fique|mantem|mantenha|vale|valido|aproveita)\b|\besse (take|aqui|ai|mesmo)|\b(este|esse|essa) take",
     "usar o take que veio antes da nota"),
]


def interpretar_nota(texto):
    """(etapa, interpretação curta, take|None). take: anterior|proximo|primeiro|ultimo|descartar (só na etapa cortes)."""
    t = sem_acento(texto)
    for take, rx, interp in _TAKE:
        if re.search(rx, t) and not any(re.search(r, t) for _, r, _ in _ETAPAS):
            return "cortes", interp, take
    for etapa, rx, interp in _ETAPAS:
        if re.search(rx, t):
            return etapa, interp, None
    if re.search(r"\b(corta|cortar|tira|tirar|remove|apaga|pula|sem pausa)", t):
        return "cortes", "cortar ou ajustar um trecho", None
    return "outra", "instrução não entendida; leia o texto", None


# ---------------------------------------------------------------- vício isolado × colado, fala engolida
def _silencio_perto(t, sils, lado, tol=120):
    """Há silêncio (>= SIL_CHECAR) terminando perto de t (lado='antes') ou começando perto de t (lado='depois')?"""
    return any(s1 - s0 >= SIL_CHECAR and abs((s1 if lado == "antes" else s0) - t) <= tol for s0, s1 in sils)


def vicio_isolado(pals, i, sils, gap_min=200):
    """Vício em pals[i] só sai sozinho se há silêncio dos dois lados (com silencios.json; sem ele, vão entre palavras >= gap_min)."""
    w = pals[i]
    ant, prox = pals[i - 1] if i > 0 else None, pals[i + 1] if i + 1 < len(pals) else None
    if sils:
        return (ant is None or _silencio_perto(w["ini"], sils, "antes")) and (prox is None or _silencio_perto(w["fim"], sils, "depois"))
    return (ant is None or w["ini"] - ant["fim"] >= gap_min) and (prox is None or prox["ini"] - w["fim"] >= gap_min)


def engolidos(pals, sils, dur, min_ms=ENGOLIDA_MIN_MS, tol=50):
    """Trechos com som (fora dos silêncios) e nenhuma palavra, >= min_ms: o ASR pode ter pulado um take. [(ini, fim)]"""
    if not sils:
        return []
    som, cur = [], 0
    for s0, s1 in sorted(sils):
        if s0 > cur:
            som.append((cur, s0))
        cur = max(cur, s1)
    if cur < dur:
        som.append((cur, dur))
    out = []
    for a, b in som:
        pedacos = [(a, b)]
        for w in pals:  # tira as palavras (com tolerância: o tempo do ASR erra dezenas de ms)
            ini, fim = w["ini"] - tol, w["fim"] + tol
            novo = []
            for x, y in pedacos:
                if fim <= x or ini >= y:
                    novo.append((x, y))
                else:
                    novo += [p for p in ((x, min(y, ini)), (max(x, fim), y)) if p[1] > p[0]]
            pedacos = novo
        out += [(x, y) for x, y in pedacos if y - x >= min_ms]
    return out


# ---------------------------------------------------------------- takes (refação)
def _texto_norm(f):
    return norm(f["texto"])


def parecidas(a, b):
    """Frase a é outro take de b: texto >= 60% parecido, ou a é um começo abandonado de b (>= 2 palavras)."""
    na, nb = _texto_norm(a), _texto_norm(b)
    if len(a["palavras"]) >= 3 and difflib.SequenceMatcher(None, na, nb).ratio() >= 0.6:
        return True
    return len(a["palavras"]) >= 2 and len(na) < len(nb) and nb.startswith(na)


def grupos_de_takes(fr):
    """Grupos de índices de frases que são o mesmo trecho dito mais de uma vez (vizinhas a até 2 frases)."""
    out, i = [], 0
    while i < len(fr):
        g = [i]
        while True:
            prox = next((j for j in (g[-1] + 1, g[-1] + 2) if j < len(fr) and parecidas(fr[g[-1]], fr[j])), None)
            if prox is None:
                break
            g.append(prox)
        if len(g) > 1:
            out.append(g)
        i = g[-1] + 1
    return out


def tropecou(f, vicios):
    """Take com vício, palavra repetida ou recomeço dentro dele."""
    ns = [norm(w["t"]) for w in f["palavras"]]
    if any(w["t"].lower().strip(".,;:!?…-\"'") in vicios for w in f["palavras"]):
        return True
    if any(ns[i] and ns[i] == ns[i + 1] and len(ns[i]) >= 2 for i in range(len(ns) - 1)):
        return True
    return any(ns[:2] == ns[m:m + 2] for m in range(2, len(ns) - 1)) if len(ns) >= 4 else False


def incompleto(f, grupo_frases):
    """Take abandonado: bem mais curto que o maior do grupo, ou sem pontuação final quando outro take a tem."""
    mais_longo = max(len(g["palavras"]) for g in grupo_frases)
    pont = lambda g: g["texto"].rstrip()[-1:] in ".?!…"  # noqa: E731
    return len(f["palavras"]) < 0.7 * mais_longo or (not pont(f) and any(pont(g) for g in grupo_frases))


def escolher_take(g, fr, vicios, pedido=None):
    """Quem fica no grupo g (índices): nota (pedido=(take, índice da frase de referência)) > último completo >
    anterior limpo se o último tropeçou. Devolve (índice mantido, motivo, tem_outro_bom)."""
    fs = [fr[k] for k in g]
    limpo = lambda k: not tropecou(fr[k], vicios)  # noqa: E731
    base = [k for k in g if not incompleto(fr[k], fs)] or list(g)
    if pedido:
        tipo, ref = pedido
        alvo = {"anterior": ref, "proximo": ref, "primeiro": g[0], "ultimo": g[-1]}.get(tipo)
        if tipo == "descartar":
            resto = [k for k in base if k != ref] or [k for k in g if k != ref]
            if resto:
                return resto[-1], "nota de edição manda descartar o outro take", False
        elif alvo in g:
            return alvo, "nota de edição escolhe este take", False
    if limpo(base[-1]):
        return base[-1], "fica o último take completo", any(limpo(k) for k in base[:-1])
    limpos = [k for k in base[:-1] if limpo(k)]
    if limpos:
        return limpos[-1], "o último tropeçou; fica o take anterior, que está limpo", False
    return base[-1], "todos tropeçaram; fica o último", False
