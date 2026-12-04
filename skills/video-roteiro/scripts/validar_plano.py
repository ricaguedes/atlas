#!/usr/bin/env python3
"""Valida plano/brief.json, roteiro.json, shotlist.json, custo.json e elenco/elenco.json contra
skills/video/references/contratos.md (campos, tipos, ids, durações, falas).

Uso:
  validar_plano.py [PASTA]            PASTA = projeto (usa PASTA/plano) ou a própria pasta plano/
  validar_plano.py --so brief         só valida o brief (ou brief,roteiro,shotlist,custo,elenco)
  validar_plano.py --autoteste        roda os exemplos de assets/exemplos/
Nomes de vfx: exports de <projeto>/remotion/src/vfx/index.ts[x] ou, sem projeto, de <skills>/video-vfx/assets/.
Saída: ERRO bloqueia (exit 1); AVISO não bloqueia. Só biblioteca padrão (python 3.9+).
"""
import argparse
import copy
import json
import os
import re
import sys
from datetime import date, datetime

ARQS = ("brief", "roteiro", "shotlist", "custo", "elenco")
OPCIONAIS = ("custo", "elenco", "edl")   # só existem quando o projeto precisa deles
CAMINHOS = ("editar", "motion", "3d", "vfx")
SEM_FALA_OK = ("editar", "vfx")          # caminhos em que falas [] é válido
SFX = ("whoosh", "whip", "hit", "riser", "pop", "ding", "click", "sub-drop")   # nomes canônicos (contratos.md)
FORMATOS_ELENCO = ("glb", "vrm")
BOCAS = ("morph", "mandibula", "nenhuma")
PROVEDORES = ("gemini", "elevenlabs", "kokoro", "nenhuma")
ROTAS = ("codigo", "ia", "material", "motion")
ENQUADRAMENTOS = ("close", "medio", "aberto")
MOVIMENTOS = ("parada", "dolly-in", "orbita", "pan")
TRANSICOES = ("corte", "whip", "fade", "zoom")
ACOES = ("parado", "falar", "concordar", "negar", "acenar")   # garantidas na rota codigo (acenar no GLB: só com clipe)
EXPRESSOES = ("feliz", "triste", "bravo", "surpreso", "neutro")
POSICOES = ("esquerda", "centro", "direita")
SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TIPOS = {"str": (str,), "int": (int,), "num": (int, float), "bool": (bool,),
         "list": (list,), "dict": (dict,)}
TOL_DURACAO = 0.15      # soma das durações vs duracao_alvo_s
FOLGA_FALA = 0.90       # plano precisa ter pelo menos 90% do tempo da fala
MAX_PALAVRAS_TELA = 7
MAX_PALAVRAS_FRASE = 12   # fonte única destes números: SKILL.md da video-roteiro
MAX_PALAVRAS_FALA = 25
LIMITE_REAL = 1.5         # total_real acima de 1,5x o estimado: parar e perguntar
MAX_PALAVRAS_GANCHO = 8
MAX_PLANO_S = 6.0


class Rel:
    def __init__(self):
        self.itens = []

    def erro(self, arq, cam, msg):
        self.itens.append(("ERRO", arq, cam, msg))

    def aviso(self, arq, cam, msg):
        self.itens.append(("AVISO", arq, cam, msg))

    @property
    def erros(self):
        return [i for i in self.itens if i[0] == "ERRO"]

    @property
    def avisos(self):
        return [i for i in self.itens if i[0] == "AVISO"]


def palavras(txt):
    return len(re.findall(r"\w+(?:[-']\w+)*", txt or ""))


def tipo_ok(v, tipo):
    if tipo in ("int", "num") and isinstance(v, bool):
        return False
    return isinstance(v, TIPOS[tipo])


def campo(rel, arq, obj, cam, nome, tipo, obrig=True, nulo=False, enum=None):
    """Valida presença e tipo. Devolve o valor (ou None se faltou/errado)."""
    where = cam + "." + nome if cam else nome
    if nome not in obj:
        if obrig:
            rel.erro(arq, where, "campo obrigatório ausente")
        return None
    v = obj[nome]
    if v is None:
        if not nulo:
            rel.erro(arq, where, "não pode ser null")
        return None
    if not tipo_ok(v, tipo):
        rel.erro(arq, where, "tipo errado: esperado %s, veio %s" % (tipo, type(v).__name__))
        return None
    if tipo == "str" and not v.strip() and obrig:
        rel.erro(arq, where, "texto vazio")
        return None
    if enum and v not in enum:
        rel.erro(arq, where, "valor %r inválido; use um de: %s" % (v, " | ".join(enum)))
        return None
    return v


def carregar(caminho):
    """Devolve (obj, erro_str)."""
    if not os.path.isfile(caminho):
        return None, "arquivo não encontrado: %s" % caminho
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f), None
    except ValueError as e:
        return None, "JSON inválido (%s)" % e
    except OSError as e:
        return None, "não consegui ler (%s)" % e


def v_brief(rel, b):
    A = "brief"
    if not isinstance(b, dict):
        rel.erro(A, "", "o arquivo deve ser um objeto JSON")
        return
    campo(rel, A, b, "", "caminho", "str", enum=CAMINHOS)
    for n in ("objetivo", "plataforma", "publico", "cta", "tom", "idioma"):
        campo(rel, A, b, "", n, "str")
    w = campo(rel, A, b, "", "largura", "int")
    h = campo(rel, A, b, "", "altura", "int")
    fps = campo(rel, A, b, "", "fps", "int")
    alvo = campo(rel, A, b, "", "duracao_alvo_s", "num")
    if "legenda" not in b:
        rel.erro(A, "legenda", "campo obrigatório ausente")
    elif not (isinstance(b["legenda"], bool) or b["legenda"] == "propria"):
        rel.erro(A, "legenda", "valor %r inválido; use true | false | \"propria\"" % (b["legenda"],))
    if b.get("legenda_posicao", "base") not in ("base", "rosto"):
        rel.erro(A, "legenda_posicao", "valor %r inválido; use base | rosto" % (b["legenda_posicao"],))
    orc = campo(rel, A, b, "", "orcamento_usd", "num")
    campo(rel, A, b, "", "estilo_visual", "str", obrig=False)
    campo(rel, A, b, "", "musica", "str", obrig=False)
    ref = campo(rel, A, b, "", "referencia", "list", obrig=False, nulo=True)
    if ref and not all(isinstance(x, str) and x.strip() for x in ref):
        rel.erro(A, "referencia", "deve ser lista de caminhos de vídeo")
    for n, v in (("largura", w), ("altura", h), ("duracao_alvo_s", alvo)):
        if v is not None and v <= 0:
            rel.erro(A, n, "deve ser maior que 0")
    if fps is not None and not 12 <= fps <= 120:
        rel.erro(A, "fps", "fps %s fora do razoável (12 a 120)" % fps)
    if orc is not None and orc < 0:
        rel.erro(A, "orcamento_usd", "não pode ser negativo (0 = só rota grátis)")
    voz = b.get("voz")
    if voz is not None:
        if not isinstance(voz, dict):
            rel.erro(A, "voz", "deve ser objeto {provedor, voz}")
        else:
            campo(rel, A, voz, "voz", "provedor", "str", enum=PROVEDORES)
            v_voz(rel, A, "voz.voz", campo(rel, A, voz, "voz", "voz", "str", obrig=False))
    elif b.get("caminho") not in SEM_FALA_OK:
        rel.aviso(A, "voz", "sem campo voz: use {\"provedor\": \"nenhuma\"} se não há narração")
    if b.get("idioma") and b["idioma"] != "pt-BR":
        rel.aviso(A, "idioma", "regras de fala do pacote são para pt-BR")
    if w and h and str(b.get("plataforma", "")).lower() in ("reels", "stories", "tiktok", "shorts"):
        if (w, h) != (1080, 1920):
            rel.aviso(A, "largura/altura", "formato vertical padrão é 1080x1920 (veio %sx%s)" % (w, h))
    if alvo and alvo > 90:
        rel.aviso(A, "duracao_alvo_s", "vídeo social acima de 90 s perde retenção; confirme com o usuário")


def v_voz(rel, A, cam, v):
    if v and re.search(r"[\s,]", v.strip()):
        rel.erro(A, cam, "%r parece descrição: use o id da voz no provedor (ex.: pm_alex, Kore) ou deixe vazio" % v)


def sem_fala_ok(brief):
    """falas [] é válido sem narração (voz nenhuma) e nos caminhos editar e vfx."""
    if not brief:
        return False
    voz = brief.get("voz")
    return brief.get("caminho") in SEM_FALA_OK or (isinstance(voz, dict) and voz.get("provedor") == "nenhuma")


def frases(txt):
    return [x for x in re.split(r"(?<=[.!?…])\s+", (txt or "").strip()) if x]


def v_roteiro(rel, r, brief):
    A = "roteiro"
    if not isinstance(r, dict):
        rel.erro(A, "", "o arquivo deve ser um objeto JSON")
        return {}, {}
    campo(rel, A, r, "", "titulo", "str")
    campo(rel, A, r, "", "logline", "str")
    pers = {}
    lista = campo(rel, A, r, "", "personagens", "list")
    for i, p in enumerate(lista or []):
        cam = "personagens[%d]" % i
        if not isinstance(p, dict):
            rel.erro(A, cam, "deve ser objeto")
            continue
        pid = campo(rel, A, p, cam, "id", "str")
        campo(rel, A, p, cam, "nome", "str")
        campo(rel, A, p, cam, "descricao_visual", "str")
        v_voz(rel, A, cam + ".voz", campo(rel, A, p, cam, "voz", "str", obrig=False, nulo=True))
        if pid:
            if pid in pers:
                rel.erro(A, cam + ".id", "id repetido: %s" % pid)
            if pid == "narrador":
                rel.erro(A, cam + ".id", "\"narrador\" é reservado; não declare como personagem")
            pers[pid] = p
    falas = {}
    lista = campo(rel, A, r, "", "falas", "list")
    if lista is not None and not lista and not sem_fala_ok(brief):
        rel.erro(A, "falas", "lista vazia: precisa de ao menos uma fala (falas [] só com voz.provedor \"nenhuma\" ou caminho editar/vfx)")
    if lista and brief and isinstance(brief.get("voz"), dict) and brief["voz"].get("provedor") == "nenhuma":
        rel.aviso(A, "falas", "brief sem voz (provedor nenhuma), mas o roteiro tem falas: ninguém vai narrar")
    for i, f in enumerate(lista or []):
        cam = "falas[%d]" % i
        if not isinstance(f, dict):
            rel.erro(A, cam, "deve ser objeto")
            continue
        fid = campo(rel, A, f, cam, "id", "str")
        quem = campo(rel, A, f, cam, "personagem", "str")
        txt = campo(rel, A, f, cam, "texto", "str")
        campo(rel, A, f, cam, "emocao", "str", obrig=False)
        if fid:
            if fid in falas:
                rel.erro(A, cam + ".id", "id repetido: %s" % fid)
            falas[fid] = f
        if quem and quem != "narrador" and quem not in pers:
            rel.erro(A, cam + ".personagem", "personagem %r não existe em personagens (use \"narrador\" para voz em off)" % quem)
        if txt:
            if txt.strip() in ("…", "...") or re.search(r"\bTODO\b", txt) or re.search(r"\b(lorem|xxx)\b", txt, re.I):
                rel.erro(A, cam + ".texto", "texto é placeholder")
            n = palavras(txt)
            if n > MAX_PALAVRAS_FALA:
                rel.erro(A, cam + ".texto", "fala com %d palavras (>%d): quebre em falas menores / planos" % (n, MAX_PALAVRAS_FALA))
            for fr in frases(txt):
                if palavras(fr) > MAX_PALAVRAS_FRASE:
                    rel.erro(A, cam + ".texto", "frase com %d palavras (>%d): %r" % (palavras(fr), MAX_PALAVRAS_FRASE, fr[:40]))
            if re.search(r"\d", txt):
                rel.aviso(A, cam + ".texto", "tem algarismo: escreva por extenso para a voz (ex.: \"cinquenta reais\")")
    if brief and brief.get("caminho") == "3d" and not pers:
        rel.aviso(A, "personagens", "caminho 3d sem personagens (só narrador)?")
    return pers, falas


def dur_plano(p):
    """Duração em segundos: frames (se o áudio já fechou) ou estimativa."""
    fps = p.get("_fps") or 30
    if isinstance(p.get("duracao_frames"), int) and p["duracao_frames"] > 0:
        return p["duracao_frames"] / float(fps)
    d = p.get("duracao_s_estimada")
    return d if tipo_ok(d, "num") else None


MIDIA_EDL = "plano/edl.json"
TRECHO_RX = re.compile(r"^(?P<arq>[^#]+)#(?P<ini>\d+(?:\.\d+)?)-(?P<fim>\d+(?:\.\d+)?)$")
SFX_RX = re.compile(r"^(?P<nome>[a-z-]+)(?:@(?P<quando>fim|\d+(?:\.\d+)?))?$")


def v_sfx(rel, A, cam, lista, transicao):
    for x in lista:
        m = SFX_RX.match(x)
        if not m or m.group("nome") not in SFX:
            rel.erro(A, cam + ".sfx", "sfx %r fora da lista canônica (%s; com @fim ou @segundos)" % (x, " ".join(SFX)))
        elif transicao in ("whip", "zoom") and m.group("nome") in ("whoosh", "whip") and not m.group("quando"):
            rel.aviso(A, cam + ".sfx", "%s em transição %s: o whoosh é automático, não liste" % (m.group("nome"), transicao))


def v_midia(rel, A, cam, p, rota, d, edl):
    """midia do plano: trecho "arq#ini-fim", arquivo inteiro, "plano/edl.json" (timeline de corte) ou gerado/."""
    mid = p.get("midia")
    if rota == "material" and not mid:
        rel.erro(A, cam + ".midia", "rota material precisa de midia (\"brutos/video/arq.mp4#ini-fim\" ou \"%s\")" % MIDIA_EDL)
    if not mid or not isinstance(mid, str):
        return
    if mid == MIDIA_EDL:
        if rota != "material":
            rel.erro(A, cam + ".midia", "%s só vale em plano de rota material" % MIDIA_EDL)
        ms = (edl or {}).get("duracao_ms")
        if d and isinstance(ms, (int, float)) and abs(d - ms / 1000.0) > 0.5:
            rel.aviso(A, cam, "duracao_s_estimada %.1f s difere da timeline do edl.json (%.1f s)" % (d, ms / 1000.0))
    elif "#" in mid:
        m = TRECHO_RX.match(mid)
        if not m or float(m.group("ini")) >= float(m.group("fim")):
            rel.erro(A, cam + ".midia", "trecho inválido %r: use \"arquivo#inicio-fim\" em segundos, inicio < fim" % mid)
        elif d and abs(d - (float(m.group("fim")) - float(m.group("ini")))) > 0.5:
            rel.aviso(A, cam, "plano de %.1f s sobre trecho de %.1f s" % (d, float(m.group("fim")) - float(m.group("ini"))))
    elif rota == "material":
        rel.aviso(A, cam + ".midia", "sem trecho \"#ini-fim\": usará o arquivo inteiro")


def exports_ts(arq, vistos=None):
    """Nomes exportados por um .ts/.tsx, seguindo `export * from`. Tipos ficam de fora."""
    vistos = vistos if vistos is not None else set()
    if arq in vistos or not os.path.isfile(arq):
        return set()
    vistos.add(arq)
    txt = re.sub(r"//[^\n]*|/\*.*?\*/", "", open(arq, encoding="utf-8").read(), flags=re.S)
    nomes = set(re.findall(r"export\s+(?:const|function|class|let)\s+(\w+)", txt))
    for grupo in re.findall(r"export\s*\{([^}]*)\}", txt):
        nomes |= {x.split(" as ")[-1].strip() for x in grupo.split(",") if x.strip() and not x.strip().startswith("type ")}
    for mod in re.findall(r"export\s*\*\s*from\s*['\"](.+?)['\"]", txt):
        base = os.path.normpath(os.path.join(os.path.dirname(arq), mod))
        for c in (base + ".ts", base + ".tsx", os.path.join(base, "index.ts"), os.path.join(base, "index.tsx")):
            if os.path.isfile(c):
                nomes |= exports_ts(c, vistos)
                break
    return nomes


def nomes_vfx(pasta_plano):
    """(componentes, origem) de src/vfx do projeto ou, sem projeto, da skill video-vfx; (None, None) se não achar."""
    for d in (os.path.join(pasta_plano, "..", "remotion", "src", "vfx"), os.path.join(SKILLS, "video-vfx", "assets")):
        for f in ("index.ts", "index.tsx"):
            arq = os.path.normpath(os.path.join(d, f))
            if os.path.isfile(arq):
                return {n for n in exports_ts(arq) if n[:1].isupper()}, arq
    return None, None


def pascal(nome):
    return "".join(x[:1].upper() + x[1:] for x in nome.split(":")[0].split("-"))


def v_vfx(rel, A, cam, lista, vfx):
    comps, origem = vfx or (None, None)
    if comps is None:
        rel.aviso(A, cam + ".vfx", "não achei src/vfx do projeto nem a skill video-vfx: nomes não conferidos")
        return
    for nome in lista:
        if pascal(nome) not in comps:
            rel.erro(A, cam + ".vfx", "efeito %r desconhecido (componente %s não existe em %s; válidos: %s)" % (
                nome, pascal(nome), origem, " ".join(sorted(comps)) or "nenhum"))


def v_personagens_codigo(rel, A, cam, lista, elenco):
    """Rota codigo: acao, expressao e posicao só com o que o rig faz de verdade (lista em references/rotas.md)."""
    el = {p.get("id"): p for p in (elenco or {}).get("personagens", []) if isinstance(p, dict)}
    for j, pp in enumerate(lista or []):
        if not isinstance(pp, dict):
            continue
        c2 = "%s.personagens[%d]" % (cam, j)
        e = el.get(pp.get("id")) or {}
        anim = e.get("animacoes") if isinstance(e.get("animacoes"), dict) else {}
        acao = campo(rel, A, pp, c2, "acao", "str")
        if acao and acao not in ACOES and acao not in anim:
            rel.erro(A, c2 + ".acao", "ação %r que o personagem não tem: use %s ou um clipe mapeado em elenco.json animacoes" % (acao, " ".join(ACOES)))
        elif acao == "acenar" and e.get("formato") == "glb" and "acenar" not in anim:
            rel.erro(A, c2 + ".acao", "acenar num GLB sem clipe mapeado (animacoes.acenar) vira parado")
        campo(rel, A, pp, c2, "expressao", "str", obrig=False, enum=EXPRESSOES)
        campo(rel, A, pp, c2, "posicao", "str", obrig=False, enum=POSICOES)


def v_shotlist(rel, s, brief, pers, falas, wps, edl=None, elenco=None, vfx=None):
    A = "shotlist"
    if not isinstance(s, dict):
        rel.erro(A, "", "o arquivo deve ser um objeto JSON")
        return {}
    fps = campo(rel, A, s, "", "fps", "int")
    w = campo(rel, A, s, "", "largura", "int")
    h = campo(rel, A, s, "", "altura", "int")
    if brief:
        for n, v in (("fps", fps), ("largura", w), ("altura", h)):
            if v is not None and brief.get(n) is not None and v != brief[n]:
                rel.erro(A, n, "%s=%s difere do brief (%s)" % (n, v, brief[n]))
    planos = campo(rel, A, s, "", "planos", "list")
    if planos is not None and not planos:
        rel.erro(A, "planos", "lista vazia")
    ids, usadas, total, rotas = set(), {}, 0.0, set()
    usa_vfx, n_edl = False, 0
    ordem_ant = -1
    lista_falas = list(falas.keys()) if falas else []
    for i, p in enumerate(planos or []):
        cam = "planos[%d]" % i
        if not isinstance(p, dict):
            rel.erro(A, cam, "deve ser objeto")
            continue
        p["_fps"] = fps
        pid = campo(rel, A, p, cam, "id", "str")
        if pid:
            cam = "planos[%d](%s)" % (i, pid)
            if pid in ids:
                rel.erro(A, cam + ".id", "id repetido")
            ids.add(pid)
        rota = campo(rel, A, p, cam, "rota", "str", enum=ROTAS)
        rotas.add(rota)
        fl = campo(rel, A, p, cam, "falas", "list")
        est = campo(rel, A, p, cam, "duracao_s_estimada", "num", obrig=False, nulo=True)
        for n in ("inicio_frame", "duracao_frames"):
            v = campo(rel, A, p, cam, n, "int", obrig=False, nulo=True)
            if v is not None and (v < 0 or (n == "duracao_frames" and v == 0)):
                rel.erro(A, cam + "." + n, "valor inválido: %s" % v)
        d = dur_plano(p)
        if d is None:
            rel.erro(A, cam, "plano sem duração: preencha duracao_s_estimada (ou duracao_frames)")
        elif d <= 0:
            rel.erro(A, cam + ".duracao_s_estimada", "deve ser maior que 0")
            d = None
        else:
            total += d
            if d > MAX_PLANO_S and p.get("midia") != MIDIA_EDL:
                rel.aviso(A, cam, "plano de %.1f s (>%.0f): sem troca visual vira vídeo parado; divida ou anime" % (d, MAX_PLANO_S))
        # falas do plano
        n_pal = 0
        for fid in fl or []:
            if not isinstance(fid, str) or (falas and fid not in falas):
                rel.erro(A, cam + ".falas", "fala %r não existe no roteiro" % (fid,))
                continue
            if fid in usadas:
                rel.erro(A, cam + ".falas", "fala %s já usada no plano %s" % (fid, usadas[fid]))
            usadas[fid] = pid
            n_pal += palavras(falas[fid].get("texto", "")) if falas else 0
            pos = lista_falas.index(fid) if fid in lista_falas else -1
            if pos < ordem_ant:
                rel.aviso(A, cam + ".falas", "fala %s fora da ordem do roteiro" % fid)
            ordem_ant = max(ordem_ant, pos)
        if d and n_pal:
            precisa = n_pal / wps
            if d < precisa * FOLGA_FALA:
                rel.erro(A, cam, "fala não cabe: %d palavras pedem ~%.1f s a %.1f pal/s, plano tem %.1f s (aumente o plano ou corte a fala)" % (n_pal, precisa, wps, d))
            elif d > precisa + 3 and d > precisa * 1.4:
                rel.aviso(A, cam, "plano de %.1f s para ~%.1f s de fala: sobra %.1f s parado" % (d, precisa, d - precisa))
        # texto na tela
        tt = campo(rel, A, p, cam, "texto_tela", "str", obrig=False, nulo=True)
        if tt:
            np_ = palavras(tt)
            if np_ > MAX_PALAVRAS_TELA:
                rel.aviso(A, cam + ".texto_tela", "%d palavras na tela (>%d)" % (np_, MAX_PALAVRAS_TELA))
            if d and not fl:
                leitura = max(np_ / 2.5 + 0.4, 25.0 / (fps or 30))
                if d < leitura * FOLGA_FALA:
                    rel.erro(A, cam, "texto na tela sem fala não dá tempo de ler: %d palavras pedem ~%.1f s, plano tem %.1f s" % (np_, leitura, d))
        for n in ("cenario", "midia", "prompt_ia", "prompt_ia_frame_ini", "prompt_ia_frame_fim"):
            campo(rel, A, p, cam, n, "str", obrig=False, nulo=True)
        for n in ("sfx", "vfx"):
            v = campo(rel, A, p, cam, n, "list", obrig=False, nulo=True)
            if v and not all(isinstance(x, str) and x.strip() for x in v):
                rel.erro(A, cam + "." + n, "deve ser lista de textos")
            elif v and n == "sfx":
                v_sfx(rel, A, cam, v, p.get("transicao_saida"))
            elif v and n == "vfx":
                usa_vfx = True
                v_vfx(rel, A, cam, v, vfx)
        campo(rel, A, p, cam, "transicao_saida", "str", obrig=False, nulo=True, enum=TRANSICOES)
        cm = p.get("camera")
        if cm is not None:
            if not isinstance(cm, dict):
                rel.erro(A, cam + ".camera", "deve ser objeto")
            else:
                campo(rel, A, cm, cam + ".camera", "enquadramento", "str", enum=ENQUADRAMENTOS)
                campo(rel, A, cm, cam + ".camera", "movimento", "str", enum=MOVIMENTOS)
        elif rota in ("codigo", "ia"):
            rel.erro(A, cam + ".camera", "rota %s precisa de camera {enquadramento, movimento}" % rota)
        pl = campo(rel, A, p, cam, "personagens", "list", obrig=False, nulo=True)
        for j, pp in enumerate(pl or []):
            c2 = "%s.personagens[%d]" % (cam, j)
            if not isinstance(pp, dict):
                rel.erro(A, c2, "deve ser objeto")
                continue
            ppid = campo(rel, A, pp, c2, "id", "str")
            if ppid and pers is not None and ppid not in pers:
                rel.erro(A, c2 + ".id", "personagem %r não existe no roteiro" % ppid)
            if rota != "codigo":
                campo(rel, A, pp, c2, "acao", "str", obrig=False)
        if rota == "codigo":
            v_personagens_codigo(rel, A, cam, pl, elenco)
        # exigências por rota
        v_midia(rel, A, cam, p, rota, d, edl)
        if p.get("midia") == MIDIA_EDL:
            n_edl += 1
            if i:
                rel.erro(A, cam + ".midia", "o plano com midia %s tem que ser o 1º (a voz editada começa no frame 0)" % MIDIA_EDL)
        if rota in ("codigo", "ia") and not p.get("cenario"):
            rel.erro(A, cam + ".cenario", "rota %s precisa de cenario" % rota)
        if rota == "motion" and not tt and not fl:
            rel.aviso(A, cam, "plano motion sem texto_tela nem fala: o que aparece?")
        if rota == "codigo" and brief and brief.get("caminho") not in (None, "3d"):
            rel.aviso(A, cam + ".rota", "rota codigo (3D) em projeto de caminho %s" % brief.get("caminho"))
    if n_edl > 1:
        rel.aviso(A, "planos", "%d planos com midia %s: a timeline inteira se repetiria" % (n_edl, MIDIA_EDL))
    if brief and brief.get("caminho") == "vfx" and not usa_vfx:
        rel.aviso(A, "planos", "caminho vfx sem nenhum plano com campo vfx: qual efeito?")
    # relações entre planos
    pls = [p for p in (planos or []) if isinstance(p, dict)]
    for a, b2 in zip(pls, pls[1:]):
        if isinstance(a.get("inicio_frame"), int) and isinstance(a.get("duracao_frames"), int) and isinstance(b2.get("inicio_frame"), int):
            if a["inicio_frame"] + a["duracao_frames"] != b2["inicio_frame"]:
                rel.erro(A, "planos(%s→%s)" % (a.get("id"), b2.get("id")), "plano deve terminar onde o próximo começa (frames não batem)")
    if falas:
        for fid in falas:
            if fid not in usadas:
                rel.erro(A, "falas", "fala %s do roteiro não é usada em nenhum plano" % fid)
    if brief and brief.get("duracao_alvo_s") and total:
        alvo = brief["duracao_alvo_s"]
        if abs(total - alvo) / float(alvo) > TOL_DURACAO:
            rel.erro(A, "planos", "soma das durações %.1f s fora de ±%d%% da duracao_alvo_s %s s" % (total, TOL_DURACAO * 100, alvo))
    if pls:
        primeiro = pls[0]
        d0 = dur_plano(primeiro)
        grav = primeiro.get("midia") == MIDIA_EDL     # fala gravada vive no edl.json
        if not primeiro.get("falas") and not primeiro.get("texto_tela") and not grav:
            rel.aviso(A, "planos[0]", "plano de abertura sem fala nem texto: onde está o gancho?")
        if d0 and d0 > 4.0 and not grav:
            rel.aviso(A, "planos[0]", "gancho de %.1f s: o 1º plano deve trocar em até ~4 s" % d0)
        if falas and primeiro.get("falas") and primeiro["falas"][0] in falas:
            frase = re.split(r"(?<=[.!?])\s+", falas[primeiro["falas"][0]].get("texto", "").strip())[0]
            if palavras(frase) > MAX_PALAVRAS_GANCHO:
                rel.aviso(A, "falas", "1ª frase do gancho tem %d palavras (>%d): encurte" % (palavras(frase), MAX_PALAVRAS_GANCHO))
        cta = (brief or {}).get("cta") or ""
        chaves = [x.lower() for x in re.findall(r"\w+", cta) if len(x) >= 4]
        if chaves:
            fim = " ".join(((x.get("texto_tela") or "") + " " + " ".join(falas[f].get("texto", "") for f in x.get("falas", []) if falas and f in falas)) for x in pls[-2:]).lower()
            if not any(k in fim for k in chaves):
                rel.aviso(A, "planos[-1]", "o CTA do brief (%r) não aparece nos 2 últimos planos" % cta)
    return {"total": total, "rotas": rotas}


def v_custo(rel, c, brief, info):
    A = "custo"
    if not isinstance(c, dict):
        rel.erro(A, "", "o arquivo deve ser um objeto JSON")
        return
    campo(rel, A, c, "", "moeda", "str")
    est = campo(rel, A, c, "", "total_estimado", "num")
    real = campo(rel, A, c, "", "total_real", "num")
    conf = campo(rel, A, c, "", "conferido_em", "str")
    for velho in ("total", "estimativa"):
        if velho in c:
            rel.erro(A, velho, "campo do formato antigo: use itens[].real, total_estimado e total_real")
    if conf:
        try:
            dt = datetime.strptime(conf, "%Y-%m-%d").date()
            if (date.today() - dt).days > 30:
                rel.aviso(A, "conferido_em", "preços conferidos há mais de 30 dias: reconfira com o script de custo da skill do serviço")
        except ValueError:
            rel.erro(A, "conferido_em", "use AAAA-MM-DD")
    itens = campo(rel, A, c, "", "itens", "list")
    soma = {False: 0.0, True: 0.0}
    etapas = set()
    for i, it in enumerate(itens or []):
        cam = "itens[%d]" % i
        if not isinstance(it, dict):
            rel.erro(A, cam, "deve ser objeto")
            continue
        etapas.add(campo(rel, A, it, cam, "etapa", "str"))
        campo(rel, A, it, cam, "servico", "str")
        q = campo(rel, A, it, cam, "quantidade", "num")
        campo(rel, A, it, cam, "unidade", "str")
        pu = campo(rel, A, it, cam, "preco_unit", "num")
        t = campo(rel, A, it, cam, "total", "num")
        r = campo(rel, A, it, cam, "real", "bool")
        if t is not None and r is not None:
            soma[r] += t
        if t is not None and q is not None and pu is not None and abs(q * pu - t) > 0.011:
            rel.erro(A, cam + ".total", "total %.3f != quantidade x preco_unit (%.3f)" % (t, q * pu))
    if itens is not None:
        for nome, v, r in (("total_estimado", est, False), ("total_real", real, True)):
            if v is not None and abs(v - soma[r]) > 0.011:
                rel.erro(A, nome, "%s %.3f != soma dos itens com real=%s (%.3f)" % (nome, v, str(r).lower(), soma[r]))
    if est is not None and real is not None and real > LIMITE_REAL * est + 1e-9:
        rel.aviso(A, "total_real", "gasto real %.2f passa de %.1fx o estimado (%.2f): pare e pergunte ao usuário" % (real, LIMITE_REAL, est))
    orc = (brief or {}).get("orcamento_usd")
    if est is not None and orc is not None and est > orc + 1e-9:
        rel.erro(A, "total_estimado", "custo %.2f acima do orçamento_usd %s do brief: troque rotas pagas por grátis ou peça aprovação" % (est, orc))
    if info and "ia" in info.get("rotas", ()) and "video-ia" not in etapas:
        rel.aviso(A, "itens", "há plano rota ia mas nenhum item da etapa video-ia")


def v_elenco(rel, e, pers_roteiro=None):
    """elenco/elenco.json: por personagem, sem `rota` (a rota é do plano)."""
    A = "elenco"
    if not isinstance(e, dict):
        rel.erro(A, "", "o arquivo deve ser um objeto JSON")
        return
    ids = set()
    for i, p in enumerate(campo(rel, A, e, "", "personagens", "list") or []):
        cam = "personagens[%d]" % i
        if not isinstance(p, dict):
            rel.erro(A, cam, "deve ser objeto")
            continue
        pid = campo(rel, A, p, cam, "id", "str")
        if pid in ids:
            rel.erro(A, cam + ".id", "id repetido: %s" % pid)
        ids.add(pid)
        if "rota" in p:
            rel.erro(A, cam + ".rota", "campo removido: a rota é do plano do shotlist, não do personagem")
        # 3D (modelo/formato/boca) é opcional: personagem só de planos `ia` tem apenas id e referencia
        tem3d = "modelo" in p or "formato" in p
        campo(rel, A, p, cam, "referencia", "str", obrig=not tem3d, nulo=True)
        if tem3d:
            campo(rel, A, p, cam, "formato", "str", enum=FORMATOS_ELENCO)
            campo(rel, A, p, cam, "modelo", "str")
            campo(rel, A, p, cam, "boca", "str", enum=BOCAS)
            campo(rel, A, p, cam, "animacoes", "dict", obrig=False, nulo=True)
            campo(rel, A, p, cam, "boca_alvo", "str", obrig=False, nulo=True)
    for pid in sorted(pers_roteiro or ()):
        if pid not in ids:
            rel.aviso(A, "personagens", "personagem %r do roteiro não está no elenco.json" % pid)


def validar_docs(docs, so=None, wps=2.5):
    """docs: {nome: (obj, erro)}. Valida os de `so` (padrão: brief, roteiro, shotlist, custo se couber)."""
    rel = Rel()
    so = so or ARQS
    obj = {}
    for n in ARQS + ("edl",):
        o, e = docs.get(n, (None, "arquivo não encontrado"))
        obj[n] = o
        if n in so and e and not (n in OPCIONAIS and "não encontrado" in e):
            rel.erro(n, "", e)
            obj[n] = None
    brief, roteiro, shot = obj["brief"], obj["roteiro"], obj["shotlist"]
    if "brief" in so and brief is not None:
        v_brief(rel, brief)
    pers, falas = None, None
    if "roteiro" in so and roteiro is not None:
        pers, falas = v_roteiro(rel, roteiro, brief if isinstance(brief, dict) else None)
    elif isinstance(roteiro, dict):
        pers = {p.get("id"): p for p in roteiro.get("personagens", []) if isinstance(p, dict)}
        falas = {f.get("id"): f for f in roteiro.get("falas", []) if isinstance(f, dict)}
    b = brief if isinstance(brief, dict) else None
    info = None
    if "shotlist" in so and shot is not None:
        info = v_shotlist(rel, shot, b, pers, falas, wps, obj["edl"] if isinstance(obj["edl"], dict) else None,
                          obj["elenco"] if isinstance(obj["elenco"], dict) else None, docs.get("_vfx"))
    elif isinstance(shot, dict):
        info = {"rotas": set(p.get("rota") for p in shot.get("planos", []) if isinstance(p, dict))}
    if "elenco" in so and obj["elenco"] is not None:
        v_elenco(rel, obj["elenco"], [k for k in (pers or {}) if k])
    pago = bool(info) and "ia" in info.get("rotas", ())
    if "custo" in so:
        if obj["custo"] is not None:
            v_custo(rel, obj["custo"], b, info)
        elif pago:
            rel.erro("custo", "", "há plano rota ia: crie plano/custo.json (itens com os scripts de custo: ver references/rotas.md)")
    if pago and b and b.get("orcamento_usd") == 0:
        rel.erro("brief", "orcamento_usd", "orçamento 0 = só rota grátis, mas há plano rota ia no shotlist")
    return rel


def carregar_pasta(pasta):
    """pasta = plano/. O elenco fica em ../elenco/elenco.json (ou ao lado, nos exemplos)."""
    docs = {}
    for n in ARQS + ("edl",):
        docs[n] = carregar(os.path.join(pasta, n + ".json"))
    if docs["elenco"][0] is None:
        docs["elenco"] = carregar(os.path.join(pasta, "..", "elenco", "elenco.json"))
    docs["_vfx"] = nomes_vfx(pasta)
    return docs


def imprimir(rel, so=None):
    for nivel, arq, cam, msg in rel.itens:
        print("%s [%s] %s%s" % (nivel, arq, (cam + ": ") if cam else "", msg))
    print("%s: %d erro(s), %d aviso(s)" % ("REPROVADO" if rel.erros else "OK", len(rel.erros), len(rel.avisos)))


def aplicar(docs, mud):
    """Aplica uma mudança do teste: {arquivo, caminho, valor | remover | apagar | bruto}."""
    n = mud["arquivo"]
    if mud.get("apagar"):
        docs[n] = (None, "arquivo não encontrado")
        return
    if "bruto" in mud:
        try:
            json.loads(mud["bruto"])
            docs[n] = (json.loads(mud["bruto"]), None)
        except ValueError as e:
            docs[n] = (None, "JSON inválido (%s)" % e)
        return
    obj = docs[n][0]
    toks = mud["caminho"].split(".")
    for t in toks[:-1]:
        obj = obj[int(t)] if isinstance(obj, list) else obj[t]
    ult = toks[-1]
    chave = int(ult) if isinstance(obj, list) else ult
    if mud.get("remover"):
        del obj[chave]
    else:
        obj[chave] = mud["valor"]


def autoteste(raiz):
    ex = os.path.join(raiz, "assets", "exemplos")
    falhas, total = 0, 0
    bases = {}
    for nome in sorted(os.listdir(ex)):
        d = os.path.join(ex, nome)
        if nome.startswith("valido") and os.path.isdir(d):
            bases[nome] = carregar_pasta(d)
            rel = validar_docs(bases[nome])
            total += 1
            ok = not rel.erros
            print("%s  %s (esperado: passa)" % ("ok " if ok else "FALHOU", nome))
            if not ok:
                falhas += 1
                imprimir(rel)
    for pasta in ("invalido", "variacao"):      # variacao: esperado null = deve passar sem erro
        dd = os.path.join(ex, pasta)
        for nome in sorted(os.listdir(dd)) if os.path.isdir(dd) else []:
            if not nome.endswith(".json"):
                continue
            caso, _ = carregar(os.path.join(dd, nome))
            docs = copy.deepcopy(bases[caso["base"]])
            for m in caso["mudancas"]:
                aplicar(docs, m)
            rel = validar_docs(docs)
            total += 1
            esp = caso["esperado"]
            if esp is None:
                achou = not rel.erros
            else:
                achou = any(esp.lower() in i[3].lower() or esp.lower() in i[2].lower() for i in rel.erros)
            print("%s  %s (esperado: %s)" % ("ok " if achou else "FALHOU", nome[:-5], "passa" if esp is None else "erro com %r" % esp))
            if not achou:
                falhas += 1
                imprimir(rel)
    print("%d caso(s), %d falha(s)" % (total, falhas))
    return 1 if falhas else 0


def main():
    ap = argparse.ArgumentParser(description="Valida brief/roteiro/shotlist/custo/elenco contra o contrato do projeto de vídeo.")
    ap.add_argument("pasta", nargs="?", help="projeto (usa pasta/plano) ou a própria pasta plano/; padrão: ./plano")
    ap.add_argument("--so", help="lista separada por vírgula: brief,roteiro,shotlist,custo,elenco")
    ap.add_argument("--wps", type=float, default=2.5, help="palavras por segundo da fala (padrão 2,5)")
    ap.add_argument("--autoteste", action="store_true", help="roda os exemplos de assets/exemplos/")
    a = ap.parse_args()
    if a.autoteste:
        sys.exit(autoteste(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    pasta = a.pasta or ("plano" if os.path.isdir("plano") else ".")
    if os.path.isdir(os.path.join(pasta, "plano")):
        pasta = os.path.join(pasta, "plano")
    so = tuple(x.strip() for x in a.so.split(",")) if a.so else None
    if so and any(x not in ARQS for x in so):
        ap.error("--so aceita: " + ", ".join(ARQS))
    rel = validar_docs(carregar_pasta(pasta), so, a.wps)
    imprimir(rel)
    sys.exit(1 if rel.erros else 0)


if __name__ == "__main__":
    main()
