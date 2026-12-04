---
name: video-motion
description: 'Motion design e montagem do vídeo (HyperFrames principal, Remotion secundário): planeja o mapa de animação sobre a fala (onde entra cada animação, conceito, gatilho, câmera), monta o vídeo final (planos, transições, legenda, mix.wav) e aplica texto cinético, câmera virtual, whip e cartela de CTA. Use na montagem ou para "mapa de animação", "onde entra animação", "dar acabamento", "motion graphics". Also: animation plan, kinetic typography, HyperFrames, Remotion.'
disable-model-invocation: true
---

# Vídeo — motion e montagem

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Pastas, JSON, rotas, transição, zona segura, `mix.wav`: `<skills>/video/references/contratos.md`.

## Motor

- **HyperFrames (principal, Apache-2.0):** HTML + GSAP gerados dos JSON do plano. `python3 <skills>/video-motion/scripts/montar_hf.py <projeto>` roda o `tempo.py` (linha do tempo única), escreve `hf/index.html` (planos, câmera, mapa, legenda, cartela, transições, tema da marca), passa o lint e a **prova de montagem** (abre a página e recusa se faltar camada ou houver erro de JS: sem isso o HF renderiza sem as animações e sem avisar). `--render previa [--escala 0.5]` (rascunho), `--render final [--sem-legenda]` (qualidade máxima e sem best-effort: mídia que não carregou reprova e o erro diz qual; com `plano/roteiro.json`, recusa sem a aprovação do roteiro no `projeto.md` (`--sem-aprovacao` só por ordem do usuário, fica registrado); sem espaço para quadros PNG, cai para JPG e avisa; arquivo com o slug da pasta), `--render stills --quadros 30,90 [--pasta styleframes]`; ffprobe no fim. Componentes em `assets/hf/` (`mapa.js`: `Enfase`, `Card`, `TelaCheia`, `Pauta`, `Onda`, `Credito`; `youtube.js`: peças de vídeo longo e `Print`, `references/mapa.md` §15–16; trecho num print: `scripts/achar_trecho.py`; `receitas.js`: fundo infinito, pop-in, squash, sticker, cursor, parallax, máquina de escrever, marca-texto, contador, tremido; glossário em `references/curvas-e-tempo.md` §Técnicas). `brief.legenda: "propria"` (componente do mapa faz a legenda) desliga a camada automática. Fundo de plano `motion`: campo `fundo` do plano (ou `brief.fundo`); entrada do texto pelo perfil da marca (`divertido` = pop + squash). Plano com cena própria: `hf/planos/<plano>.js` com `window.plano_<plano> = (tl, el, p) => {…}` (`p.ini`, `p.fim` em s); item com componente próprio: `hf/mapa/<Componente>.js` que define `window.<Componente> = (tl, item) => {…}`. Versão fixa no `projeto.md` (`motor: hyperframes@…`); em dúvida de sintaxe, a skill oficial `hyperframes` vence. Tempos sempre do `timeline.json`, animação só em `tl` (timeline pausada; nada de relógio, `Math.random` ou CSS transition); estado inicial no HTML, não `tl.set` no instante 0.
- **Remotion (secundário):** 3D com personagens (`codigo`), `vfx` e projeto criado com `--motor remotion`; o `montar_hf.py` recusa esses planos e aponta para cá. O resto desta skill (componentes `.tsx`, `Video.tsx`) é o motor Remotion; as regras numéricas, o mapa e as receitas valem nos dois.

## Regras numéricas (30 fps; valem sempre)

- **Duração (frames):** micro 4–7 · pop de CTA/sticker 8–12 · entrada de texto/card 12–18 · hero/logo 20–30 · saída ≈ 70% da entrada (10–13), num movimento só · câmera 45–105 (entrada rápida sobre câmera lenta) · transição 8–15 (whip 8–14) · stagger 2–4 f, total ≤ 12 f (`staggerFor`).
- **Curvas:** nada linear (só deriva de câmera, o que segue um progresso, loop, rotação contínua). Entrada `outExpo`; saída `inExpo`; A→B e câmera `inOutCubic`; opacidade `outCubic`. "Easy Ease" do AE = ease-out do CSS.
- **Springs** (`SPRING` de `motion.ts`): `liso` damping 200 leva 23 f, então SEMPRE com `durationInFrames` 16–24 (damping ≥ 100 sem ele passa de 20 f); `snap` 8 f sem quique; `vida` 4% de overshoot (botão); `pop` 9%; `sticker` 13% (só elemento pequeno e lúdico). Texto corrido: overshoot ≤ 5%.
- **Escala:** `interpolate(..., {output: 'perceptual-scale'})` (helper `escala`). Propriedades CSS `scale`, `translate`, `rotate` (não `transform:` em string).
- **Orçamento:** 1 elemento grande + 1 secundário em movimento ao mesmo tempo. Destaque de cor só na palavra ativa, no CTA ou no dado-chave. Máx. 2 famílias de fonte.
- **Cara de gerado** (cada um = corrigir): loop de respiração ou pulso no lugar de movimento (plano longo ganha revelação nova na palavra da fala); título que segue deslizando depois de pousar; toda cena entrando igual; câmera que para e recomeça; flash de quadro inteiro sobre o apresentador; card genérico onde dava para mostrar a coisa de verdade; brilho ou partícula decorativos; o mesmo som em todo corte.
- **Medidas da marca:** tamanhos, grade de 8 px e zona segura de `tema.ts` (`TEMA.tipo`, `g()`, `zonaSegura`). Legenda e CTA terminam em y 1400 no 9:16 (`useZona().yTexto`), a base mais baixa permitida. Gancho, texto na tela e leitura: `video-roteiro`. Batidas: `video-audio` (`audio/batidas.json`).
- **Som:** nenhum componente toca áudio; só a `Video` toca `audio/mix.wav`; vídeo e clipe entram `muted`.
- **API do Remotion (secundário):** a skill oficial `remotion-best-practices` (no projeto) vence em conflito. `<Video>`/`<Audio>` de `@remotion/media`, `objectFit` por prop, `volume` número ou `interpolate` inline (nunca callback), imagem com `<CanvasImage>`.
- Remotion: animação só por `useCurrentFrame()`. Proibido CSS transition/animation, `Math.random()` (use `random(seed)`) e `useFrame` do R3F.

## Montagem no Remotion: a composição `Video` (`src/Video.tsx`)

Lê em `calculateMetadata` o shotlist e só o que ele usa (palavras, batidas, `edl` se há `material`, elenco e visemas se há `codigo`) e a LUT da marca; define duração, tamanho e fps. Prop `legenda: boolean` (padrão `true`; `--props='{"legenda":false}'` = sem legenda queimada).

| rota | o que a `Video` monta |
|---|---|
| `material` | `PlanoMaterial` (`src/editar`) com o `edl` |
| `codigo` | `Plano3D` (`src/video3d`) com elenco e visemas; cores da cena = `marcaDeTema(TEMA.cores)` ou `TEMA.cena3d` |
| `ia` | clipe de `plano.midia`, mudo (`#ini-fim` em segundos opcional) |
| `motion` | componente de `src/motion/planos.tsx` pelo id do plano; senão fundo da marca + `texto_tela` |
| `vfx` (lista) | componente de `src/vfx` por nome (contrato), envolvendo o plano. Nome sem componente ou rota desconhecida = erro, nunca vídeo sem o efeito |

- **Mapa** (`plano/mapa.json`, se existir): cada item por cima dos planos, no tempo dele, pelo `componente` registrado em `MAPA` de `src/motion/mapa.tsx` (sem `componente` = genérico do formato; nome não registrado = erro); a legenda some nas `enfase`. Sem o arquivo, a `Video` não muda.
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

1. **Tokens.** HyperFrames: o `montar_hf.py` lê os tokens da marca sozinho (projeto, `marca/` ou cliente do estúdio; avisa se cair no padrão). Remotion: `python3 <skills>/design/scripts/tokens.py <tokens.json> --tema-ts src/tema.ts`. Sem design system aprovado, a skill `design` o gera. À mão, só `nome` (marca sem logo), `tipo`, `legenda` e `look`. Nunca hex solto nos componentes.
2. **Styleframes** (caminho `motion`; opcional nos outros; pode ir com a aprovação do roteiro): `montar_hf.py <projeto> --render stills --quadros <gancho>,<meio>,<cta> --pasta styleframes` (Remotion: `node <skills>/video-motion/scripts/styleframes.mjs` em `remotion/`) grava `saidas/styleframes/sf_vNN_*.png` (nunca sobrescreve). Confira cor, fonte, logo, contraste e zona segura; ajuste o `tema.ts` antes de animar.
3. **Mapa** (todo vídeo com fala, gravada ou narrada; antes de animar): siga `references/mapa.md`. Leia a fala no tempo final (`python3 <skills>/video-motion/scripts/mapa.py falas <projeto>`), defina gancho, fechamento e densidade, proponha os itens `mo01…` (onde entra e onde não, formato, conceito nascido da fala, gatilho com ms, duração, borda no corte, câmera em palavras; storyboard no gancho), faça as 3 perguntas, `mapa.py validar <projeto>` e mostre uma linha por item. Grave `plano/mapa.json` e espere aprovar, ajustar ou riscar por número.
4. **Construir os itens aprovados** (`references/mapa.md` §11). Antes de escrever do zero, procure pronto no catálogo do HyperFrames (`references/efeitos-e-acabamento.md` §Animações prontas; `componente: "hf:<nome>"`). componente próprio (`hf/mapa/<Componente>.js`; Remotion: `src/motion/mapa.tsx`) para o conceito que o genérico não conta; stills na entrada, no gatilho e na saída de cada um; `status: feito`.
5. **Montar.** Com `plano/shotlist.json` cronometrado e `audio/mix.wav`: `montar_hf.py <projeto>` (Remotion: a `Video` monta tudo; `planos.tsx` só para o que o padrão não cobre).
6. **Acabamento** (Remotion; no HyperFrames, grão e LUT ainda não entram). Uma grade só (`Graded` ou `Finishing`); imagem reagindo ao som: `references/transicoes-e-camera.md` §Ritmo e som.
7. **Ver.** `montar_hf.py <projeto>` sem erro (Remotion: `npx tsc --noEmit`); 1 still por frame-chave (`--render stills`): hook, `inicio_frame` e meio de cada transição, uma palavra da legenda no instante do `palavras.json`, CTA e último quadro (igual ao primeiro); `mapa.py validar <projeto> --final`. Corrija texto cortado ou fora da zona segura; depois `--render previa --escala 0.5` (o script confere o `ffprobe`).

## Componentes do Remotion (`assets/*.tsx`, testados no 4.0.548, todos os `@remotion/*` na mesma versão)

- `Video.tsx`, `Root.tsx` (raiz: `Video` + composições da `video-editar`) · `contrato.ts` (tipos, leitura dos JSON, `temporizar`) · `planos.tsx` (planos `motion` à mão)
- `tema.ts`: `TEMA` (cores, fontes, `nome`, logo, perfil, `tipo`, grade, `look`), `g()`, `zonaSegura()`; único arquivo a editar por marca
- `motion.ts`: `EASE`, `DUR`, `SPRING`, `PERFIL`, `entrada`, `ramp`, `escala`, `staggerFor`, `framesDeBatidas`, `useDuracaoPlano`
- `texto.tsx`: `StaggerText` `MaskLine` `Counter` `Marker` `Scramble` `TextoTela` · `legenda.tsx`: `Legenda` `captionsDePalavras` · `cta.tsx`: `CtaFinal`
- `formas.tsx`: `trimPath` `LogoReveal` `MorphShape` `FollowPath` · `graficos.tsx`: `useZona` `SafeArea` `Scrim` `LowerThird` `PopSticker` `KenBurns`
- `movimento.tsx`: `PunchIn`/`useBeatPulse` `Shake` `useWiggle` `AnticipateMove` `MotionBlur` `Camera25D`/`Layer25D`
- `efeitos.tsx`: `Gpu` `Finishing` `GlitchHit` `Graded` `ShinySweep` `LightLeak` `RackFocus` `TextBehind`
- `mapa.tsx`: `ItensMapa` `MAPA` `PADRAO` `Enfase` `Card` `TelaCheia` + blocos `CameraVirtual` `grupoCentrado` `chegada` `saidaEstilo` `Faltando` `largura`
- `transicoes.tsx`: `Cenas` `WhipScenes` `PairScenes` `CutWithLeak` `TRANSICAO` `zoomThrough()` `PRESET` · `som.tsx`: `useBass`

## Quando ler cada reference

`references/`: `mapa.md` (etapa Mapa e construção dos itens: onde entra, formato, tempo, câmera em volta, storyboard, revisão, assets, repertório do cliente) · `curvas-e-tempo.md` (hierarquia de velocidade, curva, spring, graph editor do AE, 12 princípios) · `tipografia-e-legenda.md` (texto por letra/palavra, grupos e linhas que recentram, `fitText`, legenda, fontes) · `efeitos-e-acabamento.md` (`@remotion/effects`, grade, LUT, glow, grão, motion blur, texto atrás, custo de render) · `transicoes-e-camera.md` (transições, speed ramp, câmera virtual, 2.5D, shake, gl-transitions, ritmo e som).

## Armadilhas

- `HtmlInCanvas` ocupa o quadro inteiro e posiciona filhos em (0,0): use `Gpu`/`Finishing` (já embrulham) e ponha `SafeArea` DENTRO do efeito.
- Legenda e lower third no mesmo lugar: suba o lower third (`bottom` ≥ 700) quando houver legenda.
