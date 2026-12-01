#!/usr/bin/env python3
"""Testes offline do acervo: normalizador de licença, parsers com respostas de exemplo, licencas.md idempotente,
modo --simular e um download completo contra uma fonte falsa (file://). Rode: python3 test_acervo.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _baixar as B  # noqa: E402
import _fontes as F  # noqa: E402
import _fontes_abertas as A  # noqa: E402
import _fontes_assets as S  # noqa: E402
import _fontes_chave as K  # noqa: E402
import _fontes_design as D  # noqa: E402
import _licenca as L  # noqa: E402
import _util as U  # noqa: E402
import _folha  # noqa: E402


class Licenca(unittest.TestCase):
    CASOS = [  # texto da fonte -> (família, comercial?, crédito)
        ("cc0", "CC0", True, "nao"), ("Creative Commons 0", "CC0", True, "nao"),
        ("http://creativecommons.org/publicdomain/zero/1.0/", "CC0", True, "nao"),
        ("by", "BY", True, "obrigatoria"), ("CC BY 4.0", "BY", True, "obrigatoria"),
        ("http://creativecommons.org/licenses/by/3.0/", "BY", True, "obrigatoria"), ("Attribution (3.0)", "BY", True, "obrigatoria"),
        ("by-sa", "BY-SA", True, "obrigatoria"), ("CC BY-SA 4.0", "BY-SA", True, "obrigatoria"),
        ("by-nc", "BY-NC", False, "obrigatoria"), ("CC BY-NC-SA 4.0", "BY-NC-SA", False, "obrigatoria"),
        ("https://creativecommons.org/licenses/by-nc/4.0/", "BY-NC", False, "obrigatoria"), ("Attribution NonCommercial", "BY-NC", False, "obrigatoria"),
        ("by-nd", "BY-ND", False, "obrigatoria"), ("CC BY-NC-ND 2.0", "BY-NC-ND", False, "obrigatoria"),
        ("Pexels License", "PEXELS", True, "nao"), ("Pixabay Content License", "PIXABAY", True, "nao"),
        ("Unsplash License", "UNSPLASH", True, "obrigatoria"), ("Lottie Simple License", "LOTTIE", True, "nao"),
        ("Public domain", "PDM", True, "nao"), ("pdm", "PDM", True, "nao"), ("MIT", "MIT", True, "aviso"),
        ("Apache 2.0", "APACHE", True, "aviso"), ("Open Font License", "OFL", True, "aviso"),
        ("Sampling+", "SAMPLING", False, "obrigatoria"), ("Somente editorial (restrições: trademarked)", "EDITORIAL", False, "nao"),
        ("GPL 3.0", "GPL", False, "obrigatoria"), ("All rights reserved", "RESERVADO", False, "nao"), ("???", "DESCONHECIDA", False, "nao"),
    ]

    def test_tabela(self):
        for bruto, fam, ok, atr in self.CASOS:
            with self.subTest(bruto=bruto):
                l = L.normalizar(bruto)
                self.assertEqual((l["familia"], l["comercial"], l["atribuicao"]), (fam, ok, atr))
                self.assertEqual(L.permitido(l)[0], ok)

    def test_versao_no_nome(self):
        self.assertEqual(L.normalizar("by", "4.0")["nome"], "CC BY 4.0")
        self.assertEqual(L.normalizar("http://creativecommons.org/licenses/by-sa/2.5/")["codigo"], "BY-SA-2.5")

    def test_modo_cc0(self):
        self.assertTrue(L.permitido(L.normalizar("cc0"), "cc0")[0])
        self.assertTrue(L.permitido(L.normalizar("pdm"), "cc0")[0])
        for x in ("by", "Pexels License", "by-sa"):
            self.assertFalse(L.permitido(L.normalizar(x), "cc0")[0])

    def test_motivo_do_bloqueio(self):
        self.assertIn("não comercial", L.permitido(L.normalizar("by-nc"))[1])
        self.assertIn("editorial", L.permitido(L.normalizar("editorial use only"))[1].lower())

    def test_rotulo(self):
        self.assertEqual(L.rotulo(L.normalizar("by", "4.0")), "CC BY 4.0*")
        self.assertEqual(L.rotulo(L.normalizar("cc0")), "CC0 1.0")


class Parsers(unittest.TestCase):
    def test_pexels_video_escolhe_hd_vertical(self):
        v = {"id": 7, "width": 2160, "height": 3840, "duration": 11, "url": "https://www.pexels.com/video/7/", "image": "i.jpg",
             "user": {"name": "Ana", "url": "u"}, "video_files": [
                 {"link": "uhd.mp4", "file_type": "video/mp4", "width": 2160, "height": 3840},
                 {"link": "hd.mp4", "file_type": "video/mp4", "width": 1080, "height": 1920},
                 {"link": "sd.mp4", "file_type": "video/mp4", "width": 540, "height": 960}]}
        it = K.parse_pexels_video(v)
        self.assertEqual((it["dl"]["arquivos"][0]["url"], it["licenca"]["familia"], it["duracao"]), ("hd.mp4", "PEXELS", 11.0))
        self.assertEqual(K.parse_pexels_video(v, "max")["dl"]["arquivos"][0]["url"], "uhd.mp4")
        self.assertEqual(K.parse_pexels_video(v, "sd")["dl"]["arquivos"][0]["url"], "sd.mp4")

    def test_pexels_foto_limita_largura(self):
        p = {"id": 1, "width": 4000, "height": 6000, "photographer": "B", "url": "u", "alt": "x", "src": {"original": "https://i/o.jpeg", "medium": "m"}}
        self.assertIn("h=2560", K.parse_pexels_foto(p)["dl"]["arquivos"][0]["url"])

    def test_pixabay(self):
        f = K.parse_pixabay_foto({"id": 3, "tags": "city, night", "user": "U", "pageURL": "p", "largeImageURL": "L", "imageWidth": 10, "imageHeight": 20})
        self.assertEqual((f["fonte"], f["licenca"]["familia"], f["dl"]["arquivos"][0]["url"]), ("pixabay", "PIXABAY", "L"))
        v = K.parse_pixabay_video({"id": 4, "tags": "sea", "user": "U", "pageURL": "p", "duration": 9, "videos": {
            "large": {"url": "l.mp4", "width": 1920, "height": 1080, "thumbnail": "t.jpg"}, "tiny": {"url": "t.mp4", "width": 640, "height": 360}}})
        self.assertEqual((v["dl"]["arquivos"][0]["url"], v["previa"]), ("l.mp4", "t.jpg"))

    def test_unsplash_exige_credito_e_rastreio(self):
        it = K.parse_unsplash({"id": "a", "width": 3000, "height": 2000, "user": {"name": "C", "links": {"html": "h"}},
                               "urls": {"raw": "https://images.unsplash.com/x?ixid=1", "small": "s"},
                               "links": {"html": "p", "download_location": "https://api.unsplash.com/photos/a/download"}})
        self.assertEqual(it["licenca"]["atribuicao"], "obrigatoria")
        self.assertIn("w=2560", it["dl"]["arquivos"][0]["url"])
        self.assertTrue(it["dl"]["rastrear"])

    def test_freesound_prefere_hq(self):
        it = K.parse_freesound({"id": 9, "name": "n", "username": "u", "license": "http://creativecommons.org/publicdomain/zero/1.0/", "duration": 2.5,
                                "url": "page", "previews": {"preview-lq-mp3": "lq", "preview-hq-mp3": "hq"}}, "sfx")
        self.assertEqual((it["dl"]["arquivos"][0]["url"], it["licenca"]["familia"]), ("hq", "CC0"))

    def test_freesound_nc_bloqueado(self):
        it = K.parse_freesound({"id": 1, "license": "http://creativecommons.org/licenses/by-nc/3.0/", "duration": 1, "previews": {}}, "sfx")
        self.assertFalse(F.passa_filtros(it, "sfx", F.Filtros())[0])

    def test_openverse(self):
        it = A.parse_openverse({"id": "x", "title": "T", "creator": "C", "license": "by-sa", "license_version": "2.0", "url": "https://h/a.jpg",
                                "foreign_landing_url": "p", "thumbnail": "t", "width": 10, "height": 20}, "imagem")
        self.assertEqual((it["licenca"]["codigo"], it["dl"]["arquivos"][0]["ext"]), ("BY-SA-2.0", ".jpg"))
        nc = A.parse_openverse({"id": "y", "license": "by-nc", "license_version": "4.0", "url": "u", "duration": 3000, "filetype": "mp3"}, "sfx")
        self.assertFalse(F.passa_filtros(nc, "sfx", F.Filtros())[0])

    def test_wikimedia_restricao_vira_editorial(self):
        p = {"pageid": 1, "title": "File:A.jpg", "imageinfo": [{"url": "u.jpg", "width": 1, "height": 1, "descriptionurl": "d", "extmetadata": {
            "LicenseShortName": {"value": "CC BY-SA 4.0"}, "Restrictions": {"value": "trademarked"}, "Artist": {"value": "<a>Fulano</a>"}}}]}
        it = A.parse_wikimedia(p, "imagem")
        self.assertEqual(it["autor"], "Fulano")
        self.assertFalse(F.passa_filtros(it, "imagem", F.Filtros())[0])

    def test_wikimedia_limpa_html_e_licenca(self):
        p = {"pageid": 2, "title": "File:B.png", "imageinfo": [{"url": "u.png", "width": 1, "height": 1, "extmetadata": {"LicenseShortName": {"value": "CC0"}}}]}
        self.assertTrue(F.passa_filtros(A.parse_wikimedia(p, "imagem"), "imagem", F.Filtros())[0])

    def test_iconify_marca_e_licenca(self):
        it = D.parse_icone("simple-icons:x", {"name": "S", "license": {"spdx": "CC0-1.0"}, "author": {"name": "A"}})
        self.assertTrue(it["extra"]["marca"] and it["licenca"]["familia"] == "CC0")
        self.assertFalse(D.parse_icone("a:b", {"license": {"spdx": "GPL-3.0"}})["licenca"]["comercial"])
        self.assertIn("color=%23E11D48", D.svg_url("lucide:heart", "#E11D48"))

    def test_google_fonts_css(self):
        css = ("@font-face {\n font-family: 'X';\n font-style: normal;\n font-weight: 400;\n src: url(https://f/a.ttf) format('truetype');\n}\n"
               "@font-face {\n font-family: 'X';\n font-style: normal;\n font-weight: 700;\n src: url(https://f/b.ttf) format('truetype');\n}\n")
        faces = D.parse_css(css)
        self.assertEqual([(p, u) for p, _e, u in faces], [("400", "https://f/a.ttf"), ("700", "https://f/b.ttf")])
        dl = D.monta_dl({"family": "My Font"}, faces, "https://raw/OFL.txt")
        self.assertEqual([a["nome"] for a in dl["arquivos"]], ["MyFont-400.ttf", "MyFont-700.ttf", "OFL.txt"])
        var = D.monta_dl({"family": "Var"}, [("400", "normal", "https://f/v.ttf"), ("700", "normal", "https://f/v.ttf")], "")
        self.assertEqual([a["nome"] for a in var["arquivos"]], ["Var-VF.ttf"])
        self.assertIn("wght@400;700", D.css_url({"family": "My Font", "fonts": {"400": {}, "700": {}}}, ["400", "700"], False))

    def test_polyhaven_resolucao(self):
        self.assertEqual(S.escolhe_res(["1k", "2k", "4k"], "8k", "2k"), "4k")
        self.assertEqual(S.escolhe_res(["2k", "4k"], "1k", "2k"), "2k")
        self.assertEqual(S.escolhe_res(["1k", "2k"], "", "2k"), "2k")
        h = {"hdri": {"1k": {"hdr": {"url": "u1.hdr"}, "exr": {"url": "u1.exr"}}}}
        self.assertEqual(S.dl_polyhaven("x", "hdri", h, "1k")["arquivos"][0]["url"], "u1.hdr")

    def test_incompetech_credito_cc_by(self):
        it = A.parse_incompetech({"filename": "A B.mp3", "title": "A B", "length": "00:02:03", "genre": "1", "isrc": "X"}, {"1": "Rock"})
        self.assertEqual((it["duracao"], it["licenca"]["atribuicao"], it["id"]), (123.0, "obrigatoria", "a-b"))


class Projeto(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix="acervo_t_"))

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def test_licencas_md_idempotente(self):
        lic = L.normalizar("by", "4.0")
        l1 = L.linha("acervo/imagem/a.jpg", lic, "https://x", "Ana")
        self.assertEqual(l1, "- acervo/imagem/a.jpg: CC BY 4.0 [atribuição obrigatória] — https://x (Ana)")
        self.assertEqual(L.gravar_linha(self.t, "acervo/imagem/a.jpg", l1), "nova")
        self.assertEqual(L.gravar_linha(self.t, "acervo/imagem/a.jpg", l1), "igual")
        self.assertEqual(L.gravar_linha(self.t, "acervo/imagem/a.jpg", l1.replace("Ana", "Bia")), "atualizada")
        L.gravar_linha(self.t, "audio/sfx/hit.wav", L.linha("audio/sfx/hit.wav", L.normalizar("cc0"), "https://y"))
        self.assertEqual(len((self.t / "licencas.md").read_text().strip().split("\n")), 2)

    def test_destinos_canonicos(self):
        sfx = F.item("f", "1", "sfx", "T")
        for n in B.SFX_CANONICOS:
            self.assertEqual(B.destino(sfx, self.t, n, False), "audio/sfx/" + n)
        self.assertEqual(B.destino(sfx, self.t, "outro", False), "acervo/sfx/outro")
        self.assertEqual(B.destino(F.item("f", "1", "musica", "T"), self.t, "trilha", False), "audio/trilha")
        self.assertEqual(B.destino(F.item("f", "1", "3d", "T"), self.t, "ana", True), "elenco/modelos/ana")
        self.assertEqual(B.destino(F.item("f", "1", "hdri", "T"), self.t, "", False).split("/")[:2], ["acervo", "texturas"])

    def test_zip_slip(self):
        import zipfile
        z = self.t / "m.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("../fora.txt", "x")
        with self.assertRaises(U.ErroAcervo):
            B.extrai_zip(z, self.t / "pasta")
        self.assertFalse((self.t / "fora.txt").exists())

    def test_simular_nao_toca_rede_e_mascara_chave(self):
        U.ESTADO["simular"] = True
        try:
            with self.assertRaises(U.Simulado):
                U.get_json("https://pixabay.com/api/?key=SEGREDO123&q=x", {"Authorization": "SEGREDO123"})
        finally:
            U.ESTADO["simular"] = False
        self.assertNotIn("SEGREDO123", U.mascara_url("https://a/?key=SEGREDO123&q=1"))
        self.assertEqual(U.mascara({"Authorization": "x", "A": "b"}), {"Authorization": "***", "A": "b"})

    def test_creditos_so_quem_exige(self):
        (self.t / "a.jpg").write_bytes(b"x")
        (self.t / "b.jpg").write_bytes(b"x")
        L.gravar_indice(self.t, {"a.jpg": {"titulo": "T", "autor": "Ana", "licenca": "CC BY 4.0 [atribuição obrigatória]", "url": "u", "atribuicao": "obrigatoria"},
                                 "b.jpg": {"titulo": "U", "autor": "Bia", "licenca": "CC0 1.0", "url": "v", "atribuicao": "nao"}})
        c = L.creditos(self.t)
        self.assertEqual(len(c), 1)
        self.assertIn("Ana", c[0])
        (self.t / "a.jpg").unlink()
        self.assertEqual(L.creditos(self.t), [])

    def test_folha_png_valido(self):
        _folha.png_numero(12, self.t / "n.png")
        self.assertEqual((self.t / "n.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")


@unittest.skipUnless(shutil.which("ffmpeg"), "sem ffmpeg")
class DownloadFalso(unittest.TestCase):
    """Fonte falsa servida por file://: baixa, converte sfx para wav, registra, é idempotente e respeita o bloqueio de licença."""

    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix="acervo_d_"))
        self.mp3 = self.t / "src.mp3"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=440:d=0.6", str(self.mp3)], check=True)
        t = self.t

        class Falsa(F.Fonte):
            nome, tipos = "falsa", ("sfx", "imagem", "musica")

            def obter(self, tipo, id_, f):
                lic = "cc0" if id_ == "ok" else "by-nc"
                return F.item("falsa", id_, tipo, "Som de teste", "Autora", lic, "", "https://exemplo/%s" % id_, "", 0, 0, 0.6,
                              {"arquivos": [{"url": t.joinpath("src.mp3").as_uri(), "ext": ".mp3"}]})
        F.carregar()
        F.REGISTRO["falsa"] = Falsa()
        self.p = self.t / "proj"
        self.p.mkdir()

    def tearDown(self):
        F.REGISTRO.pop("falsa", None)
        shutil.rmtree(self.t, ignore_errors=True)

    def test_fluxo(self):
        r = B.baixar("sfx", "falsa:ok", self.p, F.Filtros(), como="whoosh")
        self.assertEqual(r["caminho"], "audio/sfx/whoosh.wav")
        self.assertTrue((self.p / "audio/sfx/whoosh.wav").exists())
        self.assertEqual(B.baixar("sfx", "falsa:ok", self.p, F.Filtros(), como="whoosh")["estado"], "já baixado")
        txt = (self.p / "licencas.md").read_text()
        self.assertEqual(txt.count("audio/sfx/whoosh.wav"), 1)
        self.assertIn("CC0 1.0", txt)
        pico = B.pico_para(self.p / "audio/sfx/whoosh.wav", -3.0)
        self.assertLess(abs(pico), 0.6)  # pico já está em -3 dBFS

    def test_trilha_nova_guarda_a_anterior(self):
        """Troca de trilha pela fonte única (L.arquivar_trilha): a da IA vai para audio/trilhas/ com licença e prompt."""
        (self.p / "audio").mkdir()
        (self.p / "audio/trilha.mp3").write_bytes(b"da-ia")
        (self.p / "audio/trilha.json").write_text('{"prompt": "piano"}')
        (self.p / "licencas.md").write_text("- audio/trilha.mp3: IA generativa — gerado por lyria-3.5\n")
        r = B.baixar("musica", "falsa:ok", self.p, F.Filtros(), como="trilha")
        self.assertEqual(r["caminho"], "audio/trilha.mp3")
        self.assertEqual((self.p / "audio/trilhas/v01.mp3").read_bytes(), b"da-ia")
        self.assertTrue((self.p / "audio/trilhas/v01.json").exists())
        self.assertFalse((self.p / "audio/trilha.json").exists())  # o prompt da IA não fica colado na faixa do banco
        txt = (self.p / "licencas.md").read_text()
        self.assertIn("- audio/trilhas/v01.mp3: IA generativa", txt)
        self.assertIn("- audio/trilha.mp3: CC0", txt)

    def test_nc_bloqueado_nao_baixa(self):
        with self.assertRaises(U.ErroAcervo):
            B.baixar("sfx", "falsa:nc", self.p, F.Filtros(), como="hit")
        self.assertFalse((self.p / "audio").exists())
        self.assertFalse((self.p / "licencas.md").exists())


if __name__ == "__main__":
    unittest.main(verbosity=1)
