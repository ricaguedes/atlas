#!/usr/bin/env python3
"""Roda qualquer modelo do Replicate: estima custo -> envia entradas -> espera -> baixa -> registra custo e licença.
Chave: variável de ambiente REPLICATE_API_TOKEN (nunca em arquivo). --simular não usa rede nem chave.
Modelo oficial: dono/nome. Modelo de comunidade: dono/nome:versao_hash. Saída em gerado/vfx/. Idempotente.
Mesmo fluxo de custo do fal_run.py (--simular antes do roteiro; depois do OK, sem --simular)."""
from __future__ import annotations

import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _nuvem as N  # noqa: E402
import _vfx as V  # noqa: E402

NOME, TABELA, CHAVE_ENV = "replicate", "replicate", "REPLICATE_API_TOKEN"
COMO_CHAVE = "Crie em replicate.com/account/api-tokens e exporte: export REPLICATE_API_TOKEN=… (Windows: setx …)."
API = "https://api.replicate.com/v1"
CABECALHO = lambda c: {"Authorization": f"Bearer {c}"}  # noqa: E731


def enviar(arq: Path, chave: str) -> str:
    """Upload multipart para /v1/files. Devolve a URL (urls.get)."""
    import mimetypes
    tipo = mimetypes.guess_type(arq.name)[0] or "application/octet-stream"
    b = uuid.uuid4().hex
    corpo = (f"--{b}\r\nContent-Disposition: form-data; name=\"content\"; filename=\"{arq.name}\"\r\n"
             f"Content-Type: {tipo}\r\n\r\n").encode() + arq.read_bytes() + f"\r\n--{b}--\r\n".encode()
    r = V.http("POST", f"{API}/files", {**CABECALHO(chave), "Content-Type": f"multipart/form-data; boundary={b}"},
               corpo, timeout=600)
    return r["urls"]["get"]


def executar(modelo: str, corpo: dict, espera: int, chave: str) -> dict:
    nome, _, versao = modelo.partition(":")
    if versao:
        p = V.http("POST", f"{API}/predictions", CABECALHO(chave), {"version": versao, "input": corpo})
    else:
        p = V.http("POST", f"{API}/models/{nome}/predictions", {**CABECALHO(chave), "Prefer": "wait=30"}, {"input": corpo})
    print(f"predição: {p.get('id')}", flush=True)
    t0 = time.time()
    while p.get("status") in ("starting", "processing") and time.time() - t0 < espera:
        time.sleep(3)
        p = V.http("GET", p["urls"]["get"], CABECALHO(chave))
    if p.get("status") != "succeeded":
        V.sair(f"Replicate terminou como '{p.get('status')}': {json.dumps(p.get('error'))[:300]}", 5)
    return {"output": p["output"], "metrics": p.get("metrics")}


if __name__ == "__main__":
    ap = N.argumentos("Roda um modelo do Replicate.",
                      "replicate_run.py firtoz/trellis -e images=produto.png --projeto . --plano p05 --sufixo objeto3d --simular")
    N.principal(ap.parse_args(), sys.modules[__name__])
