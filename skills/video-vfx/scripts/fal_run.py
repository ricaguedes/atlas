#!/usr/bin/env python3
"""Roda qualquer modelo do fal.ai (fila): estima custo -> envia entradas -> espera -> baixa -> registra custo e licença.
Chave: variável de ambiente FAL_KEY (nunca em arquivo). --simular não usa rede nem chave (grava estimativa e placeholder).
Saída: gerado/vfx/<plano>_<sufixo>_vNN.<ext> + .json (simulado:true se for placeholder). Idempotente.
Fluxo com dinheiro: 1) --simular antes do roteiro (a estimativa entra em plano/custo.json e é aprovada com o roteiro);
2) depois do OK, o mesmo comando sem --simular (não pede confirmação de novo, exceto se passar de 1,5x o estimado)."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _nuvem as N  # noqa: E402
import _vfx as V  # noqa: E402

NOME, TABELA, CHAVE_ENV = "fal", "fal", "FAL_KEY"
COMO_CHAVE = "Crie em fal.ai/dashboard/keys e exporte: export FAL_KEY=… (Windows: setx FAL_KEY …)."
FILA = os.environ.get("FAL_QUEUE_URL", "https://queue.fal.run")  # sobrescrevível só para teste local
ARMAZ = os.environ.get("FAL_STORAGE_URL", "https://rest.alpha.fal.ai")
CABECALHO = lambda c: {"Authorization": f"Key {c}"}  # noqa: E731


def enviar(arq: Path, chave: str) -> str:
    """Upload para o storage do fal (initiate -> PUT). Devolve a URL do arquivo."""
    import mimetypes
    tipo = mimetypes.guess_type(arq.name)[0] or "application/octet-stream"
    ini = V.http("POST", f"{ARMAZ}/storage/upload/initiate?storage_type=fal-cdn-v3", CABECALHO(chave),
                 {"content_type": tipo, "file_name": arq.name})
    V.http("PUT", ini["upload_url"], {"Content-Type": tipo}, arq.read_bytes(), timeout=600, bruto=True)
    return ini["file_url"]


def executar(modelo: str, corpo: dict, espera: int, chave: str) -> dict:
    sub = V.http("POST", f"{FILA}/{modelo}", CABECALHO(chave), corpo)
    print(f"na fila: {sub.get('request_id')}", flush=True)
    t0 = time.time()
    while time.time() - t0 < espera:
        st = V.http("GET", sub["status_url"], CABECALHO(chave))
        if st.get("status") == "COMPLETED":
            return V.http("GET", sub["response_url"], CABECALHO(chave))
        time.sleep(4)
    V.sair(f"Tempo esgotado ({espera}s). Request {sub.get('request_id')} pode ainda estar rodando (e cobrando).", 5)


if __name__ == "__main__":
    ap = N.argumentos("Roda um modelo do fal.ai.",
                      "fal_run.py bria/video/background-removal/v3 -e video_url=clipe.mp4 -p background_color=Transparent "
                      "-p output_container_and_codec=webm_vp9 --projeto . --plano p03 --sufixo recorte --simular")
    N.principal(ap.parse_args(), sys.modules[__name__])
