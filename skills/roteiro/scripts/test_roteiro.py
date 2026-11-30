#!/usr/bin/env python3
"""Testes do tempo.py: python3 test_roteiro.py (só biblioteca padrão)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tempo  # noqa: E402

TABELA = """# Teste
| # | bloco | tempo | VÍDEO | ÁUDIO |
|---|---|---|---|---|
| 1 | problema | 0:00 | Cesto vazio. TEXTO: "R$ 9,90" | LOC: Nove da manhã. / E o pão acabou. // TRILHA: violão, baixo |
| 2 | problema | 0:04 | Cliente sai | LOC: (mais lento) Quem chega tarde volta sem. |
| 3 | cta | 0:08 | Logo | LOC: Peça o delivery [di-LÍ-ve-ri] hoje. SFX: sino |
"""


class TestTempo(unittest.TestCase):
    def test_conta_so_coluna_audio_e_agrupa_bloco(self):
        r, _ = tempo.analisar(TABELA, 150, None, 20)
        blocos = {b["bloco"]: b["palavras"] for b in r["blocos"]}
        self.assertEqual(blocos, {"problema": 12, "cta": 4})
        self.assertEqual(r["erros"], [])  # R$ 9,90 está no VÍDEO: não é erro

    def test_velocidade(self):
        r150, _ = tempo.analisar("um " * 150, 150, None, 500)
        r130, _ = tempo.analisar("um " * 130, 130, None, 500)
        self.assertAlmostEqual(r150["segundos"], 60.0)
        self.assertAlmostEqual(r130["segundos"], 60.0)

    def test_pausa_longa_soma_meio_segundo(self):
        r, _ = tempo.analisar("um " * 150 + "// fim.", 150, None, 500)
        self.assertAlmostEqual(r["segundos"], 60.9)

    def test_alvo_fora_de_15_porcento(self):
        r, _ = tempo.analisar("palavra " * 150, 150, 30, 500)
        self.assertTrue(any("alvo" in e for e in r["erros"]))
        r, _ = tempo.analisar("palavra " * 80, 150, 30, 500)
        self.assertEqual(r["erros"], [])

    def test_numero_em_algarismo_e_placeholder(self):
        r, _ = tempo.analisar("Custa R$ 199,90 para [NOME].", 150, None, 20)
        self.assertEqual(len(r["erros"]), 2)

    def test_frase_longa_e_ecos(self):
        longa = " ".join(["palavra"] * 25) + "."
        eco = "A solução da questão da gestão. Fizemos realmente rapidamente."
        r, _ = tempo.analisar(longa + " " + eco, 150, None, 20)
        avisos = " | ".join(r["avisos"])
        self.assertIn("25 palavras", avisos)
        self.assertIn("eco ão", avisos)
        self.assertIn("-mente", avisos)

    def test_nao_e_pao_nao_viram_eco(self):
        r, _ = tempo.analisar("Não tem pão. Então não.", 150, None, 20)
        self.assertEqual(r["avisos"], [])

    def test_texto_corrido_por_titulo_e_paragrafo(self):
        r, _ = tempo.analisar("Um dois.\n\nTrês quatro cinco.\n", 150, None, 20)
        self.assertEqual([b["palavras"] for b in r["blocos"]], [2, 3])
        r, _ = tempo.analisar("## Gancho\nUm dois.\n## Fim\nTrês.\n", 150, None, 20)
        self.assertEqual([b["bloco"] for b in r["blocos"]], ["Gancho", "Fim"])

    def test_tts_gerado(self):
        _, itens = tempo.analisar(TABELA, 150, None, 20)
        t = tempo.para_tts(itens, False)
        self.assertIn("Nove da manhã.\nE o pão acabou.", t)
        self.assertIn("Peça o dilíveri hoje.", t)
        for lixo in ("LOC", "TRILHA", "SFX", "mais lento", "/", "["):
            self.assertNotIn(lixo, t)
        s = tempo.para_tts(itens, True)
        self.assertTrue(s.startswith("<speak>"))
        self.assertIn('<break time="600ms"/>', s)

    def test_cli_saida(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.md")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(TABELA)
            self.assertEqual(tempo.main([p, "--tts", os.path.join(d, "t.txt")]), 0)
            self.assertTrue(os.path.exists(os.path.join(d, "t.txt")))
            self.assertEqual(tempo.main([p, "--alvo", "60", "--json"]), 1)


if __name__ == "__main__":
    unittest.main()
