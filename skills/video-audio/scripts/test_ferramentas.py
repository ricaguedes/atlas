#!/usr/bin/env python3
"""Testes leves das ferramentas opcionais (separar, clap_sfx, alinhar_whisperx) que não exigem o ambiente pesado: --help,
caminho sem ambiente (mensagem e código de saída), versão/hash de pasta de saída e a degradação de eventos_sfx. python3 test_ferramentas.py"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SEM_VENV = dict(os.environ, ESTUDIO_CACHE="/nonexistent-atlas-cache")


def rodar(*args, env=SEM_VENV):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, env=env)


class Ferramentas(unittest.TestCase):
    def test_help(self):
        for s in ("separar.py", "clap_sfx.py", "alinhar_whisperx.py"):
            r = rodar(AQUI / s, "--help")
            self.assertEqual(r.returncode, 0, s)
            self.assertIn("Instalação", r.stdout, s)

    def test_sem_ambiente_explica_como_instalar(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "a.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=1", str(f)], check=True)
            r = rodar(AQUI / "separar.py", f)
            self.assertEqual(r.returncode, 2)
            self.assertIn("--instalar demucs", r.stderr)

    def test_pasta_de_saida_versiona_e_reaproveita(self):
        sys.path.insert(0, str(AQUI))
        import separar as S
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            p1, existe = S.pasta_saida(base, "x", "h1", False)
            self.assertEqual((p1.name, existe), ("x_separar_v01", False))
            p1.mkdir()
            (p1 / "voz.wav").write_bytes(b"")
            (p1 / "separar.json").write_text('{"hash": "h1"}')
            self.assertEqual(S.pasta_saida(base, "x", "h1", False), (p1, True))
            self.assertEqual(S.pasta_saida(base, "x", "h2", False)[0].name, "x_separar_v02")
            self.assertEqual(S.pasta_saida(base, "x", "h1", True)[0].name, "x_separar_v02")   # --forcar: nova versão, nunca sobrescreve

    def test_indexar_sem_clap_continua_igual(self):
        with tempfile.TemporaryDirectory() as td:
            pasta, proj = Path(td) / "sons", Path(td) / "p"
            pasta.mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=0.3", str(pasta / "a.wav")], check=True)
            r = rodar(AQUI / "eventos_sfx.py", proj, "--indexar", pasta)
            self.assertEqual(r.returncode, 0)
            self.assertTrue((proj / "audio" / "sfx" / "indice.json").exists())
            self.assertFalse((proj / "audio" / "sfx" / "indice-clap.json").exists())
            self.assertIn("--instalar clap", r.stdout)
            self.assertNotEqual(rodar(AQUI / "eventos_sfx.py", proj, "--buscar", "x").returncode, 0)

    def test_segmentar_palavras(self):
        sys.path.insert(0, str(AQUI))
        import alinhar_whisperx as A
        caps = [{"startMs": 0, "endMs": 400}, {"startMs": 450, "endMs": 800}, {"startMs": 2000, "endMs": 2400}]
        self.assertEqual([len(g) for g in A.segmentar(caps)], [2, 1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
