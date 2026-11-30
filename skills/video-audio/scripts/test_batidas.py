#!/usr/bin/env python3
"""Testes de batidas.py com trilhas sintéticas de BPM conhecido: python3 test_batidas.py"""
import json
import math
import random
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import batidas as B

try:
    import numpy  # noqa: F401
    TEM_NUMPY = True
except ImportError:   # o batidas.py cai no Python puro; os testes seguem sem numpy
    TEM_NUMPY = False

SR = 22050


def trilha(bpm, seg=24.0, inicio=0.37, oitavos=True, compassos_acento=True):
    """Bumbo (seno 55 Hz com queda) em todo tempo, mais forte no 1º do compasso; caixa no 3º; chimbal nos oitavos."""
    rnd = random.Random(7)
    n = int(SR * seg)
    y = [0.0] * n
    beat = 60.0 / bpm
    k = 0
    while inicio + k * beat < seg - 0.3:
        t0 = inicio + k * beat
        forte = compassos_acento and k % 4 == 0
        for i in range(int(0.18 * SR)):
            j = int(t0 * SR) + i
            if j < n:
                t = i / SR
                y[j] += (0.9 if forte else 0.55) * math.sin(2 * math.pi * (45 * t + 14 * (1 - math.exp(-35 * t)) / 35 * 5)) * math.exp(-t * 22)
        if k % 4 == 2:
            for i in range(int(0.12 * SR)):
                j = int(t0 * SR) + i
                if j < n:
                    y[j] += 0.35 * (rnd.random() * 2 - 1) * math.exp(-i / SR * 30)
        if oitavos:
            for q in (0.0, 0.5):
                for i in range(int(0.03 * SR)):
                    j = int((t0 + q * beat) * SR) + i
                    if j < n:
                        y[j] += 0.18 * (rnd.random() * 2 - 1) * math.exp(-i / SR * 120)
        k += 1
    return y, [inicio + q * beat for q in range(k)]


def grava(y, caminho):
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 30000)) for v in y))


class Sintetica(unittest.TestCase):
    def roda(self, bpm, **kw):
        with tempfile.TemporaryDirectory() as d:
            y, verdade = trilha(bpm, **kw)
            grava(y, Path(d) / "t.wav")
            r = B.analisar(Path(d) / "t.wav", None, None, 70.0, 180.0, TEM_NUMPY)
        return r, verdade

    def confere(self, bpm, r, verdade):
        self.assertAlmostEqual(r["bpm"], bpm, delta=0.8)
        # cada batida encontrada está a menos de 25 ms de uma batida verdadeira
        for t in r["batidas_ms"]:
            if t < 1000 * verdade[-1] + 100:      # depois do último bumbo a grade só continua (extrapolação)
                self.assertLess(min(abs(t - 1000 * v) for v in verdade), 25, "batida %d ms" % t)
        self.assertGreaterEqual(len(r["batidas_ms"]), len(verdade) - 2)

    def test_bpms_conhecidos(self):
        for bpm in (90, 100, 120, 128, 140):
            with self.subTest(bpm=bpm):
                r, verdade = self.roda(bpm)
                self.confere(bpm, r, verdade)

    def test_bpm_fracionado(self):
        r, verdade = self.roda(97.5)
        self.confere(97.5, r, verdade)

    def test_fortes_sao_o_primeiro_tempo(self):
        r, verdade = self.roda(120)
        esperado = [1000 * v for v in verdade[0::4]]
        for t in r["fortes_ms"]:
            self.assertLess(min(abs(t - e) for e in esperado), 25)
        self.assertGreaterEqual(len(r["fortes_ms"]), len(esperado) - 1)

    @unittest.skipUnless(TEM_NUMPY, "numpy ausente")
    def test_python_puro_igual_a_numpy(self):
        with tempfile.TemporaryDirectory() as d:
            y, _ = trilha(110, seg=14)
            grava(y, Path(d) / "t.wav")
            a = B.analisar(Path(d) / "t.wav", None, None, 70.0, 180.0, TEM_NUMPY)
            b = B.analisar(Path(d) / "t.wav", None, None, 70.0, 180.0, False)
        self.assertEqual(a["bpm"], b["bpm"])
        self.assertEqual(a["batidas_ms"], b["batidas_ms"])

    def test_cli_grava_json_e_estende_grade(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "audio").mkdir()
            y, _ = trilha(120, seg=12)
            grava(y, Path(d) / "audio" / "trilha.wav")
            self.assertEqual(B.main(["--projeto", d, "--duracao-s", "20"]), 0)
            j = json.loads((Path(d) / "audio" / "batidas.json").read_text())
        self.assertEqual(set(j), {"bpm", "batidas_ms", "fortes_ms"})
        self.assertGreater(j["batidas_ms"][-1], 18500)       # grade estendida além dos 12 s da trilha

    def test_silencio_da_erro(self):
        with tempfile.TemporaryDirectory() as d:
            grava([0.0] * (SR * 10), Path(d) / "t.wav")
            with self.assertRaises(SystemExit):
                B.analisar(Path(d) / "t.wav", None, None, 70.0, 180.0, TEM_NUMPY)


if __name__ == "__main__":
    unittest.main(verbosity=2)
