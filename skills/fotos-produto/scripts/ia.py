#!/usr/bin/env python3
"""Imagem por IA (Gemini / Nano Banana) para foto de produto, com custo estimado ANTES. Reusa a skill video-ia (_api, _gem, _custo).

  ia.py cena    "<superfície, luz, clima>"          fundo SEM produto; o recorte REAL entra por cima (padronizar.py --fundo).
                                                    Produto 100% fiel (pixels reais). É o modo recomendado.
  ia.py produto <recorte.png|pasta> "<cena>"        o modelo REDESENHA o produto dentro da cena. Pode mudar cor, forma,
                                                    estampa, texto gravado, logo e rótulo: o resultado leva o alerta `produto_redesenhado`
                                                    no .json e em licencas.md, e precisa de conferência olhando (contato.py).
Fluxo: 1) `--simular` (sem rede nem chave): grava a estimativa em plano/custo.json (real: false) e um placeholder marcado
`simulado: true`; mostre o total ao usuário. 2) Depois do OK, rode igual sem --simular (GEMINI_API_KEY no ambiente).
Recusa gerar sem estimativa prévia; para sozinho ao passar de 1,5x o estimado (código 4); respeita orcamento_usd do brief (0 = recusa).
Saída: fotos/ia/cena_<slug>_vNN.png ou fotos/ia/<codigo>_<slug>_vNN.png (+ .json). Mesma entrada não regera.
Exemplos:
  ia.py cena "mesa de madeira clara, luz de janela à esquerda, vazio ao centro" --destino instagram-feed --simular
  ia.py produto fotos/recortes --cena "sobre mármore branco, luz suave de manhã" --destino instagram-feed --variacoes 2 --simular
"""
from __future__ import annotations

import argparse
import datetime
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _comum as C  # noqa: E402

C.garantir_pillow()
from PIL import Image  # noqa: E402

C.usar_irma(C.IA)
import _custo as K  # noqa: E402
from _api import chave, criar, extrair, placeholder_png, salvar_imagem  # noqa: E402
from _gem import (custo_imagem, hash_requisicao, info_imagem, montar_requisicao_imagem,  # noqa: E402
                  resumo_requisicao, tabela_precos)

K.ETAPA = "fotos-produto"  # custo.json: a etapa é esta skill (as funções de _custo leem o global na hora)
PROPORCOES = {"1:1": 1.0, "5:4": 1.25, "4:5": 0.8, "16:9": 16 / 9, "9:16": 9 / 16, "3:2": 1.5, "2:3": 2 / 3}
SEM_TEXTO = "No text, captions, logos, labels or watermarks anywhere in the frame. No extra products."


class Proj:
    def __init__(self, raiz):
        self.raiz = Path(raiz).resolve()
        self.brief = C.ler_json(self.raiz / "plano" / "brief.json", {}) or {}


def proporcao(d: dict) -> str:
    r = d["largura"] / d["altura"]
    return min(PROPORCOES, key=lambda k: abs(PROPORCOES[k] - r))


def prompt_cena(desc: str, ratio: str) -> str:
    return (f"Empty product photography backdrop: {desc}. Photorealistic studio-quality surface and lighting. {ratio} frame, camera "
            "straight-on or slightly above. The whole central area is clear and empty, ready for a product to be placed there; "
            f"soft natural shadows only. {SEM_TEXTO} No objects, no props, no hands.")


def prompt_produto(cena: str, ratio: str) -> str:
    return ("The reference image is the exact product. Keep it IDENTICAL: same shape, proportions, color, material, finish, "
            "pattern, texture, text, labels and logos. Do not redraw, add, remove, simplify or improve any detail. "
            f"Place it in this scene: {cena}. Consistent perspective, contact shadow and reflections for that surface and light. "
            f"{ratio} composition, product centered and large with comfortable margin. {SEM_TEXTO}")


def achatar(recorte: Path, tmp: Path) -> Path:
    """Recorte RGBA -> PNG sobre branco (a API não recebe alpha de forma confiável)."""
    im = Image.open(recorte).convert("RGBA")
    base = Image.new("RGBA", im.size, (255, 255, 255, 255))
    base.alpha_composite(im)
    out = tmp / (recorte.stem + ".png")
    base.convert("RGB").save(out)
    return out


def proxima_versao(pasta: Path, base: str, h: str, simulado: bool):
    """(arquivo, ja_existe). Mesma entrada reaproveita a versão; placeholder simulado é trocado pelo real (mesmo nome);
    entrada nova ganha vNN+1; nunca sobrescreve imagem real."""
    n = 1
    while True:
        f = pasta / f"{base}_v{n:02d}.png"
        if not f.exists():
            return f, False
        m = C.ler_json(f.with_name(f.name + ".json"), {})
        if m.get("hash") == h:
            return f, not (m.get("simulado") and not simulado)
        n += 1


def servico(modelo, tam, modo):
    return f"{modelo} {tam} (fotos-produto: {modo})"


def estimar(proj, serv, qtd, unit):
    c = K._custo_atual(proj)
    c["itens"] = [i for i in c["itens"] if not (i.get("etapa") == K.ETAPA and not i.get("real") and i["servico"] == serv)]
    c["itens"].append(K._item(serv, qtd, "imagem", round(qtd * unit, 4)))
    K._gravar_custo(proj, c)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["cena", "produto"])
    ap.add_argument("alvo", help="cena: descrição do fundo. produto: recorte .png ou pasta")
    ap.add_argument("descricao", nargs="?", help="produto: a cena (ou use --cena)")
    ap.add_argument("--cena", help="produto: descrição da cena")
    ap.add_argument("--destino", default="instagram-feed", help="define a proporção (padrão instagram-feed, 4:5)")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--tamanho", default="1K", choices=["1K", "2K", "4K"])
    ap.add_argument("--variacoes", type=int, default=1, help="gerações por item (estimativa e geração; 2 é comum)")
    ap.add_argument("--modelo", help="padrão em video-ia/assets/precos.json")
    ap.add_argument("--nome", help="cena: nome curto do arquivo (padrão: derivado da descrição)")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--ignorar-orcamento", action="store_true")
    a = ap.parse_args()

    d = C.destinos().get(a.destino) or C.sair(f"Destino desconhecido: {a.destino}")
    ratio = proporcao(d)
    p = C.pastas(a.projeto)
    proj = Proj(p["raiz"].parent)
    modelo, info = info_imagem(tabela_precos(), a.modelo)
    if a.modo == "cena":
        itens = [(None, prompt_cena(a.alvo, ratio), f"cena_{a.nome or C.slug(a.alvo)[:30]}", [])]
    else:
        cena = a.cena or a.descricao or C.sair("produto: descreva a cena (argumento ou --cena)")
        recs = C.listar_imagens(a.alvo)
        if not recs:
            C.sair(f"Sem recortes em {a.alvo}")
        itens = [(r, prompt_produto(cena, ratio), f"{r.stem}_{C.slug(cena)[:24]}", [r]) for r in recs]
    nref = 1 if a.modo == "produto" else 0
    unit = custo_imagem(a.tamanho, nref, info)
    serv = servico(modelo, a.tamanho, a.modo)
    total = round(len(itens) * a.variacoes * unit, 4)
    print(f"{len(itens)} item(ns) x {a.variacoes} geração(ões) | {modelo} {a.tamanho} {ratio} | estimado US$ {total:.2f}")

    if a.simular:
        estimar(proj, serv, len(itens) * a.variacoes, unit)
        print(f"estimativa gravada em plano/custo.json (real: false). Mostre ao usuário e peça o OK.")
    else:
        if not any(i["servico"] == serv and not i.get("real") for i in K._custo_atual(proj)["itens"]):
            C.sair("Sem estimativa prévia. Rode com --simular, mostre o custo ao usuário e só gere depois do OK.", 3)
        K.barrar_por_orcamento(proj, total, a.ignorar_orcamento)
        k = chave()
        teto = K.limite(proj, total)
    tmp = Path(tempfile.mkdtemp(prefix="fotos_ia_"))
    p["ia"].mkdir(parents=True, exist_ok=True)
    for rec, texto, base, refs in itens:
        imgs = [achatar(r, tmp) for r in refs]
        req = montar_requisicao_imagem(texto, imgs, ratio, a.tamanho, modelo)
        h = hash_requisicao(req)
        for v in range(a.variacoes):
            hv = h if v == 0 else h + str(v)
            alvo, existe = proxima_versao(p["ia"], base, hv, a.simular)
            if existe:
                print(f"  {alvo.name}: já existe (mesma entrada)")
                continue
            meta = {"simulado": a.simular, "hash": hv, "modo": a.modo, "modelo": modelo, "prompt": texto,
                    "destino": a.destino, "custo_usd": 0.0 if a.simular else unit,
                    "gerado_em": datetime.datetime.now().isoformat(timespec="seconds")}
            if rec is not None:
                meta["referencia"] = rec.name
                meta["alerta"] = "produto_redesenhado: o modelo refez o produto; conferir cor, forma, estampa, texto, logo"
            if a.simular:
                placeholder_png(alvo, ratio)
                print(f"  {alvo.name} [SIMULADO]")
            else:
                K.parar_se_estourar(proj, unit, teto)
                item = extrair(criar(req, k), "image")
                if not item:
                    print(f"  FALHA {base}: resposta sem imagem (bloqueio de segurança? reescreva a descrição)", file=sys.stderr)
                    continue
                salvar_imagem(item, k, alvo)
                K.registrar_gasto(proj, serv, 1, "imagem", unit)
                txt = f"IA generativa ({modelo}), marca SynthID — termos ai.google.dev/gemini-api/terms; rotule como gerada por IA onde a plataforma exigir"
                if rec is not None:
                    txt += "; PRODUTO REDESENHADO PELA IA: conferir fidelidade antes de publicar"
                C.licenca_linha(proj.raiz, alvo.relative_to(proj.raiz).as_posix(), txt)
                print(f"  {alvo.relative_to(proj.raiz)}  US$ {unit:.3f}")
            C.gravar_json(alvo.with_name(alvo.name + ".json"), meta)
    if a.modo == "cena":
        print("Próximo: padronizar.py --fundo <cena.png> --destino ... (o recorte real entra por cima). Olhe a cena antes.")
    else:
        print("Próximo: contato.py fotos/recortes fotos/ia (compare original x IA) e avise o usuário do que mudou.")


if __name__ == "__main__":
    main()
