#!/usr/bin/env python3
"""Confere o legenda.md de uma peça (modelo em assets/legenda.modelo.md).

Uso: checar_legenda.py <pasta da peça ou legenda.md>
Reprova (exit 1): sem seção "## Instagram"; gancho (1ª linha) acima de 125 caracteres (o resto some atrás do "mais");
  legenda acima de 2200 caracteres; hashtags fora de 3 a 5; hashtag fora da última linha; alt text faltando
  (um por card, lido de carrossel.json na mesma pasta); texto vazio.
Avisa (exit 0): alt acima de 125 caracteres; mais de 3 emojis; crédito obrigatório em creditos.md ausente da legenda.
Só biblioteca padrão (Python 3.9+; no Windows use `python`).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def secao(txt: str, nome: str) -> str | None:
    m = re.search(r"^##\s+%s\s*$(.*?)(?=^##\s|\Z)" % re.escape(nome), txt, re.S | re.M | re.I)
    return m.group(1).strip() if m else None


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 2
    p = Path(sys.argv[1])
    arq = p / "legenda.md" if p.is_dir() else p
    if not arq.is_file():
        print("ERRO: %s não existe" % arq)
        return 2
    txt = arq.read_text(encoding="utf-8")
    erros, avisos = [], []
    leg = secao(txt, "Instagram")
    if not leg:
        erros.append('falta a seção "## Instagram" com o texto da legenda')
    else:
        linhas = [l for l in leg.splitlines() if l.strip()]
        if len(linhas) < 2:
            erros.append("legenda curta demais: gancho + corpo + CTA + hashtags")
        else:
            if len(linhas[0]) > 125:
                erros.append("gancho de %d caracteres (máx. 125; o resto some atrás do \"mais\")" % len(linhas[0]))
            tags = re.findall(r"(?<!\w)#\w+", leg)
            if not 3 <= len(tags) <= 5:
                erros.append("%d hashtags (use de 3 a 5)" % len(tags))
            if tags and any("#" in l for l in linhas[:-1]):
                erros.append("hashtags devem ficar só na última linha")
        if len(leg) > 2200:
            erros.append("legenda com %d caracteres (máx. 2200)" % len(leg))
        if len(re.findall(r"[\U0001F000-\U0001FAFF☀-➿]", leg)) > 3:
            avisos.append("mais de 3 emojis: confira se não é enfeite")
    alt = secao(txt, "Alt text")
    car = arq.parent / "carrossel.json"
    if car.is_file():
        n = len(json.loads(car.read_text(encoding="utf-8")).get("cards", []))
        itens = re.findall(r"^\s*\d+[.)]\s*(\S.*)$", alt or "", re.M)
        if len(itens) != n:
            erros.append("alt text: %d itens para %d cards (numere 1. 2. 3. ...)" % (len(itens), n))
        avisos += ["alt do card %d com %d caracteres (ideal até 125)" % (i, len(t)) for i, t in enumerate(itens, 1) if len(t) > 125]
    cred = arq.parent / "creditos.md"
    if cred.is_file():
        for l in cred.read_text(encoding="utf-8").splitlines():
            m = re.search(r"por (.+?) —", l)
            if m and m.group(1) not in txt:
                avisos.append("crédito de %s está em creditos.md mas não na legenda" % m.group(1))
    for e in erros:
        print("FALHA " + e)
    for a in avisos:
        print("AVISO " + a)
    print("REPROVADO" if erros else "Legenda ok (%d caracteres)." % len(leg or ""))
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
