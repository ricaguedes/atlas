#!/usr/bin/env python3
"""arquivar.py — depois da entrega, libera espaço apagando só o que dá para refazer.

  arquivar.py <projeto>            lista o que sairia, quanto libera e o espaço livre do disco (não apaga)
  arquivar.py <projeto> --aplicar  apaga (peça o OK do usuário antes)

Sai: proxies/, hf/.hyperframes/, hf/.stills/, hf/.tema/, remotion/node_modules/, remotion/.cache/, audio/.cache/, gerado/**/_tmp*.
Nunca toca: brutos/, marca/, acervo/, plano/, audio/ (exceto .cache), elenco/, gerado/ (exceto _tmp*),
saidas/ e o código do projeto Remotion. Só biblioteca padrão."""
import argparse, shutil, sys
from pathlib import Path

REFAZIVEIS = ["proxies", "hf/.hyperframes", "hf/.stills", "hf/.tema", "remotion/node_modules", "remotion/.cache", "audio/.cache"]


def tamanho(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink())


def humano(n: float) -> str:
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return "%.1f %s" % (n, u)
        n /= 1024
    return "%.1f TB" % n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()
    raiz = Path(a.projeto).expanduser().resolve()
    if not (raiz / "saidas" / "entrega.md").exists():
        sys.exit("sem saidas/entrega.md: arquive só depois da entrega")
    alvos = [raiz / r for r in REFAZIVEIS if (raiz / r).exists() and not (raiz / r).is_symlink()]
    alvos += [p for p in (raiz / "gerado").rglob("_tmp*")] if (raiz / "gerado").exists() else []
    total = 0
    for p in alvos:
        t = tamanho(p)
        total += t
        print("%s %-40s %s" % ("apagar" if a.aplicar else "sairia", p.relative_to(raiz), humano(t)))
        if a.aplicar:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    livre = shutil.disk_usage(raiz).free
    print("total: %s %s | disco livre: %s" % (humano(total), "liberados" if a.aplicar else "a liberar (rode com --aplicar após o OK)", humano(livre)))
    if a.aplicar:
        print("refazer depois: proxies (video-editar/scripts/proxies.py) e pacotes (`npm install` em remotion/, se o motor for o Remotion); o hf/ é regerado pelo montar_hf.py")


if __name__ == "__main__":
    main()
