#!/usr/bin/env python3
"""Símbolo de logo por IA de imagem (Gemini, pela skill video-ia), com custo antes, e vetorização para SVG.

  logo_ia.py gerar "<conceito em inglês>" [--variacoes 3]   símbolo chapado preto no branco, sem texto
  logo_ia.py vetorizar <png> [--saida x.svg]                 PNG → SVG com fill="currentColor" (vtracer)
Fluxo: 1) gerar --simular (sem rede nem chave): grava a estimativa em plano/custo.json (real: false) e placeholders
marcados `simulado: true`; mostre o total ao usuário. 2) Com o OK, rode igual sem --simular (GEMINI_API_KEY no ambiente).
Recusa gerar sem estimativa prévia; para sozinho ao passar de 1,5x o estimado (código 4); respeita orcamento_usd do brief.
Saída: identidade/ia/<nome>_vNN.png (+ .json com prompt, modelo e custo) e a linha em licencas.md. Mesma entrada não regera.
Texto e letras: nunca pela IA (sai torto); desenhe em SVG e converta com logo_export.py --fonte.
vetorizar precisa de vtracer >= 1.0 (pip install vtracer; mac e Windows iguais). Depois: limpe o SVG (nós, simetria,
viewBox justo) e exporte com logo_export.py.
Exemplos:
  logo_ia.py gerar "a coffee bean inside a cup rim seen from above" --variacoes 3 --simular
  logo_ia.py vetorizar identidade/ia/simbolo_v02.png --saida identidade/logo/mestre/simbolo.svg
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import unicodedata
from pathlib import Path

IA = Path(__file__).resolve().parent.parent.parent / "video-ia" / "scripts"
PROMPT = ("Original logo mark (symbol only) for a brand: {c}. Flat vector style: solid black shapes on a pure white "
          "background, simple geometric forms, clean curves, consistent weight, centered with a wide margin, still "
          "readable at 16 pixels. No text, no letters, no numbers, no gradients, no shadows, no 3D, no mockup, no frame. "
          "It must not resemble any existing brand, logo or trademark.")


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:30] or "simbolo"


class Proj:
    def __init__(self, raiz):
        self.raiz = Path(raiz).resolve()
        b = self.raiz / "plano" / "brief.json"
        self.brief = json.loads(b.read_text(encoding="utf-8")) if b.is_file() else {}


def gerar(a) -> int:
    if not IA.is_dir():
        sys.exit("Skill irmã ausente: %s. O pacote Atlas completo precisa estar instalado." % IA)
    sys.path.insert(0, str(IA))
    import _custo as K
    from _api import chave, criar, extrair, placeholder_png, salvar_imagem
    from _gem import custo_imagem, hash_requisicao, info_imagem, montar_requisicao_imagem, registrar_licenca, tabela_precos
    K.ETAPA = "identidade"
    proj = Proj(a.projeto)
    modelo, info = info_imagem(tabela_precos(), a.modelo)
    unit = custo_imagem(a.tamanho, 0, info)
    serv = "%s %s (identidade: símbolo)" % (modelo, a.tamanho)
    total = round(a.variacoes * unit, 4)
    texto = PROMPT.format(c=a.conceito.strip().rstrip("."))
    print("%d variação(ões) | %s %s 1:1 | estimado US$ %.2f" % (a.variacoes, modelo, a.tamanho, total))
    c = K._custo_atual(proj)
    if a.simular:
        c["itens"] = [i for i in c["itens"] if not (i.get("etapa") == K.ETAPA and not i.get("real") and i["servico"] == serv)]
        c["itens"].append(K._item(serv, a.variacoes, "imagem", total))
        K._gravar_custo(proj, c)
        print("Estimativa gravada em plano/custo.json (real: false). Mostre ao usuário e peça o OK.")
    else:
        if not any(i["servico"] == serv and not i.get("real") for i in c["itens"]):
            sys.exit("Sem estimativa prévia. Rode com --simular, mostre o custo ao usuário e só gere depois do OK.")
        K.barrar_por_orcamento(proj, total, a.ignorar_orcamento)
        k, teto = chave(), K.limite(proj, total)
    pasta = proj.raiz / "identidade" / "ia"
    pasta.mkdir(parents=True, exist_ok=True)
    req = montar_requisicao_imagem(texto, [], "1:1", a.tamanho, modelo)
    for v in range(1, a.variacoes + 1):
        h = hash_requisicao(req) + str(v)
        alvo = pasta / ("%s_v%02d.png" % (a.nome or slug(a.conceito), v))
        meta_f = alvo.with_name(alvo.name + ".json")
        antigo = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.is_file() else {}
        if antigo.get("hash") == h and not (antigo.get("simulado") and not a.simular):
            print("  %s: já existe (mesma entrada)" % alvo.name)
            continue
        meta = {"simulado": a.simular, "hash": h, "modelo": modelo, "prompt": texto, "custo_usd": 0.0 if a.simular else unit,
                "gerado_em": datetime.datetime.now().isoformat(timespec="seconds")}
        if a.simular:
            placeholder_png(alvo, "1:1")
            print("  %s [SIMULADO]" % alvo.name)
        else:
            K.parar_se_estourar(proj, unit, teto)
            item = extrair(criar(req, k), "image")
            if not item:
                print("  FALHA %s: resposta sem imagem (bloqueio? reescreva o conceito)" % alvo.name, file=sys.stderr)
                continue
            salvar_imagem(item, k, alvo)
            K.registrar_gasto(proj, serv, 1, "imagem", unit)
            registrar_licenca(proj.raiz, alvo.relative_to(proj.raiz).as_posix(), modelo)
            print("  %s  US$ %.3f" % (alvo.relative_to(proj.raiz), unit))
        meta_f.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Próximo: olhe as variações, escolha uma e rode: logo_ia.py vetorizar <png>.")
    return 0


def vetorizar(a) -> int:
    try:
        import vtracer
    except ImportError:
        sys.exit("vetorizar precisa do vtracer >= 1.0: pip install vtracer (Windows: py -m pip install vtracer)")
    if not hasattr(vtracer, "Config"):
        sys.exit("vtracer antigo (< 1.0): pip install -U vtracer")
    src = Path(a.png)
    meta = Path(str(src) + ".json")
    if meta.is_file() and json.loads(meta.read_text(encoding="utf-8")).get("simulado"):
        sys.exit("%s é placeholder de --simular: gere a imagem real antes." % src.name)
    cfg = vtracer.Config.bw()
    cfg.binary_threshold, cfg.filter_speckle, cfg.simplify = a.limiar, a.manchas, 0.5
    svg = vtracer.convert_bytes(src.read_bytes(), cfg)
    m = re.search(r'<svg[^>]*width="(\d+)"[^>]*height="(\d+)"[^>]*>', svg)
    if not m:
        sys.exit("saída inesperada do vtracer")
    svg = svg.replace(m.group(0), '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s">' % m.groups())
    svg = re.sub(r"<\?xml[^>]*\?>\s*|<!--.*?-->\s*", "", svg, flags=re.S)
    svg = re.sub(r'fill="#0{3,6}"', 'fill="currentColor"', svg)
    saida = Path(a.saida) if a.saida else src.with_suffix(".svg")
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(svg, encoding="utf-8")
    print("Gravei %s (%d caminho(s), %d bytes). Limpe à mão: viewBox justo, nós a mais, simetria; depois logo_export.py."
          % (saida, svg.count("<path"), len(svg)))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    g = sub.add_parser("gerar", help="símbolo por IA, com custo antes")
    g.add_argument("conceito", help="ideia do símbolo, em inglês e concreta")
    g.add_argument("--projeto", default=".")
    g.add_argument("--variacoes", type=int, default=3)
    g.add_argument("--tamanho", default="1K", choices=["1K", "2K", "4K"])
    g.add_argument("--modelo", help="padrão em video-ia/assets/precos.json")
    g.add_argument("--nome", help="nome base do arquivo (padrão: do conceito)")
    g.add_argument("--simular", action="store_true")
    g.add_argument("--ignorar-orcamento", action="store_true")
    v = sub.add_parser("vetorizar", help="PNG chapado → SVG com currentColor")
    v.add_argument("png")
    v.add_argument("--saida")
    v.add_argument("--limiar", type=int, default=128, help="corte preto/branco 0–255")
    v.add_argument("--manchas", type=int, default=8, help="descarta manchas menores que N px")
    a = ap.parse_args(argv)
    return gerar(a) if a.acao == "gerar" else vetorizar(a)


if __name__ == "__main__":
    sys.exit(main())
