#!/usr/bin/env python3
"""Testes do achar_trecho.py sem OCR: casamento sem acento nem caixa, trecho que atravessa linhas, origem em cima."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import achar_trecho as A  # noqa: E402

LINHAS = ["O faturamento chegou a R$ 80 milhões", "no último ano, com crescimento"]


def caixa_de(i, ini, fim):  # 1 caractere = 0,01 de largura; linha 0 no alto (y do Vision = de baixo)
    return (0.1 + ini * 0.01, 0.8 - i * 0.1, (fim - ini) * 0.01, 0.05)


class Trecho(unittest.TestCase):
    def test_sem_acento_e_caixa(self):
        cx = A.caixas(LINHAS, "r$ 80 MILHOES", caixa_de)
        self.assertEqual(cx, [{"x": round(0.1 + 23 * 0.01, 4), "y": 0.15, "w": 0.13, "h": 0.05}])

    def test_atravessa_linhas(self):
        cx = A.caixas(LINHAS, "80 milhões no último", caixa_de)
        self.assertEqual(len(cx), 2)
        self.assertLess(cx[0]["y"], cx[1]["y"])           # a 1ª caixa fica em cima
        self.assertAlmostEqual(cx[1]["x"], 0.1)

    def test_espaco_no_fim_repetido_palavra_inteira_e_hifen(self):
        linhas = ["Manchete do dia ", "R$ 80 milhões em 1980 e 80 mil", "cresci-", "mento forte"]
        cx = A.caixas(linhas, "80 milhões", caixa_de)
        self.assertAlmostEqual(cx[0]["x"], 0.1 + 3 * 0.01)                   # o espaço do fim da linha anterior não desloca
        av = []
        cx2 = A.caixas(linhas, "80", caixa_de, n=2, avisos=av)                # "80" de "1980" não conta
        self.assertAlmostEqual(cx2[0]["x"], 0.1 + 24 * 0.01)
        self.assertTrue(av)
        self.assertEqual(len(A.caixas(linhas, "crescimento forte", caixa_de)), 2)  # palavra quebrada com hífen

    def test_nao_achou(self):
        self.assertEqual(A.caixas(LINHAS, "não existe", caixa_de), [])


if __name__ == "__main__":
    unittest.main()
