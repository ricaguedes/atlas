---
name: video-motion
description: 'Acabamento, transição, texto cinético e montagem num projeto Remotion: monta a composição final `Video` (planos por rota, transições, legenda, mix.wav) e aplica motion design (legenda pop, whip, zoom-through, câmera 2.5D, glow, grão, LUT, cartela de CTA). Use na montagem do vídeo ou para "dar acabamento", "deixar profissional", "motion graphics". Also: kinetic typography, transitions, color grade, Remotion effects.'
---

# Vídeo — motion e montagem

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Pastas, JSON, rotas, transição, zona segura, `mix.wav`: `<skills>/video/references/contratos.md`. O `criar_projeto.py` copia `assets/`: `tema.ts`, `Video.tsx` e `Root.tsx` para `src/`, o resto para `src/motion/`.

## Regras numéricas (30 fps; valem sempre)

- **Duração (frames):** micro 4–7 · pop de CTA/sticker 8–12 · entrada de texto/card 12–18 · hero/logo 20–30 · saída ≈ 70% da entrada (10–13) · transição 8–15 (whip 8–14) · stagger 2–4 f, total ≤ 12 f (`staggerFor`).
- **Curvas:** nada linear (só loop, rotação contínua, Ken Burns). Entrada `outExpo`; saída `inExpo`; A→B e câmera `inOutCubic`; opacidade `outCubic`. "Easy Ease" do AE = ease-out do CSS.
- **Springs** (`SPRING` de `motion.ts`): `liso` damping 200 leva 23 f, então SEMPRE com `durationInFrames` 16–24 (damping ≥ 100 sem ele passa de 20 f); `snap` 8 f sem quique; `vida` 4% de overshoot (botão); `pop` 9%; `sticker` 13% (só elemento pequeno e lúdico). Texto corrido: overshoot ≤ 5%.
- **Escala:** `interpolate(..., {output: 'perceptual-scale'})` (helper `escala`). Propriedades CSS `scale`, `translate`, `rotate` (não `transform:` em string).
- **Orçamento:** 1 elemento grande + 1 secundário em movimento ao mesmo tempo. Destaque de cor só na palavra ativa, no CTA ou no dado-chave. Máx. 2 famílias de fonte.
- **Cara de gerado** (cada um = corrigir): loop de respiração ou pulso no lugar de movimento (plano longo ganha revelação nova na palavra da fala); título que segue deslizando depois de pousar; toda cena entrando igual; brilho ou partícula decorativos; o mesmo som em todo corte.
- **Medidas da marca:** tamanhos, grade de 8 px e zona segura de `tema.ts` (`TEMA.tipo`, `g()`, `zonaSegura`). Legenda e CTA terminam em y 1400 no 9:16 (`useZona().yTexto`), a base mais baixa permitida. Gancho, texto na tela e leitura: `video-roteiro`. Batidas: `video-audio` (`audio/batidas.json`).
- **Som:** nenhum componente toca áudio; só a `Video` toca `audio/mix.wav`; vídeo e clipe entram `muted`.
- **API atual:** a skill oficial `remotion-best-practices` (no projeto) vence em conflito. `<Video>`/`<Audio>` de `@remotion/media`, `objectFit` por prop, `volume` número ou `interpolate` inline (nunca callback), imagem com `<CanvasImage>`.
- Animação só por `useCurrentFrame()`. Proibido CSS transition/animation, `Math.random()` (use `random(seed)`) e `useFrame` do R3F.

## Montagem: a composição `Video` (`src/Video.tsx`)

Lê em `calculateMetadata` o shotlist e só o que ele usa (palavras, batidas, `edl` se há `material`, elenco e visemas se há `codigo`) e a LUT da marca; define duração, tamanho e fps. Prop `legenda: boolean` (padrão `true`; `--props='{"legenda":false}'` = sem legenda queimada).

| rota | o que a `Video` monta |
|---|---|
| `material` | `PlanoMaterial` (`src/editar`) com o `edl` |
| `codigo` | `Plano3D` (`src/video3d`) com elenco e visemas; cores da cena = `marcaDeTema(TEMA.cores)` ou `TEMA.cena3d` |
| `ia` | clipe de `plano.midia`, mudo (`#ini-fim` em segundos opcional) |
| `motion` | componente de `src/motion/planos.tsx` pelo id do plano; senão fundo da marca + `texto_tela` |
| `vfx` (lista) | componente de `src/vfx` por nome (contrato), envolvendo o plano. Nome sem componente ou rota desconhecida = erro, nunca vídeo sem o efeito |

- **Transição:** `Cenas` (`transicoes.tsx`) soma o T do contrato por dentro: passe `duracao_frames`, nunca encurte à mão. Nomes e T: `TRANSICAO`. Mesma direção no vídeo todo.
- **`texto_tela`**: entra pelo `TEMA.perfil` depois da transição que traz o plano e sai (≈ 70% da entrada) antes de um corte. `*palavra*` vira destaque. Sobre `material`, `ia` e `codigo`: no alto da zona segura, com scrim.
- **Último plano `motion` com `texto_tela`** (sem componente em `planos.tsx`) = `CtaFinal`: logo (ou `TEMA.nome` em texto) + CTA pelo perfil, push-in lento (não congela no QA); os 12 f finais dissolvem no 1º quadro (loop). Sem legenda durante a cartela.
- **Legenda**: `Legenda` (`legenda.tsx`) por cima, de `audio/palavras.json` (`captionsDePalavras`), até a cartela. Tempos da linha do tempo, sem correção por transição; dentro de `<Sequence trimBefore>`, `origem="fonte"`.
- **Look da marca** (`TEMA.look`, opcional): `ativo: true` envolve os planos `motion` em `Finishing` (grão, vinheta, brilho, LUT de `marca/`); `Graded` dá a mesma grade ao material.
- Plano `motion` com cena própria (`Counter`, `LowerThird`, `Marker`, formas…): em `planos.tsx`, recebendo `{plano, duracao, atraso, saida}`. Duração do plano dentro dele: `useDuracaoPlano()` (`useVideoConfig().durationInFrames` é a do vídeo todo).

## Escolher a receita pela intenção

| intenção | perfil (`TEMA.perfil`) | receitas |
|---|---|---|
| impacto, anúncio, oferta, hook | `impacto`: snap 8–12 f, stagger 2, desloc. 70 px | `StaggerText`, `PunchIn` na batida, `Shake` no hit, whip/`PRESET.pushCut`, `GlitchHit`, `Counter` |
| elegante, luxo, produto brilhante, calma | `luxo`: liso 24 f, stagger 4, desloc. 28 px, blur | `MaskLine`, `LogoReveal`, `ShinySweep`, `Camera25D`, `KenBurns`, fade/`CutWithLeak`, `Finishing` suave, fonte serifada |
| divertido, lúdico, jovem | `divertido`: sticker 16 f, overshoot 13% | `PopSticker`, `StaggerText by="char"`, `Marker`, whip curto, squash&stretch |
| informar, explicar | `luxo` ou `impacto` | `LowerThird`, `Counter`, `Marker`, `Scramble` |
| material gravado | — | `Graded`, `TextBehind` (recorte do video-vfx), `RackFocus`, `KenBurns` |

No máximo 2 famílias de transição por vídeo; corte seco na batida é o padrão (função das transições: `references/transicoes-e-camera.md`).

## Processo

1. **Tokens.** `python3 <skills>/design/scripts/tokens.py <tokens.json> --tema-ts src/tema.ts` (sem design system aprovado, a skill `design` o gera). À mão, só `nome` (marca sem logo), `tipo`, `legenda` e `look`. Nunca hex solto nos componentes.
2. **Styleframes** (caminho `motion`; opcional nos outros; pode ir com a aprovação do roteiro): `node <skills>/video-motion/scripts/styleframes.mjs` (em `remotion/`) grava 3 stills (gancho, meio, CTA) num render só em `saidas/styleframes/sf_vNN_*.png` (nunca sobrescreve). Confira cor, fonte, logo, contraste e zona segura; ajuste o `tema.ts` antes de animar.
3. **Montar.** Com `plano/shotlist.json` cronometrado e `audio/mix.wav`, a `Video` monta tudo; `planos.tsx` só para o que o padrão não cobre.
4. **Acabamento.** Uma grade só (`Graded` ou `Finishing`); imagem reagindo ao som: `references/som-no-tempo.md`.
5. **Ver.** `npx tsc --noEmit`; 1 still por frame-chave: hook, `inicio_frame` e meio de cada transição, uma palavra da legenda no instante do `palavras.json`, CTA e último quadro (igual ao primeiro). Corrija texto cortado ou fora da zona segura; depois prévia `--scale=0.5` e `ffprobe`.

## Componentes (`assets/`, testados no Remotion 4.0.548, todos os `@remotion/*` na mesma versão)

- `Video.tsx`, `Root.tsx` (raiz: `Video` + composições da `video-editar`) · `contrato.ts` (tipos, leitura dos JSON, `temporizar`) · `planos.tsx` (planos `motion` à mão)
- `tema.ts`: `TEMA` (cores, fontes, `nome`, logo, perfil, `tipo`, grade, `look`), `g()`, `zonaSegura()`; único arquivo a editar por marca
- `motion.ts`: `EASE`, `DUR`, `SPRING`, `PERFIL`, `entrada`, `ramp`, `escala`, `staggerFor`, `framesDeBatidas`, `useDuracaoPlano`
- `texto.tsx`: `StaggerText` `MaskLine` `Counter` `Marker` `Scramble` `TextoTela` · `legenda.tsx`: `Legenda` `captionsDePalavras` · `cta.tsx`: `CtaFinal`
- `formas.tsx`: `trimPath` `LogoReveal` `MorphShape` `FollowPath` · `graficos.tsx`: `useZona` `SafeArea` `Scrim` `LowerThird` `PopSticker` `KenBurns`
- `movimento.tsx`: `PunchIn`/`useBeatPulse` `Shake` `useWiggle` `AnticipateMove` `MotionBlur` `Camera25D`/`Layer25D`
- `efeitos.tsx`: `Gpu` `Finishing` `GlitchHit` `Graded` `ShinySweep` `LightLeak` `RackFocus` `TextBehind`
- `transicoes.tsx`: `Cenas` `WhipScenes` `PairScenes` `CutWithLeak` `TRANSICAO` `zoomThrough()` `PRESET` · `som.tsx`: `useBass`

## Quando ler cada reference

`references/`: `curvas-e-tempo.md` (curva, spring, graph editor do AE, 12 princípios) · `tipografia-e-legenda.md` (texto por letra/palavra, `fitText`, legenda, fontes) · `efeitos-e-acabamento.md` (`@remotion/effects`, grade, LUT, glow, grão, motion blur, texto atrás, custo de render) · `transicoes-e-camera.md` (transições, Overlay, 2.5D, shake, gl-transitions) · `som-no-tempo.md` (grave e batidas).

## Armadilhas

- `HtmlInCanvas` ocupa o quadro inteiro e posiciona filhos em (0,0): use `Gpu`/`Finishing` (já embrulham) e ponha `SafeArea` DENTRO do efeito.
- Legenda e lower third no mesmo lugar: suba o lower third (`bottom` ≥ 700) quando houver legenda.
