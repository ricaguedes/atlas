#!/usr/bin/env python3
"""Testes do logo_export.py: python3 test_logo_export.py
O render de verdade roda com o motor disponível (rsvg-convert, cairosvg ou Chrome); sem nenhum, esses testes são pulados.
Texto em curvas: precisa de fontTools e da variável FONTE_TESTE=<arquivo.ttf>; sem eles, pulado."""
import contextlib
import io
import os
import shutil
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

import logo_export as L

SIMBOLO = ('<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
           '<circle cx="50" cy="50" r="45" fill="currentColor"/>'
           '<rect class="destaque" x="35" y="35" width="30" height="30" fill="currentColor"/></svg>')


def png_falso(w, h):
    linha = b"\x00" + b"\x00\x00\x00\xff" * w
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    bloco = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", ihdr) + bloco(b"IDAT", zlib.compress(linha * h)) + bloco(b"IEND", b"")


def rodar(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        cod = L.main([str(a) for a in args])
    return cod, out.getvalue()


def motor():
    try:
        return L.escolher_motor()
    except L.Erro:
        return None


class TestSvg(unittest.TestCase):
    def test_versoes_trocam_currentcolor(self):
        s = L.limpar(SIMBOLO)
        cor = L.versao(s, "#6b3e26", "#c48526")
        self.assertNotIn("currentColor", cor)
        self.assertIn(".destaque{fill:#c48526}", cor)
        self.assertIn('fill="#000000"', L.versao(s, "#000000"))
        self.assertNotIn("<?xml", s)

    def test_caixa_e_dimensoes(self):
        self.assertEqual(L.caixa(SIMBOLO), (0, 0, 100, 100))
        largo = '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="100"></svg>'
        self.assertEqual(L.dims(largo, 1024), (1024, 256))

    def test_emoldurar_centraliza(self):
        m = L.emoldurar(L.limpar(SIMBOLO), "#fffaf5", 0.56)
        self.assertIn('<rect width="1000" height="1000" fill="#fffaf5"/>', m)
        self.assertIn('x="220" y="220" width="560" height="560"', m)

    def test_texto_sem_fonte_recusa(self):
        d = Path(tempfile.mkdtemp())
        (d / "t.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 50"><text x="0" y="40">Oi</text></svg>')
        cod, txt = rodar(d / "t.svg", "--saida", d / "o")
        self.assertEqual(cod, 2)
        self.assertIn("--fonte", txt)
        shutil.rmtree(str(d))

    def test_ico_com_pngs(self):
        d = Path(tempfile.mkdtemp())
        ps = []
        for n in (16, 32, 48):
            (d / ("%d.png" % n)).write_bytes(png_falso(n, n))
            ps.append(d / ("%d.png" % n))
        b = L.ico(ps)
        self.assertEqual(struct.unpack("<HHH", b[:6]), (0, 1, 3))
        w, h, _, _, _, bpp, tam, off = struct.unpack("<BBBBHHII", b[6 + 16:6 + 32])
        self.assertEqual((w, h, bpp), (32, 32, 32))
        self.assertEqual(b[off:off + 8], b"\x89PNG\r\n\x1a\n")
        shutil.rmtree(str(d))

    @unittest.skipUnless(os.environ.get("FONTE_TESTE"), "defina FONTE_TESTE=<arquivo.ttf> (e instale fonttools)")
    def test_texto_vira_curva(self):
        s = L.contornar('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 60"><text x="150" y="45" '
                        'text-anchor="middle" font-size="40" fill="currentColor">Café</text></svg>',
                        {"": os.environ["FONTE_TESTE"]})
        self.assertNotIn("<text", s)
        self.assertRegex(s, r'<path fill="currentColor" d="M[\d.]')


@unittest.skipUnless(motor(), "sem motor de render (rsvg-convert, cairosvg ou Chrome)")
class TestExportar(unittest.TestCase):
    def test_simbolo_gera_tudo(self):
        d = Path(tempfile.mkdtemp())
        (d / "s.svg").write_text(SIMBOLO)
        cod, txt = rodar(d / "s.svg", "--saida", d / "o", "--cor", "#6b3e26", "--destaque", "#c48526",
                         "--tamanhos", "16,32,192")
        self.assertEqual(cod, 0, txt)
        o = d / "o"
        for v in ("cor", "mono", "negativo"):
            self.assertTrue((o / ("s-%s.svg" % v)).is_file())
            for n in (16, 32, 192):
                self.assertEqual(L.tamanho_png(o / "png" / ("s-%s-%d.png" % (v, n))), (n, n))
        for f, n in (("app-1024.png", 1024), ("apple-touch-icon.png", 180), ("maskable-512.png", 512)):
            self.assertEqual(L.tamanho_png(o / "icones" / f), (n, n))
        self.assertEqual((o / "icones" / "favicon.ico").read_bytes()[:4], b"\x00\x00\x01\x00")
        self.assertIn("apple-touch-icon", (o / "icones" / "head.html").read_text())
        self.assertTrue((o / "previa-s.html").is_file())
        self.assertEqual(L.tamanho_png(o / "respiro-s.png"), (1600, 1600))
        shutil.rmtree(str(d))


if __name__ == "__main__":
    unittest.main(verbosity=2)
