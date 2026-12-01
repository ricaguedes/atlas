#!/usr/bin/env python3
"""Testes da skill thumbnail: python3 test_thumb.py (ou python3 -m unittest test_thumb).
Imagens sintéticas (Pillow) cobrem o checar_thumb; o capa.py é testado montando o HTML e, se houver Chrome,
renderizando de verdade (senão o teste de render é pulado e aparece como SKIP)."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import checar_thumb as ct  # noqa: E402

TOKENS = ":root{--primary:#8c2f0f;--primary-foreground:#fff;--accent:#f2b705;--accent-foreground:#1a1208;" \
         "--foreground:#1a1208;--background:#fff8ee;--muted:#eee;--radius:8px;--fonte-titulo:sans-serif}"


def fonte(t):
    try:
        return ImageFont.load_default(size=t)
    except TypeError:
        raise unittest.SkipTest("Pillow < 10.1 sem fonte escalável")


def par(pasta, nome, tam=(1920, 1080), fundo=(140, 47, 15), texto="", xy=(90, 80), cor=(255, 255, 255),
        contorno=8, tfonte=170, borda=None):
    """Grava nome.png (com texto) e nome_sem-texto.png, e o .meta.json, como o capa.py faz."""
    base = Image.new("RGB", tam, fundo)
    d = ImageDraw.Draw(base)
    d.ellipse((tam[0] * .45, tam[1] * .3, tam[0] * .8, tam[1] * .75), fill=(242, 183, 5))
    if borda:
        d.rectangle((0, 0, tam[0] - 1, tam[1] - 1), outline=borda, width=40)
    p = os.path.join(pasta, nome)
    base.save(p + "_sem-texto.png")
    img = base.copy()
    if texto:
        ImageDraw.Draw(img).text(xy, texto, font=fonte(tfonte), fill=cor, stroke_width=contorno, stroke_fill=(20, 15, 8))
    img.save(p + ".png")
    with open(p + ".meta.json", "w", encoding="utf-8") as f:
        json.dump({"texto": texto, "plataforma": "youtube" if tam[0] > tam[1] else "reels"}, f)
    return p + ".png"


def erros(c):
    return {i[1] for i in c["itens"] if i[0] == "erro"}


def avisos(c):
    return {i[1] for i in c["itens"] if i[0] == "aviso"}


class Contas(unittest.TestCase):
    def test_razao_wcag(self):
        self.assertAlmostEqual(ct.razao(255, 0), 21.0, places=1)
        self.assertAlmostEqual(ct.razao(100, 100), 1.0)

    def test_otsu_separa(self):
        h = [0] * 256
        h[20], h[230] = 300, 700
        g = ct.otsu(h)
        self.assertEqual(len(g), 2)
        self.assertAlmostEqual(g[0][1], 20)
        self.assertAlmostEqual(g[1][0], 0.7)

    def test_palavras_e_titulo(self):
        r, m = [], {}
        ct.checar_palavras("Como fazer pão de queijo que não murcha", "Como fazer pão de queijo que não murcha", r, m)
        self.assertEqual({i[1] for i in r if i[0] == "erro"}, {"texto", "pacote"})
        r = []
        ct.checar_palavras("24h depois", "Como fazer pão de queijo que não murcha", r, {})
        self.assertEqual(r, [])
        r = []
        ct.checar_palavras("SAL", "Salgado de festa", r, {})  # pedaço de palavra não é repetição
        self.assertEqual(r, [])


class Checagem(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_boa_passa(self):
        c = ct.checar(par(self.d, "boa", texto="24H DEPOIS"))
        self.assertEqual(erros(c), set(), c["itens"])
        self.assertGreater(c["medidas"]["contraste"], 4.5)
        self.assertGreater(c["medidas"]["letra_pct"], 8)

    def test_canto_ocupado(self):
        c = ct.checar(par(self.d, "canto", texto="OLHA", xy=(1650, 950), tfonte=90))
        self.assertIn("canto", erros(c))

    def test_baixo_contraste(self):
        c = ct.checar(par(self.d, "fraco", texto="DEPOIS", cor=(160, 60, 25), contorno=0))
        self.assertIn("contraste", erros(c))

    def test_texto_invisivel(self):
        c = ct.checar(par(self.d, "some", texto="DEPOIS", cor=(141, 48, 16), contorno=0))
        self.assertIn("contraste", erros(c))

    def test_texto_demais_e_letra_pequena(self):
        c = ct.checar(par(self.d, "muito", texto="como fazer pao de queijo facil", tfonte=40))
        self.assertIn("texto", erros(c))
        self.assertIn("legibilidade", erros(c))

    def test_letra_pequena_em_faixa_grande(self):
        p = par(self.d, "faixa", texto="")
        img = Image.open(p[:-4] + "_sem-texto.png").copy()
        d = ImageDraw.Draw(img)
        d.rectangle((80, 80, 900, 330), fill=(20, 15, 8))  # faixa alta (23% da altura) com letra baixa dentro
        d.text((120, 180), "DEPOIS", font=fonte(40), fill=(255, 255, 255))
        img.save(p)
        c = ct.checar(p)
        self.assertIn("legibilidade", erros(c), c["medidas"])

    def test_meta_vence_titulo_da_linha_de_comando(self):
        p = par(self.d, "m", texto="24H DEPOIS")
        with open(p[:-4] + ".meta.json", "w", encoding="utf-8") as f:
            json.dump({"texto": "24H DEPOIS", "titulo": "Receita de pão", "plataforma": "youtube"}, f)
        c = ct.checar(p, plat="reels", titulo="24h depois")
        self.assertEqual((c["plataforma"], erros(c)), ("youtube", set()))

    def test_proporcao_e_resolucao(self):
        self.assertIn("proporção", erros(ct.checar(par(self.d, "quadrada", tam=(1080, 1080)))))
        self.assertIn("resolução", erros(ct.checar(par(self.d, "mini", tam=(480, 270)))))

    def test_borda_branca_avisa(self):
        self.assertIn("feed", avisos(ct.checar(par(self.d, "branca", fundo=(255, 255, 255)))))

    def test_vertical_fora_do_recorte(self):
        c = ct.checar(par(self.d, "vert", tam=(1080, 1920), texto="TOPO", xy=(300, 60), tfonte=150))
        self.assertIn("recorte", erros(c))
        c = ct.checar(par(self.d, "vert2", tam=(1080, 1920), texto="CENTRO", xy=(200, 400), tfonte=150))
        self.assertEqual(erros(c), set(), c["itens"])

    def test_sem_versao_sem_texto_vira_info(self):
        p = par(self.d, "solta", texto="OI")
        os.remove(p[:-4] + "_sem-texto.png")
        c = ct.checar(p)
        self.assertIn(("info", "contraste"), {(i[0], i[1]) for i in c["itens"]})

    def test_caixa_aproximada(self):
        p = par(self.d, "cx", texto="OI", xy=(90, 80))
        os.remove(p[:-4] + "_sem-texto.png")
        c = ct.checar(p, caixa=[60, 60, 400, 260])
        self.assertIn("contraste", c["medidas"])

    def test_folha_e_cli(self):
        a, b = par(self.d, "a", texto="24H"), par(self.d, "v", tam=(1080, 1920), texto="OI", xy=(300, 500))
        f = os.path.join(self.d, "folha.png")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ct.main([a, b, "--folha", f, "--relatorio", os.path.join(self.d, "c.md")]), 0)
        self.assertGreater(Image.open(f).width, 400)
        ruim = par(self.d, "r", texto="X", xy=(1650, 950), tfonte=90)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ct.main([ruim]), 1)


class Capa(unittest.TestCase):
    def setUp(self):
        import capa
        self.capa = capa
        self.d = tempfile.mkdtemp()
        with open(os.path.join(self.d, "tokens.css"), "w") as f:
            f.write(TOKENS)
        Image.new("RGBA", (400, 300), (242, 183, 5, 255)).save(os.path.join(self.d, "p.png"))
        self.cfg = {"modelo": "heroi-16x9", "tokens": "tokens.css", "texto": "24h *depois*",
                    "campos": {"principal": "p.png"}, "titulo": "Pão de queijo que não murcha"}

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_montar_preenche(self):
        h, w, a, visivel = self.capa.montar(self.cfg, self.d, "sem-texto")
        self.assertEqual((w, a), (1920, 1080))
        self.assertNotIn("{{", h)
        self.assertIn('class="sem-texto"', h)
        self.assertIn("<em>depois</em>", h)
        self.assertEqual(visivel, "24h depois")

    def test_rotulos_contam_como_texto(self):
        cfg = dict(self.cfg, modelo="antes-depois-16x9", texto="",
                   campos={"antes": "p.png", "depois": "p.png", "rotulo_antes": "Errado", "rotulo_depois": "Certo"})
        self.assertEqual(self.capa.montar(cfg, self.d, "")[3], "Errado Certo")

    def test_detecta_render_incompleto(self):
        p = par(self.d, "g", texto="24H", xy=(90, 80))
        st = p[:-4] + "_sem-texto.png"
        textos = [{"x": 90, "y": 80, "l": 300, "a": 200}]
        self.assertEqual(self.capa.diferenca_fora_do_texto(p, st, textos), 0)
        img = Image.open(st).copy()
        ImageDraw.Draw(img).rectangle((0, 1017, 1919, 1079), fill=(255, 255, 255))  # faixa branca do Chrome
        img.save(st)
        self.assertGreater(self.capa.diferenca_fora_do_texto(p, st, textos), 0.01)

    def test_falta_imagem(self):
        with self.assertRaises(SystemExit):
            self.capa.montar(dict(self.cfg, campos={}), self.d, "")

    def test_todos_os_modelos_tem_tamanho_e_sem_texto(self):
        pasta = os.path.join(os.path.dirname(AQUI), "assets")
        for nome in sorted(os.listdir(pasta)):
            with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                h = f.read()
            self.assertRegex(h, r"html, body \{[^}]*width: \d+px; height: \d+px", nome)
            self.assertIn(".sem-texto .texto", h, nome)
            self.assertIn("{{tokens}}", h, nome)
            self.assertNotRegex(h, r"#[0-9a-fA-F]{3,6}\b", nome + ": cor fora dos tokens")

    def test_render_de_verdade(self):
        try:
            self.capa.render.achar_chrome()
        except BaseException:
            self.skipTest("sem Chrome/Edge/Chromium")
        js = os.path.join(self.d, "c.json")
        with open(js, "w", encoding="utf-8") as f:
            json.dump(dict(self.cfg, saida="c.jpg"), f)
        saida, plat, _ = self.capa.gerar(js)
        self.assertEqual(Image.open(saida).size, (1920, 1080))
        self.assertTrue(os.path.isfile(os.path.join(self.d, "c_sem-texto.png")))
        c = ct.checar(saida)
        self.assertEqual(c["texto"], "24h depois")
        self.assertIn("contraste", c["medidas"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
