# Curvas e tempo

Leia ao escolher easing/spring ou duração, ou ao converter do graph editor do After Effects.

## Valor × velocidade

- O olho lê a **velocidade**: "snap" = pico logo no início e cauda longa (outExpo/outQuint); curva gorda no meio = peso (inOutCubic).
- Propriedade que muda sem deslocar (opacidade, cor): outCubic ou in-out suave, nunca expo.
- Distância maior pede duração um pouco maior (não proporcional): 1080 px ≈ 15–20 f com expo.

## Hierarquia de velocidade

O contraste é o que dá fluidez: **entrada rápida sobre câmera lenta**.

| camada | tempo | curva |
|---|---|---|
| elemento entrando | ~15 f; opacidade e foco antes, 6–10 f | posição/escala ease-out; opacidade `outExpo` curto |
| elemento saindo | ≈ 70% da entrada, **um movimento só** (cai ou encolhe + desfoque + fade) | `inExpo`/`power3.in`; ou carregado pela câmera/troca de cena |
| texto | 6–12 f por palavra | — |
| grupo se reorganizando | palavras 15 f; cards 21 f | `power3.out`; `power2.out` |
| câmera | 1,5–3,5 s | aproximação ease-out; deriva linear |
| escurecer/desfocar o fundo | ~14 f | `power1.inOut` |
| punch num detalhe | 1–1,7 s, pico em ~30% | in-out assimétrico (`expo.in` curto + `expo.out` longo) |
| passo de carrossel | 13 f + ~7 f parado | `power4.inOut` |
| secundário | contínuo, com propósito | linear |

Cascata de 2–4 f entre irmãos, e o próximo começa antes de o anterior assentar: vira um movimento contínuo. Cursor anda em arco; clique afunda e volta com mola.

## Graph editor do AE → bezier

`cubic-bezier(x1,y1,x2,y2)`: x = influência, y/x = velocidade relativa à média; x1 = influência de saída do 1º keyframe, 1−x2 = de entrada do 2º (`outExpo` 0.16,1,0.3,1 = saída 16% a 6× a média, chegada 70% a velocidade 0).

Valores em `EASE` (`motion.ts`). Uso: `outExpo` entrada padrão · `outQuint` entrada mais suave · `outCubic` opacidade, ajuste pequeno · `inExpo` saída · `inOutExpo` A→B dramático, whip, wipe · `inOutCubic` deslocamento neutro, câmera, Ken Burns · `outBack` overshoot ~10% (pop) · `inBack` antecipação · `aeEasyEase` F9 do AE · `m3Emphasized` UI premium.

## Springs

Medidos a 30 fps (assentamento a 99,5%); os padrão estão no `SKILL.md`. Outros: `{damping:14, stiffness:180}` 21 f/14,6%; `{damping:8, stiffness:100}` 36 f/25% (evitar). `spring({frame, fps, delay, durationInFrames, config})`: `durationInFrames` estica ou comprime a mola. `measureSpring()` dá a duração para dimensionar `<Sequence>`. `Easing.spring(config)` roda dentro de `interpolate` com vários keyframes. Em `springTiming` de transição use `durationRestThreshold: 0.001`. Spring devolve 0→1.

## Keyframes

- Array de easings no `interpolate`: **n−1** itens. Hold: `Easing.step1` ou `posterize`. Cor: `interpolateColors`.
- `wiggle(f,a)` do AE = `noise2D(seed, t*freq, 0)*amp` (`@remotion/noise`); `loopOut()` = `frame % periodo` ou `extrapolateRight: 'wrap'`.

## 12 princípios: só os números

1. **Squash & stretch**: `scaleX = 1+k`, `scaleY = 1/(1+k)`, k 0,10–0,18, volta a 1 no pouso (`PopSticker`); só em elemento lúdico.
2. **Antecipação**: recuo de 3–5% do deslocamento em 3–4 f (`AnticipateMove`).
3. **Staging**: o fora de foco desfoca 6–10 px e cai a 50% (`RackFocus`).
5. **Follow-through**: filhos chegam 2–6 f depois do pai.
7. **Arcos**: x outExpo e y inOutCubic, ou `getPointAtLength` em path curvo (`FollowPath`).
10. **Exagero** contido: overshoot ≤ 5–10%, pico de escala 1,05–1,12.
12. **Apelo**: tokens de marca e grade de 8 px (`tema.ts`).

No HyperFrames (GSAP): `outExpo` = `expo.out`, `inExpo` = `expo.in`, `inOutCubic` = `power2.inOut`, `outCubic` = `power2.out`, linear = `none`; spring vira `back.out(1.4)` (vida/pop) ou `elastic` só no sticker.

## AE → Remotion

| After Effects | Remotion |
|---|---|
| Time remap | `playbackRate` ou mapa de frames; rampa de velocidade: pré-processar com ffmpeg |
| Adjustment layer | `Gpu`/`HtmlInCanvas` com `effects` |
| Shape layer + Trim Paths | SVG + `trimPath`/`evolvePath` |
| Camera + 3D layers | `perspective` + `translateZ` (`Camera25D`) ou `@remotion/three` |
| Motion Blur (shutter) | `MotionBlur` (180°, 8 amostras) |
| Essential Graphics/MOGRT | props + schema zod + `calculateMetadata` |
