#!/usr/bin/env python3
"""Testes da fotos-produto: python3 scripts/test_fotos.py  (imagens sintéticas; não usa modelo nem rede de verdade).
O recorte com modelo (BiRefNet/Apple Vision) é validado à mão em _testes/fotos-produto (precisa do ambiente do video-vfx)."""
import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import warnings
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

warnings.simplefilter("ignore", ResourceWarning)
S = Path(__file__).resolve().parent
sys.path.insert(0, str(S))
import _comum as C  # noqa: E402

C.garantir_pillow()
from PIL import Image, ImageDraw  # noqa: E402


def rodar(script, *args, env=None, cwd=None):
    e = {**os.environ, **(env or {})}
    return subprocess.run([sys.executable, str(S / script), *map(str, args)], capture_output=True, text=True, env=e, cwd=cwd)


def recorte_sintetico(destino: Path, w=900, h=600):
    """Elipse com furo transparente (objeto vazado, como uma alça), em RGBA."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([100, 80, w - 100, h - 80], fill=(70, 130, 180, 255))
    d.ellipse([w // 2 - 60, h // 2 - 40, w // 2 + 60, h // 2 + 40], fill=(0, 0, 0, 0))
    destino.parent.mkdir(parents=True, exist_ok=True)
    im.save(destino)


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.p = Path(self.t.name)

    def tearDown(self):
        self.t.cleanup()


class TestPadronizar(Base):
    def test_marketplace_fundo_branco_e_ocupacao(self):
        recorte_sintetico(self.p / "fotos/recortes/caneca.png")
        r = rodar("padronizar.py", "--destino", "mercado-livre", "--projeto", self.p)
        self.assertEqual(r.returncode, 0, r.stderr)
        im = Image.open(self.p / "fotos/final/mercado-livre/caneca.jpg")
        self.assertEqual(im.size, (1200, 1200))
        self.assertEqual(im.getpixel((0, 0)), (255, 255, 255))
        rel = json.loads((self.p / "fotos/final/relatorio.json").read_text())["mercado-livre/caneca"]
        self.assertAlmostEqual(rel["ocupacao_pct"], 84.0, delta=0.5)  # margem 8% de cada lado
        self.assertEqual(rel["avisos"], [])

    def test_idempotente_e_forcar(self):
        recorte_sintetico(self.p / "fotos/recortes/a.png")
        rodar("padronizar.py", "--destino", "shopee", "--projeto", self.p)
        r = rodar("padronizar.py", "--destino", "shopee", "--projeto", self.p)
        self.assertIn("já existe", r.stdout)
        r = rodar("padronizar.py", "--destino", "shopee", "--forcar", "--projeto", self.p)
        self.assertIn("1 gerada", r.stdout)

    def test_fundo_ignorado_em_marketplace_e_valido_em_rede(self):
        recorte_sintetico(self.p / "fotos/recortes/a.png")
        r = rodar("padronizar.py", "--destino", "amazon,instagram-feed", "--fundo", "#f1e6d6", "--sombra", "suave", "--projeto", self.p)
        self.assertIn("--fundo ignorado", r.stdout)
        self.assertEqual(Image.open(self.p / "fotos/final/amazon/a.jpg").getpixel((3, 3)), (255, 255, 255))
        self.assertEqual(Image.open(self.p / "fotos/final/amazon/a.jpg").size, (2000, 2000))
        ig = Image.open(self.p / "fotos/final/instagram-feed/a.jpg")
        self.assertEqual(ig.size, (1080, 1350))
        px = ig.getpixel((3, 3))
        self.assertTrue(all(abs(c - e) <= 3 for c, e in zip(px, (0xf1, 0xe6, 0xd6))), px)

    def test_peso_maximo_webp(self):
        recorte_sintetico(self.p / "fotos/recortes/a.png")
        rodar("padronizar.py", "--destino", "loja-site", "--projeto", self.p)
        f = self.p / "fotos/final/loja-site/a.webp"
        self.assertTrue(f.exists())
        self.assertLessEqual(f.stat().st_size, 400 * 1024)

    def test_recusa_imagem_sem_transparencia_e_placeholder(self):
        Image.new("RGB", (400, 400), (10, 20, 30)).save(self.p / "x.png")
        (self.p / "fotos/recortes").mkdir(parents=True)
        Image.new("RGB", (400, 400), (10, 20, 30)).save(self.p / "fotos/recortes/x.png")
        r = rodar("padronizar.py", "--destino", "shopee", "--projeto", self.p)
        self.assertIn("SEM TRANSPARÊNCIA", r.stderr)
        recorte_sintetico(self.p / "fotos/recortes/ok.png")
        (self.p / "fotos/ia").mkdir(parents=True)
        Image.new("RGB", (90, 160)).save(self.p / "fotos/ia/cena.png")
        (self.p / "fotos/ia/cena.png.json").write_text('{"simulado": true}')
        r = rodar("padronizar.py", "--destino", "instagram-feed", "--fundo", self.p / "fotos/ia/cena.png", "--projeto", self.p)
        self.assertEqual(r.returncode, 3)

    def test_cena_pronta_so_em_destino_livre(self):
        (self.p / "fotos/ia").mkdir(parents=True)
        Image.new("RGB", (800, 1000), (200, 180, 160)).save(self.p / "fotos/ia/c_v01.png")
        r = rodar("padronizar.py", self.p / "fotos/ia/c_v01.png", "--destino", "mercado-livre,instagram-feed", "--projeto", self.p)
        self.assertIn("não vai para mercado-livre", r.stdout)
        self.assertEqual(Image.open(self.p / "fotos/final/instagram-feed/c_v01.jpg").size, (1080, 1350))

    def test_sombra_contato_e_recorte_vazio(self):
        recorte_sintetico(self.p / "fotos/recortes/a.png")
        Image.new("RGBA", (50, 50), (0, 0, 0, 0)).save(self.p / "fotos/recortes/vazio.png")
        r = rodar("padronizar.py", "--destino", "catalogo", "--sombra", "contato", "--projeto", self.p)
        self.assertTrue((self.p / "fotos/final/catalogo/a.jpg").exists())
        self.assertIn("recorte vazio", r.stderr)


class TestOrganizar(Base):
    def test_copia_somente_leitura_duplicata_e_original_intacto(self):
        orig = self.p / "Fotos Cliente"
        orig.mkdir()
        Image.new("RGB", (300, 300), (1, 2, 3)).save(orig / "Caneca Azul.JPG")
        Image.new("RGB", (300, 300), (1, 2, 3)).save(orig / "copia.jpg")  # mesmo conteúdo
        antes = (orig / "Caneca Azul.JPG").read_bytes()
        r = rodar("organizar.py", orig, "--projeto", self.p)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.p / "fotos/originais/caneca-azul.jpg").exists())
        self.assertIn("pequena", r.stdout)
        self.assertEqual((orig / "Caneca Azul.JPG").read_bytes(), antes)
        self.assertFalse(os.access(self.p / "fotos/originais/caneca-azul.jpg", os.W_OK))
        r2 = rodar("organizar.py", orig, "--projeto", self.p)
        self.assertIn("0 nova(s)", r2.stdout)


class TestRecortar(Base):
    def test_imagem_com_alpha_e_reaproveitada_sem_modelo(self):
        recorte_sintetico(self.p / "fotos/originais/a.png")
        r = rodar("recortar.py", "--projeto", self.p)
        self.assertEqual(r.returncode, 0, r.stderr)
        meta = json.loads((self.p / "fotos/recortes/a.png.json").read_text())
        self.assertEqual(meta["ferramenta"], "recortar:alpha-original")
        self.assertIn("já existe", rodar("recortar.py", "--projeto", self.p).stdout)

    def test_licenca_nc_bloqueada(self):
        sys.path.insert(0, str(C.VFX))
        import _vfx
        with self.assertRaises(SystemExit) as e:
            _vfx.checar_licenca("rmbg-2.0")
        self.assertEqual(e.exception.code, 4)


class TestContatoCatalogo(Base):
    def test_folha_e_html(self):
        recorte_sintetico(self.p / "fotos/recortes/a.png")
        rodar("padronizar.py", "--destino", "catalogo", "--projeto", self.p)
        r = rodar("contato.py", self.p / "fotos/recortes", self.p / "fotos/final/catalogo", "--saida", self.p / "c.jpg")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(Image.open(self.p / "c.jpg").width, 600)
        (self.p / "d.csv").write_text('codigo,nome,preco,descricao\na,<b>Caneca</b>,"R$ 1,00",x\n', encoding="utf-8")
        r = rodar("catalogo.py", "--so-html", "--dados", self.p / "d.csv", "--projeto", self.p)
        self.assertEqual(r.returncode, 0, r.stderr)
        h = (self.p / "fotos/final/catalogo.html").read_text()
        self.assertIn("&lt;b&gt;Caneca", h)  # texto escapado
        self.assertIn("catalogo/a.jpg", h)


class FalsoGemini(BaseHTTPRequestHandler):
    chamadas = 0

    def do_POST(self):
        FalsoGemini.chamadas += 1
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        b = io.BytesIO()
        Image.new("RGB", (64, 80), (180, 160, 140)).save(b, "PNG")
        corpo = json.dumps({"steps": [{"content": [{"type": "image", "data": base64.b64encode(b.getvalue()).decode()}]}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *a):
        pass


class TestIA(Base):
    def setUp(self):
        super().setUp()
        recorte_sintetico(self.p / "fotos/recortes/caneca.png")
        self.srv = HTTPServer(("127.0.0.1", 0), FalsoGemini)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.env = {"GEMINI_API_BASE": f"http://127.0.0.1:{self.srv.server_port}/v1beta", "GEMINI_API_KEY": "chave-falsa"}
        FalsoGemini.chamadas = 0

    def tearDown(self):
        self.srv.shutdown()
        super().tearDown()

    def ia(self, *a, **kw):
        return rodar("ia.py", *a, "--projeto", self.p, **kw)

    def test_simular_grava_estimativa_e_nao_usa_rede(self):
        r = self.ia("produto", self.p / "fotos/recortes", "--cena", "mármore branco", "--simular", env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        c = json.loads((self.p / "plano/custo.json").read_text())
        self.assertFalse(c["itens"][0]["real"])
        self.assertEqual(c["itens"][0]["etapa"], "fotos-produto")
        self.assertGreater(c["total_estimado"], 0)
        self.assertEqual(FalsoGemini.chamadas, 0)
        meta = json.loads(next((self.p / "fotos/ia").glob("*.json")).read_text())
        self.assertTrue(meta["simulado"])
        self.assertIn("produto_redesenhado", meta["alerta"])
        self.assertFalse((self.p / "licencas.md").exists())

    def test_real_exige_estimativa(self):
        r = self.ia("produto", self.p / "fotos/recortes", "--cena", "mármore", env=self.env)
        self.assertEqual(r.returncode, 3)
        self.assertEqual(FalsoGemini.chamadas, 0)

    def test_real_depois_da_estimativa_troca_placeholder_e_registra_custo(self):
        args = ("produto", self.p / "fotos/recortes", "--cena", "mármore")
        self.ia(*args, "--simular", env=self.env)
        r = self.ia(*args, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(FalsoGemini.chamadas, 1)
        arq = next((self.p / "fotos/ia").glob("*_v01.png"))
        self.assertEqual(Image.open(arq).size, (64, 80))
        self.assertFalse(json.loads(Path(str(arq) + ".json").read_text())["simulado"])
        self.assertEqual(len(list((self.p / "fotos/ia").glob("*.png"))), 1)  # trocou, não criou v02
        c = json.loads((self.p / "plano/custo.json").read_text())
        self.assertGreater(c["total_real"], 0)
        self.assertIn("PRODUTO REDESENHADO", (self.p / "licencas.md").read_text())
        self.assertIn("já existe", self.ia(*args, env=self.env).stdout)
        self.assertEqual(FalsoGemini.chamadas, 1)

    def test_para_acima_de_1_5x_o_estimado(self):
        self.ia("cena", "mesa clara", "--simular", env=self.env)
        r = self.ia("cena", "mesa clara", "--variacoes", "3", env=self.env)
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertEqual(FalsoGemini.chamadas, 1)

    def test_orcamento_zero_recusa(self):
        (self.p / "plano").mkdir()
        (self.p / "plano/brief.json").write_text('{"orcamento_usd": 0}')
        self.ia("cena", "mesa clara", "--simular", env=self.env)
        r = self.ia("cena", "mesa clara", env=self.env)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(FalsoGemini.chamadas, 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
