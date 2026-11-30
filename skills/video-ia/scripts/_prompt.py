"""Carrega o projeto (contratos.md) e monta prompts estruturados e a lista de referências."""
import sys
from pathlib import Path

from _gem import LUZ_PADRAO, SEM_AUDIO, SEM_TEXTO, eh_simulado, gravar_json, ler_json

ENQUADRAMENTO = {"close": "close-up", "medio": "medium shot", "aberto": "wide shot"}
MOVIMENTO = {"parada": "static locked-off camera", "dolly-in": "slow dolly-in",
             "orbita": "slow orbit around the subject", "pan": "smooth pan"}
# vocabulário do shotlist em inglês (o prompt vai em inglês); o que não estiver aqui segue como escrito
ACAO = {"acenar": "waves at the camera", "falar": "talks to the camera, mouth moving", "parado": "stands still",
        "concordar": "nods", "negar": "shakes their head", "andar": "walks", "correr": "runs", "dancar": "dances"}
EXPRESSAO = {"feliz": "happy", "triste": "sad", "bravo": "angry", "surpreso": "surprised", "neutro": "neutral"}
POSICAO = {"esquerda": "left of frame", "direita": "right of frame", "centro": "center of frame"}
GEMEOS = "Two different people with distinct faces, hair and clothes; their movements are not synchronized."


class Projeto:
    def __init__(self, raiz, simulado=False):
        self.simulado = simulado  # só no modo --simular placeholders contam como referência
        self.raiz = Path(raiz).resolve()
        self.brief = ler_json(self.raiz / "plano/brief.json", {})
        self.roteiro = ler_json(self.raiz / "plano/roteiro.json", {"personagens": [], "falas": []})
        self.shotlist = ler_json(self.raiz / "plano/shotlist.json")
        self.elenco_path = self.raiz / "elenco/elenco.json"
        self.elenco = ler_json(self.elenco_path, {"personagens": []})
        self.ia = self.raiz / "gerado/ia"
        if self.shotlist is None:
            sys.exit(f"erro: {self.raiz}/plano/shotlist.json não existe (rode a video-roteiro antes)")

    def salvar_shotlist(self):
        gravar_json(self.raiz / "plano/shotlist.json", self.shotlist)  # com .bak

    @property
    def planos_ia(self):
        return [p for p in self.shotlist["planos"] if p.get("rota") == "ia"]

    @property
    def fps(self):
        return self.shotlist.get("fps") or self.brief.get("fps") or 30

    @property
    def largura_altura(self):
        return (self.shotlist.get("largura") or self.brief.get("largura") or 1080,
                self.shotlist.get("altura") or self.brief.get("altura") or 1920)

    def luz(self, plano):
        """Luz do plano: a sua `luz`, senão a do 1º plano do mesmo `cenario` que tem `luz` (palavra por palavra, para a luz
        não mudar entre clipes), senão a padrão (fonte + direção). Clipe e keyframe usam a mesma."""
        if plano.get("luz"):
            return plano["luz"]
        for p in self.shotlist["planos"]:
            if p.get("luz") and plano.get("cenario") and p.get("cenario") == plano["cenario"]:
                return p["luz"]
        return LUZ_PADRAO

    @property
    def estilo(self):
        return self.brief.get("estilo_visual") or "cinematic, natural colors"

    def personagem_roteiro(self, pid):
        for p in self.roteiro.get("personagens", []):
            if p.get("id") == pid:
                return p
        return {"id": pid, "nome": pid, "descricao_visual": ""}

    def entrada_elenco(self, pid):
        for p in self.elenco.get("personagens", []):
            if p.get("id") == pid:
                return p
        return None

    def referencia(self, pid):
        """Caminho da folha do personagem se o arquivo existir, senão None."""
        e = self.entrada_elenco(pid)
        rel = (e or {}).get("referencia") or f"elenco/referencias/{pid}.png"
        caminho = self.raiz / rel
        return caminho if self._valido(caminho) else None

    def _valido(self, caminho):
        return caminho.exists() and (self.simulado or not eh_simulado(caminho))

    def frames(self, plano_id):
        ini, fim = self.ia / f"{plano_id}_frame_ini.png", self.ia / f"{plano_id}_frame_fim.png"
        return (ini if self._valido(ini) else None, fim if self._valido(fim) else None)


def selecionar_referencias(proj, plano, info):
    """Devolve ([(personagem_id, caminho)], avisos). Respeita o limite de personagens com referência."""
    refs, avisos = [], []
    for pe in plano.get("personagens", []):
        pid = pe["id"]
        if not proj.referencia(pid):
            avisos.append(f"{plano['id']}: {pid} sem folha em elenco/referencias (rode personagem.py); só descrição em texto")
            continue
        if len(refs) >= info["max_personagens"]:
            avisos.append(f"{plano['id']}: mais de {info['max_personagens']} personagens com referência; {pid} só em texto")
            continue
        refs.append((pid, proj.referencia(pid)))
    return refs, avisos


def camera_frase(plano):
    cam = plano.get("camera") or {}
    enq = ENQUADRAMENTO.get(cam.get("enquadramento"), "medium shot")
    mov = MOVIMENTO.get(cam.get("movimento"), "static locked-off camera")
    return f"{enq[0].upper()}{enq[1:]}, {mov}."


def sujeito(proj, pe, completo=True):
    """Personagem do plano em inglês. completo=False (há still): só ação, expressão e posição; o rosto e a roupa vêm da imagem."""
    p = proj.personagem_roteiro(pe["id"])
    nome = p.get("nome", pe["id"])
    partes = [f"Subject: {nome}, {p.get('descricao_visual', '')}".rstrip(", ") if completo else f"{nome}"]
    for chave, rotulo, mapa in (("acao", "action", ACAO), ("expressao", "expression", EXPRESSAO), ("posicao", "position in frame", POSICAO)):
        if pe.get(chave):
            partes.append(f"{rotulo}: {mapa.get(pe[chave], pe[chave])}")
    return "; ".join(partes) + "."


def montar_prompt_clipe(proj, plano, refs, seg, prop, n_frames=0):
    """Prompt em inglês, câmera na frente: plano e movimento → estilo → sujeito e ação → cenário → luz → notas das imagens →
    "single continuous shot" → negativas. Com keyframe (n_frames > 0) a imagem já traz rosto, roupa e cenário: o prompt só
    diz ação, expressão, câmera e luz."""
    pers = plano.get("personagens", [])
    ov = plano.get("prompt_ia")
    if ov:
        base = ov.strip()
    elif n_frames:
        base = " ".join([camera_frase(plano)] + [sujeito(proj, pe, completo=False) for pe in pers] + [f"Lighting: {proj.luz(plano)}."])
    else:
        blocos = [camera_frase(plano), f"Style: {proj.estilo}."] + [sujeito(proj, pe) for pe in pers]
        if plano.get("cenario"):
            blocos.append(f"Setting: {plano['cenario']}.")
        blocos.append(f"Lighting: {proj.luz(plano)}.")
        base = " ".join(blocos)
    nota = []
    if n_frames == 1:
        nota.append("The image is the first frame of the video; keep the person and the place exactly as in the image.")
    elif n_frames == 2:
        nota.append("The first image is the first frame and the second image is the last frame of the video; "
                    "animate a natural transition between them, keeping the people and the place exactly as in the images.")
    for i, (pid, _) in enumerate(refs, 1):
        nome = proj.personagem_roteiro(pid).get("nome", pid)
        nota.append(f"Reference image {i} is the character sheet of {nome} (front, side, back views and expressions). "
                    f"Keep {nome}'s face, hair, outfit and proportions identical to it; do not copy the sheet layout or its plain background.")
    if len(pers) > 1:
        nota.append(GEMEOS)
    fim = (f"A single continuous shot of about {seg} seconds, no scene cuts, {prop} framing, "
           f"main subject inside the central safe area. {SEM_TEXTO} Audio: {SEM_AUDIO}")
    return " ".join([base] + nota + [fim])
