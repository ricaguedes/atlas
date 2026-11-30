#!/usr/bin/env python3
"""Gera a folha de personagem (frente, 3/4, perfil, costas e 4 expressões, fundo neutro).

Lê descricao_visual de plano/roteiro.json e o estilo de plano/brief.json; grava
elenco/referencias/<id>.png (+ candidatas <id>_cNN.png). No elenco/elenco.json só preenche `referencia`
(cria o personagem se não existir; dados de personagem 3D existentes ficam como estão) e registra
cada arquivo em licencas.md. Para sozinho ao passar de 1,5x o estimado.
Idempotente: não gera de novo se a folha real já existe (use --nova para candidatas extras
e --adotar <id>:<cNN> para trocar a oficial). --simular não usa rede nem chave.
"""
import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _api import chave, criar, extrair, placeholder_png, salvar_imagem  # noqa: E402
from _custo import barrar_por_orcamento, limite, parar_se_estourar, personagens_ia, registrar_gasto  # noqa: E402
from _gem import (custo_imagem, eh_simulado, gravar_json, hash_requisicao, info_imagem, ler_json,  # noqa: E402
                  montar_requisicao_imagem, registrar_licenca, resumo_requisicao, tabela_precos)
from _prompt import Projeto  # noqa: E402


def prompt_folha(proj, pid):
    p = proj.personagem_roteiro(pid)
    real = any(x in proj.estilo.lower() for x in ("photo", "realistic", "realista", "fotorreal", "live-action"))
    pele = (" Natural skin texture, subtle asymmetry, same person photographed in one session, no airbrushing." if real else "")
    return (f"Character design reference sheet (turnaround) of {p.get('nome', pid)}: {p.get('descricao_visual', '')}. "
            f"Style: {proj.estilo}.{pele} Single image on a plain neutral light-grey background, flat even lighting with no "
            "cast shadows, no scenery, no props, no text, no labels. Top row: full-body standing pose in a neutral stance seen "
            "from the front, three-quarter view, side profile and back view, same scale and aligned on one baseline. "
            "Bottom row: four head close-ups with the expressions neutral, happy, talking with the mouth open and surprised. "
            "The face, hair, outfit, colors and proportions must be identical in every view.")


def atualizar_elenco(proj, pid, rel):
    """Só preenche `referencia`; não mexe em formato, modelo, animações nem boca de um personagem que já existe."""
    ent = proj.entrada_elenco(pid)
    if ent is None:
        ent = {"id": pid}
        proj.elenco.setdefault("personagens", []).append(ent)
    ent["referencia"] = rel
    assert isinstance(ent["id"], str) and isinstance(ent["referencia"], str)
    gravar_json(proj.elenco_path, proj.elenco)


def proximo(pasta, pid):
    n = 1
    while (pasta / f"{pid}_c{n:02d}.png").exists():
        n += 1
    return n


def adotar(proj, alvo):
    pid, cand = alvo.split(":")
    pasta = proj.raiz / "elenco/referencias"
    origem, oficial = pasta / f"{pid}_{cand}.png", pasta / f"{pid}.png"
    if not origem.exists():
        sys.exit(f"erro: {origem} não existe")
    if oficial.exists():
        k = 1
        while (pasta / f"{pid}_anterior{k:02d}.png").exists():
            k += 1
        shutil.copy2(oficial, pasta / f"{pid}_anterior{k:02d}.png")
    shutil.copy2(origem, oficial)
    shutil.copy2(origem.with_suffix(".json"), oficial.with_suffix(".json"))
    atualizar_elenco(proj, pid, f"elenco/referencias/{pid}.png")
    registrar_licenca(proj.raiz, f"elenco/referencias/{pid}.png", ler_json(oficial.with_suffix(".json"), {}).get("modelo"),
                      eh_simulado(oficial))
    print(f"adotada: {origem.name} -> {oficial.name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--personagem", action="append", help="id (repetível); padrão: todos os da rota ia")
    ap.add_argument("--candidatas", type=int, default=1, help="quantas folhas gerar (padrão 1)")
    ap.add_argument("--nova", action="store_true", help="gera candidatas mesmo com folha oficial existente")
    ap.add_argument("--adotar", help="<id>:<cNN> promove uma candidata a folha oficial")
    ap.add_argument("--tamanho", default="2K", choices=["1K", "2K", "4K"])
    ap.add_argument("--modelo", help="padrão em assets/precos.json (premium: gemini-3-pro-image)")
    ap.add_argument("--simular", action="store_true", help="sem rede/chave: mostra requisição, custo e grava placeholder")
    ap.add_argument("--ignorar-orcamento", action="store_true")
    a = ap.parse_args()

    proj = Projeto(a.projeto, simulado=a.simular)
    if a.adotar:
        return adotar(proj, a.adotar)
    modelo, info = info_imagem(tabela_precos(), a.modelo)
    ids = a.personagem or personagens_ia(proj)
    pasta = proj.raiz / "elenco/referencias"
    fila = []
    for pid in ids:
        oficial = pasta / f"{pid}.png"
        if oficial.exists() and (a.simular or not eh_simulado(oficial)) and not a.nova:
            print(f"{pid}: folha já existe ({oficial.name}); nada a fazer (--nova para candidatas)")
            continue
        fila.append(pid)
    est = round(len(fila) * a.candidatas * custo_imagem(a.tamanho, 0, info), 4)
    print(f"folhas a gerar: {len(fila)} x {a.candidatas} | modelo {modelo} {a.tamanho} | estimado US$ {est:.2f}")
    if not a.simular and fila:
        barrar_por_orcamento(proj, est, a.ignorar_orcamento)
        k = chave()
    teto = limite(proj, est)
    for pid in fila:
        req = montar_requisicao_imagem(prompt_folha(proj, pid), [], "16:9", a.tamanho, modelo)
        h = hash_requisicao(req)
        if a.simular:
            print(f"[{pid}] requisição (simulada):\n" + json.dumps(resumo_requisicao(req), ensure_ascii=False, indent=2))
        novas = []
        for _ in range(a.candidatas):
            n = proximo(pasta, pid)
            cand = pasta / f"{pid}_c{n:02d}.png"
            gasto = 0.0
            if a.simular:
                placeholder_png(cand, "16:9")
            else:
                parar_se_estourar(proj, custo_imagem(a.tamanho, 0, info), teto)
                item = extrair(criar(req, k), "image")
                if not item:
                    sys.exit(f"erro: resposta sem imagem para {pid} (filtro de segurança? ajuste a descrição)")
                salvar_imagem(item, k, cand)
                gasto = custo_imagem(a.tamanho, 0, info)
                registrar_gasto(proj, f"{modelo} {a.tamanho} (folha de personagem)", 1, "imagem", gasto)
                registrar_licenca(proj.raiz, str(cand.relative_to(proj.raiz)), modelo)
            novas.append(cand)
            gravar_json(cand.with_suffix(".json"), {"simulado": a.simular, "modelo": modelo, "hash": h,
                                                    "prompt": req["input"][0]["text"], "custo_usd": gasto,
                                                    "gerado_em": datetime.datetime.now().isoformat(timespec="seconds")})
            print(f"{pid}: {cand.relative_to(proj.raiz)}" + ("  [SIMULADO]" if a.simular else f"  US$ {gasto:.3f}"))
        oficial = pasta / f"{pid}.png"
        if not oficial.exists() or (not a.simular and eh_simulado(oficial)):
            shutil.copy2(novas[0], oficial)
            shutil.copy2(novas[0].with_suffix(".json"), oficial.with_suffix(".json"))
            if not a.simular:
                registrar_licenca(proj.raiz, f"elenco/referencias/{pid}.png", modelo)
        atualizar_elenco(proj, pid, f"elenco/referencias/{pid}.png")


if __name__ == "__main__":
    main()
