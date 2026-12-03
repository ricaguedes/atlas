#!/usr/bin/env python3
"""Fecha a entrega: confere o render final e escreve saidas/entrega.md.

Uso:
  entrega.py --proximo-nome --nome SLUG --formato reels [--projeto DIR]   imprime o próximo caminho versionado
  entrega.py saidas/AAAA-MM-DD_slug_reels_v02.mp4 [--pendente "texto"]... [--capa-tempo S] [--projeto DIR] [--forcar]

Exige que o qa.py tenha sido rodado NESTE arquivo e aprovado (ou --forcar, e fica registrado).
Recusa sempre (nem --forcar libera) se houver mídia simulada no shotlist ou nas pastas vistas pelo motor (hf/, remotion/public/).
Gera saidas/capa_vNN.png (1080x1920, frame de --capa-tempo, padrão 1,0 s) e confere a versão sem legenda
<arquivo>_sem-legenda.mp4 (render da composição Video com --props='{"legenda":false}'), exigida se brief.legenda for true.
Compara a versão sem legenda com a final (duração e fundo fora da zona da legenda). Na 1ª entrega aprovada do projeto, registra
no estúdio (`estudio.py entregue "video <formato> <caminho>"`); sem o estúdio, só avisa.
Exit: 0 entregue, 1 reprovado, 2 erro de uso.
"""
import argparse
import json
import os
import re
import struct
import subprocess
import sys
import unicodedata
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qa  # noqa: E402

NOME_RX = qa.NOME_FINAL
CAPA_W, CAPA_H, GRADE_H = 1080, 1920, 1350      # capa 9:16; o grid do perfil mostra o centro 4:5
# Faixas (fração da altura) fora da zona onde a legenda pode ficar (contrato: zona segura começa em y 220/1920, base da legenda em y <= 1400):
# o fundo ali tem de ser igual nas duas versões. A faixa escura atrás da legenda cobre a base e continua sendo pega.
FUNDO_FAIXAS = (("topo", 0.0, 0.11), ("base", 0.80, 1.0))
FUNDO_DIF = 2.0         # diferença média (0 a 255, cinza) acima disto num quadro = fundo diferente
FUNDO_W, FUNDO_H = 64, 12
ESTUDIO_OK = "Estúdio: entrega registrada no histórico"
FAIXA_LIMITE = 0.5      # detalhe (bordas) das faixas cortadas pelo 4:5 acima de 50% do centro: elemento fora do recorte


def faststart(path):
    """True se o átomo moov vem antes do mdat (começa a tocar sem baixar tudo)."""
    try:
        with open(path, "rb") as f:
            pos, tam = 0, os.path.getsize(path)
            while pos < tam:
                f.seek(pos)
                h = f.read(8)
                if len(h) < 8:
                    return None
                size, tipo = struct.unpack(">I4s", h)
                if tipo == b"moov":
                    return True
                if tipo == b"mdat":
                    return False
                if size == 1:
                    size = struct.unpack(">Q", f.read(8))[0]
                if size < 8:
                    return None
                pos += size
    except OSError:
        return None
    return None


def slug(s):
    """Minúsculas, sem acento, hífens (o mesmo que `slug` do video-motion/scripts/montar_hf.py): só assim o nome casa com NOME_FINAL."""
    s = "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "video"


def proximo_nome(raiz, nome, formato):
    nome, formato = slug(nome), slug(formato)
    pasta = os.path.join(raiz, "saidas")
    rx = re.compile(r"^\d{4}-\d{2}-\d{2}_%s_%s_v(\d{2})\.mp4$" % (re.escape(nome), re.escape(formato)))
    n = [int(m.group(1)) for f in (os.listdir(pasta) if os.path.isdir(pasta) else []) for m in [rx.match(f)] if m]
    return os.path.join(pasta, "%s_%s_%s_v%02d.mp4" % (date.today().isoformat(), nome, formato, (max(n) + 1) if n else 1))


def ultimo_veredito(rel):
    """(passe, veredito, correções usadas) da seção mais nova do relatorio.md."""
    if not os.path.isfile(rel):
        return None, None, None
    txt = open(rel, encoding="utf-8").read()
    m = re.search(r"^## Passe (\d+) — Veredito: (\w+)", txt, re.M)
    c = re.search(r"^Correções usadas: (\d+)", txt, re.M)
    return (int(m.group(1)), m.group(2), c.group(1) if c else "-") if m else (None, None, None)


def densidade_bordas(path, crop):
    """Média de bordas (0 a 255) da região `crop` (w:h:x:y) da imagem: mede onde há texto ou elemento."""
    vf = "crop=%s,format=gray,edgedetect=low=0.1:high=0.3,signalstats,metadata=mode=print:key=lavfi.signalstats.YAVG" % crop
    r = qa.rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf", vf, "-f", "null", "-"])
    m = re.findall(r"YAVG=([\d.]+)", r.stderr)
    return float(m[-1]) if m else None


def gerar_capa(video, t, saida_png, recorte_png):
    """Extrai o frame de `t`, leva a 1080x1920 e confere o recorte 1080x1350 do centro. Devolve (ok, avisos)."""
    vf = "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:black" % (CAPA_W, CAPA_H, CAPA_W, CAPA_H)
    r = qa.rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % t, "-i", video, "-frames:v", "1", "-vf", vf, saida_png])
    if r.returncode != 0 or not os.path.isfile(saida_png):
        return False, ["ffmpeg não gerou a capa: " + r.stderr.strip()[-200:]]
    y0 = (CAPA_H - GRADE_H) // 2
    os.makedirs(os.path.dirname(recorte_png), exist_ok=True)
    qa.rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", saida_png, "-vf",
              "crop=%d:%d:0:%d" % (CAPA_W, GRADE_H, y0), recorte_png])
    avisos = []
    centro = densidade_bordas(saida_png, "%d:%d:0:%d" % (CAPA_W, GRADE_H, y0))
    for nome, y in (("topo", 0), ("base", CAPA_H - y0)):
        faixa = densidade_bordas(saida_png, "%d:%d:0:%d" % (CAPA_W, y0, y))
        if centro and faixa is not None and faixa > FAIXA_LIMITE * centro:
            avisos.append("capa: a faixa %s (fora do recorte 4:5 do grid) tem detalhe/texto (%.3f contra %.3f no centro): olhe %s e, se o essencial sai no corte, escolha outro --capa-tempo" % (
                nome, faixa, centro, os.path.relpath(recorte_png)))
    return True, avisos


def licencas_do_projeto(raiz):
    """Linhas de <projeto>/licencas.md (uma por arquivo externo), prontas para a lista do entrega.md."""
    p = os.path.join(raiz, "licencas.md")
    if not os.path.isfile(p):
        return []
    out = []
    for ln in open(p, encoding="utf-8").read().splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            out.append(ln if ln.startswith("-") else "- " + ln)
    return out


def custo_linha(raiz):
    """(texto, total_real) a partir de plano/custo.json: total_real = soma dos itens real true."""
    cp = os.path.join(raiz, "plano", "custo.json")
    if not os.path.isfile(cp):
        return "Custo real: grátis (sem plano/custo.json)", 0.0
    c = json.load(open(cp, encoding="utf-8"))
    itens = c.get("itens", [])
    reais = [i for i in itens if i.get("real")]
    real = round(sum(i.get("total", 0) for i in reais), 4)
    est = round(sum(i.get("total", 0) for i in itens if not i.get("real")), 4)
    det = "; ".join("%s %.2f" % (i.get("servico", "?"), i.get("total", 0)) for i in reais) or "nenhum gasto real registrado"
    return "Custo real: %s %.2f (estimado %.2f): %s" % (c.get("moeda", "USD"), real, est, det), real


def ajustes(raiz, versao):
    """plano/ajustes.md: '- [ ] 0:12 — pedido (v01)' em aberto; '- [x] … resolvido em v02' fechado."""
    p = os.path.join(raiz, "plano", "ajustes.md")
    if not os.path.isfile(p):
        return [], []
    linhas = [l.strip() for l in open(p, encoding="utf-8") if l.strip().startswith("- [")]
    abertos = [l[6:] for l in linhas if l.startswith("- [ ]")]
    feitos = [l[6:] for l in linhas if l.lower().startswith("- [x]") and re.search(r"\bem %s\b" % re.escape(versao), l)]
    return abertos, feitos


def tempo_srt(ms):
    h, ms = divmod(int(ms), 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def gerar_srt(raiz, saida, max_chars=42, max_ms=3000):
    """Legenda .srt a partir de audio/palavras.json (linhas de até 42 caracteres e 3 s)."""
    p = os.path.join(raiz, "audio", "palavras.json")
    if not os.path.isfile(p):
        return False
    blocos, atual = [], []
    for fala in json.load(open(p, encoding="utf-8")).get("falas", []):
        for w in fala.get("palavras", []):
            t = w["texto"].strip()
            if atual and (len(" ".join(x["texto"].strip() for x in atual + [w])) > max_chars or w["fim_ms"] - atual[0]["inicio_ms"] > max_ms):
                blocos.append(atual); atual = []
            atual.append(w)
        if atual:
            blocos.append(atual); atual = []
    with open(saida, "w", encoding="utf-8") as f:
        for i, b in enumerate(blocos, 1):
            f.write("%d\n%s --> %s\n%s\n\n" % (i, tempo_srt(b[0]["inicio_ms"]), tempo_srt(b[-1]["fim_ms"]), " ".join(x["texto"].strip() for x in b)))
    return bool(blocos)


def quadros_cinza(path, y0, y1):
    """1 quadro por segundo da faixa y0..y1 (frações da altura), em cinza FUNDO_W x FUNDO_H: lista de bytes; [] se o ffmpeg falhou."""
    vf = "fps=1,crop=iw:ih*%g:0:ih*%g,scale=%d:%d:flags=area,format=gray" % (y1 - y0, y0, FUNDO_W, FUNDO_H)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-an", "-vf", vf, "-f", "rawvideo", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    n = FUNDO_W * FUNDO_H
    return [r.stdout[i:i + n] for i in range(0, len(r.stdout) - n + 1, n)] if r.returncode == 0 else []


def fundo_diferente(com, sem, limite=FUNDO_DIF):
    """[(segundo, diferença média, faixa)] em que o fundo da versão sem legenda difere da com legenda nas FUNDO_FAIXAS;
    None se o ffmpeg não leu alguma das duas (quem chama trata como erro)."""
    por_seg = {}
    for nome, y0, y1 in FUNDO_FAIXAS:
        a, b = quadros_cinza(com, y0, y1), quadros_cinza(sem, y0, y1)
        if not a or not b:
            return None
        for t, (x, y) in enumerate(zip(a, b)):
            dif = sum(abs(p - q) for p, q in zip(x, y)) / float(len(x))
            if dif > limite and dif > por_seg.get(t, (0, ""))[0]:
                por_seg[t] = (dif, nome)
    return [(t, d, f) for t, (d, f) in sorted(por_seg.items())]


def erros_sem_legenda(com, info, sem, sl_info, nome):
    """A versão sem legenda tem de ser a final sem a legenda: mesmo codec e duração, e o mesmo fundo fora da zona da legenda."""
    if sl_info["codec_v"] != "h264" or abs(sl_info["duracao"] - info["duracao"]) > 1.5 / (info["fps"] or 30):
        return ["a versão sem legenda (%s) não bate com a final (codec %s, %.2f s contra %.2f s)" % (nome, sl_info["codec_v"], sl_info["duracao"], info["duracao"])]
    dif = fundo_diferente(com, sem)
    if dif is None:
        return ["não consegui comparar o fundo da versão sem legenda (%s) com o da final: o ffmpeg não leu os quadros" % nome]
    if not dif:
        return []
    faixas, ini, ant = [], dif[0][0], dif[0][0]
    for t, _, _ in dif[1:] + [(None, 0, "")]:
        if t is None or t != ant + 1:
            faixas.append((ini, ant))
            ini = t
        ant = t
    quando = ", ".join(qa.fmt_t(i) if i == f else "%s a %s" % (qa.fmt_t(i), qa.fmt_t(f)) for i, f in faixas[:3])
    onde = " e ".join(sorted(set(f for _, _, f in dif)))
    return ["o fundo da versão sem legenda difere da versão com legenda em t=%s (diferença média %.1f níveis, faixa de %s fora da zona da legenda): "
            "o fundo não pode depender da variável legenda; só a legenda sai" % (quando, max(d for _, d, _ in dif), onde)]


def registrar_estudio(video, formato):
    """Chama `estudio.py entregue "video <formato> <caminho>"` (skill estudio, ao lado desta). Devolve (ok, motivo)."""
    script = os.path.join(qa.SKILLS, "estudio", "scripts", "estudio.py")
    if not os.path.isfile(script):
        return False, "skill estudio não encontrada em %s" % os.path.dirname(os.path.dirname(script))
    r = qa.rodar([sys.executable, script, "entregue", "video %s %s" % (formato, os.path.abspath(video))])
    return r.returncode == 0, (r.stderr or r.stdout).strip()[-200:]


def linha_estudio(antigo, titulo, video, formato):
    """(linha do entrega.md, aviso ou None). Só a 1ª entrega aprovada de cada projeto vai para o histórico do estúdio: as versões
    seguintes (v02...) são o mesmo vídeo e repetiriam a entrega (a preferência candidata subiria de nível sem 2º vídeo). `antigo`
    é o entrega.md atual sem o cabeçalho; uma reentrega da mesma versão mantém a linha que ela já tinha."""
    secoes = [x for x in re.split(r"(?m)^(?=## )", antigo) if x.startswith("## ")]
    if any(x.startswith("## %s " % titulo) and ESTUDIO_OK in x for x in secoes):
        return "- " + ESTUDIO_OK, None
    ja = next((re.match(r"## (\S+)", x).group(1) for x in secoes if ESTUDIO_OK in x), None)
    if ja:
        return "- Estúdio: já registrado na %s (só a 1ª entrega aprovada de cada projeto entra no histórico)" % ja, None
    ok, msg = registrar_estudio(video, formato)
    if ok:
        return "- " + ESTUDIO_OK, None
    return "- Estúdio: NÃO registrada (%s)" % (msg or "erro sem mensagem"), (
        "entrega não registrada no estúdio (%s): rode `python3 <skills>/estudio/scripts/estudio.py entregue \"video %s %s\"`" % (
            msg or "erro", formato, os.path.abspath(video)))


def main():
    ap = argparse.ArgumentParser(description="Confere o render final e escreve saidas/entrega.md.")
    ap.add_argument("video", nargs="?")
    ap.add_argument("--projeto", help="pasta do projeto (padrão: detecta a partir do vídeo ou usa .)")
    ap.add_argument("--pendente", action="append", default=[], help="o que ficou pendente (repetível)")
    ap.add_argument("--forcar", action="store_true", help="entrega mesmo sem aprovação (registra isso); não libera mídia simulada")
    ap.add_argument("--capa-tempo", type=float, default=1.0, help="segundo do vídeo usado como capa (padrão 1,0)")
    ap.add_argument("--proximo-nome", action="store_true")
    ap.add_argument("--nome", help="slug do projeto, para --proximo-nome")
    ap.add_argument("--formato", default="reels", help="reels, stories, feed, youtube...")
    a = ap.parse_args()
    raiz = a.projeto or (qa.raiz_projeto(a.video) if a.video else None) or "."
    if a.proximo_nome:
        if not a.nome:
            qa.sair("--proximo-nome precisa de --nome")
        print(proximo_nome(raiz, a.nome, a.formato))
        return
    if not a.video:
        qa.sair("informe o vídeo final")
    qa.exigir_ffmpeg()
    if not os.path.isfile(a.video):
        qa.sair("vídeo não encontrado: %s" % a.video)
    base = os.path.basename(a.video)
    erros, avisos = [], []
    m = NOME_RX.match(base)
    if not m:
        erros.append("nome fora do padrão AAAA-MM-DD_<projeto>_<formato>_vNN.mp4: %s" % base)
    info = qa.sondar(a.video)
    for nome, val, ideal in (("codec de vídeo", info["codec_v"], "h264"), ("pixel format", info["pix_fmt"], "yuv420p")):
        if val != ideal:
            erros.append("%s é %s (esperado %s): renderize com --codec=h264 --pixel-format=yuv420p --crf=18" % (nome, val, ideal))
    if info["audio"] and info["codec_a"] != "aac":
        erros.append("áudio é %s (esperado aac)" % info["codec_a"])
    if faststart(a.video) is False:
        avisos.append("moov depois do mdat: o vídeo só toca depois de baixar tudo (use -movflags +faststart)")
    rel = os.path.join(raiz, "saidas", "revisao", "relatorio.md")
    passe, ver, correcoes = ultimo_veredito(rel)
    dados = None
    if passe is not None:
        dp = os.path.join(raiz, "saidas", "revisao", "p%02d_dados.json" % passe)
        if os.path.isfile(dp):
            dados = json.load(open(dp, encoding="utf-8"))
    if ver is None:
        erros.append("sem relatório de revisão: rode qa.py neste arquivo antes de entregar")
    elif ver != "aprovado":
        erros.append("a última revisão (passe %d) deu '%s'" % (passe, ver))
    if dados and (dados["arquivo"] != base or abs(dados["info"]["tamanho_mb"] - info["tamanho_mb"]) > 0.01):
        erros.append("o relatório é de outro arquivo (%s, %.2f MB): rode qa.py neste render" % (dados["arquivo"], dados["info"]["tamanho_mb"]))
    brief = json.load(open(os.path.join(raiz, "plano", "brief.json"), encoding="utf-8")) if os.path.isfile(os.path.join(raiz, "plano", "brief.json")) else {}
    sp = os.path.join(raiz, "plano", "shotlist.json")
    shot = json.load(open(sp, encoding="utf-8")) if os.path.isfile(sp) else None
    bloqueios = ["mídia simulada (placeholder) no vídeo: %s" % m for m in qa.achar_simulados(raiz, shot)]
    base_sl = base[:-4] + "_sem-legenda.mp4"
    sl = os.path.join(os.path.dirname(os.path.abspath(a.video)), base_sl)
    sl_info = qa.sondar(sl) if os.path.isfile(sl) else None
    if sl_info:
        erros += erros_sem_legenda(a.video, info, sl, sl_info, base_sl)
    elif brief.get("legenda"):
        erros.append("falta a versão sem legenda %s: renderize a composição Video com --props='{\"legenda\":false}'" % base_sl)
    versao = "v" + m.group(1) if m else ""
    abertos, feitos = ajustes(raiz, versao)
    erros += ["ajuste pedido ainda em aberto em plano/ajustes.md: %s" % x for x in abertos]
    if bloqueios or (erros and not a.forcar):
        for e in bloqueios + erros:
            print("ERRO " + e)
        print("REPROVADO: não escrevi entrega.md" + (" (mídia simulada não se libera com --forcar)" if bloqueios else ""))
        sys.exit(1)
    capa = os.path.join(raiz, "saidas", "capa_v%s.png" % (m.group(1) if m else "00"))
    capa_ok, capa_avisos = gerar_capa(a.video, min(a.capa_tempo, max(0.0, info["duracao"] - 0.1)), capa,
                                      os.path.join(raiz, "saidas", "revisao", "capa_v%s_recorte.png" % (m.group(1) if m else "00")))
    if not capa_ok:
        erros.append(capa_avisos[0])
        capa_avisos = []
    L = ["## %s — %s" % ("v" + m.group(1) if m else base, date.today().isoformat()), ""]
    if erros:
        L += ["**ENTREGUE COM RESSALVAS (--forcar):** " + "; ".join(erros), ""]
    L.append("- Arquivo: `%s`" % os.path.relpath(a.video, raiz))
    L.append("- Formato: %dx%d, %.2f fps, %.2f s, %s %s, áudio %s, %.2f MB" % (info["largura"], info["altura"], info["fps"], info["duracao"],
             info["codec_v"], info["pix_fmt"], info["codec_a"] or "ausente", info["tamanho_mb"]))
    if dados:
        md = dict((x["nome"], x["valor"]) for x in dados["medidas"])
        if "loudness integrado" in md:
            L.append("- Áudio medido: %s, pico %s" % (md["loudness integrado"], md.get("pico (true peak)", "-")))
    L.append("- Revisão: %s no QA do render final (passe %s; correções usadas: %s de %d), detalhes em `saidas/revisao/relatorio.md`" % (
        ver or "sem revisão", passe or "-", correcoes or "-", qa.MAX_CORRECOES))
    if capa_ok:
        L.append("- Capa: `%s` (%dx%d, frame de %.1f s; o grid do perfil mostra o centro %dx%d: `saidas/revisao/capa_v%s_recorte.png`)" % (
            os.path.relpath(capa, raiz), CAPA_W, CAPA_H, a.capa_tempo, CAPA_W, GRADE_H, m.group(1) if m else "00"))
    if sl_info:
        L.append("- Sem legenda: `%s`" % os.path.relpath(sl, raiz))
    srt = os.path.join(os.path.dirname(os.path.abspath(a.video)), base[:-4] + ".srt")
    if gerar_srt(raiz, srt):
        L.append("- Legenda .srt: `%s`" % os.path.relpath(srt, raiz))
    pub = os.path.join(raiz, "saidas", "publicacao_%s.md" % (versao or "v00"))
    if os.path.isfile(pub):
        L.append("- Publicação (título, legenda do post, hashtags): `%s`" % os.path.relpath(pub, raiz))
    else:
        avisos.append("falta saidas/publicacao_%s.md (título, legenda do post, hashtags, horário): veja a SKILL" % (versao or "v00"))
    if feitos:
        L.append("- Mudou nesta versão (de `plano/ajustes.md`):")
        L += ["  - " + x for x in feitos]
    L.append("- " + custo_linha(raiz)[0])
    lic = licencas_do_projeto(raiz)
    L.append("- Licenças e créditos (de `licencas.md`):" + ("" if lic else " nenhuma fonte externa registrada"))
    L += ["  " + x for x in lic]
    ent = os.path.join(raiz, "saidas", "entrega.md")
    antigo = ""
    if os.path.isfile(ent):
        antigo = re.sub(r"^# Entregas\n+", "", open(ent, encoding="utf-8").read())
    titulo = "v" + m.group(1) if m else base
    if not erros:   # com --forcar há erros: não é entrega aprovada, não vai para o histórico
        linha, aviso = linha_estudio(antigo, titulo, a.video, base.split("_")[2])
        L.append(linha)
        avisos += [aviso] if aviso else []
    L.append("- Pendente:" + ("" if a.pendente else " nada"))
    L += ["  - " + p for p in a.pendente]
    L += ["- Observação: a revisão automática não ouve o áudio; ele foi conferido só pelos números.", ""]
    antigo = re.sub(r"^## %s .*?(?=^## |\Z)" % re.escape(titulo), "", antigo, flags=re.S | re.M)
    os.makedirs(os.path.dirname(ent), exist_ok=True)
    with open(ent, "w", encoding="utf-8") as f:
        f.write("# Entregas\n\n" + "\n".join(L) + "\n" + antigo)
    for av in avisos + capa_avisos:
        print("AVISO " + av)
    print("ENTREGUE: %s | %s" % (a.video, ent))


if __name__ == "__main__":
    main()
