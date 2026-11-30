#!/usr/bin/env python3
"""Testes unitários de visemas.py: python3 test_visemas.py"""
import json
import tempfile
import unittest
from pathlib import Path

import visemas as V


def seq(p):
    return [v for v, _, _ in V.palavra_para_visemas(p)]


class Grafemas(unittest.TestCase):
    def test_digrafos(self):
        self.assertEqual(seq("chama")[:2], ["CH", "aa"])
        self.assertEqual(seq("filho")[:3], ["FF", "I", "nn"])
        self.assertEqual(seq("ninho"), ["nn", "I", "nn", "I", "U"])
        self.assertEqual(seq("carro")[:3], ["kk", "aa", "RR"])
        self.assertEqual(seq("passo")[:3], ["PP", "aa", "SS"])

    def test_qu_gu(self):
        self.assertEqual(seq("queijo")[0:2], ["kk", "E"])        # u mudo
        self.assertEqual(seq("quando")[0:2], ["kk", "U"])        # u soa
        self.assertEqual(seq("guerra"), ["kk", "E", "RR", "aa"])

    def test_nasais(self):
        self.assertEqual(seq("pão"), ["PP", "aa", "U"])
        self.assertEqual(seq("mãe"), ["PP", "aa", "I"])
        self.assertEqual(seq("põe"), ["PP", "O", "I"])
        self.assertEqual(seq("bem"), ["PP", "E", "I"])
        self.assertEqual(seq("falam"), ["FF", "aa", "nn", "aa", "U"])
        self.assertEqual(seq("campo")[:3], ["kk", "aa", "PP"])    # n/m nasalizador não vira consonante

    def test_vogais_finais_e_coda(self):
        self.assertEqual(seq("fome")[-1], "I")
        self.assertEqual(seq("gato")[-1], "U")
        self.assertIn("U", seq("Brasil")[-2:])                    # l em coda soa u
        self.assertEqual(seq("sol"), ["SS", "O", "U"])

    def test_consoantes_variadas(self):
        self.assertEqual(seq("cinema")[0], "SS")
        self.assertEqual(seq("gesto")[0], "CH")
        self.assertEqual(seq("exame")[:2], ["E", "SS"])
        self.assertEqual(seq("hoje")[0], "O")                      # h mudo
        self.assertEqual(seq("vida")[0], "FF")

    def test_cedilha(self):
        self.assertEqual(seq("ação"), ["aa", "SS", "aa", "U"])
        self.assertEqual(seq("nasça")[:3], ["nn", "aa", "SS"])

    def test_so_oculus15(self):
        for p in "ação coração lhama quilômetro whisky yoga".split():
            for v in seq(p):
                self.assertIn(v, V.VISEMAS)


class Tempo(unittest.TestCase):
    PAL = {"fps": 30, "falas": [{"id": "f01", "inicio_ms": 200, "fim_ms": 1500, "palavras": [
        {"texto": "Olá", "inicio_ms": 200, "fim_ms": 600},
        {"texto": "mundo", "inicio_ms": 650, "fim_ms": 1100},
        {"texto": "bom", "inicio_ms": 1400, "fim_ms": 1500}]}]}

    def test_quadros(self):
        r = V.gerar(self.PAL, {"falas": [{"id": "f01", "personagem": "ana"}]}, 33, 100)
        f = r["falas"][0]
        self.assertEqual(f["personagem"], "ana")
        q = f["quadros"]
        frames = [x["frame"] for x in q]
        self.assertEqual(frames, sorted(frames))
        self.assertEqual(len(set(frames)), len(frames))            # um quadro por frame
        for a, b in zip(q, q[1:]):
            self.assertNotEqual(a["visema"], b["visema"])          # só grava mudança
        self.assertEqual(q[-1]["visema"], "sil")                   # fecha a boca no fim
        sil_meio = [x for x in q if x["visema"] == "sil"]
        self.assertGreaterEqual(len(sil_meio), 2)                  # pausa de 300 ms entre mundo e bom

    def test_arquivo(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "audio").mkdir()
            (Path(d) / "audio/palavras.json").write_text(json.dumps(self.PAL))
            self.assertEqual(V.main(["--projeto", d]), 0)
            out = json.loads((Path(d) / "audio/visemas.json").read_text())
            self.assertEqual(out["conjunto"], "oculus15")
            self.assertEqual(out["falas"][0]["personagem"], "narrador")


if __name__ == "__main__":
    unittest.main(verbosity=2)
