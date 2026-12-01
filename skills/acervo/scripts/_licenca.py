"""_licenca.py: normaliza licença de qualquer fonte, decide se pode usar e grava licencas.md (idempotente)."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

# família -> (nome legível, comercial_ok, atribuição, nota)
FAMILIAS = {
    "CC0": ("CC0 1.0", True, "nao", ""),
    "PDM": ("Domínio público", True, "nao", ""),
    "BY": ("CC BY", True, "obrigatoria", ""),
    "BY-SA": ("CC BY-SA", True, "obrigatoria", "share-alike: obra derivada herda a licença; prefira outra se houver"),
    "BY-NC": ("CC BY-NC", False, "obrigatoria", "uso não comercial"),
    "BY-ND": ("CC BY-ND", False, "obrigatoria", "sem adaptação (corte, cor, recorte)"),
    "BY-NC-SA": ("CC BY-NC-SA", False, "obrigatoria", "uso não comercial"),
    "BY-NC-ND": ("CC BY-NC-ND", False, "obrigatoria", "uso não comercial e sem adaptação"),
    "PEXELS": ("Pexels License", True, "nao", ""),
    "PIXABAY": ("Pixabay Content License", True, "nao", ""),
    "UNSPLASH": ("Unsplash License", True, "obrigatoria", "diretriz da API: crédito ao fotógrafo e à Unsplash"),
    "LOTTIE": ("Lottie Simple License", True, "nao", ""),
    "OFL": ("SIL OFL 1.1", True, "aviso", "manter o texto da licença se redistribuir a fonte; não vender a fonte isolada"),
    "APACHE": ("Apache 2.0", True, "aviso", "manter aviso de licença se redistribuir o arquivo"),
    "MIT": ("MIT", True, "aviso", "manter aviso de copyright se redistribuir o arquivo"),
    "ISC": ("ISC", True, "aviso", "manter aviso de copyright se redistribuir o arquivo"),
    "BSD": ("BSD", True, "aviso", "manter aviso de copyright se redistribuir o arquivo"),
    "GFONTS": ("Google Fonts (livre: OFL, Apache ou UFL)", True, "aviso", "manter o texto da licença se redistribuir a fonte"),
    "GPL": ("GPL", False, "obrigatoria", "copyleft forte: não use em entrega fechada"),
    "SAMPLING": ("Sampling+", False, "obrigatoria", "proíbe uso em publicidade"),
    "EDITORIAL": ("Somente editorial", False, "nao", "uso editorial: proibido em peça comercial"),
    "RESERVADO": ("Todos os direitos reservados", False, "nao", ""),
    "DESCONHECIDA": ("Licença não reconhecida", False, "nao", "sem licença clara, não use"),
}
MODOS = {"comercial": {"CC0", "PDM", "BY", "BY-SA", "PEXELS", "PIXABAY", "UNSPLASH", "LOTTIE", "OFL", "APACHE", "MIT",
                       "ISC", "BSD", "GFONTS"},
         "cc0": {"CC0", "PDM"}}


def _cc(txt: str):
    """Extrai (família, versão) de texto/URL do Creative Commons; None se não for CC."""
    t = txt.lower().replace("_", "-")
    m = re.search(r"creativecommons\.org/licenses/([a-z\-]+)/([\d.]+)", t)
    if m:
        return m.group(1).upper(), m.group(2)
    if re.search(r"creativecommons\.org/publicdomain/zero|\bcc0\b|\bcc[ -]?zero\b|creative commons 0|zero.*universal", t):
        return "CC0", "1.0"
    if re.search(r"publicdomain/mark|public domain mark|\bpdm\b", t):
        return "PDM", ""
    ver = (re.search(r"(\d\.\d)", t) or [None, ""])[1]
    m = re.match(r"^(by(?:-(?:nc|sa|nd))*)(?:-[\d.]+)?$", t)  # 'by-sa' puro (Openverse)
    if m:
        return m.group(1).upper(), ver
    m = re.search(r"\bcc[ -]?(by(?:[ -](?:nc|sa|nd))*)", t)
    if m:
        return re.sub(r"[ ]", "-", m.group(1)).upper(), ver
    if "attribution" in t or "atribui" in t:  # 'Attribution (3.0)', 'Attribution-NonCommercial'
        fam = "BY"
        if re.search(r"non-?commercial|\bnc\b", t):
            fam += "-NC"
        if re.search(r"share-?alike|\bsa\b", t):
            fam += "-SA"
        if re.search(r"no-?deriv|\bnd\b", t):
            fam += "-ND"
        return fam, ver
    return None


def normalizar(bruto, versao: str = "") -> dict:
    """Texto/URL da fonte -> {familia, codigo, nome, comercial, atribuicao, nota, bloqueio}."""
    t = str(bruto or "").strip()
    low = t.lower()
    fam = ver = None
    if re.search(r"sampling", low):
        fam = "SAMPLING"
    elif re.search(r"editorial", low):
        fam = "EDITORIAL"
    else:
        cc = _cc(t)
        if cc and cc[0] in FAMILIAS:
            fam, ver = cc
        elif cc:  # combinação rara (ex.: BY-SA-NC): mantém a mais restritiva
            fam = "BY-NC-SA" if "NC" in cc[0] else "BY-SA"
            ver = cc[1]
    if fam is None:
        if "pexels" in low:
            fam = "PEXELS"
        elif "pixabay" in low:
            fam = "PIXABAY"
        elif "unsplash" in low:
            fam = "UNSPLASH"
        elif "lottie" in low:
            fam = "LOTTIE"
        elif re.search(r"\bofl\b|open font|sil open", low):
            fam = "OFL"
        elif "apache" in low:
            fam = "APACHE"
        elif re.search(r"\bmit\b", low):
            fam = "MIT"
        elif re.search(r"\bisc\b", low):
            fam = "ISC"
        elif re.search(r"\bbsd|zlib", low):
            fam = "BSD"
        elif "google fonts" in low or re.search(r"\bufl\b|ubuntu font", low):
            fam = "GFONTS"
        elif re.search(r"unlicense|public domain|dom[ií]nio p[uú]blico|no known copyright|\bpd\b|no restrictions", low):
            fam = "PDM"
        elif re.search(r"gpl|gnu general|gfdl", low):
            fam = "GPL"
        elif re.search(r"all rights reserved|todos os direitos|copyright", low):
            fam = "RESERVADO"
        else:
            fam = "DESCONHECIDA"
    nome, ok, atr, nota = FAMILIAS[fam]
    ver = ver or versao or ""
    codigo = fam + ("-" + ver if ver and fam.startswith(("BY", "CC0")) else "")
    legivel = nome + (" " + ver if ver and fam.startswith("BY") else "")
    bloqueio = "" if ok else ("%s%s" % (nome, (": " + nota) if nota else ""))
    return {"familia": fam, "codigo": codigo, "nome": legivel, "comercial": ok, "atribuicao": atr,
            "nota": nota, "bloqueio": bloqueio, "bruto": t[:80]}


def permitido(lic: dict, modo: str = "comercial"):
    """(ok, motivo). modo: comercial (padrão) | cc0."""
    if lic["familia"] in MODOS.get(modo, MODOS["comercial"]):
        return True, ""
    if modo == "cc0":
        return False, "só CC0/domínio público no modo cc0 (é %s)" % lic["nome"]
    return False, lic["bloqueio"] or "licença não permite uso comercial"


def rotulo(lic: dict) -> str:
    """Curto para listagem: CC0, CC BY 4.0*, Pexels License. '*' = crédito obrigatório."""
    return lic["nome"] + ("*" if lic["atribuicao"] == "obrigatoria" else "")


def texto_licenca(lic: dict) -> str:
    return lic["nome"] + (" [atribuição obrigatória]" if lic["atribuicao"] == "obrigatoria" else "")


def linha(caminho: str, lic: dict, url: str, autor: str = "", extra: str = "") -> str:
    a = " (%s)" % autor.replace("\n", " ")[:80] if autor else ""
    e = " %s" % extra if extra else ""
    return "- %s: %s — %s%s%s" % (caminho, texto_licenca(lic), url, a, e)


def gravar_linha(projeto: Path, caminho: str, nova: str) -> str:
    """licencas.md na raiz do projeto: uma linha por caminho; mesma linha não duplica. Devolve 'nova'|'igual'|'atualizada'."""
    f = Path(projeto) / "licencas.md"
    linhas = [x for x in f.read_text(encoding="utf-8").split("\n") if x.strip()] if f.exists() else []
    i = next((k for k, x in enumerate(linhas) if x.startswith("- %s:" % caminho)), -1)
    if i >= 0 and linhas[i] == nova:
        return "igual"
    estado = "atualizada" if i >= 0 else "nova"
    if i >= 0:
        linhas[i] = nova
    else:
        linhas.append(nova)
    f.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return estado


def remover_linha(projeto: Path, caminho: str):
    f = Path(projeto) / "licencas.md"
    if f.exists():
        resto = [x for x in f.read_text(encoding="utf-8").split("\n") if x.strip() and not x.startswith("- %s:" % caminho)]
        f.write_text("\n".join(resto) + ("\n" if resto else ""), encoding="utf-8")


def indice(projeto: Path) -> dict:
    f = Path(projeto) / "acervo" / "_fontes.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def gravar_indice(projeto: Path, idx: dict):
    f = Path(projeto) / "acervo" / "_fontes.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(idx, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def arquivar_trilha(projeto: Path) -> list:
    """Fonte única da troca de trilha (acervo --como trilha e video-audio/musica.py): a atual audio/trilha.* vai para
    audio/trilhas/vNN.<ext> (NN = maior + 1: nunca sobrescreve) levando junto a linha de licencas.md, a entrada do
    _fontes.json (marcada "arquivada": sai dos créditos) e o audio/trilha.json da IA. Devolve os caminhos novos."""
    proj = Path(projeto)
    audio, pasta = proj / "audio", proj / "audio" / "trilhas"
    atuais = sorted(p for p in audio.glob("trilha.*") if p.stem == "trilha" and p.suffix != ".json")
    if not atuais:
        return []
    pasta.mkdir(parents=True, exist_ok=True)
    n = max([int(m.group(1)) for m in (re.match(r"v(\d+)\.", x.name) for x in pasta.iterdir()) if m], default=0) + 1
    idx, lic = indice(proj), proj / "licencas.md"
    linhas = lic.read_text(encoding="utf-8").splitlines(keepends=True) if lic.exists() else []
    novos = []
    for p in atuais:
        destino = pasta / ("v%02d%s" % (n, p.suffix))
        p.replace(destino)
        velho, novo = "- audio/%s:" % p.name, destino.relative_to(proj).as_posix()
        linhas = ["- %s:%s" % (novo, l[len(velho):]) if l.startswith(velho) else l for l in linhas]
        if "audio/" + p.name in idx:
            idx[novo] = dict(idx.pop("audio/" + p.name), como="arquivada")
        novos.append(novo)
    if (audio / "trilha.json").exists():
        (audio / "trilha.json").replace(pasta / ("v%02d.json" % n))
    if linhas:
        lic.write_text("".join(linhas), encoding="utf-8")
    if idx:
        gravar_indice(proj, idx)
    return novos


def creditos(projeto: Path) -> list:
    """Linhas de crédito para entrega.md e legenda do post: só o que exige atribuição e está em uso."""
    saida = []
    for caminho, d in sorted(indice(projeto).items()):
        if d.get("como") == "arquivada":
            continue
        if d.get("atribuicao") == "obrigatoria" and (Path(projeto) / caminho.rstrip("/")).exists():  # arquivo apagado não gera crédito
            saida.append('"%s" por %s — %s — %s' % (d.get("titulo") or caminho, d.get("autor") or "autor desconhecido",
                                                    d.get("licenca"), d.get("url")))
    return saida


def hoje() -> str:
    return date.today().isoformat()
