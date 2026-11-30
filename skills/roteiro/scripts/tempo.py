#!/usr/bin/env python3
"""Estima a duração de um roteiro falado (pt-BR) e aponta problemas de ouvido.

Entrada: roteiro em 2 colunas (tabela markdown com coluna ÁUDIO; coluna
"bloco" opcional agrupa as linhas) ou texto corrido (blocos = títulos "#"
ou parágrafos). Conta só o que é falado: tira rótulos (LOC:, ANA:), trilha,
SFX, rubricas (entre parênteses), pronúncias [entre colchetes] e pausas / //.

Duração = palavras ÷ velocidade + 0,5 s por pausa longa (//). Trecho sem
fala (só imagem e trilha) não entra: some à mão.

Erros (saída 1): número em algarismo ou símbolo no áudio, colchete não
preenchido ([NOME]), total fora de ±15% do --alvo.
Avisos: frase longa, eco "ão…ão", dois advérbios em -mente na mesma frase.

Só biblioteca padrão (Python 3.8+). Mac: já vem com o Xcode CLT ou
`brew install python`. Windows: `winget install Python.Python.3.12`.

Exemplos:
  python3 tempo.py roteiro_v01.md --alvo 60
  python3 tempo.py roteiro_v01.md --vel 130          # a própria pessoa fala
  python3 tempo.py roteiro_v01.md --tts roteiro_v01-tts.txt [--ssml]
"""
import argparse
import json
import re
import sys

NAO_FALADO = r"(?:TRILHA|SFX|SOM|MÚSICA|MUSICA|BG|SOBE SOM|AMBIENTE)"
ROTULO = re.compile(r"(?<![\wÀ-ú])[A-ZÀ-Ú][A-ZÀ-Ú0-9 ]{1,24}:")
PAUSA_LONGA_S = 0.5
SEM_ECO = {"não", "são", "então", "estão", "vão", "dão", "hão"}


def celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def ler_blocos(texto):
    """Devolve lista de (nome_bloco, nº_linha, texto_de_áudio_bruto)."""
    linhas = texto.splitlines()
    for i, l in enumerate(linhas):
        if l.lstrip().startswith("|") and re.search(r"ÁUDIO|AUDIO", l, re.I):
            cab = [c.upper() for c in celulas(l)]
            ia = next(k for k, c in enumerate(cab) if "UDIO" in c)
            ib = next((k for k, c in enumerate(cab) if c == "BLOCO"), None)
            out = []
            for j in range(i + 1, len(linhas)):
                l2 = linhas[j]
                if not l2.lstrip().startswith("|"):
                    if out:
                        break
                    continue
                c = celulas(l2)
                if set("".join(c)) <= set("-: "):
                    continue
                nome = c[ib] if ib is not None and ib < len(c) else f"linha {j + 1}"
                out.append((nome or "?", j + 1, c[ia] if ia < len(c) else ""))
            return out
    out, nome, par = [], None, 1
    for j, l in enumerate(linhas):
        s = l.strip()
        if s.startswith("#"):
            nome = s.lstrip("# ") or nome
        elif not s:
            if nome is None and out and out[-1][0] == f"§{par}":
                par += 1
        elif not set(s) <= set("-=*_"):
            out.append((nome or f"§{par}", j + 1, s))
    return out


def falado(bruto):
    """Texto que a voz diz, ainda com as marcas / e // (para o TTS)."""
    t = re.sub(r"<br\s*/?>", " ", bruto)
    t = re.sub(NAO_FALADO + r":[^|]*?(?=(?<![\wÀ-ú])[A-ZÀ-Ú][A-ZÀ-Ú ]{1,24}:|$)", " ", t)
    t = ROTULO.sub(" ", t)
    t = re.sub(r"\([^)]*\)", " ", t)
    t = re.sub(r"\[(?![A-ZÀ-Ú _]+\])[^\]]*\]", " ", t)
    t = t.replace("**", "").replace("__", "")
    return re.sub(r"\s+", " ", t).strip()


def palavras(t):
    return re.findall(r"[0-9A-Za-zÀ-ÿ]+(?:[-'][A-Za-zÀ-ÿ]+)*", t.replace("/", " "))


def frases(t):
    return [f for f in re.split(r"(?<=[.!?…])\s+|\s*//\s*", t) if palavras(f)]


def checar_frase(f, linha, avisos, erros, max_palavras):
    p = palavras(f)
    curto = " ".join(p[:8]) + ("…" if len(p) > 8 else "")
    if re.search(r"\d|R\$|%|&|@", f):
        erros.append(f"linha {linha}: número ou símbolo em algarismo no áudio (escreva por extenso): \"{curto}\"")
    if re.search(r"\[[A-ZÀ-Ú _]+\]", f):
        erros.append(f"linha {linha}: colchete não preenchido: \"{curto}\"")
    if len(p) > max_palavras:
        avisos.append(f"linha {linha}: frase com {len(p)} palavras (máx. {max_palavras}), quebre: \"{curto}\"")
    baixas = [w.lower() for w in p]
    aos = [w for w in baixas if re.search(r"(ão|ões)$", w) and w not in SEM_ECO]
    if len(aos) >= 3:
        avisos.append(f"linha {linha}: eco ão/ões ({', '.join(aos)})")
    mentes = [w for w in baixas if w.endswith("mente") and len(w) > 7]
    if len(mentes) >= 2:
        avisos.append(f"linha {linha}: dois advérbios em -mente ({', '.join(mentes)})")


def pronuncia(t):
    """'delivery [di-LÍ-ve-ri]' -> 'dilíveri' (só no texto para TTS)."""
    return re.sub(r"[\wÀ-ú]+\s*\[([^\]\s]*-[^\]\s]*)\]",
                  lambda m: m.group(1).replace("-", "").lower(), t)


def para_tts(itens, ssml):
    linhas = []
    for _, _, bruto in itens:
        t = falado(pronuncia(bruto))
        for parte in re.split(r"\s*//\s*", t):
            if ssml:
                parte = re.sub(r"\s*/\s*", ' <break time="300ms"/> ', parte)
            else:
                parte = re.sub(r"([,.;:!?…])\s*/\s*", r"\1 ", parte)
                parte = re.sub(r"\s*/\s*", ", ", parte)
            for f in re.split(r"(?<=[.!?…])\s+", parte.strip()):
                if palavras(f):
                    linhas.append(f.strip())
            linhas.append('<break time="600ms"/>' if ssml else "")
    texto = "\n".join(linhas)
    texto = re.sub(r"\n{3,}", "\n\n", texto).strip() + "\n"
    return f"<speak>\n{texto}</speak>\n" if ssml else texto


def analisar(texto, vel, alvo, max_palavras):
    itens = ler_blocos(texto)
    blocos, pausas, avisos, erros = {}, {}, [], []
    for nome, linha, bruto in itens:
        t = falado(bruto)
        blocos[nome] = blocos.get(nome, 0) + len(palavras(t))
        pausas[nome] = pausas.get(nome, 0) + PAUSA_LONGA_S * t.count("//")
        for f in frases(t):
            checar_frase(f, linha, avisos, erros, max_palavras)
    total = sum(blocos.values())
    seg = total * 60.0 / vel + sum(pausas.values())
    if alvo and abs(seg - alvo) > 0.15 * alvo:
        erros.append(f"total {seg:.0f} s fora de ±15% do alvo {alvo:.0f} s: "
                     + ("corte texto" if seg > alvo else "falta texto"))
    lista = [{"bloco": n, "palavras": p, "segundos": round(p * 60.0 / vel + pausas[n], 1),
              "pct": round(100.0 * p / total) if total else 0} for n, p in blocos.items()]
    return {"velocidade": vel, "palavras": total, "segundos": round(seg, 1),
            "alvo": alvo, "blocos": lista, "avisos": avisos, "erros": erros}, itens


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("\n\n", 1)[1])
    ap.add_argument("arquivo", help="roteiro .md (2 colunas) ou .txt; '-' lê da entrada padrão")
    ap.add_argument("--vel", type=int, default=150,
                    help="palavras por minuto: 150 locutor/TTS (padrão), 130 a própria pessoa, 120 público idoso")
    ap.add_argument("--alvo", type=float, help="duração-alvo em segundos (erro fora de ±15%%)")
    ap.add_argument("--max-palavras", type=int, default=20, help="aviso acima disto por frase (padrão 20)")
    ap.add_argument("--tts", metavar="SAIDA", help="gera o texto para TTS/teleprompter a partir do áudio")
    ap.add_argument("--ssml", action="store_true", help="com --tts: pausas como <break> em <speak>")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    a = ap.parse_args(argv)
    texto = sys.stdin.read() if a.arquivo == "-" else open(a.arquivo, encoding="utf-8").read()
    r, itens = analisar(texto, a.vel, a.alvo, a.max_palavras)
    if a.tts:
        with open(a.tts, "w", encoding="utf-8") as fh:
            fh.write(para_tts(itens, a.ssml))
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(f"{'bloco':<28}{'palavras':>9}{'seg':>8}{'%':>5}")
        for b in r["blocos"]:
            print(f"{b['bloco'][:27]:<28}{b['palavras']:>9}{b['segundos']:>8.1f}{b['pct']:>5}")
        alvo = f" (alvo {a.alvo:.0f} s)" if a.alvo else ""
        print(f"{'TOTAL':<28}{r['palavras']:>9}{r['segundos']:>8.1f}   a {a.vel} palavras/min{alvo}")
        for x in r["erros"]:
            print("ERRO  " + x)
        for x in r["avisos"]:
            print("aviso " + x)
        if a.tts:
            print(f"texto para TTS gravado em {a.tts}")
    return 1 if r["erros"] else 0


if __name__ == "__main__":
    sys.exit(main())
