# Tracking, reenquadro e match-move de câmera

## Qual técnica

| pedido | script | exige | Remotion |
|---|---|---|---|
| selo/texto que segue objeto ou ponto | `track_caixa.py` (CSRT) | caixa inicial; alvo visível, sem oclusão longa | `Track` |
| gráfico no rosto, corpo ou mão | `track_rosto.py --modo rosto\|pose\|mao` (MediaPipe) | pessoa visível | `Track` (`ancora="testa"` etc.) |
| 16:9 → 9:16 seguindo o rosto | `reenquadrar.py` | rosto no quadro | `ReenquadroRosto` ou `focos` no `<Reenquadro>` da video-editar |
| objeto 3D com a câmera real | `colmap_camera.py` | **câmera se deslocando** (paralaxe) | `MatchMove` |
| tela/cartaz plano (corner pin) | OpenCV ORB + `findHomography` (não testado) | plano com textura | CSS `matrix3d` |

Todos aceitam `arquivo#ini-fim`, `--prever` (folha com 3 quadros marcados: **olhe**) e gravam `gerado/vfx/<plano>_<tipo>_vNN.json`, registrado no `manifesto.json`. Oclusão longa: TAPNet (Apache-2.0), só a pedido.

## `track_caixa.py` (ponto ou objeto)

- `--caixa x y w h` ou `--ponto x y --tam 96`. Valor ≤ 1 = fração do quadro; maior = pixels.
- Sai `{fps,width,height,track:[{f,ok,x,y,w,h}]}` em pixels da origem. `ok:false` = perdeu; o `Track` segura a última posição.
- 60 quadros em ~2 s. CSRT escorrega com oclusão, escala e desfoque: se perder, reduza o trecho e inicie a caixa em outro quadro. Alvo sem textura (parede lisa) não rastreia.

## `track_rosto.py`

- Esquema da caixa + `rot` (graus, linha dos olhos/ombros) + `ancoras`: rosto = testa nariz queixo olho_e olho_d boca; pose = nariz ombro_e ombro_d punho_e punho_d quadril_e quadril_d; mao = punho polegar indicador meio. `e` = esquerda da IMAGEM.
- Vários rostos: o maior. Sem detecção: `ok:false`. Modelos em `~/.cache/estudio/vfx-modelos` (Apache-2.0).

## Receitas de mão (`--modo mao` + `Mao.tsx`)

- O track da mão grava, além das âncoras `punho polegar indicador meio anelar mindinho palma`: `dedos` = `[polegar, indicador, meio, anelar, mindinho]` (1 = levantado), `n_dedos` e `rot` (0 = dedos para cima, horário positivo). Dedo longo levantado = ponta mais longe do punho que a 2ª articulação; polegar = ponta > 1,3 × largura da palma da base do mindinho. Um só alvo por quadro (a maior mão). Track gerado antes dessa versão não tem `dedos`: regere.
- Medido: foto real com 2 dedos → `[0,1,1,0,0]`, mão aberta → 5. Palma de frente, dedos separados e ≥ 0,3 s estáveis; mão de lado, segurando objeto ou dedos colados erram. **Olhe `--prever`** (número amarelo sobre a mão) antes de montar.
- `MaoPalma` (token `mao-palma`): elemento preso na palma, segue posição, tamanho e inclinação; entra e sai pela presença da mão. `grafico`, `escala`, `offset`, `seguirRotacao`.
- `MaoDedos` (`mao-dedos`): `modo="ordem"` põe 1, 2, 3… sobre cada dedo levantado (estoura por `spring` no quadro em que o dedo sobe; voto em 5 quadros contra tremor); `modo="total"` mostra só a soma sobre a palma.
- `MaoTraco` (`mao-traco`): linha desenhada no ar pela ponta do indicador. `gatilho="indicador"` só risca apontando (só o indicador levantado); `cauda` = quadros até sumir; `inicio`, `cor`, `espessura`.
- Todos leem `track-mao` do manifesto; vídeo da mão = `children`.

## `Track` (componente)

`<Track plano alvo? grafico? ancora? offset? escala? seguirRotacao? suavizacao?>`. Alvo pela prop ou pelo token `track:<alvo>` (`track:rosto` lê `track-rosto` do manifesto). Converte para pixels da composição (cover), média móvel de ±2 quadros. Sem `grafico`, caixa na cor de destaque do tema. Âncoras: `centro`, `topo`, `base` ou âncora do rosto. Acima da cabeça: `ancora="testa"` + `offset.y` negativo.

## `reenquadrar.py`

FaceDetector a cada 3 quadros, interpolação, antecipação de 0,3 s, zona morta de 4 %. Sai `centerX[]` por quadro e `focos[]` (a cada 0,5 s) para o `<Reenquadro>` da video-editar. Vários rostos: o maior (quem fala: diarização da video-audio). Produto sem rosto: centro da caixa do `track_caixa.py`. Janela = altura × 9/16, presa às bordas.

## Match-move com COLMAP (`colmap_camera.py video`)

1. Amostra `--fps` 3 a 6 em 960 px, COLMAP em CPU, converte para câmera three.js.
2. Saída `{width,height,fovY,fps_amostra,registrados,total,frames:[{t,position,quaternion}]}`, convenção three.js (y cima, olha −z), `t` em segundos do trecho. 25 quadros a 5 fps em ~10 s.
3. **Exige paralaxe.** Câmera parada ou giro de tripé: "no initial pair". Zoom óptico muda a focal. Objeto grande se movendo atrapalha: recorte-o ou use trecho sem ele. < 60 % dos quadros registrados = reconstrução fraca.
4. Escala e "chão" são arbitrários. O JSON traz `cena.centro` e `cena.raio`: o `MatchMove` põe o objeto no centro com 0,6 × raio. Ajuste `escala` (multiplicador), `posicao` (soma ao centro, unidades COLMAP) e `rotacao` olhando stills com objeto de tamanho conhecido. `mundo="colmap"` gira o GLB 180° em X para casar o "em pé".
5. FOV estimado (~41° no teste) pode desviar em trecho curto: valide sempre com still do objeto sobre o vídeo.
6. Centenas de quadros = lento em CPU: `#ini-fim` curto e `--fps 3`.
7. Sem COLMAP (mais frágeis, não testadas): Depth Anything 3 Small/Base (pose + profundidade), MapAnything (Apache). DUSt3R/MASt3R/VGGT-1B original são NC.

## `MatchMove` (componente)

`<MatchMove plano modelo="gerado/vfx/p05_objeto_v01.glb" escala posicao rotacao mundo luz>` (sem `modelo`, usa o GLB `objeto` do manifesto): vídeo atrás, `ThreeCanvas` transparente por cima, câmera em função do frame (posição linear, quaternion slerp entre amostras). Regras da video-3d valem: sem `useFrame`, GLB só via `staticFile`, sem `<Suspense>` próprio (solta o quadro antes das texturas e sai vazio). Testado no Remotion 4.0.548. O componente põe ambient + direcional (sem luz o GLB sai preto); metal precisa de HDRI (não incluso).
