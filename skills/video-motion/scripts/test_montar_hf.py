#!/usr/bin/env python3
"""Testes do motor HyperFrames sem render: geração do HTML pela linha do tempo única, camadas esperadas, prova de montagem
(erro de JS = recusa) e bloqueio de 3D/vfx. Precisa do Chrome (a prova de montagem abre a página)."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import os  # noqa: E402
os.environ["ESTUDIO_DIR"] = tempfile.mkdtemp()  # nunca o estúdio real do usuário
import _hf  # noqa: E402
import montar_hf  # noqa: E402

sys.path.insert(0, str(AQUI.parents[1] / "video" / "scripts"))
import criar_projeto  # noqa: E402
sys.path.insert(0, str(AQUI.parents[1] / "video-revisao" / "scripts"))
import qa  # noqa: E402
GSAP = criar_projeto.gsap_cache()  # baixa 1x para ~/.cache/estudio/gsap (precisa de rede só na 1ª vez)


def projeto(d, planos, mapa=None, palavras=None):
    d = Path(d)
    for s in ("plano", "audio", "hf/assets"):
        (d / s).mkdir(parents=True, exist_ok=True)
    (d / "plano/shotlist.json").write_text(json.dumps({"fps": 30, "largura": 1080, "altura": 1920, "planos": planos}))
    if mapa:
        (d / "plano/mapa.json").write_text(json.dumps(mapa))
    if palavras:
        (d / "audio/palavras.json").write_text(json.dumps(palavras))
    shutil.copy2(GSAP, d / "hf/assets/gsap.min.js")
    return d


PLANOS = [{"id": "p01", "rota": "motion", "inicio_frame": 0, "duracao_frames": 60, "texto_tela": "Três *jeitos*", "transicao_saida": "whip"},
          {"id": "p02", "rota": "motion", "inicio_frame": 60, "duracao_frames": 90, "texto_tela": "Peça já"}]
PAL = {"fonte": "audio/x.wav", "fps": 30, "falas": [{"id": "f01", "inicio_ms": 100, "fim_ms": 2000, "palavras": [
    {"texto": "três", "inicio_ms": 100, "fim_ms": 400}, {"texto": "jeitos", "inicio_ms": 450, "fim_ms": 900}]}]}


class MotorHF(unittest.TestCase):
    def test_gera_camadas_e_tempos(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL, mapa={"itens": [{"id": "mo01", "inicio_ms": 200, "fim_ms": 1800, "formato": "enfase",
                                                                   "gatilhos": [{"palavra": "jeitos", "ms": 450}], "saida": "corte"}]})
            index, esp, tl = _hf.gerar(p)
            h = index.read_text()
            self.assertEqual(esp, ["planos", "mo01", "legenda"])
            self.assertEqual(tl["duracao_frames"], 150)
            self.assertIn('data-duration="5.000000"', h)
            self.assertIn('id="pl-p02" style="z-index:2;visibility:hidden"', h)        # estado inicial no HTML
            self.assertIn('tl.fromTo("#pl-p01",{x:0},{x:-1080', h)                       # whip de T=10
            self.assertIn("<b>jeitos</b>", h)
            self.assertEqual(montar_hf.prova_de_montagem(index, esp), [])

    def test_erro_de_js_recusa(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL, mapa={"itens": [{"id": "mo01", "inicio_ms": 200, "fim_ms": 1800, "formato": "enfase",
                                                                   "componente": "Quebrado", "gatilhos": [], "saida": "corte"}]})
            (p / "hf/mapa").mkdir()
            (p / "hf/mapa/Quebrado.js").write_text("window.Quebrado = function(tl, it){ naoExiste(); };")
            index, esp, _ = _hf.gerar(p)
            problemas = montar_hf.prova_de_montagem(index, esp)
            self.assertTrue(problemas and any("naoExiste" in x or "mo01" in x for x in problemas), problemas)

    def test_sem_legenda_nao_espera_a_camada(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL)
            _, esp, _ = _hf.gerar(p, com_legenda=False)
            self.assertNotIn("legenda", esp)

    def test_material_com_recorte_e_midia_faltando(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, [{"id": "p01", "rota": "material", "midia": "brutos/b.mp4#4.0-6.5", "inicio_frame": 0, "duracao_frames": 60}])
            with self.assertRaises(SystemExit):                                        # arquivo não existe: recusa
                _hf.gerar(p)
            (p / "brutos").mkdir()
            (p / "brutos/b.mp4").write_bytes(b"x")
            h = _hf.gerar(p)[0].read_text()
            self.assertIn('src="brutos/b.mp4"', h)
            self.assertIn('data-media-start="4.000"', h)

    def test_componente_que_nao_carregou_recusa(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL, mapa={"itens": [{"id": "mo01", "inicio_ms": 200, "fim_ms": 1800, "formato": "enfase",
                                                                   "componente": "NaoExiste", "gatilhos": [], "saida": "corte"}]})
            index, esp, _ = _hf.gerar(p)
            self.assertTrue(any("NaoExiste" in x for x in montar_hf.prova_de_montagem(index, esp)))

    def test_layout_dividido_e_desfocado(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, [{"id": "p01", "rota": "material", "midia": "plano/edl.json", "inicio_frame": 0}], palavras=PAL)
            (p / "brutos").mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=3", "-pix_fmt", "yuv420p", str(p / "brutos/g.mp4")], check=True)
            edl = {"versao": 1, "fps": 30, "largura": 1080, "altura": 1920, "fontes": {"g": {"arquivo": "brutos/g.mp4", "proxy": None, "duracao_ms": 3000}},
                   "trechos": [{"id": "t01", "fonte": "g", "inicio_ms": 0, "fim_ms": 1000}, {"id": "t02", "fonte": "g", "inicio_ms": 2000, "fim_ms": 3000}],
                   "cortes": [], "duracao_ms": 2000,
                   "layout": {"tipo": "dividido", "proporcao": 0.4, "cam": [0.0, 0.0, 0.25, 0.3], "jogo": [0.2, 0.0, 0.6, 1.0]}}
            (p / "plano/edl.json").write_text(json.dumps(edl))
            (p / "plano/camera.json").write_text(json.dumps({"quadros": [[1.0, 0.5, 0.5]] * 30 + [[1.3, 0.5, 0.5]] * 30}))
            index, esp, _ = _hf.gerar(p)
            h = index.read_text()
            self.assertIn('id="v-p01-t02-c"', h)                                      # rosto e jogo da mesma fonte, mesmo tempo
            self.assertIn("left:-0.0000%;top:-0.0000%;width:400.0000%;height:333.3333%", h)
            self.assertIn('class="painel" style="top:768px;height:1152px"><div class="cam" id="cam-p01">', h)  # punch só no jogo
            self.assertIn("bottom:1092px", h)                                           # legenda sobre a emenda (1920 - 768 - 60)
            self.assertEqual(montar_hf.prova_de_montagem(index, esp), [])
            edl["layout"] = {"tipo": "desfocado"}
            (p / "plano/edl.json").write_text(json.dumps(edl))
            h = _hf.gerar(p)[0].read_text()
            self.assertIn('id="v-p01-t01-f"', h)
            self.assertIn("object-fit:contain", h)
            edl["layout"] = {"tipo": "dividido"}
            (p / "plano/edl.json").write_text(json.dumps(edl))
            with self.assertRaises(SystemExit):                                        # sem retângulos: recusa
                _hf.gerar(p)

    def test_legenda_no_rosto_pauta_na_cena_e_onda(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, [{"id": "p01", "rota": "material", "midia": "plano/edl.json", "inicio_frame": 0}], palavras=PAL,
                        mapa={"itens": [{"id": "mo01", "inicio_ms": 0, "fim_ms": 1800, "formato": "sobreposicao", "componente": "Pauta", "na_cena": True,
                                         "dados": {"titulo": "Hoje", "itens": ["Um", "Dois", "Três"], "feitos": 1}, "gatilhos": [{"palavra": "jeitos", "ms": 450}], "saida": "corte"},
                                        {"id": "mo02", "inicio_ms": 0, "fim_ms": 1900, "formato": "sobreposicao", "componente": "Onda", "gatilhos": [], "saida": "corte"},
                                        {"id": "mo03", "inicio_ms": 500, "fim_ms": 1900, "formato": "sobreposicao", "componente": "Credito",
                                         "dados": {"nome": "Nome", "cargo": "Cargo"}, "gatilhos": [], "saida": "corte"}]})
            (p / "brutos").mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=3", "-pix_fmt", "yuv420p", str(p / "brutos/g.mp4")], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=300:d=2", str(p / "audio/voz_editada.wav")], check=True)
            (p / "plano/edl.json").write_text(json.dumps({"versao": 1, "fps": 30, "largura": 1080, "altura": 1920, "fontes": {"g": {"arquivo": "brutos/g.mp4", "proxy": None}},
                                                          "trechos": [{"id": "t01", "fonte": "g", "inicio_ms": 0, "fim_ms": 2000}], "cortes": [], "duracao_ms": 2000}))
            ro = [None] * 10 + [[0.3, 0.4, 0.15]] * 50
            (p / "plano/camera.json").write_text(json.dumps({"quadros": [[1.0, 0.5, 0.5]] * 60, "rosto": ro,
                                                             "trechos": [{"id": "t01", "inicio_frame": 0, "fim_frame": 60}]}))
            (p / "plano/brief.json").write_text(json.dumps({"legenda": True, "legenda_posicao": "rosto", "legenda_angulo": 20}))
            index, esp, _ = _hf.gerar(p)
            h = index.read_text()
            self.assertIn('id="cena"', h)
            self.assertIn("#legenda.rosto{", h)
            self.assertIn("const LEGP = [null,", h)                                    # sem rosto no começo: legenda de baixo
            self.assertIn("[525.6,768.0,1,367,1.0]", h)                                # ao lado do rosto, à direita, dentro da margem
            self.assertIn("window.NIVEIS = [", h)
            self.assertNotIn("mapa/Pauta.js", h)
            self.assertIn("window.ROSTO = [[324.0,768.0,288.0]", h)                   # o Credito segue o rosto (px do material)
            self.assertIn('"componente": "Credito", "saida": "corte", "dados": {"nome": "Nome", "cargo": "Cargo"}, "na_cena": true, "ancora": "rosto"', h)
            self.assertEqual(montar_hf.prova_de_montagem(index, esp), [])
            (p / "plano/camera.json").write_text(json.dumps({"quadros": [[1.0, 0.5, 0.5]] * 60}))
            self.assertNotIn("const LEGP", _hf.gerar(p)[0].read_text())     # sem rosto: legenda embaixo, com aviso

    def test_pecas_de_video_longo(self):
        with tempfile.TemporaryDirectory() as d:
            I = lambda i, a, b, c, f="sobreposicao", dd=None, g=None: {"id": i, "inicio_ms": a, "fim_ms": b, "formato": f, "componente": c,
                                                                        "dados": dd or {}, "gatilhos": g or [], "saida": "corte"}
            itens = [I("mo01", 0, 2900, "Contador", dd={"rotulo": "Kills:", "inicio": 2}, g=[{"palavra": "x", "ms": 500}]),
                     I("mo02", 0, 900, "Destaque", "enfase", {"texto": "Sábado"}), I("mo03", 900, 1900, "Tensao"),
                     I("mo04", 1000, 1500, "Encolhe"), I("mo05", 1500, 1700, "Flash"), I("mo06", 1700, 2500, "Comentario", dd={"texto": "Agora Vai."}),
                     I("mo07", 2000, 2900, "Tarjas"), I("mo08", 2500, 2900, "Conceito", dd={"texto": "fim."}), I("mo09", 2600, 2900, "Capitulo", "tela-cheia", {"parte": "Parte I", "titulo": "Início"}),
                     I("mo10", 0, 2000, "Print", "tela-cheia", {"imagem": "brutos/print.png", "destaques": [{"x": 0.1, "y": 0.5, "w": 0.6, "h": 0.05}],
                                                              "circulo": {"x": 0.3, "y": 0.5, "w": 0.2, "h": 0.05}}),
                     I("mo11", 2000, 2600, "Efeito", dd={"tipo": "negativo"}), I("mo12", 2600, 2900, "Efeito", dd={"tipo": "tremida"}),
                     I("mo13", 2000, 2900, "Encolhe", dd={"seco": True, "escala": 0.85, "ate": 0.61})]
            p = projeto(d, [{"id": "p01", "rota": "material", "midia": "plano/edl.json", "inicio_frame": 0}], mapa={"itens": itens})
            (p / "brutos").mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=3", "-pix_fmt", "yuv420p", str(p / "brutos/g.mp4")], check=True)
            (p / "plano/edl.json").write_text(json.dumps({"versao": 1, "fps": 30, "largura": 1080, "altura": 1920, "fontes": {"g": {"arquivo": "brutos/g.mp4", "proxy": None}},
                                                          "trechos": [{"id": "t01", "fonte": "g", "inicio_ms": 0, "fim_ms": 3000}], "cortes": [], "duracao_ms": 3000}))
            with self.assertRaises(SystemExit):                                         # imagem do Print que não existe: recusa
                _hf.gerar(p)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=800x500", "-frames:v", "1", str(p / "brutos/print.png")], check=True)
            index, esp, _ = _hf.gerar(p)
            h = index.read_text()
            self.assertIn('"_w": 800, "_h": 500', h)                                    # o motor sabe o tamanho do print
            self.assertIn('<script src="assets/youtube.js"></script>', h)
            self.assertTrue((p / "hf/assets/youtube.js").is_file())
            self.assertNotIn("mapa/Contador.js", h)
            self.assertEqual(montar_hf.prova_de_montagem(index, esp), [])            # todas as peças montam sem erro de JS
            # o mesmo quadro sai igual em qualquer ordem de busca (Encolhe + negativo + tremida sobrepostos)
            sonda = ('const r=[], e=document.getElementById("fx-enc"), f=document.getElementById("fx-ef");'
                     'for (const t of [2.3, 5, 2.3, 2.75, 0, 2.75, 0.5]) { tl.seek(t, false); r.push([e.style.transform, e.style.filter, f.style.filter, f.style.transform].join("|")); }'
                     'document.title = JSON.stringify(r);')
            dbg = index.with_name("sonda.html")
            dbg.write_text(h.replace('window.__timelines["main"] = tl;', 'window.__timelines["main"] = tl;' + sonda))
            out = subprocess.run([montar_hf.chrome() if hasattr(montar_hf, "chrome") else "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                                  "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--virtual-time-budget=4000", "--dump-dom", dbg.as_uri()],
                                 capture_output=True, text=True, timeout=120).stdout
            dbg.unlink()
            r = json.loads(__import__("html").unescape(out.split("<title>")[1].split("</title>")[0]))
            self.assertEqual(r[0], r[2])
            self.assertEqual(r[3], r[5])
            self.assertIn("invert(1)", r[0])
            self.assertIn("grayscale(1)", r[0])                                        # encolhe e negativo juntos, cada um na sua camada
            self.assertEqual(r[6].split("|")[1:3], ["none", "none"])                   # antes dos itens: sem efeito

    def test_fundo_plano_proprio_e_perfil(self):
        with tempfile.TemporaryDirectory() as d:
            planos = [dict(PLANOS[0], fundo="xadrez"), dict(PLANOS[1], fundo={"tipo": "pontos", "respirar": True})]
            p = projeto(d, planos)
            (p / "plano/brief.json").write_text(json.dumps({"perfil": "divertido"}))
            (p / "hf/planos").mkdir()
            (p / "hf/planos/p02.js").write_text("window.plano_p02 = function(tl, el, p){ const x = document.createElement('div'); el.appendChild(x); Receitas.sticker(tl, x, p.ini, 2); Receitas.cursor(tl, el, [{x:0,y:0,t:p.ini},{x:100,y:100,t:p.ini+1,clique:true}]); const y = document.createElement('div'); y.style.cssText='position:absolute;left:300px;top:300px;width:50px;height:50px'; el.appendChild(y); Receitas.vira(tl, x, y, p.ini + 1); Receitas.circulo(tl, el, p.ini, 200, 200, 100); Receitas.seta(tl, el, p.ini, 10, 10, 90, 90, 'olha'); tl.to(y, {x: 10, duration: 0.3, ease: Receitas.degraus('back.out(1.6)', 0.3)}, p.ini); };")
            index, esp, _ = _hf.gerar(p)
            h = index.read_text()
            self.assertIn('Receitas.fundo(tl, document.getElementById("pl-p01"), {"tipo": "xadrez"', h)
            self.assertIn('"respirar": true', h)
            self.assertIn("Receitas.popIn(tl", h)                                     # perfil divertido
            self.assertIn("plano-p02", esp)
            self.assertEqual(montar_hf.prova_de_montagem(index, esp), [])

    def test_bloco_do_catalogo(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, [dict(PLANOS[0], pronto={"nome": "kinetic-center-build", "variaveis": {"text": "Oi"}}), PLANOS[1]])
            with self.assertRaises(SystemExit):                                    # não instalado: recusa com o comando
                _hf.gerar(p)
            (p / "hf/compositions/components").mkdir(parents=True)
            (p / "hf/compositions/components/kinetic-center-build.html").write_text("<template></template>")
            (p / "hf/hyperframes.json").write_text(json.dumps({"registryItems": [{"name": "kinetic-center-build",
                                                                "target": "compositions/components/kinetic-center-build.html"}]}))
            h = _hf.gerar(p)[0].read_text()
            self.assertIn('data-composition-src="compositions/components/kinetic-center-build.html"', h)
            self.assertIn('"text": "Oi"', h)

    def test_3d_e_vfx_vao_para_o_remotion(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS + [{"id": "p03", "rota": "codigo", "duracao_frames": 30}])
            r = subprocess.run([sys.executable, str(AQUI / "montar_hf.py"), str(p)], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("Remotion", r.stderr)


class NomeAprovacaoELegenda(unittest.TestCase):
    def test_nome_final_usa_slug_e_passa_no_qa(self):
        with tempfile.TemporaryDirectory() as d:
            proj = Path(d) / "Meu Video-B Promoção_Teste"
            proj.mkdir()
            tl = {"largura": 1080, "altura": 1920}
            for brief in ({}, {"formato": "Reels 9:16"}):
                nome = montar_hf.base_final(proj, brief, tl) + "_v01.mp4"
                self.assertIn("_meu-video-b-promocao-teste_", nome)
                self.assertTrue(qa.NOME_FINAL.match(nome), nome)
            self.assertEqual(montar_hf.slug("  Ação Já!! "), "acao-ja")

    def test_deteccao_do_roteiro_aprovado(self):
        casos = {"- 2026-12-01 roteiro aprovado pelo usuário": True, "- 2026-12-01 Roteiro e custo aprovados": True,
                 "## Decisões\n\n- ROTEIRO APROVADO": True, "Decisões:\n\n- 2026-12-01 roteiro e shotlist aprovados": True,
                 "roteiro: aprovado": True, "decisoes:\n- 2026-11-30 trilha escolhida": False, "- roteiro não aprovado ainda": False,
                 "- 2026-12-01 render final sem aprovação do roteiro registrada (--sem-aprovacao)": False, "etapa: aprovado": False,
                 "- roteiro ainda não foi aprovado": False, "- roteiro precisa ser aprovado": False, "- roteiro desaprovado": False,
                 "- roteiro aprovado? não": False}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            self.assertFalse(montar_hf.roteiro_aprovado(p))                            # sem projeto.md
            for txt, esperado in casos.items():
                (p / "projeto.md").write_text("motor: hyperframes@0.10.4\n" + txt + "\n", encoding="utf-8")
                self.assertEqual(montar_hf.roteiro_aprovado(p), esperado, txt)

    def test_final_exige_roteiro_aprovado_so_com_roteiro(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL)
            md = p / "projeto.md"
            md.write_text("motor: hyperframes@0.10.4\netapa: aprovado\ndecisoes:\n- 2026-11-30 trilha escolhida\n", encoding="utf-8")
            self.assertFalse(montar_hf.exige_aprovacao(p))                             # chamada direta (video-editar): sem roteiro, sem trava
            (p / "plano/roteiro.json").write_text("{}")
            self.assertTrue(montar_hf.exige_aprovacao(p))
            r = subprocess.run([sys.executable, str(AQUI / "montar_hf.py"), str(p), "--render", "final"], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("aprovação do roteiro", r.stderr)
            self.assertFalse((p / "hf/index.html").exists())                           # recusou antes de montar

    def test_sem_roteiro_o_final_passa_da_trava(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL)
            (p / "projeto.md").write_text("motor: hyperframes@0.10.4\n", encoding="utf-8")
            with mock.patch.object(sys, "argv", ["montar_hf.py", str(p), "--render", "final"]), \
                    mock.patch.object(montar_hf, "hf", return_value=(1, "lint parado pelo teste")):
                with self.assertRaises(SystemExit) as e:
                    montar_hf.main()
            self.assertIn("lint", str(e.exception))
            self.assertNotIn("sem aprovação", (p / "projeto.md").read_text())          # nada registrado

    def test_sem_aprovacao_segue_registra_uma_vez(self):
        with tempfile.TemporaryDirectory() as d:
            p = projeto(d, PLANOS, palavras=PAL)
            (p / "plano/roteiro.json").write_text("{}")
            (p / "projeto.md").write_text("motor: hyperframes@0.10.4\ndecisoes:\n- 2026-11-30 trilha escolhida\nversao_atual: v01\n", encoding="utf-8")
            for _ in range(2):                                                          # 2ª tentativa (ex.: a versão sem legenda) não duplica
                with mock.patch.object(sys, "argv", ["montar_hf.py", str(p), "--render", "final", "--sem-aprovacao"]), \
                        mock.patch.object(montar_hf, "hf", return_value=(1, "lint parado pelo teste")):
                    with self.assertRaises(SystemExit) as e:
                        montar_hf.main()
                self.assertIn("lint", str(e.exception))                                # passou da trava e foi para o lint
            linhas = (p / "projeto.md").read_text().splitlines()
            self.assertEqual(linhas[2], "- 2026-11-30 trilha escolhida")
            self.assertIn("--sem-aprovacao", linhas[3])                                # dentro de decisoes:, antes de versao_atual
            self.assertEqual(linhas[4], "versao_atual: v01")
            self.assertEqual(len(linhas), 5)
            self.assertFalse(montar_hf.roteiro_aprovado(p))                            # a próxima vez pede de novo

    def test_registro_em_titulo_com_linha_em_branco_e_sem_secao(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "projeto.md").write_text("# Projeto\n\n## Decisões\n\n- a\n- b\n\n## Outra\n- x\n", encoding="utf-8")
            montar_hf.registrar_sem_aprovacao(p)
            linhas = (p / "projeto.md").read_text().splitlines()
            self.assertEqual(linhas[4:7], ["- a", "- b", linhas[6]])
            self.assertIn("--sem-aprovacao", linhas[6])
            (p / "projeto.md").write_text("motor: hyperframes@0.10.4\n", encoding="utf-8")
            montar_hf.registrar_sem_aprovacao(p)
            self.assertEqual((p / "projeto.md").read_text().splitlines()[1], "decisoes:")

    def test_quadros_png_so_com_disco_senao_jpg_e_avisa(self):
        tl = {"planos": [{"id": "p01", "dur": 3000, "T": 0, "edl": True}, {"id": "p02", "dur": 90, "T": 0}]}
        self.assertEqual(montar_hf.quadros_de_video(tl, {"planos": []}), 3000)          # só o plano com vídeo-fonte conta
        self.assertEqual(montar_hf.quadros_de_video(tl, {"planos": [{"id": "p02", "midia": "gerado/c.mp4"}]}), 3090)
        # 3 min a 30 fps = 5400 quadros de 1080x1920: ~16,2 GB x 1,3 + 1,2 GB
        self.assertEqual(montar_hf.formato_dos_quadros(30e9, 5400, 1080, 1920), ("png", ""))
        fmt, aviso = montar_hf.formato_dos_quadros(10e9, 5400, 1080, 1920)
        self.assertEqual(fmt, "auto")
        self.assertIn("JPG", aviso)
        self.assertIn("libere 12.3 GB", aviso)
        self.assertEqual(montar_hf.formato_dos_quadros(2e9, 0, 1080, 1920)[0], "png")  # sem vídeo-fonte, só os 1,2 GB de base
        self.assertEqual(montar_hf.formato_dos_quadros(8e9, 5400, 540, 960)[0], "png")  # quadro menor, menos espaço

    def test_final_maximo_sem_best_effort_e_previa_rascunho(self):
        f, pr = montar_hf.QUALIDADE["final"], montar_hf.QUALIDADE["previa"]
        for flag in ("--no-best-effort", "--crf", "--video-frame-format", "--browser-timeout"):
            self.assertIn(flag, f)
        self.assertEqual(f[f.index("--crf") + 1], "10")
        self.assertEqual(f[f.index("--quality") + 1], "delivery")
        self.assertEqual(pr, ["--quality", "draft"])

    def test_falha_de_midia_no_final_diz_qual(self):
        log = ("[FrameCapture:media_load_failed] image media failed to load before capture {\n  sources: [ 'http://localhost:62154/marca/logo.png' ],\n}\n"
               "✗  Render failed\n\n   Render blocked by 1 correctness warnings:\n   - media_load_failed: image media failed to load before capture\n")
        r = montar_hf.midia_que_falhou(log)
        self.assertIn("arquivo: marca/logo.png", r)
        self.assertTrue(any(x.startswith("media_load_failed") for x in r))
        self.assertEqual(montar_hf.midia_que_falhou("ffmpeg: out of memory"), [])

    def test_legenda_propria_nao_gera_a_generica(self):
        item = {"id": "mo01", "inicio_ms": 200, "fim_ms": 1800, "formato": "card", "componente": "LegProp", "gatilhos": [], "saida": "corte"}
        for modo, tem in (("propria", False), (False, False), (True, True)):
            with tempfile.TemporaryDirectory() as d:
                p = projeto(d, PLANOS, palavras=PAL, mapa={"itens": [item]})
                (p / "plano/brief.json").write_text(json.dumps({"legenda": modo}))
                (p / "hf/mapa").mkdir()
                (p / "hf/mapa/LegProp.js").write_text("window.LegProp = function(tl, it){ const v = window.__hyperframes ? 1 : 0; };")
                index, esp, _ = _hf.gerar(p)
                h = index.read_text()
                self.assertEqual("legenda" in esp, tem, modo)
                self.assertEqual('id="legenda"' in h, tem, modo)
                self.assertIn('"id":"legenda"', h)                                     # a variável segue declarada para o componente próprio
                self.assertEqual(montar_hf.prova_de_montagem(index, esp), [], modo)
        with tempfile.TemporaryDirectory() as d:                                       # --sem-legenda não mexe no modo próprio
            p = projeto(d, PLANOS, palavras=PAL)
            (p / "plano/brief.json").write_text(json.dumps({"legenda": "propria"}))
            self.assertNotIn("legenda", _hf.gerar(p, com_legenda=False)[1])


if __name__ == "__main__":
    unittest.main()
