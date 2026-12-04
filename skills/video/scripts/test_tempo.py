#!/usr/bin/env python3
"""Testes do tempo.py (linha do tempo única) e paridade: todo script que conta frames do EDL dá o mesmo frame."""
import json, sys, tempfile, unittest
from pathlib import Path

S = Path(__file__).resolve().parents[2]
for sub in ("video/scripts", "video-editar/scripts", "video-audio/scripts", "video-motion/scripts"):
    sys.path.insert(0, str(S / sub))
import tempo  # noqa: E402
import palavras_json  # noqa: E402
import cronometrar  # noqa: E402
import eventos_sfx  # noqa: E402
import mapa  # noqa: E402
import camera  # noqa: E402

# 2 fontes; o trecho t01 acaba em 2,5 frames (100 ms a 25 fps, meio frame exato): Math.round vai a 3, round() do Python iria a 2
EDL = {"versao": 1, "fps": 25, "fontes": {"a": {"arquivo": "a.mp4"}, "b": {"arquivo": "b.mp4"}}, "trechos": [
    {"id": "t01", "fonte": "a", "inicio_ms": 1000, "fim_ms": 1100, "fade_ms": 30},
    {"id": "t02", "fonte": "a", "inicio_ms": 4000, "fim_ms": 6050, "fade_ms": 30},
    {"id": "t03", "fonte": "b", "inicio_ms": 500, "fim_ms": 2516.6, "fade_ms": 30}]}
EDL["duracao_ms"] = sum(t["fim_ms"] - t["inicio_ms"] for t in EDL["trechos"])
SHOT = {"fps": 25, "planos": [
    {"id": "p01", "rota": "motion", "inicio_frame": 0, "duracao_frames": 45, "transicao_saida": "whip"},
    {"id": "p02", "rota": "material", "midia": "plano/edl.json", "inicio_frame": 45, "duracao_frames": None, "transicao_saida": "fade"},
    {"id": "p03", "rota": "motion", "inicio_frame": None, "duracao_frames": None, "duracao_s_estimada": 1.8, "transicao_saida": "zoom"}]}


class Tempo(unittest.TestCase):
    def test_fps_do_edl_diferente_do_shotlist_recusa(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "plano").mkdir()
            (Path(d) / "plano/shotlist.json").write_text(json.dumps({"fps": 30, "planos": [{"id": "p01", "rota": "material", "midia": "plano/edl.json"}]}))
            (Path(d) / "plano/edl.json").write_text(json.dumps({"fps": 60, "fontes": {}, "trechos": [{"id": "t01", "fonte": "a", "inicio_ms": 0, "fim_ms": 1000}]}))
            with self.assertRaises(SystemExit):
                tempo.timeline(d)

    def test_math_round(self):
        self.assertEqual([tempo.arred(x) for x in (2.5, 3.5, -0.5, 1.49)], [3, 4, 0, 1])

    def test_trechos_sem_deriva(self):
        tf = tempo.trechos_em_frames(EDL)
        self.assertEqual(tf[0]["fim"], 3)                                   # 2,5 -> 3
        self.assertEqual([t["inicio"] for t in tf[1:]], [tf[0]["fim"], tf[1]["fim"]])
        self.assertEqual(tf[0]["fonte_inicio"], 25)

    def test_planos_e_transicoes(self):
        p = tempo.temporizar(SHOT, EDL)
        ef = tempo.edl_frames(EDL)
        self.assertEqual([x["inicio"] for x in p], [0, 45, 45 + ef])
        self.assertEqual([(x["saida"], x["T"], x["entradaT"]) for x in p], [("whip", 10, 0), ("fade", 12, 10), ("corte", 0, 12)])
        self.assertEqual(tempo.duracao_total(p), 45 + ef + 45)

    def test_paridade_dos_consumidores(self):
        tf = tempo.trechos_em_frames(EDL)
        self.assertEqual(cronometrar.frames_edl(EDL, 25), tf[-1]["fim"])
        self.assertEqual([round(pos * 25 / 1000) for _, pos, _ in palavras_json.timeline(EDL)], [t["inicio"] for t in tf])
        self.assertEqual([(a, b) for _, a, b, _ in camera._trechos(EDL)], [(t["inicio"], t["fim"]) for t in tf])
        self.assertEqual(mapa.frames_edl(EDL), ([(t["id"], t["inicio"]) for t in tf], tf[-1]["fim"]))
        shot = json.loads(json.dumps(SHOT))
        esperado = [f * 1000.0 / 25 for f in tempo.emendas(shot, EDL)]
        self.assertEqual(eventos_sfx.emendas_edl(shot, EDL), esperado)

    def test_cli_grava_timeline(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "plano").mkdir()
            (Path(d) / "plano/shotlist.json").write_text(json.dumps(SHOT))
            (Path(d) / "plano/edl.json").write_text(json.dumps(EDL))
            (Path(d) / "plano/mapa.json").write_text(json.dumps({"itens": [{"id": "mo01", "inicio_ms": 1500, "fim_ms": 3000, "gatilhos": [{"ms": 2000}]}]}))
            sys.argv = ["tempo.py", d]
            tempo.main()
            tl = json.loads((Path(d) / "plano/timeline.json").read_text())
            self.assertEqual((tl["mapa"][0]["inicio"], tl["mapa"][0]["gatilhos"]), (38, [50]))
            self.assertEqual(len(tl["emendas"]), 2)


if __name__ == "__main__":
    unittest.main()
