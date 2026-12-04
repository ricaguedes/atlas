#!/usr/bin/env python3
"""Confere o pacote Atlas antes de publicar: frontmatter, orçamentos, referências, release, contagem de skills nos
textos públicos e dado pessoal/segredo.

Uso: python3 scripts/checar_pacote.py [--raiz PASTA] [--skill NOME ...] [--parcial] [--repo] [--exigir-proibidos]
  (sem --repo)  varre só o que vai para o repositório público (lista PUBLICO), na pasta de trabalho.
  --repo        a raiz é a cópia limpa (dist/repo): varre TUDO e reprova arquivo que não deveria estar lá.
  --listar-publico  imprime "origem<TAB>destino" de cada item publicado (usado pelo exportar_repo.sh).
Termos proibidos (nomes, empresa, nicho) vêm de FORA do repositório: variável ATLAS_PROIBIDOS (caminho do arquivo),
ou $ESTUDIO_DIR/proibidos.txt, ou ~/.config/estudio/proibidos.txt. Um termo por linha; '#' comenta.
Sai com código 1 se algo falhar. Linha com o marcador 'checar:ignore' é pulada na varredura.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import re
import sys
from pathlib import Path

ESPERADAS = ["atlas", "professor", "conteudo", "documentos", "fotos-produto", "estudio", "video", "video-editar", "video-motion", "video-roteiro", "video-audio",
             "video-3d", "video-ia", "video-vfx", "video-revisao", "planejamento-projeto-web",
             "web-escalar", "design", "migrar", "acervo", "app", "identidade", "criar-skill", "programar", "copy", "roteiro-viral", "roteiro", "criatividade", "artes", "thumbnail", "sabatina"]
MAX_DESC, MAX_LINHAS_PRINCIPAL, MAX_LINHAS_SUB = 500, 120, 150
# Etapas internas: só a skill `video` as chama (lê o SKILL.md delas); fora da lista que o assistente vê (menos contexto e
# nenhuma etapa disputando o pedido com a porta de entrada). Claude Code: `disable-model-invocation: true`.
INTERNAS = ["video-editar", "video-motion", "video-audio", "video-roteiro", "video-3d", "video-ia", "video-vfx", "video-revisao", "video-gameplay"]
MAX_REF_LINHAS, MAX_REFS, MAX_ARMADILHAS = 200, 5, 10
IGNORAR_DIRS = {"__pycache__", "node_modules", ".git", ".venv"}
REPO_HANDLE = "ricaguedes"
NOME_PLUGIN = "atlas"
PERMITIDOS = (REPO_HANDLE,)  # trechos públicos que contêm termo da lista (o usuário do GitHub): saem da linha antes de casar
# O que vai para o repositório público: (origem na pasta de trabalho, destino no repositório). Fonte única.
PUBLICO = [("skills", "skills"), ("README.md", "README.md"), ("README.pt-BR.md", "README.pt-BR.md"),
           ("LICENSE", "LICENSE"), ("LEIA-ME.txt", "LEIA-ME.txt"), ("CHANGELOG.md", "CHANGELOG.md"),
           ("VERSION", "VERSION"), ("instalar.sh", "instalar.sh"), ("instalar.ps1", "instalar.ps1"),
           ("desinstalar.sh", "desinstalar.sh"), ("desinstalar.ps1", "desinstalar.ps1"),
           (".gitignore", ".gitignore"), (".claude-plugin", ".claude-plugin"), (".codex-plugin", ".codex-plugin"),
           (".agents/plugins", ".agents/plugins"), ("evals", "evals"), ("ESPEC.md", "CONTRIBUTING.md"),
           ("scripts/checar_pacote.py", "scripts/checar_pacote.py"), ("scripts/empacotar.sh", "scripts/empacotar.sh"),
           ("scripts/exportar_repo.sh", "scripts/exportar_repo.sh"),
           ("scripts/proibidos.exemplo.txt", "scripts/proibidos.exemplo.txt")]
# Textos públicos (destino no repositório) cujo "N skills" tem de bater com a pasta skills/; os READMEs citam cada skill.
CONTAGEM = ["README.md", "README.pt-BR.md", "LEIA-ME.txt", "CHANGELOG.md", "CONTRIBUTING.md",
            ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", ".codex-plugin/plugin.json",
            ".agents/plugins/marketplace.json"]
CITAM_TODAS = ["README.md", "README.pt-BR.md"]
RE_N_SKILLS = re.compile(r"(?<![\w+-])(\d+)\s+skills\b", re.I)
# No repositório limpo, estes caminhos (relativos à raiz) não podem existir.
FORA_DO_REPO = ["docs", "_testes", "dist", "ESPEC.md", "scripts/proibidos.txt", "proibidos.txt"]
BINARIAS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".glb", ".gltf", ".vrm", ".mp4", ".mov", ".wav",
            ".mp3", ".ttf", ".otf", ".woff", ".woff2", ".zip", ".pyc", ".ico", ".pdf", ".bak", ".hdr"}

SEGREDOS = [
    ("chave sk-", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("chave Google AIza", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("token GitHub", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("token Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("chave AWS", re.compile(r"\bAKIA[0-9A-Z]{14,}")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.")),
    ("chave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("segredo atribuído", re.compile(
        r"(?i)\b(?:api[_-]?key|token|secret|password|senha)\b['\"]?\s*[:=]\s*['\"]?(?!\$|<|\{|%|your|seu|xxx|\.\.\.)"
        r"[A-Za-z0-9_\-+/=]{20,}")),
]
CHAVE_LONGA = re.compile(r"(?<![A-Za-z0-9_/.-])[A-Za-z0-9_]{32,}(?![A-Za-z0-9_/.-])")
PESSOAL = [
    ("caminho pessoal /Users/", re.compile(r"/Users/")),  # checar:ignore
    ("caminho pessoal C:\\Users\\", re.compile(r"[A-Za-z]:\\+Users\\+(?!%|\$|<)", re.I)),  # checar:ignore
    ("caminho pessoal /home/", re.compile(r"/home/(?!usuario\b|user\b|nome\b)\w+")),
    ("e-mail", re.compile(r"\b(?!(?:voce|seu|seuemail|you|your|nome|usuario|email|noreply)@)[\w.+-]+@(?!example\.)[\w-]+\.(?:[\w-]+\.)*[A-Za-z]{2,}\b")),
    ("variável exclusiva do Claude Code", re.compile(r"\$\{CLAUDE_")),
]
IPV4 = re.compile(r"(?<![\w.])((?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3})(?![\w.]|\.\d)")
IP_OK = ("127.", "0.0.0.0", "255.", "192.0.2.", "198.51.100.", "203.0.113.")  # loopback, máscara e faixas de documentação


class Rel:
    def __init__(self):
        self.erros, self.avisos = [], []

    def erro(self, onde, msg):
        self.erros.append("%s: %s" % (onde, msg))

    def aviso(self, onde, msg):
        self.avisos.append("%s: %s" % (onde, msg))


def ler(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def parse_frontmatter(texto: str):
    """(campos, erro). Mini-parser de YAML: aponta o que quebraria o carregamento."""
    ls = texto.split("\n")
    if not ls or ls[0].strip() != "---":
        return {}, "SKILL.md precisa começar com '---'"
    fim = next((i for i in range(1, len(ls)) if ls[i].strip() == "---"), None)
    if fim is None:
        return {}, "frontmatter sem '---' de fechamento"
    campos, i, bloco = {}, 1, ls[1:fim]
    j = 0
    while j < len(bloco):
        l = bloco[j]
        if not l.strip():
            j += 1
            continue
        if l[0] in " \t":
            return {}, "indentação inesperada no frontmatter: %r" % l[:40]
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", l)
        if not m:
            return {}, "linha inválida no frontmatter: %r" % l[:60]
        k, v = m.group(1), m.group(2)
        cont = []
        while j + 1 < len(bloco) and bloco[j + 1][:1] in (" ", "\t"):
            j += 1
            cont.append(bloco[j].strip())
        if v[:1] in (">", "|"):
            v = (" " if v[0] == ">" else "\n").join(cont)
        else:
            if cont:
                v = (v + " " + " ".join(cont)).strip()
            if v[:1] == "'":
                if len(v) < 2 or v[-1] != "'" or "'" in v[1:-1].replace("''", ""):
                    return {}, "'%s': aspas simples mal fechadas ou apóstrofo sem duplicar" % k
                v = v[1:-1].replace("''", "'")
            elif v[:1] == '"':
                if len(v) < 2 or v[-1] != '"' or re.search(r'(?<!\\)"', v[1:-1]):
                    return {}, "'%s': aspas duplas mal fechadas" % k
                v = v[1:-1].replace('\\"', '"')
            elif re.search(r":\s|\s#", v) or v[:1] in "[{*&!%@`":
                return {}, "'%s': valor sem aspas com ': ' ou ' #' quebra o YAML; use aspas simples" % k
        campos[k] = v
        j += 1
    return campos, ""


def secao_armadilhas(texto: str):
    ls, itens, dentro = texto.split("\n"), 0, False
    achou = False
    for l in ls:
        if re.match(r"^#{1,6}\s+Armadilhas\b", l):
            dentro, achou = True, True
            continue
        if dentro and re.match(r"^#{1,6}\s", l):
            break
        if dentro and re.match(r"^(?:[-*]|\d+[.)])\s+\S", l):
            itens += 1
    return achou, itens


RE_REF = re.compile(
    r"(?<![\w/.<>-])(?:<skills>/([a-z0-9-]+)/|([a-z0-9-]+)/(?=(?:references|scripts|assets)/))?"
    r"((?:references|scripts|assets)/[A-Za-z0-9_./-]*[A-Za-z0-9_/])")


def checar_referencias(skill: Path, arquivo: Path, skills_dir: Path, rel: Rel):
    nomes = {p.name for p in skills_dir.iterdir() if p.is_dir()}
    for n, l in enumerate(ler(arquivo).split("\n"), 1):
        for m in RE_REF.finditer(l):
            pref = m.group(1) or (m.group(2) if m.group(2) in nomes else None)
            if m.group(2) and m.group(2) not in nomes and not m.group(1):
                continue  # 'algo/references/x' de um projeto do usuário, não da skill
            caminho = m.group(3)
            if any(c in caminho for c in "*<{") or caminho.endswith("..."):
                continue
            alvo = (skills_dir / pref / caminho) if pref else (skill / caminho)
            if not alvo.exists():
                rel.erro("%s:%d" % (arquivo.relative_to(skills_dir.parent), n),
                         "referência inexistente: %s" % (("%s/" % pref if pref else "") + caminho))


def checar_skill(skill: Path, skills_dir: Path, rel: Rel):
    nome = skill.name
    md = skill / "SKILL.md"
    if not md.exists():
        rel.erro(nome, "sem SKILL.md")
        return
    texto = ler(md)
    campos, err = parse_frontmatter(texto)
    if err:
        rel.erro(nome + "/SKILL.md", err)
        return
    if campos.get("name") != nome:
        rel.erro(nome + "/SKILL.md", "name '%s' diferente do nome da pasta" % campos.get("name"))
    if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", nome) or len(nome) > 64:
        rel.erro(nome, "nome de pasta inválido (minúsculas, números e hífen, até 64)")
    escondida = str(campos.get("disable-model-invocation", "")).lower() == "true"
    if escondida != (nome in INTERNAS):
        rel.erro(nome + "/SKILL.md", "etapa interna precisa de `disable-model-invocation: true`" if nome in INTERNAS
                 else "só as etapas internas (INTERNAS) ficam fora da lista do assistente")
    d = campos.get("description", "").strip()
    if not d:
        rel.erro(nome + "/SKILL.md", "sem description")
    elif len(d) > MAX_DESC:
        rel.erro(nome + "/SKILL.md", "description com %d caracteres (máximo %d)" % (len(d), MAX_DESC))
    linhas = len(texto.rstrip("\n").split("\n"))
    limite = MAX_LINHAS_PRINCIPAL if nome == "video" else MAX_LINHAS_SUB
    if linhas > limite:
        rel.erro(nome + "/SKILL.md", "%d linhas (máximo %d)" % (linhas, limite))
    achou, itens = secao_armadilhas(texto)
    if achou and itens > MAX_ARMADILHAS:
        rel.erro(nome + "/SKILL.md", "seção Armadilhas com %d itens (máximo %d); consolide" % (itens, MAX_ARMADILHAS))
    refs = sorted((skill / "references").glob("*.md")) if (skill / "references").is_dir() else []
    if len(refs) > MAX_REFS:
        rel.erro(nome + "/references", "%d arquivos (máximo %d)" % (len(refs), MAX_REFS))
    for r in refs:
        n = len(ler(r).rstrip("\n").split("\n"))
        if n > MAX_REF_LINHAS:
            rel.erro("%s/references/%s" % (nome, r.name), "%d linhas (máximo %d)" % (n, MAX_REF_LINHAS))
        for m in RE_REF.finditer(ler(r)):
            if m.group(3).startswith("references/") and m.group(3) != "references/" + r.name and not m.group(1):
                rel.aviso("%s/references/%s" % (nome, r.name),
                          "aponta para outra reference (%s); mantenha 1 nível" % m.group(3))
                break
    for f in [md] + refs:
        checar_referencias(skill, f, skills_dir, rel)


def _texto(p: Path) -> bool:
    return p.is_file() and not (set(p.parts) & IGNORAR_DIRS) and p.suffix.lower() not in BINARIAS \
        and p.stat().st_size < 2_000_000


def itens_publicos(raiz: Path):
    """(origem, destino) dos itens do PUBLICO que existem na pasta de trabalho."""
    return [(raiz / o, d) for o, d in PUBLICO if (raiz / o).exists()]


def arquivos_texto(raiz: Path, repo: bool):
    if repo:  # cópia limpa: tudo o que está lá vai para o GitHub
        for p in sorted(raiz.rglob("*")):
            if _texto(p):
                yield p
        return
    for origem, _ in itens_publicos(raiz):
        for p in ([origem] if origem.is_file() else sorted(origem.rglob("*"))):
            if _texto(p):
                yield p


def arquivo_proibidos():
    """Caminho do arquivo de termos proibidos (fora do repositório) ou None."""
    cand = []
    if os.environ.get("ATLAS_PROIBIDOS"):
        cand.append(Path(os.environ["ATLAS_PROIBIDOS"]).expanduser())
    if os.environ.get("ESTUDIO_DIR"):
        cand.append(Path(os.environ["ESTUDIO_DIR"]).expanduser() / "proibidos.txt")
    cand.append(Path.home() / ".config" / "estudio" / "proibidos.txt")
    return next((c for c in cand if c.is_file()), None)


def proibidos_extras():
    termos = {getpass.getuser().lower(), Path.home().name.lower()} - {"", "root", "user", "usuario"}
    f = arquivo_proibidos()
    if f:
        termos |= {l.strip().lower() for l in ler(f).split("\n") if l.strip() and not l.lstrip().startswith("#")}
    return sorted(t for t in termos if len(t) >= 3)


def varrer(raiz: Path, rel: Rel, repo: bool, exigir_proibidos: bool):
    f = arquivo_proibidos()
    if not f:
        msg = "lista de termos proibidos não encontrada (ATLAS_PROIBIDOS ou ~/.config/estudio/proibidos.txt); só o usuário local é checado"
        (rel.erro if exigir_proibidos else rel.aviso)("proibidos", msg)
    extras = proibidos_extras()
    for p in arquivos_texto(raiz, repo):
        onde = str(p.relative_to(raiz))
        for n, l in enumerate(ler(p).split("\n"), 1):
            if "checar:ignore" in l:
                continue
            for ok in PERMITIDOS:
                l = l.replace(ok, "")
            for rotulo, rx in PESSOAL + SEGREDOS:
                if rx.search(l):
                    rel.erro("%s:%d" % (onde, n), "possível %s" % rotulo)
            for m in IPV4.finditer(l):
                if not m.group(1).startswith(IP_OK):
                    rel.erro("%s:%d" % (onde, n), "possível endereço IP: %s" % m.group(1))
            for m in CHAVE_LONGA.finditer(l):
                s = m.group(0)
                if re.search(r"[a-z]", s) and re.search(r"[A-Z]", s) and re.search(r"\d", s):
                    rel.erro("%s:%d" % (onde, n), "possível chave longa: %s…" % s[:8])
            baixo = l.lower()
            for t in extras:
                if t in baixo:
                    rel.erro("%s:%d" % (onde, n), "termo proibido (nome/usuário local/lista externa)")


def checar_repo_limpo(raiz: Path, rel: Rel):
    """Cópia limpa: nada de docs, testes, lista de termos, zip, backup ou lixo."""
    for c in FORA_DO_REPO:
        if (raiz / c).exists():
            rel.erro(c, "não pode ir para o repositório público")
    for p in sorted(raiz.rglob("*")):
        if not p.is_file():
            continue
        r = p.relative_to(raiz)
        if (set(r.parts) & (IGNORAR_DIRS - {".git"})) or p.name in (".DS_Store", ".pacote-estudio", ".atlas") \
                or p.suffix in (".bak", ".zip", ".pyc", ".tmp"):
            rel.erro(str(r), "lixo ou artefato local no repositório")
        elif p.suffix.lower() in BINARIAS:
            rel.aviso(str(r), "arquivo binário (confira se é necessário)")
        if p.stat().st_size > 1_000_000:
            rel.aviso(str(r), "arquivo com mais de 1 MB")


def json_de(p: Path, rel: Rel):
    if not p.exists():
        rel.erro(str(p.name), "ausente")
        return None
    try:
        return json.loads(ler(p))
    except ValueError as e:
        rel.erro(str(p.name), "JSON inválido: %s" % e)
        return None


def checar_versao(raiz: Path, rel: Rel):
    v = ler(raiz / "VERSION").strip() if (raiz / "VERSION").exists() else ""
    if not re.match(r"^\d+\.\d+\.\d+$", v):
        rel.erro("VERSION", "ausente ou fora do formato X.Y.Z")
        return
    mans = {f: json_de(raiz / f, rel) for f in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
                                                ".codex-plugin/plugin.json")}
    for f, dados in mans.items():
        if not dados:
            continue
        vs = [dados.get("version")] + [x.get("version") for x in dados.get("plugins", []) if isinstance(x, dict)]
        for x in vs:
            if x not in (None, v):
                rel.erro(f, "versão %s diferente de VERSION (%s)" % (x, v))
    for f in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
        d = mans.get(f)
        if d:
            if d.get("name") != NOME_PLUGIN:
                rel.erro(f, "name deve ser '%s'" % NOME_PLUGIN)
            if d.get("license") != "MIT":
                rel.erro(f, "license deve ser MIT")
            if REPO_HANDLE not in json.dumps(d):
                rel.erro(f, "homepage/repository do repositório público ausente")
    m = mans.get(".claude-plugin/marketplace.json")
    if m:
        ent = [x.get("name") for x in m.get("plugins", []) if isinstance(x, dict)]
        if NOME_PLUGIN not in ent:
            rel.erro(".claude-plugin/marketplace.json", "nenhum plugin '%s' listado" % NOME_PLUGIN)
        if not m.get("name") or not isinstance(m.get("owner"), dict):
            rel.erro(".claude-plugin/marketplace.json", "faltam name e owner")
    cl = ler(raiz / "CHANGELOG.md") if (raiz / "CHANGELOG.md").exists() else ""
    if not re.search(r"^## \[?%s\]?" % re.escape(v), cl, re.M):
        rel.erro("CHANGELOG.md", "sem seção para a versão %s" % v)
    lic = ler(raiz / "LICENSE") if (raiz / "LICENSE").exists() else ""
    if "MIT License" not in lic or "Permission is hereby granted" not in lic:
        rel.erro("LICENSE", "ausente ou não é a licença MIT")
    for f in ("README.md", "README.pt-BR.md", "LEIA-ME.txt", "instalar.sh", "instalar.ps1", "desinstalar.sh",
              "desinstalar.ps1"):
        if not (raiz / f).exists():
            rel.erro(f, "ausente")


def caminho_publico(raiz: Path, destino: str, repo: bool) -> Path:
    """Arquivo publicado como `destino`: na cópia limpa é o próprio destino; na pasta de trabalho, a origem do PUBLICO."""
    if repo:
        return raiz / destino
    for o, d in PUBLICO:
        if d == destino:
            return raiz / o
        if destino.startswith(d + "/"):
            return raiz / o / destino[len(d) + 1:]
    return raiz / destino


def checar_contagem(raiz: Path, nomes: list, repo: bool, rel: Rel):
    """Todo "N skills" dos textos públicos e manifestos = número de pastas em skills/; os READMEs citam cada skill."""
    for destino in CONTAGEM:
        p = caminho_publico(raiz, destino, repo)
        if not p.exists():
            continue
        linhas = ler(p).split("\n")
        if p.name == "CHANGELOG.md":  # só a versão mais recente; as antigas guardam o número da época
            ini = next((i for i, x in enumerate(linhas) if x.startswith("## ")), 0)
            fim = next((i for i, x in enumerate(linhas) if i > ini and x.startswith("## ")), len(linhas))
            linhas = linhas[:fim]
        for n, l in enumerate(linhas, 1):
            for m in RE_N_SKILLS.finditer(l):
                if int(m.group(1)) != len(nomes):
                    rel.erro("%s:%d" % (destino, n), "diz %s skills; skills/ tem %d" % (m.group(1), len(nomes)))
    for destino in CITAM_TODAS:
        p = caminho_publico(raiz, destino, repo)
        if p.exists():
            texto = ler(p)
            faltam = [s for s in nomes if "`%s`" % s not in texto]
            if faltam:
                rel.erro(destino, "não cita as skills: %s" % ", ".join(faltam))


def checar_evals(raiz: Path, nomes: list, rel: Rel):
    p = raiz / "evals" / "disparo.json"
    if not p.exists():
        rel.erro("evals/disparo.json", "ausente")
        return
    try:
        lista = json.loads(ler(p))
        casos = {c["skill"]: c for c in lista}
    except (ValueError, KeyError, TypeError) as e:
        rel.erro("evals/disparo.json", "formato inválido: %s" % e)
        return
    for n in nomes:
        c = casos.get(n)
        if not c:
            rel.erro("evals/disparo.json", "sem caso para a skill '%s'" % n)
        elif len(c.get("deve", [])) < 3 or len(c.get("nao_deve", [])) < 2:
            rel.erro("evals/disparo.json", "'%s' precisa de 3 frases em deve e 2 em nao_deve" % n)
    dono = {}
    for c in lista:
        for fr in c.get("deve", []):
            k = fr.strip().lower()
            if k in dono and dono[k] != c["skill"]:
                rel.erro("evals/disparo.json", "frase em 'deve' de duas skills (%s e %s): %r" % (dono[k], c["skill"], fr[:50]))
            dono[k] = c["skill"]
    for c in lista:
        for fr in c.get("nao_deve", []):
            if dono.get(fr.strip().lower()) == c["skill"]:
                rel.erro("evals/disparo.json", "frase em 'deve' e 'nao_deve' da mesma skill (%s): %r" % (c["skill"], fr[:50]))


def checar_pressao(raiz: Path, rel: Rel):
    """evals/pressao.json (opcional): cenários de pressão com o comportamento esperado."""
    p = raiz / "evals" / "pressao.json"
    if not p.exists():
        return
    try:
        casos = json.loads(ler(p))
        assert isinstance(casos, list) and casos
        for c in casos:
            faltam = {"id", "skill", "pedido", "esperado", "inaceitavel"} - set(c)
            if faltam:
                rel.erro("evals/pressao.json", "caso %r sem os campos %s" % (c.get("id"), sorted(faltam)))
            elif not (raiz / "skills" / c["skill"]).is_dir():
                rel.erro("evals/pressao.json", "caso %r aponta para skill inexistente '%s'" % (c["id"], c["skill"]))
    except (ValueError, AssertionError, AttributeError, TypeError) as e:
        rel.erro("evals/pressao.json", "formato inválido: %s" % e)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Confere o pacote de skills antes de gerar o zip.")
    ap.add_argument("--raiz", default=str(Path(__file__).resolve().parent.parent), help="pasta do pacote")
    ap.add_argument("--skill", action="append", help="confere só esta skill (repita para várias)")
    ap.add_argument("--parcial", action="store_true", help="não exige todas as skills do mapa nem os arquivos de release")
    ap.add_argument("--repo", action="store_true", help="a raiz é a cópia limpa para o GitHub: varre tudo e reprova o que não deve estar lá")
    ap.add_argument("--exigir-proibidos", action="store_true", help="falha se a lista externa de termos proibidos não existir")
    ap.add_argument("--listar-publico", action="store_true", help="imprime origem<TAB>destino do que vai para o repositório e sai")
    a = ap.parse_args(argv)
    if a.listar_publico:
        for o, d in PUBLICO:
            print("%s\t%s" % (o, d))
        return 0
    raiz = Path(a.raiz).resolve()
    sd = raiz / "skills"
    rel = Rel()
    if not sd.is_dir():
        print("ERRO sem pasta skills/ em %s" % raiz)
        return 1
    pastas = sorted(p for p in sd.iterdir() if p.is_dir() and p.name not in IGNORAR_DIRS)
    if a.skill:
        pastas = [p for p in pastas if p.name in a.skill]
    for p in pastas:
        checar_skill(p, sd, rel)
    if not a.skill:
        if not a.parcial:
            for n in ESPERADAS:
                if not (sd / n).is_dir():
                    rel.erro("skills/" + n, "skill do mapa não existe")
            checar_versao(raiz, rel)
            checar_contagem(raiz, [p.name for p in pastas], a.repo, rel)
        checar_evals(raiz, [p.name for p in pastas], rel) if not a.parcial else None
        checar_pressao(raiz, rel)
        if a.repo:
            checar_repo_limpo(raiz, rel)
        varrer(raiz, rel, a.repo, a.exigir_proibidos)
    for p in pastas:
        e = [x for x in rel.erros if re.match(r"^(skills/)?%s[/:]" % re.escape(p.name), x)]
        print("%s %s" % ("FALHA" if e else "ok   ", p.name))
    for x in rel.avisos:
        print("AVISO " + x)
    for x in rel.erros:
        print("ERRO  " + x)
    print("\n%d skill(s) vistas, %d erro(s), %d aviso(s)." % (len(pastas), len(rel.erros), len(rel.avisos)))
    return 1 if rel.erros else 0


if __name__ == "__main__":
    sys.exit(main())
