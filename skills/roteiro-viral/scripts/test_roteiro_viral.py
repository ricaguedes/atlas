"""Testes do checar_roteiro.py. Rode: python3 -m unittest discover -s <pasta scripts> -p 'test_*.py'"""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checar_roteiro as cr  # noqa: E402

BOM = """| beat | fala | texto na tela |
|---|---|---|
| 1 | Três erros que murcham seu pão de queijo. | 3 erros |
| 2 | [RG] Erro um: ensacar tudo junto. Espalha e congela duas horas. | 1. junto |
| 3 | [RG] Erro dois: forno frio, liga antes a 180 graus. | 2. frio |
| 4 | [RG] O pior: descongelar antes, a massa sua e achata. | 3. descongelar |
| 5 | [CTA] Salva pra não errar no próximo pacote. | salva |
"""


def proib(*linhas):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("# comentário\n" + "\n".join(linhas))
    return cr.ler_proibidas(f.name)


class TestChecar(unittest.TestCase):
    def test_bom_aprova(self):
        erros, _, resumo = cr.checar(BOM, duracao=30)
        self.assertEqual(erros, [])
        self.assertEqual(resumo["re_ganchos"], 3)

    def test_le_tabela_e_linhas_soltas(self):
        self.assertEqual(len(cr.ler_beats(BOM)), 5)
        self.assertEqual(cr.ler_beats("# título\nUma fala.\n\n[CTA] Salva.")[1][0], "[CTA] Salva.")

    def test_primeira_frase_longa_e_formula(self):
        e, _, _ = cr.checar("Esse aqui é o pão de queijo mais gostoso da cidade toda.\n[CTA] Salva.")
        self.assertTrue(any("1ª frase" in x for x in e))
        e, _, _ = cr.checar("Você sabia que pão congela?\n[CTA] Salva.")
        self.assertTrue(any("fórmula" in x for x in e))

    def test_aviso_sem_especifico(self):
        _, avisos, _ = cr.checar("Para de fazer isso.\n[CTA] Salva.")
        self.assertTrue(avisos)
        _, avisos, _ = cr.checar("Para de assar a 150 graus.\n[CTA] Salva.")
        self.assertFalse(avisos)

    def test_cta_zero_dois_e_cedo(self):
        e, _, _ = cr.checar("Três erros no pão.\nOutra frase.")
        self.assertTrue(any("0 [CTA]" in x for x in e))
        e, _, _ = cr.checar("Três erros.\n[CTA] Salva.\n[CTA] Segue.")
        self.assertTrue(any("2 [CTA]" in x for x in e))
        longo = "Três erros.\n[CTA] Salva aí.\n[RG] " + "palavra " * 15 + "\n[RG] " + "fim " * 15
        e, _, _ = cr.checar(longo)
        self.assertTrue(any("antes de 70%" in x for x in e))

    def test_intervalo_sem_novidade(self):
        txt = "Três erros.\n" + "palavra " * 20 + "\n[CTA] Salva."
        e, _, _ = cr.checar(txt)
        self.assertTrue(any("sem novidade" in x for x in e))
        e, _, _ = cr.checar(txt, max_intervalo=12)
        self.assertFalse(any("sem novidade" in x for x in e))

    def test_duracao(self):
        e, _, _ = cr.checar(BOM, duracao=10)
        self.assertTrue(any("passa de" in x for x in e))

    def test_proibidas_curinga_acento_e_palavra_inteira(self):
        regras = proib("descubr* | diga o que", "experiência única | descreva", "eleve | ganho")
        e, _, _ = cr.checar("Três erros.\n[CTA] Descubram a EXPERIENCIA unica.", proibidas=regras)
        self.assertEqual(sum("proibida" in x for x in e), 2)
        e, _, _ = cr.checar("Três erros.\n[CTA] O elevador subiu.", proibidas=regras)
        self.assertFalse(any("proibida" in x for x in e))

    def test_sem_lista_nao_quebra(self):
        self.assertEqual(cr.ler_proibidas("/nao/existe.txt"), [])

    def test_main_codigo_de_saida(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "r.md")
            p.write_text(BOM, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cr.main([str(p), "--duracao", "30", "--proibidas", ""]), 0)
            p.write_text("Oi gente, tudo bem?\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cr.main([str(p)]), 1)
            self.assertIn("REPROVADO", out.getvalue())


if __name__ == "__main__":
    unittest.main()
