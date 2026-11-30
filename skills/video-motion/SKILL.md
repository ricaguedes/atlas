---
name: video-motion
description: 'Acabamento, transição, texto cinético e montagem num projeto Remotion: monta a composição final `Video` (planos por rota, transições, legenda, mix.wav) e aplica motion design (legenda pop, whip, zoom-through, câmera 2.5D, glow, grão, LUT, cartela de CTA). Use na montagem do vídeo ou para "dar acabamento", "deixar profissional", "motion graphics". Also: kinetic typography, transitions, color grade, Remotion effects.'
---

# Vídeo — motion e montagem

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Pastas, JSON, rotas, transição, zona segura, `mix.wav`: `<skills>/video/references/contratos.md` (não repetidos aqui). O `criar_projeto.py` copia `assets/`: `tema.ts`, `Video.tsx` e `Root.tsx` para `src/`, o resto para `src/motion/`. Detalhes em `references/`.

## Regras numéricas (30 fps; valem sempre)

- **Duração (frames):** micro 4–7 · pop de CTA/sticker 8–12 · entrada de texto/card 12–18 · hero/logo 20–30 · saída ≈ 70% da entrada (10–13) · transição de cena 8–15 (whip 8–14) · stagger 2–4 f e orçamento total ≤ 12 f (`staggerFor`).
- **Curvas:** nada linear (só loop, rotação contínua, Ken Burns). Entrada `outExpo`; saída `inExpo`; A→B `inOutCubic`; opacidade `outCubic`; câmera `inOutCubic`. "Easy Ease" do AE = ease-out do CSS.
- **Springs medidos** (`SPRING` de `motion.ts`): `liso` damping 200 leva 23 f, então SEMPRE com `durationInFrames` 16–24; `snap` 8 f sem quique; `vida` 4% de overshoot (botão); `pop` 9%; `sticker` 13% (só elemento pequeno e lúdico). Overshoot em texto corrido: no máximo 5%.
- **Escala animada:** `interpolate(..., {output: 'perceptual-scale'})` (helper `escala`). Use as propriedades CSS `scale`, `translate`, `rotate` (não `transform:` em string).
- **Orçamento de movimento:** 1 elemento grande + 1 secundário se movendo ao mesmo tempo. Cor de destaque só na palavra ativa, no CTA ou no dado-chave. Máx. 2 famílias de fonte.
- **Cara de gerado** (cada um = corrigir): loop de respiração ou pulso no lugar de movimento (plano longo ganha revelação nova na palavra da fala); título que segue deslizando depois de pousar (pousou, fica parado); toda cena entrando igual; brilho ou partícula decorativos; o mesmo som em todo corte.
- **Medidas da marca:** tamanhos, grade de 8 px e zona segura saem de `tema.ts` (`TEMA.tipo`, `g()`, `zonaSegura`). Legenda e CTA terminam em y 1400 no 9:16 (`useZona().yTexto`), a base mais baixa permitida: rosto e produto ficam livres. Gancho, texto na tela e tempo de leitura: `video-roteiro`. Batidas e BPM: `video-audio` (`audio/batidas.json`).
- **Som:** nenhum componente toca áudio. O som é só o `audio/mix.wav` que a `Video` toca; vídeo e clipe entram `muted`.
- **API atual:** a skill oficial `remotion-best-practices` (já no projeto) vence em conflito. `<Video>`/`<Audio>` de `@remotion/media`, `objectFit` por prop, `volume` número ou `interpolate` inline (nunca callback), imagem com `<CanvasImage>`.
- Animação só por `useCurrentFrame()`. Proibido CSS transition/animation, `Math.random()` (use `random(seed)`) e `useFrame` do R3F. Duração do plano dentro de um plano: `useDuracaoPlano()`.

## Montagem: a composição `Video` (`src/Video.tsx`)

Lê em `calculateMetadata`, via `staticFile`, o shotlist e só o que ele usa (palavras, batidas, `edl` se há plano `material`, elenco e visemas se há plano `codigo`) e a LUT da marca; define duração, tamanho e fps. Prop `legenda: boolean` (padrão `true`; `--props='{"legenda":false}'` para a versão sem legenda queimada).

| rota | o que a `Video` monta |
|---|---|
| `material` | `PlanoMaterial` (`src/editar`) com o `edl` |
| `codigo` | `Plano3D` (`src/video3d`) com elenco e visemas; cores da cena = as do tema (`marcaDeTema(TEMA.cores)`, ou `TEMA.cena3d` se preenchido) |
| `ia` | clipe de `plano.midia`, mudo (`#ini-fim` em segundos opcional) |
| `motion` | componente registrado em `src/motion/planos.tsx` pelo id do plano; senão fundo da marca + `texto_tela` |
| `vfx` (lista) | componente de `src/vfx` por nome (`texto-atras` → `TextoAtras`), recebe `{plano, children}` e envolve o plano. Nome sem componente ou rota desconhecida = erro, nunca vídeo sem o efeito |

- **Transição** (regra do contrato): `Cenas` (`transicoes.tsx`) soma o T por dentro. Você passa `duracao_frames`; o plano de saída com whip/zoom (10) ou fade (12) fica T a mais, e o seguinte começa no seu `inicio_frame`. Tabela e nomes: `TRANSICAO`. Mesma direção no vídeo todo.
- **`texto_tela`**: entra com o perfil da marca (`TEMA.perfil`) depois da transição que traz o plano e sai (≈ 70% da entrada) antes de um corte. `*palavra*` vira destaque. Sobre `material`, `ia` e `codigo` fica no alto da zona segura, com scrim.
- **Último plano `motion` com `texto_tela`** (sem componente em `planos.tsx`) = `CtaFinal`: logo, ou `TEMA.nome` em texto se não houver logo, mais o CTA pelo perfil, com push-in lento (não congela no QA); os 12 f finais dissolvem no 1º quadro, para o loop. A legenda não aparece durante a cartela.
- **Legenda**: `Legenda` (`legenda.tsx`) por cima, a partir de `audio/palavras.json` (`captionsDePalavras`), até o início da cartela. Os tempos são os da linha do tempo: nenhuma correção por transição. Dentro de `<Sequence trimBefore>` use `origem="fonte"`.
- **Look da marca** (`TEMA.look`, opcional): `ativo: true` envolve os planos `motion` em `Finishing` (grão, vinheta, brilho, LUT de `marca/`). `Graded` dá a mesma grade ao material.
- Plano `motion` com cena própria (`Counter`, `LowerThird`, `Marker`, formas…): escreva em `planos.tsx`; ele recebe `{plano, duracao, atraso, saida}`.

## Escolher a receita pela intenção

| intenção | perfil (`TEMA.perfil`) | receitas |
|---|---|---|
| impacto, anúncio, oferta, hook | `impacto`: snap 8–12 f, stagger 2, desloc. 70 px | `StaggerText`, `PunchIn` na batida, `Shake` no hit, whip/`PRESET.pushCut`, `GlitchHit`, `Counter` |
| elegante, luxo, produto brilhante, calma | `luxo`: liso 24 f, stagger 4, desloc. 28 px, blur | `MaskLine`, `LogoReveal`, `ShinySweep`, `Camera25D`, `KenBurns`, fade/`CutWithLeak`, `Finishing` suave, fonte serifada |
| divertido, lúdico, jovem | `divertido`: sticker 16 f, overshoot 13% | `PopSticker`, `StaggerText by="char"`, `Marker`, whip curto, squash&stretch |
| informar, explicar | `luxo` ou `impacto` | `LowerThird`, `Counter`, `Marker`, `Scramble`, uma ideia por cena |
| material gravado | — | `Graded`, `TextBehind` (recorte do video-vfx), `RackFocus`, `KenBurns` |

No máximo 2 famílias de transição por vídeo. Corte seco na batida é o padrão; transição precisa de função (tempo, lugar, "próximo", entrar no detalhe).

## Processo

1. **Tokens.** Cores, fontes, logo e perfil vêm do design system: `python3 <skills>/design/scripts/tokens.py <tokens.json> --tema-ts src/tema.ts` (sem design system aprovado, a skill `design` o gera). À mão, só `nome` (marca sem logo), `tipo`, `legenda` e `look`. Nunca hex solto nos componentes.
2. **Styleframes** (caminho `motion`, barato; opcional nos outros; pode ir junto da aprovação do roteiro): `node <skills>/video-motion/scripts/styleframes.mjs` (dentro de `remotion/`) grava 3 stills (gancho, meio, CTA) num render só em `saidas/styleframes/sf_vNN_*.png` (nunca sobrescreve). Olhe as imagens contra a marca: cor, fonte, logo, contraste, zona segura. Ajuste o `tema.ts` antes de animar o resto.
3. **Montar.** Com `plano/shotlist.json` cronometrado e `audio/mix.wav`, a `Video` já monta tudo. Escreva em `planos.tsx` só o que o padrão não cobre.
4. **Acabamento.** Uma grade só (`Graded` ou `Finishing`). Som: `references/som-no-tempo.md` (imagem reagindo ao áudio).
5. **Ver.** `npx tsc --noEmit`; 1 still por frame-chave: hook, `inicio_frame` e meio de cada transição, uma palavra da legenda no instante do `palavras.json`, CTA e último quadro (igual ao primeiro). Corrija texto cortado ou fora da zona segura; depois prévia `--scale=0.5` e `ffprobe`.

## Componentes (`assets/`)

| arquivo | conteúdo |
|---|---|
| `Video.tsx`, `Root.tsx` | composição `Video` e a raiz (`Video` + composições da `video-editar`) |
| `contrato.ts` | tipos do shotlist, leitura dos JSON, `temporizar` (linha do tempo) |
| `planos.tsx` | registro de planos `motion` feitos à mão |
| `tema.ts` | `TEMA` (cores, fontes, `nome`, logo, perfil, `tipo`, grade, `look`), `g()`, `zonaSegura()`. Único arquivo a editar por marca |
| `motion.ts` | `EASE`, `DUR`, `SPRING`, `PERFIL`, `entrada`, `ramp`, `escala`, `staggerFor`, `framesDeBatidas`, `useDuracaoPlano` |
| `texto.tsx` | `StaggerText` · `MaskLine` · `Counter` · `Marker` · `Scramble` · `TextoTela` |
| `legenda.tsx` | `Legenda` · `captionsDePalavras` |
| `cta.tsx` | `CtaFinal` |
| `formas.tsx` | `trimPath` · `LogoReveal` · `MorphShape` · `FollowPath` |
| `graficos.tsx` | `useZona` · `SafeArea` · `Scrim` · `LowerThird` · `PopSticker` · `KenBurns` |
| `movimento.tsx` | `PunchIn`/`useBeatPulse` · `Shake` · `useWiggle` · `AnticipateMove` · `MotionBlur` · `Camera25D`/`Layer25D` |
| `efeitos.tsx` | `Gpu` · `Finishing` · `GlitchHit` · `Graded` · `ShinySweep` · `LightLeak` · `RackFocus` · `TextBehind` |
| `transicoes.tsx` | `Cenas` · `WhipScenes` · `PairScenes` · `CutWithLeak` · `TRANSICAO` · `zoomThrough()` · `PRESET` |
| `som.tsx` | `useBass` |

Testado no Remotion 4.0.548 (todos os `@remotion/*` na mesma versão; o `criar_projeto.py` instala).

## Quando ler cada reference

- `references/curvas-e-tempo.md`: converter gráfico de velocidade do AE, escolher curva/spring, números dos 12 princípios.
- `references/tipografia-e-legenda.md`: efeitos de texto por letra/palavra, peso variável, `fitText`, legenda, pares de fontes.
- `references/efeitos-e-acabamento.md`: `@remotion/effects`, grade de cor, LUT, glow, grão, motion blur, texto atrás da pessoa, custo de render.
- `references/transicoes-e-camera.md`: vocabulário de transição, Overlay, 2.5D, shake, gl-transitions.
- `references/som-no-tempo.md`: pulso no grave e nas batidas (imagem reagindo ao áudio).

## Armadilhas

- `springs` com damping ≥ 100 sem `durationInFrames` passam de 20 f e quebram a regra de entrada.
- `useVideoConfig().durationInFrames` dentro de um plano é a duração do vídeo todo: use `useDuracaoPlano()`.
- `HtmlInCanvas` ocupa o quadro inteiro e posiciona filhos em (0,0): use `Gpu`/`Finishing` (já embrulham) e ponha `SafeArea` DENTRO do efeito.
- Filhos de `MotionBlur` precisam chamar `useCurrentFrame()`; mídia (`<Video>`) não borra.
- `noise({seed: frame})`: sem seed variando o grão fica parado.
- `motionBlur` em `Transition` conflita com `enterStyle/exitStyle`; shaders exigem Chrome 157+ no Studio (o render usa o Chromium embutido).
- `fitText`/`measureText` só depois da fonte carregada; `Counter` estima por caractere para não depender disso.
- Legenda e lower third no mesmo lugar: suba o lower third (`bottom` ≥ 700) quando houver legenda.
- Overlay não pode ficar adjacente a Transition no `TransitionSeries`.
