#!/usr/bin/env python3
"""Checa um roteiro de vídeo curto (só biblioteca padrão, Python 3.9+).

Lê a fala de um .md/.txt: a coluna "fala" da 1ª tabela markdown que tiver
essa coluna; sem tabela, cada linha não vazia que não começa com "#".
Marque re-ganchos com [RG] e o CTA com [CTA] no começo da fala do beat.

Reprova (código 1): 1ª frase com mais de 8 palavras ou abertura de fórmula;
tempo estimado (150 palavras/min) acima de --duracao + 10%; zero ou mais de
um [CTA]; CTA antes de 70% do vídeo; intervalo entre novidades (início,
cada [RG], CTA) acima de --max-intervalo; frase da lista proibida da skill
copy (<skills>/copy/assets/proibidas.txt), se existir.
Avisa: 1ª frase sem número nem nome próprio; texto na tela com mais de 7 palavras.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

PALAVRAS_POR_S = 2.5  # 150 palavras/min, igual à video-roteiro
ABERTURAS = ["oi gente", "ola gente", "oi pessoal", "fala galera", "e ai gente",
             "neste video", "nesse video", "hoje vamos", "hoje eu vou",
             "voce sabia que", "imagine", "quer vender mais"]
PALAVRA = re.compile(r"[0-9A-Za-zÀ-ÿ]+(?:[.,'’-][0-9A-Za-zÀ-ÿ]+)*")
NUMEROS = {"um", "uma", "dois", "duas", "tres", "quatro", "cinco", "seis", "sete",
           "oito", "nove", "dez", "doze", "quinze", "vinte", "trinta", "cem", "mil"}


def sem_acento(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def palavras(t):
    return PALAVRA.findall(re.sub(r"\[(RG|CTA)\]", " ", t))


def celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def ler_beats(texto):
    """Devolve lista de (fala, texto_na_tela ou None)."""
    linhas = texto.splitlines()
    for i, ln in enumerate(linhas):
        if ln.strip().startswith("|"):
            cab = [sem_acento(c) for c in celulas(ln)]
            if "fala" in cab:
                col = cab.index("fala")
                col_t = next((j for j, c in enumerate(cab) if c.startswith("texto")), None)
                beats = []
                for ln2 in linhas[i + 1:]:
                    if not ln2.strip().startswith("|"):
                        break
                    cs = celulas(ln2)
                    if all(set(c) <= set("-: ") for c in cs) or len(cs) <= col:
                        continue
                    tela = cs[col_t] if col_t is not None and col_t < len(cs) else None
                    beats.append((cs[col], tela))
                return beats
    return [(ln.strip(), None) for ln in linhas
            if ln.strip() and not ln.strip().startswith(("#", "<!--", ">", "```"))]


def ler_proibidas(caminho):
    """Lista de (regex, termo, troca) do formato 'termo | troca' da skill copy."""
    if not caminho or not Path(caminho).is_file():
        return []
    regras = []
    for ln in Path(caminho).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        termo, _, troca = ln.partition("|")
        termo = sem_acento(termo.strip())
        fim = r"\w*" if termo.endswith("*") else ""
        padrao = r"\b" + re.escape(termo.rstrip("*")) + fim + r"\b"
        regras.append((re.compile(padrao), termo, troca.strip()))
    return regras


def checar(texto, duracao=None, max_intervalo=7.0, proibidas=()):
    """Devolve (erros, avisos, resumo)."""
    erros, avisos = [], []
    beats = [(f, t) for f, t in ler_beats(texto) if f]
    if not beats:
        return ["nenhuma fala encontrada"], [], {}
    # 1ª frase
    primeira = re.split(r"[.!?…]", re.sub(r"\[(RG|CTA)\]", "", beats[0][0]))[0]
    p1 = palavras(primeira)
    if len(p1) > 8:
        erros.append(f"1ª frase com {len(p1)} palavras (máx. 8): \"{primeira.strip()}\"")
    if any(sem_acento(primeira).strip().startswith(a) for a in ABERTURAS):
        erros.append(f"abertura de fórmula: \"{primeira.strip()}\"")
    if not any(any(ch.isdigit() for ch in w) or sem_acento(w) in NUMEROS for w in p1) \
            and not any(w[:1].isupper() for w in p1[1:]):
        avisos.append("1ª frase sem número nem nome próprio: confira se é específica")
    # tempo e marcas
    t, novidades, ctas = 0.0, [0.0], []
    for fala, tela in beats:
        if "[RG]" in fala:
            novidades.append(t)
        if "[CTA]" in fala:
            ctas.append(t)
        if tela and len(palavras(tela)) > 7:
            avisos.append(f"texto na tela com {len(palavras(tela))} palavras (máx. 7): \"{tela}\"")
        t += len(palavras(fala)) / PALAVRAS_POR_S
    total = t
    if duracao and total > duracao * 1.1:
        erros.append(f"fala estimada em {total:.0f} s passa de {duracao} s: corte um beat")
    if len(ctas) != 1:
        erros.append(f"{len(ctas)} [CTA] marcados (precisa de exatamente 1)")
    elif ctas[0] < 0.7 * total:
        erros.append(f"CTA em {ctas[0]:.0f} s, antes de 70% do vídeo ({0.7 * total:.0f} s)")
    pontos = sorted(novidades + ctas[:1]) + ([] if ctas else [total])
    for a, b in zip(pontos, pontos[1:]):
        if b - a > max_intervalo:
            erros.append(f"{b - a:.1f} s sem novidade ({a:.0f}–{b:.0f} s): marque/insira um [RG]")
    # proibidas
    corpo = sem_acento(" ".join(f for f, _ in beats) + " " + " ".join(x or "" for _, x in beats))
    for rx, termo, troca in proibidas:
        m = rx.search(corpo)
        if m:
            erros.append(f"proibida \"{m.group(0)}\" ({termo}): {troca}")
    resumo = {"palavras": sum(len(palavras(f)) for f, _ in beats), "tempo_s": round(total, 1),
              "re_ganchos": len(novidades) - 1, "ctas": len(ctas)}
    return erros, avisos, resumo


def main(argv=None):
    pasta_skills = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roteiro", help="arquivo .md ou .txt")
    ap.add_argument("--duracao", type=float, help="duração alvo em segundos")
    ap.add_argument("--max-intervalo", type=float, default=7.0, help="segundos máx. sem novidade (padrão 7)")
    ap.add_argument("--proibidas", default=str(pasta_skills / "copy" / "assets" / "proibidas.txt"),
                    help="lista 'termo | troca' (padrão: a da skill copy)")
    a = ap.parse_args(argv)
    regras = ler_proibidas(a.proibidas)
    erros, avisos, resumo = checar(Path(a.roteiro).read_text(encoding="utf-8"),
                                   a.duracao, a.max_intervalo, regras)
    print(f"{resumo.get('palavras', 0)} palavras · ~{resumo.get('tempo_s', 0)} s a 150 palavras/min · "
          f"{resumo.get('re_ganchos', 0)} [RG] · lista proibida: {len(regras)} termos")
    for e in erros:
        print("ERRO  ", e)
    for w in avisos:
        print("AVISO ", w)
    print("REPROVADO" if erros else "APROVADO")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
