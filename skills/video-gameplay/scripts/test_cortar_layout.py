#!/usr/bin/env python3
"""Testes de cortar.py (momentos -> edl, gancho, eventos, punches no mapa) e layout.py (recortes, câmera do rosto, prévia)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import cortar as C  # noqa: E402
import layout as L  # noqa: E402

MOM = {"versao": 1, "video": "brutos/video/partida.mp4", "duracao_s": 12.0, "momentos": [
    {"id": "m01", "inicio_s": 6.0, "fim_s": 10.0, "nota": 9, "pico_s": 8.0,
     "eventos": [{"t": 7.0, "tipo": "eliminacao", "forca": 1}, {"t": 7.5, "tipo": "eliminacao", "forca": 1}, {"t": 9.0, "tipo": "vitoria", "forca": 1}]},
    {"id": "m02", "inicio_s": 1.0, "fim_s": 4.0, "nota": 4, "pico_s": 2.0, "eventos": [{"t": 2.0, "tipo": "pico_audio", "forca": 12}]}]}


def projeto(d):
    d = Path(d)
    (d / "plano/gameplay").mkdir(parents=True)
    (d / "brutos/video").mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=12", "-pix_fmt", "yuv420p",
                    str(d / "brutos/video/partida.mp4")], check=True)
    (d / "plano/gameplay/momentos.json").write_text(json.dumps(MOM))
    return d


class Cortar(unittest.TestCase):
    def test_ordem_gancho_e_eventos_no_tempo_final(self):
        edl, ev = C.montar(MOM, ["m02", "m01"], "vertical", 30, "m01", ".")
        self.assertEqual([(t["inicio_ms"], t["fim_ms"]) for t in edl["trechos"]], [(6500, 9000), (1000, 4000), (6000, 10000)])
        self.assertEqual(edl["duracao_ms"], 2500 + 3000 + 4000)
        self.assertEqual((edl["largura"], edl["altura"]), (1080, 1920))
        # 7,0 s da gravação: no gancho (500 ms) e no momento inteiro (5500 + 1000)
        self.assertEqual([e["ms"] for e in ev if e["tipo"] == "eliminacao"], [500, 1000, 6500, 7000])

    def test_punches_espacados_e_mapa_preserva_o_resto(self):
        _, ev = C.montar(MOM, ["m01"], "vertical", 30, None, ".")
        p = C.punches(ev)
        self.assertEqual([(x["ms"], x["evento"]) for x in p], [(1000, "eliminacao"), (3000, "vitoria")])   # 7,5 s cai a < 1,5 s
        mapa = {"versao": 1, "itens": [{"id": "mo01"}], "camera": [{"id": "cam01", "tipo": "trava", "ms": 100},
                                                                   {"id": "cam02", "tipo": "punch", "ms": 50, "origem": "gameplay"}]}
        m = C.no_mapa(mapa, p, 4000)
        self.assertEqual([c["id"] for c in m["camera"]], ["cam01", "cam02", "cam03"])
        self.assertEqual(m["itens"], [{"id": "mo01"}])
        self.assertEqual(m["edl_duracao_ms"], 4000)

    def test_momento_inexistente_recusa(self):
        with self.assertRaises(SystemExit):
            C.janelas(MOM["momentos"], ["m09"], None)

    def test_cli_mantem_layout_e_faz_bak(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d)
            (p / "plano/edl.json").write_text(json.dumps({"largura": 1080, "altura": 1920, "layout": {"tipo": "desfocado"}}))
            subprocess.run([sys.executable, str(AQUI / "cortar.py"), str(p), "--usar", "m01,m02", "--mapa"], check=True, capture_output=True)
            edl = json.loads((p / "plano/edl.json").read_text())
            self.assertEqual(edl["layout"], {"tipo": "desfocado"})
            subprocess.run([sys.executable, str(AQUI / "cortar.py"), str(p), "--usar", "m01", "--formato", "horizontal"], check=True, capture_output=True)
            self.assertNotIn("layout", json.loads((p / "plano/edl.json").read_text()), "layout de outro formato não passa")
            self.assertEqual(edl["fps"], 30)
            self.assertTrue((p / "plano/edl.json.bak").is_file())
            self.assertEqual(len(json.loads((p / "plano/mapa.json").read_text())["camera"]), 3)          # 2 do m01 + reação de 12 dB do m02


class Layout(unittest.TestCase):
    def test_recorte_do_jogo_na_proporcao_do_painel(self):
        x, y, w, h = L.recorte_jogo(1920, 1080, 1080 / 1152)
        self.assertAlmostEqual(w / h, 1080 / 1152)
        self.assertEqual(h, 1080)
        self.assertAlmostEqual(x + w / 2, 960)
        x, _, w, _ = L.recorte_jogo(1920, 1080, 1080 / 1152, foco=0.95)     # mira na borda: encosta, não sai
        self.assertAlmostEqual(x + w, 1920)

    def test_camera_do_rosto_cabe_na_gravacao(self):
        x, y, w, h = L.recorte_cam((150, 900, 120), 1920, 1080, 1080 / 768)
        self.assertGreaterEqual(x, 0)
        self.assertLessEqual(y + h, 1080)
        self.assertAlmostEqual(w / h, 1080 / 768)
        self.assertAlmostEqual(h, 288)

    def test_rosto_do_jogo_grande_nao_conta(self):
        pequenos = [(100, 800, 120, 140)] * 6
        grandes = [(700, 200, 800, 800)] * 20
        self.assertEqual(L.rosto_parado(pequenos + grandes, 1920), (160, 870, 140))
        espalhados = [(100 + 300 * i, 200 + 80 * i, 100, 120) for i in range(8)]       # personagem do jogo andando
        self.assertIsNone(L.rosto_parado(espalhados, 1920))
        self.assertIsNone(L.rosto_parado(grandes, 1920))

    def test_mapa_do_usuario_nao_e_tocado_se_o_corte_mudou(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d)
            mapa = {"versao": 1, "edl_duracao_ms": 1234, "itens": [{"id": "mo01"}], "camera": []}
            (p / "plano/mapa.json").write_text(json.dumps(mapa))
            r = subprocess.run([sys.executable, str(AQUI / "cortar.py"), str(p), "--usar", "m01", "--mapa"], check=True, capture_output=True, text=True)
            self.assertIn("refaça o mapa", r.stdout)
            self.assertEqual(json.loads((p / "plano/mapa.json").read_text()), mapa)

    def test_cam_dada_recorta_por_dentro(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d)
            subprocess.run([sys.executable, str(AQUI / "cortar.py"), str(p), "--usar", "m01"], check=True, capture_output=True)
            subprocess.run([sys.executable, str(AQUI / "layout.py"), str(p), "--cam", "0,0,160,120", "--proporcao", "0.3"], check=True, capture_output=True)
            x, y, w, h = json.loads((p / "plano/edl.json").read_text())["layout"]["cam"]
            self.assertLessEqual(w * 640, 160.01)
            self.assertLessEqual(h * 360, 120.01)

    def test_cli_com_cam_dada_grava_layout_e_previa(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d)
            subprocess.run([sys.executable, str(AQUI / "cortar.py"), str(p), "--usar", "m01"], check=True, capture_output=True)
            subprocess.run([sys.executable, str(AQUI / "layout.py"), str(p), "--cam", "0,200,160,120"], check=True, capture_output=True)
            lay = json.loads((p / "plano/edl.json").read_text())["layout"]
            self.assertEqual(lay["tipo"], "dividido")
            cx, cy, cw, ch = lay["cam"]
            self.assertAlmostEqual((cw * 640) / (ch * 360), 1080 / 768, places=2)
            self.assertAlmostEqual(lay["jogo"][3], 1.0)
            self.assertTrue((p / "plano/gameplay/layout.jpg").stat().st_size > 1000)
            subprocess.run([sys.executable, str(AQUI / "layout.py"), str(p), "--tipo", "desfocado"], check=True, capture_output=True)
            self.assertEqual(json.loads((p / "plano/edl.json").read_text())["layout"], {"tipo": "desfocado"})


if __name__ == "__main__":
    unittest.main()
