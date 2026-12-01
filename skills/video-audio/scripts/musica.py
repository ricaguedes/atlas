#!/usr/bin/env python3
"""musica.py — trilha original gerada pelo Lyria (Google AI Studio, mesma GEMINI_API_KEY da video-ia).

  musica.py <projeto> --descricao "violão acústico leve, alegre" [--duracao-s N] [--bpm N] [--modelo ID] [--simular]
  musica.py <projeto> --arquivo brutos/audio/faixa.mp3 --licenca "Suno, plano Pro — suno.com"   (faixa do usuário)

Grava audio/trilha.mp3 instrumental (marca SynthID), a linha em licencas.md, o prompt em audio/trilha.json e o
gasto em plano/custo.json (etapa video-audio, unidade faixa). A trilha anterior vai para audio/trilhas/vNN.<ext>
com licença e prompt (fonte única: acervo/_licenca.arquivar_trilha). Até 30 s: lyria-3-clip-preview (o mix faz o
loop); acima: lyria-3.5 (faixa com fim, até 180 s; mais longo, o mix repete). Sem --descricao usa brief.musica;
sem --duracao-s, a soma do shotlist. Preço: <skills>/video-ia/assets/precos.json.
--simular: sem rede, sem chave, não toca em audio/; mostra a requisição e grava a estimativa (real false).
--arquivo: faixa feita fora (Suno, compositor) entra pela mesma troca, com a licença que o usuário informou.
Geração paga que caiu depois do download: a faixa fica em audio/.trilha_nova.mp3 e a próxima execução a usa sem cobrar.
Códigos: 0 ok; 1 erro; 3 parado pelo orcamento_usd do brief (pergunte ao usuário; --ignorar-orcamento com o OK).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

SKILLS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SKILLS / "video-ia" / "scripts"), str(SKILLS / "acervo" / "scripts")]
from _custo import _item, barrar_por_orcamento, gravar_estimativa, registrar_gasto  # noqa: E402
from _gem import ENDPOINT, gravar_json, ler_json, registrar_licenca, tabela_precos  # noqa: E402
from _licenca import arquivar_trilha, gravar_linha  # noqa: E402

CLIPE, COMPLETA = "lyria-3-clip-preview", "lyria-3.5"
ETAPA, UNIDADE = "video-audio", "faixa"


def duracao_shotlist(raiz: Path):
    sl = ler_json(raiz / "plano/shotlist.json")
    if not sl:
        return None
    fps = sl.get("fps") or 30
    frames = sum(p.get("duracao_frames") or round((p.get("duracao_s_estimada") or 0) * fps) for p in sl.get("planos", []))
    return round(frames / fps, 1) if frames else None


def escolher_modelo(duracao_s, pedido=None):
    return pedido or (CLIPE if duracao_s and duracao_s <= 30 else COMPLETA)


def montar_prompt(descricao: str, modelo: str, duracao_s=None, bpm=None) -> str:
    """Trilha de vídeo: sempre instrumental (voz da trilha briga com a narração e com a legenda)."""
    partes = [descricao.strip().rstrip(".") + "."]
    if bpm:
        partes.append(f"Tempo: {bpm} BPM.")
    if modelo != CLIPE and duracao_s:
        partes.append(f"Length: about {round(duracao_s)} seconds, with a clear ending (no abrupt cut).")
    partes.append("Background music for a video. Instrumental only, no vocals, no lyrics.")
    return " ".join(partes)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projeto")
    ap.add_argument("--descricao", help="estilo, instrumentos, clima, andamento (padrão: brief.musica)")
    ap.add_argument("--duracao-s", type=float, help="padrão: soma dos planos do shotlist")
    ap.add_argument("--bpm", type=int)
    ap.add_argument("--modelo", choices=[CLIPE, COMPLETA], help="padrão: clip até 30 s, 3.5 acima")
    ap.add_argument("--simular", action="store_true", help="sem rede e sem chave; grava só a estimativa")
    ap.add_argument("--arquivo", help="faixa do usuário (mp3, wav, m4a, ogg, flac) no lugar de gerar")
    ap.add_argument("--licenca", help='com --arquivo: "<licença ou plano> — <fonte>" (obrigatório)')
    ap.add_argument("--ignorar-orcamento", action="store_true", help="só com OK do usuário para passar do orcamento_usd")
    a = ap.parse_args()

    raiz = Path(a.projeto).expanduser().resolve()
    if a.arquivo:
        return usar_arquivo(raiz, Path(a.arquivo).expanduser(), a.licenca)
    brief = ler_json(raiz / "plano/brief.json", {})
    descricao = a.descricao or brief.get("musica") or ""
    if not descricao or descricao.startswith(("sem música", "brutos/")):
        sys.exit("erro: sem descrição da música (--descricao ou brief.musica com o estilo); "
                 "brief.musica 'sem música' ou arquivo do usuário: não gere")
    duracao = a.duracao_s or duracao_shotlist(raiz)
    modelo = escolher_modelo(duracao, a.modelo)
    tabela = tabela_precos()["musica"]
    info = tabela["modelos"][modelo]
    if info.get("duracao_max_s") and duracao and duracao > info["duracao_max_s"]:
        print("aviso: %.0f s passa dos %d s do %s: gera %d s e o mix repete em loop"
              % (duracao, info["duracao_max_s"], modelo, info["duracao_max_s"]), file=sys.stderr)
        duracao = info["duracao_max_s"]
    prompt = montar_prompt(descricao, modelo, duracao, a.bpm)
    preco = info["usd_por_faixa"]
    oficial = "" if tabela.get("oficial", True) else " (preço de terceiros, não oficial: confira no faturamento)"
    print("%s · %s s · US$ %.2f%s\nprompt: %s" % (modelo, duracao or "?", preco, oficial, prompt))
    proj = SimpleNamespace(raiz=raiz, brief=brief)
    req = {"model": modelo, "input": prompt}

    orc = brief.get("orcamento_usd")
    if a.simular:
        if orc == 0:
            print("[SIMULADO] orcamento_usd 0 no brief: a rota paga não vai rodar; use arquivo do usuário ou acervo")
            return
        if orc is not None and preco > orc:
            print("aviso: US$ %.2f passa do orcamento_usd %s do brief" % (preco, orc))
        gravar_estimativa(proj, [_item(modelo + " (trilha)", 1, UNIDADE, preco, etapa=ETAPA)], etapa=ETAPA, unidade=UNIDADE)
        print("POST %s %s\n[SIMULADO] nada gerado; estimativa em plano/custo.json" % (ENDPOINT, json.dumps(req, ensure_ascii=False)))
        return

    audio = raiz / "audio"
    novo = audio / ".trilha_nova.mp3"
    if novo.exists():
        print("retomando %s (já paga; nada gerado de novo)" % novo.relative_to(raiz))
        return instalar(raiz, novo, ler_json(audio / ".trilha_nova.json", {}))
    from _api import baixar_midia, chave, criar, esperar_interacao, extrair
    barrar_por_orcamento(proj, preco, a.ignorar_orcamento)
    k = chave()
    resp = esperar_interacao(criar(req, k), k)
    item = extrair(resp, "audio")
    if not item:
        sys.exit("erro: a resposta veio sem áudio (pedido bloqueado? nome de artista ou letra protegida "
                 "não passam): %s" % json.dumps(resp)[:400])
    baixar_midia(item, k, novo)  # pago: registra antes de mexer nos arquivos
    meta = {"modelo": modelo, "prompt": prompt, "duracao_s": duracao, "interacao": resp.get("id")}
    gravar_json(audio / ".trilha_nova.json", meta, bak=False)
    registrar_gasto(proj, modelo + " (trilha)", 1, UNIDADE, preco, etapa=ETAPA)
    instalar(raiz, novo, meta)


def instalar(raiz: Path, novo: Path, meta: dict):
    """Faixa do Lyria já baixada: guarda a anterior, põe no lugar, licença e prompt."""
    audio = raiz / "audio"
    for x in arquivar_trilha(raiz):
        print("trilha anterior guardada em %s" % x)
    novo.replace(audio / "trilha.mp3")
    registrar_licenca(raiz, "audio/trilha.mp3", meta.get("modelo", COMPLETA))
    gravar_json(audio / "trilha.json", meta, bak=False)
    (audio / ".trilha_nova.json").unlink(missing_ok=True)
    print("gravado: audio/trilha.mp3. Ouça antes de seguir; depois rode batidas.py.")


def usar_arquivo(raiz: Path, arq: Path, licenca):
    """Faixa do usuário pela mesma troca (a anterior e a licença dela vão para audio/trilhas/)."""
    ext = arq.suffix.lower()
    if ext not in (".mp3", ".wav", ".m4a", ".ogg", ".flac") or not arq.is_file():
        sys.exit("erro: %s não é mp3, wav, m4a, ogg ou flac existente" % arq)
    if not licenca:
        sys.exit('erro: diga a licença: --licenca "<licença ou plano> — <fonte>" (Suno grátis não permite uso comercial)')
    audio = raiz / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    tmp = audio / (".trilha_usuario" + ext)
    shutil.copy2(arq, tmp)
    for x in arquivar_trilha(raiz):
        print("trilha anterior guardada em %s" % x)
    tmp.replace(audio / ("trilha" + ext))
    gravar_linha(raiz, "audio/trilha" + ext, "- audio/trilha%s: %s" % (ext, licenca))
    print("gravado: audio/trilha%s (do usuário; licença em licencas.md). Depois rode batidas.py." % ext)


if __name__ == "__main__":
    main()
