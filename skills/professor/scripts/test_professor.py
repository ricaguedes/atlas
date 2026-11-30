#!/usr/bin/env python3
"""Testes de flashcards.py e revisoes.py. Rodar: python3 -m unittest -v test_professor (nesta pasta)."""
import contextlib
import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

import flashcards as F
import revisoes as R

MD = """# Pix
P: O que é a chave Pix?
R: Um apelido da conta:
CPF, celular, e-mail ou aleatória.

- Q: Pix tem **horário**?
- A: Não: funciona 24 h, todo dia. Use `QR Code`.

## Módulo 2
1. P: Quem garante o Pix?
1. R: O Banco Central <BC> & os bancos.
"""


def rodar(mod, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        cod = mod.main(argv)
    return cod, out.getvalue(), err.getvalue()


class Flashcards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_le_tres_cartas_com_varias_linhas(self):
        cartas, erros = F.ler_cartas(MD)
        self.assertEqual(erros, [])
        self.assertEqual(len(cartas), 3)
        self.assertEqual(cartas[0][1], "Um apelido da conta:\nCPF, celular, e-mail ou aleatória.")
        self.assertEqual(cartas[1][0], "Pix tem **horário**?")

    def test_tsv_anki_com_cabecalho_e_html(self):
        ent = self.d / "p.md"
        ent.write_text(MD, encoding="utf-8")
        cod, out, _ = rodar(F, [str(ent), "-o", str(self.d / "s.txt"), "--deck", "Pix", "--tags", "pix  fin"])
        self.assertEqual(cod, 0, out)
        txt = (self.d / "s.txt").read_text(encoding="utf-8")
        cab = [l for l in txt.splitlines() if l.startswith("#")]
        self.assertEqual(cab, ["#separator:tab", "#html:true", "#columns:Frente\tVerso", "#deck:Pix", "#tags:pix fin"])
        linhas = list(csv.reader([l for l in txt.splitlines() if not l.startswith("#")], delimiter="\t"))
        self.assertEqual(len(linhas), 3)
        self.assertIn("<br>CPF", linhas[0][1])
        self.assertIn("<b>horário</b>", linhas[1][0])
        self.assertIn("<code>QR Code</code>", linhas[1][1])
        self.assertIn("&lt;BC&gt; &amp;", linhas[2][1])

    def test_csv_sem_cabecalho_mantem_texto(self):
        ent = self.d / "p.md"
        ent.write_text(MD, encoding="utf-8")
        cod, _, _ = rodar(F, [str(ent), "-o", str(self.d / "s.csv"), "--sep", "virgula", "--sem-cabecalho"])
        self.assertEqual(cod, 0)
        linhas = list(csv.reader(io.StringIO((self.d / "s.csv").read_text(encoding="utf-8"))))
        self.assertEqual(linhas[0][1], "Um apelido da conta:\nCPF, celular, e-mail ou aleatória.")
        self.assertEqual(linhas[2][1], "O Banco Central <BC> & os bancos.")

    def test_bordas(self):
        md = "\ufeffP: Quais as opções?\nR: Duas:\na) uma\nA: outra\n```\n# comentário\n\n\nx = `1`\n```\n#pix é hashtag\n## Fim\nP: b?\nR: c `d`\n"
        cartas, erros = F.ler_cartas(md.lstrip("\ufeff"))
        self.assertEqual(erros, [])
        self.assertEqual(len(cartas), 2)
        self.assertIn("a) uma\nA: outra\n```\n# comentário", cartas[0][1])
        self.assertIn("#pix é hashtag", cartas[0][1])
        self.assertEqual(F.para_html(cartas[1][1]), "c <code>d</code>")
        self.assertNotIn("<code>`", F.para_html(cartas[0][1]))
        ent = self.d / "bom.txt"
        ent.write_text(md, encoding="utf-8")
        self.assertEqual(rodar(F, [str(ent)])[0], 2)  # saída seria a própria entrada
        self.assertEqual(ent.read_text(encoding="utf-8"), md)
        cod, out, err = rodar(F, [str(ent), "-o", str(self.d / "s.txt")])
        self.assertEqual((cod, err), (0, ""), out)

    def test_erros(self):
        _, erros = F.ler_cartas("R: solta\nP: sem resposta\nP: outra\n\nR: ok\n")
        self.assertEqual(len(erros), 2)
        self.assertIn("sem pergunta", erros[0])
        self.assertIn("linha 2: pergunta sem resposta", erros[1])
        ent = self.d / "v.md"
        ent.write_text("só texto\n", encoding="utf-8")
        self.assertEqual(rodar(F, [str(ent)])[0], 1)
        self.assertEqual(rodar(F, [str(self.d / "nao.md")])[0], 2)

    def test_avisa_repetida(self):
        ent = self.d / "r.md"
        ent.write_text("P: a?\nR: 1\nP: A?\nR: 2\n", encoding="utf-8")
        cod, _, err = rodar(F, [str(ent)])
        self.assertEqual(cod, 0)
        self.assertIn("repetida", err)


class Revisoes(unittest.TestCase):
    def ev(self, *t):
        return R.ler_eventos(list(t))

    def test_escada_padrao(self):
        r = R.calcular(self.ev("2026-11-30"), hoje=date(2026, 11, 30))
        self.assertEqual((r["proxima"], r["situacao"]), ("2026-12-01", "em 1 dia(s)"))
        self.assertEqual(r["depois_se_acertar"], ["2026-12-04", "2026-12-11", "2026-12-25", "2027-01-24", "2027-03-25"])
        r = R.calcular(self.ev("2026-11-30", "2026-12-01:ok", "2026-12-04"))
        self.assertEqual((r["degrau"], r["proxima"]), (3, "2026-12-11"))

    def test_errou_volta_e_dificil_repete(self):
        r = R.calcular(self.ev("2026-11-30", "2026-12-01:ok", "2026-12-04:errou"))
        self.assertEqual((r["degrau"], r["proxima"]), (1, "2026-12-05"))
        r = R.calcular(self.ev("2026-11-30", "2026-12-01:ok", "2026-12-04:dificil"))
        self.assertEqual((r["degrau"], r["proxima"]), (2, "2026-12-07"))

    def test_hist_compacto_tem_o_mesmo_resultado(self):
        casos = [("2026-11-30", "2026-12-01:ok", "2026-12-04:errou", "2026-12-05:ok"),
                 ("2026-11-30", "2026-12-01:ok", "2026-12-04:dificil"),
                 ("2026-01-01",) + tuple("2026-%02d-01:ok" % m for m in range(2, 13)) + ("2026-12-20:dificil",)]
        for c in casos:
            longo = R.calcular(self.ev(*c))
            curto = R.calcular(R.ler_eventos(longo["hist"].split()))
            self.assertEqual((curto["proxima"], curto["degrau"]), (longo["proxima"], longo["degrau"]), c)
            self.assertLessEqual(len(longo["hist"].split()), 7)
        self.assertEqual(R.calcular(self.ev(*casos[0]))["hist"], "2026-12-04 2026-12-05:ok")
        self.assertEqual(R.calcular(self.ev(*casos[2]))["degrau"], 6)

    def test_manutencao_e_atraso(self):
        evs = self.ev("2026-01-01", *["2026-0%d-01:ok" % m for m in range(2, 9)])
        r = R.calcular(evs, hoje=date(2026, 11, 1))
        self.assertTrue(r["manutencao"])
        self.assertEqual(r["proxima"], "2026-09-30")
        self.assertTrue(r["situacao"].startswith("atrasada"))

    def test_cli_json(self):
        cod, out, _ = rodar(R, ["2026-11-30", "2026-12-01:ok", "--hoje", "2026-12-04", "--json"])
        self.assertEqual(cod, 0)
        j = json.loads(out)
        self.assertEqual((j["proxima"], j["situacao"]), ("2026-12-04", "hoje"))

    def test_erros(self):
        for argv in (["2026-12-01", "2026-11-30"], ["30/11/2026"], ["2026-11-30:talvez"], [],
                     ["2026-11-30", "--intervalos", "7,3"], ["2026-02-30"],
                     ["2026-11-30", "--intervalos", "1,1"], ["2026-11-30", "--intervalos", "1,a"],
                     ["2026-11-30", "--hoje", "30/11"], ["--tema", "!!!"]):
            self.assertEqual(rodar(R, argv)[0], 2, argv)


ESTUDIO = Path(__file__).resolve().parents[2] / "estudio" / "scripts" / "estudio.py"


class ProgressoPorTema(unittest.TestCase):
    """O progresso detalhado vai para professor/<tema>.md; o eu.md guarda 1 linha curta por tema."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.antes = os.environ.get("ESTUDIO_DIR")
        os.environ["ESTUDIO_DIR"] = str(self.d)

    def tearDown(self):
        if self.antes is None:
            os.environ.pop("ESTUDIO_DIR", None)
        else:
            os.environ["ESTUDIO_DIR"] = self.antes
        self.tmp.cleanup()

    def test_grava_le_e_revisa(self):
        cod, out, _ = rodar(R, ["--tema", "Imposto de Renda", "--mod", "2/4 concluido", "--obj", "declarar sozinho",
                                "--nivel", "iniciante", "--hoje", "2026-11-30"])
        self.assertEqual(cod, 0, out)
        arq = self.d / "professor" / "imposto-de-renda.md"
        self.assertTrue(arq.exists())
        self.assertIn('aprendizado.imposto-de-renda "ver professor/imposto-de-renda.md; próxima revisão 2026-12-01"', out)
        cod, out, _ = rodar(R, ["--tema", "imposto-de-renda", "2026-12-01:dificil", "--dificuldade", "deducoes",
                                "--nota", "confundiu deducao e isencao", "--hoje", "2026-12-01"])
        self.assertEqual(cod, 0, out)
        txt = arq.read_text(encoding="utf-8")
        self.assertIn("- mod: 2/4 concluido", txt)  # campo antigo permanece
        self.assertIn("- dificuldade: deducoes", txt)
        self.assertIn("- hist: 2026-11-30 2026-12-01:dificil", txt)
        self.assertIn("- prox: 2026-12-02", txt)
        self.assertIn("- 2026-12-01 confundiu deducao e isencao", txt)
        cod, out, _ = rodar(R, ["--tema", "imposto-de-renda", "--ler", "--hoje", "2026-12-02"])
        self.assertEqual(cod, 0)
        self.assertIn("próxima revisão: 2026-12-02 (hoje;", out)
        self.assertEqual(rodar(R, ["--tema", "imposto-de-renda", "2026-11-01:ok"])[0], 2)  # data antes da última
        self.assertEqual(rodar(R, ["--tema", "imposto-de-renda", "--esquecer"])[0], 0)
        self.assertFalse(arq.exists())

    def test_ler_sem_progresso_e_erro(self):
        self.assertEqual(rodar(R, ["--tema", "inexistente", "--ler"])[0], 2)

    def test_notas_limitadas(self):
        for i in range(1, 26):
            rodar(R, ["--tema", "x", "--nota", "n%d" % i, "--hoje", "2026-11-30"])
        notas = [l for l in (self.d / "professor" / "x.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 2026")]
        self.assertEqual((len(notas), notas[-1]), (R.MAX_NOTAS, "- 2026-11-30 n25"))

    @unittest.skipUnless(ESTUDIO.exists(), "skill estudio ausente")
    def test_doze_temas_cabem_no_eu_md(self):
        env = {**os.environ, "ESTUDIO_HOJE": "2026-11-30"}
        temas = ["pix", "imposto-de-renda", "excel", "ingles", "violao", "fotografia", "python", "mei", "contabilidade",
                 "marketing digital", "oratoria", "primeiros socorros"]
        for t in temas:
            cod, out, _ = rodar(R, ["--tema", t, "--mod", "3/5 concluido", "--obj", "usar no trabalho todos os dias",
                                    "--nivel", "intermediario", "--dificuldade", "ponto dificil de lembrar", "--hoje", "2026-11-30"])
            self.assertEqual(cod, 0, out)
            linha = [l for l in out.splitlines() if l.startswith("estudio.py aprender")][0]
            chave, valor = re.match(r'estudio\.py aprender eu (\S+) "(.*)"$', linha).groups()
            r = subprocess.run([sys.executable, str(ESTUDIO), "aprender", "eu", chave, valor],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn("ADVERTÊNCIA", r.stdout.upper() + r.stderr.upper())
        eu = (self.d / "eu.md").read_text(encoding="utf-8")
        linhas = [l for l in eu.splitlines() if l.startswith("- aprendizado.")]
        self.assertEqual(len(linhas), 12)
        self.assertLess(len(eu.encode("utf-8")), 3 * 1024)
        self.assertLessEqual(len(eu.splitlines()), 40)
        self.assertTrue(all("ver professor/" in l and "próxima revisão" in l for l in linhas))
        self.assertEqual(len(list((self.d / "professor").glob("*.md"))), 12)
        r = subprocess.run([sys.executable, str(ESTUDIO), "checar"], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
