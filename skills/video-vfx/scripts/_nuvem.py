"""Fluxo comum de fal_run.py e replicate_run.py: estimar -> (simular | executar) -> baixar -> custo -> licença.
Idempotente (mesma entrada = reaproveita), licença NC bloqueada, 1,5x do estimado para. Não é um comando."""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import time
from pathlib import Path

import _vfx as V

PREFERIDAS = ["video", "image", "images", "model_mesh", "mesh", "glb", "model", "output", "file", "url"]


def argumentos(descricao: str, exemplo: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=descricao + "\n\nExemplo:\n  " + exemplo,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modelo", nargs="?", help="id do modelo/endpoint (ver --listar)")
    ap.add_argument("--entrada", "-e", action="append", default=[], metavar="CHAVE=ARQ|URL",
                    help="arquivo local (é enviado) ou URL; repita para várias entradas")
    ap.add_argument("--param", "-p", action="append", default=[], metavar="CHAVE=VALOR", help="parâmetro (valor JSON ou texto)")
    ap.add_argument("--json", help="corpo extra em JSON (mesclado)")
    ap.add_argument("--projeto"), ap.add_argument("--plano")
    ap.add_argument("--sufixo", default="api", help="nome da saída: <plano>_<sufixo>_vNN.<ext>")
    ap.add_argument("--ext", help="extensão da saída (padrão: a do modelo na tabela)")
    ap.add_argument("--saida", help="arquivo de saída exato (ignora gerado/vfx)")
    ap.add_argument("--n", type=float, default=1, help="quantas execuções/objetos (unidades 'video', 'imagem', 'run')")
    ap.add_argument("--quantidade", type=float, help="força a quantidade cobrada (ex.: segundos, megapixels)")
    ap.add_argument("--escala-saida", type=float, default=1, help="unidade mp: fator linear de upscale (2 = 4x os pixels)")
    ap.add_argument("--preco-unit", type=float, help="USD por unidade, para modelo fora da tabela")
    ap.add_argument("--unidade", help="s|video|mp|16frames|30frames|imagem|run, para modelo fora da tabela")
    ap.add_argument("--simular", action="store_true", help="não usa rede nem chave: estima, grava estimativa e cria placeholder")
    ap.add_argument("--yes", action="store_true", help="sem --projeto: confirma o gasto estimado")
    ap.add_argument("--sem-estimativa", action="store_true", help="roda sem estimativa prévia no custo.json (usuário já aprovou no chat)")
    ap.add_argument("--ok-excedente", action="store_true", help="usuário aprovou passar de 1,5x o estimado")
    ap.add_argument("--pesquisa", action="store_true", help="libera modelo NÃO COMERCIAL (só uso pessoal, pedido explícito)")
    ap.add_argument("--definir-midia", action="store_true", help="grava a saída como `midia` do plano (só se ela SUBSTITUI o clipe)")
    ap.add_argument("--espera", type=int, default=900, help="segundos máximos esperando o resultado")
    ap.add_argument("--listar", action="store_true", help="lista modelos da tabela com preço e licença")
    return ap


def valor(txt: str):
    try:
        return json.loads(txt)
    except Exception:
        return txt


def kv(lista):
    out = {}
    for it in lista:
        k, _, v = it.partition("=")
        if not v:
            V.sair(f"Esperava CHAVE=VALOR, recebi: {it}")
        out[k] = v
    return out


def quantidade(info: dict, entradas: dict, a) -> tuple[float, str]:
    unidade = a.unidade or info.get("unidade", "run")
    if a.quantidade is not None:
        return a.quantidade, unidade
    if unidade in ("video", "imagem", "run"):
        return a.n, unidade
    local = next((Path(v) for v in entradas.values() if Path(v).is_file()), None)
    if not local:
        V.sair(f"Unidade '{unidade}' depende do tamanho da entrada: passe um arquivo local em --entrada ou --quantidade.")
    v = V.info_video(local)
    if unidade == "s":
        return round(v["duracao_s"], 2), unidade
    if unidade in ("16frames", "30frames"):
        return round(v["frames"] / int(unidade[:2]), 2), unidade
    if unidade == "mp":
        return round(v["largura"] * v["altura"] * max(v["frames"], 1) * a.escala_saida ** 2 / 1e6, 2), unidade
    V.sair(f"Unidade desconhecida: {unidade}")


def placeholder(destino: Path):
    e = destino.suffix.lower().lstrip(".")
    if e in ("mp4", "mov", "webm"):
        cod = ["-c:v", "libvpx-vp9"] if e == "webm" else ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
        V.rodar(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x568:d=1:r=30", *cod, destino])
    elif e in ("png", "jpg", "jpeg", "webp"):
        V.rodar(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x568", "-frames:v", "1", destino])
    elif e == "glb":
        js = b'{"asset":{"version":"2.0"}}'
        js += b" " * (-len(js) % 4)
        destino.write_bytes(b"glTF" + struct.pack("<II", 2, 20 + len(js)) + struct.pack("<I", len(js)) + b"JSON" + js)
    else:
        destino.write_bytes(b"SIMULADO")


def coletar_arquivos(res, caminho="") -> list[tuple[str, str]]:
    """(chave, url) de tudo que parece arquivo no resultado."""
    achados = []
    if isinstance(res, dict):
        if isinstance(res.get("url"), str) and res["url"].startswith("http"):
            achados.append((caminho or "output", res["url"]))
        for k, v in res.items():
            if k != "url":
                achados += coletar_arquivos(v, k)
    elif isinstance(res, list):
        for i, v in enumerate(res):
            achados += coletar_arquivos(v, f"{caminho}{i}" if caminho else str(i))
    elif isinstance(res, str) and res.startswith("http") and caminho:
        achados.append((caminho, res))
    return achados


def principal(a, P):
    """P = módulo do provedor: NOME, TABELA, CHAVE_ENV, COMO_CHAVE, enviar(arq)->url, executar(modelo, corpo, espera)->resultado."""
    tabela = V.ler_json(V.AQUI / "precos.json", {}).get(P.TABELA, {})
    if a.listar:
        for m, i in tabela.items():
            print(f"{m:55s} US$ {i['usd']}/{i['unidade']:9s} {i['licenca']} — {i['uso']}")
        return
    if not a.modelo:
        V.sair("Informe o modelo (use --listar).")
    aviso = V.checar_licenca(a.modelo, a.pesquisa)
    info = tabela.get(a.modelo.split(":")[0])
    if not info:
        if a.preco_unit is None or not a.unidade:
            V.sair(f"Modelo fora da tabela de preços: passe --preco-unit e --unidade (preço da página do modelo) e confira a licença.", 2)
        info = {"unidade": a.unidade, "usd": a.preco_unit, "licenca": "não verificada", "uso": ""}
        aviso = (aviso + " " if aviso else "") + "AVISO: modelo fora da tabela; licença não verificada."
    if a.preco_unit is not None:
        info = {**info, "usd": a.preco_unit}
    entradas, params = kv(a.entrada), {k: valor(v) for k, v in kv(a.param).items()}
    qtd, unidade = quantidade(info, entradas, a)
    total = round(qtd * info["usd"], 4)
    projeto = V.achar_projeto(a.projeto)
    servico = f"{a.modelo} ({a.plano or a.sufixo})"
    print(f"{P.NOME} {a.modelo}: {qtd} {unidade} x US$ {info['usd']} = US$ {total:.4f} (estimativa; licença: {info['licenca']})"
          + (" [preço aproximado]" if info.get("aprox") else ""))
    if aviso:
        print(aviso)
    h = V.hash_de(a.modelo, {k: (v if not Path(v).is_file() else V.hash_de(v)) for k, v in entradas.items()}, params)
    ext = a.ext or info.get("ext", "mp4")
    ja = V.achar_por_hash(projeto, a.plano, a.sufixo, h, a.simular)
    if ja:
        print(f"Já existe (mesma entrada, não paga de novo): {ja}")
        return
    saida = V.proximo_caminho(projeto, a.plano, a.sufixo, ext, a.saida)
    if a.simular:
        if projeto:
            V.registrar_custo(projeto, servico, qtd, unidade, info["usd"], real=False)
        placeholder(saida)
        V.sidecar(saida, h, f"{P.NOME}:{a.modelo}", simulado=True, custo_estimado=total, params=params)
        print(f"SIMULADO: {saida} (+ .json simulado:true). Estimativa gravada em plano/custo.json." if projeto
              else f"SIMULADO: {saida}")
        return
    chave = os.environ.get(P.CHAVE_ENV)
    if not chave:
        V.sair(f"{P.CHAVE_ENV} não está definida. {P.COMO_CHAVE}\nNunca cole a chave no chat nem em arquivo do projeto.", 2)
    if projeto:
        if not a.sem_estimativa and not V.estimativa_de(projeto, servico):
            V.sair("Sem estimativa registrada para este gasto. Rode antes com --simular (entra no plano/custo.json e é "
                   "aprovada junto com o roteiro), ou --sem-estimativa se o usuário já aprovou no chat.", 3)
        V.barrar_excesso(projeto, total, a.ok_excedente)
    elif not a.yes:
        V.sair(f"Gasto estimado US$ {total:.4f}. Confirme com o usuário e repita com --yes.", 3)
    for k, v in list(entradas.items()):
        if Path(v).is_file():
            print(f"enviando {v} …", flush=True)
            entradas[k] = P.enviar(Path(v), chave)
    corpo = {**entradas, **params, **(json.loads(a.json) if a.json else {})}
    t0 = time.time()
    res = P.executar(a.modelo, corpo, a.espera, chave)
    V.gravar_json(saida.with_name(saida.name + ".resposta.json"), res)
    arqs = coletar_arquivos(res)
    if not arqs:
        V.sair(f"Resposta sem arquivo para baixar (veja {saida.name}.resposta.json).", 5)
    pref = sorted(arqs, key=lambda kv_: next((i for i, p in enumerate(PREFERIDAS) if kv_[0].startswith(p)), 99))
    chave0, url0 = pref[0]
    ext_real = Path(url0.split("?")[0]).suffix.lstrip(".").lower() or ext
    saida = saida.with_suffix("." + ext_real) if not a.saida else saida
    V.baixar(url0, saida)
    for k, u in pref[1:]:
        V.baixar(u, saida.with_name(f"{saida.stem}_{k}" + Path(u.split("?")[0]).suffix))
    V.sidecar(saida, h, f"{P.NOME}:{a.modelo}", simulado=False, params=params, segundos=round(time.time() - t0, 1))
    V.licenca_md(projeto, saida, info["licenca"], f"gerado por {P.NOME} ({a.modelo})")
    if projeto:
        V.registrar_custo(projeto, servico, qtd, unidade, info["usd"], real=True)
        c = V.ler_custo(projeto)
        print(f"custo: gasto real US$ {sum(i['total'] for i in c['itens'] if i['real']):.4f} de US$ "
              f"{sum(i['total'] for i in c['itens'] if not i['real']):.4f} estimados")
    if a.definir_midia and projeto:
        V.definir_midia(projeto, a.plano, saida)
    print(f"ok: {saida} em {time.time() - t0:.0f}s")
