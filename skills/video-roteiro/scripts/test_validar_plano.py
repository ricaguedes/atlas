#!/usr/bin/env python3
"""Testes do validar_plano.py: campo `legenda` do brief aceita true | false | "propria"."""
import copy, sys, unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import validar_plano  # noqa: E402

BASE = validar_plano.carregar_pasta(str(AQUI.parent / "assets" / "exemplos" / "valido-motion"))


def erros_legenda(valor, tirar=False):
    docs = copy.deepcopy(BASE)
    brief = docs["brief"][0]
    brief.pop("legenda", None) if tirar else brief.__setitem__("legenda", valor)
    return [i for i in validar_plano.validar_docs(docs, so=("brief",)).erros if i[2] == "legenda"]


class Legenda(unittest.TestCase):
    def test_aceita_true_false_e_propria(self):
        for v in (True, False, "propria"):
            self.assertEqual(erros_legenda(v), [], v)

    def test_recusa_outros_valores_e_ausencia(self):
        for v in ("sim", "Propria", 1, None, ["propria"]):
            self.assertTrue(erros_legenda(v), v)
        self.assertTrue(erros_legenda(None, tirar=True))


if __name__ == "__main__":
    unittest.main()
