#!/usr/bin/env python3
"""Testes do paleta.py (só biblioteca padrão): python3 test_paleta.py"""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import paleta as P

T = P.T
AQUI = Path(__file__).resolve().parent


def rodar(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        cod = P.main([str(a) for a in args])
    return cod, out.getvalue()


class TestPaleta(unittest.TestCase):
    def test_harmonias_giram_a_matiz(self):
        _, _, h = P.lch("#6b3e26")
        for nome, giros in P.HARMONIAS.items():
            for cor, d in zip(P.harmonias("#6b3e26")[nome], giros):
                _, c, h2 = P.lch(cor)
                dif = abs((h2 - (h + d) + 180) % 360 - 180)
                self.assertLess(dif, 3, "%s %s" % (nome, cor))

    def test_cabe_no_srgb(self):
        # Croma impossível (0.4) no azul claro: o resultado volta igual na ida e volta.
        c = P.no_gamut(0.9, 0.4, 250)
        self.assertLess(c, 0.4)
        l2, c2, _ = T.rgb_oklch(T.oklch_rgb(0.9, c, 250) + (1.0,))
        self.assertAlmostEqual(c2, c, delta=0.005)

    def test_relacao_de_duas_cores(self):
        self.assertTrue(P.relacao("#1e88e5", "#e5871e").startswith("complementar"))
        self.assertIn("neutra", P.relacao("#777777", "#e53935"))

    def test_escala_monotona(self):
        for base in ("#6b3e26", "#ffcc00", "#1e88e5"):
            ls = [P.lch(c)[0] for c in P.escala(base)]
            self.assertTrue(all(a > b for a, b in zip(ls[:8], ls[1:8])), base)
            self.assertLess(ls[11], ls[10])
            self.assertLess(ls[10], ls[8])

    def test_marca_media_ganha_botao_que_passa(self):
        d = P.montar(["#2a9df4"], "x")
        botao = d["papeis"]["claro"]["botao"]
        self.assertGreaterEqual(P.razao(d["papeis"]["claro"]["sobre-botao"], botao), 4.5)

    def test_falha_traz_sugestao_e_sai_1(self):
        cod, txt = rodar("#ffcc00")
        self.assertEqual(cod, 1)
        self.assertIn("FALHA", txt)
        self.assertIn("→ use #", txt)

    def test_rascunho_tokens_passa_no_tokens_py(self):
        d = Path(tempfile.mkdtemp())
        for cores in (["#6b3e26", "#c8892b"], ["#ffcc00"], ["#00bcd4", "#ff4081"], ["#000000"]):
            tok = d / "tokens.json"
            rodar(*cores, "--tokens", tok, "--marca", "Teste", "--fonte-titulo", "Fraunces:600,700:serif",
                  "--html", d / "p.html", "--json", d / "p.json")
            j = json.loads(tok.read_text())
            self.assertEqual(j["marca"]["nome"]["$value"], "Teste")
            self.assertEqual(j["fonte"]["titulo"]["$extensions"]["estudio.pesos"], [600, 700])
            self.assertEqual(j["fonte"]["titulo"]["$value"], ["Fraunces", "serif"])
            r = subprocess.run([sys.executable, str(P.DESIGN / "scripts" / "tokens.py"), str(tok), "--so-checar"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, "%s\n%s" % (cores, r.stdout))
        self.assertIn("60-30-10", (d / "p.html").read_text())
        self.assertIn("contraste", json.loads((d / "p.json").read_text()))
        shutil.rmtree(str(d))

    def test_cor_invalida(self):
        cod, txt = rodar("azul")
        self.assertEqual(cod, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
