#!/usr/bin/env python3
"""impressao.py: portão de impressão digital dos sites imersivos (anti-repetição).

  impressao.py modelo                      imprime o docs/impressao.json para preencher (com o vocabulário)
  impressao.py checar docs/impressao.json  confere as regras da partitura e compara com os sites já feitos
  impressao.py registrar docs/impressao.json [--saida impressoes-sites.json]
                                           grava o registro novo (anteriores + este) para o estúdio guardar:
                                           estudio.py cliente peca <slug> impressoes-sites.json "registro dos sites imersivos"
Registro lido: <estudio>/clientes/*/pecas/impressoes-sites.json (todos os clientes; --so-cliente: só o ativo),
ou --registro <arquivo>. <estudio> = ESTUDIO_DIR ou ~/.config/estudio (Windows: %USERPROFILE%\\.config\\estudio).
Regra: o site novo difere de CADA site anterior em pelo menos 4 das 6 dimensões (gramatica, nav, hero, forma,
fecho, assinatura). Reprovou: mude o plano, nunca o registro. Sai com 1 se reprovar. Só biblioteca padrão.
"""
import argparse, json, os, re, sys, unicodedata
from pathlib import Path

DIMENSOES = ["gramatica", "nav", "hero", "forma", "fecho", "assinatura"]
GRAMATICAS = ["filme", "capitulos", "superficie", "mundo", "poster", "galeria", "dividido", "cortes"]
DISPOSITIVOS = ["scrub", "fixo", "trilho", "revela", "cinetico", "planos", "contador", "fluxo", "ponteiro"]
MODELO = {
    "site": "nome-curto-do-site",
    "gramatica": "uma de: " + " | ".join(GRAMATICAS) + " | nova:<nome> (com proibições próprias)",
    "nav": "ex.: barra-minima | folio | app | mapa | marca-na-composicao | indice | divisor | barra-alta | nenhuma",
    "hero": "ex.: scrub-tela-cheia | planos-recortados | pagina-de-titulo | superficie-viva | objeto-1 | split-50 | corte-rapido",
    "forma": "dispositivos na ordem dos atos, separados por vírgula: " + ", ".join(DISPOSITIVOS),
    "telas": 10.5,
    "fecho": "ex.: fixo-com-cta | colofao | campo-de-entrada | chegada | colapso | corte-cta | etiqueta",
    "assinatura": "o movimento que só este site tem, numa frase",
    "frase": "é o site onde ... (do lado de quem visita)",
    "mundo": "paleta e tipo de imagem, para referência",
}


def norm(t) -> str:
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9:,]+", " ", t).strip()


def seq(s) -> list:
    return [x.strip() for x in norm(s).replace(" ", "").split(",") if x.strip()]


def mesma(dim: str, a: dict, b: dict) -> bool:
    if dim == "forma":
        sa, sb = seq(a.get("forma", "")), seq(b.get("forma", ""))
        perto = abs(float(a.get("telas", 0) or 0) - float(b.get("telas", 0) or 0)) <= 1.0
        return sa == sb or (len(sa) == len(sb) and perto)
    va, vb = norm(a.get(dim, "")), norm(b.get(dim, ""))
    if dim == "assinatura":
        pa, pb = set(va.split()), set(vb.split())
        return va == vb or (bool(pa | pb) and len(pa & pb) / len(pa | pb) >= 0.6)
    return va == vb


def regras(p: dict) -> list:
    erros = []
    for d in DIMENSOES + ["frase"]:
        if not str(p.get(d, "")).strip() or str(p.get(d, "")).startswith(("uma de:", "ex.:", "o movimento", "dispositivos", "é o site onde ...")):
            erros.append("preencha '%s'" % d)
    g = norm(p.get("gramatica", ""))
    if g and g not in GRAMATICAS and not g.startswith("nova:"):
        erros.append("gramatica '%s' fora da lista (ou use nova:<nome> e descreva as proibições no roteiro)" % g)
    s = seq(p.get("forma", ""))
    fora = [x for x in s if x not in DISPOSITIVOS]
    if fora:
        erros.append("dispositivo desconhecido na forma: %s" % ", ".join(fora))
    if s:
        if len(set(s)) < 4:
            erros.append("forma com %d família(s) de dispositivo; mínimo 4 (página com uma ideia só)" % len(set(s)))
        for x, y in zip(s, s[1:]):
            if x == y:
                erros.append("'%s' duas vezes seguidas na forma" % x)
        if s.count("scrub") > 2:
            erros.append("%d scrubs; máximo 2 (o vídeo é o mais pesado e o terceiro já não surpreende)" % s.count("scrub"))
    return erros


def raiz_estudio() -> Path:
    return Path(os.environ.get("ESTUDIO_DIR") or Path.home() / ".config" / "estudio").expanduser()


def anteriores(a) -> list:
    if a.registro:
        arqs = [Path(a.registro)]
    else:
        r = raiz_estudio()
        ativo = (r / "ativo.txt").read_text(encoding="utf-8").strip() if (r / "ativo.txt").exists() else ""
        padrao = "clientes/%s/pecas/impressoes-sites.json" % (ativo if a.so_cliente and ativo else "*")
        arqs = sorted(r.glob(padrao))
    sites = []
    for f in arqs:
        if f.exists():
            for s in json.loads(f.read_text(encoding="utf-8")).get("sites", []):
                s.setdefault("_de", f.parent.parent.name if f.parent.name == "pecas" else f.name)
                sites.append(s)
    return sites


def checar(a, plano: dict) -> bool:
    ok = True
    for e in regras(plano):
        print("  ✗ " + e)
        ok = False
    feitos = [s for s in anteriores(a) if norm(s.get("site", "")) != norm(plano.get("site", ""))]
    if not feitos:
        print("Registro vazio: o primeiro site não tem com quem comparar.")
    for s in feitos:
        iguais = [d for d in DIMENSOES if mesma(d, plano, s)]
        difere = len(DIMENSOES) - len(iguais)
        marca = "ok" if difere >= 4 else "REPETE"
        print("  %s %s (%s): difere em %d de 6%s" % ("✓" if difere >= 4 else "✗", s.get("site", "?"), s.get("_de", ""), difere,
                                                  "; igual em: " + ", ".join(iguais) if iguais else ""))
        if marca == "REPETE":
            ok = False
    print("Aprovado: pode construir." if ok else "Reprovado: mude o PLANO (gramática, nav, hero, forma ou fecho), nunca o registro.")
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("acao", choices=["modelo", "checar", "registrar"])
    ap.add_argument("plano", nargs="?", help="docs/impressao.json")
    ap.add_argument("--registro", help="arquivo de registro (em vez do estúdio)")
    ap.add_argument("--so-cliente", action="store_true", help="compara só com os sites do cliente ativo")
    ap.add_argument("--saida", default="impressoes-sites.json")
    a = ap.parse_args(argv)
    if a.acao == "modelo":
        print(json.dumps(MODELO, ensure_ascii=False, indent=2))
        return 0
    if not a.plano or not Path(a.plano).exists():
        print("Falta o plano (docs/impressao.json). Gere com: impressao.py modelo > docs/impressao.json", file=sys.stderr)
        return 2
    plano = json.loads(Path(a.plano).read_text(encoding="utf-8"))
    ok = checar(a, plano)
    if a.acao == "registrar":
        if not ok:
            print("Nada gravado.")
            return 1
        r = raiz_estudio()
        ativo = (r / "ativo.txt").read_text(encoding="utf-8").strip() if (r / "ativo.txt").exists() else ""
        proprio = Path(a.registro) if a.registro else r / "clientes" / ativo / "pecas" / "impressoes-sites.json"
        sites = json.loads(proprio.read_text(encoding="utf-8")).get("sites", []) if proprio.exists() else []
        sites = [s for s in sites if norm(s.get("site", "")) != norm(plano.get("site", ""))]
        sites.append({k: v for k, v in plano.items() if not k.startswith("_")})
        Path(a.saida).write_text(json.dumps({"sites": sites}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Gravei %s (%d site(s)). Guarde no estúdio do cliente:" % (a.saida, len(sites)))
        print('  python3 <skills>/estudio/scripts/estudio.py cliente peca %s %s "registro de impressão digital dos sites imersivos"'
              % (ativo or "<slug>", a.saida))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
