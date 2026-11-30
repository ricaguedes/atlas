# Tracking, reenquadro e match-move de câmera

Leia quando precisar colar gráfico em algo que se move, reenquadrar 16:9 → 9:16, ou pôr objeto 3D com a câmera real.

## Qual técnica

| pedido | script | exige | entra no Remotion |
|---|---|---|---|
| selo/texto que segue um objeto ou ponto | `track_caixa.py` (CSRT, OpenCV) | caixa inicial; alvo visível e sem oclusão longa | `Track` |
| gráfico no rosto, corpo ou mão | `track_rosto.py --modo rosto\|pose\|mao` (MediaPipe) | pessoa visível | `Track` com `ancora="testa"` etc. |
| vídeo horizontal → vertical seguindo o rosto | `reenquadrar.py` | rosto no quadro | `ReenquadroRosto` ou `focos` no `<Reenquadro>` da video-editar |
| objeto 3D que acompanha a câmera real | `colmap_camera.py` (COLMAP) | **câmera se deslocando** (paralaxe) | `MatchMove` |
| tela/cartaz plano (corner pin) | homografia 2D com OpenCV (ORB + `findHomography`), não testada aqui | plano com textura | CSS `matrix3d` |
| ponto em oclusão longa | TAPNet (Apache-2.0); CoTracker3 é NÃO comercial | — | só com pedido explícito |

Todos aceitam `arquivo#ini-fim` (o mesmo trecho do `midia`), `--prever` (folha com 3 quadros marcados: **olhe**) e gravam em `gerado/vfx/<plano>_<tipo>_vNN.json`, registrados no `manifesto.json`.

## `track_caixa.py` (ponto ou objeto)

- `--caixa x y w h` ou `--ponto x y --tam 96`. Valores ≤ 1 são fração do quadro (fácil de ler de um still); maiores são pixels.
- Sai `{fps,width,height,track:[{f,ok,x,y,w,h}]}` em pixels do vídeo de origem. `ok:false` = perdeu o alvo; o `Track` segura a última posição.
- Mede-se: 60 quadros em ~2 s. CSRT escorrega com oclusão, mudança grande de escala e desfoque: confira o `--prever` e, se perder, reduza o trecho e inicie a caixa em outro quadro.
- Alvo precisa de textura. Parede lisa não rastreia.

## `track_rosto.py`

- Esquema igual ao da caixa + `rot` (graus, pela linha dos olhos/ombros) + `ancoras`: rosto = testa nariz queixo olho_e olho_d boca; pose = nariz ombro_e ombro_d punho_e punho_d quadril_e quadril_d; mao = punho polegar indicador meio. `e` = esquerda da IMAGEM.
- Vários rostos: escolhe o maior. Sem detecção: `ok:false` e posição anterior.
- Modelos baixados 1x em `~/.cache/estudio/vfx-modelos` (Apache-2.0).

## `Track` (componente)

`<Track plano alvo? grafico? ancora? offset? escala? seguirRotacao? suavizacao?>`. O alvo vem da prop ou do token `track:<alvo>` do `plano.vfx` (`track:rosto` lê `track-rosto` do manifesto). Converte pixels do vídeo em pixels da composição (ajuste cover), suaviza com média móvel de ±2 quadros. Sem `grafico`, desenha uma caixa na cor de destaque do tema. Âncoras: `centro`, `topo`, `base` ou nome de âncora do rosto. Gráfico acima da cabeça: `ancora="testa"` e `offset.y` negativo.

## `reenquadrar.py`

FaceDetector a cada 3 quadros, interpolação, antecipação de 0,3 s, zona morta de 4 % (a câmera só anda se o rosto sair do centro). Sai `centerX[]` por quadro e `focos[]` (a cada 0,5 s) para o `<Reenquadro>` da video-editar. Vários rostos: o maior (para quem fala, use a diarização do video-audio e escolha o rosto). Produto sem rosto: use o centro da caixa de `track_caixa.py`. Janela vertical = altura × 9/16; a faixa não anda além das bordas.

## Match-move com COLMAP (`colmap_camera.py video`)

1. Extrai 3 quadros/s (`--fps 3` a 6) em 960 px, roda COLMAP em CPU (`feature_extractor`, `sequential_matcher`, `mapper`) e converte para câmera three.js.
2. Saída `{width,height,fovY,fps_amostra,registrados,total,frames:[{t,position,quaternion}]}`: convenção three.js (y cima, olha −z), `t` em segundos do trecho. Teste: 25 quadros 5 fps em ~10 s; 16 de 16 câmeras registradas num vídeo de mão.
3. **Exige paralaxe.** Câmera parada ou giro de tripé: "no initial pair" (o script diz). Zoom óptico muda a focal (não serve). Pessoa/objeto grande se movendo atrapalha: recorte-o antes ou use trecho sem ele. Menos de 60 % dos quadros registrados = reconstrução fraca.
4. Escala e "chão" são arbitrários. O JSON traz `cena.centro` e `cena.raio` (medianas da nuvem esparsa): o `MatchMove` põe o objeto no centro, com 0,6 × raio de tamanho. Ajuste `escala` (multiplicador), `posicao` (soma ao centro, unidades do COLMAP) e `rotacao` olhando stills com um objeto de tamanho conhecido. `mundo="colmap"` gira o objeto 180° em X para o "em pé" do GLB casar com o "para cima" da câmera.
5. A matemática foi checada com câmera sintética e com um vídeo real de mão (câmeras plausíveis, FOV estimado ~41°, que pode desviar do real em trecho curto). Valide sempre com um still do objeto sobre o vídeo.
6. Centenas de quadros ficam lentos em CPU: use `#ini-fim` curto e `--fps 3`. Windows: binário oficial do COLMAP (com ou sem CUDA).
7. Alternativas sem COLMAP (mais frágeis em câmera longa, não testadas): Depth Anything 3 Small/Base (Apache) devolve pose e profundidade; MapAnything (Apache). DUSt3R/MASt3R/VGGT-1B original são NÃO comerciais.

## `MatchMove` (componente)

`<MatchMove plano modelo="gerado/vfx/p05_objeto_v01.glb" escala posicao rotacao mundo luz>` (sem `modelo`, usa o GLB `objeto` do manifesto): vídeo atrás, `ThreeCanvas` transparente por cima, câmera = função do frame (posição linear, quaternion slerp entre amostras de 3–5 fps). Regras do video-3d valem: sem `useFrame`, GLB só via `staticFile`; sem `<Suspense>` próprio (o `ThreeCanvas` segura o render; um Suspense interno solta o quadro antes das texturas, saindo vazio). Testado em Remotion 4.0.548: GLB do Object Capture seguindo o objeto real em 3 quadros. Sem luz o GLB sai preto: o componente já põe ambient + direcional; metal precisa de ambiente HDRI no três (não incluso).
