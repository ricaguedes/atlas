#!/usr/bin/env python3
"""Testes de cálculo, formatação, modelo e numeração (só biblioteca padrão): python3 test_documentos.py
O teste do PDF roda só se houver Chrome/Edge/Chromium (senão é pulado e avisa)."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import calculo as C
import gerar as G
import modelo as M

ORC = {"tipo": "orcamento", "cliente": {"nome": "Cliente"}, "emissor": {"nome": "Emissor"},
       "itens": [{"descricao": "A", "qtd": 2, "preco": "100,10"}, {"descricao": "B", "qtd": 3, "preco": 33.33, "desconto_pct": 10},
                 {"descricao": "C", "qtd": 1.5, "preco": 80}],
       "desconto": {"percentual": 5}, "impostos": [{"nome": "ISS", "percentual": 5, "modo": "somar"},
                                                    {"nome": "Simples", "percentual": 6, "modo": "incluso"}],
       "pagamento": {"entrada_pct": 30, "parcelas": 3, "a_vista_desconto_pct": 5}}


class TestFormato(unittest.TestCase):
    def test_brl(self):
        self.assertEqual(C.brl(1234.5), "R$ 1.234,50")
        self.assertEqual(C.brl("0,005"), "R$ 0,01")  # meio para cima
        self.assertEqual(C.brl(1234567.891), "R$ 1.234.567,89")
        self.assertEqual(C.brl(-5), "-R$ 5,00")

    def test_igual_ao_intl(self):
        if not shutil.which("node"):
            self.skipTest("node ausente")
        js = "console.log([1234.56,0.5,1000000,99.995].map(v=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(v)).join('|'))"
        saida = subprocess.run(["node", "-e", js], capture_output=True, text=True).stdout.strip()
        meu = "|".join(C.brl(v) for v in ("1234.56", "0.5", "1000000", "99.995"))
        self.assertEqual(saida.replace(" ", " "), meu)

    def test_dec_ptbr(self):
        self.assertEqual(C.dec("1.234,56"), Decimal("1234.56"))
        self.assertEqual(C.dec("R$ 10,5"), Decimal("10.5"))
        with self.assertRaises(C.Erro):
            C.dec("abc")

    def test_numero_e_pct(self):
        self.assertEqual(C.numero_br(2), "2")
        self.assertEqual(C.numero_br("1.5"), "1,5")
        self.assertEqual(C.pct_br(12.5), "12,5%")

    def test_extenso(self):
        casos = {0: "zero reais", 1: "um real", 21: "vinte e um reais", 100: "cem reais", 101: "cento e um reais",
                 1000: "mil reais", 1100: "mil e cem reais", 2300.5: "dois mil e trezentos reais e cinquenta centavos",
                 12345.67: "doze mil trezentos e quarenta e cinco reais e sessenta e sete centavos",
                 1000000: "um milhão de reais", 2500000: "dois milhões e quinhentos mil reais", 0.01: "um centavo"}
        for v, esperado in casos.items():
            self.assertEqual(C.extenso_brl(v), esperado, v)

    def test_datas(self):
        d = C.ler_data("2026-11-30")
        self.assertEqual(C.data_br(d), "30/11/2026")
        self.assertEqual(C.data_extenso(d), "30 de novembro de 2026")
        self.assertEqual(C.data_br(C.mais_dias(d, 15)), "15/12/2026")


class TestCalculo(unittest.TestCase):
    def test_totais_conferidos_a_mao(self):
        c = C.calcular(ORC)
        self.assertEqual([l["total"] for l in c["itens"]], [Decimal("200.20"), Decimal("89.99"), Decimal("120.00")])
        self.assertEqual(c["subtotal"], Decimal("410.19"))
        self.assertEqual(c["desconto"], Decimal("20.51"))       # 5% de 410,19 = 20,5095
        self.assertEqual(c["base"], Decimal("389.68"))
        self.assertEqual([i["valor"] for i in c["impostos"]], [Decimal("19.48"), Decimal("23.38")])
        self.assertEqual(c["total"], Decimal("409.16"))          # só o imposto 'somar' entra
        self.assertEqual(c["a_vista"], Decimal("388.70"))

    def test_parcelas_fecham_ao_centavo(self):
        c = C.calcular(ORC)
        self.assertEqual(sum(v for _, v in c["parcelas"]), c["total"])
        self.assertEqual(c["parcelas"][0][0], "Entrada")
        for total in ("100", "100.01", "99.99", "0.03", "1234.56"):
            for n in (1, 2, 3, 7, 12):
                ps = C.calcular_parcelas(Decimal(total), n, Decimal(0))
                self.assertEqual(sum(v for _, v in ps), Decimal(total))

    def test_desconto_valor_e_atalho(self):
        c = C.calcular({"valor": "1000", "objeto": "X", "desconto": {"valor": 100}})
        self.assertEqual(c["total"], Decimal("900.00"))

    def test_erros(self):
        for ruim in ({"itens": [{"descricao": "x", "qtd": 0, "preco": 1}]},
                     {"itens": [{"descricao": "x", "preco": -1}]},
                     {"itens": [{"descricao": "x", "preco": 10}], "desconto": {"valor": 11}},
                     {"itens": [{"descricao": "x", "preco": 10}], "desconto": {"percentual": 101}},
                     {"itens": [{"descricao": "x", "preco": 10}], "impostos": [{"nome": "i", "percentual": 5, "modo": "x"}]},
                     {"itens": [{"descricao": "x", "preco": 10}], "pagamento": {"parcelas": 0}}, {}):
            with self.assertRaises(C.Erro):
                C.calcular(ruim)

    def test_formatar(self):
        f = C.formatar(C.calcular(ORC))
        self.assertEqual(f["total_fmt"], "R$ 409,16")
        self.assertTrue(f["tem_desconto"] and f["tem_desconto_item"] and f["parcelado"])


class TestModelo(unittest.TestCase):
    def r(self, t, d, pasta=Path(".")):
        return M.renderizar(t, d, pasta)

    def test_escape_e_cru(self):
        self.assertEqual(self.r("{{a}}|{{{a}}}", {"a": "<b>&"}), "&lt;b&gt;&amp;|<b>&")

    def test_lista_objeto_condicao(self):
        d = {"xs": [{"n": "a"}, {"n": "b"}], "t": ["p", "q"], "o": {"k": "v"}, "vazio": []}
        self.assertEqual(self.r("{{#xs}}{{n}}{{^_ultimo}},{{/_ultimo}}{{/xs}}", d), "a,b")
        self.assertEqual(self.r("{{#t}}[{{.}}]{{/t}}", d), "[p][q]")
        self.assertEqual(self.r("{{#o}}{{k}}{{/o}}{{o.k}}", d), "vv")
        self.assertEqual(self.r("{{?xs}}tem{{/xs}}{{^vazio}}nada{{/vazio}}{{#vazio}}x{{/vazio}}", d), "temnada")

    def test_condicao_antes_de_lista_nao_duplica(self):
        self.assertEqual(self.r("{{?t}}<{{#t}}{{.}}{{/t}}>{{/t}}", {"t": ["a", "b"]}), "<ab>")

    def test_erros_de_modelo(self):
        with self.assertRaises(M.ErroModelo):
            self.r("{{#a}}sem fim", {})
        with self.assertRaises(M.ErroModelo):
            self.r("{{> nao_existe}}", {}, Path(tempfile.gettempdir()))

    def test_paragrafos(self):
        self.assertEqual(M.paragrafos("a\n\nb<c\nd"), "<p>a</p><p>b&lt;c<br>d</p>")


class TestNumeracao(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_sequencia_e_versao(self):
        self.assertEqual(G.proximo_numero(self.tmp, "ORC", 2026), "ORC-2026-001")
        (self.tmp / "ORC-2026-001_v01.pdf").write_text("x")
        (self.tmp / "ORC-2026-001_v02.html").write_text("x")
        (self.tmp / "ORC-2026-007_v01.pdf").write_text("x")
        (self.tmp / "ORC-2025-009_v01.pdf").write_text("x")
        self.assertEqual(G.proximo_numero(self.tmp, "ORC", 2026), "ORC-2026-008")
        self.assertEqual(G.proximo_numero(self.tmp, "ORC", 2027), "ORC-2027-001")
        self.assertEqual(G.escolher_nome(self.tmp, "ORC-2026-001", "ORC"), "ORC-2026-001_v03")
        self.assertEqual(G.escolher_nome(self.tmp, "ORC-2026-002", "ORC"), "ORC-2026-002_v01")


class TestGerar(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.env = dict(os.environ, ESTUDIO_DIR=str(self.tmp / "est"), ESTUDIO_HOJE="2026-11-30")
        os.environ.update(ESTUDIO_DIR=self.env["ESTUDIO_DIR"], ESTUDIO_HOJE="2026-11-30")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_contrato_sem_dado_legal_e_recusado(self):
        d = {"tipo": "contrato", "cliente": {"nome": "X"}, "emissor": {"nome": "Y"}, "objeto": "z", "valor": 10}
        with self.assertRaises(G.Erro) as e:
            G.gerar(d, "contrato", self.tmp, self.tmp, pdf=False)
        self.assertIn("CNPJ/CPF da contratada", str(e.exception))
        self.assertFalse((self.tmp / "documentos").exists())

    def test_rascunho_marca_a_preencher(self):
        d = {"tipo": "contrato", "cliente": {"nome": "X"}, "emissor": {"nome": "Y"}, "objeto": "z", "valor": 10}
        r = G.gerar(d, "contrato", self.tmp, self.tmp, rascunho=True, pdf=False)
        h = r["html"].read_text(encoding="utf-8")
        self.assertIn("[A PREENCHER]", h)
        self.assertIn("RASCUNHO", h)
        self.assertIn("revise com um advogado", h.lower())

    def test_html_sem_sobrescrever_e_totais(self):
        r1 = G.gerar(ORC, "orcamento", self.tmp, self.tmp, pdf=False)
        r2 = G.gerar(dict(ORC, numero=r1["numero"]), "orcamento", self.tmp, self.tmp, pdf=False)
        self.assertEqual((r1["numero"], r1["versao"], r2["numero"], r2["versao"]),
                         ("ORC-2026-001", "01", "ORC-2026-001", "02"))
        self.assertIn("R$ 409,16", r1["html"].read_text(encoding="utf-8").replace("&nbsp;", " "))
        r3 = G.gerar(ORC, "orcamento", self.tmp, self.tmp, pdf=False)
        self.assertEqual(r3["numero"], "ORC-2026-002")
        self.assertTrue(r1["json"].is_file() and r1["html"].is_file())

    def test_numero_fora_do_padrao(self):
        with self.assertRaises(G.Erro):
            G.gerar(dict(ORC, numero="X-1"), "orcamento", self.tmp, self.tmp, pdf=False)

    def test_slides_longos_avisam(self):
        d = {"tipo": "apresentacao", "emissor": {"nome": "E"}, "slides": [
            {"tipo": "pontos", "titulo": "t", "pontos": ["a", "b", "c", "d", "e"]}]}
        r = G.gerar(d, "apresentacao", self.tmp, self.tmp, pdf=False)
        self.assertTrue(any("5 pontos" in a for a in r["avisos"]))

    def test_logo_so_imagem(self):
        (self.tmp / "segredo.txt").write_text("nao embutir")
        (self.tmp / "l.png").write_bytes(b"\x89PNG\r\n")
        self.assertEqual(G.logo_uri("segredo.txt", [self.tmp]), "")
        self.assertTrue(G.logo_uri("l.png", [self.tmp]).startswith("data:image/png;base64,"))

    def test_office_docx(self):
        venv = Path.home() / ".cache" / "estudio" / "docs-venv"
        if not venv.exists():
            self.skipTest("venv docs-venv ausente (rode office.py uma vez)")
        r = G.gerar(ORC, "orcamento", self.tmp, self.tmp, pdf=False)
        exe = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        p = subprocess.run([str(exe), str(G.AQUI / "office.py"), str(r["json"]), "--formato", "docx"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(r["json"].with_suffix(".docx").stat().st_size > 5000)
        p2 = subprocess.run([str(exe), str(G.AQUI / "office.py"), str(r["json"]), "--formato", "docx"], capture_output=True, text=True)
        self.assertEqual(p2.returncode, 1)  # não sobrescreve

    def test_pdf_real(self):
        try:
            G.R.achar_chrome()
        except G.R.ErroRender:
            self.skipTest("sem Chrome/Edge/Chromium")
        r = G.gerar(ORC, "orcamento", self.tmp, self.tmp)
        self.assertTrue(r["pdf"].read_bytes().startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
