# Efeitos e acabamento

Leia para `@remotion/effects`, grade, glow/grão/glitch/brilho, motion blur, máscaras, texto atrás da pessoa ou render lento/falho.

## Como funcionam os efeitos

`@remotion/effects` (≥ 4.0.464, ~100 efeitos GPU) entra pela prop `effects={[...]}` em `<Video>` (de `@remotion/media`), `<Img>`, `<CanvasImage>`, `<Solid>`, shapes, `<AnimatedImage>`, ou em qualquer HTML dentro de `<HtmlInCanvas>` (nosso `Gpu`).

- **A ordem do array é a ordem de aplicação.**
- Efeito não anima sozinho: `progress`/`amount` calculados do frame; `seed: frame` para grão/leak vivos (sem seed variando, o grão fica parado).
- `cylinder`, `sphere`, `pageTurn` usam WebGPU.
- `HtmlInCanvas` aninhado exige Chrome 157+ (o Chromium embutido do Remotion 4.0.548 é 158: ok no render; no Studio confira `HtmlInCanvas.isNestingSupported()`). Cross-origin sem CORS some dentro do efeito.
- Pesam: `filter: blur` grande em muitos elementos, motion blur de 16 amostras, vários `HtmlInCanvas`. Um `Finishing` por cena, não por camada.

## Pipeline de grade (ordem)

1. `colorCorrection({exposure, temperature, tint, shadows, highlights, whites, blacks, contrast, saturation, vibrance})`: normaliza clipes diferentes.
2. `curves({points: [[0,0],[0.25,0.22],[0.75,0.8],[1,1]]})`: curva S suave.
3. `lut({content: cubeString})`: look (.cube 3D; 1D não). A `Video` carrega `TEMA.look.lut` (ex.: `marca/look.cube`) no `calculateMetadata` e passa a string a `Finishing`.
4. `vignette({amount: 0.3–0.5, radius: 0.6, feather: 0.4})`.
5. `noise({amount: 0.1–0.2, premultiply: true, seed: frame})`: grão.

Grão, vinheta e brilho padrão: `TEMA.look` (`ativo`, `lut`, `grao`, `vinheta`, `brilho`). Mesma grade em todos os clipes unifica material misturado (`Graded`). Produto brilhante: preserve pele e especulares (highlights −0,1 a −0,2), vibrance > saturation, temperatura levemente quente.

## Receitas de efeito

| efeito | ajuste | componente |
|---|---|---|
| glow | `radius 20, intensity 0.4–0.9, threshold 0.65–0.8` (só o claro brilha) | `Finishing` |
| aberração cromática | fixa 1–3 px = lente; pico 6–20 px em 6–8 f no corte = glitch limpo | `GlitchHit` |
| grão | `amount 0.12–0.2`, `seed` = frame | `Finishing`, `Graded` |
| brilho varrendo (metal polido, logo) | `shine({progress, angle: 30})`, 25–30 f | `ShinySweep` |
| light leak | `lightLeak({seed, hueShift, progress})` em `<Solid>` | `LightLeak` |
| rastro de luz | `lightTrail({direction, distance, decay, samples})` em texto veloz | — |
| rack focus | `blur()` na camada fora de foco, 0 ↔ 8–14 px | `RackFocus` |

## Motion blur

`MotionBlur` (`HtmlInCanvasMotionBlur`): shutter 180°, `samples` 8 (até 64); 360° = máximo, 0 = desliga. Cada amostra recebe frame fracionado: filhos DEVEM chamar `useCurrentFrame()`; `<Video>` e GIF não borram. Só em elemento rápido (entrada de 10–14 f). Em transição: `motionBlur={{shutterAngle: 180–240, samples: 16}}`. `CameraMotionBlur` e `Trail` estão marcados "não recomendado".

## Máscaras e sombras

- Luma wipe macio: `maskImage` com gradiente animado (borda ~15%). Sombra: `dropShadow`/`longShadows`. Pai com blend mode precisa de `isolation: isolate`.

## Texto atrás da pessoa

Com `vfx: ["texto-atras"]`, a video-vfx entrega em `gerado/vfx/` a base e a pessoa com alpha (`@remotion/video-matting`). Empilhe com `TextBehind`: `fundo` (original ou base) → texto → `frente` (`<Video transparent>`). Still no frame em que a pessoa cruza o texto: cabelo e mão é onde o recorte falha; `blur` de 1–2 px no alpha se preciso.

## Pós-processamento customizado

Só quando nenhum efeito pronto resolve: `createEffect()` (2D/WebGL2/WebGPU) ou `<HtmlInCanvas onPaint>` (Canvas2D).

## Outras fontes de movimento pronto

- **Lottie** (`@remotion/lottie`): ícones, stickers, confete e loaders prontos; exportar do AE perde efeitos, blend modes, 3D e texto. JSON com `delayRender`/`continueRender`.
- **Elements** (`npx remotion elements use <url> --composition <id>`, ≥ 4.0.543): captions, lower thirds, fundos. Índice markdown de bibliotecas: `/llms.txt` do site.
- Skia é experimental (prefira `HtmlInCanvas`); Rive aceita `effects`.
