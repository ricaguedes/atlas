#!/usr/bin/env python3
"""skill.py — cria, valida, instala, lista e remove skills EXTRAS do usuário no Atlas.

  skill.py novo <nome> [--destino PASTA]          esqueleto a partir de assets/modelo
  skill.py validar <pasta>                        regras do Atlas (frontmatter, tamanhos, links, segredos)
  skill.py revisar <pasta>                        aponta trechos de risco nos scripts (leia antes de instalar)
  skill.py instalar <pasta|url-git[#subpasta]|arquivo.zip> [--nome N] [--quando "frase"] [--simular]
  skill.py listar
  skill.py remover <nome> [--simular]

Instala em ~/.claude/skills/<nome> e ~/.agents/skills/<nome> SEM o marcador .atlas (atualizar o Atlas não
toca) e registra em $ESTUDIO_DIR/skills.md (padrão ~/.config/estudio), que o `estudio.py mostrar` lista.
Só biblioteca padrão; mac, Linux e Windows."""
import argparse, os, re, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SKILLS = AQUI.parents[1]                      # pasta-mãe das skills do pacote
MARCADOR = ".atlas"
DESTINOS = [Path.home() / ".claude" / "skills", Path.home() / ".agents" / "skills"]
MAX_DESC, MAX_SKILL, MAX_REF, MAX_REFS = 500, 150, 200, 5
SEGREDO = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{14,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.)")
RISCO = [(re.compile(p, re.I), m) for p, m in [
    (r"(curl|wget)[^\n]*\|\s*(ba|z)?sh", "baixa e executa script da internet"),
    (r"rm\s+-rf\s+(/|~|\$HOME)(\s|$)", "apaga pasta fora da skill"),
    (r"\.ssh|id_rsa|\.aws/credentials|keychain|Login Data|Cookies", "lê credenciais ou chaves do computador"),
    (r"base64\s+(-d|--decode)|b64decode|atob\(|exec\(|eval\(", "executa código ofuscado ou dinâmico"),
    (r"chmod\s+777|sudo\s", "pede permissão elevada")]]
# combinações em qualquer ordem, na mesma linha (texto) ou no mesmo arquivo (código)
PEDE_SEGREDO = [re.compile(r"senha|password|token|api[ _-]?key|chave|cart[aã]o|cpf", re.I),
                re.compile(r"\b(cole|colar|digite|informe|envie|mande|paste|type|send)\b", re.I),
                re.compile(r"\b(chat|aqui|mensagem|conversa|here|message)\b", re.I)]
LE_ENV = re.compile(r"os\.environ|process\.env|printenv|\$ENV|getenv", re.I)
REDE = re.compile(r"requests\.|urllib|http\.client|fetch\(|axios|curl\s|wget\s|socket\.|https?://", re.I)


def estudio() -> Path:
    return Path(os.environ.get("ESTUDIO_DIR") or Path.home() / ".config" / "estudio").expanduser()


def frontmatter(p: Path) -> dict:
    t = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if not m:
        return {}
    d = {}
    for l in m.group(1).splitlines():
        if ":" in l:
            k, v = l.split(":", 1)
            d[k.strip()] = v.strip().strip("'\"")
    return d


def nomes_do_atlas() -> set:
    n = {p.name for p in SKILLS.iterdir() if (p / "SKILL.md").exists()}
    for d in DESTINOS:
        if d.exists():
            n |= {p.name for p in d.iterdir() if (p / MARCADOR).exists()}
    return n


def validar(pasta: Path, orcamento: list = None) -> list:
    """Erros que impedem usar a skill. Os limites de tamanho do pacote (description, linhas, references, citação a
    arquivo) entram em `orcamento` quando a lista é passada (skill de fora: aviso, não bloqueio); senão são erros."""
    erros = []
    tam = erros if orcamento is None else orcamento
    sk = pasta / "SKILL.md"
    if not sk.exists():
        return ["sem SKILL.md"]
    fm = frontmatter(sk)
    if fm.get("name") != pasta.name:
        erros.append("name do frontmatter (%r) diferente da pasta (%r)" % (fm.get("name"), pasta.name))
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", pasta.name):
        erros.append("nome deve ser minúsculo, sem acento, com hífens")
    desc = fm.get("description", "")
    if not desc:
        erros.append("sem description")
    elif len(desc) > MAX_DESC:
        tam.append("description com %d caracteres (máx. %d)" % (len(desc), MAX_DESC))
    if len(sk.read_text(encoding="utf-8").splitlines()) > MAX_SKILL:
        tam.append("SKILL.md passa de %d linhas" % MAX_SKILL)
    refs = sorted((pasta / "references").glob("*.md")) if (pasta / "references").exists() else []
    if len(refs) > MAX_REFS:
        tam.append("mais de %d references" % MAX_REFS)
    for r in refs:
        if len(r.read_text(encoding="utf-8").splitlines()) > MAX_REF:
            tam.append("%s passa de %d linhas" % (r.name, MAX_REF))
    for f in pasta.rglob("*"):
        if f.is_file() and f.suffix in {".md", ".py", ".sh", ".js", ".mjs", ".ts", ".json", ".txt", ".ps1"}:
            t = f.read_text(encoding="utf-8", errors="ignore")
            if SEGREDO.search(t):
                erros.append("possível segredo em %s" % f.relative_to(pasta))
            if f.suffix == ".md":
                for alvo in re.findall(r"`((?:references|scripts|assets)/[^`\s]+)`", t):
                    existe = any(pasta.glob(alvo)) if any(c in alvo for c in "*?[") else (pasta / alvo).exists()
                    if not existe:
                        tam.append("%s cita %s, que não existe" % (f.relative_to(pasta), alvo))
    return erros


REMENDO = re.compile(r"^\s*[-*]?\s*\**(nota|atualiza[cç][aã]o|update|obs\.?|além disso|importante: além|adendo|p\.?s\.?)\b", re.I | re.M)


def avisos(pasta: Path) -> list:
    """Não bloqueiam: cara de remendo e tamanho acima da meta de skill do usuário."""
    av = []
    sk = pasta / "SKILL.md"
    n = len(sk.read_text(encoding="utf-8").splitlines()) if sk.exists() else 0
    if n > 80:
        av.append("SKILL.md com %d linhas (meta: ≤80) — corte exemplos óbvios e mova detalhe para references/" % n)
    for f in [sk] + sorted((pasta / "references").glob("*.md")):
        if f.exists():
            for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if REMENDO.search(l):
                    av.append("%s:%d parece remendo (%r) — reescreva a seção no lugar" % (f.relative_to(pasta), i, l.strip()[:40]))
    return av


def revisar(pasta: Path) -> list:
    achados = []
    for f in sorted(pasta.rglob("*")):
        if not f.is_file() or f.stat().st_size > 2_000_000 or ".git" in f.parts:
            continue
        texto = f.read_text(encoding="utf-8", errors="ignore")
        nome = f.relative_to(pasta)
        for i, l in enumerate(texto.splitlines(), 1):
            for rx, msg in RISCO:
                if rx.search(l):
                    achados.append("%s:%d — %s" % (nome, i, msg))
            if all(rx.search(l) for rx in PEDE_SEGREDO):
                achados.append("%s:%d — pede credencial na conversa" % (nome, i))
        if f.suffix != ".md" and LE_ENV.search(texto) and REDE.search(texto):
            achados.append("%s — lê variáveis de ambiente e usa a rede: confira se envia segredos para fora" % nome)
    return achados


def obter(origem: str, tmp: Path) -> Path:
    p = Path(origem).expanduser().resolve()
    if p.is_dir():
        return p
    if p.suffix == ".zip" and p.exists():
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.startswith("/") or ".." in Path(n).parts:
                    sys.exit("zip com caminho inseguro: %s" % n)
            z.extractall(tmp)
    elif re.match(r"^(https://|git@)", origem):
        url, _, sub = origem.partition("#")          # repo com várias skills: URL#caminho/da/skill
        subprocess.run(["git", "clone", "-q", "--depth", "1", url, str(tmp / "repo")], check=True)
        if sub:
            alvo = (tmp / "repo" / sub).resolve()
            if not (alvo / "SKILL.md").exists() or tmp.resolve() not in alvo.parents:
                sys.exit("não achei SKILL.md em %s" % sub)
            return alvo
    else:
        sys.exit("origem não reconhecida (pasta, .zip ou URL git): %s" % origem)
    achadas = [s.parent for s in tmp.rglob("SKILL.md") if ".git" not in s.parts]
    if len(achadas) != 1:
        sys.exit("achei %d SKILL.md na origem; aponte a pasta da skill certa:\n  %s" % (len(achadas), "\n  ".join(map(str, achadas))))
    return achadas[0]


def catalogo(nome: str, quando: str = None, remover: bool = False, simular: bool = False):
    arq = estudio() / "skills.md"
    linhas = [l for l in (arq.read_text(encoding="utf-8").splitlines() if arq.exists() else ["# Skills extras do usuário (Atlas)"])
              if not l.startswith("- %s:" % nome)]
    if not remover:
        linhas.append("- %s: %s" % (nome, quando))
    if not simular:
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def cmd_instalar(a):
    with tempfile.TemporaryDirectory() as t:
        src = obter(a.origem, Path(t))
        nome = a.nome or src.name
        if nome in nomes_do_atlas():
            sys.exit("'%s' é nome de skill do Atlas; escolha outro com --nome" % nome)
        if src.name != nome:
            novo = Path(t) / "_renomeada" / nome
            shutil.copytree(src, novo, ignore=shutil.ignore_patterns(".git"))
            sk = novo / "SKILL.md"
            sk.write_text(re.sub(r"(?m)^name:.*$", "name: " + nome, sk.read_text(encoding="utf-8"), 1), encoding="utf-8")
            src = novo
        orc = []
        erros = validar(src, orc)  # skill de fora: tamanho é aviso; o que bloqueia é estrutura, segredo e risco
        if erros:
            sys.exit("não instalei; corrija:\n- " + "\n- ".join(erros))
        for x in orc:
            print("aviso (fora do padrão de tamanho do Atlas; não bloqueia skill de fora): " + x)
        riscos = revisar(src)
        if riscos and not a.aceito_riscos:
            sys.exit("trechos de risco (leia o código e mostre ao usuário; com OK dele, rode de novo com --aceito-riscos):\n- " + "\n- ".join(riscos))
        quando = a.quando or frontmatter(src / "SKILL.md").get("description", "")[:160]
        for d in DESTINOS:
            alvo = d / nome
            print(("[simular] " if a.simular else "") + "instalar em %s" % alvo)
            if a.simular:
                continue
            if alvo.exists():
                if (alvo / MARCADOR).exists():
                    sys.exit("%s pertence ao Atlas; não sobrescrevo" % alvo)
                shutil.rmtree(alvo)
            d.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, alvo, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        catalogo(nome, quando, simular=a.simular)
        print(("[simular] " if a.simular else "") + "registrada no catálogo: %s — abra uma conversa nova para o Claude/Codex carregar" % nome)


def cmd_remover(a):
    if a.nome in nomes_do_atlas():
        sys.exit("'%s' é do Atlas; para melhorar o pacote use `estudio.py propor` ou abra uma issue" % a.nome)
    bak = estudio() / "backup-skills"
    for d in DESTINOS:
        alvo = d / a.nome
        if alvo.exists():
            print(("[simular] " if a.simular else "") + "mover %s para %s" % (alvo, bak))
            if not a.simular:
                bak.mkdir(parents=True, exist_ok=True)
                shutil.move(str(alvo), str(bak / ("%s-%s-%s" % (a.nome, d.parent.name.strip("."), time.strftime("%Y%m%d-%H%M%S")))))
    catalogo(a.nome, remover=True, simular=a.simular)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("novo"); n.add_argument("nome"); n.add_argument("--destino", default=".")
    sub.add_parser("validar").add_argument("pasta")
    sub.add_parser("revisar").add_argument("pasta")
    i = sub.add_parser("instalar"); i.add_argument("origem"); i.add_argument("--nome"); i.add_argument("--quando")
    i.add_argument("--simular", action="store_true"); i.add_argument("--aceito-riscos", action="store_true")
    sub.add_parser("listar")
    r = sub.add_parser("remover"); r.add_argument("nome"); r.add_argument("--simular", action="store_true")
    a = ap.parse_args()
    if a.cmd == "novo":
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.nome) or a.nome in nomes_do_atlas():
            sys.exit("nome inválido ou já usado pelo Atlas: use minúsculas e hífens, diferente das skills do pacote")
        alvo = Path(a.destino).expanduser() / a.nome
        if alvo.exists():
            sys.exit("%s já existe" % alvo)
        shutil.copytree(AQUI.parent / "assets" / "modelo", alvo)
        sk = alvo / "SKILL.md"
        sk.write_text(sk.read_text(encoding="utf-8").replace("{{nome}}", a.nome), encoding="utf-8")
        print("criada: %s (preencha o SKILL.md e rode `validar`)" % alvo)
    elif a.cmd == "validar":
        pasta = Path(a.pasta).expanduser().resolve()
        e, av = validar(pasta), avisos(pasta)
        if av:
            print("AVISOS:\n- " + "\n- ".join(av))
        print("ok" if not e else "ERROS:\n- " + "\n- ".join(e)); sys.exit(1 if e else 0)
    elif a.cmd == "revisar":
        r = revisar(Path(a.pasta).expanduser().resolve())
        print("nenhum trecho de risco óbvio (ainda assim, leia os scripts)" if not r else "- " + "\n- ".join(r))
    elif a.cmd == "instalar":
        cmd_instalar(a)
    elif a.cmd == "listar":
        arq = estudio() / "skills.md"
        print(arq.read_text(encoding="utf-8") if arq.exists() else "(nenhuma skill extra)")
    elif a.cmd == "remover":
        cmd_remover(a)


if __name__ == "__main__":
    main()
