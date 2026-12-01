#!/usr/bin/env python3
"""clap_sfx.py: busca de efeito sonoro por descrição na biblioteca do usuário (CLAP: LAION, Apache-2.0; código CC0).

Uso:
  clap_sfx.py indexar <pasta> [--projeto .]     embeddings de cada som -> <projeto>/audio/sfx/indice-clap.json (incremental)
  clap_sfx.py buscar "deep long whoosh" [-n 5] [--projeto .]   arquivos ordenados por semelhança com o texto (0 a 1)
  clap_sfx.py disponivel                        exit 0 se o ambiente e o modelo estão prontos
O modelo (laion/larger_clap_general, ~0,8 GB) baixa 1x. Consulta em INGLÊS curta e concreta ("short bright whoosh", "heavy
low impact", "soft click"): o texto em português casa mal. Só os 10 s iniciais de cada som entram no índice.
Instalação (1x): python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar clap  (Windows: python). Sem CLAP o pacote
funciona como antes (`eventos_sfx.py --indexar` grava só duração, pico e forma)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _venv as E  # noqa: E402

MODELO = "laion/larger_clap_general"
EXTS = (".wav", ".mp3", ".ogg", ".m4a", ".flac")
SR = 48000


def carregar():
    import torch
    from transformers import ClapModel, ClapProcessor
    modelo = ClapModel.from_pretrained(MODELO).eval()
    return torch, modelo, ClapProcessor.from_pretrained(MODELO)


def audio(arq: Path):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-t", "10", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype="<f4").copy()


def vetor(saida, torch):
    v = getattr(saida, "pooler_output", saida)       # transformers 5 devolve um objeto; as versões antigas, o tensor
    return torch.nn.functional.normalize(v, dim=-1)[0].tolist()


def indexar(pasta: Path, projeto: Path) -> int:
    saida = projeto / "audio" / "sfx" / "indice-clap.json"
    antigo = {s["arquivo"]: s for s in (json.loads(saida.read_text(encoding="utf-8")).get("sons", []) if saida.exists() else [])}
    arquivos = [f for f in sorted(pasta.rglob("*")) if f.suffix.lower() in EXTS]
    torch, modelo, proc = carregar()
    sons, novos = [], 0
    for f in arquivos:
        rel, st = str(f.relative_to(pasta)), f.stat()
        a = antigo.get(rel)
        if a and a.get("tamanho") == st.st_size and a.get("mtime") == round(st.st_mtime) and a.get("pasta") == pasta.name:
            sons.append(a)
            continue
        x = audio(f)
        if len(x) < 480:
            print(f"AVISO: {rel} vazio ou ilegível; ignorado", file=sys.stderr)
            continue
        with torch.no_grad():
            emb = vetor(modelo.get_audio_features(**proc(audio=[x], sampling_rate=SR, return_tensors="pt")), torch)
        sons.append({"arquivo": rel, "pasta": pasta.name, "tamanho": st.st_size, "mtime": round(st.st_mtime), "emb": [round(v, 5) for v in emb]})
        novos += 1
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({"modelo": MODELO, "pasta": str(pasta), "sons": sons}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"CLAP: {len(sons)} sons indexados ({novos} novos) -> {saida}")
    return 0


def buscar(texto: str, n: int, projeto: Path) -> int:
    f = projeto / "audio" / "sfx" / "indice-clap.json"
    if not f.exists():
        E.sair(f"Sem {f}: rode `clap_sfx.py indexar <pasta> --projeto {projeto}` (ou `eventos_sfx.py <projeto> --indexar <pasta>`).", 2)
    ind = json.loads(f.read_text(encoding="utf-8"))
    torch, modelo, proc = carregar()
    with torch.no_grad():
        q = torch.tensor(vetor(modelo.get_text_features(**proc(text=[texto], return_tensors="pt", padding=True)), torch))
    meta = {s["arquivo"]: s for s in json.loads((f.parent / "indice.json").read_text(encoding="utf-8")).get("sons", [])} if (f.parent / "indice.json").exists() else {}
    pontos = sorted(((float(q @ torch.tensor(s["emb"])), s["arquivo"]) for s in ind["sons"]), reverse=True)[:n]
    for p, arq in pontos:
        m = meta.get(arq, {})
        extra = f"  {m['util_s']} s úteis, {m['forma']}" if m else ""
        print(f"{p:5.2f}  {arq}{extra}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=("indexar", "buscar", "disponivel"))
    ap.add_argument("alvo", nargs="?", help="pasta de sons (indexar) ou texto da busca (buscar)")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("-n", type=int, default=5, help="quantos resultados")
    a = ap.parse_args()
    if a.comando == "disponivel":
        E.entrar("clap")
        try:
            from huggingface_hub import try_to_load_from_cache as t
            sys.exit(0 if isinstance(t(MODELO, "config.json"), str) else 1)
        except Exception:
            sys.exit(1)
    if not a.alvo:
        E.sair("falta o argumento (pasta ou texto)", 2)
    E.entrar("clap")
    projeto = Path(a.projeto).resolve()
    sys.exit(indexar(Path(a.alvo), projeto) if a.comando == "indexar" else buscar(a.alvo, a.n, projeto))


if __name__ == "__main__":
    main()
