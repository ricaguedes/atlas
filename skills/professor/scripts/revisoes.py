#!/usr/bin/env python3
"""Revisão espaçada (escada 1-3-7-14-30-60 dias) e progresso de cada tema do professor.

Histórico = datas AAAA-MM-DD. A 1ª é o dia em que o tema foi estudado; as seguintes são revisões
com resultado: `:ok` (lembrou, sobe um degrau), `:dificil` (lembrou com esforço, repete o degrau)
ou `:errou` (esqueceu, volta ao 1º degrau). Sem resultado = ok.

Só calcular (nada é gravado):
    python3 revisoes.py 2026-11-30 2026-12-01:ok 2026-12-04:errou
    python3 revisoes.py 2026-11-30 --json

Progresso por tema: o detalhe mora em $ESTUDIO_DIR (padrão ~/.config/estudio)/professor/<tema>.md,
fora do eu.md (limite de 40 linhas / 3 KB). No estúdio fica só 1 linha curta, que o script imprime:
    python3 revisoes.py --tema pix --mod "2/4 concluido" --obj "receber de clientes" --nivel iniciante
    python3 revisoes.py --tema pix 2026-12-01:dificil --nota "confundiu chave e conta"   # revisão feita
    python3 revisoes.py --tema pix --ler        # retomar: mostra o arquivo e a próxima revisão
    python3 revisoes.py --tema pix --esquecer   # apaga o arquivo do tema
Sem datas, o 1º gravar usa hoje como dia do estudo. O `hist` é compactado sozinho (recomeça no último erro).
Só biblioteca padrão (Python 3.9+). Windows: use `python` ou `py` no lugar de `python3`.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

PADRAO = [1, 3, 7, 14, 30, 60]
RE_EV = re.compile(r"^(\d{4}-\d{2}-\d{2})(?::(ok|dificil|errou))?$")
CAMPOS = ("mod", "obj", "nivel", "dificuldade")
MAX_NOTAS = 20


def ler_eventos(tokens):
    evs = []
    for t in tokens:
        m = RE_EV.match(t.strip())
        if not m:
            raise ValueError("evento inválido: %r (use AAAA-MM-DD ou AAAA-MM-DD:ok|dificil|errou)" % t)
        try:
            d = date.fromisoformat(m.group(1))
        except ValueError:
            raise ValueError("data inválida: %s" % m.group(1))
        if evs and d < evs[-1][0]:
            raise ValueError("datas fora de ordem: %s antes de %s" % (d, evs[-1][0]))
        evs.append((d, m.group(2) or "ok"))
    if not evs:
        raise ValueError("histórico vazio: passe ao menos a data em que estudou")
    return evs


def compactar(evs, topo):
    """Menor histórico com o mesmo resultado: recomeça no último erro, guarda até `topo` acertos e a última data."""
    ini = max([i for i, (_, r) in enumerate(evs) if r == "errou"] + [0])
    base, resto = evs[ini][0], evs[ini + 1:]
    oks = [e for e in resto if e[1] == "ok"][-topo:] if topo else []
    if resto and (not oks or oks[-1] != resto[-1]):
        oks.append(resto[-1])
    return " ".join([base.isoformat()] + ["%s:%s" % (d.isoformat(), r) for d, r in oks])


def calcular(evs, intervalos=None, hoje=None):
    iv = intervalos or PADRAO
    degrau = 0
    for _, res in evs[1:]:
        if res == "ok":
            degrau = min(degrau + 1, len(iv) - 1)
        elif res == "errou":
            degrau = 0
    ultima = evs[-1][0]
    dias = iv[degrau]
    prox = ultima + timedelta(days=dias)
    agenda, d = [], prox
    for k in range(degrau + 1, len(iv)):
        d = d + timedelta(days=iv[k])
        agenda.append(d.isoformat())
    r = {"degrau": degrau + 1, "de": len(iv), "intervalo_dias": dias, "ultima": ultima.isoformat(),
         "proxima": prox.isoformat(), "depois_se_acertar": agenda, "manutencao": degrau >= len(iv) - 1,
         "hist": compactar(evs, len(iv) - 1)}
    if hoje:
        falta = (prox - hoje).days
        r["situacao"] = "hoje" if falta == 0 else ("em %d dia(s)" % falta if falta > 0
                                                   else "atrasada %d dia(s)" % -falta)
    return r


def resumo(r: dict) -> str:
    s = "próxima revisão: %s (%s; degrau %d de %d, +%d dias)%s" % (
        r["proxima"], r["situacao"], r["degrau"], r["de"], r["intervalo_dias"], "; manutenção" if r["manutencao"] else "")
    if r["depois_se_acertar"]:
        s += "\nse acertar todas: " + ", ".join(r["depois_se_acertar"])
    return s


def intervalos(texto: str) -> list:
    try:
        iv = [int(x) for x in texto.split(",") if x.strip()]
    except ValueError:
        raise ValueError("--intervalos são dias separados por vírgula")
    if not iv or iv[0] <= 0 or any(x >= y for x, y in zip(iv, iv[1:])):
        raise ValueError("--intervalos: inteiros positivos, cada um maior que o anterior")
    return iv


def raiz() -> Path:
    env = os.environ.get("ESTUDIO_DIR")
    return Path(env).expanduser() if env else Path.home() / ".config" / "estudio"


def slug(txt: str) -> str:
    s = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def ler_tema(arq: Path) -> dict:
    """Arquivo do tema: linhas `- campo: valor` e, em `## Notas`, linhas `- AAAA-MM-DD texto`."""
    d = {"notas": []}
    if arq.exists():
        for l in arq.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^- (\w+): (.*)$", l)
            if m and m.group(1) in CAMPOS + ("hist",):
                d[m.group(1)] = m.group(2).strip()
            elif re.match(r"^- \d{4}-\d{2}-\d{2} ", l):
                d["notas"].append(l[2:].strip())
    return d


def gravar_tema(arq: Path, nome: str, d: dict, r: dict) -> None:
    ls = ["# Progresso: %s" % nome, ""]
    ls += ["- %s: %s" % (k, d[k]) for k in CAMPOS if d.get(k)]
    ls += ["- hist: %s" % r["hist"], "- prox: %s" % r["proxima"], "", "## Notas", ""]
    ls += ["- %s" % n for n in d["notas"][-MAX_NOTAS:]]
    arq.parent.mkdir(parents=True, exist_ok=True)
    if arq.exists():
        (arq.parent / (arq.name + ".bak")).write_bytes(arq.read_bytes())
    tmp = arq.parent / (arq.name + ".tmp")
    tmp.write_text("\n".join(ls) + "\n", encoding="utf-8")
    os.replace(tmp, arq)


def cmd_tema(a, hoje: date) -> int:
    nome = slug(a.tema)
    if not nome:
        raise ValueError("--tema inválido: use letras e números (vira o nome do arquivo)")
    arq = raiz() / "professor" / (nome + ".md")
    iv = intervalos(a.intervalos)
    if a.esquecer:
        existia = arq.exists()
        if existia:
            arq.unlink()
        print("%s: %s." % (arq, "apagado" if existia else "não existia"))
        print("No estúdio: estudio.py esquecer aprendizado.%s" % nome)
        return 0
    d = ler_tema(arq)
    if a.ler:
        if "hist" not in d:
            raise ValueError("tema '%s' sem progresso gravado (%s)" % (nome, arq))
        print(arq.read_text(encoding="utf-8").rstrip() + "\n")
        print(resumo(calcular(ler_eventos(d["hist"].split()), iv, hoje)))
        return 0
    evs = d["hist"].split() if "hist" in d else []
    evs += a.eventos or ([] if evs else [hoje.isoformat()])
    for k in CAMPOS:
        if getattr(a, k):
            d[k] = " ".join(getattr(a, k).split())
    if a.nota:
        d["notas"].append("%s %s" % (hoje.isoformat(), " ".join(a.nota.split())))
    r = calcular(ler_eventos(evs), iv, hoje)
    gravar_tema(arq, nome, d, r)
    print("gravado: %s" % arq)
    print(resumo(r))
    print("linha para o estúdio (1 só; a mesma chave substitui):")
    print('estudio.py aprender eu aprendizado.%s "ver professor/%s.md; próxima revisão %s"' % (nome, nome, r["proxima"]))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Revisão espaçada e progresso por tema (arquivo professor/<tema>.md no estúdio).",
                                 epilog="Exemplo: revisoes.py --tema pix 2026-12-01:dificil --nota 'confundiu chave e conta'")
    ap.add_argument("eventos", nargs="*", help="AAAA-MM-DD[:ok|:dificil|:errou]; sem --tema, o 1º é o dia do estudo")
    ap.add_argument("--tema", help="lê/grava o progresso deste tema em $ESTUDIO_DIR/professor/<tema>.md")
    ap.add_argument("--ler", action="store_true", help="com --tema: mostra o arquivo e a próxima revisão (retomada)")
    ap.add_argument("--esquecer", action="store_true", help="com --tema: apaga o arquivo do tema")
    ap.add_argument("--mod", help='com --tema: módulos feitos, ex. "2/4 concluido"')
    ap.add_argument("--obj", help="com --tema: objetivo do aluno")
    ap.add_argument("--nivel", help="com --tema: iniciante | intermediario | avancado")
    ap.add_argument("--dificuldade", help="com --tema: ponto em que o aluno trava")
    ap.add_argument("--nota", help="com --tema: anotação datada (guarda as últimas %d)" % MAX_NOTAS)
    ap.add_argument("--intervalos", default=",".join(map(str, PADRAO)),
                    help="dias de cada degrau, crescentes (padrão %(default)s)")
    ap.add_argument("--hoje", help="data de hoje AAAA-MM-DD (padrão: data do sistema)")
    ap.add_argument("--json", action="store_true", help="saída em JSON (só sem --tema)")
    a = ap.parse_args(argv)
    try:
        try:
            hoje = date.fromisoformat(a.hoje) if a.hoje else date.today()
        except ValueError:
            raise ValueError("--hoje é AAAA-MM-DD")
        if a.tema:
            return cmd_tema(a, hoje)
        r = calcular(ler_eventos(a.eventos), intervalos(a.intervalos), hoje)
    except ValueError as e:
        print("erro: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, ensure_ascii=False))
    else:
        print(resumo(r))
        print("hist: %s; prox %s" % (r["hist"], r["proxima"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
