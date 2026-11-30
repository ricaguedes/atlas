# Efeitos e acabamento

Leia quando: aplicar `@remotion/effects`, unificar a cor do material, fazer glow/grão/glitch/brilho, motion blur, máscaras, texto atrás da pessoa, ou diagnosticar render lento/falho.

## Como funcionam os efeitos

`@remotion/effects` (desde 4.0.464) tem ~100 efeitos GPU (glow, noise, vignette, chromaticAberration, colorCorrection, curves, levels, lut, lightLeak, shine, lightTrail, evolve, blur, dropShadow, longShadows, cornerPin, sphere...). Aplicam-se pela prop `effects={[...]}` em `<Video>` (de `@remotion/media`), `<Img>`, `<CanvasImage>`, `<Solid>`, shapes, `<AnimatedImage>`, ou em qualquer HTML dentro de `<HtmlInCanvas>` (nosso `Gpu`).

- **A ordem do array é a ordem de aplicação.**
- Efeito não anima sozinho: passe `progress`/`amount` calculado do frame; `seed: frame` para grão/leak vivos.
- O renderer `angle` já vem no `remotion.config.ts` do projeto. `cylinder`, `sphere`, `pageTurn` usam WebGPU.
- `HtmlInCanvas` aninhado exige Chrome 157+ (o Chromium embutido do Remotion 4.0.548 é 158: ok no render; no Studio confira `HtmlInCanvas.isNestingSupported()`). Cross-origin sem CORS some dentro do efeito.
- Custo: `filter: blur` grande em muitos elementos, motion blur de 16 amostras e vários `HtmlInCanvas` pesam. Um `Finishing` por cena, não por camada.

## Pipeline de grade (ordem)

1. `colorCorrection({exposure, temperature, tint, shadows, highlights, whites, blacks, contrast, saturation, vibrance})`: normaliza clipes diferentes.
2. `curves({points: [[0,0],[0.25,0.22],[0.75,0.8],[1,1]]})`: curva S suave.
3. `lut({content: cubeString})`: look (.cube 3D; 1D não). A `Video` carrega `TEMA.look.lut` (ex.: `marca/look.cube`) no `calculateMetadata` e passa a string a `Finishing`.
4. `vignette({amount: 0.3–0.5, radius: 0.6, feather: 0.4})`.
5. `noise({amount: 0.1–0.2, premultiply: true, seed: frame})`: grão.

Grão, vinheta e brilho padrão vêm de `TEMA.look` (a assinatura visual do cliente: `ativo`, `lut`, `grao`, `vinheta`, `brilho`). Mesma grade em todos os clipes unifica material de celular misturado (`Graded`). Produto brilhante: preserve pele e especulares (highlights −0,1 a −0,2), vibrance > saturation, temperatura levemente quente.

## Receitas de efeito

| efeito | ajuste | componente |
|---|---|---|
| glow | `radius 20, intensity 0.4–0.9, threshold 0.65–0.8` (só o claro brilha) | `Finishing` |
| aberração cromática | fixa 1–3 px = lente; pico 6–20 px em 6–8 f no corte = glitch limpo | `GlitchHit` |
| grão | `amount 0.12–0.2`, `seed` = frame | `Finishing`, `Graded` |
| brilho varrendo (metal polido, logo) | `shine({progress, angle: 30})`, 25–30 f | `ShinySweep` |
| light leak | `lightLeak({seed, hueShift, progress})` em `<Solid>` | `LightLeak` |
| wipe com borda macia | `evolve({progress, direction, feather})` ou `maskImage` com gradiente animado | — |
| rastro de luz | `lightTrail({direction, distance, decay, samples})` em texto veloz | — |
| rack focus | `blur()` na camada fora de foco, 0 ↔ 8–14 px | `RackFocus` |

## Motion blur

`MotionBlur` (`HtmlInCanvasMotionBlur`): shutter 180° (padrão de cinema; exposição = (ângulo/360)/fps), `samples` 8 (até 64); 360° = máximo, 0 = desliga. Cada amostra recebe um frame fracionado: filhos DEVEM chamar `useCurrentFrame()`. `<Video>` e GIF reaproveitam o frame. Use só em elemento rápido (entrada de 10–14 f). Em transição: `motionBlur={{shutterAngle: 180–240, samples: 16}}`. `CameraMotionBlur` e `Trail` estão marcados "não recomendado".

## Máscaras e sombras

- `maskImage: linear-gradient(90deg, #000 p%, transparent p+15%)` animado = luma wipe com borda macia. Texto vazado por vídeo: `background-clip: text` + `color: transparent`.
- Sombra: `dropShadow({radius, offsetX, offsetY, opacity})`; sombra longa: `longShadows`. Pai com blend mode precisa de `isolation: isolate`.

## Texto atrás da pessoa

`@remotion/video-matting` (`separateVideoLayers`) gera dois WebM: base (fundo) e foreground (pessoa com alpha). Quando a rota do plano tem `vfx: ["texto-atras"]`, o video-vfx entrega os arquivos em `gerado/vfx/` (contratos). Empilhe com `TextBehind`: `fundo` (vídeo original ou base) → texto → `frente` (alpha, via `<Video>` com `transparent`). Teste um still no frame em que a pessoa cruza o texto: borda do cabelo e mão são onde o recorte falha; suavize com `blur` de 1–2 px no alpha se necessário.

## Pós-processamento customizado

`createEffect()` (2D/WebGL2/WebGPU) para efeito próprio reutilizável; `<HtmlInCanvas onPaint>` para Canvas2D. Só quando nenhum dos ~100 efeitos resolve.

## Outras fontes de movimento pronto

- **Lottie** (`@remotion/lottie`, `<Lottie animationData>`): serve para ícones, stickers, confete e loaders prontos. Exportar do AE perde efeitos, blend modes, 3D e texto: para "fazer AE" use efeitos e shapes. Carregue o JSON com `delayRender`/`continueRender`.
- **Elements** (`npx remotion elements use <url> --composition <id>`, ≥ 4.0.543): captions, lower thirds, fundos. Índice markdown de bibliotecas: `/llms.txt` do site.
- **Skia/Rive**: Skia é experimental; `HtmlInCanvas` cobre quase tudo com menos atrito. Rive aceita `effects`.
