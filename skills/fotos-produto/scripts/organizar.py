#!/usr/bin/env python3
"""Copia as fotos do usuário para <projeto>/fotos/originais/ (nome limpo, sem duplicata) e confere cada uma.

O original do usuário nunca é tocado: o script só COPIA, e a cópia fica somente-leitura (chmod 444).
O nome do arquivo (sem extensão) é o código do produto nas etapas seguintes: renomeie antes se preciso
(--nome codigo, só com 1 arquivo) ou use `codigo-2.jpg` para a 2ª foto do mesmo produto.
Avisa: foto pequena (menor que o mínimo dos destinos), HEIC, duplicata exata, imagem que já tem transparência.
Exemplos:
  organizar.py ~/Fotos/canecas --projeto .
  organizar.py IMG_0042.jpg --nome caneca-azul --projeto .
"""
from __future__ import annotations

import argparse
import shutil
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _comum as C  # noqa: E402

C.garantir_pillow()
from PIL import Image, ImageOps  # noqa: E402

MIN_LADO = 1000  # abaixo disso o lado maior não enche nem o destino de 1200 sem ampliar


def inspecionar(arq: Path) -> dict:
    try:
        with Image.open(arq) as im:
            im = ImageOps.exif_transpose(im)
            w, h = im.size
            alpha = im.mode in ("RGBA", "LA") and im.getchannel("A").getextrema()[0] < 255
            return {"largura": w, "altura": h, "modo": im.mode, "tem_alpha": bool(alpha)}
    except Exception as e:  # noqa: BLE001
        return {"erro": str(e)[:80]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entradas", nargs="+", help="arquivos ou pastas com fotos")
    ap.add_argument("--projeto", default=".")
    ap.add_argument("--nome", help="código/nome do produto (só com 1 arquivo)")
    a = ap.parse_args()

    destino = C.pastas(a.projeto)["originais"]
    destino.mkdir(parents=True, exist_ok=True)
    fontes = []
    for e in a.entradas:
        p = Path(e).expanduser()
        if not p.exists():
            C.sair(f"Não existe: {p}")
        fontes += C.listar_imagens(p) if p.is_dir() else [p]
    heic = [f for f in fontes if f.suffix.lower() in (".heic", ".heif")]
    fontes = [f for f in fontes if f not in heic]
    if a.nome and len(fontes) != 1:
        C.sair("--nome só vale com 1 arquivo.")

    existentes = {C.hash_arquivo(f): f for f in destino.iterdir() if f.is_file() and not f.name.startswith(".")}
    novos = dup = 0
    for f in fontes:
        h = C.hash_arquivo(f)
        if h in existentes:
            print(f"= duplicata de {existentes[h].name}: {f.name} (ignorada)")
            dup += 1
            continue
        nome = C.slug(a.nome or f.stem)
        alvo = destino / f"{nome}{f.suffix.lower()}"
        n = 2
        while alvo.exists():
            alvo = destino / f"{nome}-{n}{f.suffix.lower()}"
            n += 1
        shutil.copy2(f, alvo)
        alvo.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        existentes[h] = alvo
        info = inspecionar(alvo)
        av = []
        if "erro" in info:
            av.append(f"não abre ({info['erro']})")
        else:
            if max(info["largura"], info["altura"]) < MIN_LADO:
                av.append(f"pequena ({info['largura']}x{info['altura']}; destinos de 1200+ vão ampliar)")
            if info["tem_alpha"]:
                av.append("já tem transparência (o recorte reaproveita)")
        print(f"+ {alvo.relative_to(Path(a.projeto).resolve())}  {info.get('largura', '?')}x{info.get('altura', '?')}"
              + (f"  AVISO: {'; '.join(av)}" if av else ""))
        novos += 1
    for f in heic:
        print(f"! {f.name}: HEIC não é lido por aqui. Converta antes (mac: sips -s format jpeg \"{f.name}\" --out foto.jpg; "
              "Windows: abra no app Fotos > Salvar como JPEG).")
    print(f"{novos} nova(s), {dup} duplicata(s), {len(heic)} HEIC. Originais em {destino} (somente leitura).")


if __name__ == "__main__":
    main()
