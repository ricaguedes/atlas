#!/usr/bin/env python3
"""Gera o keyframe (imagem) de início ou fim de um plano "ia": gerado/ia/<plano>_frame_ini.png (ou _frame_fim.png).

Usa a folha do personagem como referência (consistência) e o modelo de imagem. O clipe.py exige o keyframe de início
em todo plano com personagem e o usa como primeiro frame do vídeo (--fim: último). Idempotente; --nova grava
<plano>_frame_ini_altNN.png e --adotar p01:alt01 a promove.
Prompt manual: campo prompt_ia_frame_ini (ou prompt_ia_frame_fim) do plano no shotlist. Para ao passar de 1,5x o estimado.
--simular não usa rede nem chave.
"""
import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _api import chave, criar, extrair, placeholder_png, salvar_imagem  # noqa: E402
from _custo import barrar_por_orcamento, limite, parar_se_estourar, registrar_gasto  # noqa: E402
from _gem import (custo_imagem, eh_simulado, gravar_json, hash_requisicao, info_imagem,  # noqa: E402
                  info_video, ler_json, montar_requisicao_imagem, proporcao, registrar_licenca, resumo_requisicao,
                  tabela_precos)
from _prompt import GEMEOS, Projeto, camera_frase, selecionar_referencias, sujeito  # noqa: E402


def prompt_keyframe(proj, plano, refs, qual):
    blocos = [f"A single cinematic still frame, the {'opening' if qual == 'ini' else 'closing'} frame of a short shot. "
              f"{camera_frase(plano)} Style: {proj.estilo}."]
    blocos += [sujeito(proj, pe) for pe in plano.get("personagens", [])]
    if plano.get("cenario"):
        blocos.append(f"Setting: {plano['cenario']}.")
    blocos.append(f"Lighting: {proj.luz(plano)}.")
    for i, (pid, _) in enumerate(refs, 1):
        nome = proj.personagem_roteiro(pid).get("nome", pid)
        blocos.append(f"Reference image {i} is the character sheet of {nome}: keep face, hair, outfit and proportions identical; "
                      "do not copy the sheet layout or background.")
    if len(plano.get("personagens", [])) > 1:
        blocos.append(GEMEOS)
    blocos.append("No text, captions, logos or watermarks. Main subject inside the central safe area.")
    return " ".join(blocos)


def adotar(proj, alvo, qual):
    """--adotar p01:alt02: a alternativa vira o keyframe do plano (o anterior fica como _anteriorNN)."""
    pid, alt = alvo.split(":")
    origem, oficial = proj.ia / f"{pid}_frame_{qual}_{alt}.png", proj.ia / f"{pid}_frame_{qual}.png"
    if not origem.exists():
        sys.exit(f"erro: {origem} não existe")
    if oficial.exists():
        n = 1
        while (proj.ia / f"{pid}_frame_{qual}_anterior{n:02d}.png").exists():
            n += 1
        shutil.copy2(oficial, proj.ia / f"{pid}_frame_{qual}_anterior{n:02d}.png")
    shutil.copy2(origem, oficial)
    shutil.copy2(origem.with_suffix(".json"), oficial.with_suffix(".json"))
    registrar_licenca(proj.raiz, f"gerado/ia/{oficial.name}", ler_json(oficial.with_suffix(".json"), {}).get("modelo"),
                      eh_simulado(oficial))
    print(f"adotado: {origem.name} -> {oficial.name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--plano", action="append", help="id do plano (repetível); padrão: os planos ia com personagem")
    ap.add_argument("--fim", action="store_true", help="gera o último frame em vez do primeiro")
    ap.add_argument("--nova", action="store_true", help="gera alternativa mesmo com keyframe existente")
    ap.add_argument("--adotar", metavar="PLANO:altNN", help="promove uma alternativa (ex.: p01:alt01) a keyframe do plano e sai")
    ap.add_argument("--tamanho", default="1K", choices=["1K", "2K", "4K"])
    ap.add_argument("--modelo", help="padrão em assets/precos.json")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--ignorar-orcamento", action="store_true")
    a = ap.parse_args()
    qual = "fim" if a.fim else "ini"

    proj = Projeto(a.projeto, simulado=a.simular)
    if a.adotar:
        return adotar(proj, a.adotar, qual)
    tab = tabela_precos()
    modelo, ii = info_imagem(tab, a.modelo)
    _, iv = info_video(tab)
    prop = proporcao(*proj.largura_altura)
    planos = [p for p in proj.planos_ia if (p["id"] in a.plano if a.plano else p.get("personagens"))]
    proj.ia.mkdir(parents=True, exist_ok=True)
    fila = []
    for pl in planos:
        alvo = proj.ia / f"{pl['id']}_frame_{qual}.png"
        if alvo.exists() and (a.simular or not eh_simulado(alvo)) and not a.nova:
            print(f"{pl['id']}: keyframe já existe; nada a fazer (--nova para alternativa)")
            continue
        if alvo.exists() and not (a.simular or eh_simulado(alvo)):
            n = 1
            while (proj.ia / f"{pl['id']}_frame_{qual}_alt{n:02d}.png").exists():
                n += 1
            alvo = proj.ia / f"{pl['id']}_frame_{qual}_alt{n:02d}.png"
        fila.append((pl, alvo))
    est = 0.0
    for pl, _ in fila:
        refs, av = selecionar_referencias(proj, pl, iv)
        est += custo_imagem(a.tamanho, len(refs), ii)
        for x in av:
            print(f"  aviso: {x}")
    print(f"keyframes a gerar: {len(fila)} | {modelo} {a.tamanho} | estimado US$ {est:.2f}")
    if not fila:
        return
    if not a.simular:
        barrar_por_orcamento(proj, est, a.ignorar_orcamento)
        k = chave()
    teto = limite(proj, est)
    for pl, alvo in fila:
        refs, _ = selecionar_referencias(proj, pl, iv)
        texto = pl.get(f"prompt_ia_frame_{qual}") or prompt_keyframe(proj, pl, refs, qual)
        req = montar_requisicao_imagem(texto, [c for _, c in refs], prop, a.tamanho, modelo)
        custo = custo_imagem(a.tamanho, len(refs), ii)
        if a.simular:
            print(json.dumps(resumo_requisicao(req), ensure_ascii=False, indent=2))
            placeholder_png(alvo, prop)
            custo = 0.0
        else:
            parar_se_estourar(proj, custo, teto)
            item = extrair(criar(req, k), "image")
            if not item:
                print(f"  FALHA {pl['id']}: resposta sem imagem", file=sys.stderr)
                continue
            salvar_imagem(item, k, alvo)
            registrar_gasto(proj, f"{modelo} {a.tamanho} (keyframes)", 1, "imagem", custo)
            registrar_licenca(proj.raiz, str(alvo.relative_to(proj.raiz)), modelo)
        gravar_json(alvo.with_suffix(".json"), {"simulado": a.simular, "modelo": modelo, "hash": hash_requisicao(req),
                                                "prompt": texto, "custo_usd": custo,
                                                "gerado_em": datetime.datetime.now().isoformat(timespec="seconds")})
        print(f"  {alvo.relative_to(proj.raiz)}" + ("  [SIMULADO]" if a.simular else f"  US$ {custo:.3f}"))


if __name__ == "__main__":
    main()
