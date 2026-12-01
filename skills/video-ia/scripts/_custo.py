"""Estimativa do shotlist e registro de gasto em plano/custo.json (formato de contratos.md)."""
import sys

from _gem import (custo_clipe, custo_imagem, duracao_plano, gravar_json, info_imagem, info_video,
                  ler_json, tabela_precos)

ETAPA = "video-ia"
DEFAULTS = {"variacoes": 2, "tentativas_folha": 2, "tentativas_frame": 2}


def personagens_ia(proj):
    """Ids dos personagens que aparecem em planos ia (precisam de folha de referência)."""
    ids = []
    for pl in proj.planos_ia:
        for pe in pl.get("personagens", []):
            if pe["id"] not in ids:
                ids.append(pe["id"])
    return ids


def estimar(proj, resolucao="720p", variacoes=2, tam_folha="2K", modelo_img=None, modelo_vid=None,
            keyframes=True, tentativas_folha=2, planos=None, so_faltantes=False, tentativas_frame=2):
    """Devolve (itens, avisos). Folhas só se faltam; keyframe (obrigatório) em todo plano com personagem que ainda não tem;
    clipes: todos (planejar) ou só os faltantes (so_faltantes)."""
    tab = tabela_precos()
    mv, iv = info_video(tab, modelo_vid)
    mi, ii = info_imagem(tab, modelo_img)
    avisos, itens = [], []
    precisam = personagens_ia(proj)
    folhas = [pid for pid in precisam if not proj.referencia(pid)]
    if folhas:
        n = len(folhas) * tentativas_folha
        tot = round(n * custo_imagem(tam_folha, 0, ii), 4)
        itens.append(_item(f"{mi} {tam_folha} (folha de personagem)", n, "imagem", tot))
    seg_total, tot_clipes, n_clipes = 0, 0.0, 0
    n_kf, tot_kf = 0, 0.0
    for pl in (planos if planos is not None else proj.planos_ia):
        ini, fim = proj.frames(pl["id"])
        n_refs = min(len([pe for pe in pl.get('personagens', []) if pe['id'] in precisam]), iv['max_personagens'])
        com_kf = bool(keyframes and pl.get("personagens") and not ini)  # keyframe a gerar: o clipe levará 1 imagem
        usa_frames = bool(ini or fim) or com_kf
        seg, aviso = duracao_plano(pl, proj.fps, iv, dois_frames=bool(ini and fim))
        if aviso:
            avisos.append(aviso)
        n_img = (int(bool(ini) or com_kf) + int(bool(fim))) if usa_frames else n_refs
        feitos = len(clipes_reais(proj, pl['id'])) if so_faltantes else 0
        faltam = max(0, variacoes - feitos)
        tot_clipes += faltam * custo_clipe(seg, resolucao, n_img, iv)
        seg_total += faltam * seg
        n_clipes += faltam
        if com_kf:
            n_kf += tentativas_frame
            tot_kf += tentativas_frame * custo_imagem("1K", n_refs, ii)
    if n_clipes:
        itens.append(_item(f"{mv} {resolucao} (clipes, {n_clipes} gerações)", seg_total, "s", round(tot_clipes, 4)))
    if n_kf:
        itens.append(_item(f"{mi} 1K (keyframes)", n_kf, "imagem", round(tot_kf, 4)))
    return itens, avisos


def clipes_reais(proj, plano_id):
    """Clipes já gerados de verdade (placeholders de --simular não contam)."""
    if not proj.ia.exists():
        return []
    achados = []
    for mp4 in sorted(proj.ia.glob(f"{plano_id}_v[0-9][0-9].mp4")):
        meta = ler_json(mp4.with_suffix(".json"), {})
        if not meta.get("simulado"):
            achados.append(mp4)
    return achados


def _item(servico, qtd, unidade, total, real=False, etapa=None):  # None = ETAPA lido na hora (a fotos-produto troca o global)
    return {"etapa": etapa or ETAPA, "servico": servico, "quantidade": qtd, "unidade": unidade,
            "preco_unit": round(total / qtd, 4) if qtd else 0, "total": round(total, 4), "real": real}


def total(itens):
    return round(sum(i["total"] for i in itens), 4)


def _custo_atual(proj):
    return ler_json(proj.raiz / "plano/custo.json", {"moeda": "USD", "itens": []})


def _gravar_custo(proj, c):
    """Formato de contratos.md: itens (real true|false), total_estimado (real false) e total_real (real true), de todas as etapas."""
    itens = c["itens"]
    c.pop("estimativa", None)
    c.pop("total", None)
    c["conferido_em"] = tabela_precos()["conferido_em"]
    c["total_estimado"] = total([i for i in itens if not i.get("real")])
    c["total_real"] = total([i for i in itens if i.get("real")])
    gravar_json(proj.raiz / "plano/custo.json", c)


def _meus(c, real, etapa=None):
    return [i for i in c["itens"] if i.get("etapa") == (etapa or ETAPA) and bool(i.get("real")) == real]


def gravar_estimativa(proj, itens, etapa=None, unidade=None):
    """Troca a estimativa da etapa (itens real false; com unidade, só os dessa unidade) em custo.json; o gasto real fica."""
    c = _custo_atual(proj)
    c["itens"] = [i for i in c["itens"] if not (i.get("etapa") == (etapa or ETAPA) and not i.get("real")
                                                 and unidade in (None, i.get("unidade")))] + itens
    _gravar_custo(proj, c)
    return c


def gasto_real(proj):
    return total(_meus(_custo_atual(proj), True))


def registrar_gasto(proj, servico, quantidade, unidade, valor, etapa=None):
    """Soma o gasto efetivo como item real true (um por serviço e etapa); a estimativa fica intacta."""
    c = _custo_atual(proj)
    for i in _meus(c, True, etapa):
        if i["servico"] == servico:
            i["quantidade"] += quantidade
            i["total"] = round(i["total"] + valor, 4)
            i["preco_unit"] = round(i["total"] / i["quantidade"], 4)
            break
    else:
        c["itens"].append(_item(servico, quantidade, unidade, valor, real=True, etapa=etapa))
    _gravar_custo(proj, c)


def limite(proj, estimativa_desta_execucao):
    """Teto de gasto real acumulado: 1,5x a estimativa da video-ia em custo.json (rode custo.py antes).
    Sem estimativa gravada, 1,5x a estimativa desta execução somada ao que já foi gasto."""
    est = total(_meus(_custo_atual(proj), False))
    if est:
        return round(1.5 * est, 4)
    return round(gasto_real(proj) + 1.5 * estimativa_desta_execucao, 4)


def parar_se_estourar(proj, proximo, teto):
    """Sai com código 4 se o gasto real + a próxima chamada passar do teto de 1,5x."""
    gasto = gasto_real(proj)
    if gasto + proximo > teto:
        print(f"PARADO: gasto real US$ {gasto:.2f} + próxima US$ {proximo:.2f} passa de 1,5x o estimado "
              f"(US$ {teto:.2f}). Pergunte ao usuário.")
        sys.exit(4)


def barrar_por_orcamento(proj, estimado, ignorar=False):
    """Sai com código 3 se o brief não autoriza gasto (orcamento_usd 0) ou se a execução estoura o orçamento.
    O orçamento é do vídeo: conta o gasto real de todas as etapas (video-ia, música da video-audio...)."""
    orc = proj.brief.get("orcamento_usd")
    if ignorar or orc is None:
        return
    previsto = round(estimado + total([i for i in _custo_atual(proj)["itens"] if i.get("real")]), 4)
    if orc == 0 or previsto > orc:
        print(f"parado: previsto US$ {previsto:.2f} (gasto real + esta execução) contra orcamento_usd "
              f"{orc} do brief. Pergunte ao usuário; se ele autorizar, atualize o brief ou use --ignorar-orcamento.",
              file=sys.stderr)
        sys.exit(3)
