#!/usr/bin/env python3
"""Testes do preparar.py: tabela e JSON sem instalar nada; item desconhecido recusado."""
import json, subprocess, sys, unittest
from pathlib import Path

P = str(Path(__file__).resolve().parent / "preparar.py")


class TestPreparar(unittest.TestCase):
    def test_json_tem_itens_e_comandos(self):
        r = subprocess.run([sys.executable, P, "--json"], capture_output=True, text=True)
        d = json.loads(r.stdout)
        nomes = [i["nome"] for i in d["itens"]]
        self.assertEqual(nomes[:6], ["python", "ffmpeg", "node", "disco", "chrome", "whisper"])
        self.assertTrue(all(i["instalar"] for i in d["itens"]))
        self.assertTrue(all(isinstance(v, bool) for v in d["chaves"].values()))  # nunca o valor da chave

    def test_item_desconhecido(self):
        r = subprocess.run([sys.executable, P, "--instalar", "xyz"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("item desconhecido", r.stderr)


if __name__ == "__main__":
    unittest.main()
