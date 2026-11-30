# Transições e câmera

Leia quando: ligar cenas, escolher a transição certa, mover a "câmera" (2.5D, shake, push-in) ou usar presets de shader.

## Princípios

Transição tem função: tempo (fade), lugar, "próximo" (slide/wipe, sempre na mesma direção), entrar no detalhe (zoom). 8–15 f, no máximo 2 famílias. O corte seco na batida é o padrão.

**Tempo (regra do contrato):** o plano com transição de saída de T frames dura `duracao_frames + T` e o seguinte começa no seu `inicio_frame`, então a transição não adianta nada em relação ao áudio. `Cenas`, `WhipScenes` e `PairScenes` fazem a soma por dentro: passe `duracao_frames`, nunca encurte à mão. T: whip e zoom 10, fade 12, corte 0 (`TRANSICAO`). Uma transição não pode ser maior que a cena vizinha (`Cenas` a encurta); `Overlay` não soma nem subtrai e não fica adjacente a `Transition`; precisa de `TransitionSeries.Sequence` dos dois lados.

## Vocabulário

| técnica | como (arquivo) |
|---|---|
| **Corte no beat** | no frame da batida ou 1 f antes (o olho antecipa); o `cronometrar.py` já encaixa o plano na batida de `batidas.json` |
| **J-cut / L-cut** | J: o áudio da cena B entra 6–12 f antes do vídeo; L: o áudio de A continua. É decisão do mix: peça à `video-audio` (nenhum componente toca áudio) |
| **Match cut** | mesmo elemento na mesma posição/escala/forma nos dois planos: elemento no nível raiz (fora da `TransitionSeries`) ou `presentation={none()}` com layout idêntico |
| **Whip pan** | `TRANSICAO.whip` / `WhipScenes`: `slide` + `SPRING.snap` em 10 f + `motionBlur {240°, 16}`. O whoosh é do mix (automático em `whip`/`zoom`). Alternativa shader: `PRESET.whipBlur` (14 f) |
| **Zoom-through** | `TRANSICAO.zoom`: `zoomThrough()` em CSS puro, 10 f (sai 1→2,2 com fade; entra 1/2,2→1); shader `PRESET.zoomThrough` (`crossZoom`, 20 f) / `zoomInOut` / `zoomBlur` |
| **Push cut** (soco no beat) | `PRESET.pushCut` (`cutProgress 5/11`, escalas 1,04→1,07, flash branco 20% em 2 f), 11 f; funciona em Chrome/Firefox/Safari |
| **Luma wipe** | `maskImage` animado numa presentation CSS própria, `evolve()`, ou presets `wipe`, `iris`, `clockWipe` |
| **Light leak/film burn** | `CutWithLeak` (`TransitionSeries.Overlay` 20 f, não encurta); ou preset `filmBurn` |
| **Glitch** | `GlitchHit` + `Shake` + grão, 8 f |
| **Speed ramp** | `playbackRate` constante por trecho; rampa suave: pré-render com ffmpeg |

Outros presets de shader em `@remotion/transitions/*`: `dissolve`, `ripple`, `swap`, `bookFlip`, `cube`, `flip`, `linearBlur`, `dreamyZoom`, `crosswarp`. Eles são "de template": só se o brief pedir. Preview das de shader exige Chrome ≥ 157 (Safari/Firefox não); o render usa o Chromium embutido.

`makeHtmlInCanvasPresentation(shader)` porta transições do catálogo gl-transitions (GLSL ES 300, WebGL2): `draw({prevImage, nextImage, width, height, time, passedProps})`; adapte os uniforms. O Remotion já portou CrossZoom e FilmBurn.

`TransitionSeries.Transition` aceita `presentation` + `timing` (`linearTiming`/`springTiming`) e `motionBlur`; motion blur junto de `enterStyle/exitStyle/outer*/inner*` lança erro.

## Câmera 2.5D

- `Camera25D` + `Layer25D z`: contêiner com `perspective: 1200px`, filho `preserve-3d`; cada camada em `translateZ(z)` com `scale((1200−z)/1200)` para manter o tamanho de design no repouso. `overflow: hidden` no elemento da perspectiva.
- Parallax: velocidade ∝ proximidade; fundo anda 15–30% do primeiro plano; 3–5 camadas bastam. Dolly ≈ 220 px, pan ±60 px, rotação ±4° em 60–120 f inOutCubic.
- **Push-in/Ken Burns**: scale 1 → 1,06–1,10 em 60–120 f inOutCubic (`KenBurns`). Foto de baixa resolução: ≤ 1,05. Alterne in e out entre fotos seguidas; pan ≤ 3% da largura.
- **Dolly zoom (vertigo)**: dolly + FOV oposto; só com `@remotion/three`.
- **Shake de impacto**: 20–40 px, 12–14 Hz, envelope `exp(−t/6)` (12–15 f), `scale 1,04` para esconder a borda (`Shake`). **Câmera na mão** sutil: 0,5–1,2 Hz, 3–10 px, rotação ≤ 0,5° (`useWiggle`).
- **Three.js** (`@remotion/three`, `<ThreeCanvas width height>`): luz obrigatória; PROIBIDO `useFrame()` do R3F; animar só com `useCurrentFrame()`; `<Sequence layout="none">` dentro do canvas. Bom para turntable de produto brilhante (`meshPhysicalMaterial` + HDRI). Personagens e cenas 3D: skill `video-3d`.
- Efeitos 3D de imagem: `cornerPin`, `sphere`, `cylinder`, `pageTurn` (WebGPU), `skew`, `barrelDistortion`.

## Forma e ritmo

- Direção consistente: se o conteúdo "avança" para a esquerda, toda entrada vem da direita no vídeo inteiro.
- Elemento que sai de uma cena e reaparece na próxima mantém posição, cor e tamanho.
- Acentos (flash, punch-in, texto) no tempo forte (`PunchIn` com `fortes_ms`). Troca de plano e BPM: `video-roteiro` e `video-audio`.
