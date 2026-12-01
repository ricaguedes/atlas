#!/usr/bin/env python3
"""Transcreve vídeos/áudios do projeto com a transcrição única do pacote e guarda o cache.

Chama `node <skills>/video-audio/scripts/whisper.mjs transcrever <arquivo> --saida <json> --modelo <m>
[--glossario <txt>]` (saída Caption[] do @remotion/captions; instalação do whisper.cpp só em ~/.cache/estudio/whisper).
Cache: _organizacao/transcricoes/<nome>.json. Refaz só se a mídia ou o glossário ficaram mais novos que o JSON.

Uso:
  transcrever.py <projeto>                  todos os vídeos de brutos/video que têm faixa de áudio
  transcrever.py <arquivo>... [--projeto P] arquivos específicos (fora de brutos/video, com --projeto)
Opções: --glossario <txt> (um termo por linha; padrão _organizacao/glossario.txt se existir), --modelo
(padrão large-v3-turbo; small = rascunho), --forcar, --simular.

Fala engolida: `transcrever.py <arquivo> --trecho 12.3-15.8` (segundos da fonte) corta só esse trecho com ffmpeg e o
transcreve pelo mesmo comando, SEM glossário (o contexto inicial é o que faz o modelo pular takes ou inventar frase).
O resultado cru fica em _organizacao/transcricoes/<nome>.trecho-<ini_ms>-<fim_ms>.json; as palavras, com os tempos
deslocados, substituem as da transcrição da fonte nessa faixa (cópia .bak antes). Depois, rode propor_cortes.py de novo.
Códigos de saída: 0 ok; 1 erro.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WHISPER = os.path.join(SKILLS, "video-audio", "scripts", "whisper.mjs")
EXT_VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".3gp")


def tem_audio(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", arq], capture_output=True, text=True)
    return bool(r.stdout.strip())


def raiz_do_projeto(arq):
    pasta = os.path.dirname(os.path.abspath(arq))
    while pasta != os.path.dirname(pasta):
        if os.path.isdir(os.path.join(pasta, "_organizacao")) or os.path.isdir(os.path.join(pasta, "brutos")):
            return pasta
        pasta = os.path.dirname(pasta)
    return None


def atualizado(saida, *entradas):
    if not os.path.isfile(saida):
        return False
    return all(not e or not os.path.exists(e) or os.path.getmtime(e) <= os.path.getmtime(saida) for e in entradas)


def faixa_ms(txt):
    try:
        a, b = txt.split("-", 1)
        ini, fim = int(round(float(a) * 1000)), int(round(float(b) * 1000))
    except ValueError:
        sys.exit("ERRO: --trecho inválido '%s' (use INI-FIM em segundos, ex.: 12.3-15.8)." % txt)
    if not 0 <= ini < fim:
        sys.exit("ERRO: --trecho precisa de INI < FIM (recebi %s)." % txt)
    return ini, fim


def mesclar_trecho(fonte, novas, ini_ms, fim_ms):
    """Caption[] da fonte com as palavras de `novas` (tempos relativos ao trecho) no lugar das que caem em [ini_ms, fim_ms]."""
    desl = []
    for c in novas:
        d = dict(c, startMs=c["startMs"] + ini_ms, endMs=c["endMs"] + ini_ms)
        if d.get("timestampMs") is not None:
            d["timestampMs"] += ini_ms
        if d["text"].strip():
            desl.append(d)
    fora = [c for c in fonte if not ini_ms <= (c["startMs"] + c["endMs"]) // 2 <= fim_ms]
    return sorted(fora + desl, key=lambda c: c["startMs"])


def retranscrever_trecho(raiz, arq, trecho, modelo, simular):
    nome = os.path.splitext(os.path.basename(arq))[0]
    fonte = os.path.join(raiz, "_organizacao", "transcricoes", nome + ".json")
    ini, fim = faixa_ms(trecho)
    saida = os.path.join(os.path.dirname(fonte), "%s.trecho-%d-%d.json" % (nome, ini, fim))
    wav = os.path.join(tempfile.gettempdir(), "trecho-%s-%d-%d.wav" % (nome, ini, fim))
    corte = ["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % (ini / 1000.0), "-t", "%.3f" % ((fim - ini) / 1000.0), "-i", arq,
             "-vn", "-ac", "1", "-ar", "16000", wav]
    cmd = ["node", WHISPER, "transcrever", wav, "--saida", saida, "--modelo", modelo, "--forcar"]  # sem --glossario, de propósito
    for c in (corte, cmd):
        print("$ " + " ".join(c), flush=True)
    if simular:
        return
    if not os.path.isfile(fonte):
        sys.exit("ERRO: transcreva a fonte inteira antes (falta %s)." % fonte)
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    try:
        if subprocess.run(corte).returncode != 0:
            sys.exit("ERRO: ffmpeg não extraiu o trecho de " + arq)
        if subprocess.run(cmd, shell=(os.name == "nt")).returncode != 0:
            sys.exit("ERRO: whisper.mjs falhou no trecho de " + arq)
    finally:
        if os.path.exists(wav):
            os.remove(wav)
    with open(fonte, encoding="utf-8") as f, open(saida, encoding="utf-8") as g:
        antes, novas = json.load(f), json.load(g)
    depois = mesclar_trecho(antes, novas, ini, fim)
    shutil.copyfile(fonte, fonte + ".bak")
    with open(fonte, "w", encoding="utf-8") as f:
        json.dump(depois, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("trecho %.1f-%.1f s: %d palavra(s) antes, %d depois -> %s (cópia .bak ao lado)"
          % (ini / 1000.0, fim / 1000.0, sum(1 for c in antes if ini <= (c["startMs"] + c["endMs"]) // 2 <= fim),
             sum(1 for c in novas if c["text"].strip()), os.path.relpath(fonte, raiz)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("alvos", nargs="+", help="pasta do projeto ou arquivos de mídia")
    ap.add_argument("--projeto", help="pasta do projeto (padrão: a que contém o arquivo)")
    ap.add_argument("--glossario", help="arquivo .txt, um termo por linha")
    ap.add_argument("--modelo", default="large-v3-turbo")
    ap.add_argument("--forcar", action="store_true", help="ignora o cache")
    ap.add_argument("--simular", action="store_true", help="só mostra o que faria")
    ap.add_argument("--trecho", metavar="INI-FIM", help="retranscreve só este trecho (segundos da fonte), sem glossário, e mescla")
    a = ap.parse_args()
    if not os.path.isfile(WHISPER) and not a.simular:
        sys.exit("ERRO: %s não existe (a skill video-audio traz a transcrição única)." % WHISPER)
    arquivos = []
    for alvo in a.alvos:
        if os.path.isdir(alvo):
            pasta = os.path.join(alvo, "brutos", "video")
            if not os.path.isdir(pasta):
                sys.exit("ERRO: não achei " + pasta)
            for n in sorted(os.listdir(pasta)):
                if n.lower().endswith(EXT_VIDEO) and not n.startswith("."):
                    arquivos.append((os.path.abspath(alvo), os.path.join(pasta, n)))
        elif os.path.isfile(alvo):
            raiz = os.path.abspath(a.projeto) if a.projeto else raiz_do_projeto(alvo)
            if not raiz:
                sys.exit("ERRO: não achei a pasta do projeto de %s (use --projeto)." % alvo)
            arquivos.append((raiz, os.path.abspath(alvo)))
        else:
            sys.exit("ERRO: não existe: " + alvo)
    if a.trecho:
        if len(arquivos) != 1 or a.glossario:
            sys.exit("ERRO: --trecho vale para um arquivo só e não usa glossário.")
        retranscrever_trecho(arquivos[0][0], arquivos[0][1], a.trecho, a.modelo, a.simular)
        return
    feitos = 0
    for raiz, arq in arquivos:
        nome = os.path.splitext(os.path.basename(arq))[0]
        saida = os.path.join(raiz, "_organizacao", "transcricoes", nome + ".json")
        glos = a.glossario or os.path.join(raiz, "_organizacao", "glossario.txt")
        glos = glos if os.path.isfile(glos) else None
        if not a.simular and not tem_audio(arq):
            print("pulei (sem faixa de áudio): " + nome)
            continue
        if not a.forcar and atualizado(saida, arq, glos):
            print("cache: " + os.path.relpath(saida, raiz))
            continue
        cmd = ["node", WHISPER, "transcrever", arq, "--saida", saida, "--modelo", a.modelo]
        if glos:
            cmd += ["--glossario", glos]
        print("$ " + " ".join(cmd), flush=True)
        if a.simular:
            continue
        os.makedirs(os.path.dirname(saida), exist_ok=True)
        if subprocess.run(cmd, shell=(os.name == "nt")).returncode != 0:
            sys.exit("ERRO: whisper.mjs falhou em " + arq)
        feitos += 1
    print("%d transcrição(ões) nova(s)." % feitos)


if __name__ == "__main__":
    main()
