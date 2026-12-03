#!/usr/bin/env python3
"""Testes do qa.py e do entrega.py com mídia sintética gerada pelo ffmpeg: fala cortada, fundo da versão sem legenda e retranscrição.
Uso: python3 test_qa.py   (precisa de ffmpeg e ffprobe no PATH; sem eles, os testes de mídia são pulados)"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entrega  # noqa: E402
import qa  # noqa: E402

FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def ff(*args):
    r = subprocess.run(("ffmpeg", "-hide_banner", "-loglevel", "error", "-y") + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True)
    assert r.returncode == 0, r.stderr


def voz(path, af, dur=3.0, fim_tom=1.5):
    """Tom de 220 Hz (≈ -15 dBFS) de 0 a `fim_tom` s, tratado por `af`, num arquivo de `dur` s."""
    ff("-f", "lavfi", "-i", "sine=frequency=220:duration=%g:sample_rate=16000" % fim_tom, "-af", "volume=2," + af + ",apad=whole_dur=%g" % dur, path)


def ruido(path, af, dur=3.0, fim=1.5):
    ff("-f", "lavfi", "-i", "anoisesrc=duration=%g:amplitude=0.3:sample_rate=16000:seed=3" % fim, "-af", af + ",apad=whole_dur=%g" % dur, path)


def palavras(fins, gap_ms=0):
    """Uma fala por fim (ms); cada uma com 3 palavras de 300 ms."""
    falas, ini = [], 200
    for i, fim in enumerate(fins):
        d = (fim - ini) // 3
        ws = [{"texto": t, "inicio_ms": ini + k * d, "fim_ms": ini + (k + 1) * d} for k, t in enumerate(("porta", "azul", "aberta"))]
        falas.append({"id": "f%02d" % (i + 1), "inicio_ms": ini, "fim_ms": fim, "palavras": ws})
        ini = fim + gap_ms
    return {"fonte": "audio/narracao.wav", "falas": falas}


@unittest.skipUnless(FFMPEG, "sem ffmpeg")
class FalaCortada(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)

    def medir(self, nome, pal, na_voz=True, desloc=0.0):
        return qa.falas_cortadas(os.path.join(self.d, nome), pal, desloc, na_voz)

    def test_fim_abrupto_acusa(self):
        voz(os.path.join(self.d, "a.wav"), "anull")
        n, cortadas = self.medir("a.wav", palavras([1500]))
        self.assertEqual(n, 1)
        self.assertEqual(len(cortadas), 1)
        t, fid, e, corpo, txt = cortadas[0]
        self.assertAlmostEqual(t, 1.5, places=2)
        self.assertEqual((fid, txt), ("f01", "porta azul aberta"))
        self.assertGreater(e, qa.FIM_ALTO_DB)
        self.assertGreater(e, corpo - qa.FIM_CORPO_DB)

    def test_tempo_do_alinhador_errado_por_30_ms_ainda_acusa(self):
        # o whisper erra o fim da palavra por dezenas de ms: o corte é achado na janela de -100 a +200 ms em volta
        voz(os.path.join(self.d, "j.wav"), "anull")
        for fim in (1470, 1530):
            with self.subTest(fim=fim):
                self.assertEqual(len(self.medir("j.wav", palavras([fim]))[1]), 1)

    def test_micro_fade_de_3_ms_no_corte_acusa(self):
        voz(os.path.join(self.d, "f.wav"), "afade=t=out:st=1.497:d=0.003")
        self.assertEqual(len(self.medir("f.wav", palavras([1500]))[1]), 1)

    def test_ruido_com_fim_abrupto_acusa(self):
        ruido(os.path.join(self.d, "r.wav"), "atrim=end=1.5")
        self.assertEqual(len(self.medir("r.wav", palavras([1500]))[1]), 1)

    def test_decaimento_natural_nao_acusa(self):
        # cauda de 80 a 300 ms (a de TTS real leva ~50 ms para cair 25 dB), e voz que ainda decai quando a fala "termina"
        casos = {"linear 80ms": ("afade=t=out:st=1.42:d=0.08", 1.5), "linear 150ms": ("afade=t=out:st=1.35:d=0.15", 1.5),
                 "exp 150ms": ("afade=t=out:st=1.35:d=0.15:curve=exp", 1.5), "qsin 300ms": ("afade=t=out:st=1.2:d=0.3:curve=qsin", 1.5),
                 "passa do fim": ("afade=t=out:st=1.0:d=1.0:curve=exp", 2.0), "longo": ("afade=t=out:st=0.9:d=0.9:curve=qsin", 1.8)}
        for nome, (af, fim_tom) in casos.items():
            with self.subTest(nome):
                voz(os.path.join(self.d, nome.replace(" ", "_") + ".wav"), af, fim_tom=fim_tom)
                self.assertEqual(self.medir(nome.replace(" ", "_") + ".wav", palavras([1500]))[1], [])

    def test_fim_baixo_nao_acusa(self):
        # termina abruptamente, mas a -50 dBFS: não é voz alta cortada
        voz(os.path.join(self.d, "b.wav"), "volume=-35dB")
        self.assertEqual(self.medir("b.wav", palavras([1500]))[1], [])

    def test_fala_seguida_de_outra_nao_acusa(self):
        # a próxima fala começa no mesmo instante (corte do EDL): depois do fim ainda há voz
        voz(os.path.join(self.d, "c.wav"), "anull", fim_tom=3.0)
        n, cortadas = self.medir("c.wav", palavras([1500, 2000]))
        self.assertEqual((n, cortadas), (2, []))

    def test_pausa_no_meio_da_fala_conta(self):
        # a 1ª palavra é cortada seguida de uma pausa de 400 ms; a fala segue depois
        pal = {"fonte": "audio/narracao.wav", "falas": [{"id": "f01", "inicio_ms": 0, "fim_ms": 2400, "palavras": [
            {"texto": "porta", "inicio_ms": 0, "fim_ms": 1000}, {"texto": "aberta", "inicio_ms": 1400, "fim_ms": 2400}]}]}
        voz(os.path.join(self.d, "p.wav"), "anull", dur=3.0, fim_tom=1.0)
        n, cortadas = self.medir("p.wav", pal)
        self.assertEqual(n, 2)   # fim da frase 1 (pausa) e fim da fala
        self.assertEqual([round(c[0], 2) for c in cortadas], [1.0])

    def test_deslocamento_no_mix(self):
        # no mix/vídeo o tempo é o do vídeo: palavras + desloc; o relatório sempre dá o tempo do vídeo
        voz(os.path.join(self.d, "m.wav"), "adelay=2000|2000", dur=5.0)
        n, cortadas = self.medir("m.wav", palavras([1500]), na_voz=False, desloc=2.0)
        self.assertEqual(len(cortadas), 1)
        self.assertAlmostEqual(cortadas[0][0], 3.5, places=2)

    def test_checar_usa_a_voz_e_reserva_no_video(self):
        raiz = os.path.join(self.d, "proj")
        os.makedirs(os.path.join(raiz, "audio"))
        pal = palavras([1500])
        # voz completa, mas o vídeo cortou o fim: a checagem é na voz (fonte) e não acusa
        voz(os.path.join(raiz, "audio", "narracao.wav"), "afade=t=out:st=1.0:d=0.5")
        video = os.path.join(self.d, "v.mp4")
        ff("-f", "lavfi", "-i", "color=c=black:s=64x64:r=10:d=3", "-i", os.path.join(self.d, "proj", "audio", "narracao.wav"), "-shortest", video)
        med, prob = [], []
        qa.checar_fala_cortada(video, raiz, pal, 0.0, [("p01", 0.0, 3.0, [])], med, prob)
        self.assertEqual((prob, med[0]["ok"]), ([], True))
        # sem a voz do projeto, mede no áudio do vídeo (fim abrupto) e acusa com o plano
        os.remove(os.path.join(raiz, "audio", "narracao.wav"))
        voz(os.path.join(self.d, "abrupto.wav"), "anull")
        ff("-f", "lavfi", "-i", "color=c=black:s=64x64:r=10:d=3", "-i", os.path.join(self.d, "abrupto.wav"), "-shortest", video)
        med, prob = [], []
        qa.checar_fala_cortada(video, raiz, pal, 0.0, [("p01", 0.0, 3.0, [])], med, prob)
        self.assertEqual([(p["gravidade"], p["tipo"], p["plano"]) for p in prob], [("ERRO", "fala_cortada", "p01")])
        self.assertFalse(med[0]["ok"])

    def test_sem_voz_isolada_e_sem_corte_achado_nao_e_ok(self):
        # só o mix: não achar corte não prova nada (a trilha cobre o silêncio): "não medido" + aviso, nunca "ok"
        raiz = os.path.join(self.d, "vazio")
        os.makedirs(raiz)
        voz(os.path.join(self.d, "natural.wav"), "afade=t=out:st=1.0:d=0.5")
        video = os.path.join(self.d, "n.mp4")
        ff("-f", "lavfi", "-i", "color=c=black:s=64x64:r=10:d=3", "-i", os.path.join(self.d, "natural.wav"), "-shortest", video)
        med, prob = [], []
        qa.checar_fala_cortada(video, raiz, palavras([1500]), 0.0, [], med, prob)
        self.assertEqual((med[0]["valor"], med[0]["ok"]), ("não medido (sem voz isolada)", None))
        self.assertEqual([(p["gravidade"], p["tipo"]) for p in prob], [("AVISO", "fala_cortada")])

    def test_ler_pcm_em_blocos_de_1_ms(self):
        voz(os.path.join(self.d, "t.wav"), "anull", dur=3.0, fim_tom=1.5)
        acc = qa.ler_pcm(os.path.join(self.d, "t.wav"))
        self.assertEqual(acc.typecode, "d")
        self.assertAlmostEqual(len(acc) / 1000.0, 3.0, places=1)
        self.assertAlmostEqual(qa.nivel_db(acc, 0.5, 1.0), -15, delta=1)
        self.assertEqual(qa.nivel_db(acc, 2.0, 2.5), -100.0)
        self.assertIsNone(qa.ler_pcm(os.path.join(self.d, "nao-existe.wav")))


class RetranscricaoNoFim(unittest.TestCase):
    PAL = {"fonte": "audio/narracao.wav", "falas": [{"id": "f01", "inicio_ms": 0, "fim_ms": 2400, "palavras": [
        {"texto": "Porta", "inicio_ms": 0, "fim_ms": 600}, {"texto": "azul", "inicio_ms": 600, "fim_ms": 900},
        {"texto": "aberta", "inicio_ms": 900, "fim_ms": 1500}, {"texto": "sempre", "inicio_ms": 1500, "fim_ms": 2400}]}]}
    OUVIDAS = [(" Porta", 0), (" azul", 650), (" aberta", 950), (" sempre", 1550)]

    def caps(self, extra=(), sem=()):
        return [{"text": t, "startMs": ms} for t, ms in self.OUVIDAS + list(extra) if t.strip() not in sem]

    def test_palavra_a_mais_depois_do_fim_nao_e_problema(self):
        n, perdidas = qa.palavras_perdidas(self.PAL, self.caps(extra=[(" E aí", 3000), (" Tchau", 3600), (" tchau.", 4200)]), 0.0)
        self.assertEqual((n, perdidas), (4, []))

    def test_palavra_faltando_continua_sendo(self):
        n, perdidas = qa.palavras_perdidas(self.PAL, self.caps(extra=[(" Tchau", 3000)], sem=("sempre",)), 0.0)
        self.assertEqual([txt for _, txt in perdidas], ["sempre"])


@unittest.skipUnless(FFMPEG, "sem ffmpeg")
class VersaoSemLegenda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        cls.banda = "drawbox=x=0:y=ih*0.55:w=iw:h=ih*0.2:color=black@0.8:t=fill"   # a faixa da legenda (meio da tela)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d, True)

    def video(self, nome, vf, dur=12):
        p = os.path.join(self.d, nome)
        ff("-f", "lavfi", "-i", "testsrc2=s=216x384:r=10:d=%g" % dur, "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", p)
        return p

    def erros(self, com, sem):
        return entrega.erros_sem_legenda(com, qa.sondar(com), sem, qa.sondar(sem), os.path.basename(sem))

    def test_iguais_e_so_a_legenda_muda(self):
        com = self.video("com.mp4", self.banda + ",drawbox=x=20:y=ih*0.6:w=iw-40:h=30:color=white:t=fill")
        self.assertEqual(self.erros(com, self.video("sem1.mp4", "null")), [])
        self.assertEqual(self.erros(com, self.video("igual.mp4", self.banda + ",drawbox=x=20:y=ih*0.6:w=iw-40:h=30:color=white:t=fill")), [])

    def test_fundo_diferente_nos_primeiros_10_s(self):
        com = self.video("com2.mp4", self.banda)
        sem = self.video("sem2.mp4", "drawbox=x=0:y=0:w=iw:h=ih*0.3:color=black:t=fill:enable='lt(t,10)'")
        e = self.erros(com, sem)
        self.assertEqual(len(e), 1)
        self.assertIn("o fundo da versão sem legenda difere da versão com legenda em t=0:00.0 a 0:09.0", e[0])
        self.assertEqual([t for t, _, _ in entrega.fundo_diferente(com, sem)], list(range(10)))

    def test_fundo_diferente_na_base_e_pego(self):
        # a faixa escura atrás da legenda cobre a base: sumir só na versão sem legenda tem de acusar
        com = self.video("com4.mp4", "drawbox=x=0:y=ih*0.85:w=iw:h=ih*0.15:color=black:t=fill")
        sem = self.video("sem4.mp4", "null")
        e = self.erros(com, sem)
        self.assertEqual(len(e), 1)
        self.assertIn("faixa de base", e[0])

    def test_legenda_alta_ou_componente_no_meio_nao_acusa(self):
        # legenda alta ou elemento próprio entre 15% e 70% da altura (fora das duas faixas comparadas) não é fundo diferente
        com = self.video("com5.mp4", "drawbox=x=0:y=ih*0.15:w=iw:h=ih*0.25:color=white:t=fill,drawbox=x=0:y=ih*0.5:w=iw:h=ih*0.2:color=black:t=fill")
        self.assertEqual(self.erros(com, self.video("sem5.mp4", "null")), [])

    def test_ffmpeg_sem_ler_e_erro(self):
        com = self.video("com6.mp4", "null")
        ruim = os.path.join(self.d, "lixo.mp4")
        with open(ruim, "wb") as f:
            f.write(b"nao e video")
        self.assertIsNone(entrega.fundo_diferente(com, ruim))
        info = qa.sondar(com)
        e = entrega.erros_sem_legenda(com, info, ruim, dict(info), "lixo.mp4")
        self.assertEqual(len(e), 1)
        self.assertIn("não consegui comparar", e[0])

    def test_duracao_diferente_e_erro(self):
        com = self.video("com3.mp4", "null", dur=12)
        sem = self.video("sem3.mp4", "null", dur=8)
        e = self.erros(com, sem)
        self.assertEqual(len(e), 1)
        self.assertIn("não bate com a final", e[0])


class NomeFinal(unittest.TestCase):
    def test_slug_igual_ao_do_montar_hf(self):
        self.assertEqual(entrega.slug("Meu Vídeo Ação 2"), "meu-video-acao-2")
        self.assertEqual(entrega.slug("  --Reels_"), "reels")
        self.assertEqual(entrega.slug(""), "video")

    def test_proximo_nome_casa_com_nome_final(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        n1 = entrega.proximo_nome(d, "Meu Vídeo", "Reels")
        self.assertRegex(os.path.basename(n1), qa.NOME_FINAL)
        self.assertTrue(n1.endswith("_meu-video_reels_v01.mp4"))
        os.makedirs(os.path.join(d, "saidas"))
        with open(n1, "w"):
            pass
        self.assertTrue(entrega.proximo_nome(d, "Meu Vídeo", "Reels").endswith("_v02.mp4"))


class RegistroNoEstudio(unittest.TestCase):
    """O registro vai ao estúdio real (estudio.py) com ESTUDIO_DIR apontando para uma pasta temporária."""
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        self.antigo = os.environ.get("ESTUDIO_DIR")
        os.environ["ESTUDIO_DIR"] = os.path.join(self.d, "estudio")
        self.addCleanup(self.restaurar)
        self.video = os.path.join(self.d, "2026-01-02_projeto_reels_v01.mp4")

    def restaurar(self):
        os.environ.pop("ESTUDIO_DIR", None)
        if self.antigo is not None:
            os.environ["ESTUDIO_DIR"] = self.antigo

    def historico(self):
        arqs = [os.path.join(dp, f) for dp, _, fs in os.walk(os.environ["ESTUDIO_DIR"]) for f in fs if f == "historico.md"]
        out = ""
        for a in arqs:
            with open(a, encoding="utf-8") as f:
                out += f.read()
        return out

    def test_registra_formato_e_caminho(self):
        ok, msg = entrega.registrar_estudio(self.video, "reels")
        self.assertTrue(ok, msg)
        self.assertIn("[entregue] video reels %s" % os.path.abspath(self.video), self.historico())

    def test_so_a_primeira_entrega_do_projeto_e_reentrega_nao_duplica(self):
        l1, av1 = entrega.linha_estudio("", "v01", self.video, "reels")
        self.assertEqual((l1, av1), ("- " + entrega.ESTUDIO_OK, None))
        sec1 = "## v01 — 2026-01-02\n\n- Arquivo: x\n%s\n- Pendente: nada\n\n" % l1
        # reentrega da mesma versão: mantém a linha, não registra
        self.assertEqual(entrega.linha_estudio(sec1, "v01", self.video, "reels")[0], "- " + entrega.ESTUDIO_OK)
        # v02 do mesmo projeto: não registra de novo
        l2, av2 = entrega.linha_estudio(sec1, "v02", self.video.replace("_v01", "_v02"), "reels")
        self.assertIn("já registrado na v01", l2)
        self.assertNotIn(entrega.ESTUDIO_OK, l2)
        sec2 = "## v02 — 2026-01-03\n\n%s\n\n" % l2
        self.assertIn("já registrado na v01", entrega.linha_estudio(sec2 + sec1, "v02", self.video, "reels")[0])
        self.assertEqual(self.historico().count("[entregue]"), 1)

    def test_falha_vira_aviso_e_tenta_de_novo_na_proxima(self):
        antiga = qa.SKILLS
        qa.SKILLS = os.path.join(self.d, "sem-estudio")
        try:
            linha, aviso = entrega.linha_estudio("", "v01", self.video, "reels")
        finally:
            qa.SKILLS = antiga
        self.assertIn("NÃO registrada", linha)
        self.assertIn("estudio.py entregue", aviso)
        self.assertEqual(self.historico(), "")
        sec = "## v01 — 2026-01-02\n\n%s\n\n" % linha
        self.assertEqual(entrega.linha_estudio(sec, "v01", self.video, "reels")[0], "- " + entrega.ESTUDIO_OK)


if __name__ == "__main__":
    unittest.main(verbosity=2)
