# Transições e câmera

Leia para ligar cenas, escolher transição, mover a câmera (virtual, 2.5D, shake, push-in), usar shaders ou fazer a imagem reagir ao som.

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
| **Speed ramp** | troca de cena: seção abaixo. No material gravado: `playbackRate` constante por trecho; rampa suave: pré-render com ffmpeg |

Outros shaders de `@remotion/transitions/*` (`dissolve`, `ripple`, `cube`, `crosswarp`…) têm cara de template: só se o brief pedir. Preview de shader exige Chrome ≥ 157 (o render usa o Chromium embutido).

`makeHtmlInCanvasPresentation(shader)` porta transições do gl-transitions (GLSL ES 300, WebGL2): `draw({prevImage, nextImage, width, height, time, passedProps})`; adapte os uniforms.

`TransitionSeries.Transition` aceita `presentation` + `timing` (`linearTiming`/`springTiming`) e `motionBlur`; motion blur junto de `enterStyle/exitStyle/outer*/inner*` lança erro.

## Speed ramp na troca de cena

- A cena que sai acelera numa direção (`power4.in`, ~1 s), desfoque direcional no pico, **corte no frame mais rápido**; a nova chega na mesma direção e velocidade e freia longa (`expo.out`, ~1,5 s) sem parar seco.
- **Velocidade casada no corte:** final do `power4.in` = 4·D/T; inicial do `expo.out` ≈ 6,93·D/T. Ex.: saída 700 px em 1 s → 2.800 px/s; chegada 560 px em 1,5 s → ~2.590 px/s.
- **Percurso** (1080 px de largura): ~700 px na saída e ~560 px na chegada, para o conteúdo ainda estar no quadro no corte; com ~1.300 px ele some antes e sobram frames vazios. A cena nova já chega com o principal no quadro; detalhes em cascata ~0,2 s depois.
- Movimento rápido no mesmo mundo: o que sai acelera, o que entra freia, mesma direção, um pouco mais de 20 f (menos fica duro). Varie o tipo de troca; nunca a mesma em sequência.

## Câmera virtual (dentro da animação)

- **Aproximação e deriva em camadas, correndo juntas** (`CameraVirtual` de `mapa.tsx`): o contêiner de fora faz a aproximação ou o recuo com ease-out (`power2.out`–`circ.out`, 1,5–3,5 s); o de dentro deriva linear a cena inteira, no mesmo sentido. Ease-out que termina parado seguido de um linear zera a velocidade e o zoom engasga.
- **Fluida, nunca para-e-recomeça:** a câmera "truncada" (vários movimentos que começam e terminam parados) é o que mais parece amador. Um movimento emenda no outro sem a velocidade chegar a zero; depois de um movimento rápido a chegada emenda no seguinte. Recuo que revela segue recuando devagar, não volta.
- O conteúdo principal começa centrado no quadro, mesmo com o zoom maior; o recuo revela o resto e recentra.
- Zoom num detalhe: corte seco (o close entra 5–10% maior e assenta em ~0,3 s), zoom contínuo com speed ramp (pico em ~30%) ou corte com rampa leve (+5% em ~0,2 s `power4.in` → corte → chega ~6% antes do alvo, `expo.out` ~0,42 s). Num elemento (ícone, card) a aproximação contínua lê melhor que o corte.
- Fundo e frente se movem pouco e na periferia (cantos, bordas); nunca atravessam a área de interesse.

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

## Ritmo e som

Som em si (sfx, trilha, mix, BPM): skill `video-audio`. Imagem reagindo ao áudio:
- **Grave** (`useBass`): `useWindowedAudioData` + `visualizeAudio({numberOfSamples: 128})`, média dos 32 primeiros bins → `scale: 1 + 0,5 * bass`; `src` = `audio/mix.wav`. Dentro de `<Sequence>` o frame vem do pai.
- **Batidas:** `audio/batidas.json` chega em `dados.batidas` (plano de `planos.tsx` lê com `lerJson`); `framesDeBatidas(ms)` converte. `useBeatPulse(ms, decayMs)` dá pulso 0→1 que cai exponencial; `PunchIn` usa (amount 0,04–0,08) com `fortes_ms`. Corte e acento na batida ou 1 f antes (o olho antecipa); transição ≤ 1 batida.
