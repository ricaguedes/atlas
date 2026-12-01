#!/usr/bin/env python3
"""Testes dos cortes por transcrição: notas faladas, fala engolida, hesitação, escolha do take, 1º corte automático.
Transcrições (Caption[]) e silencios.json sintéticos, sem rede: python3 test_cortes.py
Os projetos de cada caso ficam em _testes/video-editar/cortes-sinteticos/ (ou em pasta temporária fora do repositório)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import _cortes as C
import montar_edl as M
import transcrever as T

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parents[2] / "_testes" / "video-editar" / "cortes-sinteticos"
if not BASE.parent.is_dir():
    BASE = Path(tempfile.mkdtemp(prefix="cortes-sinteticos-"))
VICIOS = set("ahn,hum,hmm,uhm,eh,éé,ééé,ãh,hã,é".split(","))


def cena(*partes, fim=600):
    """int = silêncio (ms); str = fala (300 ms por palavra). Devolve (caps, silêncios, duração)."""
    caps, sils, t = [], [], 0
    for p in partes:
        if isinstance(p, int):
            sils.append((t, t + p))
            t += p
            continue
        for w in p.split():
            caps.append({"text": " " + w, "startMs": t, "endMs": t + 300, "timestampMs": None, "confidence": 0.95})
            t += 300
    sils.append((t, t + fim))
    return caps, sils, t + fim


def pals(*partes):
    caps, sils, dur = cena(*partes)
    return C.palavras(caps), sils, dur


def projeto(caso, partes, com_midia=False, sem=None):
    """Projeto sintético em BASE/<caso>; `sem(c)` verdadeiro tira a palavra da transcrição (simula fala engolida)."""
    caps, sils, dur = cena(*partes)
    caps = [c for c in caps if not (sem and sem(c))]
    d = BASE / caso
    shutil.rmtree(d, ignore_errors=True)
    for sub in ("_organizacao/transcricoes", "_organizacao/silencios", "plano", "brutos/video"):
        (d / sub).mkdir(parents=True)
    (d / "_organizacao/transcricoes/x.json").write_text(json.dumps(caps))
    (d / "_organizacao/silencios/x.json").write_text(json.dumps(
        {"duracao_ms": dur, "silencios": [{"inicio_ms": a, "fim_ms": b, "duracao_ms": b - a} for a, b in sils]}))
    if com_midia:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "%.3f" % (dur / 1000.0),
                        "-c:a", "aac", str(d / "brutos/video/x.mp4")], check=True)
    return d, dur


def propor(d):
    r = subprocess.run([sys.executable, str(AQUI / "propor_cortes.py"), str(d / "_organizacao/transcricoes/x.json"), "--silencios",
                        str(d / "_organizacao/silencios/x.json")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads((d / "plano/cortes-proposta-x.json").read_text())


def por_tipo(prop, tipo):
    return [c for c in prop["candidatos"] if c["tipo"] == tipo]


class Notas(unittest.TestCase):
    def test_expressoes_com_variacao_do_asr(self):
        for abre, fecha in (("nota de edição", "fim da nota"), ("nota de edicao", "fim de nota"), ("Nota pro editor,", "fim da nota."),
                            ("nota para o editor", "fim da nota de edição"), ("notas de edição", "final da nota")):
            p, sils, _ = pals("Olá pessoal.", 700, "%s usa esse take %s" % (abre, fecha), 700, "Vamos lá")
            n = C.achar_notas(p, sils)
            self.assertEqual(len(n), 1, abre)
            self.assertEqual(n[0]["texto"], "usa esse take", abre)
            self.assertEqual(n[0]["confianca"], "alta")
            self.assertEqual(n[0]["ini"], p[2]["ini"])
            self.assertEqual(n[0]["fim"], [w for w in p if w["t"] not in ("Vamos", "lá")][-1]["fim"])  # inclui o fechamento

    def test_nota_vira_corte_de_risco_baixo_e_instrucao_na_lista(self):
        d, _ = projeto("nota_fechada", ["Olá pessoal.", 700, "nota de edição aqui entra um zoom fim da nota", 700, "Vamos começar hoje."])
        prop = propor(d)
        n = prop["notas"][0]
        self.assertEqual((n["etapa"], n["texto"], n["confianca"]), ("camera", "aqui entra um zoom", "alta"))
        self.assertEqual(n["inicio_ms"], 2 * 300 + 700)
        c = [x for x in prop["candidatos"] if x["id"] == n["candidato"]][0]
        self.assertEqual((c["tipo"], c["risco"]), ("nota", "baixo"))
        self.assertLessEqual(c["inicio_ms"], n["inicio_ms"])                     # expressão de abertura entra no corte
        self.assertGreaterEqual(c["fim_ms"], n["inicio_ms"] + 10 * 300)          # e a de fechamento também (10 palavras)
        self.assertFalse([m for m in prop["marcadores"] if m["tipo"] == "nota"])  # confiança alta e entendida: sem marcador

    def test_sem_fechamento_termina_na_pausa_com_confianca_baixa(self):
        p, sils, _ = pals("Olá.", 700, "nota de edição coloca um zoom aqui", 1200, "Continuando a fala normal")
        n = C.achar_notas(p, sils)
        self.assertEqual((n[0]["texto"], n[0]["confianca"]), ("coloca um zoom aqui", "baixa"))
        self.assertEqual(n[0]["fim"], p[7]["fim"])                               # última palavra antes da pausa de 1,2 s
        d, _ = projeto("nota_aberta", ["Olá.", 700, "nota de edição coloca um zoom aqui", 1200, "Continuando a fala normal"])
        prop = propor(d)
        self.assertEqual([m["tipo"] for m in prop["marcadores"] if m["tipo"] == "nota"], ["nota"])
        self.assertEqual([c["risco"] for c in prop["candidatos"] if c["tipo"] == "nota"], ["alto"])  # na dúvida não corta sozinho

    def test_nota_nao_entendida_vira_marcador(self):
        d, _ = projeto("nota_outra", ["Oi.", 700, "nota de edição lembrar de falar com o fornecedor fim da nota", 700, "Seguimos com o assunto."])
        prop = propor(d)
        self.assertEqual(prop["notas"][0]["etapa"], "outra")
        self.assertEqual(len([m for m in prop["marcadores"] if m["tipo"] == "nota"]), 1)
        self.assertEqual([c["risco"] for c in prop["candidatos"] if c["tipo"] == "nota"], ["alto"])

    def test_nota_que_escolhe_take_vence_a_refacao(self):
        take = "Hoje vou mostrar as três peças novas da coleção."
        d, _ = projeto("nota_take", [take, 700, "nota de edição usa esse take fim da nota", 700, take])  # sem nota, o último ficaria
        prop = propor(d)
        self.assertEqual(prop["notas"][0]["etapa"], "cortes")
        ref = por_tipo(prop, "refacao")
        self.assertEqual(len(ref), 1)
        self.assertEqual(ref[0]["risco"], "baixo")                               # nota manda: sem dúvida de take
        self.assertIn("nota de edição escolhe este take", ref[0]["motivo"])
        self.assertGreater(ref[0]["inicio_ms"], 17 * 300)                        # cortou o 2º take, não o 1º
        self.assertFalse([m for m in prop["marcadores"] if m["tipo"] == "duvida-take"])

    def test_palavras_da_nota_nao_viram_vicio_nem_repeticao(self):
        d, _ = projeto("nota_limpa", ["Olá.", 700, "nota de edição ahn ahn zoom fim da nota", 700, "Vamos."])
        prop = propor(d)
        self.assertEqual(por_tipo(prop, "vicio") + por_tipo(prop, "repeticao"), [])


class FalaEngolida(unittest.TestCase):
    def test_som_sem_palavra_acima_de_800_ms(self):
        # seis palavras (0-1800 ms) + silêncio; tira "três quatro cinco": 900 ms sem palavra, 800 ms depois da tolerância
        caps, sils, dur = cena("um dois três", "quatro cinco seis", 500)
        sem_meio = [c for c in caps if not 600 <= c["startMs"] < 1500]
        e = C.engolidos(C.palavras(sem_meio), sils, dur)
        self.assertEqual(len(e), 1)
        self.assertEqual(e[0], (650, 1450))                                                       # tolerância de 50 ms nas palavras
        self.assertEqual(C.engolidos(C.palavras(sem_meio), sils, dur, min_ms=2000), [])           # limiar configurável
        self.assertEqual(C.engolidos(C.palavras(sem_meio), [], dur), [])                         # sem silêncios não dá para saber

    def test_trecho_curto_nao_alerta(self):
        caps, sils, dur = cena("um dois três quatro cinco", 500)
        sem = [c for c in caps if c["text"].strip() != "três"]                                   # buraco de 300 ms (+ tolerância)
        self.assertEqual(C.engolidos(C.palavras(sem), sils, dur), [])

    def test_alerta_com_comando_de_retranscricao(self):
        d, _ = projeto("engolida", ["Olá pessoal.", 600, "trecho perdido pelo asr pulou tudo isso aqui", 600, "Voltamos agora."],
                       sem=lambda c: 1500 <= c["startMs"] < 3900)                                  # tira ~8 palavras (2,4 s)
        al = [m for m in propor(d)["marcadores"] if m["tipo"] == "alerta"]
        self.assertEqual(len(al), 1)
        self.assertIn("transcrever.py", al[0]["comando"])
        self.assertIn("--trecho", al[0]["comando"])
        self.assertNotIn("glossario", al[0]["comando"])                                           # retranscreve SEM glossário

    def test_refacao_avisa_quando_ha_fala_sem_transcricao_no_trecho(self):
        # take abandonado, uma frase que o ASR engoliu (som sem palavra) e o take completo
        d, _ = projeto("refacao_engolida", ["Olá.", 600, "Eu quero mostrar como", 600, "uma frase que o asr engoliu inteira agora", 600,
                                            "Eu quero mostrar como escolher as peças.", 600],
                       sem=lambda c: 2700 <= c["startMs"] < 5200)
        prop = propor(d)
        ref = por_tipo(prop, "refacao")
        self.assertEqual(len(ref), 1, prop)
        self.assertEqual(ref[0]["risco"], "alto")
        self.assertIn("retranscreva", ref[0]["motivo"])
        self.assertTrue([m for m in prop["marcadores"] if m["tipo"] == "alerta"])


class Hesitacao(unittest.TestCase):
    def test_vicio_so_sai_isolado_por_silencio(self):
        d, _ = projeto("vicios", ["Olá pessoal.", 700, "ahn", 700, "Hoje vamos falar de ahn peças novas.", 700, "Obrigada."])
        prop = propor(d)
        vic = por_tipo(prop, "vicio")
        self.assertEqual(len(vic), 1)                                                             # só o "ahn" isolado
        self.assertEqual((vic[0]["risco"], vic[0]["trecho"]), ("baixo", "ahn"))
        col = [m for m in prop["marcadores"] if m["tipo"] == "hesitacao"]
        self.assertEqual(len(col), 1)                                                             # o colado fica e vira marcador
        self.assertIsNone(col[0]["candidato"])
        self.assertGreater(col[0]["ms"], vic[0]["fim_ms"])

    def test_e_curto_nao_e_vicio(self):
        d, _ = projeto("e_curto", ["Olá.", 700, "é", 700, "Seguimos."])                           # "é" de 300 ms < 350: palavra normal
        self.assertEqual(por_tipo(propor(d), "vicio"), [])

    def test_vicio_isolado_sem_silencios_usa_vao_entre_palavras(self):
        p = [{"t": "Olá", "ini": 0, "fim": 300, "conf": 1}, {"t": "ahn", "ini": 900, "fim": 1200, "conf": 1},
             {"t": "bom", "ini": 1800, "fim": 2100, "conf": 1}, {"t": "dia", "ini": 2150, "fim": 2400, "conf": 1},
             {"t": "hum", "ini": 2450, "fim": 2700, "conf": 1}]
        self.assertTrue(C.vicio_isolado(p, 1, []))
        self.assertFalse(C.vicio_isolado(p, 4, []))


class EscolhaDoTake(unittest.TestCase):
    def frases(self, *textos):
        p, sils, _ = pals(*sum(([t, 700] for t in textos), []))
        return C.frases(p, sils)

    def escolher(self, *textos, pedido=None):
        fr = self.frases(*textos)
        return C.escolher_take(list(range(len(fr))), fr, VICIOS, pedido)

    A = "Hoje vou mostrar as três peças novas da coleção."

    def test_ultimo_take_completo(self):
        k, motivo, outro = self.escolher(self.A, self.A)
        self.assertEqual(k, 1)
        self.assertTrue(outro)                                                                    # dois takes bons: o outro vira marcador

    def test_ultimo_tropecou_fica_o_anterior_limpo(self):
        k, motivo, outro = self.escolher(self.A, "Hoje vou mostrar as ahn três peças novas da coleção.")
        self.assertEqual(k, 0)
        self.assertIn("tropeçou", motivo)
        k, _, _ = self.escolher(self.A, "Hoje vou vou mostrar as três peças novas da coleção.")   # palavra repetida
        self.assertEqual(k, 0)
        k, _, _ = self.escolher(self.A, "Hoje vou mostrar Hoje vou mostrar as três peças novas da coleção.")   # recomeço dentro
        self.assertEqual(k, 0)

    def test_ultimo_abandonado_nao_conta_como_completo(self):
        k, _, outro = self.escolher(self.A, "Hoje vou mostrar as")
        self.assertEqual(k, 0)
        self.assertFalse(outro)

    def test_so_o_primeiro_abandonado_fica_o_ultimo(self):
        self.assertEqual(self.escolher("Hoje vou mostrar", self.A)[0], 1)

    def test_nota_vence(self):
        self.assertEqual(self.escolher(self.A, self.A, pedido=("anterior", 0))[0], 0)
        self.assertEqual(self.escolher(self.A, self.A, pedido=("descartar", 1))[0], 0)
        k, motivo, _ = self.escolher(self.A, "Hoje vou mostrar as ahn três peças novas da coleção.", pedido=("ultimo", 0))
        self.assertEqual(k, 1)                                                                    # a nota manda, mesmo tropeçado
        self.assertIn("nota", motivo)

    def test_refacao_sem_nota_fica_marcada_com_risco_alto(self):
        d, _ = projeto("refacao_marcada", [self.A, 700, "Hoje vou mostrar as ahn três peças novas da coleção."])
        prop = propor(d)
        ref = por_tipo(prop, "refacao")
        self.assertEqual((len(ref), ref[0]["risco"]), (1, "alto"))
        self.assertGreaterEqual(ref[0]["inicio_ms"], 8 * 300)                                     # cortou o 2º (tropeçou); o 1º fica
        self.assertEqual([m["tipo"] for m in prop["marcadores"] if m["candidato"] == ref[0]["id"]], ["duvida-take"])


class PrimeiroCorteAutomatico(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg"), "sem ffmpeg")
    def test_auto_aplica_baixo_marca_alto_e_relata(self):
        a = "Hoje vou mostrar as três peças novas da coleção."
        d, _ = projeto("auto", [1500, "Olá pessoal.", 1000, a, 700, "Hoje vou mostrar as ahn três peças novas da coleção.", 700,
                                "Fim e tchau."], com_midia=True)
        prop = propor(d)
        baixo = [c["id"] for c in prop["candidatos"] if c["risco"] == "baixo"]
        alto = [c["id"] for c in prop["candidatos"] if c["risco"] != "baixo"]
        self.assertTrue(baixo and alto)

        def montar(*extra):
            r = subprocess.run([sys.executable, str(AQUI / "montar_edl.py"), str(d), "--fonte", "brutos/video/x.mp4", *extra],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            return r.stdout, json.loads((d / "plano/edl.json").read_text())
        out, edl = montar("--auto")
        ids = {c["id"] for c in edl["cortes"]}
        self.assertTrue(ids <= set(baixo) and ids)                                                # nada de risco alto
        self.assertIn("Marcado para você decidir", out)
        self.assertIn("duvida-take", out)
        self.assertIn("--aprovar " + alto[0], out)
        out2, edl2 = montar("--auto", "--aprovar", alto[0])                                        # o usuário aceita o marcado
        self.assertLess(edl2["duracao_ms"], edl["duracao_ms"])
        self.assertIn("já cortado", out2)
        out3, edl3 = montar("--aprovar", baixo[0])                                                 # modo lista: só o que foi aprovado
        self.assertEqual([c["id"] for c in edl3["cortes"]], [baixo[0]])
        self.assertGreaterEqual(edl3["duracao_ms"], edl["duracao_ms"] - 1)
        # 2 fontes: refazer a 1ª troca só os trechos dela, no mesmo lugar, e guarda o EDL anterior
        for sub, ext in (("brutos/video", ".mp4"), ("_organizacao/transcricoes", ".json"), ("_organizacao/silencios", ".json")):
            shutil.copy(d / sub / ("x" + ext), d / sub / ("x2" + ext))
        montar("--auto")
        r = subprocess.run([sys.executable, str(AQUI / "montar_edl.py"), str(d), "--fonte", "brutos/video/x2.mp4", "--usar", "1.0-2.0",
                            "--acrescentar"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        antes = json.loads((d / "plano/edl.json").read_text())
        _, depois = montar("--auto", "--aprovar", alto[0])                                         # refaz a 1ª fonte
        self.assertEqual(sorted(depois["fontes"]), sorted(antes["fontes"]))                        # a 2ª fonte ficou
        self.assertEqual(depois["trechos"][-1]["fonte"], antes["trechos"][-1]["fonte"])           # e continua no fim
        self.assertLess(depois["duracao_ms"], antes["duracao_ms"])
        self.assertTrue((d / "plano/edl.json.bak").exists())

    def test_tempo_no_video_final(self):
        trechos = [{"inicio_ms": 0, "fim_ms": 1000}, {"inicio_ms": 3000, "fim_ms": 5000}]
        self.assertEqual(M.para_final(500, trechos, 0), (500, False))
        self.assertEqual(M.para_final(4000, trechos, 0), (2000, False))                           # 1000 + (4000-3000)
        self.assertEqual(M.para_final(2000, trechos, 0), (1000, True))                            # caiu num corte: devolve a emenda
        self.assertEqual(M.para_final(500, trechos, 7000), (7500, False))                         # 2ª fonte soma as anteriores


class RetranscreverTrecho(unittest.TestCase):
    def cap(self, t, a, b):
        return {"text": " " + t, "startMs": a, "endMs": b, "timestampMs": a, "confidence": 0.9}

    def test_mescla_com_tempos_deslocados(self):
        fonte = [self.cap("antes", 100, 400), self.cap("lixo", 5100, 5300), self.cap("depois", 9000, 9400)]
        novas = [self.cap("take", 200, 500), self.cap("perdido", 600, 1100), self.cap("", 1200, 1300)]   # tempos relativos ao trecho
        r = T.mesclar_trecho(fonte, novas, 5000, 8000)
        self.assertEqual([c["text"].strip() for c in r], ["antes", "take", "perdido", "depois"])        # palavra da faixa sai, vazia não entra
        self.assertEqual((r[1]["startMs"], r[1]["endMs"], r[1]["timestampMs"]), (5200, 5500, 5200))
        self.assertEqual(r[0]["startMs"], 100)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("node"), "sem ffmpeg/node")
    def test_fluxo_completo_com_whisper_de_mentira(self):
        """ffmpeg extrai o trecho de verdade; o whisper.mjs é um stub que registra os argumentos e devolve palavras do trecho."""
        d, _ = projeto("retranscrever", ["Olá pessoal.", 600, "depois do buraco aqui", 600], com_midia=True)
        stub = d / "whisper-stub.mjs"
        stub.write_text("import {writeFileSync} from 'node:fs'; const a = process.argv; "
                        "writeFileSync(a[a.indexOf('--saida') + 1], JSON.stringify([{text: ' perdido', startMs: 100, endMs: 600, timestampMs: 100, "
                        "confidence: 0.8}])); writeFileSync(a[a.indexOf('--saida') + 1] + '.args', a.join(' '));")
        antigo, T.WHISPER = T.WHISPER, str(stub)
        try:
            T.retranscrever_trecho(str(d), str(d / "brutos/video/x.mp4"), "1.5-2.5", "small", False)
        finally:
            T.WHISPER = antigo
        fonte = d / "_organizacao/transcricoes/x.json"
        textos = [(c["text"].strip(), c["startMs"]) for c in json.loads(fonte.read_text())]
        self.assertIn(("perdido", 1600), textos)                                                   # 1500 + 100
        self.assertTrue((d / "_organizacao/transcricoes/x.json.bak").exists())
        args = (d / "_organizacao/transcricoes/x.trecho-1500-2500.json.args").read_text()
        self.assertNotIn("--glossario", args)                                                      # de propósito, sem glossário
        self.assertIn("--forcar", args)

    def test_trecho_invalido(self):
        self.assertEqual(T.faixa_ms("12.3-15.8"), (12300, 15800))
        with self.assertRaises(SystemExit):
            T.faixa_ms("15-12")


if __name__ == "__main__":
    unittest.main(verbosity=2)
