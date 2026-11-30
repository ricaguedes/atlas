#!/usr/bin/env python3
"""Testes do estudio.py. Rodar: python3 -m unittest -v test_estudio (nesta pasta).
Usa sempre uma pasta temporária via ESTUDIO_DIR; nunca toca ~/.config/estudio."""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

import estudio as E


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "estudio"
        self._env = {k: os.environ.get(k) for k in ("ESTUDIO_DIR", "ESTUDIO_HOJE")}
        os.environ["ESTUDIO_DIR"] = str(self.dir)
        os.environ["ESTUDIO_HOJE"] = "2026-11-30"
        self.assertNotEqual(E.raiz(), Path.home() / ".config" / "estudio")

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def run_cmd(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = E.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_cmd(*args)
        self.assertEqual(code, 0, err)
        return out

    def falha(self, *args):
        code, out, err = self.run_cmd(*args)
        self.assertEqual(code, 1, out)
        return err


class TestPreferencias(Base):
    def test_mesma_chave_substitui(self):
        self.ok("aprender", "eu", "video.transicoes", "cortes secos")
        self.ok("aprender", "eu", "video.transicoes", "fade")
        linhas = [l for l in (self.dir / "eu.md").read_text().splitlines() if l.startswith("- ")]
        self.assertEqual(linhas, ["- video.transicoes: fade  (2026-11-30)"])

    def test_formato_data_e_bak(self):
        self.ok("aprender", "eu", "video.cta", "chame no WhatsApp")
        eu = self.dir / "eu.md"
        self.assertIn("- video.cta: chame no WhatsApp  (2026-11-30)", eu.read_text())
        self.assertFalse((self.dir / "eu.md.bak").exists())
        antes = eu.read_text()
        self.ok("aprender", "eu", "video.cta", "mande e-mail")
        self.assertEqual((self.dir / "eu.md.bak").read_text(), antes)

    def test_valor_igual_nao_regrava(self):
        self.ok("aprender", "eu", "a.b", "x")
        out = self.ok("aprender", "eu", "a.b", "x")
        self.assertIn("Nada mudou", out)
        self.assertFalse((self.dir / "eu.md.bak").exists())

    def test_rejeita_segredo(self):
        for v in ("token: abcdef123456", "minha senha é Abc12345", "sk-" + "abcdefghijklmnop1234",
                  "AIzaSyA1234567890abcdefghijk", "ghp_abcdefghijklmnopqrstuvwx",
                  "A1b2C3d4E5f6G7h8" "I9j0K1l2M3n4O5p6Q7"):
            err = self.falha("aprender", "eu", "x.y", v)
            self.assertIn("segredo", err)
        self.assertFalse((self.dir / "eu.md").exists())
        self.falha("aprender", "eu", "conta.senha", "qualquer")

    def test_valor_normal_nao_e_segredo(self):
        self.ok("aprender", "eu", "visual.cores", "#ff0000 e #ffffff, fonte Inter")
        self.ok("aprender", "eu", "web.slug", "campanha-dia-das-maes-2027-promocao-especial")
        self.ok("aprender", "eu", "video.tokens", "usar design tokens do projeto")

    def test_esquecer_e_nivel(self):
        self.ok("aprender", "eu", "a.b", "1")
        self.ok("aprender", "cliente", "a.b", "2")
        self.ok("esquecer", "a.b", "--nivel", "eu")
        self.assertNotIn("a.b", (self.dir / "eu.md").read_text())
        self.assertIn("a.b", (self.dir / "clientes/eu-mesmo/preferencias.md").read_text())
        self.ok("esquecer", "a.b")
        self.falha("esquecer", "a.b")

    def test_limites_e_compactar(self):
        for i in range(45):
            self.ok("aprender", "eu", "k.c%02d" % i, "valor")
        out = self.ok("aprender", "eu", "k.extra", "valor")
        self.assertIn("AVISO", out)
        code, out, _ = self.run_cmd("checar")
        self.assertEqual(code, 1)
        self.assertIn("acima de", out)
        out = self.ok("compactar")
        self.assertIn("AVISO", out)

    def test_compactar_deduplica(self):
        self.ok("aprender", "eu", "a.b", "novo")
        p = self.dir / "eu.md"
        p.write_text(p.read_text() + "- a.b: velho  (2025-01-01)\n\n\n- c.d: 1  (2026-01-01)\n")
        self.ok("compactar")
        txt = p.read_text()
        self.assertEqual(txt.count("- a.b:"), 1)
        self.assertIn("novo", txt)
        self.assertNotIn("\n\n\n", txt)

    def test_checar_formato(self):
        self.ok("aprender", "eu", "a.b", "x")
        self.ok("checar")
        p = self.dir / "eu.md"
        p.write_text(p.read_text() + "- sem data aqui\n- a.b: repetida  (2026-01-01)\n")
        code, out, _ = self.run_cmd("checar")
        self.assertEqual(code, 1)
        self.assertIn("fora do formato", out)
        self.assertIn("chave repetida", out)

    def test_chave_invalida(self):
        self.falha("aprender", "eu", "../x", "v")
        self.ok("aprender", "eu", "Vídeo.Cortes", "secos")
        self.assertIn("video.cortes", (self.dir / "eu.md").read_text())


class TestCandidatas(Base):
    def pref(self):
        return [l for l in E.ler(self.dir / "eu.md").splitlines() if l.startswith("- ")]

    def test_promove_so_na_2a_entrega_igual(self):
        out = self.ok("aprender", "eu", "video.transicoes", "cortes secos", "--candidata")
        self.assertIn("ainda não vale", out)
        self.assertEqual(self.pref(), [])
        self.assertIn("candidatas: 1", self.ok("mostrar"))
        out = self.ok("aprender", "eu", "video.transicoes", "cortes secos", "--candidata")
        self.assertIn("nesta entrega", out)  # mesma entrega não conta duas vezes
        self.assertEqual(self.pref(), [])
        self.ok("entregue", "video reels v01")
        out = self.ok("aprender", "eu", "video.transicoes", "cortes secos", "--candidata")
        self.assertIn("2ª entrega", out)
        self.assertEqual(self.pref(), ["- video.transicoes: cortes secos  (2026-11-30)"])
        self.assertEqual(E.ler_candidatas(), [])
        self.assertIn("Já é preferência", self.ok("aprender", "eu", "video.transicoes", "cortes secos", "--candidata"))

    def test_valor_diferente_reinicia(self):
        self.ok("aprender", "cliente", "video.cta", "WhatsApp", "--candidata")
        self.ok("entregue", "video 1")
        out = self.ok("aprender", "cliente", "video.cta", "Instagram", "--candidata")
        self.assertIn("trocou", out)
        self.ok("entregue", "video 2")
        self.ok("aprender", "cliente", "video.cta", "Instagram", "--candidata")
        prefs = E.ler(self.dir / "clientes/eu-mesmo/preferencias.md")
        self.assertIn("- video.cta: Instagram", prefs)
        self.assertNotIn("WhatsApp", prefs)

    def test_explicito_grava_na_hora_e_esquecer_limpa(self):
        self.ok("aprender", "eu", "a.b", "x", "--candidata")
        self.ok("aprender", "eu", "a.b", "y")  # "sempre y": grava na hora e descarta a candidata
        self.assertEqual(self.pref(), ["- a.b: y  (2026-11-30)"])
        self.assertEqual(E.ler_candidatas(), [])
        self.ok("aprender", "eu", "c.d", "z", "--candidata")
        self.assertIn("candidatas", self.ok("esquecer", "c.d"))
        self.assertEqual(E.ler_candidatas(), [])
        self.falha("aprender", "eu", "e.f", "token: abcdef123456", "--candidata")
        self.ok("checar")


class TestClienteTemporada(Base):
    def test_peca_do_cliente(self):
        self.ok("cliente", "criar", "padaria-x", "--usar")
        arq = self.dir / "abertura.mp4"; arq.write_bytes(b"x")
        self.ok("cliente", "peca", "padaria-x", str(arq), "abertura de 2 s dos reels")
        self.ok("cliente", "peca", "padaria-x", str(arq), "abertura de 1,5 s")
        out = self.ok("mostrar")
        self.assertIn("Peças aprovadas do cliente", out)
        self.assertIn("pecas/abertura.mp4: abertura de 1,5 s", out)
        self.assertEqual(out.count("pecas/abertura.mp4"), 1)

    def test_mostrar_lista_skills_extras(self):
        self.assertNotIn("Skills extras", self.ok("mostrar"))
        (self.dir / "skills.md").write_text("# Skills extras\n- resumo-reuniao: anotações de reunião viram ata com tarefas\n", encoding="utf-8")
        out = self.ok("mostrar")
        self.assertIn("Skills extras do usuário", out)
        self.assertIn("- resumo-reuniao:", out)

    def test_mostrar_ignora_molde_nao_preenchido(self):
        self.ok("mostrar")
        p = self.dir / "clientes/eu-mesmo/marca.md"
        p.write_text(p.read_text() + "- cores: primaria #…, fundo #…, texto #…\n- fontes: titulo …, texto …\n"
                     "- raio: (ex.: 12px)\n- cta: Chame no WhatsApp…\n")
        out = self.ok("mostrar")
        self.assertNotIn("…,", out)
        self.assertNotIn("12px", out)
        self.assertIn("Chame no WhatsApp…", out)  # reticências de verdade continuam
        self.assertNotIn("Preencha com", out)  # comentário do modelo não vira dado


    def test_eu_mesmo_automatico(self):
        out = self.ok("mostrar")
        self.assertIn("eu-mesmo", out)
        self.assertEqual((self.dir / "ativo.txt").read_text().strip(), "eu-mesmo")
        self.assertTrue((self.dir / "clientes/eu-mesmo/marca.md").exists())
        self.assertEqual(self.run_cmd("cliente", "listar")[1].count("\n"), 1)

    def test_slug_sem_acento_e_usar(self):
        self.ok("cliente", "criar", "Padaria São João", "--usar")
        self.assertTrue((self.dir / "clientes/padaria-sao-joao/marca.md").exists())
        self.assertEqual((self.dir / "ativo.txt").read_text().strip(), "padaria-sao-joao")
        self.assertIn("Padaria São João", (self.dir / "clientes/padaria-sao-joao/marca.md").read_text())
        self.falha("cliente", "usar", "nao-existe")

    def test_varios_clientes_sem_ativo_pede_escolha(self):
        self.ok("cliente", "criar", "a")
        self.ok("cliente", "criar", "b")
        (self.dir / "ativo.txt").unlink()
        self.assertIn("cliente usar", self.falha("mostrar"))

    def test_temporada_ativa_por_data(self):
        self.ok("cliente", "criar", "loja", "--usar")
        self.ok("temporada", "criar", "Natal", "--inicio", "2026-11-15", "--fim", "2026-12-26")
        self.ok("temporada", "criar", "Dia das Mães", "--inicio", "2027-05-01", "--fim", "2027-05-10")
        cli = "loja"
        self.assertEqual(E.temporada_ativa(cli)[0]["stem"], "2026-natal")
        self.assertIn("2026-natal", self.ok("mostrar"))
        os.environ["ESTUDIO_HOJE"] = "2027-05-05"
        self.assertEqual(E.temporada_ativa(cli)[0]["stem"], "2027-dia-das-maes")
        os.environ["ESTUDIO_HOJE"] = "2027-03-01"
        self.assertIsNone(E.temporada_ativa(cli)[0])
        self.falha("aprender", "temporada", "a.b", "x")

    def test_temporada_manual_e_encerrar(self):
        self.ok("cliente", "criar", "loja", "--usar")
        self.ok("temporada", "criar", "Black Friday", "--inicio", "2026-11-20", "--fim", "2026-11-29")
        self.assertIsNone(E.temporada_ativa("loja")[0])  # fora do período
        self.ok("temporada", "usar", "black friday")
        self.assertEqual(E.temporada_ativa("loja"), (E.temporada_ativa("loja")[0], "manual"))
        self.ok("aprender", "temporada", "oferta.tipo", "50% off")
        self.ok("temporada", "encerrar")
        self.assertIsNone(E.temporada_ativa("loja")[0])
        self.assertIn("encerrada", E.ler(self.dir / "clientes/loja/temporadas/2026-black-friday.md"))
        self.assertIn("oferta.tipo", E.ler(self.dir / "clientes/loja/temporadas/2026-black-friday.md"))

    def test_temporada_datas_invalidas(self):
        self.ok("cliente", "criar", "loja", "--usar")
        self.falha("temporada", "criar", "X", "--inicio", "2026-12-30", "--fim", "2026-12-01")
        self.falha("temporada", "criar", "X", "--inicio", "30/12/2026", "--fim", "2026-12-31")

    def test_temporada_nome_com_ano_nao_duplica(self):
        self.ok("cliente", "criar", "loja", "--usar")
        self.ok("temporada", "criar", "2026-black-friday", "--inicio", "2026-11-20", "--fim", "2026-11-30")
        self.ok("temporada", "criar", "Black Friday", "--inicio", "2027-11-20", "--fim", "2027-11-30")
        self.ok("temporada", "criar", "2028 Natal", "--inicio", "2028-12-01", "--fim", "2028-12-26")
        stems = sorted(p.stem for p in (self.dir / "clientes/loja/temporadas").glob("*.md"))
        self.assertEqual(stems, ["2026-black-friday", "2027-black-friday", "2028-natal"])
        self.assertIn("nome: Natal", E.ler(self.dir / "clientes/loja/temporadas/2028-natal.md"))
        # o ano vem de --inicio, não de hoje (hoje = 2026-11-30)
        self.assertIn("2027-black-friday", self.ok("temporada", "listar"))
        os.environ["ESTUDIO_HOJE"] = "2027-11-25"
        self.ok("temporada", "usar", "black-friday")
        self.assertEqual(E.temporada_ativa("loja")[0]["stem"], "2027-black-friday")

    def test_cliente_marca(self):
        self.ok("cliente", "criar", "Padaria X", "--usar")
        self.ok("cliente", "marca", "padaria-x", "cores", "#c0392b, #ffffff")
        self.ok("cliente", "marca", "padaria-x", "fontes", "Poppins")
        self.ok("cliente", "marca", "padaria-x", "cores", "#000000")  # mesmo campo substitui
        marca = (self.dir / "clientes/padaria-x/marca.md").read_text()
        self.assertEqual(marca.count("- cores:"), 1)
        self.assertIn("- cores: #000000", marca)
        self.assertTrue((self.dir / "clientes/padaria-x/marca.md.bak").exists())
        self.assertIn("- tom_de_voz:", marca)  # campos vazios do modelo continuam
        out = self.ok("mostrar")
        self.assertIn("- cores: #000000", out)
        self.assertIn("- fontes: Poppins", out)
        self.assertNotIn("tom_de_voz", out)  # campo vazio não polui o contexto
        self.assertIn("segredo", self.falha("cliente", "marca", "padaria-x", "logo", "token: abcdef123456"))
        self.falha("cliente", "marca", "nao-existe", "cores", "#fff")
        self.ok("cliente", "marca", "Padaria X", "tom de voz", "acolhedor")  # slug e campo normalizados
        self.assertIn("- tom_de_voz: acolhedor", (self.dir / "clientes/padaria-x/marca.md").read_text())

    def test_help_documenta_marca(self):
        import subprocess, sys
        r = subprocess.run([sys.executable, str(Path(E.__file__)), "cliente", "marca", "--help"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        texto = " ".join(r.stdout.split())
        for campo in E.campos_modelo_marca():  # a lista do --help sai do modelo (fonte única)
            self.assertIn(campo, texto)
        for campo in ("estilo", "design_system", "identidade", "documento", "site", "pix"):
            self.assertIn(campo, E.campos_modelo_marca())

    def test_propor_e_entregue(self):
        self.ok("propor", "faltou explicar o passo de proxy")
        self.assertIn("proxy", (self.dir / "propostas.md").read_text())
        self.falha("propor", "veja /Us" "ers/fulano/projeto")
        self.falha("propor", "escreva para a" "@b.com")
        for i in range(60):
            self.ok("entregue", "video %d" % i)
        itens = [l for l in (self.dir / "clientes/eu-mesmo/historico.md").read_text().splitlines() if l.startswith("- ")]
        self.assertEqual(len(itens), 50)
        self.assertIn("video 59", itens[-1])


if __name__ == "__main__":
    unittest.main()
