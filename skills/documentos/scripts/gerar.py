#!/usr/bin/env python3
"""Gera documento comercial (PDF + HTML fonte + JSON) a partir de um JSON, com a marca do estúdio.

Tipos: proposta, orcamento, contrato, recibo, apresentacao, onepager (campos: references/dados.md).

Exemplos:
  python3 gerar.py orcamento.json --projeto .                  # numera sozinho: ORC-AAAA-NNN_v01
  python3 gerar.py orcamento.json --projeto . --tokens design/gerado/tokens.css
  python3 gerar.py ORC-2026-001_v01.json --projeto .           # mesmo numero no JSON = próxima versão (_v02)
  python3 gerar.py contrato.json --projeto . --rascunho         # permite dado legal faltando ([A PREENCHER])
  python3 gerar.py orcamento.json --so-calculo                  # só confere os totais, não gera nada
Saída: <projeto>/documentos/<tipo>/<numero>_vNN.{pdf,html,json}. Nunca sobrescreve: arquivo existente → versão nova.
Tokens: --tokens (tokens.json ou tokens.css) > <projeto>/design/gerado/tokens.css > marca do cliente ativo no estúdio.
Emissor: campos do JSON sobre a marca do cliente ativo (nome, documento, endereco, email, telefone, pix, logo).
Chrome/Edge/Chromium precisa estar instalado (variável CHROME_PATH aponta outro). Só biblioteca padrão, Python 3.9+.
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import calculo as C
import modelo as M

AQUI = Path(__file__).resolve().parent
SKILL = AQUI.parent
ASSETS = SKILL / "assets"
SKILLS = SKILL.parent
PREFIXO = {"orcamento": "ORC", "proposta": "PRO", "contrato": "CTR", "recibo": "REC",
           "apresentacao": "APR", "onepager": "OPG"}
CAMPOS_EMISSOR = ["nome", "documento", "endereco", "email", "telefone", "site", "pix", "logo", "responsavel"]
# Dado legal que o contrato e o recibo não aceitam faltando (nunca inventar): (caminho, rótulo)
OBRIGATORIOS = {
    "contrato": [("emissor.nome", "nome da contratada"), ("emissor.documento", "CNPJ/CPF da contratada"),
                 ("emissor.endereco", "endereço da contratada"), ("cliente.nome", "nome do contratante"),
                 ("cliente.documento", "CNPJ/CPF do contratante"), ("cliente.endereco", "endereço do contratante"),
                 ("objeto", "objeto do contrato"), ("prazo", "prazo do serviço"), ("valor ou itens", "valor do serviço"),
                 ("rescisao_aviso_dias", "aviso prévio de rescisão (dias)"), ("foro.cidade", "cidade do foro"),
                 ("foro.uf", "UF do foro")],
    "recibo": [("emissor.nome", "nome de quem recebeu"), ("emissor.documento", "CNPJ/CPF de quem recebeu"),
               ("cliente.nome", "nome de quem pagou"), ("referente", "referente a"), ("valor", "valor")],
    "orcamento": [("emissor.nome", "nome do emissor"), ("cliente.nome", "nome do cliente")],
    "proposta": [("emissor.nome", "nome do emissor"), ("cliente.nome", "nome do cliente")],
    "apresentacao": [("emissor.nome", "nome do emissor"), ("slides", "slides")],
    "onepager": [("emissor.nome", "nome do emissor"), ("titulo", "título")],
}


class Erro(Exception):
    pass


# ---------- estúdio e tokens ----------

def dir_estudio() -> Path:
    return Path(os.environ.get("ESTUDIO_DIR") or Path.home() / ".config" / "estudio")


def cliente_ativo() -> str:
    arq = dir_estudio() / "ativo.txt"
    return arq.read_text(encoding="utf-8").strip() if arq.is_file() else ""


def marca_do_estudio() -> tuple:
    """(campos da marca.md do cliente ativo, pasta do cliente) ou ({}, None)."""
    slug = cliente_ativo()
    arq = dir_estudio() / "clientes" / slug / "marca.md"
    if not slug or not arq.is_file():
        return {}, None
    campos = {}
    for l in arq.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^- ([\w.-]+):\s*(.*)$", l)
        if m and m.group(2).strip():
            campos[m.group(1)] = m.group(2).strip()
    return campos, arq.parent


def achar_tokens(arg, projeto: Path, pasta_cliente, tmp: Path):
    """Devolve (texto do tokens.css, texto do fontes.css, origem) ou ('', '', None)."""
    cand = [Path(arg)] if arg else [projeto / "design" / "gerado" / "tokens.css"]
    if not arg and pasta_cliente and (pasta_cliente / "marca" / "tokens.json").is_file():
        cand.append(pasta_cliente / "marca" / "tokens.json")
    for p in cand:
        p = p / "tokens.css" if p.is_dir() else p
        if p.suffix == ".json" and p.is_file():
            r = subprocess.run([sys.executable, str(SKILLS / "design" / "scripts" / "tokens.py"), str(p),
                                "--saida", str(tmp)], capture_output=True, text=True)
            if r.returncode not in (0, 1) or not (tmp / "tokens.css").is_file():
                raise Erro("tokens.py falhou em %s: %s" % (p, r.stderr.strip() or r.stdout.strip()))
            p = tmp / "tokens.css"
        if p.suffix == ".css" and p.is_file():
            f = p.parent / "fontes.css"
            return p.read_text(encoding="utf-8"), f.read_text(encoding="utf-8") if f.is_file() else "", str(p)
    if arg:
        raise Erro("tokens não encontrados: %s" % arg)
    return "", "", None


def links_fonte(fontes_css: str) -> str:
    """URL do Google Fonts do fontes.css → <link> (o @import não vale depois de outras regras)."""
    m = re.search(r"@import url\(['\"]?([^'\")]+)", fontes_css)
    return ('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            '<link rel="stylesheet" href="%s">' % m.group(1).replace("&", "&amp;")) if m else ""


def logo_uri(caminho, bases: list) -> str:
    if not caminho:
        return ""
    for b in bases + [Path()]:
        p = Path(caminho) if Path(caminho).is_absolute() else (b / caminho if b else Path(caminho))
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif"):
            tipo = mimetypes.guess_type(p.name)[0] or "image/png"
            return "data:%s;base64,%s" % (tipo, base64.b64encode(p.read_bytes()).decode())
    return ""


# ---------- Chrome ----------

def achar_chrome() -> str:
    env = os.environ.get("CHROME_PATH")
    if env and Path(env).exists():
        return env
    fixos = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            fixos += [base + r"\Google\Chrome\Application\chrome.exe",
                      base + r"\Microsoft\Edge\Application\msedge.exe"]
    for p in fixos:
        if Path(p).exists():
            return p
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(nome):
            return shutil.which(nome)
    raise Erro("Chrome/Edge/Chromium não encontrado: instale um ou aponte CHROME_PATH")


def html_para_pdf(html_arq: Path, pdf_arq: Path) -> None:
    perfil = tempfile.mkdtemp(prefix="atlas-docs-")
    try:
        cmd = [achar_chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
               "--hide-scrollbars", "--virtual-time-budget=8000", "--user-data-dir=" + perfil,
               "--print-to-pdf=" + str(pdf_arq), html_arq.resolve().as_uri()]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if not pdf_arq.is_file() or pdf_arq.stat().st_size < 1000:
            raise Erro("Chrome não gerou o PDF: %s" % (r.stderr.strip()[-400:] or "sem saída"))
    finally:
        shutil.rmtree(perfil, ignore_errors=True)


# ---------- dados ----------

def pegar(d: dict, caminho: str):
    for p in caminho.split("."):
        d = d.get(p) if isinstance(d, dict) else None
    return d


def por(d: dict, caminho: str, valor) -> None:
    ps = caminho.split(".")
    for p in ps[:-1]:
        d = d.setdefault(p, {})
    d[ps[-1]] = valor


def com_paragrafos(x):
    """Cada texto 'k' ganha 'k_p' (HTML em parágrafos) para os modelos."""
    if isinstance(x, dict):
        novo = {k: com_paragrafos(v) for k, v in x.items()}
        novo.update({k + "_p": M.paragrafos(v) for k, v in x.items() if isinstance(v, str) and k != "tipo"})
        return novo
    return [com_paragrafos(i) for i in x] if isinstance(x, list) else x


def revisar_slides(slides: list, avisos: list) -> list:
    """1 ideia por slide: avisa excesso de pontos/palavras e marca o tipo (t_<tipo>) para o modelo."""
    out = []
    for i, s in enumerate(slides, 1):
        s = dict(s)
        tipo = s.get("tipo") or ("capa" if i == 1 else "pontos")
        s["tipo"], s["t_" + tipo.replace("-", "_")], s["n"] = tipo, True, i
        pontos = s.get("pontos") or []
        if len(pontos) > 4:
            avisos.append("slide %d: %d pontos (ideal até 4; divida o slide)" % (i, len(pontos)))
        for p in pontos:
            if len(str(p).split()) > 14:
                avisos.append("slide %d: ponto longo demais (%d palavras; ideal até 14)" % (i, len(str(p).split())))
        out.append(s)
    return out


def preparar(dados: dict, tipo: str, base: Path, rascunho: bool = False) -> dict:
    """Mistura emissor (estúdio + JSON), valida dado legal, calcula e devolve o contexto do modelo."""
    marca, pasta_cli = marca_do_estudio()
    d = json.loads(json.dumps(dados))
    em = {k: marca[k] for k in CAMPOS_EMISSOR if k in marca}
    em.update({k: v for k, v in (d.get("emissor") or {}).items() if v})
    d["emissor"] = em
    d.setdefault("cliente", {})
    faltando = [r for c, r in OBRIGATORIOS[tipo] if ausente(d, c)]
    if faltando and not rascunho:
        raise Erro("faltam dados (nunca invento dado legal; pergunte ao usuário e grave a marca com "
                   "'estudio.py cliente marca <slug> <campo> <valor>' ou preencha o JSON): " + "; ".join(faltando)
                   + ". Para rascunho, use --rascunho.")
    for c, r in OBRIGATORIOS[tipo]:
        if ausente(d, c) and " " not in c and c != "valor":
            por(d, c, "[A PREENCHER]")
    avisos = []
    emissao = C.ler_data(d.get("emissao") or os.environ.get("ESTUDIO_HOJE") or date.today())
    d["emissao"], d["emissao_br"], d["emissao_extenso"] = emissao.isoformat(), C.data_br(emissao), C.data_extenso(emissao)
    if d.get("validade_dias"):
        v = C.mais_dias(emissao, d["validade_dias"])
        d["validade_br"], d["validade_extenso"] = C.data_br(v), C.data_extenso(v)
    if tipo in ("orcamento", "proposta") or (tipo in ("contrato", "recibo") and not ausente(d, "valor ou itens")):
        d["calc"] = C.formatar(C.calcular(d))
    if tipo == "apresentacao":
        d["slides"] = revisar_slides(d.get("slides") or [], avisos)
        for s in d["slides"]:
            s["imagem_uri"] = logo_uri(s.get("imagem"), [base])
    if tipo == "contrato":
        ajustar_contrato(d, avisos)
    if tipo == "onepager":
        d["colunas"] = min(4, max(1, len(d.get("beneficios") or [])))
    if d.get("data_pagamento"):
        dp = C.ler_data(d["data_pagamento"])
        d["data_pagamento_br"], d["data_pagamento_extenso"] = C.data_br(dp), C.data_extenso(dp)
    d["logo_uri"] = logo_uri(em.get("logo"), [base] + ([pasta_cli] if pasta_cli else []))
    d["rascunho"], d["avisos"], d["tipo"] = bool(faltando), avisos, tipo
    d["t_" + tipo] = True
    return com_paragrafos(d)


def ajustar_contrato(d: dict, avisos: list) -> None:
    """Padrões do modelo (avisados na saída); o que é decisão das partes já foi exigido em OBRIGATORIOS."""
    d["pi_licenca"] = d.get("propriedade_intelectual") == "licenca"
    for k in ("confidencialidade", "lgpd"):
        d[k] = d.get(k, True) is not False
    if not d.get("prazo_cura_dias"):
        d["prazo_cura_dias"] = 10
        avisos.append("contrato: prazo para corrigir descumprimento assumido em 10 dias (campo prazo_cura_dias)")
    if d.get("inicio"):
        d["inicio_br"] = C.data_br(C.ler_data(d["inicio"]))
    d.setdefault("local_assinatura", (d.get("foro") or {}).get("cidade", ""))
    avisos.append("contrato é modelo: o usuário deve revisar com um advogado antes de assinar")


def ausente(d: dict, caminho: str) -> bool:
    if caminho == "valor ou itens":
        return d.get("valor") is None and not d.get("itens")
    return _vazio(pegar(d, caminho))


def _vazio(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


# ---------- numeração versionada ----------

def _arquivos(dir_tipo: Path, prefixo: str):
    rx = re.compile(r"^(%s-\d{4}-\d{3})_v(\d{2})\." % prefixo)
    for p in dir_tipo.glob("*") if dir_tipo.is_dir() else []:
        m = rx.match(p.name)
        if m:
            yield m.group(1), int(m.group(2))


def proximo_numero(dir_tipo: Path, prefixo: str, ano: int) -> str:
    usados = [int(n.split("-")[2]) for n, _ in _arquivos(dir_tipo, prefixo) if n.split("-")[1] == str(ano)]
    return "%s-%d-%03d" % (prefixo, ano, max(usados, default=0) + 1)


def proxima_versao(dir_tipo: Path, numero: str, prefixo: str) -> int:
    return max([v for n, v in _arquivos(dir_tipo, prefixo) if n == numero], default=0) + 1


def escolher_nome(dir_tipo: Path, numero: str, prefixo: str) -> str:
    """<numero>_vNN livre: nada existente é sobrescrito."""
    v = proxima_versao(dir_tipo, numero, prefixo)
    while any((dir_tipo / ("%s_v%02d.%s" % (numero, v, e))).exists() for e in ("pdf", "html", "json")):
        v += 1
    return "%s_v%02d" % (numero, v)


# ---------- geração ----------

def gerar(dados: dict, tipo: str, projeto: Path, base: Path, tokens=None, rascunho=False, pdf=True) -> dict:
    if tipo not in PREFIXO:
        raise Erro("tipo '%s' desconhecido (use: %s)" % (tipo, ", ".join(PREFIXO)))
    ctx = preparar(dados, tipo, base, rascunho)
    ano = int(ctx["emissao"][:4])
    dir_tipo = projeto / "documentos" / tipo
    numero = ctx.get("numero") or proximo_numero(dir_tipo, PREFIXO[tipo], ano)
    if not re.fullmatch(r"%s-\d{4}-\d{3}" % PREFIXO[tipo], numero):
        raise Erro("numero '%s' fora do padrão %s-AAAA-NNN" % (numero, PREFIXO[tipo]))
    nome = escolher_nome(dir_tipo, numero, PREFIXO[tipo])
    versao = nome.rsplit("_v", 1)[1]
    ctx["numero"], ctx["versao"] = numero, versao
    with tempfile.TemporaryDirectory(prefix="atlas-tk-") as tmp:
        css, fontes, origem = achar_tokens(tokens, projeto, marca_do_estudio()[1], Path(tmp))
    if origem is None:
        ctx["avisos"].append("sem tokens da marca: usei a paleta neutra (rode a skill design e gere os tokens)")
    rod = "%s · v%s · %s" % (numero, versao, ctx["emissor"].get("nome", ""))
    ctx.update({"tokens_css": css, "fontes_link": links_fonte(fontes), "base_css": (ASSETS / "base.css").read_text(
        encoding="utf-8"), "rodape_css": rod.replace("\\", "\\\\").replace('"', '\\"')})
    corpo = M.renderizar((ASSETS / (tipo + ".html")).read_text(encoding="utf-8"), ctx, ASSETS)
    ctx["corpo"] = corpo
    pagina = M.renderizar((ASSETS / "_pagina.html").read_text(encoding="utf-8"), ctx, ASSETS)
    dir_tipo.mkdir(parents=True, exist_ok=True)
    h, j, p = (dir_tipo / (nome + e) for e in (".html", ".json", ".pdf"))
    fonte = dict(dados, numero=numero, emissao=ctx["emissao"], emissor=ctx["emissor"])
    for arq, txt in ((h, pagina), (j, json.dumps(fonte, ensure_ascii=False, indent=2) + "\n")):
        with open(arq, "x", encoding="utf-8") as f:
            f.write(txt)
    if pdf:
        html_para_pdf(h, p)
    return {"numero": numero, "versao": versao, "html": h, "json": j, "pdf": p if pdf else None,
            "avisos": ctx["avisos"], "rascunho": ctx["rascunho"], "total": ctx.get("calc", {}).get("total_fmt")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", help="JSON do documento")
    ap.add_argument("--tipo", help="proposta|orcamento|contrato|recibo|apresentacao|onepager (senão: campo 'tipo')")
    ap.add_argument("--projeto", default=".", help="raiz do projeto: saída em <projeto>/documentos/<tipo>/")
    ap.add_argument("--tokens", help="tokens.json ou tokens.css da marca")
    ap.add_argument("--rascunho", action="store_true", help="aceita dado legal faltando ([A PREENCHER])")
    ap.add_argument("--sem-pdf", action="store_true", help="gera só HTML e JSON")
    ap.add_argument("--so-calculo", action="store_true", help="mostra os totais e sai (não gera arquivo)")
    a = ap.parse_args(argv)
    try:
        entrada = Path(a.entrada)
        dados = json.loads(entrada.read_text(encoding="utf-8"))
        tipo = a.tipo or dados.get("tipo")
        if a.so_calculo:
            C.imprimir(dados)
            return 0
        r = gerar(dados, tipo, Path(a.projeto), entrada.resolve().parent, a.tokens, a.rascunho, not a.sem_pdf)
    except (Erro, C.Erro, M.ErroModelo) as e:
        print("erro: %s" % e, file=sys.stderr)
        return 1
    except (OSError, ValueError) as e:
        print("erro: %s" % e, file=sys.stderr)
        return 1
    print("%s v%s%s" % (r["numero"], r["versao"], " (RASCUNHO: há campos [A PREENCHER])" if r["rascunho"] else ""))
    if r["total"]:
        print("total: %s" % r["total"])
    for k in ("pdf", "html", "json"):
        if r[k]:
            print("%s: %s" % (k, r[k]))
    for av in r["avisos"]:
        print("aviso: %s" % av)
    return 0


if __name__ == "__main__":
    sys.exit(main())
