#!/usr/bin/env python3
"""Testes do tokens.py (só biblioteca padrão): python3 test_tokens.py"""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import tokens as T

AQUI = Path(__file__).resolve().parent
MODELO = AQUI.parent / "assets" / "tokens.modelo.json"


def rodar(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        cod = T.main([str(a) for a in args])
    return cod, out.getvalue()


class TestCor(unittest.TestCase):
    def test_razao_wcag(self):
        self.assertAlmostEqual(T.razao(T.ler_cor("#000"), T.ler_cor("#fff")), 21.0, places=2)
        self.assertAlmostEqual(T.razao(T.ler_cor("#767676"), T.ler_cor("#ffffff")), 4.54, places=2)

    def test_formatos(self):
        self.assertEqual(T.para_hex(T.ler_cor("oklch(0.577 0.245 27.325)")), "#e7000b")
        self.assertEqual(T.para_hex(T.ler_cor("oklch(1 0 0 / 10%)")), "#ffffff1a")
        self.assertEqual(T.para_hex(T.ler_cor({"colorSpace": "srgb", "components": [1, 0, 0]})), "#ff0000")
        self.assertEqual(T.para_hex(T.ler_cor("rgb(255 128 0)")), "#ff8000")
        with self.assertRaises(T.Erro):
            T.ler_cor("azul")

    def test_alias_e_ciclo(self):
        raiz = {"a": {"$value": "{b}"}, "b": {"$value": "#123456"}, "c": {"$value": "{d}"}, "d": {"$value": "{c}"}}
        self.assertEqual(T.valor(raiz, "{a}"), "#123456")
        with self.assertRaises(T.Erro):
            T.valor(raiz, "{c}")


class TestGerar(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.tok = self.d / "tokens.json"
        shutil.copy(str(MODELO), str(self.tok))

    def tearDown(self):
        shutil.rmtree(str(self.d))

    def test_modelo_passa_e_gera_tudo(self):
        cod, txt = rodar(self.tok, "--saida", self.d / "g")
        self.assertEqual(cod, 0, txt)
        for n in ("tokens.css", "fontes.css", "tailwind.css", "tema.ts", "contraste.md", "amostra.html"):
            self.assertTrue((self.d / "g" / n).is_file(), n)
        css = (self.d / "g" / "tokens.css").read_text()
        self.assertIn(":root {", css)
        self.assertIn(".dark {", css)
        self.assertIn("--color-primary: var(--primary);", (self.d / "g" / "tailwind.css").read_text())

    def test_color_scheme_e_theme_color(self):
        rodar(self.tok, "--saida", self.d / "g")
        css = (self.d / "g" / "tokens.css").read_text()
        self.assertRegex(css, r"(?s):root \{[^}]*color-scheme: light;")
        self.assertRegex(css, r"(?s)\.dark \{\s*color-scheme: dark;")
        self.assertRegex(css, r'name="theme-color" content="#[0-9a-f]{6}" media="\(prefers-color-scheme: light\)"')

    def test_par_ruim_reprova(self):
        d = json.loads(self.tok.read_text())
        d["cor"]["claro"]["muted-foreground"] = {"$value": "#a0a7b0"}
        self.tok.write_text(json.dumps(d))
        cod, txt = rodar(self.tok, "--so-checar")
        self.assertEqual(cod, 1)
        self.assertIn("FALHA claro: muted-foreground sobre muted", txt)
        self.assertEqual(rodar("--par", "#9a9a9a", "#ffffff")[0], 1)

    def test_falha_sugere_cor_que_passa(self):
        d = json.loads(self.tok.read_text())
        d["cor"]["claro"]["muted-foreground"] = {"$value": "#a0a7b0"}
        self.tok.write_text(json.dumps(d))
        txt = rodar(self.tok, "--so-checar")[1]
        sug = txt.split("mesma matiz que passa: ")[1][:7]
        self.assertGreaterEqual(T.razao(T.ler_cor(sug), T.ler_cor("#eef1f5")), 4.5)

    def test_marca_clara_ajusta_foco_e_grafico(self):
        d = json.loads(self.tok.read_text())
        d["marca"]["primaria"] = {"$value": "#ffd400"}  # amarelo: 1,4:1 sobre branco
        d["cor"]["claro"]["primary"] = {"$value": "#6b5800"}
        d["$extensions"]["estudio.video"]["textoSobreMarca"] = "#1a1a1a"
        self.tok.write_text(json.dumps(d))
        cod, txt = rodar(self.tok, "--saida", self.d / "g")
        self.assertEqual(cod, 0, txt)
        self.assertIn("chart-1 herda {marca.primaria}", txt)
        self.assertIn("ring herda {marca.primaria}", txt)
        css = (self.d / "g" / "tokens.css").read_text()
        chart = css.split("--chart-1: ")[1][:7]
        self.assertGreaterEqual(T.razao(T.ler_cor(chart), T.ler_cor("#ffffff")), 3.0)
        self.assertIn("--sidebar-ring: %s;" % css.split("--ring: ")[1][:7], css)

    def test_uso_video_so_pares_do_video(self):
        d = json.loads(self.tok.read_text())
        d["$extensions"]["estudio.design"]["uso"] = "video"
        d["marca"]["primaria"] = {"$value": "#ffd400"}
        d["marca"]["destaque"] = {"$value": "#a35c00"}  # vídeo claro: destaque escuro
        d["cor"] = {"claro": {k: d["cor"]["claro"][k] for k in ("background", "foreground", "primary", "primary-foreground")}}
        d["$extensions"]["estudio.video"]["textoSobreMarca"] = "#1a1a1a"
        self.tok.write_text(json.dumps(d))
        cod, txt = rodar(self.tok, "--saida", self.d / "g")
        self.assertEqual(cod, 0, txt)
        self.assertIn("Contraste (uso video): 3 par(es)", txt)
        self.assertIn("--video-marca: #ffd400;", (self.d / "g" / "video.css").read_text())
        self.assertIn('--ds-uso: "video";', (self.d / "g" / "tokens.css").read_text())

    def test_tema_nome_da_marca(self):
        alvo = self.d / "src" / "tema.ts"
        rodar(self.tok, "--tema-ts", alvo)  # modelo com marca.nome vazio: fica o do tema
        self.assertIn("nome: '' as string,", alvo.read_text())
        alvo.write_text(alvo.read_text().replace("nome: '' as string,", "nome: 'Feito à mão' as string,"))
        rodar(self.tok, "--tema-ts", alvo)
        self.assertIn("nome: 'Feito à mão' as string,", alvo.read_text())  # sem nome nos tokens, mantém
        d = json.loads(self.tok.read_text())
        d["marca"]["nome"] = {"$type": "string", "$value": "Padaria D'Ouro"}
        self.tok.write_text(json.dumps(d))
        rodar(self.tok, "--tema-ts", alvo)
        self.assertIn("nome: 'Padaria D\\'Ouro' as string,", alvo.read_text())
        rodar(self.tok, "--tema-ts", alvo, "--nome", "Outra Marca")
        self.assertIn("nome: 'Outra Marca' as string,", alvo.read_text())

    def test_tema_idempotente_preserva_resto(self):
        alvo = self.d / "src" / "tema.ts"
        rodar(self.tok, "--tema-ts", alvo)
        editado = alvo.read_text().replace("look: {ativo: false", "look: {ativo: true")
        alvo.write_text(editado)
        rodar(self.tok, "--tema-ts", alvo)
        self.assertEqual(alvo.read_text(), editado)

    def test_temporada_so_o_que_muda(self):
        t = self.d / "natal.tokens.json"
        t.write_text(json.dumps({"cor": {"claro": {"primary": {"$value": "#a4161a"}}}}))
        cod, txt = rodar(self.tok, "--temporada", t, "--saida", self.d / "g")
        self.assertEqual(cod, 0, txt)
        css = (self.d / "g" / "temporada-natal.css").read_text()
        self.assertIn("--primary: #a4161a;", css)
        self.assertNotIn("--background", css)

    def test_estilo_e_desfoque(self):
        j = json.loads(self.tok.read_text())
        j["$extensions"]["estudio.design"]["estilo"] = {"base": "minimalista", "acento": "glassmorphism"}
        j["desfoque"] = {"$type": "dimension", "superficie": {"$value": {"value": 16, "unit": "px"}}}
        self.tok.write_text(json.dumps(j))
        cod, txt = rodar(self.tok, "--saida", self.d / "g")
        self.assertEqual(cod, 0, txt)
        self.assertIn('--ds-estilo: "minimalista + glassmorphism";', (self.d / "g" / "tokens.css").read_text())
        self.assertIn("--desfoque-superficie: 16px;", (self.d / "g" / "tokens.css").read_text())
        self.assertIn("--blur-superficie: var(--desfoque-superficie);", (self.d / "g" / "tailwind.css").read_text())
        for ruim in ("minimalista + bento + flat", {"base": "minimalista", "acento": ["bento", "flat"]}, "vaporwave"):
            j["$extensions"]["estudio.design"]["estilo"] = ruim
            self.tok.write_text(json.dumps(j))
            cod, txt = rodar(self.tok, "--so-checar")
            self.assertEqual(cod, 2, ruim)
            self.assertIn("estilo", txt)


if __name__ == "__main__":
    unittest.main()
