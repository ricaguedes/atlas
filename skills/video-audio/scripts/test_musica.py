#!/usr/bin/env python3
"""Testes do musica.py sem rede: modelo, prompt, --simular (só estimativa), API falsa local (custo, licença,
trilha anterior guardada sem sobrescrever e sem crédito velho) e orçamento."""
import base64
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import musica as M  # noqa: E402
from _licenca import creditos  # noqa: E402  (acervo, no path pelo musica)


def rodar(raiz, *args, env=None):
    return subprocess.run([sys.executable, str(AQUI / "musica.py"), str(raiz), *args], capture_output=True, text=True, env=env)


def projeto(d, brief=None):
    raiz = Path(d)
    (raiz / "plano").mkdir()
    (raiz / "plano/brief.json").write_text(json.dumps(brief or {"musica": "piano calmo"}), encoding="utf-8")
    (raiz / "plano/shotlist.json").write_text(json.dumps({"fps": 30, "planos": [{"duracao_frames": 600}]}))
    return raiz


class APIFalsa:
    """Servidor local no formato da API (steps[].content[] type audio, base64)."""
    def __enter__(self):
        self.pedidos = []
        pedidos = self.pedidos

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                pedidos.append((self.path, self.headers.get("x-goog-api-key"),
                                json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                corpo = json.dumps({"id": "i1", "status": "completed", "steps": [{"type": "model_output", "content": [
                    {"type": "audio", "mime_type": "audio/mpeg", "data": base64.b64encode(b"ID3nova").decode()}]}]})
                self.send_response(200)
                self.end_headers()
                self.wfile.write(corpo.encode())

            def log_message(self, *a):
                pass

        self.srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.env = dict(os.environ, GEMINI_API_KEY="chave-teste", GEMINI_API_BASE="http://127.0.0.1:%d/v1beta" % self.srv.server_port)
        return self

    def __exit__(self, *a):
        self.srv.shutdown()
        self.srv.server_close()


class TestMusica(unittest.TestCase):
    def test_modelo_pela_duracao(self):
        self.assertEqual(M.escolher_modelo(25), M.CLIPE)
        self.assertEqual(M.escolher_modelo(45), M.COMPLETA)
        self.assertEqual(M.escolher_modelo(None), M.COMPLETA)
        self.assertEqual(M.escolher_modelo(20, M.COMPLETA), M.COMPLETA)

    def test_prompt_sempre_instrumental(self):
        p = M.montar_prompt("violão leve.", M.COMPLETA, 62, 96)
        self.assertIn("Instrumental only", p)
        self.assertIn("96 BPM", p)
        self.assertIn("about 62 seconds", p)
        self.assertNotIn("seconds", M.montar_prompt("violão", M.CLIPE, 20))  # clip tem 30 s fixos

    def test_simular_so_estima(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = projeto(d)
            (raiz / "audio").mkdir()
            (raiz / "audio/trilha.wav").write_bytes(b"do-usuario")
            r = rodar(raiz, "--simular")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(M.CLIPE, r.stdout)  # 20 s no shotlist
            self.assertEqual(sorted(x.name for x in (raiz / "audio").iterdir()), ["trilha.wav"])  # nada tocado
            itens = json.loads((raiz / "plano/custo.json").read_text())["itens"]
            self.assertEqual([(i["etapa"], i["unidade"], i["real"], i["total"]) for i in itens], [("video-audio", "faixa", False, 0.04)])

    def test_pago_guarda_anterior_sem_sobrescrever(self):
        with APIFalsa() as api, tempfile.TemporaryDirectory() as d:
            raiz = projeto(d)
            (raiz / "audio/trilhas").mkdir(parents=True)
            (raiz / "audio/trilhas/v02.mp3").write_bytes(b"v02")  # o usuário apagou a v01
            (raiz / "audio/trilha.mp3").write_bytes(b"do-banco")
            (raiz / "licencas.md").write_text("- audio/trilha.mp3: CC BY 4.0 — https://x (Autor)\n", encoding="utf-8")
            (raiz / "acervo").mkdir()
            (raiz / "acervo/_fontes.json").write_text(json.dumps({"audio/trilha.mp3": {
                "ref": "ccmixter:1", "tipo": "musica", "como": "trilha", "atribuicao": "obrigatoria", "autor": "Autor"}}))
            self.assertEqual(len(creditos(raiz)), 1)
            r = rodar(raiz, "--descricao", "samba leve", "--duracao-s", "50", env=api.env)
            self.assertEqual(r.returncode, 0, r.stderr)
            caminho, chave, corpo = api.pedidos[0]
            self.assertEqual((caminho, chave, corpo["model"]), ("/v1beta/interactions", "chave-teste", M.COMPLETA))
            self.assertEqual((raiz / "audio/trilha.mp3").read_bytes(), b"ID3nova")
            self.assertEqual((raiz / "audio/trilhas/v02.mp3").read_bytes(), b"v02")
            self.assertEqual((raiz / "audio/trilhas/v03.mp3").read_bytes(), b"do-banco")
            lic = (raiz / "licencas.md").read_text(encoding="utf-8")
            self.assertIn("- audio/trilhas/v03.mp3: CC BY 4.0", lic)
            self.assertIn("- audio/trilha.mp3: IA generativa, marca SynthID — gerado por lyria-3.5", lic)
            self.assertEqual(creditos(raiz), [])  # crédito da faixa antiga não vai para a entrega
            custo = json.loads((raiz / "plano/custo.json").read_text())
            self.assertEqual([(i["etapa"], i["real"], i["total"]) for i in custo["itens"]], [("video-audio", True, 0.08)])
            self.assertEqual(json.loads((raiz / "audio/trilha.json").read_text())["modelo"], M.COMPLETA)
            r = rodar(raiz, "--descricao", "samba leve", "--duracao-s", "50", env=api.env)  # 2ª: o prompt anterior vai junto
            self.assertTrue((raiz / "audio/trilhas/v04.json").exists())

    def test_arquivo_do_usuario_pela_mesma_troca(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = projeto(d)
            (raiz / "audio").mkdir()
            (raiz / "audio/trilha.mp3").write_bytes(b"lyria-paga")
            (raiz / "audio/trilha.json").write_text('{"prompt": "piano"}')
            (raiz / "licencas.md").write_text("- audio/trilha.mp3: IA generativa, marca SynthID — gerado por lyria-3.5\n")
            faixa = raiz / "suno.mp3"
            faixa.write_bytes(b"suno")
            self.assertNotEqual(rodar(raiz, "--arquivo", str(faixa)).returncode, 0)  # sem licença não entra
            r = rodar(raiz, "--arquivo", str(faixa), "--licenca", "Suno, plano Pro — suno.com")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((raiz / "audio/trilha.mp3").read_bytes(), b"suno")
            self.assertEqual((raiz / "audio/trilhas/v01.mp3").read_bytes(), b"lyria-paga")
            self.assertTrue((raiz / "audio/trilhas/v01.json").exists())
            lic = (raiz / "licencas.md").read_text()
            self.assertIn("- audio/trilha.mp3: Suno, plano Pro — suno.com", lic)
            self.assertIn("- audio/trilhas/v01.mp3: IA generativa", lic)

    def test_retoma_faixa_paga_sem_cobrar(self):
        with APIFalsa() as api, tempfile.TemporaryDirectory() as d:
            raiz = projeto(d)
            (raiz / "audio").mkdir()
            (raiz / "audio/.trilha_nova.mp3").write_bytes(b"ja-paga")
            (raiz / "audio/.trilha_nova.json").write_text(json.dumps({"modelo": M.CLIPE, "prompt": "p"}))
            r = rodar(raiz, env=api.env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(api.pedidos, [])
            self.assertEqual((raiz / "audio/trilha.mp3").read_bytes(), b"ja-paga")
            self.assertFalse((raiz / "audio/.trilha_nova.json").exists())

    def test_simular_com_orcamento_zero_nao_estima(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = projeto(d, {"musica": "piano", "orcamento_usd": 0})
            r = rodar(raiz, "--simular")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertFalse((raiz / "plano/custo.json").exists())

    def test_orcamento_zero_para_sem_rede(self):
        with APIFalsa() as api, tempfile.TemporaryDirectory() as d:
            raiz = projeto(d, {"musica": "piano", "orcamento_usd": 0})
            r = rodar(raiz, env=api.env)
            self.assertEqual(r.returncode, 3, r.stderr)
            self.assertIn("orcamento_usd", r.stderr)
            self.assertEqual(api.pedidos, [])

    def test_sem_musica_recusa(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = projeto(d, {"musica": "sem música"})
            self.assertNotEqual(rodar(raiz, "--simular").returncode, 0)
            self.assertFalse((raiz / "audio").exists())


if __name__ == "__main__":
    unittest.main()
