#!/usr/bin/env python3
"""Testes do motor HyperFrames sem render: geração do HTML pela linha do tempo única, camadas esperadas, prova de montagem
(erro de JS = recusa) e bloqueio de 3D/vfx. Precisa do Chrome (a prova de montagem abre a página)."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import os  # noqa: E402
os.environ["ESTUDIO_DIR"] = tempfile.mkdtemp()  # nunca o estúdio real do usuário
import _hf  # noqa: E402
import montar_hf  # noqa: E402

sys.path.insert(0, str(AQUI.parents[1] / "video" / "scripts"))
import criar_projeto  # noqa: E402
GSAP = criar_projeto.gsap_cache()  # baixa 1x para ~/.cache/estudio/gsap (precisa de rede só na 1ª vez)


def projeto(d, planos, mapa=None, palavras=None):
    d = Path(d)
    for s in ("plano", "audio", "hf/assets"):
        (d / s).mkdir(parents=True, exist_ok=True)
    (d / "plano/shotlist.json").write_text(json.dumps({"fps": 30, "largura": 1080, "altura": 1920, "planos": planos}))
    if mapa:
        (d / "plano/mapa.json").write_text(json.dumps(mapa))
    if palavras:
        (d / "audio/palavras.json").write_text(json.dumps(palavras))
    shutil.copy2(GSAP, d / "hf/assets/gsap.min.js")
    return d


PLANOS = [{"id": "p01", "rota": "motion", "inicio_frame": 0, "duracao_frames": 60, "texto_tela": "Três *jeitos*", "transicao_saida": "whip"},
          {"id": "p02", "rota": "motion", "inicio_frame": 60, "duracao_frames": 90, "texto_tela": "Peça já"}]
PAL = {"fonte": "audio/x.wav", "fps": 30, "falas": [{"id": "f01", "inicio_ms": 100, "fim_ms": 2000, "palavras": [
    {"texto": "três", "inicio_ms": 100, "fim_ms": 400}, {"texto": "jeitos", "inicio_ms": 450, "fim_ms": 900}]}]}


class MotorHF(unittest.TestCase):
    def test_gera_camadas_e_tempos(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL, mapa={"itens": [{"id": "mo01", "inicio_ms": 200, "fim_ms": 1800, "formato": "enfase",
                                                                   "gatilhos": [{"palavra": "jeitos", "ms": 450}], "saida": "corte"}]})
            index, esp, tl = _hf.gerar(p)
            h = index.read_text()
            self.assertEqual(esp, ["planos", "mo01", "legenda"])
            self.assertEqual(tl["duracao_frames"], 150)
            self.assertIn('data-duration="5.000000"', h)
            self.assertIn('id="pl-p02" style="z-index:2;visibility:hidden"', h)        # estado inicial no HTML
            self.assertIn('tl.fromTo("#pl-p01",{x:0},{x:-1080', h)                       # whip de T=10
            self.assertIn("<b>jeitos</b>", h)
            self.assertEqual(montar_hf.prova_de_montagem(index, esp), [])

    def test_erro_de_js_recusa(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL, mapa={"itens": [{"id": "mo01", "inicio_ms": 200, "fim_ms": 1800, "formato": "enfase",
                                                                   "componente": "Quebrado", "gatilhos": [], "saida": "corte"}]})
            (p / "hf/mapa").mkdir()
            (p / "hf/mapa/Quebrado.js").write_text("window.Quebrado = function(tl, it){ naoExiste(); };")
            index, esp, _ = _hf.gerar(p)
            problemas = montar_hf.prova_de_montagem(index, esp)
            self.assertTrue(problemas and any("naoExiste" in x or "mo01" in x for x in problemas), problemas)

    def test_sem_legenda_nao_espera_a_camada(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL)
            _, esp, _ = _hf.gerar(p, com_legenda=False)
            self.assertNotIn("legenda", esp)

    def test_material_com_recorte_e_midia_faltando(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, [{"id": "p01", "rota": "material", "midia": "brutos/b.mp4#4.0-6.5", "inicio_frame": 0, "duracao_frames": 60}])
            with self.assertRaises(SystemExit):                                        # arquivo não existe: recusa
                _hf.gerar(p)
            (p / "brutos").mkdir()
            (p / "brutos/b.mp4").write_bytes(b"x")
            h = _hf.gerar(p)[0].read_text()
            self.assertIn('src="brutos/b.mp4"', h)
            self.assertIn('data-media-start="4.000"', h)

    def test_componente_que_nao_carregou_recusa(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL, mapa={"itens": [{"id": "mo01", "inicio_ms": 200, "fim_ms": 1800, "formato": "enfase",
                                                                   "componente": "NaoExiste", "gatilhos": [], "saida": "corte"}]})
            index, esp, _ = _hf.gerar(p)
            self.assertTrue(any("NaoExiste" in x for x in montar_hf.prova_de_montagem(index, esp)))

    def test_fundo_plano_proprio_e_perfil(self):
        with tempfile.TemporaryDirectory() as d:
            planos = [dict(PLANOS[0], fundo="xadrez"), dict(PLANOS[1], fundo={"tipo": "pontos", "respirar": True})]
            p = projeto(d, planos)
            (p / "plano/brief.json").write_text(json.dumps({"perfil": "divertido"}))
            (p / "hf/planos").mkdir()
            (p / "hf/planos/p02.js").write_text("window.plano_p02 = function(tl, el, p){ const x = document.createElement('div'); el.appendChild(x); Receitas.sticker(tl, x, p.ini, 2); Receitas.cursor(tl, el, [{x:0,y:0,t:p.ini},{x:100,y:100,t:p.ini+1,clique:true}]); };")
            index, esp, _ = _hf.gerar(p)
            h = index.read_text()
            self.assertIn('Receitas.fundo(tl, document.getElementById("pl-p01"), {"tipo": "xadrez"', h)
            self.assertIn('"respirar": true', h)
            self.assertIn("Receitas.popIn(tl", h)                                     # perfil divertido
            self.assertIn("plano-p02", esp)
            self.assertEqual(montar_hf.prova_de_montagem(index, esp), [])

    def test_3d_e_vfx_vao_para_o_remotion(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS + [{"id": "p03", "rota": "codigo", "duracao_frames": 30}])
            r = subprocess.run([sys.executable, str(AQUI / "montar_hf.py"), str(p)], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("Remotion", r.stderr)


if __name__ == "__main__":
    unittest.main()
