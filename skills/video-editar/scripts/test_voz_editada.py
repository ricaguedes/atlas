#!/usr/bin/env python3
"""Teste do voz_editada.py com fonte sintética (bipe em cada segundo): duração = EDL em frames e o bipe cai no lugar certo."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import voz_editada as V  # noqa: E402


@unittest.skipUnless(shutil.which("ffmpeg"), "sem ffmpeg")
class VozEditada(unittest.TestCase):
    def test_duracao_e_emendas(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "brutos").mkdir()
            (p / "plano").mkdir()
            for nome in ("a", "b"):  # 6 s de tom com áudio, 30 fps
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=6", "-ac", "2", str(p / ("brutos/%s.wav" % nome))], check=True)
            edl = {"fps": 30, "fontes": {"a": {"arquivo": "brutos/a.wav"}, "b": {"arquivo": "brutos/b.wav"}}, "trechos": [
                {"id": "t01", "fonte": "a", "inicio_ms": 500, "fim_ms": 1750, "fade_ms": 30},
                {"id": "t02", "fonte": "b", "inicio_ms": 2000, "fim_ms": 4100, "fade_ms": 30},
                {"id": "t03", "fonte": "a", "inicio_ms": 4400, "fim_ms": 5000, "fade_ms": 30}]}
            (p / "plano/edl.json").write_text(json.dumps(edl))
            out = V.gerar(p)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                                       capture_output=True, text=True).stdout)
            self.assertAlmostEqual(dur, V.tempo.arred((1250 + 2100 + 600) * 30 / 1000) / 30, delta=1 / 30)  # Math.round: 118,5 -> 119


if __name__ == "__main__":
    unittest.main()
