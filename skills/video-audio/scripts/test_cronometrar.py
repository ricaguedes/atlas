#!/usr/bin/env python3
"""Testes de cronometrar.py: python3 test_cronometrar.py"""
import json
import tempfile
import unittest
from pathlib import Path

import cronometrar as C

PAL = {"fps": 30, "falas": [
    {"id": "f01", "inicio_ms": 1000, "fim_ms": 3000, "palavras": []},
    {"id": "f02", "inicio_ms": 5000, "fim_ms": 7000, "palavras": []}]}


def plano(i, falas, est=1.0):
    return {"id": i, "falas": falas, "duracao_s_estimada": est, "inicio_frame": None, "duracao_frames": None}


def roda(planos, fim=None):
    s = {"fps": 30, "planos": planos}
    av = C.cronometrar(s, PAL, 6, 0.8, fim)
    return s["planos"], av


class Regra(unittest.TestCase):
    def test_comeca_6_frames_antes_e_encadeia(self):
        p, _ = roda([plano("a", ["f01"]), plano("b", ["f02"])], fim=8000)
        self.assertEqual(p[0]["inicio_frame"], 0)                       # 1º plano = frame 0
        self.assertEqual(p[1]["inicio_frame"], 150 - 6)                 # f02 em 5000 ms = frame 150
        self.assertEqual(p[0]["duracao_frames"], p[1]["inicio_frame"])  # termina onde o próximo começa
        self.assertEqual(p[1]["inicio_frame"] + p[1]["duracao_frames"], 240)

    def test_plano_sem_fala_ocupa_a_lacuna(self):
        p, _ = roda([plano("a", ["f01"]), plano("t", [], 1.0), plano("b", ["f02"])], fim=8000)
        self.assertEqual(p[1]["inicio_frame"], 90)                      # fim da última palavra de f01 (3000 ms)
        self.assertEqual(p[1]["inicio_frame"] + p[1]["duracao_frames"], p[2]["inicio_frame"])

    def test_abertura_e_final_sem_fala(self):
        p, _ = roda([plano("o", [], 1.0), plano("a", ["f01"]), plano("b", ["f02"]), plano("fim", [], 2.0)], fim=7800)
        self.assertEqual(p[0]["inicio_frame"], 0)
        self.assertEqual(p[1]["inicio_frame"], 24)                      # f01 em 1000 ms = frame 30, menos 6
        self.assertEqual(p[3]["inicio_frame"], 210)                     # depois da última palavra (7000 ms)
        self.assertEqual(p[3]["duracao_frames"], 60)                    # estimativa de 2 s

    def test_lacuna_curta_avisa(self):
        pal = {"fps": 30, "falas": [{"id": "f01", "inicio_ms": 1000, "fim_ms": 3000}, {"id": "f02", "inicio_ms": 3100, "fim_ms": 5000}]}
        s = {"fps": 30, "planos": [plano("a", ["f01"]), plano("t", [], 1.0), plano("b", ["f02"])]}
        av = C.cronometrar(s, pal, 6, 0.8, 5500)
        self.assertTrue(any("pausa" in x for x in av))
        self.assertTrue(all(q["duracao_frames"] >= 1 for q in s["planos"]))


def sem_fala(ests, batidas=None, tol=6):
    s = {"fps": 30, "planos": [plano("p%d" % i, [], e) for i, e in enumerate(ests)]}
    info = []
    C.cronometrar(s, None, 6, 0.8, None, batidas, tol, info)
    return s["planos"], info


class SemNarracao(unittest.TestCase):
    def test_estimativa_arredondada_e_encadeada(self):
        p, _ = sem_fala([2.0, 1.55, 3.0])
        self.assertEqual([x["inicio_frame"] for x in p], [0, 60, 106])           # 1,55 s = 46,5 -> 46 (arredonda para par)
        self.assertEqual([x["duracao_frames"] for x in p], [60, 46, 90])

    def test_encaixa_na_batida_mais_proxima(self):
        # batidas a cada 500 ms (15 f): planos de 2,2 s ficam em 0, 66, 132 -> 60 (perto de 66) e 135 (perto de 132)
        bat = [i * 500 for i in range(20)]
        p, info = sem_fala([2.2, 2.2, 2.2], bat)
        self.assertEqual([x["inicio_frame"] for x in p], [0, 60, 135])
        self.assertEqual(len(info), 2)
        self.assertEqual(sum(x["duracao_frames"] for x in p), 198)                # o fim não muda

    def test_fora_da_tolerancia_nao_mexe(self):
        p, _ = sem_fala([2.0, 2.0], [0, 1500])                                   # batida a 45 f; plano em 60: 15 f de distância
        self.assertEqual(p[1]["inicio_frame"], 60)

    def test_fala_manda_sobre_a_batida(self):
        s = {"fps": 30, "planos": [plano("a", ["f01"]), plano("t", [], 1.0), plano("b", ["f02"])]}
        C.cronometrar(s, PAL, 6, 0.8, 8000, [i * 500 for i in range(20)], 6, [])
        self.assertEqual(s["planos"][2]["inicio_frame"], 144)                    # f02 em 5000 ms - 6 f, intocado
        self.assertGreaterEqual(s["planos"][1]["inicio_frame"], 90)               # não corta a última palavra de f01 (90 f)

    def test_falta_palavras_com_fala_e_erro(self):
        s = {"fps": 30, "planos": [plano("a", ["f01"])]}
        with self.assertRaises(SystemExit):
            C.cronometrar(s, None, 6, 0.8, None)


EDL = {"fps": 30, "trechos": [{"id": "t01", "inicio_ms": 0, "fim_ms": 9000}, {"id": "t02", "inicio_ms": 20000, "fim_ms": 35000}], "duracao_ms": 24000}
PAL_EDITADA = {"fps": 30, "falas": [{"id": "t01", "inicio_ms": 300, "fim_ms": 8800}, {"id": "t02", "inicio_ms": 9100, "fim_ms": 23900}]}


def plano_edl(i="p01", est=8.0):
    return dict(plano(i, [], est), midia="plano/edl.json")


class EdlTravado(unittest.TestCase):
    """Caminho editar: a duração do plano com midia plano/edl.json é a do EDL, não a estimativa."""

    def roda(self, planos, pal=PAL_EDITADA, batidas=None):
        s = {"fps": 30, "planos": planos}
        av = C.cronometrar(s, pal, 6, 0.8, None, batidas, 6, [], EDL)
        return s["planos"], av

    def test_24s_de_fala_nao_viram_8s(self):
        p, av = self.roda([plano_edl(), plano("cta", [], 3.0)])
        self.assertEqual((p[0]["inicio_frame"], p[0]["duracao_frames"]), (0, 720))
        self.assertEqual((p[1]["inicio_frame"], p[1]["duracao_frames"]), (720, 90))     # o CTA mantém a estimativa
        self.assertEqual(av, [])

    def test_edl_no_fim_nao_estica_pela_cauda_da_voz(self):
        p, _ = self.roda([plano("abre", [], 2.0), plano_edl()])
        self.assertEqual((p[1]["inicio_frame"], p[1]["duracao_frames"]), (60, 720))

    def test_edl_fora_do_inicio_avisa_voz_deslocada(self):
        _, av = self.roda([plano("abre", [], 2.0), plano_edl()])
        self.assertTrue(any("começam no 0" in x for x in av))

    def test_batida_nao_mexe_no_edl_nem_no_seguinte(self):
        bat = [i * 500 + 100 for i in range(80)]                # grade deslocada: tudo que for encaixado se moveria
        p, _ = self.roda([plano_edl(), plano("a", [], 2.0), plano("b", [], 2.0)], batidas=bat)
        self.assertEqual(p[0]["duracao_frames"], 720)
        self.assertEqual(p[1]["inicio_frame"], 720)

    def test_duracao_com_arredondamento_do_edl_ts(self):
        edl = {"trechos": [{"inicio_ms": 0, "fim_ms": 1015}, {"inicio_ms": 0, "fim_ms": 1015}, {"inicio_ms": 0, "fim_ms": 10}]}
        self.assertEqual(C.frames_edl(edl, 30), 62)             # 30 + 31 (acum. 2030 ms = 60,9) + 1 (mínimo de 1 frame)
        self.assertEqual(C.frames_edl({"trechos": [{"inicio_ms": 0, "fim_ms": 50}]}, 30), 2)   # 1,5 -> 2 (Math.round)

    def test_cli_le_o_edl_do_projeto(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "plano").mkdir()
            (d / "audio").mkdir()
            (d / "plano" / "edl.json").write_text(json.dumps(EDL))
            (d / "audio" / "palavras.json").write_text(json.dumps(PAL_EDITADA))
            (d / "plano" / "shotlist.json").write_text(json.dumps({"fps": 30, "planos": [plano_edl(), plano("cta", [], 3.0)]}))
            self.assertEqual(C.main(["--projeto", td]), 0)
            p = json.loads((d / "plano" / "shotlist.json").read_text())["planos"]
            self.assertEqual([x["duracao_frames"] for x in p], [720, 90])
            (d / "plano" / "edl.json").unlink()
            with self.assertRaises(SystemExit):
                C.main(["--projeto", td])


if __name__ == "__main__":
    unittest.main(verbosity=2)
