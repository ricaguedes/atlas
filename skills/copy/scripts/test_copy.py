#!/usr/bin/env python3
"""Testes do checar_copy.py. Rode: python3 test_copy.py"""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checar_copy as cc  # noqa: E402


def rodar(texto, *args, nome="copy.md"):
    with tempfile.TemporaryDirectory() as d:
        arq = Path(d) / nome
        arq.write_text(texto, encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            cod = cc.main([str(arq), *args])
        return cod, buf.getvalue()


class TestChecarCopy(unittest.TestCase):
    def test_texto_bom_aprova(self):
        cod, out = rodar("## meta.titulo\nPanetone de 36 horas, 1 kg\n")
        self.assertEqual(cod, 0, out)

    def test_limite_rigido_google_reprova(self):
        cod, out = rodar("## google.titulo\n- Panetone artesanal de fermentação natural\n- Curto\n")
        self.assertEqual(cod, 1)
        self.assertIn("limite 30", out)

    def test_limite_visivel_so_avisa(self):
        cod, out = rodar("## meta.texto_principal\n" + "Pão fresco toda manhã. " * 8 + "\n")
        self.assertEqual(cod, 0)
        self.assertIn("AVISO", out)

    def test_sms_com_acento_cai_para_70(self):
        cod, out = rodar("## sms.texto\n" + "Promoção de pão de queijo na padaria até sábado " * 2 + "\n")
        self.assertEqual(cod, 1)
        self.assertIn("limite 70", out)
        cod, _ = rodar("## sms.texto\nPadaria: pao de queijo em dobro ate sabado. SAIR p/ cancelar\n")
        self.assertEqual(cod, 0)

    def test_proibida_sem_acento_e_curinga(self):
        cod, out = rodar("Descubram o sabor e mergulhe nessa experiencia unica.\n")
        self.assertEqual(cod, 1)
        self.assertIn("descubr", out)
        self.assertIn("experiência única", out)

    def test_palavra_parecida_nao_casa(self):
        cod, out = rodar("O elevador da loja e o navegador do site funcionam.\n")
        self.assertEqual(cod, 0, out)

    def test_placeholder_reprova_mas_link_markdown_passa(self):
        cod, out = rodar("Ligue para {telefone} hoje.\n")
        self.assertEqual(cod, 1)
        self.assertIn("placeholder", out)
        cod, out = rodar("[Quero encomendar](https://exemplo.com)\n")
        self.assertEqual(cod, 0, out)

    def test_risco_legal_e_liberar(self):
        cod, out = rodar("Sorteio de 3 cestas! Parcele sem juros.\n")
        self.assertEqual(cod, 1)
        self.assertIn("seção 4", out)
        self.assertIn("seção 2", out)
        cod, out = rodar("Sorteio de 3 cestas. Parcele sem juros.\n", "--liberar", "sorteio,sem juros")
        self.assertEqual(cod, 0, out)

    def test_hashtags_instagram(self):
        cod, out = rodar("## instagram.legenda\nPão quente. #a #b #c #d #e #f\n")
        self.assertEqual(cod, 1)
        self.assertIn("6 hashtags", out)

    def test_travessao_emoji_caixa_alta_avisam(self):
        cod, out = rodar("Pão — quente — agora 🍞🍞 IMPERDÍVEL!!\n")
        self.assertEqual(cod, 0)
        for trecho in ("travessões", "emojis", "CAIXA ALTA", "pontuação em série"):
            self.assertIn(trecho, out)

    def test_evitar_do_cliente(self):
        cod, out = rodar("Nosso pão gourmet sai às 6h.\n", "--evitar", "gourmet")
        self.assertEqual(cod, 1)
        self.assertIn("preferência do cliente", out)

    def test_canal_em_texto_sem_cabecalho(self):
        cod, out = rodar("x" * 120 + "\n", "--canal", "tiktok")
        self.assertIn("tiktok.texto", out)

    def test_pasta_ignora_pesquisa(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "pesquisa.md").write_text("Sorteio no mundo de hoje [x]\n", encoding="utf-8")
            (Path(d) / "copy.md").write_text("## meta.titulo\nPão de 36 horas\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cc.main([d]), 0)


if __name__ == "__main__":
    unittest.main()
