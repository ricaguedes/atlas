#!/usr/bin/env python3
"""Testes de eventos_sfx.py (proposta de sfx por eventos visíveis) e do alinhamento por papel e dos avisos novos do mixar.py:
python3 test_eventos_sfx.py. Projeto sintético em JSON; os sons vêm da síntese do _sfx (ffmpeg)."""
import array
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import _sfx as S
import eventos_sfx as E
import mixar as M

FPS = 30


def escreve(d, nome, obj):
    (d / "plano").mkdir(parents=True, exist_ok=True)
    (d / "plano" / nome).write_text(json.dumps(obj))


def projeto(d, camera=True, mapa=True, sfx_manual=()):
    """Plano 1 = EDL de 20 s (trechos de 4 s: emendas em 4, 8, 12 e 16 s); plano 2 = motion de 5 s; transição whip."""
    d = Path(d)
    escreve(d, "shotlist.json", {"fps": FPS, "planos": [
        {"id": "p01", "rota": "material", "midia": "plano/edl.json", "inicio_frame": 0, "duracao_frames": 600, "sfx": list(sfx_manual), "transicao_saida": "whip"},
        {"id": "p02", "rota": "motion", "inicio_frame": 600, "duracao_frames": 150, "sfx": [], "transicao_saida": "corte"}]})
    escreve(d, "edl.json", {"versao": 1, "fps": FPS, "trechos": [{"id": "t%d" % i, "fonte": "v", "inicio_ms": i * 5000, "fim_ms": i * 5000 + 4000} for i in range(5)], "duracao_ms": 20000})
    if camera:
        escreve(d, "camera.json", {"eventos": [
            {"id": "cam01", "ms": 4000, "tipo": "alternancia", "forca": "media"},
            {"id": "cam02", "ms": 12000, "tipo": "alternancia", "forca": "leve"},
            {"id": "cam03", "ms": 2400, "tipo": "punch", "forca": "forte"},
            {"id": "cam04", "ms": 6500, "tipo": "chegada", "forca": "media"},
            {"id": "cam05", "ms": 9300, "tipo": "rampa", "forca": "media"},
            {"id": "cam06", "ms": 15000, "tipo": "trava", "forca": "leve"},
            {"id": "cam07", "ms": 17000, "tipo": "punch", "forca": "forte"}]})
    if mapa:
        escreve(d, "mapa.json", {"versao": 1, "gancho_fim_ms": 4200, "itens": [
            {"id": "mo01", "inicio_ms": 9000, "fim_ms": 11000, "formato": "tela-cheia", "saida": "corte", "gatilhos": [{"palavra": "triplicou", "ms": 9800}]},
            {"id": "mo02", "inicio_ms": 13000, "fim_ms": 15000, "formato": "lateral-dir", "saida": "dir", "gatilhos": []}]})
    return d


def roda(d, *args):
    E.main([str(d)] + list(args))
    return json.loads((Path(d) / "plano" / "sfx-proposta.json").read_text())


def nomes(e):
    return [n for _, n, _ in e["camadas"]]


class Proposta(unittest.TestCase):
    def test_regras_de_eventos(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td)
            ev = roda(d)["eventos"]
            ms = [e["ms"] for e in ev]
            self.assertNotIn(8000, [round(x) for x in ms])                   # emenda sem alternancia (jump cut): sem som
            self.assertFalse(any(abs(x - 15000) < 100 for x in ms))          # trava: nada
            self.assertFalse(any("cam05" in e["causa"] for e in ev))         # rampa sob tela cheia (9,3 s em 9-11 s): não soa
            apice = next(e for e in ev if e.get("apice"))
            self.assertEqual((round(apice["ms"]), nomes(apice)), (2400, ["hit", "sub-drop", "riser"]))      # punch forte no gancho
            self.assertFalse(any(apice["ms"] - 500 <= x < apice["ms"] for x in ms if x != apice["ms"]))   # respiro de 0,5 s
            for e in ev:
                self.assertLessEqual(len(e["camadas"]), S.MAX_CAMADAS)
                if e is not apice:
                    self.assertLess(e["peso"], 4)                            # no corpo nada maior que o ápice
            for a, b in zip(ev, ev[1:]):                                     # densidade: gancho 1,2 s, corpo 2,5 s
                lim = S.LIMITE_GANCHO_S if b["ms"] <= 4200 else S.LIMITE_CORPO_S
                self.assertGreaterEqual((b["ms"] - a["ms"]) / 1000, lim - 1e-6, (a["causa"], b["causa"]))
            self.assertTrue(any("cam01" in e["causa"] for e in ev) and any("mo02" in e["causa"] for e in ev))
            self.assertTrue(any(e["auto"] for e in ev))                      # whip da transição p01->p02: automático, conta
            md = (d / "plano" / "sfx-proposta.md").read_text()
            self.assertIn("| sfx01 |", md)
            self.assertIn("sem mudança de enquadramento", md)

    def test_batidas_do_storyboard_e_arredondamento_do_edl(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td)
            m = json.loads((d / "plano" / "mapa.json").read_text())
            m["itens"][1]["storyboard"] = {"batidas": [{"ms": 14000, "evento": "trava", "forca": "forte"}]}
            escreve(d, "mapa.json", m)
            ev = roda(d)["eventos"]
            self.assertTrue(any("batida trava (mo02)" in e["causa"] for e in ev))
            # emenda em 2,5 frames: Math.round do edl.ts dá 3 (o round() do Python daria 2)
            shot = {"fps": 30, "planos": [{"id": "p", "midia": "plano/edl.json", "inicio_frame": 0}]}
            edl = {"trechos": [{"inicio_ms": 0, "fim_ms": 250 / 3}, {"inicio_ms": 0, "fim_ms": 1}]}  # 2,5 frames
            self.assertEqual(round(E.emendas_edl(shot, edl)[0] * 30 / 1000), 3)

    def test_sem_camera_json_cortes_ficam_mudos(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, camera=False)
            ev = roda(d)["eventos"]
            self.assertFalse(any(e["causa"].startswith("corte") for e in ev))
            self.assertIn("sem plano/camera.json", (d / "plano" / "sfx-proposta.md").read_text())

    def test_aplicar_e_idempotente_e_respeita_o_manual(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, sfx_manual=["click@18.5"])
            roda(d, "--aplicar")
            sl = json.loads((d / "plano" / "shotlist.json").read_text())
            p1 = sl["planos"][0]["sfx"]
            self.assertIn("click@18.5", p1)                                 # manual fica
            self.assertTrue(all("@" in x and x.split("@")[1].replace(".", "").isdigit() for x in p1))   # nome@segundos
            self.assertIn("hit@2.400", p1)
            self.assertIn("riser@2.400", p1)
            roda(d, "--aplicar")
            self.assertEqual(json.loads((d / "plano" / "shotlist.json").read_text())["planos"][0]["sfx"], p1)   # sem duplicar

    def test_ajustar_por_numero(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td)
            ev = roda(d)["eventos"]
            alvo = next(e for e in ev if "cam01" in e["causa"])
            outro = next(e for e in ev if "mo02" in e["causa"])
            r = roda(d, "--ajustar", "%s tira" % alvo["id"], "%s um frame antes" % outro["id"])
            self.assertFalse(any("cam01" in e["causa"] for e in r["eventos"]))
            novo = next(e for e in r["eventos"] if "mo02" in e["causa"])
            self.assertAlmostEqual(novo["ms"], outro["ms"] - 1000 / FPS, places=3)
            r2 = roda(d)                                                    # o ajuste sobrevive à nova rodada
            self.assertFalse(any("cam01" in e["causa"] for e in r2["eventos"]))
            with self.assertRaises(SystemExit):
                roda(d, "--ajustar", "sfx99 tira")

    def test_arquivo_nao_repete_em_20_s(self):
        with tempfile.TemporaryDirectory() as td:
            sfx = Path(td) / "audio" / "sfx"
            S.gerar("pop", sfx / "pop.wav")                                 # arquivo do usuário: 1 só, não varia
            self.assertEqual(E.variacoes("pop", sfx), 1)
            self.assertEqual(E.variacoes("click", sfx), S.VARIACOES)       # sintético: 3 tomadas
            mk = lambda: [{"ms": 1000.0 * i, "causa": "x%d" % i, "fixo": False, "camadas": [("principal", "pop", 0)]} for i in (1, 5, 9, 30)]  # noqa: E731
            self.assertEqual([nomes(e)[0] for e in E.repetidos(mk(), sfx, FPS, [])], ["pop", "click", "click", "pop"])   # troca pelo mesmo papel
            S.gerar("click", sfx / "click.wav")
            sobra = []
            self.assertEqual([nomes(e)[0] for e in E.repetidos(mk(), sfx, FPS, sobra)], ["pop", "click", "pop"])           # sem saída: o evento sai
            self.assertEqual(len(sobra), 1)


class Mixagem(unittest.TestCase):
    """Alinhamento pelo papel e avisos novos do mixar.py."""

    def sfx_com_pico(self, arq, lead=0.1, pico=0.4, dur=0.8):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=500:d=%.2f:r=48000" % dur, "-af",
                        "volume='0.9*exp(-pow((t-%.2f)/0.06,2))+0.02':eval=frame,adelay=%d|%d" % (pico, lead * 1000, lead * 1000), str(arq)], check=True)

    def test_pico_do_whoosh_de_arquivo_cai_no_evento(self):
        with tempfile.TemporaryDirectory() as td:
            arq = Path(td) / "whoosh.wav"
            self.sfx_com_pico(arq)                                          # pico em 0,1 + 0,4 = 0,5 s do arquivo
            self.assertAlmostEqual(S.pico(arq), 0.5, delta=0.03)
            ev = M.eventos_sfx({"fps": FPS, "planos": [{"id": "a", "falas": [], "inicio_frame": 60, "duracao_frames": 90, "sfx": ["whoosh@1"], "transicao_saida": "corte"}]},
                               Path(td), Path(td) / "c", 10, [])
            self.assertAlmostEqual(ev[0]["ancora"], 3.0, places=3)
            self.assertAlmostEqual(ev[0]["t"] + S.pico(arq), 3.0, delta=0.001)   # o pico (não o ataque) cai no evento
            self.assertLess(abs(ev[0]["t"] - 2.5), 0.05)

    def test_avisos_repetido_instante_e_densidade(self):
        arq = {n: Path(n + ".wav") for n in ("a", "b")}
        mk = lambda nome, t, k="a": {"nome": nome, "arquivo": arq[k], "ancora": t, "t": t}  # noqa: E731
        av = []
        M.avisar_sfx([mk("pop", 1.0), mk("pop", 8.0), mk("hit", 20.0)], FPS, 40.0, 4.0, av)
        self.assertEqual(len([x for x in av if "repetido" in x]), 1)
        self.assertFalse(any("soa genérico" in x for x in av))
        av = []
        M.avisar_sfx([mk("hit", 5.0, "a"), mk("riser", 5.0, "b"), mk("pop", 5.02, "b"), mk("click", 5.05, "a")], FPS, 30.0, 4.0, av)
        self.assertTrue(any("no mesmo instante" in x for x in av))
        av = []
        M.avisar_sfx([mk("pop", t, "a" if i % 2 else "b") for i, t in enumerate([0.5, 1.2, 1.9, 2.6, 3.3])], FPS, 20.0, 4.0, av)   # 5 momentos em 4 s de gancho
        self.assertTrue(any(x.startswith("gancho") and "soa genérico" in x for x in av))
        av = []
        M.avisar_sfx([mk("pop", 5 + 3.0 * i, "a" if i % 2 else "b") for i in range(5)], FPS, 20.0, 4.0, av)       # corpo: 1 a cada 3 s: ok
        self.assertFalse(any("soa genérico" in x for x in av))

    def test_sfx_mais_alto_que_a_voz(self):
        with tempfile.TemporaryDirectory() as td:
            voz, sfx = Path(td) / "voz.wav", Path(td) / "sfx.wav"
            for arq, nivel in ((voz, 0.5), (sfx, 4.0)):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=300:d=4:r=48000", "-af", "volume=%.2f" % nivel, str(arq)], check=True)
            av = []
            M.avisar_mais_alto_que_voz([{"nome": "hit", "ancora": 2.0}], voz, sfx, av)
            self.assertTrue(av and "acima da voz" in av[0])
            av = []
            M.avisar_mais_alto_que_voz([{"nome": "hit", "ancora": 2.0}], sfx, voz, av)
            self.assertEqual(av, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
