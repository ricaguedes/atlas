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
Códigos de saída: 0 ok; 1 erro.
"""
import argparse
import os
import subprocess
import sys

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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("alvos", nargs="+", help="pasta do projeto ou arquivos de mídia")
    ap.add_argument("--projeto", help="pasta do projeto (padrão: a que contém o arquivo)")
    ap.add_argument("--glossario", help="arquivo .txt, um termo por linha")
    ap.add_argument("--modelo", default="large-v3-turbo")
    ap.add_argument("--forcar", action="store_true", help="ignora o cache")
    ap.add_argument("--simular", action="store_true", help="só mostra o que faria")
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
