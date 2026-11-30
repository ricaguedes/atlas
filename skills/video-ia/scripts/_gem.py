"""Núcleo comum da video-ia: caminhos, preços, estimativa e montagem das requisições.

Só biblioteca padrão. Nada aqui faz rede nem grava custo (isso fica em _api.py e _custo.py).
"""
import base64
import hashlib
import json
import math
import os
from pathlib import Path

RAIZ_SKILL = Path(__file__).resolve().parent.parent
BASE = os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
ENDPOINT = BASE + "/interactions"
SEM_AUDIO = "No dialogue. No music. No extra sound effects."
SEM_TEXTO = "No text, captions, logos or watermarks in the frame."
LUZ_PADRAO = "soft key light from frame-left, warm tone, gentle fill from frame-right"


def ler_json(caminho, padrao=None):
    p = Path(caminho)
    if not p.exists():
        return padrao
    return json.loads(p.read_text(encoding="utf-8"))


def gravar_json(caminho, obj, bak=True):
    """Grava de forma atômica, mantendo .bak da versão anterior (bak=False: sem cópia)."""
    p = Path(caminho)
    p.parent.mkdir(parents=True, exist_ok=True)
    if bak and p.exists():
        p.with_suffix(p.suffix + ".bak").write_bytes(p.read_bytes())
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def eh_simulado(caminho):
    """True se o arquivo é placeholder de --simular (sidecar .json ao lado com simulado=true)."""
    meta = ler_json(Path(caminho).with_suffix(".json"), {})
    return bool(meta.get("simulado"))


def tabela_precos():
    return ler_json(RAIZ_SKILL / "assets" / "precos.json")


def registrar_licenca(raiz, rel, modelo, simulado=False):
    """Uma linha por arquivo gerado em <projeto>/licencas.md (contratos.md); mesma linha substitui. Placeholder não entra."""
    if simulado:
        return
    linha = (f"- {rel}: IA generativa, marca SynthID — gerado por {modelo}, "
             f"termos {tabela_precos()['termos_url']}\n")
    lic = Path(raiz) / "licencas.md"
    antigas = lic.read_text(encoding="utf-8").splitlines(keepends=True) if lic.exists() else []
    mantidas = [l if l.endswith("\n") else l + "\n" for l in antigas if not l.startswith(f"- {rel}: ")]
    lic.write_text("".join(mantidas) + linha, encoding="utf-8")


def proporcao(largura, altura):
    if altura > largura:
        return "9:16"
    if largura > altura:
        return "16:9"
    raise ValueError("quadrado (1:1) não é suportado pelo modelo de vídeo; use 9:16 ou 16:9")


def info_video(tabela, modelo=None):
    modelo = modelo or tabela["video"]["modelo_padrao"]
    return modelo, tabela["video"]["modelos"][modelo]


def info_imagem(tabela, modelo=None):
    modelo = modelo or tabela["imagem"]["modelo_padrao"]
    return modelo, tabela["imagem"]["modelos"][modelo]


def duracao_plano(plano, fps, info, dois_frames=False):
    """Segundos inteiros do clipe (cobre o plano; sobra se corta no Remotion). Devolve (seg, aviso)."""
    if plano.get("duracao_frames") and fps:
        bruto = plano["duracao_frames"] / fps
    else:
        bruto = float(plano.get("duracao_s_estimada") or info["duracao_min_s"])
    teto = info["duracao_max_com_dois_frames_s"] if dois_frames else info["duracao_max_s"]
    seg = max(info["duracao_min_s"], math.ceil(bruto))
    aviso = None
    if seg > teto:
        aviso = f"plano {plano.get('id')} pede {bruto:.1f}s, acima de {teto}s: divida o plano no roteiro"
        seg = teto
    return seg, aviso


def custo_clipe(seg, resolucao, n_imagens, info):
    tokens = seg * info["tokens_por_segundo"][resolucao]
    return round(tokens * info["usd_por_milhao_tokens_saida"] / 1e6 + n_imagens * info["entrada_usd_por_imagem"], 4)


def custo_imagem(tamanho, n_imagens, info):
    return round(info["usd_por_imagem"][tamanho] + n_imagens * info["entrada_usd_por_imagem"], 4)


def b64(caminho):
    return base64.b64encode(Path(caminho).read_bytes()).decode("ascii")


def mime(caminho):
    ext = Path(caminho).suffix.lower()
    return {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(ext, "image/png")


def parte_imagem(caminho):
    return {"type": "image", "data": b64(caminho), "mime_type": mime(caminho)}


def montar_requisicao_clipe(prompt, imagens, prop, resolucao, seg, modelo, entrega="uri", task=None, background=True):
    """Corpo do POST /v1beta/interactions para vídeo (imagens: lista de caminhos, na ordem do prompt).
    Padrão `background:true, store:true`: a chamada devolve o id da interação e o script espera por polling, para poder
    retomar sem pagar de novo. `background=False` (`--sincrono`) deixa a chamada aberta até o vídeo ficar pronto."""
    req = {
        "model": modelo,
        "input": [parte_imagem(i) for i in imagens] + [{"type": "text", "text": prompt}],
        "response_format": {"type": "video", "aspect_ratio": prop, "resolution": resolucao,
                            "duration": f"{seg}s", "delivery": entrega},
        "store": background, "background": background, "stream": False,
    }
    if task:
        req["generation_config"] = {"video_config": {"task": task}}
    return req


def montar_requisicao_imagem(prompt, imagens, prop, tamanho, modelo):
    """Corpo do POST /v1beta/interactions para imagem (folha de personagem ou keyframe)."""
    return {
        "model": modelo,
        "input": [{"type": "text", "text": prompt}] + [parte_imagem(i) for i in imagens],
        "response_format": {"type": "image", "aspect_ratio": prop, "image_size": tamanho},
        "store": False,
    }


def resumo_requisicao(req):
    """Cópia legível sem base64 (para mostrar e para calcular hash)."""
    def limpa(x):
        if isinstance(x, dict):
            if x.get("type") == "image" and "data" in x:
                h = hashlib.sha256(x["data"].encode()).hexdigest()[:12]
                return {**{k: v for k, v in x.items() if k != "data"}, "data": f"<base64 sha256:{h}>"}
            return {k: limpa(v) for k, v in x.items()}
        if isinstance(x, list):
            return [limpa(v) for v in x]
        return x
    return limpa(req)


def hash_requisicao(req):
    """Identifica a ENTRADA (modelo, imagens, texto, formato); background/store não mudam o resultado."""
    corpo = {k: v for k, v in resumo_requisicao(req).items() if k not in ("background", "store", "stream")}
    txt = json.dumps(corpo, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(txt.encode()).hexdigest()[:16]
