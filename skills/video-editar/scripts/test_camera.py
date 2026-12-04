#!/usr/bin/env python3
"""Testes de camera.py com EDL, mapa, palavras e rosto sintéticos (sem MediaPipe): python3 test_camera.py"""
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

import camera as K

FPS, W, H = 30, 1080, 1920


def edl(durs_ms, fontes=None):
    """Trechos de `durs_ms`; `fontes` (lista) troca de fonte no trecho."""
    fontes = fontes or ["a"] * len(durs_ms)
    tr, ini = [], 0
    for i, d in enumerate(durs_ms):
        tr.append({"id": "t%02d" % (i + 1), "fonte": fontes[i], "inicio_ms": ini, "fim_ms": ini + d, "fade_ms": 30})
        ini += d + 500
    return {"versao": 1, "fps": FPS, "largura": W, "altura": H, "trechos": tr, "duracao_ms": sum(durs_ms),
            "fontes": {n: {"arquivo": "brutos/video/%s.mp4" % n, "proxy": None, "duracao_ms": 99999} for n in set(fontes)}}


def rosto(d, fx=0.5, ey=0.30, anda=0.0, sw=W, sh=H):
    """Track no formato do track_rosto.py: rosto de 20% da largura; `anda` = quanto o rosto anda em x ao longo do trecho."""
    pts = []
    for i in range(d):
        cx = (fx + anda * i / max(1, d - 1)) * sw
        w, h = 0.2 * sw, 0.14 * sh
        pts.append({"f": i, "ok": True, "x": cx - w / 2, "y": ey * sh - 0.35 * h, "w": w, "h": h, "rot": 0,
                    "ancoras": {"olho_e": [cx - w * 0.2, ey * sh], "olho_d": [cx + w * 0.2, ey * sh]}})
    return {"fps": FPS, "width": sw, "height": sh, "track": pts}


def rostos_de(e, **kw):
    out = {}
    for t, a, b, _ in K._trechos(e):
        out[t["id"]] = K.rosto_do_track(rosto(b - a, **kw), W, H, FPS, b - a)
    return out


def plano(e, mapa=None, rostos=None, palavras=None):
    cam = K.planejar(e, mapa, palavras, rostos if rostos is not None else rostos_de(e), None)
    erros, av = K.checar_quadros(cam)
    return cam, erros, cam["avisos"] + av


def tela_x(cam, f, fx=0.5):
    s, cx, _ = cam["quadros"][f]
    return 0.5 + s * (fx - cx)


def grava(caminho, obj):
    with open(caminho, "w") as f:
        json.dump(obj, f)


def le(caminho):
    with open(caminho) as f:
        return json.load(f)


def ms2f(ms):
    return int(round(ms * FPS / 1000))


EDL6 = edl([3000, 4000, 3500, 3000, 4500, 3000])  # trechos de 90, 120, 105, 90, 135, 90 frames


class Base(unittest.TestCase):
    def test_alterna_a_cada_corte_e_muda_pelo_menos_5pc(self):
        cam, erros, av = plano(EDL6)
        self.assertEqual(erros, [])
        self.assertEqual([t["plano"] for t in cam["trechos"]], ["aberto", "fechado", "aberto", "fechado", "aberto", "fechado"])
        q = cam["quadros"]
        for t in cam["trechos"][1:]:
            a = t["inicio_frame"]
            self.assertGreaterEqual(abs(q[a][0] / q[a - 1][0] - 1), 0.05)
        self.assertFalse([w for w in av if "jump cut" in w])

    def test_aproximacao_lenta_3_a_6pc_por_trecho(self):
        cam, _, _ = plano(EDL6)
        for t in cam["trechos"]:
            q = cam["quadros"]
            cresc = q[t["fim_frame"] - 1][0] / q[t["inicio_frame"]][0] - 1
            self.assertTrue(0.029 <= cresc <= 0.061, cresc)

    def test_corte_que_nao_muda_vira_aviso(self):
        cam = K.planejar(EDL6, None, None, rostos_de(EDL6), {"aberto": 1.0, "fechado": 1.03})
        _, av = K.checar_quadros(cam, {"fechado": 1.03})
        self.assertTrue([w for w in av if "jump cut" in w])

    def test_cenario_novo_comeca_aberto(self):
        e = edl([3000, 3000, 3000, 3000], ["a", "a", "b", "b"])
        cam, _, _ = plano(e)
        self.assertEqual(cam["trechos"][2]["plano"], "aberto")  # t02 terminou fechado; troca de fonte reabre

    def test_plano_segue_onde_a_camera_terminou(self):
        # zoom no fim do t01 (aberto) deixa a câmera fechada: o t02 abre em vez de fechar de novo
        m = {"itens": [], "camera": [{"id": "cam01", "tipo": "zoom", "ms": 1500, "fim_ms": 2700}]}
        cam, erros, _ = plano(EDL6, m)
        self.assertEqual(erros, [])
        self.assertEqual(cam["trechos"][1]["plano"], "aberto")

    def test_nunca_mostra_borda_e_sem_salto(self):
        m = {"itens": [{"id": "mo01", "inicio_ms": 3500, "fim_ms": 6500, "formato": "lateral-dir"}],
             "camera": [{"id": "cam01", "tipo": "punch", "ms": 8000, "fim_ms": 9000},
                        {"id": "cam02", "tipo": "trava", "ms": 11000, "fim_ms": 13500}]}
        cam, erros, _ = plano(EDL6, m, rostos_de(EDL6, fx=0.9, anda=-0.3))  # rosto perto da borda, andando
        self.assertEqual(erros, [])
        for s, cx, cy in cam["quadros"]:
            self.assertLessEqual(abs(cx - 0.5), K.margem(s) + 1e-4)
            self.assertLessEqual(abs(cy - 0.5), K.margem(s) + 1e-4)

    def test_validador_pega_borda_e_salto(self):
        cam, _, _ = plano(EDL6)
        ruim = copy.deepcopy(cam)
        ruim["quadros"][40] = [1.2, 0.9, 0.5]
        self.assertTrue([e for e in K.checar_quadros(ruim)[0] if "borda" in e])
        ruim = copy.deepcopy(cam)
        for f in range(50, 90):
            ruim["quadros"][f][0] = 1.3  # salto de escala no meio do trecho
        self.assertTrue([e for e in K.checar_quadros(ruim)[0] if "salto" in e])
        ruim = copy.deepcopy(cam)
        ruim["movimentos"] = [{"id": "x", "inicio_frame": 10, "fim_frame": 40}, {"id": "y", "inicio_frame": 30, "fim_frame": 50}]
        self.assertTrue([e for e in K.checar_quadros(ruim)[0] if "sobrep" in e])

    def test_olhos_a_35pc_no_plano_fechado(self):
        cam, _, av = plano(EDL6)
        t = cam["trechos"][1]
        a = t["inicio_frame"]
        s, _, cy = cam["quadros"][a]
        self.assertAlmostEqual(0.5 + s * (0.30 - cy), 0.35, delta=0.02)
        self.assertFalse([w for w in av if "olhos" in w])


class Mapa(unittest.TestCase):
    def test_lateral_leva_o_rosto_ao_terco_e_volta(self):
        m = {"itens": [{"id": "mo01", "inicio_ms": 4500, "fim_ms": 5500, "formato": "lateral-esq"}], "camera": []}
        cam, erros, _ = plano(EDL6, m)
        self.assertEqual(erros, [])
        meio = ms2f(5000)
        self.assertAlmostEqual(tela_x(cam, meio), 2 / 3, delta=0.03)
        self.assertGreater(cam["quadros"][meio][0], 1.35)
        self.assertAlmostEqual(tela_x(cam, ms2f(5500) + 30, 0.5), 0.5, delta=0.05)  # voltou ao centro (volta em ~0,7 s)
        m["itens"][0]["formato"] = "lateral-dir"
        cam, _, _ = plano(EDL6, m)
        self.assertAlmostEqual(tela_x(cam, meio), 1 / 3, delta=0.03)
        # aproximação suave começa antes do item, sem salto
        ini = ms2f(4500)
        self.assertGreater(cam["quadros"][ini - 4][0], cam["quadros"][ini - 12][0])

    def test_lateral_sem_espaco_para_aproximar_ja_comeca_no_terco(self):
        m = {"itens": [{"id": "mo01", "inicio_ms": 3100, "fim_ms": 4500, "formato": "lateral-esq"}], "camera": []}  # t02 começa em 3000
        cam, erros, _ = plano(EDL6, m)
        self.assertEqual(erros, [])
        self.assertAlmostEqual(tela_x(cam, ms2f(3000)), 2 / 3, delta=0.03)  # o corte esconde a chegada ao terço

    def test_nada_sob_tela_cheia(self):
        m = {"itens": [{"id": "mo01", "inicio_ms": 3500, "fim_ms": 6500, "formato": "tela-cheia"}],
             "camera": [{"id": "cam01", "tipo": "punch", "ms": 4500, "fim_ms": 5200}]}
        cam, erros, av = plano(EDL6, m)
        self.assertEqual(erros, [])
        self.assertTrue([w for w in av if "tela-cheia" in w])
        self.assertFalse([x for x in cam["movimentos"] if x["id"] == "cam01"])
        self.assertFalse([x for x in cam["eventos"] if x["id"] == "cam01"])
        self.assertEqual(cam["escondido"], [[ms2f(3500), ms2f(6500)]])

    def test_item_que_entra_no_corte_acelera_para_dentro(self):
        corte = ms2f(3000)  # t01 termina no frame 90
        m = {"itens": [{"id": "mo01", "inicio_ms": 3000, "fim_ms": 5000, "formato": "tela-cheia"}], "camera": []}
        cam, erros, _ = plano(EDL6, m)
        self.assertEqual(erros, [])
        q = cam["quadros"]
        sem, _, _ = plano(EDL6)
        ganho = q[corte - 1][0] / sem["quadros"][corte - 1][0] - 1
        self.assertTrue(0.07 <= ganho <= 0.19, ganho)  # +7% a +18%
        self.assertEqual(q[corte - 8][0], sem["quadros"][corte - 8][0])  # só nos últimos ~0,22 s
        self.assertEqual([e["ms"] for e in cam["eventos"] if e["tipo"] == "rampa"], [3000])  # pico de velocidade no corte (o whoosh cai ali)

    def test_saida_chega_andando_e_freia(self):
        m = {"itens": [{"id": "mo01", "inicio_ms": 1000, "fim_ms": 3000, "formato": "sobreposicao", "saida": "cima"}], "camera": []}
        cam, erros, _ = plano(EDL6, m)
        self.assertEqual(erros, [])
        a = 90
        q = cam["quadros"]
        sem, _, _ = plano(EDL6)
        self.assertGreater(q[a][2], sem["quadros"][a][2] + 0.02)  # chega de baixo: o centro da câmera começa abaixo
        self.assertAlmostEqual(q[a + 20][2], sem["quadros"][a + 20][2], delta=0.01)  # freou (~0,5 s)
        self.assertGreater(q[a][0], sem["quadros"][a][0] * 1.05)
        self.assertIn("chegada", [e["tipo"] for e in cam["eventos"]])
        m["itens"][0]["fim_ms"] = 2000  # termina fora de corte: sem chegada, com aviso
        cam, _, av = plano(EDL6, m)
        self.assertTrue([w for w in av if "fora de corte" in w or "não termina num corte" in w])

    def test_punch_entra_acima_e_assenta(self):
        m = {"itens": [], "camera": [{"id": "cam01", "tipo": "punch", "ms": 5000, "fim_ms": 6000}]}
        cam, erros, _ = plano(EDL6, m)
        self.assertEqual(erros, [])
        f0, sem = ms2f(5000), plano(EDL6)[0]["quadros"]
        pico, assentado = cam["quadros"][f0][0] / sem[f0][0], cam["quadros"][f0 + 12][0] / sem[f0 + 12][0]
        self.assertGreater(pico, assentado * 1.04)  # entra ~6% acima
        self.assertGreater(assentado, 1.05)
        self.assertAlmostEqual(cam["quadros"][f0 + 12][0], cam["quadros"][f0 + 20][0], delta=0.01)  # assentou em ~0,3 s

    def test_trava_segura_o_rosto_parado_com_zoom_minimo(self):
        m = {"itens": [], "camera": [{"id": "cam01", "tipo": "trava", "ms": 3500, "fim_ms": 6500}]}
        e = EDL6
        cam, erros, _ = plano(e, m, rostos_de(e, fx=0.45, anda=0.12))
        self.assertEqual(erros, [])
        xs = [tela_x(cam, f, 0.45 + 0.12 * (f - 90) / 119) for f in range(ms2f(3500) + 12, ms2f(6500) - 2)]
        self.assertLess(max(xs) - min(xs), 0.03)  # o rosto fica parado na tela
        self.assertGreaterEqual(min(cam["quadros"][f][0] for f in range(ms2f(3500) + 12, ms2f(6500) - 2)), 1.2)
        self.assertIn("trava", [x["tipo"] for x in cam["eventos"]])

    def test_zoom_tem_pico_de_velocidade_na_palavra(self):
        m = {"itens": [], "camera": [{"id": "cam01", "tipo": "zoom", "ms": 5000, "fim_ms": 6200}]}
        cam, erros, _ = plano(EDL6, m)
        self.assertEqual(erros, [])
        mv = [x for x in cam["movimentos"] if x["id"] == "cam01"][0]
        vel = {f: cam["quadros"][f + 1][0] - cam["quadros"][f][0] for f in range(mv["inicio_frame"], mv["fim_frame"] - 1)}
        self.assertLess(abs(max(vel, key=vel.get) - ms2f(5000)), 3)
        self.assertTrue(mv["curva"].startswith("rampa"))

    def test_movimentos_sobrepostos_sao_ignorados_com_aviso(self):
        m = {"itens": [], "camera": [{"id": "cam01", "tipo": "punch", "ms": 5000, "fim_ms": 5800},
                                     {"id": "cam02", "tipo": "punch", "ms": 5300, "fim_ms": 6000}]}
        cam, erros, av = plano(EDL6, m)
        self.assertEqual(erros, [])
        self.assertEqual([x["id"] for x in cam["movimentos"]], ["cam01"])
        self.assertTrue([w for w in av if "cam02" in w and "sobrep" in w])

    def test_palavra_alinha_o_punch(self):
        pal = {"falas": [{"id": "t02", "palavras": [{"texto": "Nunca,", "inicio_ms": 5200, "fim_ms": 5600}]}]}
        m = {"itens": [], "camera": [{"id": "cam01", "tipo": "punch", "ms": 5000, "fim_ms": 6000, "palavra": "nunca"}]}
        cam, _, _ = plano(EDL6, m, palavras=pal)
        self.assertEqual([e["ms"] for e in cam["eventos"] if e["id"] == "cam01"], [5200])

    def test_eventos_para_o_som(self):
        m = {"itens": [{"id": "mo01", "inicio_ms": 3000, "fim_ms": 5000, "formato": "tela-cheia", "saida": "esq"}],
             "camera": [{"id": "cam01", "tipo": "punch", "ms": 8000, "fim_ms": 8800}]}
        cam, _, _ = plano(EDL6, m)
        ev = cam["eventos"]
        self.assertEqual(len({e["id"] for e in ev}), len(ev))
        for e in ev:
            self.assertIn(e["tipo"], ["punch", "chegada", "rampa", "alternancia", "trava"])
            self.assertIn(e["forca"], ["leve", "media", "forte"])
        self.assertEqual([e["ms"] for e in ev if e["tipo"] == "alternancia"][:2], [3000, 7000])
        self.assertEqual(ev, sorted(ev, key=lambda e: e["ms"]))


class Rosto(unittest.TestCase):
    def test_sem_rosto_usa_o_centro_com_aviso(self):
        cam, erros, av = plano(EDL6, None, {})
        self.assertEqual(erros, [])
        self.assertTrue([w for w in av if "sem rosto" in w])
        self.assertTrue(all(abs(q[1] - 0.5) < 1e-6 and abs(q[2] - 0.5) < 1e-6 for q in cam["quadros"]))

    def test_fonte_horizontal_com_focos_mapeia_o_rosto_para_a_saida(self):
        # fonte 16:9, janela do Reenquadro no foco x=0.7; rosto em x=0.7 da fonte cai no meio da tela
        tr = K.rosto_do_track(rosto(30, fx=0.7, sw=1920, sh=1080), W, H, FPS, 30, [{"frame": 0, "x": 0.7}])
        self.assertAlmostEqual(tr["med"][0], 0.5, delta=0.01)
        centro = K.rosto_do_track(rosto(30, fx=0.5, sw=1920, sh=1080), W, H, FPS, 30)  # cover centrado
        self.assertAlmostEqual(centro["med"][0], 0.5, delta=0.01)


class RostoNoJson(unittest.TestCase):
    def test_rosto_por_quadro_para_a_legenda_e_a_cena(self):
        cam, erros, _ = plano(EDL6, None, rostos_de(EDL6, fx=0.4))
        self.assertEqual(erros, [])
        self.assertEqual(len(cam["rosto"]), cam["duracao_frames"])
        fx, fy, fh = cam["rosto"][5]
        self.assertAlmostEqual(fx, 0.4, delta=0.01)
        self.assertAlmostEqual(fh, 0.14, delta=0.01)                     # altura do rosto, fração da altura do quadro
        self.assertIsNone(plano(EDL6, None, {})[0]["rosto"])               # sem rosto: nada

class Foco(unittest.TestCase):
    def test_zoom_seco_no_ponto_sem_erro_de_salto(self):
        mapa = {"itens": [], "camera": [{"id": "cam01", "tipo": "foco", "ms": 600, "fim_ms": 1400, "alvo": [0.85, 0.1], "escala": 2.5}]}
        cam, erros, _ = plano(EDL6, mapa, rostos_de(EDL6))
        self.assertEqual(erros, [])
        f = int(0.9 * FPS)
        s, cx, cy = cam["quadros"][f]
        self.assertTrue(2.5 <= s < 2.6, s)                                    # 2,5 × a aproximação lenta da base
        self.assertGreater(cx, 0.5 + K.margem(2.5) - 0.01)                    # alvo no canto: encosta na margem, sem borda
        self.assertTrue(any(e["tipo"] == "punch" for e in cam["eventos"]))   # vira som (hit) no eventos_sfx

class FocoSuave(unittest.TestCase):
    def test_zoom_rapido_ate_o_alvo_desacelera_e_segura(self):
        mapa = {"itens": [], "camera": [{"id": "cam01", "tipo": "foco", "ms": 300, "fim_ms": 1700, "alvo": [0.57, 0.42], "escala": 3.0, "entrada": 0.9}]}
        cam, erros, _ = plano(EDL6, mapa, rostos_de(EDL6))
        self.assertEqual(erros, [])
        f0 = int(0.3 * FPS)
        s = [cam["quadros"][f0 + i][0] for i in (3, 13, 27, 35)]
        self.assertTrue(1.0 < s[0] < s[1] < s[2], s)                          # sobe durante a entrada (0,9 s)
        self.assertGreater(s[1] - s[0], s[2] - s[1])                          # desacelera (power3.out)
        self.assertAlmostEqual(s[3], s[2], delta=0.08)                         # depois segura parado

class Cli(unittest.TestCase):
    def test_cli_grava_camera_json_e_valida(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "plano"))
            grava(os.path.join(d, "plano", "edl.json"), EDL6)
            grava(os.path.join(d, "plano", "mapa.json"), {"itens": [], "camera": [{"id": "cam01", "tipo": "punch", "ms": 5000, "fim_ms": 6000}]})
            aqui = os.path.dirname(os.path.abspath(__file__))
            r = subprocess.run([sys.executable, os.path.join(aqui, "camera.py"), d, "--sem-rosto"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            cam = le(os.path.join(d, "plano", "camera.json"))
            self.assertEqual(cam["duracao_frames"], 630)
            self.assertEqual(len(cam["quadros"]), 630)
            r = subprocess.run([sys.executable, os.path.join(aqui, "camera.py"), d, "--validar"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout)
            cam["quadros"][100] = [1.1, 0.95, 0.5]
            grava(os.path.join(d, "plano", "camera.json"), cam)
            r = subprocess.run([sys.executable, os.path.join(aqui, "camera.py"), d, "--validar"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
