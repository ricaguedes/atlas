# Transições e câmera

Leia para ligar cenas, escolher transição, mover a câmera (2.5D, shake, push-in) ou usar shaders.

## Princípios

Transição tem função: tempo (fade), lugar, "próximo" (slide/wipe, sempre na mesma direção), entrar no detalhe (zoom).

**Tempo:** regra do contrato; `Cenas`, `WhipScenes` e `PairScenes` somam o T por dentro (passe `duracao_frames`). Transição maior que a cena vizinha: `Cenas` a encurta. `Overlay` não soma nem subtrai, não fica adjacente a `Transition` e precisa de `TransitionSeries.Sequence` dos dois lados.

## Vocabulário

| técnica | como (arquivo) |
|---|---|
| **Corte no beat** | no frame da batida ou 1 f antes (o olho antecipa); o `cronometrar.py` já encaixa o plano na batida de `batidas.json` |
| **J-cut / L-cut** | J: o áudio de B entra 6–12 f antes do vídeo; L: o de A continua. É do mix (`video-audio`) |
| **Match cut** | elemento no nível raiz (fora da `TransitionSeries`) ou `presentation={none()}` com layout idêntico |
| **Whip pan** | `TRANSICAO.whip` / `WhipScenes`: `slide` + `SPRING.snap` em 10 f + `motionBlur {240°, 16}`. O whoosh é do mix (automático em `whip`/`zoom`). Alternativa shader: `PRESET.whipBlur` (14 f) |
| **Zoom-through** | `TRANSICAO.zoom`: `zoomThrough()` em CSS puro, 10 f (sai 1→2,2 com fade; entra 1/2,2→1); shader `PRESET.zoomThrough` (`crossZoom`, 20 f) / `zoomInOut` / `zoomBlur` |
| **Push cut** (soco no beat) | `PRESET.pushCut` (`cutProgress 5/11`, escalas 1,04→1,07, flash branco 20% em 2 f), 11 f; funciona em Chrome/Firefox/Safari |
| **Luma wipe** | `maskImage` animado, `evolve()` ou presets `wipe`, `iris`, `clockWipe` |
| **Light leak/film burn** | `CutWithLeak` (`TransitionSeries.Overlay` 20 f, não encurta); ou preset `filmBurn` |
| **Glitch** | `GlitchHit` + `Shake` + grão, 8 f |
| **Speed ramp** | `playbackRate` constante por trecho; rampa suave: pré-render com ffmpeg |

Outros shaders de `@remotion/transitions/*` (`dissolve`, `ripple`, `cube`, `crosswarp`…) têm cara de template: só se o brief pedir. Preview de shader exige Chrome ≥ 157 (o render usa o Chromium embutido).

`makeHtmlInCanvasPresentation(shader)` porta transições do gl-transitions (GLSL ES 300, WebGL2): `draw({prevImage, nextImage, width, height, time, passedProps})`; adapte os uniforms.

`TransitionSeries.Transition` aceita `presentation` + `timing` (`linearTiming`/`springTiming`) e `motionBlur`; motion blur junto de `enterStyle/exitStyle/outer*/inner*` lança erro.

## Câmera 2.5D

- `Camera25D` + `Layer25D z` (`perspective: 1200px`, compensa a escala; `overflow: hidden` no elemento da perspectiva).
- Parallax: fundo anda 15–30% do primeiro plano; 3–5 camadas bastam. Dolly ≈ 220 px, pan ±60 px, rotação ±4° em 60–120 f inOutCubic.
- **Push-in/Ken Burns**: scale 1 → 1,06–1,10 em 60–120 f inOutCubic (`KenBurns`). Foto de baixa resolução: ≤ 1,05. Alterne in e out entre fotos seguidas; pan ≤ 3% da largura.
- **Dolly zoom (vertigo)**: dolly + FOV oposto; só com `@remotion/three`.
- **Shake de impacto**: 20–40 px, 12–14 Hz, envelope `exp(−t/6)` (12–15 f), `scale 1,04` para esconder a borda (`Shake`). **Câmera na mão** sutil: 0,5–1,2 Hz, 3–10 px, rotação ≤ 0,5° (`useWiggle`).
- **Three.js** (`@remotion/three`, `<ThreeCanvas width height>`): luz obrigatória; `<Sequence layout="none">` dentro do canvas. Bom para turntable de produto brilhante (`meshPhysicalMaterial` + HDRI). Personagens e cenas 3D: skill `video-3d`.
- Efeitos 3D de imagem: `cornerPin`, `sphere`, `cylinder`, `pageTurn` (WebGPU), `skew`, `barrelDistortion`.

## Forma e ritmo

- Direção consistente: conteúdo "avança" para a esquerda = toda entrada vem da direita, no vídeo inteiro.
- Elemento que reaparece na cena seguinte mantém posição, cor e tamanho.
- Acentos (flash, punch-in, texto) no tempo forte (`PunchIn` com `fortes_ms`).
