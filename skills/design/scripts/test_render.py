#!/usr/bin/env python3
"""Testes do render.py: python3 test_render.py (os que precisam do Chrome pulam se ele não existir)."""
import os
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

import render as R


def png_liso(caminho: Path, cor=(200, 120, 40), l=40, a=40):
    linha = b"\x00" + bytes(cor) * l
    def bloco(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    caminho.write_bytes(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", l, a, 8, 2, 0, 0, 0))
                        + bloco(b"IDAT", zlib.compress(linha * a)) + bloco(b"IEND", b""))


def ultima_linha(png: Path) -> list:
    """Pixels RGB da última linha (decodifica os filtros PNG; só para teste)."""
    d = png.read_bytes()
    w, h, _, cor = struct.unpack(">IIBB", d[16:26])
    ch, idat, i = {2: 3, 6: 4}[cor], b"", 8
    while i < len(d):
        n, tipo = struct.unpack(">I4s", d[i:i + 8])
        idat += d[i + 8:i + 8 + n] if tipo == b"IDAT" else b""
        i += 12 + n
    cru, ant, lw = zlib.decompress(idat), bytearray(w * ch), w * ch
    for y in range(h):
        f, lin = cru[y * (lw + 1)], bytearray(cru[y * (lw + 1) + 1:(y + 1) * (lw + 1)])
        for x in range(lw):
            a, b, c = (lin[x - ch] if x >= ch else 0), ant[x], (ant[x - ch] if x >= ch else 0)
            p = a + b - c
            lin[x] = (lin[x] + [0, a, b, (a + b) // 2, a if abs(p - a) <= min(abs(p - b), abs(p - c)) else b if abs(p - b) <= abs(p - c) else c][f]) & 255
        ant = lin
    return [tuple(ant[x * ch:x * ch + 3]) for x in range(w)]


PAGINA = """<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;width:400px;height:300px;background:#fff;font-family:sans-serif}
.ok{position:absolute;left:40px;top:40px;font-size:20px;color:#111}
.fraco{position:absolute;left:40px;top:80px;font-size:16px;color:#bbb}
.miudo{position:absolute;left:40px;top:120px;font-size:8px;color:#000}
.caixa{position:absolute;left:200px;top:40px;width:80px;height:20px;overflow:hidden;font-size:16px}
.fora{position:absolute;left:380px;top:200px;font-size:16px;white-space:nowrap}
.foto{position:absolute;left:0;top:220px;width:400px;height:80px;background:url(f.png) center/cover}
.sem{position:absolute;left:20px;top:240px;font-size:20px;color:#fff}
.faixa{position:absolute;left:200px;top:236px;padding:4px;background:rgba(0,0,0,.7)}
.faixa span{font-size:20px;color:#fff}
.vetor{position:absolute;left:300px;top:150px;width:60px;height:60px;background:url(v.svg)}
</style></head><body>
<div class="ok">Título legível</div><div class="fraco">cinza claro</div><div class="miudo">letra miúda</div>
<div class="caixa">texto longo que não cabe nesta caixa pequena</div><div class="fora">vazando</div>
<div class="foto"></div><div class="sem">sem faixa</div><div class="faixa"><span>com faixa</span></div>
<div class="vetor"></div><div data-ignorar style="position:absolute;left:390px;top:5px;font-size:6px;color:#eee">marca</div>
</body></html>"""


class TestSemChrome(unittest.TestCase):
    def test_chrome_pedido_inexistente_e_erro(self):
        with mock.patch.dict(os.environ, {"CHROME_PATH": "/nao/existe/chrome"}):
            with self.assertRaises(R.ErroRender):
                R.achar_chrome()

    def test_url_e_png(self):
        self.assertEqual(R.url_de("http://x/a.html"), "http://x/a.html")
        self.assertTrue(R.url_de("a.html").startswith("file://"))
        with tempfile.TemporaryDirectory() as d:
            png_liso(Path(d) / "a.png", l=7, a=3)
            self.assertEqual(R.tamanho_png(Path(d) / "a.png"), (7, 3))
            self.assertEqual(R.tamanho_png(Path(d) / "nada.png"), (0, 0))

    def test_recortar_png_mantem_as_linhas_de_cima(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.png"
            png_liso(p, l=7, a=5)
            R.recortar_png(p, 3)
            self.assertEqual(R.tamanho_png(p), (7, 3))
            idat = p.read_bytes()[p.read_bytes().index(b"IDAT") + 4:]
            self.assertEqual(len(zlib.decompressobj().decompress(idat)), 3 * (1 + 7 * 3))

    def test_injetado_na_mesma_pasta(self):
        with tempfile.TemporaryDirectory() as d:
            h = Path(d) / "p.html"
            h.write_text("<html><head></head><body>x</body></html>", encoding="utf-8")
            t = R._injetado(h, "<i>J</i>", "</body>")
            self.assertEqual(t.parent, h.parent)
            self.assertIn("x<i>J</i></body>", t.read_text(encoding="utf-8"))
            t.unlink()


class TestComChrome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            R.achar_chrome()
        except R.ErroRender:
            raise unittest.SkipTest("sem Chrome/Edge/Chromium")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        png_liso(cls.d / "f.png")
        (cls.d / "v.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4"/></svg>')
        (cls.d / "p.html").write_text(PAGINA, encoding="utf-8")
        cls.med = R.medir(cls.d / "p.html", 400, 300, area=(10, 10, 380, 280), minimo_px=10)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def falha(self, trecho):
        return [f for f in self.med["falhas"] if trecho in f]

    def test_png_tamanho_exato_e_escala(self):
        s = R.html_para_png(self.d / "p.html", self.d / "s.png", 400, 300)
        self.assertEqual(R.tamanho_png(s), (400, 300))
        s = R.html_para_png(self.d / "p.html", self.d / "s2.png", 400, 300, escala=300 / 96)
        self.assertEqual(R.tamanho_png(s), (1250, 938))

    def test_sem_faixa_branca_no_rodape(self):
        """Regressão: o headless às vezes pintava menos que a janela (faixa branca embaixo). Vários tamanhos, 3 vezes."""
        for w, h in [(1280, 720), (1080, 1920), (300, 250)] * 3:
            (self.d / "r.html").write_text('<html><head><style>html,body{margin:0;background:#33c;width:%dpx;height:%dpx;'
                                           'position:relative}i{position:absolute;left:0;right:0;bottom:0;height:4px;'
                                           'background:#c33}</style></head><body><i></i></body></html>' % (w, h))
            s = R.html_para_png(self.d / "r.html", self.d / "r.png", w, h)
            self.assertEqual(R.tamanho_png(s), (w, h))
            self.assertEqual(set(ultima_linha(s)), {(0xcc, 0x33, 0x33)})  # a faixa da própria página, nada de branco

    def test_pdf_em_mm(self):
        (self.d / "m.html").write_text('<html><head></head><body style="margin:0"><div style="width:154mm;height:216mm;'
                                       'background:#08c"></div><div style="width:154mm;height:216mm"></div></body></html>')
        s = R.html_para_pdf(self.d / "m.html", self.d / "s.pdf", 154, 216)
        l, a = R.tamanho_pdf_mm(s)
        self.assertAlmostEqual(l, 154, delta=0.3)
        self.assertAlmostEqual(a, 216, delta=0.3)  # o Chrome arredonda a página em até ~0,2 mm
        self.assertEqual(R.paginas_pdf(s), 2)  # 2 faces = 2 páginas, sem página em branco
        self.assertFalse(list(self.d.glob(".m.atlas-*")))  # cópia temporária apagada

    def test_medir_pega_cada_erro(self):
        self.assertTrue(self.falha('contraste') and 'cinza claro' in self.falha('contraste')[0])
        self.assertTrue(self.falha('abaixo do mínimo 10px') and 'letra miúda' in self.falha('abaixo')[0])
        self.assertTrue(self.falha('estoura') and 'texto longo' in self.falha('estoura')[0])
        self.assertTrue(self.falha('fora da área') and 'vazando' in self.falha('fora da área')[0])
        self.assertTrue(self.falha('sem faixa') and '"sem faixa"' in self.falha('sem faixa')[0])
        self.assertEqual(self.med["menor_fonte"], 8)

    def test_medir_nao_acusa_o_que_esta_certo(self):
        juntas = " ".join(self.med["falhas"])
        for ok in ("Título legível", "com faixa", "marca"):
            self.assertNotIn(ok, juntas)
        foto = [i for i in self.med["imagens"] if i["arquivo"] == "f.png"][0]
        self.assertEqual(foto["natural"], [40, 40])
        self.assertEqual(foto["dpi"], 10)  # 40 px esticados em 400 px CSS (cover) = 96 / 10
        self.assertFalse([i for i in self.med["imagens"] if i["arquivo"] == "v.svg"])  # vetor fica fora da conta de dpi
        faixa = [t for t in self.med["textos"] if "com faixa" in t["nome"]][0]
        self.assertGreater(faixa["contraste"], 4.5)


if __name__ == "__main__":
    unittest.main(verbosity=1)
