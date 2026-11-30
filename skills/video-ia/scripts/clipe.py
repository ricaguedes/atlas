#!/usr/bin/env python3
"""Gera os clipes dos planos com rota "ia" do shotlist (gerado/ia/<plano>_vNN.mp4).

Por plano: monta prompt estruturado (câmera na frente), usa o keyframe gerado/ia/<plano>_frame_ini.png (obrigatório em
plano com personagem; rode keyframe.py antes, olhe o still e só então gere) ou, em plano sem personagem, as imagens
disponíveis; gera N variações, baixa, acusa cortes de cena que ninguém pediu (campo `cortes` do .json) e registra o gasto
real em plano/custo.json. Idempotente (mesma entrada = não regera; entrada mudou = nova versão).
RETOMÁVEL: a geração roda em segundo plano no servidor (background + store); o id da interação vai para
gerado/ia/<plano>_vNN.pendente.json ANTES de esperar. Timeout ou queda: rode de novo, o script só consulta aquele id
(não cria outra geração, não paga de novo). --sincrono deixa a chamada aberta (só para depurar).
Para sozinho se o gasto real passar de 1,5x a estimativa. --simular não usa rede nem chave.
Prompt manual de um plano: campo prompt_ia do shotlist (inglês).
Mídia do plano: o plano sem `midia` recebe a 1ª variação não rejeitada; --escolher p01=v02 grava a escolhida
em planos[].midia (shotlist.json, com .bak); --rejeitar p01=v01 marca a variação reprovada na revisão.
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _api import (Falhou, baixar_midia, chave, consultar, cortes_de_cena, criar, esperar_interacao, extrair,  # noqa: E402
                  placeholder_mp4)
from _custo import barrar_por_orcamento, gasto_real, limite, parar_se_estourar, registrar_gasto  # noqa: E402
from _gem import (custo_clipe, duracao_plano, eh_simulado, gravar_json, hash_requisicao, info_video,  # noqa: E402
                  ler_json, montar_requisicao_clipe, proporcao, registrar_licenca, resumo_requisicao, tabela_precos)
from _prompt import Projeto, montar_prompt_clipe, selecionar_referencias  # noqa: E402


def preparar(proj, plano, a, iv, modelo):
    """Monta tudo de um plano sem rede: (requisição, seg, custo, avisos, meta)."""
    prop = proporcao(*proj.largura_altura)
    ini, fim = proj.frames(plano["id"])
    imagens = [f for f in (ini, fim) if f]
    refs, avisos = ([], []) if imagens else selecionar_referencias(proj, plano, iv)
    seg, aviso = duracao_plano(plano, proj.fps, iv, dois_frames=len(imagens) == 2)
    if aviso:
        avisos.append(aviso)
    imagens = imagens or [c for _, c in refs]
    prompt = montar_prompt_clipe(proj, plano, refs, seg, prop, n_frames=len([f for f in (ini, fim) if f]))
    req = montar_requisicao_clipe(prompt, imagens, prop, a.resolucao, seg, modelo, task=a.task, background=not a.sincrono)
    corpo = len(json.dumps(req))
    if corpo > 19_000_000:
        avisos.append(f"{plano['id']}: requisição com {corpo / 1e6:.1f} MB (limite ~20 MB); reduza as imagens de referência")
    meta = {"modelo": modelo, "resolucao": a.resolucao, "duracao_s": seg, "proporcao": prop, "prompt": prompt,
            "referencias": [str(i.relative_to(proj.raiz)) for i in imagens]}
    return req, seg, custo_clipe(seg, a.resolucao, len(imagens), iv), avisos, meta


def existentes(proj, pid, h, simular):
    """Clipes do plano com a mesma entrada (hash). Em modo real, placeholders não contam."""
    achados = []
    for mp4 in sorted(proj.ia.glob(f"{pid}_v[0-9][0-9].mp4")) if proj.ia.exists() else []:
        meta = ler_json(mp4.with_suffix(".json"), {})
        if meta.get("hash") == h and not meta.get("rejeitado") and (simular or not meta.get("simulado")):
            achados.append(mp4)
    return achados


def proxima_versao(proj, pid):
    n = 1
    while (proj.ia / f"{pid}_v{n:02d}.mp4").exists() or (proj.ia / f"{pid}_v{n:02d}.pendente.json").exists():
        n += 1
    return n


def pendentes(proj, pid):
    """Gerações já criadas (e cobradas) que ainda não viraram arquivo: [(caminho do .pendente.json, dados)]."""
    achados = []
    for pj in sorted(proj.ia.glob(f"{pid}_v[0-9][0-9].pendente.json")) if proj.ia.exists() else []:
        dados = ler_json(pj, {})
        if dados.get("id"):
            achados.append((pj, dados))
    return achados


def destino_de(pj):
    return pj.with_name(pj.name.replace(".pendente.json", ".mp4"))


def sem_keyframe(proj, planos):
    """Planos com personagem sem `_frame_ini.png` válido: o clipe sem still muda rosto, roupa e luz de um plano para outro."""
    return [pl["id"] for pl in planos if pl.get("personagens") and not proj.frames(pl["id"])[0]]


def plano_por_id(proj, pid):
    for pl in proj.planos_ia:
        if pl["id"] == pid:
            return pl
    sys.exit(f"erro: plano '{pid}' não existe no shotlist com rota ia")


def clipe_de(proj, item, simular):
    """'p01=v02' -> (plano, caminho do clipe existente; placeholder só com --simular)."""
    pid, _, v = item.partition("=")
    arq = proj.ia / f"{pid}_{v}.mp4"
    if not arq.exists():
        sys.exit(f"erro: {arq} não existe")
    if eh_simulado(arq) and not simular:
        sys.exit(f"erro: {arq.name} é placeholder de --simular; gere o clipe de verdade")
    return plano_por_id(proj, pid), arq


def midia_ok(proj, plano, simular):
    """True se plano.midia já aponta para um clipe de gerado/ia que existe (e não é placeholder em modo real)."""
    m = plano.get("midia") or ""
    arq = proj.raiz / m
    return m.startswith("gerado/ia/") and arq.exists() and (simular or not eh_simulado(arq)) \
        and not ler_json(arq.with_suffix(".json"), {}).get("rejeitado")


def primeira_aprovada(proj, pid, simular):
    """1ª variação do plano que a revisão não rejeitou; as sem corte acusado (`cortes` no .json) vêm antes."""
    boas = []
    for mp4 in sorted(proj.ia.glob(f"{pid}_v[0-9][0-9].mp4")):
        meta = ler_json(mp4.with_suffix(".json"), {})
        if not meta.get("rejeitado") and (simular or not meta.get("simulado")):
            boas.append((bool(meta.get("cortes")), mp4.name, mp4))
    return min(boas)[2] if boas else None


def definir_midia(proj, planos, simular, forcar=None):
    """Grava planos[].midia no shotlist: a escolha explícita (forcar {id: mp4}); sem ela, mantém a midia válida
    ou usa a 1ª aprovada; midia de gerado/ia/ inválida (rejeitada, apagada) e sem substituta vira null."""
    mudou = False
    for pl in planos:
        atual = pl.get("midia")
        valida = midia_ok(proj, pl, simular)
        arq = (forcar or {}).get(pl["id"]) or (None if valida else primeira_aprovada(proj, pl["id"], simular))
        if arq:
            novo = f"gerado/ia/{arq.name}"
        else:
            novo = atual if valida or not (atual or "").startswith("gerado/ia/") else None
        if novo != atual:
            pl["midia"] = novo
            mudou = True
            print(f"midia: {pl['id']} -> {novo}")
    if mudou:
        proj.salvar_shotlist()


def escolher(proj, itens, simular):
    """--escolher p01=v02 (explícito) ou vazio (1ª aprovada de cada plano sem midia): grava planos[].midia."""
    forcar = dict((pl["id"], arq) for pl, arq in (clipe_de(proj, i, simular) for i in itens))
    definir_midia(proj, proj.planos_ia, simular, forcar)


def rejeitar(proj, itens, simular):
    """Marca no .json do clipe que a revisão o reprovou; se era a midia do plano, passa para a 1ª aprovada."""
    for item in itens:
        pl, arq = clipe_de(proj, item, simular)
        meta = ler_json(arq.with_suffix(".json"), {})
        meta["rejeitado"] = True
        gravar_json(arq.with_suffix(".json"), meta, bak=False)
        print(f"rejeitado: {arq.name}")
        definir_midia(proj, [pl], simular)  # troca a midia se era este clipe (midia_ok vê o rejeitado)


def concluir(proj, k, resp, destino, info, modelo, pend=None):
    """Resposta completa -> arquivo, `.json`, gasto real, licença; só então apaga o `.pendente.json` (se o download cair,
    retomar baixa de novo sem pagar). Sem vídeo na resposta (bloqueio de segurança): Falhou."""
    item = extrair(resp, "video")
    if not item:
        raise Falhou("resposta sem vídeo (bloqueio de segurança? reescreva o prompt): " + json.dumps(resp)[:300])
    baixar_midia(item, k, destino)
    info.update(interaction_id=resp.get("id"))
    cortes = cortes_de_cena(destino)
    if cortes is not None:
        info["cortes"] = cortes
    registrar_gasto(proj, f"{modelo} {info['resolucao']} (clipes)", info["duracao_s"], "s", info["custo_usd"])
    registrar_licenca(proj.raiz, str(destino.relative_to(proj.raiz)), modelo)
    gravar_json(destino.with_suffix(".json"), info)
    if pend:
        pend.unlink(missing_ok=True)
    if cortes:
        print("  AVISO: corte(s) de cena em " + ", ".join(f"{c:.1f}s" for c in cortes)
              + f" em {destino.name}: rejeite (--rejeitar) ou use só o trecho antes do corte")
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--plano", action="append", help="id do plano (repetível); padrão: todos os de rota ia")
    ap.add_argument("--variacoes", type=int, default=2, help="gerações por plano (descarte 2-3; padrão 2)")
    ap.add_argument("--resolucao", default="720p", choices=["360p", "720p", "1080p", "4k"])
    ap.add_argument("--modelo", help="padrão em assets/precos.json")
    ap.add_argument("--task", choices=["text_to_video", "image_to_video", "reference_to_video"],
                    help="só se o prompt sozinho não escolher o modo (docs: último recurso)")
    ap.add_argument("--sincrono", action="store_true", help="chamada aberta até o vídeo ficar pronto, sem id para retomar (só para depurar)")
    ap.add_argument("--espera", type=int, default=900, metavar="S",
                    help="segundos esperando cada geração; estourou, o id fica no .pendente.json e a próxima execução retoma (padrão 900)")
    ap.add_argument("--sem-keyframe", action="store_true", help="gera plano com personagem sem keyframe (só para teste; a identidade oscila)")
    ap.add_argument("--escolher", nargs="*", metavar="PLANO=vNN",
                    help="grava o clipe aprovado (ex.: p01=v02) em planos[].midia do shotlist e sai; sem valor, "
                         "cada plano sem midia fica com a 1ª variação não rejeitada (sem corte acusado primeiro)")
    ap.add_argument("--rejeitar", nargs="+", metavar="PLANO=vNN",
                    help="marca variações reprovadas na revisão (não contam como geradas) e sai")
    ap.add_argument("--simular", action="store_true", help="sem rede/chave: mostra requisição e custo, grava placeholder")
    ap.add_argument("--ignorar-orcamento", action="store_true")
    a = ap.parse_args()

    proj = Projeto(a.projeto, simulado=a.simular)
    tab = tabela_precos()
    modelo, iv = info_video(tab, a.modelo)
    if a.rejeitar:
        return rejeitar(proj, a.rejeitar, a.simular)
    if a.escolher is not None:
        return escolher(proj, a.escolher, a.simular)
    planos = [p for p in proj.planos_ia if not a.plano or p["id"] in a.plano]
    if not planos:
        sys.exit("nenhum plano com rota 'ia' (ou id não encontrado) no shotlist")
    proj.ia.mkdir(parents=True, exist_ok=True)
    faltam_kf = [] if a.sem_keyframe else sem_keyframe(proj, planos)
    if faltam_kf:
        sys.exit("erro: plano com personagem precisa do keyframe antes do clipe: rode "
                 + " ".join(f"keyframe.py --plano {p}" for p in faltam_kf)
                 + ", olhe o still (rosto, roupa, cenário, luz) e então gere o vídeo. (--sem-keyframe ignora, só para teste)")

    trabalho, est, avisos = [], 0.0, []
    for pl in planos:
        if not a.simular:  # placeholders de simulação nunca ficam no caminho de uma geração real
            for mp4 in proj.ia.glob(f"{pl['id']}_v[0-9][0-9].mp4"):
                if eh_simulado(mp4):
                    mp4.unlink()
                    mp4.with_suffix(".json").unlink(missing_ok=True)
        req, seg, custo, av, meta = preparar(proj, pl, a, iv, modelo)
        avisos += av
        h = hash_requisicao(req)
        pend = [] if a.simular else pendentes(proj, pl["id"])  # já criadas e cobradas: só consultar
        ja = len(existentes(proj, pl["id"], h, a.simular)) + len([1 for _, d in pend if d.get("hash") == h])
        faltam = max(0, a.variacoes - ja)
        print(f"{pl['id']}: {seg}s {meta['proporcao']} {a.resolucao} | {len(meta['referencias'])} imagem(ns) | "
              f"{faltam} a gerar x US$ {custo:.2f}" + (f" | {len(pend)} pendente(s) a retomar (sem custo novo)" if pend else "")
              + ("" if faltam or pend else "  (já existe, pulando)"))
        if faltam or pend:
            trabalho.append((pl, req, h, seg, custo, faltam, meta, pend))
            est += faltam * custo
    for av in dict.fromkeys(avisos):
        print(f"  aviso: {av}")
    n_total = sum(t[5] for t in trabalho)
    if n_total:
        print(f"estimado desta execução: {n_total} geração(ões), US$ {est:.2f} | limite de parada 1,5x = US$ {limite(proj, est):.2f}")
    if n_total > iv["limite_tier1"]["rpd"]:
        print(f"  aviso: {n_total} requisições passam de {iv['limite_tier1']['rpd']}/dia (Tier 1); divida em dias")
    if not trabalho:
        definir_midia(proj, planos, a.simular)
        return
    if not a.simular:
        if n_total:
            barrar_por_orcamento(proj, est, a.ignorar_orcamento)
        k = chave()
    teto, falhas, mostrou = limite(proj, est), 0, False
    for pl, req, h, seg, custo, faltam, meta, pend in trabalho:
        # 1) retomar o que já foi criado (consulta o id; nunca cria outra geração)
        for pj, dados in pend:
            destino = destino_de(pj)
            try:
                resp = consultar(dados["id"], k)
                resp = esperar_interacao(resp, k, limite_s=a.espera)
                info = {x: dados[x] for x in dados if x not in ("id", "criado_em")}
                info.update(simulado=False, gerado_em=datetime.datetime.now().isoformat(timespec="seconds"))
                concluir(proj, k, resp, destino, info, dados["modelo"], pj)
            except Falhou as e:
                pj.unlink(missing_ok=True)
                falhas += 1
                print(f"  FALHA {destino.name} (pendente descartado, pode gerar de novo): {e}", file=sys.stderr)
                continue
            except Exception as e:  # noqa: BLE001
                falhas += 1
                expirou = "HTTP 404" in str(e)
                if expirou:
                    pj.unlink(missing_ok=True)
                print(f"  {'EXPIRADO' if expirou else 'AINDA PENDENTE'} {destino.name}: {e}"
                      + ("" if expirou else f". Rode de novo para retomar (id {dados['id']}); não paga outra vez."), file=sys.stderr)
                continue
            print(f"  {destino.relative_to(proj.raiz)}  retomado (US$ {dados['custo_usd']:.2f}, já cobrado)")
        # 2) gerar as que faltam
        for _ in range(faltam):
            if not a.simular:
                parar_se_estourar(proj, custo, teto)
            destino = proj.ia / f"{pl['id']}_v{proxima_versao(proj, pl['id']):02d}.mp4"
            info = dict(meta, hash=h, simulado=a.simular, custo_usd=0.0,
                        gerado_em=datetime.datetime.now().isoformat(timespec="seconds"))
            if a.simular:
                if not mostrou:
                    print("requisição (simulada, 1ª):\n" + json.dumps(resumo_requisicao(req), ensure_ascii=False, indent=2))
                    mostrou = True
                placeholder_mp4(destino, meta["proporcao"], seg)
                gravar_json(destino.with_suffix(".json"), info)
                print(f"  {destino.relative_to(proj.raiz)}  [SIMULADO]")
                continue
            pj, resp = destino.with_name(destino.stem + ".pendente.json"), {}
            try:
                resp = criar(req, k)
                if not a.sincrono:  # o id vai para o disco ANTES de esperar: queda ou timeout não perdem o que foi cobrado
                    gravar_json(pj, dict(meta, id=resp.get("id"), hash=h, custo_usd=custo,
                                         criado_em=datetime.datetime.now().isoformat(timespec="seconds")), bak=False)
                    resp = esperar_interacao(resp, k, limite_s=a.espera)
                concluir(proj, k, resp, destino, dict(info, custo_usd=custo), modelo, pj)
            except Falhou as e:
                pj.unlink(missing_ok=True)
                falhas += 1
                print(f"  FALHA {pl['id']}: {e}", file=sys.stderr)
                break
            except Exception as e:  # noqa: BLE001
                falhas += 1
                print(f"  FALHA {pl['id']}: {e}" + (f"\n  PENDENTE: {pj.relative_to(proj.raiz)} guarda o id {resp.get('id')}; rode de novo "
                                                    "para retomar sem pagar outra vez." if pj.exists() else ""), file=sys.stderr)
                break
            print(f"  {destino.relative_to(proj.raiz)}  US$ {custo:.2f}")
    definir_midia(proj, planos, a.simular)
    if not a.simular:
        print(f"gasto real da video-ia acumulado: US$ {gasto_real(proj):.2f} (plano/custo.json)")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
