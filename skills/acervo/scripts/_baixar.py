"""_baixar.py: salva o item na pasta certa do projeto, converte, registra licença (licencas.md + acervo/_fontes.json)."""
from __future__ import annotations

import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import _licenca as L
from _fontes import PASTA_TIPO, Filtros, carregar
from _util import ErroAcervo, aviso, baixar_arquivo, ffmpeg, ffmpeg_bin, slug

SFX_CANONICOS = ("whoosh", "whip", "hit", "riser", "pop", "ding", "click", "sub-drop")
RESTRICOES = {
    "PEXELS": "não revender sem alterar, não sugerir apoio de pessoa/marca da imagem, pessoa identificável nunca em contexto ofensivo",
    "PIXABAY": "não vender sem alterar; logotipo/marca visível sem uso comercial; pessoa identificável nunca em contexto enganoso",
    "UNSPLASH": "não revender sem alterar nem compilar para concorrer com a Unsplash; pessoa/marca visível sem sugerir apoio",
    "LOTTIE": "ao redistribuir, manter os mesmos termos; não compilar para criar serviço concorrente",
}


def nome_base(it: dict, como: str = "") -> str:
    if como:
        return slug(como, 60) if como not in SFX_CANONICOS else como
    if it["tipo"] == "icones":
        return slug(it["id"].replace(":", "-"), 60)
    if it["tipo"] == "fontes":
        return re.sub(r"[^A-Za-z0-9]", "", it["titulo"]) or slug(it["id"])
    if it["fonte"] in ("polyhaven", "ambientcg"):
        return slug(it["id"], 60) + it["dl"].get("sufixo", "")
    return "%s_%s-%s" % (slug(it["titulo"], 32), it["fonte"], slug(it["id"])[:12])


def _seguro(base: Path, rel: str) -> Path:
    alvo = (base / rel).resolve()
    if base.resolve() not in alvo.parents and alvo != base.resolve():
        raise ErroAcervo("caminho inseguro no pacote baixado: " + rel)
    return alvo


def extrai_zip(zip_path: Path, pasta: Path):
    pasta.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        for m in z.infolist():
            if m.is_dir():
                continue
            alvo = _seguro(pasta, m.filename)
            alvo.parent.mkdir(parents=True, exist_ok=True)
            with z.open(m) as o, open(alvo, "wb") as d:
                shutil.copyfileobj(o, d)
    zip_path.unlink()


def pico_para(arq: Path, alvo_db: float = -3.0) -> float:
    """Ganho (dB) para o pico ficar em alvo_db. 0 se não conseguir medir."""
    p = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", str(arq), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"max_volume:\s*(-?[\d.]+) dB", p.stderr)
    return alvo_db - float(m.group(1)) if m else 0.0


def para_wav_sfx(entrada: Path, saida: Path):
    """sfx: wav 48 kHz estéreo, sem silêncio no início, pico em -3 dBFS (padrão do mixer)."""
    tmp = saida.with_name(saida.stem + ".tmp.wav")
    ffmpeg(["-i", entrada, "-af", "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.01",
            "-ar", 48000, "-ac", 2, "-c:a", "pcm_s16le", tmp])
    ganho = pico_para(tmp)
    if abs(ganho) > 0.1:
        ffmpeg(["-i", tmp, "-af", "volume=%.2fdB,alimiter=limit=0.708:level=disabled" % ganho, "-ar", 48000, "-c:a", "pcm_s16le", saida])
        tmp.unlink()
    else:
        tmp.replace(saida)


def destino(it: dict, proj: Path, como: str, elenco: bool):
    """(pasta_ou_arquivo_sem_extensão_relativa, tipo_de_saida) conforme os contratos do pacote."""
    tipo, nome = it["tipo"], nome_base(it, como)
    if tipo == "sfx":
        return ("audio/sfx/%s" % nome) if nome in SFX_CANONICOS else ("acervo/sfx/%s" % nome)
    if tipo == "musica" and como == "trilha":
        return "audio/trilha"
    if tipo == "3d" and elenco:
        return "elenco/modelos/%s" % nome
    return "acervo/%s/%s" % (PASTA_TIPO.get(tipo, tipo), nome)


def ja_baixado(proj: Path, tipo: str, ref: str, como: str):
    for caminho, d in L.indice(proj).items():
        if d.get("ref") == ref and d.get("tipo") == tipo and (d.get("como") or "") == (como or "") and (proj / caminho.rstrip("/")).exists():
            return caminho
    return None


def baixar(tipo: str, ref: str, proj: Path, f: Filtros, como: str = "", elenco: bool = False, converter: bool = True) -> dict:
    nome_fonte, _, id_ = ref.partition(":")
    reg = carregar()
    if nome_fonte not in reg or not id_:
        raise ErroAcervo("use <fonte>:<id>, ex.: pexels:2499611 | fontes disponíveis: " + ", ".join(sorted(reg)))
    fonte = reg[nome_fonte]
    if tipo not in fonte.tipos:
        raise ErroAcervo("%s não tem %s (tem: %s)" % (nome_fonte, tipo, ", ".join(fonte.tipos)))
    if tipo == "sfx" and como and como not in SFX_CANONICOS and como != slug(como):
        aviso("nome de sfx fora dos canônicos (%s): vai para acervo/sfx/" % ", ".join(SFX_CANONICOS))
    proj = Path(proj)
    ja = ja_baixado(proj, tipo, ref, como)
    if ja:
        return {"caminho": ja, "estado": "já baixado", "licenca": L.indice(proj)[ja].get("licenca")}
    if not fonte.tem_chave():
        raise ErroAcervo(fonte.como_criar_chave())
    it = fonte.obter(tipo, id_, f)
    ok, motivo = L.permitido(it["licenca"], f.licenca)
    if not ok:
        raise ErroAcervo("bloqueado por licença: %s. Escolha outro item." % motivo)
    rel = destino(it, proj, como, elenco)
    dl = it["dl"]
    if hasattr(fonte, "antes_de_baixar"):
        fonte.antes_de_baixar(it)
    if dl.get("pasta"):
        pasta = proj / rel
        for a in dl["arquivos"]:
            baixar_arquivo(a["url"], _seguro(pasta, a["nome"]), a.get("headers"))
            if dl.get("zip"):
                extrai_zip(_seguro(pasta, a["nome"]), pasta)
        if dl.get("css"):
            (pasta / "fonte.css").write_text(dl["css"], encoding="utf-8")
        principal = next((p.relative_to(proj).as_posix() for p in sorted(pasta.rglob("*")) if p.suffix.lower() in (".gltf", ".glb")), rel + "/")
        caminho = rel + "/"
    else:
        a = dl["arquivos"][0]
        if not a.get("url"):
            raise ErroAcervo("%s:%s sem arquivo para baixar (formato não disponível)" % (nome_fonte, id_))
        ext = a.get("ext", ".bin")
        bruto = proj / (rel + ".dl" + ext)
        baixar_arquivo(a["url"], bruto, a.get("headers"))
        arq = proj / (rel + ext)
        if tipo == "sfx":
            arq = proj / (rel + ".wav")
            try:
                para_wav_sfx(bruto, arq)
                bruto.unlink()
            except ErroAcervo:
                bruto.replace(proj / (rel + ext))
                raise
        elif tipo == "musica" and como == "trilha" and ext not in (".mp3", ".wav"):
            arq = proj / "audio/trilha.wav"
            ffmpeg(["-i", bruto, "-ar", 48000, "-c:a", "pcm_s16le", arq])
            bruto.unlink()
        elif tipo == "video" and converter and ext not in (".mp4", ".mov"):
            arq = proj / (rel + ".mp4")
            ffmpeg(["-i", bruto, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", arq], timeout=900)
            bruto.unlink()
        else:
            bruto.replace(arq)
        caminho = arq.relative_to(proj).as_posix()
        principal = caminho
        if como == "trilha":  # uma trilha só: tira a de outra extensão (o mixer lê audio/trilha.wav|mp3)
            for e in (".wav", ".mp3"):
                velho = proj / ("audio/trilha" + e)
                if velho != arq and velho.exists():
                    velho.unlink()
                    L.remover_linha(proj, "audio/trilha" + e)
    lic = it["licenca"]
    extra = "[%s]" % it["extra"]["aviso"] if it["extra"].get("aviso") else ""
    estado = L.gravar_linha(proj, caminho, L.linha(caminho, lic, it["url"], it["autor"], extra))
    idx = L.indice(proj)
    idx[caminho] = {"ref": ref, "tipo": tipo, "como": como or "", "titulo": it["titulo"], "autor": it["autor"],
                    "licenca": L.texto_licenca(lic), "atribuicao": lic["atribuicao"], "url": it["url"], "baixado_em": L.hoje()}
    L.gravar_indice(proj, idx)
    return {"caminho": caminho, "principal": principal, "estado": "baixado (licencas.md: %s)" % estado, "licenca": L.texto_licenca(lic),
            "atribuicao": lic["atribuicao"], "restricoes": RESTRICOES.get(lic["familia"], lic["nota"]), "aviso": it["extra"].get("aviso", ""),
            "item": it}
