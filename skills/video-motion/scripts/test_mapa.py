#!/usr/bin/env python3
"""Testes do mapa.py: python3 test_mapa.py (só biblioteca padrão). Monta projetos temporários com shotlist + edl + palavras."""
import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapa as M  # noqa: E402

PAL = "olá hoje vou mostrar três jeitos de escolher a peça certa para a sua vitrine. depois a clássica e a vip plus. fim aqui".split()
# palavras a cada 400 ms; vídeo: p01 motion 0–3000 ms; p02 material (edl) 3000–10000 ms com emenda t01→t02 em 6000 ms
SHOT = {"fps": 30, "largura": 1080, "altura": 1920, "planos": [
    {"id": "p01", "rota": "motion", "inicio_frame": None, "duracao_frames": 90, "transicao_saida": "corte"},
    {"id": "p02", "rota": "material", "midia": "plano/edl.json", "inicio_frame": None, "duracao_frames": None}]}
EDL = {"versao": 1, "fps": 30, "largura": 1080, "altura": 1920, "fontes": {"v": {"arquivo": "v.mp4", "proxy": None, "duracao_ms": 20000}},
       "trechos": [{"id": "t01", "fonte": "v", "inicio_ms": 0, "fim_ms": 3000, "fade_ms": 30},
                   {"id": "t02", "fonte": "v", "inicio_ms": 5000, "fim_ms": 9000, "fade_ms": 30}], "duracao_ms": 7000}
SB = {"camadas": "fundo, meio, frente", "camera": "recua revelando", "batidas": [{"ms": 900, "evento": "chega", "forca": "media"}],
      "heroi": "vitrine", "vida": "deriva", "saida": "desce"}
BASE = {"versao": 1, "edl_duracao_ms": 7000, "gancho_fim_ms": 2500, "fechamento_ms": 8000, "itens": [
    {"id": "mo01", "inicio_ms": 500, "fim_ms": 3000, "formato": "enfase", "conceito": "a frase da promessa acende palavra a palavra",
     "componente": None, "gatilhos": [{"palavra": "mostrar", "ms": 1300}], "saida": "corte", "camera": "", "status": "aprovado", "storyboard": SB},
    {"id": "mo02", "inicio_ms": 3000, "fim_ms": 5400, "formato": "lateral-dir", "conceito": "lista dos três jeitos cresce no card",
     "componente": None, "gatilhos": [{"palavra": "peça certa", "ms": 3700}], "saida": "dir", "camera": "rosto no terço esquerdo", "status": "aprovado"},
    {"id": "mo03", "inicio_ms": 6000, "fim_ms": 10000, "formato": "tela-cheia", "conceito": "categorias chegam e a última vira herói",
     "componente": None, "gatilhos": [{"palavra": "clássica", "ms": 6900}], "saida": "corte", "camera": "", "status": "aprovado"}],
    "camera": [{"id": "cam01", "tipo": "punch", "ms": 4500, "fim_ms": 5000, "palavra": "certa"}]}


def gravar(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))


class Mapa(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.est = tempfile.mkdtemp()
        os.environ["ESTUDIO_DIR"] = self.est
        gravar(os.path.join(self.d, "plano", "shotlist.json"), SHOT)
        gravar(os.path.join(self.d, "plano", "edl.json"), EDL)
        ws = [{"texto": w, "inicio_ms": 100 + 400 * i, "fim_ms": 340 + 400 * i} for i, w in enumerate(PAL)]
        gravar(os.path.join(self.d, "audio", "palavras.json"), {"fonte": "audio/x.wav", "fps": 30, "falas": [{"id": "f01", "inicio_ms": 100, "fim_ms": 10000, "palavras": ws}]})
        self.m = copy.deepcopy(BASE)

    def tearDown(self):
        shutil.rmtree(self.d)
        shutil.rmtree(self.est)

    def rodar(self, **kw):
        gravar(os.path.join(self.d, "plano", "mapa.json"), self.m)
        return M.validar(self.d, **kw)

    def tem(self, lista, trecho):
        self.assertTrue(any(trecho in x for x in lista), "esperava '%s' em %s" % (trecho, lista))

    def test_corte_mudou_depois_do_mapa(self):
        m = dict(BASE, edl_duracao_ms=8000)
        gravar(os.path.join(self.d, "plano", "mapa.json"), m)
        E, _ = M.validar(self.d)
        self.assertTrue(any("mudou depois do mapa" in e for e in E), E)
        gravar(os.path.join(self.d, "plano", "mapa.json"), {k: v for k, v in BASE.items() if k != "edl_duracao_ms"})
        E, _ = M.validar(self.d)
        self.assertTrue(any("edl_duracao_ms ausente" in e for e in E), E)

    def test_valido(self):
        e, a = self.rodar()
        self.assertEqual(e, [])
        self.assertEqual(a, [])

    def test_linha_do_tempo_e_falas(self):
        fps, dur, cortes, _ = M.linha_do_tempo(self.d)
        self.assertEqual((fps, round(dur)), (30, 10000))
        self.assertEqual([(round(c), r) for c, r in cortes], [(3000, "p01→p02 (corte)"), (6000, "emenda t01→t02")])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            M.main(["falas", self.d])
        txt = out.getvalue()
        self.assertIn("── corte 00:03.000  p01→p02 (corte)", txt)
        self.assertIn("vitrine.", txt)  # frase termina no ponto
        self.assertLess(txt.index("vitrine."), txt.index("── corte 00:06.000"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            M.main(["falas", self.d, "--palavras", "1.2-1.4"])
        self.assertEqual(out.getvalue().split(), ["1300", "mostrar"])

    def test_ids_tempos_gatilhos(self):
        self.m["itens"][1]["id"] = "mo01"
        self.m["itens"][2]["fim_ms"] = 12000
        self.m["itens"][0]["gatilhos"].append({"palavra": "fim", "ms": 3500})
        e, _ = self.rodar()
        self.tem(e, "único")
        self.tem(e, "tempos fora do vídeo")
        self.tem(e, "fora do item")

    def test_gatilho_que_nao_bate_com_a_fala(self):
        self.m["itens"][0]["gatilhos"] = [{"palavra": "vitrine", "ms": 900}]
        _, a = self.rodar()
        self.tem(a, "não bate com a fala")

    def test_camera_sob_tela_cheia(self):
        self.m["camera"].append({"id": "cam02", "tipo": "punch", "ms": 7000, "fim_ms": 7400, "palavra": "a"})
        e, _ = self.rodar()
        self.tem(e, "cam02: câmera sob a tela-cheia mo03")

    def test_borda_perto_do_corte(self):
        self.m["itens"][2]["inicio_ms"] = 6100  # tela-cheia 100 ms depois do corte = erro
        self.m["itens"][1]["inicio_ms"] = 2900  # sobreposição 100 ms antes do corte = aviso
        self.m["itens"][0]["fim_ms"] = 2900
        e, a = self.rodar()
        self.tem(e, "mo03: começa 100 ms depois do corte 00:06.000")
        self.tem(a, "mo02: começa 100 ms antes do corte 00:03.000")

    def test_duracao_e_leitura(self):
        self.m["itens"][1]["fim_ms"] = 3800  # 0,8 s
        self.m["itens"][2]["fim_ms"] = 7500  # 1,5 s, sai 0 ms depois da palavra
        e, a = self.rodar()
        self.tem(e, "mo02: 800 ms")
        self.tem(a, "mo03: 1500 ms")
        self.tem(a, "segure ~1–1,5 s")

    def test_tela_vazia_esperando_o_gatilho(self):
        self.m["itens"][2].update(inicio_ms=7000, gatilhos=[{"palavra": "fim", "ms": 8500}])
        _, a = self.rodar()
        self.tem(a, "mo03: 1º gatilho 1500 ms depois do início")

    def test_protagonistas(self):
        self.m["itens"][1]["fim_ms"] = 6500
        _, a = self.rodar()
        self.tem(a, "mo02 e mo03 ao mesmo tempo")
        self.m["itens"][1]["formato"] = "tela-cheia"
        self.m["camera"] = []
        e, _ = self.rodar()
        self.tem(e, "mo02 e mo03 ao mesmo tempo")

    def test_repeticao(self):
        for it in self.m["itens"]:
            it.update(componente="Card", saida="dir")
        _, a = self.rodar()
        self.tem(a, "seguidos com o mesmo componente 'Card'")
        self.tem(a, "mesma fórmula")

    def test_storyboard_no_gancho(self):
        del self.m["itens"][0]["storyboard"]["heroi"]
        self.m["itens"][0]["storyboard"]["batidas"] = [{"ms": 9000, "evento": "x"}]
        e, _ = self.rodar()
        self.tem(e, "falta heroi")
        self.tem(e, "batida do storyboard")

    def test_componente_registrado(self):
        self.m["itens"][2].update(status="feito", componente="Mo03")
        e, _ = self.rodar()
        self.tem(e, "'Mo03' não está em MAPA")
        gravar(os.path.join(self.d, "remotion", "src", "motion", "mapa.tsx"),
               "export const MAPA: Record<string, X> = {Enfase, Card, TelaCheia, // genéricos\n  Mo03};\n")
        e, _ = self.rodar()
        self.assertEqual(e, [])
        e, _ = self.rodar(final=True)
        self.tem(e, "mo01: status 'aprovado'")

    def test_antes(self):
        antes = os.path.join(self.d, "antes.json")
        gravar(antes, BASE)
        self.m["itens"][0]["status"] = "proposto"
        self.m["itens"].append(dict(self.m["itens"][1], id="mo02", inicio_ms=8000, fim_ms=10000))
        self.m["itens"][1]["id"] = "mo03"
        self.m["itens"][2]["id"] = "mo01x"
        e, a = self.rodar(antes=antes)
        self.tem(e, "mo01: estava aprovado e voltou para proposto")

    def test_id_reaproveitado(self):
        antes = os.path.join(self.d, "antes.json")
        gravar(antes, BASE)
        self.m["itens"][1]["id"] = "mo09"
        del self.m["itens"][2]
        gravar(antes, dict(BASE, itens=BASE["itens"] + [dict(BASE["itens"][2], id="mo09", inicio_ms=9000)]))
        self.m["itens"].append(dict(BASE["itens"][2], id="mo05"))
        _, a = self.rodar(antes=antes)
        self.tem(a, "mo05: id novo que já foi usado; continue a numeração (mo10)")

    def test_historico_do_cliente(self):
        gravar(os.path.join(self.est, "ativo.txt"), "loja")
        gravar(os.path.join(self.est, "clientes", "loja", "historico.md"),
               "# Histórico — loja\n- 2026-11-02 video reels editar | mapa: categorias chegam uma a uma e a última vira herói; outro\n")
        _, a = self.rodar()
        self.tem(a, "mo03: conceito parecido com o de um vídeo de 2026-11-02")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            M.main(["conceitos", self.d])
        self.assertTrue(out.getvalue().startswith("mapa: a frase da promessa"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
