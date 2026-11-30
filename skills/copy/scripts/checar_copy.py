#!/usr/bin/env python3
"""Checa uma copy em pt-BR: limite por canal, cara de IA, placeholder esquecido e risco legal.

Uso:
  python3 checar_copy.py <copy.md | pasta> [--canal meta] [--evitar "a,b"] [--liberar "sem juros"] [--json]

O copy.md tem um bloco por campo com cabeçalho "## <canal>.<campo>" (ex.: "## meta.texto_principal").
Arquivo sem esses cabeçalhos: o texto inteiro vale como o campo padrão de --canal (ou só a checagem geral).
Pasta: checa todo .md dentro dela, menos pesquisa.md.

Reprova (sai com 1): limite rígido do canal, colchete/placeholder esquecido, termo da lista de
"cara de IA" (assets/proibidas.txt), termo de risco legal (assets/risco-legal.txt) não liberado.
Avisa (sai com 0): limite de "visível", travessão, emoji, CAIXA ALTA e exclamação demais.
Só biblioteca padrão (Python 3.9+).
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"

# campo: (limite, por_linha, rigido). Fonte e data de cada número: references/formatos.md.
LIMITES = {
    "meta.texto_principal": (125, False, False),
    "meta.titulo": (40, True, False),
    "meta.descricao": (30, True, False),
    "google.titulo": (30, True, True),
    "google.descricao": (90, True, True),
    "google.caminho": (15, True, True),
    "tiktok.texto": (100, False, False),
    "email.assunto": (60, True, False),
    "email.preheader": (140, True, False),
    "sms.texto": (160, False, True),  # 70 se tiver acento ou emoji
    "whatsapp.corpo": (1024, False, True),
    "whatsapp.cabecalho": (60, False, True),
    "whatsapp.rodape": (60, False, True),
    "whatsapp.botao": (25, True, True),
    "instagram.legenda": (2200, False, True),
    "instagram.bio": (150, False, True),
    "ml.titulo": (60, True, True),
    "seo.title": (60, True, False),
    "seo.description": (160, True, False),
    "linkedin.texto": (210, False, False),
}
MAX_HASHTAGS = 5  # Instagram, por post
CANAL_PADRAO = {
    "meta": "meta.texto_principal", "tiktok": "tiktok.texto", "sms": "sms.texto",
    "whatsapp": "whatsapp.corpo", "instagram": "instagram.legenda", "linkedin": "linkedin.texto",
}
GSM7 = set("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡"
           "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà^{}\\[~]|€")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF\U00002B00-\U00002BFF]")
PLACEHOLDER = re.compile(r"\[[^\]\n]{1,60}\](?!\()|\{[^}\n]{1,60}\}|\bX{3,}\b|\blorem\b|\bTODO\b|<inserir",
                         re.IGNORECASE)
SIGLAS = {"CNPJ", "LGPD", "WHATSAPP", "SMS", "PIX", "CEP"}


def normalizar(texto):
    """Minúsculas e sem acento, para casar termos."""
    nfkd = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def carregar_lista(arquivo):
    """Lê 'termo | info | info' ignorando comentários. Devolve [(regex, termo, infos)]."""
    itens = []
    for linha in Path(arquivo).read_text(encoding="utf-8").splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        partes = [p.strip() for p in linha.split("|")]
        itens.append((regex_termo(partes[0]), partes[0], partes[1:]))
    return itens


def regex_termo(termo):
    curinga = termo.endswith("*")
    base = re.escape(normalizar(termo.rstrip("*"))).replace(r"\ ", r"\s+")
    return re.compile(r"(?<!\w)" + base + (r"\w*" if curinga else r"(?!\w)"))


def guardar(blocos, chave, linhas):
    texto = "\n".join(linhas).strip()
    if not texto:
        return
    chave = chave or "_texto"
    while chave in blocos:  # mesmo campo repetido (ex.: duas variações)
        chave += "'"
    blocos[chave] = texto


def ler_blocos(texto, canal):
    """Divide o markdown em blocos {campo: texto}. Cabeçalho '## canal.campo' abre um campo."""
    blocos, atual, linhas = {}, None, []
    for linha in texto.splitlines():
        m = re.match(r"^#{1,3}\s+(.+?)\s*$", linha)
        if m:
            guardar(blocos, atual, linhas)
            atual, linhas = normalizar(m.group(1)).replace(" ", "_"), []
        else:
            linhas.append(linha)
    guardar(blocos, atual, linhas)
    if canal and not any(k in LIMITES for k in blocos):
        padrao = CANAL_PADRAO.get(canal)
        if padrao and "_texto" in blocos:
            blocos[padrao] = blocos.pop("_texto")
    return blocos


def linhas_do_campo(texto):
    """Uma linha por item: tira marcador de lista e numeração."""
    saida = []
    for linha in texto.splitlines():
        linha = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", linha).strip()
        if linha:
            saida.append(linha)
    return saida


def checar_limite(campo, texto, achados):
    regra = LIMITES.get(campo.rstrip("'"))
    if not regra:
        return
    limite, por_linha, rigido = regra
    nivel = "REPROVA" if rigido else "AVISO"
    if campo.startswith("sms") and any(c not in GSM7 for c in texto):
        limite = 70  # acento fora do GSM-7 ou emoji: cada parte cai para 70
    itens = linhas_do_campo(texto) if por_linha else [" ".join(linhas_do_campo(texto))]
    for item in itens:
        if len(item) > limite:
            achados.append((nivel, campo, f"{len(item)} caracteres (limite {limite}): \"{item[:50]}...\""))


def checar_texto(campo, texto, listas, liberados, achados):
    norm = normalizar(texto)
    for m in PLACEHOLDER.finditer(texto):
        achados.append(("REPROVA", campo, f"placeholder esquecido: {m.group(0)}"))
    for rx, termo, infos in listas["proibidas"]:
        if rx.search(norm):
            troca = infos[0] if infos else "reescreva"
            achados.append(("REPROVA", campo, f"cara de IA: \"{termo.replace('*', '…')}\" -> {troca}"))
    for rx, termo, infos in listas["risco"]:
        if rx.search(norm) and normalizar(termo.rstrip("*")) not in liberados:
            secao, oque = (infos + ["?", ""])[:2]
            achados.append(("REPROVA", campo, f"risco legal: \"{termo.rstrip('*')}\" -> legal-br.md seção {secao}: "
                            f"{oque} (conferiu? --liberar \"{termo.rstrip('*')}\")"))
    travessoes = texto.count("—") + len(re.findall(r"\s–\s", texto))
    if travessoes > 1:
        achados.append(("AVISO", campo, f"{travessoes} travessões: troque por ponto, vírgula ou dois-pontos"))
    emojis = len(EMOJI.findall(texto))
    if emojis > 1:
        achados.append(("AVISO", campo, f"{emojis} emojis: no máximo 1 por bloco, e só se o tom permitir"))
    gritos = [w for w in re.findall(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{5,}\b", texto) if w not in SIGLAS]
    if gritos:
        achados.append(("AVISO", campo, f"CAIXA ALTA: {', '.join(sorted(set(gritos))[:5])}"))
    if re.search(r"[!?]{2,}", texto):
        achados.append(("AVISO", campo, "pontuação em série (!! ou ?!)"))


def checar_arquivo(arquivo, canal, listas, liberados):
    achados = []
    blocos = ler_blocos(Path(arquivo).read_text(encoding="utf-8"), canal)
    for campo, texto in blocos.items():
        checar_limite(campo, texto, achados)
        checar_texto(campo, texto, listas, liberados, achados)
        if campo.rstrip("'") in ("instagram.legenda", "instagram.hashtags"):
            n = len(re.findall(r"#\w+", texto))
            if n > MAX_HASHTAGS:
                achados.append(("REPROVA", campo, f"{n} hashtags (máximo {MAX_HASHTAGS} por post)"))
    return achados


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("alvo", help="copy.md, outro .md/.txt ou pasta da peça")
    ap.add_argument("--canal", choices=sorted(CANAL_PADRAO), help="canal do texto sem cabeçalhos ## canal.campo")
    ap.add_argument("--evitar", default="", help="termos extras do cliente (copy.palavras_evitar), separados por vírgula")
    ap.add_argument("--liberar", default="", help="termos de risco legal já conferidos com o usuário, por vírgula")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    args = ap.parse_args(argv)

    alvo = Path(args.alvo)
    if not alvo.exists():
        print(f"não achei: {alvo}", file=sys.stderr)
        return 2
    arquivos = [alvo] if alvo.is_file() else sorted(
        p for p in alvo.rglob("*") if p.suffix in (".md", ".txt") and p.name != "pesquisa.md")
    listas = {"proibidas": carregar_lista(ASSETS / "proibidas.txt"), "risco": carregar_lista(ASSETS / "risco-legal.txt")}
    listas["proibidas"] += [(regex_termo(t.strip()), t.strip(), ["preferência do cliente"])
                            for t in args.evitar.split(",") if t.strip()]
    liberados = {normalizar(t.strip().rstrip("*")) for t in args.liberar.split(",") if t.strip()}

    resultado = {str(a): checar_arquivo(a, args.canal, listas, liberados) for a in arquivos}
    reprovou = any(n == "REPROVA" for ach in resultado.values() for n, _, _ in ach)
    if args.json:
        print(json.dumps({"ok": not reprovou, "arquivos": {a: [dict(nivel=n, campo=c, msg=m) for n, c, m in ach]
                                                         for a, ach in resultado.items()}}, ensure_ascii=False, indent=2))
    else:
        for arq, achados in resultado.items():
            print(f"== {arq}")
            for nivel, campo, msg in sorted(achados, key=lambda x: x[0] != "REPROVA"):
                print(f"  {nivel:7} [{campo}] {msg}")
            if not achados:
                print("  ok")
        total_r = sum(n == "REPROVA" for ach in resultado.values() for n, _, _ in ach)
        total_a = sum(n == "AVISO" for ach in resultado.values() for n, _, _ in ach)
        print(f"{'REPROVADO' if reprovou else 'APROVADO'}: {total_r} reprovação(ões), {total_a} aviso(s)")
    return 1 if reprovou else 0


if __name__ == "__main__":
    sys.exit(main())
