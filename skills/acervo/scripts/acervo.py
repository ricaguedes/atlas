#!/usr/bin/env python3
"""acervo.py: busca, escolhe, baixa e registra licença de mídia de banco (imagem, vídeo, música, sfx, ícones, fontes, 3D,
texturas, HDRI, LUTs, Lottie). Python 3.9+, só biblioteca padrão; ffmpeg para conversões e folha de contato.

  acervo.py fontes
  acervo.py buscar imagem "coffee shop" --orientacao vertical --n 12
  acervo.py folha  imagem "coffee shop" --orientacao vertical --saida folha.png
  acervo.py baixar imagem openverse:<id> --projeto ~/videos/reel1
  acervo.py baixar sfx freesound:12345 --projeto P --como whoosh      (vai para audio/sfx/whoosh.wav)
  acervo.py registrar arquivo.cube --projeto P --licenca "CC BY 4.0" --url https://... --autor X
  acervo.py creditos --projeto P

Chaves (opcionais, grátis) por variável de ambiente: PEXELS_API_KEY PIXABAY_API_KEY UNSPLASH_ACCESS_KEY FREESOUND_API_KEY
SKETCHFAB_API_TOKEN (só para baixar 3D). Sem chave, as fontes abertas continuam funcionando. --simular mostra a requisição sem enviar.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _licenca as L  # noqa: E402
from _baixar import baixar, SFX_CANONICOS  # noqa: E402
from _fontes import TIPOS, Filtros, buscar_todas, carregar  # noqa: E402
from _util import ESTADO, ErroAcervo, Simulado, aviso  # noqa: E402

NAO_SERVEM = ("pixabay música/sfx (sem endpoint de áudio na API)", "youtube audio library (sem API pública)",
              "free music archive (API encerrada)", "jamendo (maioria CC NC)", "kenney/quaternius (sem API; baixe o zip e use `registrar`)",
              "mixkit/freepik/envato (sem API aberta ou termos restritivos)", "luts (sem API: baixe o pacote e use `registrar`)")


def filtros(a) -> Filtros:
    return Filtros(n=a.n, orientacao=a.orientacao or "", min_duracao=a.min_duracao or 0, max_duracao=a.max_duracao or 0,
                   licenca=a.licenca, resolucao=getattr(a, "resolucao", "") or "", qualidade=getattr(a, "qualidade", "hd"),
                   largura=getattr(a, "largura", 2560), pesos=getattr(a, "pesos", "") or "", italico=getattr(a, "italico", False),
                   prefixos=getattr(a, "prefixos", "") or "", cor=getattr(a, "cor", "") or "")


def cmd_fontes(a):
    reg = carregar()
    linhas = []
    for n, f in sorted(reg.items()):
        env = f.chave or getattr(f, "chave_baixar", None)
        if f.chave:
            st = "OK" if os.environ.get(f.chave) else "SEM CHAVE -> " + f.chave_url + " (" + f.chave + ")"
        elif env:
            st = "busca livre; baixar: " + ("OK" if os.environ.get(env) else "sem %s -> %s" % (env, f.chave_url))
        else:
            st = "livre (sem chave)"
        linhas.append({"fonte": n, "tipos": list(f.tipos), "chave": st, "limites": f.limites})
    if a.json:
        print(json.dumps(linhas, ensure_ascii=False, indent=1))
        return 0
    for x in linhas:
        print("%-12s %-34s %s\n%-12s limites: %s" % (x["fonte"], ",".join(x["tipos"]), x["chave"], "", x["limites"]))
    print("\nNão servem: " + "; ".join(NAO_SERVEM))
    print("Detalhes e licenças: references/fontes.md")
    return 0


def descreve(i, it):
    dim = ""
    if it["largura"] and it["altura"]:
        o = "vertical" if it["altura"] > it["largura"] * 1.05 else ("horizontal" if it["largura"] > it["altura"] * 1.05 else "quadrado")
        dim = "%dx%d %s" % (it["largura"], it["altura"], o)
    if it["duracao"]:
        dim += (" " if dim else "") + ("%.1fs" if it["duracao"] < 10 else "%.0fs") % it["duracao"]
    marca = " [MARCA]" if it["extra"].get("marca") else ""
    linha = '%2d. %s:%s | %s | por %s | %s%s | "%s"' % (i, it["fonte"], it["id"], dim or it["tipo"], it["autor"] or "?",
                                                          L.rotulo(it["licenca"]), marca, it["titulo"][:60])
    prev = it["previa"] if it["previa"] and len(it["previa"]) <= 110 else ("(use --json)" if it["previa"] else "-")
    return linha + "\n      página: %s | prévia: %s" % (it["url"][:110], prev)


def cmd_buscar(a):
    ESTADO["simular"] = a.simular
    res, rel = buscar_todas(a.tipo, a.termos, filtros(a), a.fonte.split(",") if a.fonte else None)
    if rel["puladas"]:
        aviso("fontes puladas por falta de chave (grátis): " + "; ".join(rel["puladas"]))
    for e in rel["erros"]:
        aviso("erro " + e)
    if a.simular:
        print("(simulação: nada foi enviado)")
        return 0
    if a.json:
        print(json.dumps([{k: v for k, v in it.items() if k != "dl"} for it in res], ensure_ascii=False, indent=1))
        return 0
    print('# %s "%s": %d resultados | fontes: %s | bloqueados por licença: %d | fora do filtro: %d' % (a.tipo, a.termos, len(res), ", ".join(rel["usadas"]) or "nenhuma", rel["bloqueados"], rel["filtrados"]))
    for i, it in enumerate(res, 1):
        print(descreve(i, it))
    if any(it["licenca"]["atribuicao"] == "obrigatoria" for it in res):
        print("\n* = crédito obrigatório (vai para o entrega.md e a descrição do post; `creditos` monta o texto).")
    return 0 if res else 2


def cmd_folha(a):
    from _folha import folha
    ESTADO["simular"] = a.simular
    res, rel = buscar_todas(a.tipo, a.termos, filtros(a), a.fonte.split(",") if a.fonte else None)
    if rel["puladas"]:
        aviso("fontes puladas por falta de chave (grátis): " + "; ".join(rel["puladas"]))
    for e in rel["erros"]:
        aviso("erro " + e)
    if a.simular:
        print("(simulação: nada foi enviado)")
        return 0
    if not res:
        print("sem resultados", file=sys.stderr)
        return 2
    leg = folha(res, Path(a.saida), a.orientacao or "", a.cols)
    print("folha: %s (%d prévias)" % (a.saida, len(leg)))
    for i, it in leg:
        print('%2d = %s:%s | por %s | %s | "%s"' % (i, it["fonte"], it["id"], it["autor"] or "?", L.rotulo(it["licenca"]), it["titulo"][:50]))
    return 0


def cmd_baixar(a):
    ESTADO["simular"] = a.simular
    try:
        r = baixar(a.tipo, a.ref, Path(a.projeto).expanduser(), filtros(a), a.como or "", a.elenco, not a.sem_converter)
    except Simulado:
        print("(simulação: nada foi enviado)")
        return 0
    print("%s: %s" % (r["estado"], r["caminho"]))
    if r.get("principal") and r["principal"] != r["caminho"]:
        print("arquivo principal: " + r["principal"])
    print("licença: " + str(r["licenca"]))
    if r.get("atribuicao") == "obrigatoria":
        print("CRÉDITO OBRIGATÓRIO: rode `creditos --projeto ...` e cole no entrega.md e na descrição do post.")
    if r.get("restricoes"):
        print("atenção: " + r["restricoes"])
    if r.get("aviso"):
        print("ATENÇÃO MARCA: " + r["aviso"])
    return 0


def cmd_registrar(a):
    proj = Path(a.projeto).expanduser()
    arq = Path(a.arquivo).expanduser()
    if not arq.exists():
        raise ErroAcervo("arquivo não existe: %s" % arq)
    lic = L.normalizar(a.licenca)
    ok, motivo = L.permitido(lic, a.modo)
    if not ok:
        raise ErroAcervo("licença bloqueada para uso comercial: %s" % motivo)
    try:
        rel = arq.resolve().relative_to(proj.resolve()).as_posix()
    except ValueError:
        pasta = proj / "acervo" / a.tipo
        pasta.mkdir(parents=True, exist_ok=True)
        destino = pasta / arq.name
        destino.write_bytes(arq.read_bytes())
        rel = destino.relative_to(proj).as_posix()
    est = L.gravar_linha(proj, rel, L.linha(rel, lic, a.url, a.autor or ""))
    idx = L.indice(proj)
    idx[rel] = {"ref": "manual:" + rel, "tipo": a.tipo, "como": "", "titulo": a.titulo or arq.stem, "autor": a.autor or "",
                "licenca": L.texto_licenca(lic), "atribuicao": lic["atribuicao"], "url": a.url, "baixado_em": L.hoje()}
    L.gravar_indice(proj, idx)
    print("registrado (%s): %s | %s" % (est, rel, L.texto_licenca(lic)))
    return 0


def cmd_creditos(a):
    linhas = L.creditos(Path(a.projeto).expanduser())
    print("\n".join("- " + x for x in linhas) if linhas else "nenhum item exige crédito")
    return 0


def main(argv=None):
    for fluxo in (sys.stdout, sys.stderr):  # título em outro alfabeto não pode derrubar console cp1252 (Windows)
        try:
            fluxo.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def comuns(p, busca=True):
        p.add_argument("--simular", action="store_true", help="mostra a requisição (chave mascarada) e não envia")
        p.add_argument("--licenca", choices=("comercial", "cc0"), default="comercial", help="padrão comercial: NC, ND, editorial e Sampling+ bloqueados")
        p.add_argument("--resolucao", help="hdri/texturas/3d: 1k 2k 4k 8k")
        p.add_argument("--qualidade", choices=("sd", "hd", "max"), default="hd", help="vídeo: lado menor até 540 / 1080 / sem limite")
        p.add_argument("--largura", type=int, default=2560, help="imagem: maior lado em px (Pexels, Unsplash, Wikimedia)")
        p.add_argument("--pesos", help="fontes: 400,700")
        p.add_argument("--italico", action="store_true")
        p.add_argument("--prefixos", help="ícones: conjuntos (lucide,tabler,ph)")
        p.add_argument("--cor", help="ícones: cor hex do traço/preenchimento")

    def filtros_busca(p):
        p.add_argument("--fonte", help="uma ou mais fontes separadas por vírgula (padrão: todas do tipo)")
        p.add_argument("--orientacao", choices=("vertical", "horizontal", "quadrado"))
        p.add_argument("--min-duracao", type=float, dest="min_duracao")
        p.add_argument("--max-duracao", type=float, dest="max_duracao")
        p.add_argument("--n", type=int, default=12)
        comuns(p)

    p = sub.add_parser("fontes", help="lista fontes e quais chaves estão configuradas")
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=cmd_fontes)
    p = sub.add_parser("buscar", help="busca com licença normalizada")
    p.add_argument("tipo", choices=TIPOS)
    p.add_argument("termos")
    p.add_argument("--json", action="store_true")
    filtros_busca(p)
    p.set_defaults(f=cmd_buscar)
    p = sub.add_parser("folha", help="folha de contato numerada das prévias (imagem, vídeo, textura, hdri, 3d, lottie)")
    p.add_argument("tipo", choices=TIPOS)
    p.add_argument("termos")
    p.add_argument("--saida", required=True)
    p.add_argument("--cols", type=int, default=0)
    filtros_busca(p)
    p.set_defaults(f=cmd_folha)
    p = sub.add_parser("baixar", help="baixa <fonte>:<id> para o projeto e registra a licença")
    p.add_argument("tipo", choices=TIPOS)
    p.add_argument("ref", help="<fonte>:<id> (ex.: pexels:2499611, iconify:lucide:heart)")
    p.add_argument("--projeto", required=True)
    p.add_argument("--como", help="nome do arquivo; sfx: %s vai para audio/sfx/; musica: trilha vai para audio/trilha.*" % " ".join(SFX_CANONICOS))
    p.add_argument("--elenco", action="store_true", help="3d: personagem em elenco/modelos/")
    p.add_argument("--sem-converter", action="store_true", help="mantém o formato original do vídeo (webm)")
    p.set_defaults(orientacao=None, min_duracao=None, max_duracao=None, n=1)
    comuns(p)
    p.set_defaults(f=cmd_baixar)
    p = sub.add_parser("registrar", help="registra licença de arquivo trazido à mão (LUTs, Kenney, etc.)")
    p.add_argument("arquivo")
    p.add_argument("--projeto", required=True)
    p.add_argument("--tipo", default="luts", choices=TIPOS)
    p.add_argument("--licenca", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--autor")
    p.add_argument("--titulo")
    p.add_argument("--modo", choices=("comercial", "cc0"), default="comercial")
    p.set_defaults(f=cmd_registrar)
    p = sub.add_parser("creditos", help="texto de crédito dos itens que exigem atribuição")
    p.add_argument("--projeto", default=".")
    p.set_defaults(f=cmd_creditos)
    a = ap.parse_args(argv)
    try:
        return a.f(a)
    except ErroAcervo as e:
        print("erro: %s" % e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
