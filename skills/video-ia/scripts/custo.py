#!/usr/bin/env python3
"""Estima o custo da rota "ia" do shotlist (folhas, keyframes dos planos com personagem, clipes) usando assets/precos.json.

Sem rede e sem chave. Mostra a tabela e grava os itens da video-ia em plano/custo.json
(real false; total_estimado é a base do limite de 1,5x dos scripts que gastam).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _custo import estimar, gravar_estimativa, total  # noqa: E402
from _gem import tabela_precos  # noqa: E402
from _prompt import Projeto  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projeto", default=".", help="pasta do projeto (padrão: atual)")
    ap.add_argument("--resolucao", default="720p", choices=["360p", "720p", "1080p", "4k"])
    ap.add_argument("--variacoes", type=int, default=2, help="gerações por plano (descarte 2-3; padrão 2)")
    ap.add_argument("--tamanho-folha", default="2K", choices=["1K", "2K", "4K"])
    ap.add_argument("--modelo-imagem", help="padrão: o de assets/precos.json (ex.: gemini-3-pro-image)")
    ap.add_argument("--modelo-video", help="padrão: o de assets/precos.json")
    ap.add_argument("--sem-keyframes", action="store_true",
                    help="não conta keyframes (padrão: 1 keyframe de início, 2 tentativas, em todo plano com personagem)")
    ap.add_argument("--nao-gravar", action="store_true", help="só mostra, não altera plano/custo.json")
    a = ap.parse_args()

    proj = Projeto(a.projeto)
    if not proj.planos_ia:
        print("nenhum plano com rota 'ia' no shotlist; custo da video-ia = 0")
    itens, avisos = estimar(proj, a.resolucao, a.variacoes, a.tamanho_folha, a.modelo_imagem,
                            a.modelo_video, keyframes=not a.sem_keyframes)
    print(f"Preços conferidos em {tabela_precos()['conferido_em']} (assets/precos.json). Estimativa:")
    for i in itens:
        print(f"  {i['servico']:<58} {i['quantidade']:>6} {i['unidade']:<6} US$ {i['total']:>8.2f}")
    print(f"  {'TOTAL video-ia':<58} {'':>13} US$ {total(itens):>8.2f}   (parar e perguntar acima de US$ {1.5 * total(itens):.2f})")
    for av in dict.fromkeys(avisos):
        print(f"  aviso: {av}")
    orc = proj.brief.get("orcamento_usd")
    if orc is not None and total(itens) > orc:
        print(f"  ATENÇÃO: estimativa passa do orcamento_usd do brief (US$ {orc}); pergunte ao usuário antes de gerar.")
    if not a.nao_gravar:
        gravar_estimativa(proj, itens)
        print("gravado: plano/custo.json (itens real false)")


if __name__ == "__main__":
    main()
