#!/usr/bin/env python3
"""Paridade: roda os mesmos casos no ANTIGO e no NOVO e compara a saída normalizada.

Alvo = URL base (http/https) ou comando de shell (recebe a entrada no stdin; CASO_ID no ambiente).
Casos = arquivo JSONL, um objeto por linha:
  comando: {"id": "c1", "entrada": "texto ou objeto JSON"}
  HTTP:    {"id": "c1", "metodo": "POST", "caminho": "/rota?x=1", "corpo": {...}, "cabecalhos": {...}}
Compara status (HTTP ou código de saída) + corpo. JSON: tira campos ignorados, troca uuid por
<uuid:N> (ordem de aparição) e data-hora por <data-hora>, ordena chaves.

Saída: 0 = PARIDADE | 1 = DIVERGE | 2 = SEM PROVA (só 0×0 ou só erro dos dois lados) | 3 = uso errado.
Exemplos:
  comparar.py --antigo "python3 calc_velho.py" --novo "python3 calc_novo.py" --casos casos.jsonl
  comparar.py --antigo https://velho.exemplo --novo http://localhost:8081 --casos rotas.jsonl \\
      --cabecalho-novo 'Authorization: Bearer $TOKEN_TESTE' --ignorar request_id
  comparar.py --antigo 'sqlite3 -json velho.db' --novo 'sqlite3 -json novo.db' --casos consultas.jsonl
Não use contra produção com efeito: aponte o novo para a cópia com efeitos externos desligados.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

UUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
DATAHORA = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?")
VAZIOS = {"", "null", "[]", "{}", '""'}


def ler_casos(caminho: str) -> list:
    casos = []
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                continue
            try:
                c = json.loads(linha)
            except ValueError as e:
                raise SystemExit("ERRO %s:%d não é JSON: %s" % (caminho, n, e))
            if not isinstance(c, dict):
                raise SystemExit("ERRO %s:%d precisa ser um objeto" % (caminho, n))
            c.setdefault("id", "linha%d" % n)
            casos.append(c)
    return casos


def cabecalhos(lista) -> dict:
    out = {}
    for h in lista or []:
        nome, _, valor = h.partition(":")
        out[nome.strip()] = os.path.expandvars(valor.strip())
    return out


def rodar_http(base: str, caso: dict, extra: dict, timeout: float) -> dict:
    corpo = caso.get("corpo")
    dados = None if corpo is None else (corpo if isinstance(corpo, str) else json.dumps(corpo)).encode()
    hs = {"Content-Type": "application/json"} if dados is not None else {}
    hs.update(extra)
    hs.update(caso.get("cabecalhos") or {})
    req = urllib.request.Request(base.rstrip("/") + caso.get("caminho", "/"), data=dados, headers=hs,
                                 method=caso.get("metodo", "POST" if dados is not None else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"status": r.status, "erro": r.status >= 400, "corpo": r.read().decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "erro": True, "corpo": e.read().decode("utf-8", "replace")}
    except (urllib.error.URLError, OSError) as e:
        return {"status": "erro-rede", "erro": True, "corpo": str(getattr(e, "reason", e))}


def rodar_comando(cmd: str, caso: dict, timeout: float) -> dict:
    entrada = caso.get("entrada", "")
    if not isinstance(entrada, str):
        entrada = json.dumps(entrada, ensure_ascii=False)
    env = dict(os.environ, CASO_ID=str(caso["id"]))
    try:
        r = subprocess.run(cmd, shell=True, input=entrada, capture_output=True, text=True,
                           timeout=timeout, env=env)
        return {"status": r.returncode, "erro": r.returncode != 0, "corpo": r.stdout}
    except subprocess.TimeoutExpired:
        return {"status": "tempo-esgotado", "erro": True, "corpo": ""}


class Normalizador:
    def __init__(self, a):
        self.ignorar = set(a.ignorar or [])
        self.mascaras = [re.compile(m) for m in a.mascarar or []]
        self.casas, self.ordem_livre, self.datas = a.casas, a.ordem_livre, not a.manter_datas

    def texto(self, s: str, uuids: dict) -> str:
        if self.ordem_livre:  # numerar pela ordem de aparição dependeria da ordem
            s = UUID.sub("<uuid>", s)
        else:
            s = UUID.sub(lambda m: "<uuid:%d>" % uuids.setdefault(m.group(0).lower(), len(uuids) + 1), s)
        if self.datas:
            s = DATAHORA.sub("<data-hora>", s)
        for m in self.mascaras:
            s = m.sub("<mascarado>", s)
        return s

    def valor(self, v, uuids: dict, caminho: str = ""):
        if isinstance(v, dict):
            return {k: self.valor(x, uuids, caminho + "." + k if caminho else k) for k, x in sorted(v.items())
                    if k not in self.ignorar and (caminho + "." + k if caminho else k) not in self.ignorar}
        if isinstance(v, list):
            itens = [self.valor(x, uuids, caminho) for x in v]
            return sorted(itens, key=lambda x: json.dumps(x, sort_keys=True)) if self.ordem_livre else itens
        if isinstance(v, float) and self.casas is not None:
            return round(v, self.casas)
        if isinstance(v, str):
            return self.texto(v, uuids)
        return v

    def __call__(self, corpo: str) -> str:
        uuids: dict = {}
        try:
            dado = json.loads(corpo)
        except ValueError:
            linhas = [self.texto(l.rstrip(), uuids) for l in corpo.strip().splitlines()]
            return "\n".join(sorted(linhas) if self.ordem_livre else linhas)
        return json.dumps(self.valor(dado, uuids), ensure_ascii=False, sort_keys=True, indent=1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 epilog=__doc__.split("\n", 2)[2], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--antigo", required=True, help="URL base ou comando do sistema que já funciona")
    ap.add_argument("--novo", required=True, help="URL base ou comando do substituto")
    ap.add_argument("--casos", required=True, help="arquivo JSONL com os casos")
    ap.add_argument("--aceitas", help='JSON {"id do caso": "motivo"}: diferenças aceitas (antigo estava errado)')
    ap.add_argument("--ignorar", action="append", help="campo a ignorar (nome ou caminho a.b); repita")
    ap.add_argument("--mascarar", action="append", help="regex trocada por <mascarado> nos dois lados; repita")
    ap.add_argument("--casas", type=int, help="arredonda números decimais a N casas")
    ap.add_argument("--ordem-livre", action="store_true", help="ordem de listas/linhas não importa")
    ap.add_argument("--manter-datas", action="store_true", help="não mascara data-hora")
    ap.add_argument("--cabecalho", action="append", help="'Nome: valor' nos dois lados ($VAR é expandida)")
    ap.add_argument("--cabecalho-antigo", action="append", help="'Nome: valor' só no antigo")
    ap.add_argument("--cabecalho-novo", action="append", help="'Nome: valor' só no novo")
    ap.add_argument("--timeout", type=float, default=30, help="segundos por chamada (padrão 30)")
    ap.add_argument("--max-linhas", type=int, default=40, help="linhas de diff por caso (padrão 40)")
    ap.add_argument("--relatorio", help="grava o resultado completo em JSON")
    a = ap.parse_args(argv)
    if a.antigo.strip() == a.novo.strip():
        print("ERRO antigo e novo são o mesmo alvo: comparar algo consigo mesmo não prova nada")
        return 3
    aceitas = {}
    if a.aceitas:
        with open(a.aceitas, encoding="utf-8") as f:
            aceitas = {str(k): str(v).strip() for k, v in json.load(f).items()}
        sem_motivo = [k for k, v in aceitas.items() if not v]
        if sem_motivo:
            print("ERRO diferença aceita sem motivo: %s" % ", ".join(sem_motivo))
            return 3
    casos = ler_casos(a.casos)
    if not casos:
        print("ERRO nenhum caso em %s" % a.casos)
        return 3
    norm = Normalizador(a)
    comum = cabecalhos(a.cabecalho)

    def rodar(alvo, caso, extra):
        if re.match(r"^https?://", alvo):
            return rodar_http(alvo, caso, dict(comum, **cabecalhos(extra)), a.timeout)
        return rodar_comando(alvo, caso, a.timeout)

    cont = {"igual": 0, "igual-vazio": 0, "igual-erro": 0, "aceita": 0, "diferente": 0}
    detalhes = []
    for caso in casos:
        cid = str(caso["id"])
        ra, rn = rodar(a.antigo, caso, a.cabecalho_antigo), rodar(a.novo, caso, a.cabecalho_novo)
        na, nn = norm(ra["corpo"]), norm(rn["corpo"])
        if ra["status"] == rn["status"] and na == nn:
            tipo = "igual-erro" if ra["erro"] else ("igual-vazio" if na.strip() in VAZIOS else "igual")
        else:
            tipo = "aceita" if cid in aceitas else "diferente"
        cont[tipo] += 1
        detalhes.append({"id": cid, "resultado": tipo, "antigo": {"status": ra["status"], "corpo": na},
                         "novo": {"status": rn["status"], "corpo": nn}})
        if tipo in ("diferente", "aceita"):
            print("%s %s  status antigo=%s novo=%s%s" % ("DIFERENTE" if tipo == "diferente" else "ACEITA   ", cid,
                  ra["status"], rn["status"], "  motivo: " + aceitas[cid] if tipo == "aceita" else ""))
            if tipo == "diferente":
                diff = list(difflib.unified_diff(na.splitlines(), nn.splitlines(), "antigo", "novo", lineterm=""))
                for l in diff[:a.max_linhas]:
                    print("    " + l)
                if len(diff) > a.max_linhas:
                    print("    ... (%d linhas a mais)" % (len(diff) - a.max_linhas))
    sobrando = sorted(set(aceitas) - {d["id"] for d in detalhes if d["resultado"] == "aceita"})
    for s in sobrando:
        print("AVISO aceita '%s' não diverge mais (ou não existe): tire da lista" % s)
    if cont["diferente"]:
        veredito, codigo = "DIVERGE", 1
    elif not cont["igual"] and not cont["aceita"]:
        veredito, codigo = "SEM PROVA (nenhum caso com dado dos dois lados: 0×0 não é paridade)", 2
    else:
        veredito, codigo = "PARIDADE", 0
    print("\n%d casos: %d iguais com dado, %d iguais vazios, %d iguais com erro, %d aceitas, %d diferentes"
          % (len(casos), cont["igual"], cont["igual-vazio"], cont["igual-erro"], cont["aceita"], cont["diferente"]))
    print("RESULTADO: " + veredito)
    if a.relatorio:
        with open(a.relatorio, "w", encoding="utf-8") as f:
            json.dump({"resultado": veredito, "contagem": cont, "casos": detalhes}, f, ensure_ascii=False, indent=1)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
