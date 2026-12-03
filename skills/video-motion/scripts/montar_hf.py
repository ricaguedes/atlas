#!/usr/bin/env python3
"""montar_hf.py — monta e renderiza o vídeo no HyperFrames (motor principal; Remotion é o secundário).

  montar_hf.py <projeto>                                 só gera hf/index.html e confere (sem render)
  montar_hf.py <projeto> --render previa [--escala 0.5]  saidas/preview_vNN.mp4 (qualidade de rascunho)
  montar_hf.py <projeto> --render final [--saida <nome>] [--sem-legenda] [--sem-aprovacao]  saidas/<nome> (padrão AAAA-MM-DD_<slug>_<formato>_vNN)
  montar_hf.py <projeto> --render stills --quadros 30,90,150 [--pasta revisao|styleframes]

Antes de renderizar: tempo.py (linha do tempo única), lint do HyperFrames e a prova de montagem: o index.html é aberto
no Chrome e precisa marcar data-atlas com todas as camadas esperadas e nenhum erro de JS (sem isso o HF renderiza o vídeo
SEM as animações e sem avisar). Depois: ffprobe (duração = linha do tempo, h264 yuv420p, aac). Nunca sobrescreve (vNN).
Final = qualidade máxima (delivery, CRF 10, quadros PNG) e sem best-effort: mídia, fonte ou imagem que não carregou reprova o render (nunca grava
com aviso). Com `plano/roteiro.json`, só renderiza final se o projeto.md registrar o roteiro aprovado; `--sem-aprovacao` pula a trava e registra isso lá.
Quadros do vídeo-fonte em PNG pedem espaço (~3 MB por quadro em 1080x1920): sem disco para isso, o final cai para JPG (auto) e avisa quanto liberar.
Rota `codigo` (3D) ou `vfx` no shotlist: ainda são do Remotion; o script avisa e para (use o motor secundário).
Versão fixa do motor: linha `motor: hyperframes@X` do projeto.md (padrão abaixo). Precisa de ≥ 1 GB livre (o HF recusa).
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import _hf

VERSAO_PADRAO = "0.10.4"
# prévia = rascunho; final = máximo e sem best-effort (mídia que não carregou reprova o render, não vira aviso)
QUALIDADE = {"previa": ["--quality", "draft"],
             "final": ["--quality", "delivery", "--crf", "10", "--video-frame-format", "png", "--no-best-effort", "--browser-timeout", "180"]}
MB_QUADRO_PNG_1080X1920 = 3.0  # quadro de vídeo-fonte extraído em PNG (proporcional aos pixels)
FOLGA_EXTRACAO = 1.3           # sobra sobre a estimativa, além dos 1,2 GB que o HF exige livres
ENV = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1")
sys.path.insert(0, str(_hf.SKILLS / "design" / "scripts"))


def versao(proj):
    m = re.search(r"^motor:\s*hyperframes@([\w.\-]+)", (proj / "projeto.md").read_text(encoding="utf-8"), re.M) \
        if (proj / "projeto.md").is_file() else None
    return m.group(1) if m else VERSAO_PADRAO


def hf(proj, *args, timeout=1800, so_stdout=False):
    cmd = ["npx", "--yes", "hyperframes@%s" % versao(proj), *args]
    r = subprocess.run(cmd, cwd=str(proj / "hf"), env=ENV, capture_output=True, text=True, timeout=timeout, shell=(os.name == "nt"))
    return r.returncode, (r.stdout or "") if so_stdout else (r.stdout or "") + (r.stderr or "")


def slug(s):
    """Minúsculas, sem acento, hífens: o único jeito de um nome entrar no arquivo final (NOME_FINAL do qa.py)."""
    s = "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "video"


def base_final(proj, brief, tl):
    """AAAA-MM-DD_<slug do projeto>_<formato>: o prefixo das versões do render final."""
    formato = brief.get("formato") or "%dx%d" % (tl.get("largura") or 1080, tl.get("altura") or 1920)
    return "%s_%s_%s" % (datetime.date.today().isoformat(), slug(proj.name), slug(formato))


def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def roteiro_aprovado(proj):
    """Linha do projeto.md com "roteiro … aprovad" (sem diferenciar maiúsculas e acentos) e sem negação, pendência ou pergunta."""
    md = proj / "projeto.md"
    linhas = md.read_text(encoding="utf-8").splitlines() if md.is_file() else []
    nega = re.compile(r"\b(nao|ainda|precisa|falta|pendente|aguarda\w*)\b|desaprov|reprov|\?")
    return any(re.search(r"\broteiro\b.{0,40}\baprovad", t) and not nega.search(t) for t in map(_sem_acento, linhas))


def exige_aprovacao(proj):
    """A trava vale onde há roteiro (`plano/roteiro.json`); chamada direta da video-editar não tem."""
    return (proj / "plano" / "roteiro.json").is_file()


def registrar_sem_aprovacao(proj):
    """--sem-aprovacao: a decisão fica em `decisoes:` do projeto.md (uma linha por data; não repete)."""
    md = proj / "projeto.md"
    linhas = md.read_text(encoding="utf-8").splitlines() if md.is_file() else []
    nova = "- %s render final sem aprovação do roteiro registrada (--sem-aprovacao)" % datetime.date.today().isoformat()
    if nova in (l.strip() for l in linhas):
        return
    i = next((k for k, l in enumerate(linhas) if re.match(r"^[#\s]*decisoes\s*:?\s*$", _sem_acento(l))), None)
    if i is None:
        linhas, i = linhas + ["decisoes:"], len(linhas)
    fim, k = i + 1, i + 1
    while k < len(linhas) and (not linhas[k].strip() or linhas[k].lstrip().startswith("-")):
        k += 1
        fim = k if linhas[k - 1].strip() else fim
    linhas.insert(fim, nova)
    md.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def quadros_de_video(tl, shot):
    """Quadros de vídeo-fonte (material em EDL ou clipe `midia`) que o HF extrai para o render."""
    por_id = {p.get("id"): p for p in (shot or {}).get("planos", [])}
    return sum(p["dur"] + p["T"] for p in tl["planos"] if p.get("edl") or por_id.get(p["id"], {}).get("midia"))


def formato_dos_quadros(livre, quadros, largura, altura):
    """('png' | 'auto', aviso): PNG se o disco comporta a extração; senão `auto` (JPG) e o aviso diz quanto liberar."""
    precisa = quadros * MB_QUADRO_PNG_1080X1920 * 1e6 * (largura * altura) / (1080 * 1920) * FOLGA_EXTRACAO + 1.2e9
    if livre >= precisa:
        return "png", ""
    return "auto", ("a extração dos quadros do vídeo-fonte caiu para JPG (auto) por falta de espaço: PNG precisa de %.1f GB livres, há %.1f GB; "
                    "libere %.1f GB para o render na qualidade máxima" % (precisa / 1e9, livre / 1e9, (precisa - livre) / 1e9))


def midia_que_falhou(log):
    """Linhas do log do HF que dizem QUAL mídia não ficou pronta (o final roda com --no-best-effort); [] se a falha foi outra."""
    if not re.search(r"Render blocked by|media_load_failed|VIDEO_SOURCE_UNRENDERABLE|capture-readiness", log):
        return []
    fontes = [re.sub(r"^https?://[^/]+/", "", x) for m in re.findall(r"sources:\s*\[([^\]]*)\]", log) for x in re.findall(r"'([^']+)'", m)]
    linhas = re.findall(r"^\s*- ([a-z_]+: .+)$", log, re.M) + re.findall(r"^\s*(Video extraction failed.*)$", log, re.M)
    return list(dict.fromkeys(["arquivo: " + f for f in fontes] + linhas)) or ["(o log do HyperFrames não diz qual; veja o trecho final do log)"]


def motor_do_projeto(proj):
    """Linha `motor:` do projeto.md; sem ela, projeto antigo com remotion/ é Remotion."""
    md = proj / "projeto.md"
    m = re.search(r"^motor:\s*(\w+)", md.read_text(encoding="utf-8"), re.M) if md.is_file() else None
    return m.group(1) if m else ("remotion" if (proj / "remotion" / "package.json").is_file() else "hyperframes")


def prova_de_montagem(index, esperadas):
    """Abre o index.html no Chrome (tempo virtual) e lê data-atlas: camadas montadas e erros de JS."""
    import render
    chrome = render.achar_chrome()
    r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--virtual-time-budget=15000",
                        "--dump-dom", index.as_uri()], capture_output=True, text=True, timeout=120)
    m = re.search(r'data-atlas="([^"]*)"', r.stdout)
    if not m:
        return ["a página não terminou de montar (sem data-atlas): erro de JS antes do timeline ou fonte que não carregou"]
    d = json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))
    falta = [c for c in esperadas if c not in d.get("camadas", [])]
    return ["erro de JS: %s" % e for e in d.get("erros", [])] + (["camadas que não montaram: %s" % ", ".join(falta)] if falta else [])


def proximo(saidas, prefixo, sufixo=""):
    """Versão nova (nunca sobrescreve). A sem legenda acompanha a última versão com legenda."""
    ns = [int(m.group(1)) for m in (re.match(re.escape(prefixo) + r"_v(\d+)\.mp4$", x.name) for x in saidas.glob(prefixo + "_v*.mp4")) if m]
    n = (max(ns) if ns else 1) if sufixo else max(ns, default=0) + 1
    while sufixo and (saidas / ("%s_v%02d%s.mp4" % (prefixo, n, sufixo))).exists():
        n += 1
    return saidas / ("%s_v%02d%s.mp4" % (prefixo, n, sufixo))


def conferir(mp4, tl, escala):
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4)],
                                  capture_output=True, text=True).stdout or "{}")
    v = next((s for s in p.get("streams", []) if s["codec_type"] == "video"), {})
    a = next((s for s in p.get("streams", []) if s["codec_type"] == "audio"), None)
    dur, esperado = float(p.get("format", {}).get("duration", 0)), tl["duracao_frames"] / tl["fps"]
    erros = []
    if v.get("codec_name") != "h264" or v.get("pix_fmt") != "yuv420p":
        erros.append("vídeo %s/%s (esperado h264/yuv420p)" % (v.get("codec_name"), v.get("pix_fmt")))
    if abs(dur - esperado) > 1.5 / tl["fps"]:
        erros.append("duração %.3f s (esperado %.3f s)" % (dur, esperado))
    if a is None and (Path(mp4).parents[1] / "audio/mix.wav").is_file():
        erros.append("sem faixa de áudio (o mix.wav existe)")
    if a is not None and a.get("codec_name") != "aac":
        erros.append("áudio %s (esperado aac)" % a.get("codec_name"))
    return erros


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--render", choices=["previa", "final", "stills"])
    ap.add_argument("--sem-legenda", action="store_true")
    ap.add_argument("--sem-aprovacao", action="store_true", help="final: renderiza sem 'roteiro aprovado' no projeto.md e registra isso lá")
    ap.add_argument("--quadros", default="", help="stills: frames separados por vírgula")
    ap.add_argument("--pasta", choices=["revisao", "styleframes", "folhas"], default="revisao",
                    help="stills: saidas/revisao, saidas/styleframes ou _organizacao/folhas (emendas do corte)")
    ap.add_argument("--escala", type=float, default=1.0, help="só prévia e stills (0.5 = metade)")
    ap.add_argument("--saida", help="final: nome do arquivo em saidas/ (o que `entrega.py --proximo-nome` imprime)")
    a = ap.parse_args()
    proj = Path(a.projeto).expanduser().resolve()
    shot = _hf.ler(proj / "plano/shotlist.json") or {}
    presos = [p["id"] for p in shot.get("planos", []) if p.get("rota") == "codigo" or p.get("vfx")]
    if presos:
        sys.exit("os planos %s usam 3D ou vfx, que ainda são do Remotion: rode `criar_projeto.py <projeto> --modelo <caminho> "
                 "--motor remotion` (troca a linha motor: do projeto.md) e renderize pelo Remotion (video-motion)" % ", ".join(presos))
    if motor_do_projeto(proj) == "remotion":
        sys.exit("este projeto é do Remotion (motor: no projeto.md, ou pasta remotion/ sem a linha): renderize pela composição Video em remotion/")
    if shutil.disk_usage(proj).free < 1.2e9:
        sys.exit("erro: menos de 1,2 GB livres no disco; o HyperFrames recusa renderizar. Libere espaço.")
    if a.render == "final" and exige_aprovacao(proj) and not roteiro_aprovado(proj):
        if not a.sem_aprovacao:
            sys.exit("render final recusado: há plano/roteiro.json e o projeto.md não registra a aprovação do roteiro (linha `- AAAA-MM-DD roteiro "
                     "aprovado pelo usuário` em `decisoes:`). Aprove o roteiro com o usuário e registre; só com ordem explícita dele, `--sem-aprovacao` (fica registrado).")
        registrar_sem_aprovacao(proj)
    escala = a.escala if a.render in ("previa", "stills") else 1.0
    index, esperadas, tl = _hf.gerar(proj, com_legenda=not a.sem_legenda, escala=escala)
    cod, log = hf(proj, "lint")
    if cod != 0 or re.search(r"\b[1-9]\d* errors?\b", log):
        sys.exit("lint do HyperFrames reprovou:\n" + log[-2000:])
    problemas = prova_de_montagem(index, esperadas)
    if problemas:
        sys.exit("montagem incompleta (não renderizo):\n- " + "\n- ".join(problemas))
    print("hf/index.html ok: %d frames (%.2f s), camadas: %s" % (tl["duracao_frames"], tl["duracao_frames"] / tl["fps"], ", ".join(esperadas)))
    if not a.render:
        return
    saidas = proj / "saidas"
    saidas.mkdir(exist_ok=True)
    if a.render == "stills":
        qs = [int(x) for x in a.quadros.split(",") if x.strip()] or [0, tl["duracao_frames"] // 2, tl["duracao_frames"] - 1]
        tmp = proj / "hf" / ".stills"
        shutil.rmtree(tmp, ignore_errors=True)
        cod, log = hf(proj, "snapshot", "--at", ",".join("%.4f" % (q / tl["fps"]) for q in qs), "--no-end", "--output", str(tmp), "--json", so_stdout=True)
        try:
            snaps = [Path(f["path"]) for f in json.loads(log[log.index("{"):log.rindex("}") + 1])["frames"]]
        except ValueError:
            snaps = []
        if cod != 0 or len(snaps) != len(qs):
            sys.exit("snapshot falhou:\n" + log[-2000:])
        destino = proj / "_organizacao" / "folhas" if a.pasta == "folhas" else saidas / a.pasta
        destino.mkdir(exist_ok=True)
        n = 1 + max([int(m.group(1)) for m in (re.match(r"sf_v(\d+)_", x.name) for x in destino.glob("sf_v*")) if m], default=0)
        for q, s in zip(qs, snaps):
            shutil.copy2(s, destino / ("sf_v%02d_f%04d.png" % (n, q)))
        print("stills: %s/sf_v%02d_f*.png" % (destino.relative_to(proj), n))
        return
    if a.render == "previa":
        out, qual = proximo(saidas, "preview"), QUALIDADE["previa"]
    else:
        brief = _hf.ler(proj / "plano/brief.json") or {}
        base = base_final(proj, brief, tl)
        if a.saida:
            nome = Path(a.saida).name
            out = saidas / (nome[:-4] + "_sem-legenda.mp4" if a.sem_legenda and not nome.endswith("_sem-legenda.mp4") else nome)
            if out.exists():
                sys.exit("erro: %s já existe (versões nunca sobrescrevem)" % out.relative_to(proj))
        else:
            out = proximo(saidas, base, "_sem-legenda" if a.sem_legenda else "")
        qual = list(QUALIDADE["final"])
        fmt, aviso = formato_dos_quadros(shutil.disk_usage(proj).free, quadros_de_video(tl, shot), tl.get("largura") or 1080, tl.get("altura") or 1920)
        qual[qual.index("--video-frame-format") + 1] = fmt
        if aviso:
            print("AVISO: " + aviso)
    args = ["render", *qual, "-o", str(out)]
    if a.sem_legenda:
        args += ["--variables", '{"legenda":false}', "--strict-variables"]
    cod, log = hf(proj, *args)
    if cod != 0 or not out.is_file():
        falhas = midia_que_falhou(log) if a.render == "final" else []
        if falhas:
            sys.exit("render final recusado: mídia, fonte ou imagem que não ficou pronta (o final não aceita best-effort):\n- %s\n"
                     "Corrija o que o log cita (o arquivo existe, abre e é leve o bastante) e rode de novo; nunca tente em best-effort." % "\n- ".join(falhas))
        sys.exit("render falhou:\n" + log[-3000:])
    erros = conferir(out, tl, escala)
    print("%s %s" % ("REPROVADO" if erros else "ok", out.relative_to(proj)))
    for e in erros:
        print("  - " + e)
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
