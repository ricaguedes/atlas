#!/usr/bin/env python3
"""Testes da skill artes: python3 test_artes.py (os de Chrome pulam se ele não existir)."""
import contextlib
import io
import json
import shutil
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

import arte as A
import prova as PV

TOKENS = A.SKILLS / "design" / "assets" / "tokens.modelo.json"


def png(caminho: Path, w: int, h: int, cor_de):
    """PNG RGB com cor_de(x, y) -> (r, g, b)."""
    cru = b"".join(b"\x00" + bytes(c for x in range(w) for c in cor_de(x, y)) for y in range(h))
    def bloco(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    caminho.write_bytes(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                        + bloco(b"IDAT", zlib.compress(cru)) + bloco(b"IEND", b""))


class TestSemChrome(unittest.TestCase):
    def test_tabela_de_formatos(self):
        t = PV.formatos()
        self.assertEqual((t["cartao-9x5"]["W"], t["cartao-9x5"]["sangria"], t["cartao-9x5"]["faces"]), (90, 3, 2))
        self.assertEqual(t["anuncio-9x16"]["seg"], {"topo": 220, "base": 420, "esq": 60, "dir": 140})  # contrato de vídeo
        self.assertIsNone(t["google-responsivo"]["modelo"])
        self.assertEqual(t["google-300x250"]["peso_kb"], 150)
        self.assertAlmostEqual(PV.minimo_px(t["cartao-9x5"]), 7 * 96 / 72)

    def test_peca_sem_modelo_e_recusada(self):
        with self.assertRaises(A.ErroArte):
            A.Peca({"peca": "google-responsivo"}, Path("."))

    def test_niveis_e_salto(self):
        self.assertEqual(PV.niveis([100, 98, 40, 40.5, 25]), [100, 40.5, 25])
        rel = {"pagina_px": [100, 100], "areas": [[[10, 10, 80, 80]]], "medicao": {"textos": [
            {"nome": "a", "fs": 30, "x": 12, "y": 12, "l": 20, "a": 10}, {"nome": "b", "fs": 24, "x": 12, "y": 30, "l": 20, "a": 10},
            {"nome": "c", "fs": 12, "x": 12, "y": 50, "l": 20, "a": 10}, {"nome": "d", "fs": 8, "x": 12, "y": 60, "l": 20, "a": 10},
            {"nome": "fora", "fs": 8, "x": 2, "y": 70, "l": 20, "a": 10}]}}
        f = " | ".join(PV.checar_textos(rel))
        self.assertIn("4 níveis", f)
        self.assertIn("salto do nível 1 para o 2 é 1.25x", f)
        self.assertIn("fora", f)

    def test_folder_paineis_e_vincos(self):
        p = A.Peca({"peca": "folder-a4-3dobras"}, Path("."))
        ext = p.faces("foto")[0]
        self.assertEqual(ext[1], [97, 197])  # vincos: aba de 97 mm dobra para dentro
        self.assertEqual([round(a[2]) for a in ext[2]], [87, 90, 90])  # área segura de cada painel (5 mm de cada lado)
        self.assertGreaterEqual(p.n[0] / p.n[1], 1.5)
        self.assertGreaterEqual(p.n[1] / p.n[2], 1.5)

    def test_painel_vazio_avisa(self):
        rel = {"pagina_px": [300, 200], "areas": [[(0, 0, 100, 200), (100, 0, 100, 200)]],
               "medicao": {"textos": [{"x": 10, "y": 10, "l": 80, "a": 20}, {"x": 110, "y": 10, "l": 80, "a": 170}],
                           "imagens": []}}
        av = PV.checar_vazios(rel)
        self.assertEqual(len(av), 1)
        self.assertIn("painel 1", av[0])
        rel["areas"] = [[(0, 0, 100, 200)]]  # peça de 1 quadro: respiro é decisão de layout, não aviso
        self.assertEqual(PV.checar_vazios(rel), [])

    def test_borda_da_sangria(self):
        with tempfile.TemporaryDirectory() as d:
            ok, ruim = Path(d) / "ok.png", Path(d) / "ruim.png"
            png(ok, 96, 56, lambda x, y: (40, 70, 110))  # 1 px = 1 mm: fundo até a borda
            png(ruim, 96, 56, lambda x, y: (40, 70, 110) if 3 <= x < 93 and 3 <= y < 53 else (255, 255, 255))
            self.assertEqual(PV.checar_borda(ok, 3, (96, 56)), [])
            self.assertEqual(len(PV.checar_borda(ruim, 3, (96, 56))), 4)
            creme = Path(d) / "creme.png"  # fundo creme claro que para no corte também reprova
            png(creme, 96, 56, lambda x, y: (253, 249, 238) if 3 <= x < 93 and 3 <= y < 53 else (255, 255, 255))
            self.assertEqual(len(PV.checar_borda(creme, 3, (96, 56))), 4)
            marcas = Path(d) / "marcas.png"  # 10 mm de marcas em volta: papel lá é normal
            png(marcas, 116, 76, lambda x, y: (40, 70, 110) if 10 <= x < 106 and 10 <= y < 66 else (255, 255, 255))
            self.assertEqual(PV.checar_borda(marcas, 3, (116, 76), 10), [])


class TestComChrome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            A.R.achar_chrome()
        except A.R.ErroRender:
            raise unittest.SkipTest("sem Chrome/Edge/Chromium")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        shutil.copyfile(TOKENS, cls.d / "tokens.json")
        png(cls.d / "foto.png", 1600, 1600, lambda x, y: (180 + x % 50, 140, 90))  # 1600 px: > 300 dpi no cartão
        png(cls.d / "pequena.png", 200, 200, lambda x, y: (180, 140, 90))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def rodar(self, nome, cfg, *extra):
        (self.d / (nome + ".json")).write_text(json.dumps(cfg), encoding="utf-8")
        saida = self.d / nome
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = A.main([str(self.d / (nome + ".json")), "--saida", str(saida), "--projeto", str(self.d),
                         "--tokens", str(self.d / "tokens.json")] + list(extra))
        return rc, out.getvalue(), saida

    def test_cartao_aprovado_com_sangria_e_caixas(self):
        rc, out, s = self.rodar("cartao", {"peca": "cartao-9x5", "marca": {"nome": "Marca"},
                                           "imagem": {"arquivo": "foto.png", "propria": True},
                                           "texto": {"chamada": "Marca Teste", "apoio": "Desde 1998"},
                                           "verso": {"nome": "Fulana", "detalhes": ["(11) 90000-0000"]}}, "--marcas")
        self.assertEqual(rc, 0, out)
        pdf = s / "final" / "cartao-9x5_foto.pdf"
        self.assertEqual(A.R.paginas_pdf(pdf), 2)
        l, h = A.R.tamanho_pdf_mm(pdf)
        self.assertAlmostEqual(l, 90 + 6 + 20, delta=0.3)  # final + sangria + marcas
        w, h = A.R.tamanho_png(s / "final" / "cartao-9x5_foto_face1.png")
        self.assertLessEqual(max(abs(w - 1134), abs(h - 661)), 1)  # 96x56 mm a 300 dpi (±1 px de arredondamento)
        self.assertTrue((s / "entrega.md").is_file())
        pc = PV.peca("cartao-9x5")  # a prova de arquivo de fora aceita o que o próprio arte.py gera
        self.assertEqual(PV.provar_arquivo(pdf, pc)[0], [])  # com marcas: medido pela TrimBox
        self.assertEqual(PV.provar_arquivo(s / "final" / "cartao-9x5_foto_face1.png", pc)[0], [])

    def test_rascunhos(self):
        rc, out, s = self.rodar("rasc", {"peca": "anuncio-1x1", "texto": {"chamada": "Oferta da semana", "cta": "Compre"}},
                                "--rascunhos")
        self.assertEqual(rc, 0, out)
        self.assertGreater(A.R.tamanho_png(s / "rascunhos.png")[0], 1500)

    def test_caso_ruim_reprova(self):
        rc, out, _ = self.rodar("ruim", {"peca": "flyer-a6", "imagem": {"arquivo": "pequena.png"},
                                         "texto": {"chamada": "Título " * 18, "detalhes": ["linha de texto"] * 14}})
        self.assertEqual(rc, 1)
        for erro in ("sem linha em licencas.md", "dpi efetivos", "estoura", "REPROVADO"):
            self.assertIn(erro, out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
