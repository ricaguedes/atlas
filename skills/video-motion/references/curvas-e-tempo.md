# Curvas e tempo

Leia quando: escolher easing/spring de um movimento novo, converter o que se faria no graph editor do After Effects, ou decidir duração.

## Valor × velocidade

- O olho lê a **velocidade**, não a posição. O "snap" profissional é pico de velocidade logo no início e cauda longa (outExpo/outQuint). Curva "gorda" no meio = peso (inOutCubic). Linear = robótico.
- Entrada = ease-out forte. Saída = ease-in, ≈ 70% da duração da entrada. A→B na tela = in-out. Elemento que "chega e fica" = outExpo. Propriedade que muda sem deslocar (opacidade, cor) = outCubic ou in-out suave, nunca expo.
- Escala linear parece desacelerar quanto maior fica: use `output: 'perceptual-scale'`.
- Distância maior pede duração um pouco maior (não proporcional): 1080 px ≈ 15–20 f com expo.

## Graph editor do AE → bezier

`cubic-bezier(x1,y1,x2,y2)`: x = influência; y/x = velocidade relativa à média. x1 = influência de saída do 1º keyframe; 1−x2 = influência de entrada do 2º. Ex.: `outExpo (0.16,1,0.3,1)` = saída com 16% de influência e 6× a velocidade média, chegada com 70% e velocidade 0.

| nome (`EASE`) | bezier | uso |
|---|---|---|
| outExpo | 0.16,1,0.3,1 | entrada padrão (texto, card, logo) |
| outQuint | 0.22,1,0.36,1 | entrada mais suave |
| outCubic | 0.33,1,0.68,1 | opacidade, ajuste pequeno |
| inExpo | 0.7,0,0.84,0 | saída |
| inOutExpo | 0.87,0,0.13,1 | A→B dramático, whip, wipe |
| inOutCubic | 0.65,0,0.35,1 | deslocamento neutro, câmera, Ken Burns |
| outBack | 0.34,1.56,0.64,1 | overshoot ~10% (pop) |
| inBack | 0.36,0,0.66,-0.56 | antecipação |
| aeEasyEase | 0.333,0,0.667,1 | paridade com F9 |
| m3Emphasized | 0.2,0,0,1 | UI premium |

## Springs

Medidos a 30 fps (assentamento a 99,5%): ver `SPRING` em `motion.ts` e a regra em `SKILL.md`. Outros medidos: `{damping:14, stiffness:180}` 21 f/14,6%; `{damping:8, stiffness:100}` 36 f/25% (evitar). A API é `spring({frame, fps, delay, durationInFrames, config})`; com `durationInFrames` a mola é esticada ou comprimida. `measureSpring()` dá a duração para dimensionar `<Sequence>`. `Easing.spring(config)` roda dentro de `interpolate` com vários keyframes. Em `springTiming` de transição use `durationRestThreshold: 0.001`. Spring devolve 0→1: mapeie com `interpolate(s, [0,1], [a,b])`.

## Keyframes

- Array de easings no `interpolate` tem **n−1** itens (um por segmento).
- Hold keyframe: `Easing.step1` ou `posterize`.
- `interpolate` não faz cor (use `interpolateColors`).
- `wiggle(f,a)` do AE = `noise2D(seed, t*freq, 0)*amp` (`@remotion/noise`, em [−1,1], determinístico).
- `loopOut()` = `frame % periodo` ou `extrapolateRight: 'wrap'`.

## 12 princípios: só os números

1. **Squash & stretch**: `scaleX = 1+k`, `scaleY = 1/(1+k)`, k 0,10–0,18, volta a 1 no pouso (`PopSticker`); só em elemento lúdico.
2. **Antecipação**: recuo de 3–5% do deslocamento em 3–4 f (`AnticipateMove`).
3. **Staging**: o fora de foco desfoca 6–10 px e cai a 50% (`RackFocus`).
5. **Follow-through**: filhos chegam 2–6 f depois do pai.
7. **Arcos**: x outExpo e y inOutCubic, ou `getPointAtLength` em path curvo (`FollowPath`).
10. **Exagero** contido: overshoot ≤ 5–10%, pico de escala 1,05–1,12.
12. **Apelo**: tokens de marca e grade de 8 px (`tema.ts`).

## Tabela AE → Remotion (só o que não é óbvio)

| After Effects | Remotion |
|---|---|
| Overshoot/bounce (expressão) | `spring` subamortecido, `Easing.back`, bezier com y > 1 |
| Time remap | `playbackRate` ou mapa de frames; rampa de velocidade: pré-processar com ffmpeg |
| Mask / Track Matte | `clipPath`, `mask-image`, SVG `<mask>`, `background-clip:text` |
| Adjustment layer | `Gpu`/`HtmlInCanvas` com `effects` |
| Shape layer + Trim Paths | SVG + `trimPath`/`evolvePath` |
| Camera + 3D layers | `perspective` + `translateZ` (`Camera25D`) ou `@remotion/three` |
| Motion Blur (shutter) | `MotionBlur` (180°, 8 amostras) |
| Essential Graphics/MOGRT | props + schema zod + `calculateMetadata` |
