#!/usr/bin/env python3
"""Testes de compor_voz.py com áudio sintético (tom por "palavra", fim real depois do tempo alinhado): python3 test_compor_voz.py"""
import array
import contextlib
import io
import json
import math
import random
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import compor_voz as C

SR = C.SR
AQUI = Path(__file__).resolve().parent


def tom(a, ini_ms, dur_ms, amp, f=440):
    n0, n = int(ini_ms * SR / 1000), int(dur_ms * SR / 1000)
    rampa = SR // 200
    for i in range(n):
        g = min(1.0, i / rampa, (n - i) / rampa)
        a[n0 + i] += amp * g * math.sin(2 * math.pi * f * i / SR)


def sinal(dur_ms, ruido=0.0005, semente=1):
    r = random.Random(semente)
    return array.array("f", (r.uniform(-ruido, ruido) for _ in range(int(dur_ms * SR / 1000))))


def palavras(a, ini_ms, durs, amp, gap=60):
    """Toca uma palavra por duração, com `gap` entre elas; devolve [(ini, fim)] reais em ms."""
    t, out = ini_ms, []
    for d in durs:
        tom(a, t, d, amp)
        out.append((t, t + d))
        t += d + gap
    return out


def gravar(arq, a):
    arq.parent.mkdir(parents=True, exist_ok=True)
    C.gravar_wav(arq, a)


def db(a):
    return 10 * math.log10(sum(v * v for v in a) / len(a) + 1e-12)


def le_wav(arq):
    with wave.open(str(arq)) as w:
        p = array.array("h")
        p.frombytes(w.readframes(w.getnframes()))
    return array.array("f", (v / 32767 for v in p))


def fatia(a, ini_ms, fim_ms):
    return a[int(ini_ms * SR / 1000):int(fim_ms * SR / 1000)]


def rodar(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            cod = C.main(list(args))
        except SystemExit as e:
            cod = e.code if isinstance(e.code, int) else 1
            err.write(str(e.code))
    return cod, out.getvalue(), err.getvalue()


ADIANTE = 200   # o alinhamento (whisper) termina 200 ms antes do som real


class Projeto:
    """Narração f01/f02 (amp 0,3) e dois depoimentos gravados baixinhos (amp 0,02, voz seguida de outra pessoa)."""

    def __init__(self, d, amp_trecho=0.02, continuo=False, ruido_ini=False, estalo=False):
        self.d = Path(d)
        nar = sinal(9000)
        self.f01 = palavras(nar, 200, [300, 300, 450], 0.3)           # a última palavra acaba em 1510 ms
        self.f02 = palavras(nar, 3000, [350, 500], 0.3)
        self.tts_wav = self.d / "audio" / "narracao.wav"
        gravar(self.tts_wav, nar)
        self.tts_json = {"fonte": "audio/narracao.wav", "fps": 30, "falas": [self._fala("f01", self.f01, ["Olá", "meu", "amigo"]),
                                                                              self._fala("f02", self.f02, ["confira", "agora"])]}
        (self.d / "audio" / "palavras.json").write_text(json.dumps(self.tts_json))
        dep = sinal(8000, semente=2)
        self.dep = palavras(dep, 1000, [300, 400, 500], amp_trecho)    # a última acaba em 2380 ms
        if ruido_ini:                                                 # 100 ms de ruído a ~-50 dBFS colados no início (consoante suave)
            r = random.Random(3)
            for i in range(int(900 * SR / 1000), int(1000 * SR / 1000)):
                dep[i] += r.uniform(-0.0055, 0.0055)
        if estalo:
            dep[int(1150 * SR / 1000)] += 0.4                          # estalo isolado no meio da 1ª palavra
        if continuo:
            tom(dep, self.dep[-1][1], 3000, amp_trecho)               # o som não para
        else:
            tom(dep, self.dep[-1][1] + 700, 600, amp_trecho * 3)      # outra pessoa fala depois de 700 ms
        gravar(self.d / "material" / "dep.wav", dep)
        self.sequencia([{"fala": "f01"}, {"trecho": "material/dep.wav", "de_ms": 1000, "ate_ms": self.dep[-1][1] - ADIANTE,
                                           "texto": "Eu gostei do resultado"}, {"fala": "f02", "texto": "confira já agora"}])

    def _fala(self, id_, reais, textos):
        pal = [{"texto": t, "inicio_ms": i, "fim_ms": f} for (i, f), t in zip(reais, textos)]
        pal[-1]["fim_ms"] -= ADIANTE   # o whisper termina cedo
        return {"id": id_, "inicio_ms": pal[0]["inicio_ms"], "fim_ms": pal[-1]["fim_ms"], "palavras": pal}

    def sequencia(self, partes):
        (self.d / "plano").mkdir(exist_ok=True)
        (self.d / "plano" / "sequencia.json").write_text(json.dumps({"partes": partes}))

    def rodar(self, *extra):
        return rodar("--projeto", str(self.d), *extra)

    def tempos(self):
        return json.loads((self.d / "plano" / "sequencia_tempos.json").read_text())["partes"]

    def voz(self):
        return le_wav(self.d / "audio" / "narracao.wav")


class TestCompor(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.p = Projeto(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_fim_nao_corta(self):
        cod, _, err = self.p.rodar()
        self.assertEqual(cod, 0, err)
        voz = self.p.voz()
        f01, dep, f02 = self.p.tempos()
        for t, reais in ((f01, self.p.f01), (f02, self.p.f02), (dep, self.p.dep)):
            dur_real = reais[-1][1] - reais[0][0]
            self.assertAlmostEqual(t["voz_fim_ms"] - t["voz_inicio_ms"], dur_real, delta=20, msg=t["id"])   # a última palavra inteira
            self.assertAlmostEqual(t["fim_ms"] - t["voz_fim_ms"], 100, delta=15, msg=t["id"])             # cauda
            self.assertTrue(t["fim_ok"], t)
            self.assertLess(db(fatia(voz, t["fim_ms"] - 60, t["fim_ms"])) - t["ganho_db"], -55, t["id"])      # termina em silêncio (ruído de fundo)
        # a voz seguinte do depoimento (outra pessoa, 700 ms depois) não entra
        self.assertLess(dep["fim_ms"] - dep["inicio_ms"], (self.p.dep[-1][1] - self.p.dep[0][0]) + 250)

    def test_corte_ingenuo_no_tempo_alinhado_reprova_na_prova(self):
        tts = C.decodificar(self.p.tts_wav)
        corte = tts[: int((self.p.f01[-1][1] - ADIANTE) * SR / 1000)]
        C.fade(corte, 20 * SR // 1000)
        db_fim, alto = C.prova_fim(corte, len(corte) * 1000 / SR, -45.0, 0.0)
        self.assertTrue(alto, db_fim)
        self.assertGreater(db_fim, -20)

    def test_nivel_iguala(self):
        self.assertEqual(self.p.rodar()[0], 0)
        voz = self.p.voz()
        f01, dep, f02 = self.p.tempos()
        nivel = {t["id"]: C.lufs(fatia(voz, t["inicio_ms"], t["fim_ms"])) for t in (f01, dep, f02)}
        self.assertGreater(dep["ganho_db"] - f01["ganho_db"], 15)          # o depoimento era bem mais baixo
        for n, v in nivel.items():
            self.assertAlmostEqual(v, -16.0, delta=0.8, msg=n)
        self.assertLess(max(nivel.values()) - min(nivel.values()), 1.0)
        self.assertLess(max(abs(v) for v in voz), 0.9)                      # pico ≤ -1 dBFS

    def test_tempos_combinados_batem(self):
        self.assertEqual(self.p.rodar()[0], 0)
        voz = self.p.voz()
        pj = json.loads((self.p.d / "audio" / "palavras.json").read_text())
        self.assertTrue(pj["composta"])
        self.assertEqual(pj["fonte"], "audio/narracao.wav")
        self.assertEqual([f["id"] for f in pj["falas"]], ["f01", "t01", "f02"])
        tempos = self.p.tempos()
        for t, f in zip(tempos, pj["falas"]):
            self.assertGreaterEqual(f["inicio_ms"], t["inicio_ms"])
            self.assertLessEqual(f["fim_ms"], t["fim_ms"])
            for w1, w2 in zip(f["palavras"], f["palavras"][1:]):
                self.assertLessEqual(w1["fim_ms"], w2["inicio_ms"] + 1)
        # cada palavra da narração cai sobre o tom dela na faixa nova (centro com energia, vão entre palavras sem)
        f01, f02 = pj["falas"][0], pj["falas"][2]
        for f in (f01, f02):
            for w in f["palavras"]:
                if w["fim_ms"] - w["inicio_ms"] > 120:   # "já" (legenda corrigida de f02) é só um trecho de uma palavra maior
                    self.assertGreater(db(fatia(voz, w["inicio_ms"] + 40, w["fim_ms"] - 40)), -30, w)
            self.assertAlmostEqual(f["palavras"][0]["inicio_ms"], tempos[0 if f is f01 else 2]["voz_inicio_ms"], delta=15)
        # a última palavra termina onde o som termina, não no tempo adiantado do alinhamento
        for f, t in ((f01, tempos[0]), (f02, tempos[2])):
            self.assertAlmostEqual(f["palavras"][-1]["fim_ms"], t["voz_fim_ms"], delta=12)
        # texto corrigido por parte (f02 ganhou uma palavra) e legenda do trecho
        self.assertEqual([w["texto"] for w in f02["palavras"]], ["confira", "já", "agora"])   # contagem diferente: redistribui
        t01 = pj["falas"][1]
        self.assertEqual([w["texto"] for w in t01["palavras"]], ["Eu", "gostei", "do", "resultado"])
        self.assertAlmostEqual(t01["palavras"][0]["inicio_ms"], tempos[1]["voz_inicio_ms"], delta=15)
        self.assertAlmostEqual(t01["palavras"][-1]["fim_ms"], tempos[1]["voz_fim_ms"], delta=15)
        # partes em ordem, com a folga configurada entre elas, e o corte do arquivo para o vídeo entrar junto
        self.assertAlmostEqual(tempos[1]["inicio_ms"] - tempos[0]["fim_ms"], 30, delta=1)
        self.assertEqual(tempos[1]["arquivo"], "material/dep.wav")
        self.assertLessEqual(tempos[1]["corte_de_ms"], 1000)
        self.assertGreaterEqual(tempos[1]["corte_ate_ms"], self.p.dep[-1][1])
        self.assertAlmostEqual(tempos[1]["corte_ate_ms"] - tempos[1]["corte_de_ms"], tempos[1]["fim_ms"] - tempos[1]["inicio_ms"], delta=2)

    def test_texto_corrigido_mesma_contagem_mantem_tempos(self):
        self.p.sequencia([{"fala": "f01", "texto": "Olá meu amiga"}])
        self.assertEqual(self.p.rodar()[0], 0)
        pj = json.loads((self.p.d / "audio" / "palavras.json").read_text())
        self.assertEqual([w["texto"] for w in pj["falas"][0]["palavras"]], ["Olá", "meu", "amiga"])
        self.assertAlmostEqual(pj["falas"][0]["palavras"][1]["inicio_ms"] - pj["falas"][0]["palavras"][0]["inicio_ms"], 360, delta=15)

    def test_folga_configuravel_e_repetir_nao_le_o_composto(self):
        self.p.sequencia([{"fala": "f01", "folga_ms": 300}, {"fala": "f02"}])
        self.assertEqual(self.p.rodar()[0], 0)
        a, b = self.p.tempos()
        self.assertAlmostEqual(b["inicio_ms"] - a["fim_ms"], 300, delta=1)
        antes = (self.p.d / "audio" / "narracao.wav").read_bytes()
        self.assertEqual(self.p.rodar()[0], 0)
        self.assertEqual((self.p.d / "audio" / "narracao.wav").read_bytes(), antes)       # 2ª rodada parte da narração original
        self.assertFalse(json.loads((self.p.d / "audio" / "tts" / "palavras.json").read_text()).get("composta"))
        # o narrar.mjs refez a narração (arquivos sem marca): a cópia em audio/tts/ é atualizada
        self.p.tts_wav.write_bytes((self.p.d / "audio" / "tts" / "narracao.wav").read_bytes())
        (self.p.d / "audio" / "palavras.json").write_text(json.dumps(self.p.tts_json))
        self.assertEqual(self.p.rodar()[0], 0)

    def test_inicio_suave_nao_corta(self):
        with tempfile.TemporaryDirectory() as d:
            p = Projeto(d, ruido_ini=True)
            cod, _, err = p.rodar()
            self.assertEqual(cod, 0, err)
            dep = p.tempos()[1]
            self.assertLessEqual(dep["corte_de_ms"], 900 - 70)             # recuou até antes do ruído, com ~80 ms de margem
            self.assertTrue(dep["ini_ok"], dep)
        # o corte ingênuo (começa no meio do ruído) é reprovado pela prova de início
        r = random.Random(4)
        a = array.array("f", (r.uniform(-0.0055, 0.0055) for _ in range(SR // 10)))
        a.extend(sinal(100))
        db_ini, alto = C.prova_ini(a[SR * 30 // 1000:], 0, -45.0, 0.0)
        self.assertTrue(alto, db_ini)

    def test_ruido_de_fundo_continuo_so_avisa(self):
        with tempfile.TemporaryDirectory() as d:
            p = Projeto(d)
            w = le_wav(p.d / "material" / "dep.wav")
            r = random.Random(5)
            for i in range(len(w)):                                       # sala com ruído contínuo a ~-50 dBFS (celular)
                w[i] += r.uniform(-0.0055, 0.0055)
            gravar(p.d / "material" / "dep.wav", w)
            cod, _, err = p.rodar()
            self.assertEqual(cod, 0, err)                                 # começo sobre ruído não reprova: só avisa
            self.assertIn("som contínuo", err)

    def test_estalo_nao_baixa_o_trecho_e_pico_fica_no_teto(self):
        with tempfile.TemporaryDirectory() as d:
            p = Projeto(d, estalo=True)
            cod, _, err = p.rodar()
            self.assertEqual(cod, 0, err)
            voz = p.voz()
            nar, dep = p.tempos()[0], p.tempos()[1]
            self.assertTrue(dep["limitado"])
            self.assertIn("limitador", err)
            nivel = C.lufs(fatia(voz, dep["inicio_ms"], dep["fim_ms"]))
            self.assertAlmostEqual(nivel, -16.0, delta=1.0)                # sem o estalo mandando no ganho
            self.assertLess(max(abs(v) for v in voz), 0.9)                 # pico ≤ -1 dBFS

    def test_so_trechos_guarda_a_narracao_original(self):
        original = self.p.tts_wav.read_bytes()
        orig_json = (self.p.d / "audio" / "palavras.json").read_text()
        self.p.sequencia([{"trecho": "material/dep.wav", "de_ms": 1000, "ate_ms": self.p.dep[-1][1] - ADIANTE, "texto": "Eu gostei do resultado"}])
        self.assertEqual(self.p.rodar()[0], 0)
        self.assertNotEqual(self.p.tts_wav.read_bytes(), original)         # a faixa de voz foi sobrescrita...
        self.assertEqual((self.p.d / "audio" / "tts" / "narracao.wav").read_bytes(), original)   # ...e a original está a salvo
        self.assertEqual((self.p.d / "audio" / "tts" / "palavras.json").read_text(), orig_json)
        self.assertEqual(self.p.rodar()[0], 0)                             # 2ª rodada não troca a cópia pela faixa composta
        self.assertEqual((self.p.d / "audio" / "tts" / "narracao.wav").read_bytes(), original)

    def test_palavras_relativas_ao_trecho(self):
        cap = [{"text": " Eu", "startMs": 0, "endMs": 300}, {"text": " gostei", "startMs": 360, "endMs": 760}, {"text": " muito", "startMs": 820, "endMs": 1320}]
        self.p.sequencia([{"trecho": "material/dep.wav", "de_ms": 1000, "ate_ms": self.p.dep[-1][1] - ADIANTE, "palavras": cap, "palavras_relativas": True}])
        self.assertEqual(self.p.rodar()[0], 0)
        t = self.p.tempos()[0]
        w = json.loads((self.p.d / "audio" / "palavras.json").read_text())["falas"][0]["palavras"]
        self.assertEqual([x["texto"] for x in w], ["Eu", "gostei", "muito"])
        self.assertAlmostEqual(w[0]["inicio_ms"], t["voz_inicio_ms"], delta=15)
        self.assertAlmostEqual(w[1]["inicio_ms"] - w[0]["inicio_ms"], 360, delta=3)
        self.assertAlmostEqual(w[-1]["fim_ms"], t["voz_fim_ms"], delta=15)

    def test_arquivos_de_video(self):
        mp4 = self.p.d / "material" / "dep.mp4"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:r=10:d=8", "-i", str(self.p.d / "material" / "dep.wav"),
                            "-shortest", "-c:v", "mpeg4", "-c:a", "aac", "-b:a", "192k", str(mp4)], capture_output=True)
        if r.returncode != 0:
            self.skipTest("ffmpeg sem mpeg4/aac")
        self.p.sequencia([{"trecho": "material/dep.mp4", "de_ms": 1000, "ate_ms": self.p.dep[-1][1] - ADIANTE, "texto": "Eu gostei do resultado"}])
        cod, _, err = self.p.rodar()
        self.assertEqual(cod, 0, err)
        t = self.p.tempos()[0]
        self.assertAlmostEqual(t["voz_fim_ms"] - t["voz_inicio_ms"], self.p.dep[-1][1] - 1000, delta=40)


class TestFalhas(unittest.TestCase):
    def test_som_que_nao_para_reprova_e_so_avisar_libera(self):
        with tempfile.TemporaryDirectory() as d:
            p = Projeto(d, continuo=True)
            cod, _, err = p.rodar()
            self.assertEqual(cod, 3, err)
            self.assertIn("REPROVADO", err)
            self.assertIn("t01", err)
            self.assertFalse(p.tempos()[1]["fim_ok"])
            self.assertEqual(p.rodar("--so-avisar")[0], 0)

    def test_sequencia_invalida(self):
        with tempfile.TemporaryDirectory() as d:
            p = Projeto(d)
            for partes, trecho in (([{"fala": "f01", "trecho": "x.wav"}], "exatamente"), ([{"fala": "f01"}, {"fala": "f01"}], "repetido"),
                                   ([{"trecho": "material/nao.wav", "de_ms": 0, "ate_ms": 10}], "não existe"),
                                   ([{"trecho": "material/dep.wav", "de_ms": 500, "ate_ms": 100}], "de_ms < ate_ms")):
                p.sequencia(partes)
                cod, _, err = p.rodar()
                self.assertEqual(cod, 1)
                self.assertIn(trecho, err)
            p.sequencia([{"fala": "f99"}])
            self.assertIn("f99", p.rodar()[2])

    def test_help(self):
        r = subprocess.run([sys.executable, str(AQUI / "compor_voz.py"), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("sequencia.json", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
