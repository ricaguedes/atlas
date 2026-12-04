#!/usr/bin/env python3
"""Testes de mixar.py e _sfx.py (sons sintéticos, posição na emenda, recuo da trilha, limpeza de voz): python3 test_mixar.py"""
import array
import json
import math
import subprocess
import tempfile
import unittest
from pathlib import Path

import _sfx as S
import mixar as M

FPS = 30


def pcm(arq, af="anull", sr=48000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-ac", "1", "-ar", str(sr), "-af", af, "-f", "f32le", "pipe:1"], capture_output=True).stdout
    a = array.array("f")
    a.frombytes(raw)
    return a


def rms_janelas(a, passo=0.005, sr=48000):
    n = int(sr * passo)
    return [math.sqrt(sum(v * v for v in a[i:i + n]) / n) for i in range(0, len(a) - n, n)]


def rms_db(a, t0, t1, sr=48000):
    seg = a[int(t0 * sr):int(t1 * sr)]
    return 20 * math.log10(math.sqrt(sum(v * v for v in seg) / len(seg)) + 1e-12)


def tom(caminho, f=1000, d=20.0, nivel=0.3):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=%d:d=%.2f:r=48000" % (f, d), "-af", "volume=%.2f" % nivel, str(caminho)], check=True)


def plano(i, ini, dur, sfx=(), tr="corte"):
    return {"id": i, "falas": [], "inicio_frame": ini, "duracao_frames": dur, "sfx": list(sfx), "transicao_saida": tr}


def projeto(d, planos, trilha=False):
    d = Path(d)
    (d / "plano").mkdir(parents=True)
    (d / "audio").mkdir()
    (d / "plano" / "shotlist.json").write_text(json.dumps({"fps": FPS, "planos": planos}))
    if trilha:
        tom(d / "audio" / "trilha.wav")
    return d


class Sinteticos(unittest.TestCase):
    def test_forma_de_cada_som(self):
        with tempfile.TemporaryDirectory() as td:
            for nome in S.CANONICOS:
                arq = S.gerar(nome, Path(td) / (nome + ".wav"))
                a = pcm(arq)
                self.assertAlmostEqual(20 * math.log10(max(abs(v) for v in a)), S.PICO_DB, delta=0.5, msg=nome)
                env = rms_janelas(a)
                pico = max(range(len(env)), key=lambda i: env[i]) / len(env)
                if nome in ("hit", "sub-drop", "pop", "click", "ding"):
                    self.assertLess(pico, 0.05, nome)        # ataque no início
                elif nome == "riser":
                    self.assertGreater(pico, 0.85, nome)     # sobe até o fim
                else:
                    self.assertAlmostEqual(pico, 0.45, delta=0.15, msg=nome)   # whoosh/whip: pico perto do centro

    def test_nome_desconhecido_e_erro(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(SystemExit) as c:
                S.obter("boom", Path(td), Path(td))
            self.assertIn("whoosh whip hit riser pop ding click sub-drop", str(c.exception))

    def test_arquivo_do_usuario_vence_a_sintese(self):
        with tempfile.TemporaryDirectory() as td:
            tom(Path(td) / "pop.wav", d=0.2)
            arq, externo = S.obter("pop", Path(td), Path(td) / "cache")
            self.assertTrue(externo)
            self.assertEqual(arq.parent, Path(td))


class Posicao(unittest.TestCase):
    def test_posicoes_no_tempo(self):
        with tempfile.TemporaryDirectory() as td:
            planos = [plano("a", 0, 60, ["pop@1.5"], "whip"), plano("b", 60, 60, ["riser@fim"]), plano("c", 120, 60, ["hit@fim", "click"])]
            ev = M.eventos_sfx({"fps": FPS, "planos": planos}, Path(td) / "sfx", Path(td) / "c", 10, [])
            achou = {(e["plano"], e["nome"]): e["t"] for e in ev}
            d, atq = S.duracao, S.ataque
            c = Path(td) / "c"
            self.assertAlmostEqual(achou[("a", "pop")], 1.5 - atq(c / "pop.v2.0.wav"), places=3)                   # @1.5 s depois do início; o ataque medido cai aí
            self.assertAlmostEqual(achou[("a", "whoosh")], (60 + 5) / FPS - d(c / "whoosh.v2.0.wav") / 2, places=3)   # centrado em início do seguinte + T/2
            self.assertAlmostEqual(achou[("b", "riser")], 4.0 - d(c / "riser.v2.0.wav"), places=3)                 # termina no fim do plano
            self.assertAlmostEqual(achou[("c", "hit")], 6.0 - atq(c / "hit.v2.0.wav"), places=3)                   # ataque no fim do plano
            self.assertAlmostEqual(achou[("c", "click")], 4.0 - atq(c / "click.v2.0.wav"), places=3)               # ataque no início do plano
            self.assertEqual(sum(1 for e in ev if e["auto"]), 1)

    def test_ataque_do_arquivo_do_usuario_e_medido(self):
        with tempfile.TemporaryDirectory() as td:
            sfx = Path(td) / "sfx"
            sfx.mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=800:d=0.3:r=48000", "-af", "adelay=120|120,volume=0.5", str(sfx / "ding.wav")], check=True)
            self.assertAlmostEqual(S.ataque(sfx / "ding.wav"), 0.12, delta=0.003)       # 120 ms de silêncio antes do transiente
            ev = M.eventos_sfx({"fps": FPS, "planos": [plano("a", 30, 60, ["ding"])]}, sfx, Path(td) / "c", 10, [])
            self.assertAlmostEqual(ev[0]["t"], 1.0 - 0.12, delta=0.003)                  # o transiente cai em 1,0 s, no quadro do plano

    def test_tres_tomadas_revezadas_e_diferentes(self):
        with tempfile.TemporaryDirectory() as td:
            planos = [plano(str(i), i * 30, 30, ["pop"]) for i in range(4)]
            ev = M.eventos_sfx({"fps": FPS, "planos": planos}, Path(td) / "sfx", Path(td) / "c", 10, [])
            nomes = [e["arquivo"].name for e in ev]
            self.assertEqual(nomes, ["pop.v2.0.wav", "pop.v2.1.wav", "pop.v2.2.wav", "pop.v2.0.wav"])      # revezam; igual ao fim do ciclo
            ev2 = M.eventos_sfx({"fps": FPS, "planos": planos}, Path(td) / "sfx", Path(td) / "c", 10, [])
            self.assertEqual(nomes, [e["arquivo"].name for e in ev2])                                       # determinístico
            c = Path(td) / "c"
            durs = [S.duracao(c / ("pop.v2.%d.wav" % k)) for k in range(3)]
            self.assertAlmostEqual(durs[1] / durs[0], 1.10, delta=0.04)
            self.assertAlmostEqual(durs[2] / durs[0], 0.90, delta=0.04)
            tons = []
            for k in range(3):
                a = pcm(c / ("pop.v2.%d.wav" % k))
                cruz = sum(1 for i in range(1, 2000) if (a[i - 1] < 0) != (a[i] < 0))      # cruzamentos por zero nos 1ºs 40 ms ~ tom
                tons.append(cruz)
            self.assertNotEqual(len(set(tons)), 1)
            for k in range(3):
                self.assertAlmostEqual(20 * math.log10(max(abs(v) for v in pcm(c / ("pop.v2.%d.wav" % k)))), S.PICO_DB, delta=0.5)


class Mix(unittest.TestCase):
    def roda(self, d, *args):
        return M.main(["--projeto", str(d), "--relatorio", str(Path(d) / "rel.json")] + list(args))

    def test_whoosh_automatico_centrado_na_emenda(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano("a", 0, 90, [], "whip"), plano("b", 90, 90), plano("c", 180, 30)])
            self.roda(d)
            banda = rms_janelas(pcm(d / "audio" / "mix.wav", "highpass=f=200,lowpass=f=1000"))
            esperado = (90 + 5) / FPS                          # início do plano seguinte + T/2 (T=10)
            lo, hi = int((esperado - 0.3) / 0.005), int((esperado + 0.3) / 0.005)
            w = [banda[k] ** 2 for k in range(lo, hi)]
            centro = sum((lo + k + 0.5) * 0.005 * x for k, x in enumerate(w)) / sum(w)
            self.assertLess(abs(centro - esperado) * FPS, 1.0, "centro %.3f esperado %.3f" % (centro, esperado))

    def test_trilha_recua_6db_antes_do_hit(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano("a", 0, 150), plano("b", 150, 150, ["hit"])], trilha=True)
            self.roda(d)
            t = 150 / FPS - S.ataque(d / "audio" / ".cache" / "sfx" / "hit.v2.0.wav")     # hit com ataque medido
            a = pcm(d / "audio" / "mix.wav", "bandpass=f=1000:width_type=h:w=60")
            antes = rms_db(a, t - 1.0, t - 0.4)
            recuo = rms_db(a, t - 5 / FPS + 0.03, t - 0.01)
            self.assertAlmostEqual(antes - recuo, 6.0, delta=1.5)
            self.roda(d, "--recuo-db", "0")
            a0 = pcm(d / "audio" / "mix.wav", "bandpass=f=1000:width_type=h:w=60")
            self.assertLess(abs(rms_db(a0, t - 1.0, t - 0.4) - rms_db(a0, t - 5 / FPS + 0.03, t - 0.01)), 0.5)

    def test_parada_seca_cala_a_trilha_no_plano(self):
        with tempfile.TemporaryDirectory() as td:
            pb = dict(plano("b", 90, 60), trilha="para")
            d = projeto(td, [plano("a", 0, 90), pb, plano("c", 150, 90)], trilha=True)
            self.roda(d)
            a = pcm(d / "audio" / "mix.wav", "bandpass=f=1000:width_type=h:w=60")
            tocando, parada, volta = rms_db(a, 1.5, 2.9), rms_db(a, 3.05, 4.95), rms_db(a, 5.1, 7.0)
            self.assertGreater(tocando - parada, 40)
            self.assertLess(abs(tocando - volta), 1.5)
            self.assertEqual(json.loads((d / "rel.json").read_text())["trilha_info"]["paradas"], [{"de_s": 3.0, "ate_s": 5.0}])

    def test_limpar_voz_reduz_o_chiado(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano("a", 0, 150)])
            voz = d / "audio" / "voz_editada.wav"     # caminho editar: rajadas de tom com chiado constante
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "aevalsrc='0.08*sin(2*PI*300*t)*lt(mod(t,1),0.5)':d=5:s=48000",
                            "-f", "lavfi", "-i", "anoisesrc=d=5:c=white:a=0.004:r=48000", "-filter_complex", "amix=inputs=2:normalize=0", str(voz)], check=True)
            def snr():
                a = pcm(d / "audio" / "mix.wav")
                return rms_db(a, 1.0, 1.4) - rms_db(a, 1.6, 1.9)    # rajada (0-0,5 s de cada segundo) x intervalo
            self.roda(d, "--narracao", "audio/voz_editada.wav")
            sem = snr()
            self.roda(d, "--narracao", "audio/voz_editada.wav", "--limpar-voz")
            self.assertGreater(snr() - sem, 6.0)
            self.assertTrue(json.loads((d / "rel.json").read_text())["voz"]["limpar_voz"])

    def test_licenca_da_trilha_e_aviso(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano("a", 0, 60)], trilha=True)
            self.roda(d)
            self.assertIn("A CONFIRMAR", (d / "licencas.md").read_text())
            self.assertTrue(any("licença" in x for x in json.loads((d / "rel.json").read_text())["avisos"]))
            self.roda(d, "--trilha-licenca", "CC-BY 4.0 — https://exemplo.org/faixa")
            linhas = (d / "licencas.md").read_text().strip().split("\n")
            self.assertEqual(linhas, ["- audio/trilha.wav: CC-BY 4.0 — https://exemplo.org/faixa"])
            self.roda(d)                                      # sem texto novo, a linha confirmada fica
            self.assertIn("CC-BY", (d / "licencas.md").read_text())

    def test_aviso_de_excesso_de_sfx(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano(str(i), i * 30, 30, ["click"]) for i in range(6)], trilha=True)       # 6 sfx em 6 s
            self.roda(d, "--trilha-licenca", "CC0 — https://exemplo.org/x")
            self.assertTrue(any("soa genérico" in x for x in json.loads((d / "rel.json").read_text())["avisos"]))

    def test_recuo_antes_do_impacto(self):
        ev = [{"nome": "hit", "t": 4.0}, {"nome": "pop", "t": 5.0}, {"nome": "sub-drop", "t": 8.0}]
        self.assertEqual(M.janelas_recuo(ev, FPS), [(4.0 - 5 / FPS, 4.0), (8.0 - 5 / FPS, 8.0)])

    def test_licenca_do_acervo_nao_e_sobrescrita(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano("a", 0, 60)], trilha=True)
            linha = "- audio/trilha.wav: CC-BY 4.0 — https://exemplo.org/faixa (Fulano) [atribuição obrigatória]"
            (d / "licencas.md").write_text("- brutos/imagem/x.jpg: CC0 — https://exemplo.org/x\n" + linha + "\n")
            self.roda(d, "--trilha-licenca", "CC0 — https://outro.org/y")
            self.assertIn(linha, (d / "licencas.md").read_text().split("\n"))                  # intacta, com autor e crédito
            self.assertNotIn("outro.org", (d / "licencas.md").read_text())
            rel = json.loads((d / "rel.json").read_text())
            self.assertTrue(any("mantida" in x for x in rel["avisos"]))
            self.assertFalse(any("sem licença confirmada" in x for x in rel["avisos"]))

    def test_sem_narracao_usa_voz_editada(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano("a", 0, 90)])
            tom(d / "audio" / "voz_editada.wav", d=3.0)
            self.roda(d)
            rel = json.loads((d / "rel.json").read_text())
            self.assertIsNotNone(rel["voz"])
            self.assertTrue(any("voz_editada" in x for x in rel["avisos"]))

    def test_sfx_desconhecido_e_nada_para_mixar(self):
        with tempfile.TemporaryDirectory() as td:
            d = projeto(td, [plano("a", 0, 60, ["boom"])])
            with self.assertRaises(SystemExit):
                self.roda(d)
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "audio").mkdir()
            with self.assertRaises(SystemExit):
                self.roda(d)


if __name__ == "__main__":
    unittest.main(verbosity=2)
