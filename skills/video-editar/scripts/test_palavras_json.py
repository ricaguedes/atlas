#!/usr/bin/env python3
"""Testes de palavras_json.py (legenda das transcrições das fontes + EDL): python3 test_palavras_json.py"""
import json
import tempfile
import unittest
from pathlib import Path

import palavras_json as P


def cap(t, a, b, conf=0.99):
    return {"text": " " + t, "startMs": a, "endMs": b, "timestampMs": None, "confidence": conf}


class Legenda(unittest.TestCase):
    def projeto(self, d, trechos, caps):
        d = Path(d)
        (d / "plano").mkdir()
        (d / "_organizacao" / "transcricoes").mkdir(parents=True)
        (d / "_organizacao" / "transcricoes" / "a.json").write_text(json.dumps(caps))
        edl = {"versao": 1, "fps": 30, "largura": 1080, "altura": 1920, "duracao_ms": 0,
               "fontes": {"a": {"arquivo": "brutos/video/a.mp4", "proxy": None, "transcricao": "_organizacao/transcricoes/a.json", "duracao_ms": 20000}},
               "trechos": [{"id": "t%02d" % (i + 1), "fonte": "a", "inicio_ms": x, "fim_ms": y, "fade_ms": 30} for i, (x, y) in enumerate(trechos)]}
        (d / "plano" / "edl.json").write_text(json.dumps(edl))
        return d

    def roda(self, d):
        P.sys.argv = ["palavras_json.py", str(d)]
        P.main()
        return json.loads((Path(d) / "audio" / "palavras.json").read_text())

    def test_tempos_na_timeline_e_palavra_cortada_sai(self):
        caps = [cap("Olá", 100, 400), cap("tudo", 400, 700), cap("lixo", 2000, 2500),          # 2000-2500 cai no corte
                cap("Hoje", 5000, 5300), cap("vamos", 5300, 5700), cap("ver", 5800, 6000), cap("tchau", 9000, 9500)]
        with tempfile.TemporaryDirectory() as td:
            d = self.projeto(td, [(0, 1000), (5000, 6100)], caps)
            r = self.roda(d)
        self.assertEqual([f["id"] for f in r["falas"]], ["t01", "t02"])
        self.assertEqual([p["texto"] for f in r["falas"] for p in f["palavras"]], ["Olá", "tudo", "Hoje", "vamos", "ver"])
        t2 = r["falas"][1]["palavras"]
        self.assertEqual(t2[0]["inicio_ms"], 1000)                      # t02 começa na timeline em 1000 ms (30 frames)
        self.assertEqual(t2[1]["inicio_ms"], 1300)
        self.assertEqual(r["falas"][0]["palavras"][0]["inicio_ms"], 100)

    def test_palavra_na_borda_e_aparada_na_borda(self):
        caps = [cap("quase", 800, 1150), cap("fora", 1000, 1100), cap("entra", 4800, 5200)]   # t01: 0-1000; t02 começa em 5000
        with tempfile.TemporaryDirectory() as td:
            r = self.roda(self.projeto(td, [(0, 1000), (5000, 6000)], caps))
        self.assertEqual([p["texto"] for f in r["falas"] for p in f["palavras"]], ["quase", "entra"])   # 'fora' tem o meio no corte
        self.assertEqual(r["falas"][0]["palavras"][0]["fim_ms"], 1000)        # aparada no fim do trecho
        self.assertEqual(r["falas"][1]["palavras"][0]["inicio_ms"], 1000)     # aparada no início do trecho (posição na timeline)

    def test_posicao_acompanha_o_arredondamento_do_edl_ts(self):
        # trechos de 1015 ms a 30 fps: o 2º começa no frame round(1015*.03)=30 (1000 ms), e a fonte entra em round(5004*.03)=150 (5000 ms)
        caps = [cap("x", 5010, 5100)]
        with tempfile.TemporaryDirectory() as td:
            r = self.roda(self.projeto(td, [(0, 1015), (5004, 6019)], caps))
        self.assertEqual(r["falas"][0]["palavras"][0]["inicio_ms"], 1010)     # 1000 + (5010 - 5000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
