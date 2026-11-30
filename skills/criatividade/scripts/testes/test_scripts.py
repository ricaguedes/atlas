import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dedupe  # noqa: E402
import sortear  # noqa: E402
import validar_ideias as v  # noqa: E402


def exemplo():
    fatos = [f"fato concreto {i}" for i in range(15)]
    ideias = [{"id": f"L{l}-{n:02d}", "lote": l, "tecnica": "t", "texto": f"Fazer coisa {l} {n}",
               "fato": n, "prob": 0.2} for l in range(2, 7) for n in range(6)]
    nomes = ["Seguro", "Meio", "Ousado"]
    notas = {"relevante": 4, "original": 3, "de_marca": 4, "memoravel": 3, "executavel": 4}
    filtros = {k: True for k in v.FILTROS}
    return {
        "versao": 1, "cliente": "padaria-x", "tema": "dia-das-maes", "data": "2027-04-20", "modo": "completo",
        "brief": {**{k: "x" for k in v.BRIEF}, "perguntas": ["Como poderíamos a?", "b?", "c?"]},
        "fatos": fatos,
        "insights": [{"texto": "Eu quero X, mas Y", "escolhido": True}] + [{"texto": "z", "escolhido": False}] * 2,
        "cliches": ["mãe é tudo"],
        "ideias": ideias,
        "temas": [{"nome": f"t{i}", "ideias": ["L2-00"], "mais_forte": "L2-00", "mais_estranha": "L3-01"} for i in range(5)],
        "conceitos": [{**{k: "x" for k in v.CAMPOS_CONCEITO}, "nivel": nv, "nome": nm, "frase": "frase curta",
                       "ideias": ["L2-00"]} for nv, nm in zip(["seguro", "intermediario", "ousado"], nomes)],
        "avaliacao": {"filtros": {n: dict(filtros) for n in nomes},
                      "pesos": {"relevante": 0.25, "original": 0.2, "de_marca": 0.2, "memoravel": 0.15, "executavel": 0.2},
                      "notas": {n: dict(notas) for n in nomes}, "testes": {n: "ok" for n in nomes},
                      "recomendado": "Meio", "avaliador": "outro agente"},
        "escolhido": None, "pecas": [],
    }


class TestValidar(unittest.TestCase):
    def test_exemplo_valido(self):
        self.assertEqual(v.validar(exemplo()), [])

    def erros(self, mudar):
        d = copy.deepcopy(exemplo())
        mudar(d)
        return " | ".join(v.validar(d))

    def test_poucas_ideias(self):
        self.assertIn("ideias:", self.erros(lambda d: d.update(ideias=d["ideias"][:20])))

    def test_frase_longa(self):
        self.assertIn("mais de 12", self.erros(lambda d: d["conceitos"][0].update(frase="um " * 13)))

    def test_niveis(self):
        self.assertIn("exatamente 3", self.erros(lambda d: d["conceitos"][2].update(nivel="seguro")))

    def test_original_baixo(self):
        self.assertIn("original < 3", self.erros(lambda d: d["avaliacao"]["notas"]["Meio"].update(original=2)))

    def test_recomendado_reprovado(self):
        self.assertIn("filtros", self.erros(lambda d: d["avaliacao"]["filtros"]["Meio"].update(etica_conar=False)))

    def test_fato_invalido(self):
        self.assertIn("fato inválido", self.erros(lambda d: d["ideias"][0].update(fato=99)))

    def test_escolhido_exige_pecas(self):
        self.assertIn("pecas", self.erros(lambda d: d.update(escolhido="Ousado")))

    def test_escolhido_inexistente(self):
        self.assertIn("escolhido", self.erros(lambda d: d.update(escolhido="Outro")))

    def test_rapido_aceita_menos(self):
        def rapido(d):
            d.update(modo="rapido", fatos=d["fatos"][:8], temas=[])
            d["ideias"] = [i for i in d["ideias"] if i["lote"] <= 4 and i["fato"] < 8]
        self.assertEqual(self.erros(rapido), "")


class TestDedupe(unittest.TestCase):
    def test_acha_parecidas_e_cliche(self):
        ideias = [("a", "Fazer cesta de café da manhã para a mãe no domingo"),
                  ("b", "Montar cesta de café da manhã para mães no domingo"),
                  ("c", "Pintar a vitrine com recados dos filhos")]
        pares, batem = dedupe.achar(ideias, ["cesta de café da manhã com laço para a mãe"], 0.5)
        self.assertEqual([(x, y) for _, x, y in pares], [("a", "b")])
        self.assertTrue(any(x == "a" for _, x, _ in batem))

    def test_diferentes_nao_batem(self):
        pares, _ = dedupe.achar([("a", "Pintar a vitrine de azul"), ("b", "Entregar pão de bicicleta")], [], 0.5)
        self.assertEqual(pares, [])

    def test_cli_codigo_saida(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "i.txt"
            p.write_text("Pintar a vitrine de azul\nEntregar pão de bicicleta\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(dedupe.main([str(p)]), 0)


class TestSortear(unittest.TestCase):
    def test_semente_repete(self):
        self.assertEqual(sortear.sortear("palavra", 3, 7), sortear.sortear("palavra", 3, 7))

    def test_sem_repeticao_no_lote(self):
        itens = sortear.sortear("provocacao", 10, 1)
        self.assertEqual(len(set(itens)), 10)

    def test_combinacao_tem_todas_dimensoes(self):
        combo = sortear.sortear("combinacao", 1, 3)[0]
        self.assertEqual(set(combo), {"formato", "personagem", "cenário", "oferta", "tom", "canal"})

    def test_pedir_demais_falha(self):
        with self.assertRaises(ValueError):
            sortear.sortear("restricao", 999, 1)

    def test_listas_sem_repetidos(self):
        for arq in sortear.ARQUIVOS.values():
            linhas = sortear.ler_linhas(sortear.ASSETS / arq)
            self.assertEqual(len(linhas), len(set(linhas)), arq)


if __name__ == "__main__":
    unittest.main()
