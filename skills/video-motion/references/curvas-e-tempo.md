# Curvas e tempo

Leia ao escolher easing/spring ou duração, ao converter do graph editor do After Effects ou quando o pedido usar o nome de uma técnica (§Técnicas).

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

## Técnicas com nome (o que pedem → como fazer)

HF = `assets/hf/receitas.js` (`Receitas.*`, num `hf/planos/<plano>.js` ou componente do mapa); campo `fundo` do plano (ou `brief.fundo`) liga o fundo sem código. Rem = componente do Remotion.

| pedem | o que é | números | HF | Rem |
|---|---|---|---|---|
| fundo xadrez rolando, scrolling checkerboard, infinite pattern | padrão que desliza sem emenda | ~1 ladrilho a cada 2 s, diagonal; desloca um múltiplo inteiro do ladrilho (loop perfeito) | `fundo: "xadrez"` (também `grade`, `pontos`, `listras`, `gradiente`) | CSS + `interpolate` linear |
| seamless loop | último quadro emenda no primeiro | duração = múltiplo do período; nada com curva no fim | `Receitas.fundo` já fecha | `extrapolateRight: 'wrap'` |
| subtle background motion | fundo "respira" ou gira | escala 1 ↔ 1,04 em `sine.inOut`; giro ≤ 5° no plano todo | `fundo: {respirar: true, girar: 4}` | `KenBurns` |
| pop-in, pop-up | surge crescendo rápido | 10–19 f, opacidade 4 f | `Receitas.popIn(tl, el, t, forca)` | `PopSticker` |
| overshoot, bounce | passa do tamanho e volta | vida 4%, pop 9%, sticker 13% (`back.out` 1,2 / 1,7 / 2,6) | `forca` 1/2/3 | `SPRING.vida/pop/sticker` |
| squash & stretch | achata e estica com volume constante | k 0,10–0,18, 16 f, só elemento lúdico | `Receitas.squash` | `PopSticker` |
| sticker, colagem, collage, recorte | foto recortada com contorno branco | contorno 6–10 px, sombra sólida curta, giro sorteado ±8°, 3–5 por tela | `Receitas.sticker(tl, img, t, semente)` | `Sticker` (video-vfx) |
| parallax, 2.5D | camadas em velocidades diferentes | fundo 30% da velocidade da frente | `Receitas.parallax` | `Camera25D`, `Parallax` (vfx) |
| cursor animado, clique | ponteiro anda em arco e clica | arco acima da reta; clique afunda 18% em 3 f e volta com mola; onda 14 f | `Receitas.cursor(tl, pai, pontos)` | `FollowPath` + `PunchIn` |
| máquina de escrever, typewriter | letras aparecem uma a uma | ~23 letras/s, cada uma com borda suave | `Receitas.maquina` | `StaggerText by="char"` |
| marca-texto, highlight | faixa passa por trás da palavra | 12 f, `power2.out`, na palavra dita | `Receitas.marcador`; num print: componente `Print` | `Marker` |
| zoom no personagem, negativo, P&B, frito, alarme vermelho, tremida, bordas do lance | efeitos de câmera e cor com significado fixo | um por momento; números na skill `video-gameplay` (vídeo longo) | `foco` com `entrada`; componentes `Efeito`, `Encolhe` | — |
| notícia em colagem, print de documentário | a câmera mergulha no trecho, marca-texto varre, círculo à mão fecha | mergulho 2,5–3× em ~0,6 s; varredura ~1 s; círculo ~0,7 s; deriva até o corte | componente `Print` (`mapa.md` §15–16) | — |
| contador, número subindo | sobe e trava no valor real | 1–1,5 s `power3.out`, formato pt-BR; só número real | `Receitas.contador` | `Counter` |
| tremido de desenho, boil, on twos | traço "vivo" de animação à mão | troca a cada 2 quadros (12 fps), ±1–2 px | `Receitas.tremido` | `random(seed)` por bloco de 2 f |
| texto cinético, kinetic typography | palavras entram no ritmo da fala | 6–12 f por palavra, recentrando | `Enfase` (mapa) | `StaggerText`, `Enfase` |
| cascata, stagger | irmãos entram em sequência | 2–4 f entre eles, total ≤ 12 f | `stagger` do GSAP | `staggerFor` |
| máscara, reveal, wipe | revela por um corte que anda | 12–18 f `expo.out` | `clip-path` no `tl` | `MaskLine` |
| punch-in, zoom na palavra | aproxima de repente na ênfase | +5–7%, assenta em ~0,3 s | câmera do mapa (`punch`) | `PunchIn` |
| whip, chicote | troca de cena num giro rápido | T 10 f, mesma direção no vídeo todo | `transicao_saida: "whip"` | `TRANSICAO.whip` |
| speed ramp | acelera, corta no quadro mais rápido, freia | `power4.in` ~1 s → `expo.out` ~1,5 s, velocidades casadas | `tl` (`transicoes-e-camera.md`) | `PRESET.pushCut` |
| movimento "de colagem", em degraus, 12 fps | elemento anda em micro-paradas sobre curva suave; câmera lisa | 12 passos/s | `ease: Receitas.degraus("back.out(1.6)", dur)` | `posterize` |
| círculo de destaque | círculo da cor de destaque abre por trás do assunto | 0,30 → 0,72 → 0,94 → 1 em ~0,45 s | `Receitas.circulo` | `scale` em degraus |
| seta desenhada, callout | traço curvo se desenha e a ponta toca o assunto; rótulo ≤ 3 palavras | 12 f, em degraus | `Receitas.seta` | `trimPath` |
| chão 3D, palco com grade, cards flutuando | grade deitada em perspectiva some no horizonte e corre para a câmera; cartões (foto, print, logo) pairam em profundidades diferentes | grade ~64° de inclinação; cartões em 2–3 profundidades, câmera lateral lenta (parallax) | `fundo: "chao"` + `Receitas.parallax`/`popIn` | `perspective` + `rotateX` |
| círculo à mão, caneta no print, hand-drawn circle | elipse de caneta se desenha em volta do número ou frase da prova e passa do ponto de partida | 15 f `power2.inOut`, ~1,15 volta, traço 6 px; depois do marca-texto, nunca junto | `Receitas.contorno(tl, pai, t, x, y, w, h)` | `trimPath` |
| rótulo apontado, "EU", seta fina com nome | fio fino sai da pessoa e termina numa etiqueta de 1–2 palavras | fio 8 f, etiqueta com pop leve no fim dele | `Receitas.rotulo(tl, pai, t, x, y, "texto")` | `evolvePath` + `PopSticker` |
| crédito, lower third, nome e cargo | nome em caixa-alta sobe por máscara; cargo menor em serifa itálica na cor de destaque, 4 f depois | 12 f `expo.out`; fica 2–3 s ou até o corte | `Receitas.nome(tl, pai, t, x, y, nome, cargo)` | `MaskLine` |
| checklist, pauta do dia, item riscado | lista fixa num canto que volta ao longo do vídeo; o item feito é riscado | traço 8 f e o texto apaga a 55% | `Receitas.riscar(tl, el, t)`; pauta pronta: componente `Pauta` (`mapa.md` §15) | `interpolate` na largura |
| objeto na cena, "como se estivesse lá", 3D na gravação | o gráfico mora dentro da imagem: anda com o punch e o zoom, em perspectiva, sem spoiler do que vem | entra girando ~4× o ângulo final em 18 f `expo.out`; ângulo final 12–18° | item com `na_cena: true` | dentro de `Camera` |
| crédito preso ao rosto, motion tracking de cabeça, nome que segue a pessoa | nome e cargo ao lado da cabeça andando com ela | ~1,9 largura de rosto do centro, olhos; atraso ≤ 1 quadro | componente `Credito`; qualquer item: `"ancora": "rosto"` | — |
| legenda ao lado do rosto, legenda inclinada | legenda presa ao rosto de quem fala, girada para ele | ~0,7 altura de rosto do centro; 10–20° | `brief.legenda_posicao: "rosto"` | — |
| placar, capítulo "PARTE N", palavra-conceito, flash, moldura de piada, borda de tensão, tarjas, zoom no HUD | peças de vídeo longo do YouTube | números na skill `video-gameplay` (vídeo longo) | componentes de `mapa.md` §16; câmera `foco` | — |
| onda de áudio, waveform, visualizador | linha que pulsa com a fala na base do quadro | nível por quadro, histórico correndo para a esquerda | componente `Onda` | `visualizeAudio` |
| plano contínuo, one take, match cut, "um vira o outro" | algo da cena sobrevive e vira a próxima (sem corte) | 0,5–0,9 s `power3.inOut`; troca no meio | `Receitas.vira(tl, de, para, t)`; `saida: "vira"` no mapa | `MorphShape`/`FollowPath` |
| explicador em colagem | papel, cartões, recortes, círculo como fio | `mapa.md` §13 | receitas acima | — |
| easing, ease in/out, curva Bézier, graph editor | aceleração e freio em vez de velocidade constante | tabela acima e §Graph editor | ease do GSAP (`expo.out`…) | `EASE` |

Combinação que funciona (estilo `sticker-colagem`): fundo `xadrez` rolando + recortes com `sticker` em cascata de 8 f + `squash` no pouso + texto com `popIn` forte + cursor clicando no CTA. Estilo de cada marca e o resto do catálogo: `<skills>/design/references/estilos.md`.
