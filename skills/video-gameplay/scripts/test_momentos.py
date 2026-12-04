#!/usr/bin/env python3
"""Testes de momentos.py com vídeo sintético (ffmpeg lavfi) e funções puras, sem rede: python3 -m unittest test_momentos -v"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import momentos as M

AQUI = os.path.dirname(os.path.abspath(__file__))
RAJADAS = (10.0, 12.0, 30.0)
PESOS = dict(M.PESOS_PADRAO)


def criar_video(caminho, dur=40):
    """320x180 30 fps + ruído baixo constante e 3 rajadas (+20 dB, 0,5 s) em 10 s, 12 s e 30 s."""
    ganho = "if(" + "+".join("between(t,%g,%g)" % (t, t + 0.5) for t in RAJADAS) + ",10,1)"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=%d" % dur,
           "-f", "lavfi", "-i", "anoisesrc=d=%d:c=white:r=16000:a=0.01:seed=7" % dur,
           "-af", "volume='%s':eval=frame" % ganho, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-shortest", caminho]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg: " + r.stderr[-300:])


def ev(t, tipo, forca=1.0, **kw):
    return dict({"t": t, "tipo": tipo, "forca": forca}, **kw)


class Sintetico(unittest.TestCase):
    """Fixture única: um vídeo de 40 s e um projeto temporário."""

    @classmethod
    def setUpClass(cls):
        cls.raiz = tempfile.mkdtemp(prefix="test_momentos_")
        cls.projeto = os.path.join(cls.raiz, "projeto")
        os.makedirs(os.path.join(cls.projeto, "brutos", "video"))
        cls.video = os.path.join(cls.projeto, "brutos", "video", "jogo.mp4")
        criar_video(cls.video)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.raiz, ignore_errors=True)

    def rodar(self, *args):
        return subprocess.run([sys.executable, os.path.join(AQUI, "momentos.py"), self.projeto, self.video] + list(args),
                              capture_output=True, text=True)

    def test_picos_de_audio_nas_tres_rajadas(self):
        picos = M.picos_audio(M.medir_audio(self.video))
        self.assertEqual(len(picos), 3, picos)
        for esperado, p in zip(RAJADAS, picos):
            self.assertAlmostEqual(p["t"], esperado, delta=0.3)
            self.assertEqual(p["tipo"], "pico_audio")
            self.assertGreaterEqual(p["forca"], 9)

    def test_rajadas_vizinhas_viram_um_momento(self):
        picos = M.picos_audio(M.medir_audio(self.video))
        ms = M.montar_momentos(picos, 40.0, PESOS, juntar=10)
        self.assertEqual(len(ms), 2)
        inicios = sorted(m["inicio_s"] for m in ms)
        self.assertLess(inicios[0], 10)
        self.assertGreater(inicios[1], 20)
        dupla = [m for m in ms if m["inicio_s"] < 20][0]
        self.assertEqual(sum(1 for e in dupla["eventos"] if e["tipo"] == "pico_audio"), 2)

    def test_saida_json_md_e_folha(self):
        os.makedirs(os.path.join(self.projeto, "_organizacao", "transcricoes"), exist_ok=True)
        with open(os.path.join(self.projeto, "_organizacao", "transcricoes", "jogo.json"), "w", encoding="utf-8") as f:
            json.dump([{"text": " Clipa", "startMs": 20000, "endMs": 20400, "timestampMs": 20200, "confidence": 0.9}], f)
        r = self.rodar("--juntar", "5")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        pasta = os.path.join(self.projeto, "plano", "gameplay")
        with open(os.path.join(pasta, "momentos.json"), encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(doc["versao"], 1)
        self.assertEqual(doc["video"], os.path.join("brutos", "video", "jogo.mp4"))
        self.assertAlmostEqual(doc["duracao_s"], 40, delta=0.5)
        self.assertEqual(doc["perfil"], "generico")
        self.assertFalse(doc["ocr"])
        self.assertEqual(doc["sinais"]["pico_audio"], 3)
        self.assertEqual(doc["sinais"].get("fala"), 1)
        self.assertEqual([m["id"] for m in doc["momentos"]], ["m01", "m02", "m03"])
        tipos = sorted(e["tipo"] for m in doc["momentos"] for e in m["eventos"])
        self.assertEqual(tipos, ["fala", "pico_audio", "pico_audio", "pico_audio"])
        notas = [m["nota"] for m in doc["momentos"]]
        self.assertEqual(notas, sorted(notas, reverse=True))
        with open(os.path.join(pasta, "momentos.md"), encoding="utf-8") as f:
            md = f.read()
        self.assertIn("| id | início–fim | dur | nota | eventos |", md)
        self.assertIn("| m01 |", md)
        self.assertIn("Para aprovar", md)
        folha = os.path.join(pasta, "folhas", "m01.jpg")
        self.assertTrue(os.path.isfile(folha) and os.path.getsize(folha) > 1000)
        self.assertTrue(os.path.isfile(os.path.join(self.projeto, doc["momentos"][0]["folha"])))

    def test_sem_folhas(self):
        pasta = os.path.join(self.projeto, "plano", "gameplay", "folhas")
        shutil.rmtree(pasta, ignore_errors=True)
        r = self.rodar("--sem-folhas", "--max", "1")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertFalse(os.path.exists(pasta))
        with open(os.path.join(self.projeto, "plano", "gameplay", "momentos.json"), encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["momentos"]), 1)

    def test_calibrar_grava_png_e_sai(self):
        perfil = os.path.join(AQUI, "..", "assets", "perfis", "fortnite.json")
        r = self.rodar("--perfil", perfil, "--calibrar", "5")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        png = os.path.join(self.projeto, "plano", "gameplay", "calibrar.png")
        self.assertTrue(os.path.isfile(png) and os.path.getsize(png) > 1000)
        self.assertIn("aviso_eliminacao", r.stdout)

    def test_erros_curtos(self):
        r = subprocess.run([sys.executable, os.path.join(AQUI, "momentos.py"), self.projeto, "nao_existe.mp4"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("erro:", r.stderr)
        r = self.rodar("--perfil", "inexistente")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("perfil 'inexistente'", r.stderr)

    def test_ocr_sem_regioes_avisa_e_segue(self):
        r = self.rodar("--ocr", "--sem-folhas")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("não tem regiões", r.stdout)


class Puras(unittest.TestCase):
    def test_texto_por_prefixo_com_acento(self):
        self.assertEqual(M.casar_texto("VITÓRIA ROYA", ["VITORIA", "VICTORY"]), "VITORIA")
        self.assertEqual(M.casar_texto("você eliminou Fulano", ["VOCE ELIMIN"]), "VOCE ELIMIN")
        self.assertEqual(M.casar_texto("ELIMIN", ["ELIMIN"]), "ELIMIN")
        self.assertIsNone(M.casar_texto("ELIMINAÇÕES", ["VITORIA"]))
        self.assertIsNone(M.casar_texto("", ["VITORIA"]))
        self.assertIsNone(M.casar_texto("CONVITORIA", ["VITORIA"]), "prefixo vale só no começo da palavra")

    def test_chave_com_digito_nao_casa_numero_maior(self):
        self.assertEqual(M.casar_texto("#1 VITORIA REAL", ["#1"]), "#1")
        self.assertIsNone(M.casar_texto("#12", ["#1"]))

    def test_ler_contador(self):
        self.assertEqual(M.ler_contador(" 4 "), 4)
        self.assertEqual(M.ler_contador("12"), 12)
        for lixo in ("", "abc", "1 2", "12345", None):
            self.assertIsNone(M.ler_contador(lixo), lixo)

    def test_contador_que_sobe(self):
        r = M.eventos_contador([(0, 3), (0.5, 4)])
        self.assertEqual([(e["t"], e["forca"]) for e in r], [(0.5, 1.0)])
        self.assertEqual(M.eventos_contador([(0, 4), (0.5, 4), (1, 4)]), [])
        lixo = M.eventos_contador([(0, 3), (0.5, None), (1, 3), (1.5, None), (2, 5)])
        self.assertEqual([(e["t"], e["forca"]) for e in lixo], [(2, 2.0)])

    def test_contador_confirmar_ignora_leitura_errada_isolada(self):
        self.assertEqual(M.eventos_contador([(0, 3), (0.5, 8), (1, 3), (1.5, 3)], confirmar=2), [])
        r = M.eventos_contador([(0, 3), (0.5, 4), (1, 4), (1.5, 4)], confirmar=2)
        self.assertEqual([(e["t"], e["forca"]) for e in r], [(0.5, 1.0)], "evento no tempo da 1ª leitura nova")

    def test_contador_queda_e_salto_so_reajustam(self):
        self.assertEqual(M.eventos_contador([(0, 9), (1, 0), (2, 1)]), [{"t": 2, "forca": 1.0, "valor": 1}])
        self.assertEqual(M.eventos_contador([(0, 1), (1, 80)]), [])

    def test_juntar_proximos(self):
        evs = [ev(1.0, "eliminacao"), ev(2.5, "eliminacao"), ev(4.0, "eliminacao"), ev(9.0, "eliminacao")]
        self.assertEqual([e["t"] for e in M.juntar_proximos(evs)], [1.0, 9.0], "cadeia: cada um < 3 s do anterior")
        soma = M.juntar_proximos([ev(0, "contador", 1), ev(1, "contador", 2)], somar_forca=True)
        self.assertEqual(soma[0]["forca"], 3)

    def test_fala_normalizada_e_expressao(self):
        caps = [{"text": " Não", "startMs": 5000}, {"text": " acredito", "startMs": 5300}, {"text": " Vamos", "startMs": 9000},
                {"text": " embora", "startMs": 9400}, {"text": " nada", "startMs": 12000}]
        r = M.eventos_fala(caps, ["nao acredito", "vamo", "let's go"])
        self.assertEqual([(e["t"], e["texto"], e["tipo"]) for e in r], [(5.0, "nao acredito", "fala"), (9.0, "vamo", "fala")])

    def test_peso_do_pico_de_audio_tem_teto(self):
        self.assertEqual(M.peso_evento(ev(1, "pico_audio", 9), PESOS), 1.0)
        self.assertAlmostEqual(M.peso_evento(ev(1, "pico_audio", 14), PESOS), 1.5)
        self.assertEqual(M.peso_evento(ev(1, "pico_audio", 60), PESOS), 2.0)
        self.assertEqual(M.peso_evento(ev(1, "cena"), PESOS), 0.3)

    def test_nota_com_bonus_multi(self):
        tres = [ev(1, "eliminacao"), ev(3, "eliminacao"), ev(5, "eliminacao")]
        self.assertEqual(M.nota_momento(tres, PESOS), 3 * 3 + 2 * 2)
        self.assertEqual(M.nota_momento(tres[:1], PESOS), 3)
        aviso_e_contador = [ev(1, "eliminacao"), ev(1.2, "contador", 1)]
        self.assertEqual(M.nota_momento(aviso_e_contador, PESOS), 3 + 3, "mesma morte: sem bônus")
        self.assertEqual(M.eliminacoes_extra([ev(1, "contador", 3)]), 2)

    def test_agrupar_por_distancia_e_cena_nao_amarra(self):
        evs = [ev(10, "pico_audio", 10), ev(12, "pico_audio", 10), ev(30, "pico_audio", 10), ev(21, "cena")]
        grupos = M.agrupar(evs, 10)
        self.assertEqual([[e["t"] for e in g] for g in grupos], [[10, 12], [30]])
        self.assertEqual(len(M.agrupar([ev(0, "pico_audio", 10), ev(10, "pico_audio", 10)], 10)), 1, "10 s exatos junta")

    def test_janela_limitada_ao_video_e_minimo(self):
        g = [ev(1.0, "eliminacao")]
        self.assertEqual(M.janela(g, 100, 4, 2.5, PESOS), (0.0, 5.0))
        ini, fim = M.janela([ev(99.0, "eliminacao")], 100, 4, 2.5, PESOS)
        self.assertEqual(fim, 100)
        self.assertAlmostEqual(fim - ini, 5.0, msg="colado no fim: a janela mínima recua")
        ini, fim = M.janela([ev(50.0, "eliminacao")], 100, 0.5, 0.5, PESOS)
        self.assertAlmostEqual(fim - ini, 5.0)
        self.assertEqual(M.janela([ev(2, "eliminacao")], 3, 4, 2.5, PESOS), (0.0, 3.0), "vídeo menor que o mínimo")

    def test_janela_acima_de_60s_fica_com_os_60s_de_maior_nota(self):
        g = [ev(5, "pico_audio", 9)] + [ev(t, "eliminacao") for t in (70, 75, 80)]
        ini, fim = M.janela(g, 200, 4, 2.5, PESOS)
        self.assertAlmostEqual(fim - ini, 60.0)
        self.assertTrue(ini <= 70 and fim >= 80 and ini > 5)
        ms = M.montar_momentos(g, 200, PESOS, juntar=100)       # grupo de 75 s parte na maior lacuna: nada se perde
        self.assertEqual(len(ms), 2)
        self.assertEqual(ms[0]["nota"], 9 + 2 * 2)
        self.assertEqual([e["t"] for e in ms[1]["eventos"]], [5])

    def test_tiroteio_continuo_vira_varios_momentos(self):
        g = [ev(8 * i + 5, "eliminacao") for i in range(30)]
        grupos = M.agrupar(g, 10)
        self.assertEqual(sum(len(x) for x in grupos), 30)
        self.assertTrue(all(x[-1]["t"] - x[0]["t"] <= 60 for x in grupos))
        self.assertGreater(min(len(x) for x in grupos), 1, "partir no meio, não em pedacinhos")

    def test_momento_so_de_cena_e_descartado(self):
        self.assertEqual(M.montar_momentos([ev(5, "cena"), ev(6, "cena"), ev(40, "cena")], 100, PESOS), [])
        ms = M.montar_momentos([ev(8, "cena"), ev(10, "eliminacao")], 100, PESOS)
        self.assertEqual(len(ms), 1)
        self.assertEqual(ms[0]["nota"], 3.3, "cena dentro da janela soma peso baixo")
        self.assertEqual(ms[0]["pico_s"], 10)

    def test_ordem_por_nota_ids_e_corte(self):
        evs = [ev(10, "pico_audio", 10), ev(100, "vitoria"), ev(200, "eliminacao"), ev(300, "fala", texto="x"), ev(400, "pico_audio", 10)]
        ms = M.montar_momentos(evs, 500, PESOS, maximo=3)
        self.assertEqual([m["id"] for m in ms], ["m01", "m02", "m03"])
        self.assertEqual([m["pico_s"] for m in ms], [100, 200, 300])
        self.assertEqual(list(ms[0])[0], "id")

    def test_niveis_do_ametadata(self):
        txt = ("frame:0    pts:0       pts_time:0\nlavfi.astats.Overall.RMS_level=-30.5\n"
               "frame:1    pts:4000    pts_time:0.25\nlavfi.astats.Overall.RMS_level=-inf\n")
        self.assertEqual(M.ler_niveis(txt), [(0.0, -30.5), (0.25, -100.0)])

    def test_pico_exige_delta_e_piso(self):
        base = [(i * 0.25, -50.0) for i in range(200)]
        base[100] = (25.0, -45.0)            # +5 dB: abaixo do delta
        base[120] = (30.0, -41.0)            # +9 dB mas abaixo de -40: sem piso nao passa
        self.assertEqual(M.picos_audio(base), [])
        base[140] = (35.0, -30.0)
        r = M.picos_audio(base)
        self.assertEqual([(e["t"], e["forca"]) for e in r], [(35.0, 20.0)])

    def test_perfis_do_pacote_validos(self):
        for nome in ("generico", "fortnite"):
            p = M.carregar_perfil(nome)
            self.assertEqual(p["nome"], nome)
            self.assertTrue(p["falas"])
            self.assertEqual(p["pesos"]["vitoria"], 6)
        f = M.carregar_perfil("fortnite")
        self.assertEqual({r["evento"] for r in f["regioes"]}, {"eliminacao", "vitoria", "contador"})
        self.assertIn("aproximado", f["calibrar"])
        for r in f["regioes"]:
            self.assertTrue(0 <= r["x"] and r["x"] + r["w"] <= 1 and 0 <= r["y"] and r["y"] + r["h"] <= 1, r)
        self.assertEqual(M.carregar_perfil("generico")["regioes"], [])

    def test_formato_de_tempo(self):
        self.assertEqual(M.fmt_t(83.4), "1:23,4")
        self.assertEqual(M.fmt_t(0), "0:00,0")
        self.assertEqual(M.fmt_t(3600), "60:00,0")


@unittest.skipUnless(M.importar_ocrmac() is not None, "ocrmac não instalado")
class OcrReal(unittest.TestCase):
    def test_imagem_em_branco_nao_casa_nada(self):
        d = tempfile.mkdtemp(prefix="test_ocr_")
        try:
            png = os.path.join(d, "branco.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x80", "-frames:v", "1", png], check=True)
            texto = M.ler_imagem(M.importar_ocrmac(), png)
            self.assertIsNone(M.casar_texto(texto, ["VITORIA"]))
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
