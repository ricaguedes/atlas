#!/usr/bin/env python3
"""Estúdio: usuário, clientes, marcas, temporadas e aprendizado (só biblioteca padrão).

Dados em ESTUDIO_DIR (padrão ~/.config/estudio). Única via de escrita desses dados.
Cada gravação em arquivo existente cria uma cópia .bak ao lado.
Preferência: pedido explícito ou correção grava na hora; escolha feita uma vez entra como
candidata (aprender --candidata) e só vira preferência na 2ª entrega com o mesmo valor.
ESTUDIO_HOJE=AAAA-MM-DD força a data de hoje (usado nos testes).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path

MAX_LINHAS = 40
MAX_BYTES = 3072
MAX_HISTORICO = 50
MAX_VALOR = 300
MAX_CANDIDATAS = 40
EU_MESMO = "eu-mesmo"
NIVEIS = ("eu", "cliente", "temporada")
RE_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
RE_CHAVE_VALIDA = re.compile(r"^[a-z0-9][a-z0-9_-]*(\.[a-z0-9_-]+)*$")
RE_CHAVE = re.compile(r"^- ([a-z0-9][a-z0-9_.-]*):(.*)$")
RE_PREF = re.compile(r"^- ([a-z0-9][a-z0-9_.-]*): (.+?)\s+\((\d{4}-\d{2}-\d{2})\)\s*$")
RE_DATA_FIM = re.compile(r"\s+\(\d{4}-\d{2}-\d{2}\)\s*$")
RE_CAND = re.compile(r"^- (\S+) ([a-z0-9][a-z0-9_.-]*): (.+?)  \((\d{4}-\d{2}-\d{2}), entrega ([0-9a-f]{8})\)$")
# Valor de modelo não preenchido: "primária #…, fundo #…", "título …" ou dica toda entre parênteses.
RE_MOLDE = re.compile(r"^(\w+\s+#?…\s*,\s*)*\w+\s+#?…$|^\(.*\)$")

SEGREDO = [re.compile(p, re.I) for p in (
    r"\bsk-[a-z0-9_-]{16,}", r"\bAIza[0-9a-z_-]{20,}", r"\bgh[pousr]_[a-z0-9]{20,}",
    r"\bxox[abprs]-[a-z0-9-]{10,}", r"\bAKIA[0-9A-Z]{12,}",
    r"\beyJ[a-z0-9_-]{10,}\.[a-z0-9_-]{10,}", r"-----BEGIN [A-Z ]*PRIVATE KEY",
    r"\bbearer\s+[a-z0-9._-]{16,}",
    r"\b(senha|password|passwd|token|secret|segredo|api[ _-]?key|chave\s+(de\s+)?api|"
    r"chave\s+secreta|private\s+key)\b.{0,30}?(?:[:=]|\bé\b|\bis\b)\s*\S{4,}",
)]
SEGREDO_LONGO = re.compile(r"\b(?=[A-Za-z0-9_]*[A-Za-z])(?=[A-Za-z0-9_]*\d)[A-Za-z0-9_]{32,}\b")
CHAVE_SEGREDO = re.compile(r"(^|[._-])(senha|password|passwd|token|secret|segredo|apikey|api_key)$")
DADO_PESSOAL = re.compile(r"/Us" r"ers/|/home/\w+|[A-Za-z]:\\Users|[\w.+-]+@[\w-]+\.[\w.]+")


class Erro(Exception):
    pass


def raiz() -> Path:
    env = os.environ.get("ESTUDIO_DIR")
    return Path(env).expanduser() if env else Path.home() / ".config" / "estudio"


def hoje() -> str:
    h = os.environ.get("ESTUDIO_HOJE")
    if h:
        validar_data(h)
        return h
    return datetime.date.today().isoformat()


def validar_data(s: str) -> str:
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        raise Erro("data inválida '%s' (use AAAA-MM-DD)" % s)
    return s


def sem_acento(t: str) -> str:
    n = unicodedata.normalize("NFKD", t)
    return "".join(c for c in n if not unicodedata.combining(c))


def slug(texto: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", sem_acento(texto).lower()).strip("-")
    if not s:
        raise Erro("nome inválido: '%s'" % texto)
    return s


def chave_norm(c: str) -> str:
    c = re.sub(r"\s+", "_", sem_acento(c).strip().lower())
    if not RE_CHAVE_VALIDA.match(c):
        raise Erro("chave inválida '%s' (use categoria.chave, letras minúsculas, números, _ ou -)" % c)
    if CHAVE_SEGREDO.search(c):
        raise Erro("chave '%s' parece guardar segredo; segredo não entra no estúdio" % c)
    return c


def parece_segredo(t: str) -> bool:
    return any(p.search(t) for p in SEGREDO) or bool(SEGREDO_LONGO.search(t))


def valor_limpo(v: str) -> str:
    v = re.sub(r"\s+", " ", v).strip()
    if not v:
        raise Erro("valor vazio")
    if len(v) > MAX_VALOR:
        raise Erro("valor com %d caracteres (máximo %d); resuma" % (len(v), MAX_VALOR))
    if parece_segredo(v):
        raise Erro("o valor parece segredo (token/chave/senha). Segredo vai em variável de "
                   "ambiente, nunca no estúdio. Nada foi gravado.")
    return v


def ler(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def gravar(p: Path, texto: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        shutil.copy2(str(p), str(p.with_name(p.name + ".bak")))
    if not texto.endswith("\n"):
        texto += "\n"
    tmp = p.with_name(p.name + ".tmp")
    with open(str(tmp), "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    os.replace(str(tmp), str(p))


def rel(p: Path) -> str:
    try:
        return str(p.relative_to(raiz())).replace("\\", "/")
    except ValueError:
        return str(p)


def modelo(nome: str, campos: dict) -> str:
    p = Path(__file__).resolve().parent.parent / "assets" / nome
    t = ler(p) or "# {nome}\n"
    for k, v in campos.items():
        t = t.replace("{%s}" % k, v)
    return t


def campos_modelo_marca() -> list:
    """Campos de marca.md, na ordem do modelo (fonte única: assets/marca.template.md)."""
    t = ler(Path(__file__).resolve().parent.parent / "assets" / "marca.template.md")
    return [m.group(1) for m in (RE_CHAVE.match(l) for l in t.splitlines()) if m]


# ---------- clientes ----------

def dir_cliente(s: str) -> Path:
    if not RE_SLUG.match(s):
        raise Erro("slug de cliente inválido: '%s'" % s)
    return raiz() / "clientes" / s


def lista_clientes() -> list:
    base = raiz() / "clientes"
    return sorted(p.name for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def definir_ativo(s: str) -> None:
    gravar(raiz() / "ativo.txt", s)


def criar_cliente(s: str, nome: str) -> bool:
    d = dir_cliente(s)
    if d.exists():
        return False
    (d / "marca").mkdir(parents=True)
    (d / "temporadas").mkdir()
    gravar(d / "marca.md", modelo("marca.template.md", {"nome": nome}))
    gravar(d / "preferencias.md", "# Preferências — %s\n" % nome)
    gravar(d / "historico.md", "# Histórico — %s\n" % nome)
    return True


def garantir_ativo() -> str:
    a = ler(raiz() / "ativo.txt").strip()
    if a and RE_SLUG.match(a) and dir_cliente(a).is_dir():
        return a
    cs = lista_clientes()
    if not cs:
        criar_cliente(EU_MESMO, "Eu mesmo")
        definir_ativo(EU_MESMO)
        return EU_MESMO
    if len(cs) == 1:
        definir_ativo(cs[0])
        return cs[0]
    raise Erro("nenhum cliente ativo. Escolha com: cliente usar <slug> (clientes: %s)" % ", ".join(cs))


def campo_marca(cli: str, campo: str) -> str:
    for l in ler(dir_cliente(cli) / "marca.md").splitlines():
        m = RE_CHAVE.match(l)
        if m and m.group(1) == campo:
            return m.group(2).strip()
    return ""


# ---------- temporadas ----------

def ler_front(texto: str) -> dict:
    ls = texto.splitlines()
    out = {}
    if ls and ls[0].strip() == "---":
        for l in ls[1:]:
            if l.strip() == "---":
                break
            if ":" in l:
                k, v = l.split(":", 1)
                out[k.strip()] = v.strip()
    return out


def definir_front(texto: str, chave: str, valor) -> str:
    ls = texto.splitlines()
    if not ls or ls[0].strip() != "---":
        raise Erro("temporada sem cabeçalho '---'")
    fim = next((i for i in range(1, len(ls)) if ls[i].strip() == "---"), None)
    if fim is None:
        raise Erro("cabeçalho da temporada sem fechamento '---'")
    cab = [l for l in ls[1:fim] if not l.startswith(chave + ":")]
    if valor is not None:
        cab.append("%s: %s" % (chave, valor))
    return "\n".join([ls[0]] + cab + ls[fim:]) + "\n"


def temporadas(cli: str) -> list:
    base = dir_cliente(cli) / "temporadas"
    out = []
    for p in sorted(base.glob("*.md")) if base.is_dir() else []:
        f = ler_front(ler(p))
        out.append({"stem": p.stem, "path": p, "nome": f.get("nome", p.stem),
                    "inicio": f.get("inicio", ""), "fim": f.get("fim", ""),
                    "encerrada": f.get("encerrada", "")})
    return out


def _por_stem(cli: str, stem: str):
    return next((t for t in temporadas(cli) if t["stem"] == stem), None)


def temporada_ativa(cli: str):
    """(temporada|None, origem). Manual vale até 'encerrar'; senão, pela data de hoje."""
    man = ler(dir_cliente(cli) / "temporada_ativa.txt").strip()
    if man:
        t = _por_stem(cli, man)
        if t:
            return t, "manual"
    h = hoje()
    cand = [t for t in temporadas(cli)
            if t["inicio"] <= h <= t["fim"] and t["inicio"] and not t["encerrada"]]
    if cand:
        return max(cand, key=lambda t: (t["inicio"], t["stem"])), "data"
    return None, ""


def achar_temporada(cli: str, nome: str) -> dict:
    ts = temporadas(cli)
    n = slug(nome)
    exatas = [t for t in ts if t["stem"] == n]
    cand = exatas or [t for t in ts if t["stem"].endswith("-" + n) or slug(t["nome"]) == n]
    if not cand:
        raise Erro("temporada '%s' não existe (veja: temporada listar)" % nome)
    h = hoje()
    return max(cand, key=lambda t: (t["inicio"] <= h <= t["fim"], t["inicio"]))


def status_temporada(t: dict, ativa) -> str:
    h = hoje()
    if t["encerrada"]:
        return "encerrada em " + t["encerrada"]
    if ativa and ativa["stem"] == t["stem"]:
        return "ATIVA"
    if t["inicio"] > h:
        return "futura"
    return "passada" if t["fim"] < h else "no período (outra ativa)"


def cmd_temporada(a) -> None:
    cli = garantir_ativo()
    d = dir_cliente(cli)
    if a.acao == "criar":
        validar_data(a.inicio)
        validar_data(a.fim)
        if a.inicio > a.fim:
            raise Erro("--inicio não pode ser depois de --fim")
        s = slug(a.nome)
        stem = s if re.match(r"^\d{4}-", s) else "%s-%s" % (a.inicio[:4], s)  # ano do início, sem repetir
        nome = re.sub(r"^\d{4}[\s_-]+", "", a.nome.strip()) or a.nome.strip()
        p = d / "temporadas" / (stem + ".md")
        if p.exists():
            raise Erro("temporada %s já existe" % stem)
        gravar(p, modelo("temporada.template.md", {"nome": nome, "inicio": a.inicio, "fim": a.fim}))
        print("Criei %s (%s a %s) em %s. Ativa sozinha dentro das datas; "
              "preencha com: aprender temporada <chave> <valor>." % (stem, a.inicio, a.fim, rel(p)))
    elif a.acao == "listar":
        ativa, origem = temporada_ativa(cli)
        ts = temporadas(cli)
        if not ts:
            print("Nenhuma temporada em %s." % cli)
        for t in ts:
            print("%s  %s a %s  %s" % (t["stem"], t["inicio"], t["fim"],
                                        status_temporada(t, ativa) + (" (%s)" % origem if t == ativa else "")))
    elif a.acao == "usar":
        if a.auto:
            if (d / "temporada_ativa.txt").exists():
                (d / "temporada_ativa.txt").unlink()
            print("Temporada volta a ser escolhida pela data de hoje.")
            return
        if not a.nome:
            raise Erro("informe o nome da temporada ou use --auto")
        t = achar_temporada(cli, a.nome)
        if t["encerrada"]:
            gravar(t["path"], definir_front(ler(t["path"]), "encerrada", None))
        gravar(d / "temporada_ativa.txt", t["stem"])
        print("Temporada ativa (manual): %s. Use 'temporada usar --auto' para voltar à escolha por data." % t["stem"])
    elif a.acao == "encerrar":
        t, origem = temporada_ativa(cli)
        if not t:
            print("Nenhuma temporada ativa para encerrar.")
            return
        gravar(t["path"], definir_front(ler(t["path"]), "encerrada", hoje()))
        if (d / "temporada_ativa.txt").exists():
            (d / "temporada_ativa.txt").unlink()
        print("Encerrei %s. As preferências dela ficam guardadas no arquivo." % t["stem"])


# ---------- preferências ----------

def alvo(nivel: str):
    """Caminho do arquivo e título inicial do nível."""
    if nivel == "eu":
        return raiz() / "eu.md", "# Jeito de trabalhar do usuário (vale para todo cliente)"
    cli = garantir_ativo()
    if nivel == "cliente":
        return dir_cliente(cli) / "preferencias.md", "# Preferências — " + cli
    if nivel == "temporada":
        t, _ = temporada_ativa(cli)
        if not t:
            raise Erro("nenhuma temporada ativa em %s. Crie com 'temporada criar' ou use 'temporada usar'." % cli)
        return t["path"], ""
    raise Erro("nível inválido '%s' (use eu, cliente ou temporada)" % nivel)


def valor_da_linha(l: str) -> str:
    m = RE_PREF.match(l)
    if m:
        return m.group(2)
    m = RE_CHAVE.match(l)
    return m.group(2).strip() if m else ""


def valor_atual(p: Path, chave: str):
    for l in ler(p).splitlines():
        m = RE_CHAVE.match(l)
        if m and m.group(1) == chave:
            return valor_da_linha(l)
    return None


def definir(linhas: list, chave: str, nova):
    """Troca a 1ª linha da chave (e remove repetidas); sem ela, anexa. nova=None apaga."""
    out, antigo, posta = [], None, False
    for l in linhas:
        m = RE_CHAVE.match(l)
        if m and m.group(1) == chave:
            if antigo is None:
                antigo = valor_da_linha(l)
            if not posta and nova is not None:
                out.append(nova)
                posta = True
            continue
        out.append(l)
    if nova is not None and not posta:
        while out and not out[-1].strip():
            out.pop()
        out.append(nova)
    return out, antigo


def excede(texto: str) -> bool:
    return len(texto.splitlines()) > MAX_LINHAS or len(texto.encode("utf-8")) > MAX_BYTES


def registrar(texto: str, cli: str = "") -> None:
    cli = cli or garantir_ativo()
    p = dir_cliente(cli) / "historico.md"
    ls = ler(p).splitlines() or ["# Histórico — " + cli]
    cab = [l for l in ls if l.startswith("#")][:1] or ["# Histórico — " + cli]
    itens = [l for l in ls if l.startswith("- ")]
    itens.append("- %s %s" % (hoje(), texto))
    gravar(p, "\n".join(cab + itens[-MAX_HISTORICO:]))


def gravar_pref(nivel: str, chave: str, valor: str, motivo: str = "") -> None:
    p, titulo = alvo(nivel)
    ls = ler(p).splitlines() or [titulo]
    novo, antigo = definir(ls, chave, "- %s: %s  (%s)" % (chave, valor, hoje()))
    if antigo == valor:
        print("Já estava assim em %s: %s = %s. Nada mudou." % (rel(p), chave, valor))
        return
    texto = "\n".join(novo) + "\n"
    gravar(p, texto)
    registrar("[aprendi] %s %s=%s" % (nivel, chave, valor[:60]))
    subst = " (substituiu: %s)" % antigo[:60] if antigo else ""
    print("Gravei em %s: %s = %s%s%s. Diga \"esquece %s\" para desfazer."
          % (rel(p), chave, valor, subst, " (%s)" % motivo if motivo else "", chave))
    if excede(texto):
        print("AVISO: %s passou de %d linhas/%d KB. Rode 'compactar' ou esqueça o que não vale mais."
              % (rel(p), MAX_LINHAS, MAX_BYTES // 1024))


# ---------- candidatas (escolha feita uma vez; vira preferência na 2ª entrega igual) ----------

def id_alvo(nivel: str) -> str:
    alvo(nivel)  # valida o nível e a temporada ativa
    if nivel == "eu":
        return "eu"
    cli = garantir_ativo()
    return "cliente:" + cli if nivel == "cliente" else "temporada:%s/%s" % (cli, temporada_ativa(cli)[0]["stem"])


def marca_entrega() -> str:
    """Muda a cada 'entregue' do cliente ativo: duas chamadas na mesma entrega têm a mesma marca."""
    cli = garantir_ativo()
    ls = [l for l in ler(dir_cliente(cli) / "historico.md").splitlines() if "[entregue]" in l]
    return hashlib.sha1(("%s\n%s" % (cli, "\n".join(ls))).encode("utf-8")).hexdigest()[:8]


def ler_candidatas() -> list:
    return [m.groups() for m in map(RE_CAND.match, ler(raiz() / "candidatas.md").splitlines()) if m]


def salvar_candidatas(cs: list) -> None:
    cab = "# Candidatas a preferência (ainda não valem; viram preferência na 2ª entrega igual)"
    gravar(raiz() / "candidatas.md", "\n".join(
        [cab] + ["- %s %s: %s  (%s, entrega %s)" % c for c in cs[-MAX_CANDIDATAS:]]))


def tirar_candidatas(ids: list, chave: str) -> None:
    cs = ler_candidatas()
    resto = [c for c in cs if not (c[0] in ids and c[1] == chave)]
    if len(resto) != len(cs):
        salvar_candidatas(resto)


def candidatar(nivel: str, chave: str, valor: str) -> None:
    p, _ = alvo(nivel)
    if valor_atual(p, chave) == valor:
        print("Já é preferência em %s: %s = %s. Nada mudou." % (rel(p), chave, valor))
        return
    ida, marca = id_alvo(nivel), marca_entrega()
    cs = ler_candidatas()
    atual = next((c for c in cs if c[0] == ida and c[1] == chave), None)
    if atual and atual[2] == valor and atual[4] != marca:
        tirar_candidatas([ida], chave)
        gravar_pref(nivel, chave, valor, "2ª entrega com a mesma escolha")
        return
    if atual and atual[2] == valor:
        print("Candidata já anotada nesta entrega: %s = %s." % (chave, valor))
        return
    salvar_candidatas([c for c in cs if c is not atual] + [(ida, chave, valor, hoje(), marca)])
    print("Candidata (ainda não vale): %s = %s em %s%s. Vira preferência se a próxima entrega repetir."
          % (chave, valor, ida, " (trocou: %s)" % atual[2][:60] if atual else ""))


def cmd_aprender(a) -> None:
    chave = chave_norm(a.chave)
    valor = valor_limpo(" ".join(a.valor))
    if a.candidata:
        candidatar(a.nivel, chave, valor)
        return
    gravar_pref(a.nivel, chave, valor)
    tirar_candidatas([id_alvo(a.nivel)], chave)


def cmd_candidatas(a) -> None:
    cs = ler_candidatas()
    print("\n".join("- %s %s: %s  (%s)" % c[:4] for c in cs) if cs else "Nenhuma candidata.")


def niveis_existentes(nivel):
    if nivel:
        return [nivel]
    out = []
    try:
        t, _ = temporada_ativa(garantir_ativo())
        if t:
            out.append("temporada")
    except Erro:
        pass
    return out + ["cliente", "eu"]


def cmd_esquecer(a) -> None:
    chave = chave_norm(a.chave)
    feitos, niveis = [], niveis_existentes(a.nivel)
    for n in niveis:
        p, _ = alvo(n)
        ls = ler(p).splitlines()
        novo, antigo = definir(ls, chave, None)
        if antigo is not None:
            gravar(p, "\n".join(novo))
            feitos.append("%s (%s)" % (n, rel(p)))
    ids = [id_alvo(n) for n in niveis]
    if any(c[0] in ids and c[1] == chave for c in ler_candidatas()):
        tirar_candidatas(ids, chave)
        feitos.append("candidatas")
    if not feitos:
        raise Erro("a chave '%s' não existe nos níveis consultados" % chave)
    registrar("[esqueci] %s" % chave)
    print("Esqueci '%s' em: %s." % (chave, ", ".join(feitos)))


def dedup(texto: str) -> str:
    ls = texto.splitlines()
    melhor = {}
    for i, l in enumerate(ls):
        m = RE_CHAVE.match(l)
        if m:
            d = (RE_PREF.match(l).group(3) if RE_PREF.match(l) else "", i)
            k = m.group(1)
            if k not in melhor or d >= melhor[k][0]:
                melhor[k] = (d, i)
    out = []
    for i, l in enumerate(ls):
        m = RE_CHAVE.match(l)
        if m and melhor[m.group(1)][1] != i:
            continue
        if not l.strip() and out and not out[-1].strip():
            continue
        out.append(l)
    return "\n".join(out).rstrip("\n") + "\n"


def arquivos_de_preferencia() -> list:
    cli = garantir_ativo()
    fs = [raiz() / "eu.md", dir_cliente(cli) / "preferencias.md"]
    fs += [t["path"] for t in temporadas(cli)]
    return [f for f in fs if f.exists()]


def cmd_compactar(a) -> None:
    for p in arquivos_de_preferencia():
        antes = ler(p)
        depois = dedup(antes)
        if depois != antes:
            gravar(p, depois)
        n, b = len(depois.splitlines()), len(depois.encode("utf-8"))
        aviso = "  AVISO: acima de %d linhas/%d KB; esqueça ou funda chaves por tema." % (
            MAX_LINHAS, MAX_BYTES // 1024) if excede(depois) else ""
        print("%s: %d linhas, %d bytes%s%s" % (rel(p), n, b, " (compactado)" if depois != antes else "", aviso))


def cmd_propor(a) -> None:
    t = " ".join(a.texto).strip()
    if not t:
        raise Erro("texto vazio")
    if parece_segredo(t) or DADO_PESSOAL.search(t):
        raise Erro("proposta com cara de segredo, e-mail ou caminho pessoal. Reescreva sem dado pessoal.")
    p = raiz() / "propostas.md"
    ls = ler(p).splitlines() or ["# Propostas de melhoria do pacote (genéricas, sem dado pessoal)"]
    ls.append("- %s %s" % (hoje(), re.sub(r"\s+", " ", t)))
    gravar(p, "\n".join(ls))
    print("Proposta anotada em propostas.md. Nada foi enviado; o usuário decide se repassa ao autor do pacote.")


def cmd_entregue(a) -> None:
    t = re.sub(r"\s+", " ", " ".join(a.descricao)).strip()
    if not t:
        raise Erro("descrição vazia")
    if parece_segredo(t):
        raise Erro("a descrição parece conter segredo; nada foi gravado")
    cli = garantir_ativo()
    registrar("[entregue] " + t, cli)
    print("Registrado no histórico de %s (últimas %d linhas)." % (cli, MAX_HISTORICO))


# ---------- cliente (comandos) ----------

def cmd_cliente(a) -> None:
    if a.acao == "criar":
        s = slug(a.slug)
        nome = a.nome or (a.slug.strip() if a.slug.strip() != s else s.replace("-", " ").title())
        if criar_cliente(s, nome):
            if a.usar or not lista_clientes()[1:] and not ler(raiz() / "ativo.txt").strip():
                definir_ativo(s)
            print("Cliente '%s' criado em %s. Marca vazia: preencha com 'cliente marca %s <campo> <valor>'.%s"
                  % (s, rel(dir_cliente(s)), s, " Ativo agora." if a.usar else " Use 'cliente usar %s' para ativar." % s))
        else:
            print("Cliente '%s' já existe. Nada foi alterado." % s)
        return
    if a.acao == "listar":
        ativo = ler(raiz() / "ativo.txt").strip()
        cs = lista_clientes()
        for c in cs:
            print("%s %s (%s)" % ("*" if c == ativo else " ", c, campo_marca(c, "nome") or c))
        if not cs:
            print("Nenhum cliente ainda (o primeiro uso cria 'eu-mesmo' sozinho).")
        return
    s = slug(a.slug) if getattr(a, "slug", None) else garantir_ativo()
    d = dir_cliente(s)
    if not d.is_dir():
        raise Erro("cliente '%s' não existe (veja: cliente listar)" % s)
    if a.acao == "usar":
        definir_ativo(s)
        print("Cliente ativo: %s." % s)
    elif a.acao == "mostrar":
        print(ler(d / "marca.md").rstrip())
        pf = [l for l in ler(d / "preferencias.md").splitlines() if l.startswith("- ")]
        print("\nPreferências: %d. Temporadas: %s." % (
            len(pf), ", ".join(t["stem"] for t in temporadas(s)) or "nenhuma"))
    elif a.acao == "marca":
        campo = chave_norm(a.campo)
        valor = valor_limpo(" ".join(a.valor))
        ls = ler(d / "marca.md").splitlines()
        novo, antigo = definir(ls, campo, "- %s: %s" % (campo, valor))
        gravar(d / "marca.md", "\n".join(novo))
        print("Marca de %s: %s = %s%s." % (s, campo, valor, " (substituiu)" if antigo else ""))
    elif a.acao == "anexar":
        src = Path(a.arquivo).expanduser()
        if not src.is_file():
            raise Erro("arquivo não encontrado: %s" % a.arquivo)
        dest = d / "marca" / src.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(src), str(dest))
        print("Copiei para %s (o original não foi tocado)." % rel(dest))
    elif a.acao == "peca":
        src = Path(a.arquivo).expanduser()
        if not src.is_file():
            raise Erro("arquivo não encontrado: %s" % a.arquivo)
        if parece_segredo(a.uso):
            raise Erro("o uso parece conter segredo; descreva só para que serve a peça")
        dest = d / "pecas" / src.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(src), str(dest))
        lista = d / "pecas.md"
        linhas = [l for l in ler(lista).splitlines() if l.startswith("- ") and not l.startswith("- pecas/%s:" % src.name)]
        linhas.append("- pecas/%s: %s  (%s)" % (src.name, valor_limpo(a.uso), hoje()))
        gravar(lista, "# Peças aprovadas do cliente\n" + "\n".join(linhas) + "\n")
        print("Peça guardada em %s e listada em %s." % (rel(dest), rel(lista)))


# ---------- mostrar ----------

def preenchido(v: str) -> bool:
    v = v.strip()
    return bool(v) and not RE_MOLDE.match(v)


def corpo(texto: str, limite: int = 40) -> list:
    ls = texto.splitlines()
    if ls and ls[0].strip() == "---":
        fim = next((i for i in range(1, len(ls)) if ls[i].strip() == "---"), 0)
        ls = ls[fim + 1:]
    out = []
    for l in ls:
        m = RE_CHAVE.match(l)
        if not l.strip() or l.startswith("#") or l.startswith("<!--") or (m and not preenchido(m.group(2))):
            continue
        out.append(RE_DATA_FIM.sub("", l))
    return out[:limite]


def cmd_mostrar(a) -> None:
    cli = garantir_ativo()
    d = dir_cliente(cli)
    t, origem = temporada_ativa(cli)
    print("# Estúdio: contexto efetivo")
    print("- hoje: %s" % hoje())
    print("- cliente ativo: %s (%s)" % (cli, campo_marca(cli, "nome") or cli))
    print("- temporada ativa: %s" % ("%s, %s a %s, por %s" % (t["stem"], t["inicio"], t["fim"], origem)
                                     if t else "nenhuma"))
    nc = len(ler_candidatas())
    if nc:
        print("- candidatas: %d (ainda não valem; liste com 'candidatas')" % nc)
    eu = corpo(ler(raiz() / "eu.md"))
    print("\n## Eu\n" + ("\n".join(eu) if eu else "(sem preferências ainda)"))
    marca = corpo(ler(d / "marca.md"))
    marca = [l for l in marca if not l.startswith("- nome:")]  # o nome já está no cabeçalho
    print("\n## Marca: %s\n%s" % (cli, "\n".join(marca) if marca else
                                 "(vazia: monte a marca seguindo a skill estudio)"))
    pf = corpo(ler(d / "preferencias.md"))
    if pf:
        print("\n## Preferências do cliente\n" + "\n".join(pf))
    if t:
        tl = corpo(ler(t["path"]))
        print("\n## Temporada: %s\n%s" % (t["nome"], "\n".join(tl) if tl else "(sem detalhes ainda)"))
    pecas = [l for l in ler(d / "pecas.md").splitlines() if l.startswith("- ")]
    if pecas:
        print("\n## Peças aprovadas do cliente (reaproveite; caminhos relativos a %s)\n%s" % (rel(d), "\n".join(pecas)))
    extras = [l for l in ler(raiz() / "skills.md").splitlines() if l.startswith("- ")]
    if extras:
        print("\n## Skills extras do usuário (encaminhe quando o pedido casar)\n" + "\n".join(extras))
    print("\nPrecedência: pedido da tarefa > DESIGN.md/marca/ do projeto > temporada > cliente > eu > padrão das skills.")


# ---------- checar ----------

def checar_pref(p: Path, estrito: bool, erros: list) -> None:
    texto = ler(p)
    n = rel(p)
    if excede(texto):
        erros.append("%s: acima de %d linhas/%d KB (rode compactar)" % (n, MAX_LINHAS, MAX_BYTES // 1024))
    vistas = set()
    for i, l in enumerate(texto.splitlines(), 1):
        m = RE_CHAVE.match(l)
        if not l.startswith("- "):
            continue
        if not m:
            erros.append("%s:%d: linha fora do formato '- chave: valor'" % (n, i))
            continue
        if m.group(1) in vistas:
            erros.append("%s:%d: chave repetida '%s' (rode compactar)" % (n, i, m.group(1)))
        vistas.add(m.group(1))
        if m.group(2).strip():
            if estrito and not RE_PREF.match(l):
                erros.append("%s:%d: falta a data '(AAAA-MM-DD)' no fim" % (n, i))
            if parece_segredo(l):
                erros.append("%s:%d: parece conter segredo" % (n, i))


def cmd_checar(a) -> None:
    erros = []
    if not raiz().is_dir():
        print("Estúdio ainda não existe em %s (nada a checar)." % raiz())
        return
    ativo = ler(raiz() / "ativo.txt").strip()
    if ativo and not (RE_SLUG.match(ativo) and dir_cliente(ativo).is_dir()):
        erros.append("ativo.txt aponta para cliente inexistente: %s" % ativo)
    if (raiz() / "eu.md").exists():
        checar_pref(raiz() / "eu.md", True, erros)
    for i, l in enumerate(ler(raiz() / "candidatas.md").splitlines(), 1):
        if l.startswith("- ") and (not RE_CAND.match(l) or parece_segredo(l)):
            erros.append("candidatas.md:%d: fora do formato ou com cara de segredo" % i)
    for c in lista_clientes():
        d = dir_cliente(c)
        if not (d / "marca.md").exists():
            erros.append("clientes/%s: falta marca.md" % c)
        if (d / "preferencias.md").exists():
            checar_pref(d / "preferencias.md", True, erros)
        hist = [l for l in ler(d / "historico.md").splitlines() if l.startswith("- ")]
        if len(hist) > MAX_HISTORICO:
            erros.append("clientes/%s/historico.md: %d linhas (máximo %d)" % (c, len(hist), MAX_HISTORICO))
        for t in temporadas(c):
            for k in ("inicio", "fim"):
                try:
                    validar_data(t[k])
                except Erro:
                    erros.append("%s: '%s' ausente ou inválida" % (rel(t["path"]), k))
            if t["inicio"] > t["fim"]:
                erros.append("%s: inicio depois de fim" % rel(t["path"]))
            checar_pref(t["path"], False, erros)
    if erros:
        print("\n".join("ERRO " + e for e in erros))
        raise Erro("%d problema(s) no estúdio" % len(erros))
    print("OK: formato e limites em ordem (%s)." % raiz())


# ---------- linha de comando ----------

def montar():
    ap = argparse.ArgumentParser(
        prog="estudio.py", description="Estúdio: clientes, marcas, temporadas e preferências aprendidas.",
        epilog="Dados em ESTUDIO_DIR (padrão ~/.config/estudio). ESTUDIO_HOJE=AAAA-MM-DD força a data.")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="comando")
    sub.add_parser("mostrar", help="contexto efetivo (eu + marca + preferências + temporada ativa)")
    c = sub.add_parser("cliente", help="criar | usar | listar | mostrar | marca | anexar | peca")
    cs = c.add_subparsers(dest="acao", required=True)
    x = cs.add_parser("criar"); x.add_argument("slug"); x.add_argument("--nome"); x.add_argument("--usar", action="store_true")
    cs.add_parser("usar").add_argument("slug")
    cs.add_parser("listar")
    cs.add_parser("mostrar").add_argument("slug", nargs="?")
    x = cs.add_parser("marca", help="grava um campo de marca.md (mesmo campo substitui)",
                      description="Grava um campo da marca.md do cliente. Campos (modelo assets/marca.template.md): %s. "
                                  "Ex.: cliente marca padaria-x cores \"#c0392b, #fff\"" % ", ".join(campos_modelo_marca()))
    x.add_argument("slug"); x.add_argument("campo"); x.add_argument("valor", nargs="+")
    x = cs.add_parser("anexar", help="copia logo/fonte para marca/"); x.add_argument("slug"); x.add_argument("arquivo")
    pc = cs.add_parser("peca", help="guarda peça aprovada reutilizável (logo animado, abertura, encerramento, lower third, trilha, CTA)")
    pc.add_argument("slug"); pc.add_argument("arquivo"); pc.add_argument("uso", help='para que serve, ex.: "abertura de 2 s dos reels"')
    t = sub.add_parser("temporada", help="criar | usar | encerrar | listar")
    ts = t.add_subparsers(dest="acao", required=True)
    x = ts.add_parser("criar"); x.add_argument("nome"); x.add_argument("--inicio", required=True); x.add_argument("--fim", required=True)
    x = ts.add_parser("usar"); x.add_argument("nome", nargs="?"); x.add_argument("--auto", action="store_true")
    ts.add_parser("encerrar")
    ts.add_parser("listar")
    x = sub.add_parser("aprender", help="grava preferência na hora (pedido explícito ou correção; mesma chave substitui)")
    x.add_argument("nivel", choices=NIVEIS); x.add_argument("chave"); x.add_argument("valor", nargs="+")
    x.add_argument("--candidata", action="store_true",
                   help="escolha feita uma vez (sem 'sempre'): só vira preferência na 2ª entrega com o mesmo valor")
    sub.add_parser("candidatas", help="lista as candidatas a preferência (ainda não valem)")
    x = sub.add_parser("esquecer", help="apaga uma chave"); x.add_argument("chave"); x.add_argument("--nivel", choices=NIVEIS)
    sub.add_parser("compactar", help="deduplica chaves e avisa se passar de 40 linhas/3 KB")
    sub.add_parser("checar", help="valida formato e limites")
    sub.add_parser("propor", help="anota melhoria genérica para o autor do pacote").add_argument("texto", nargs="+")
    sub.add_parser("entregue", help="registra entrega no histórico do cliente").add_argument("descricao", nargs="+")
    return ap


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        try:
            f.reconfigure(encoding="utf-8")
        except Exception:
            pass
    a = montar().parse_args(argv)
    fn = {"mostrar": cmd_mostrar, "cliente": cmd_cliente, "temporada": cmd_temporada,
          "aprender": cmd_aprender, "candidatas": cmd_candidatas, "esquecer": cmd_esquecer, "compactar": cmd_compactar,
          "checar": cmd_checar, "propor": cmd_propor, "entregue": cmd_entregue}[a.cmd]
    try:
        fn(a)
    except Erro as e:
        print("erro: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
