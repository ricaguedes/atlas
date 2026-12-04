# Tipografia e legenda

Leia para texto além do `StaggerText`/`MaskLine`, legenda, fontes ou tamanhos.

## Unidades e stagger

- Letras: `Intl.Segmenter('pt-BR', {granularity: 'grapheme'})` (nunca `split('')`: quebra acento e emoji). Palavras: `split(' ')`. Linhas: quebras explícitas ou `fitText`/`measureText` de `@remotion/layout-utils`.
- Mantenha `whiteSpace: 'pre'` e `display: 'inline-block'` para animar `translate/scale/rotate/filter` por unidade.
- Atraso: linear, do centro, reverso, `random(\`k${i}\`)` (determinístico) ou com easing na distribuição. Stagger por letra 1–2 f; por palavra 2–4 f; total ≤ 12 f.

## Revelações

| revelação | como |
|---|---|
| slide-up com máscara | `overflow:hidden` no pai, `translate: 0 110% → 0` (`MaskLine`) |
| blur-in | `filter: blur(12px→0)` + opacidade (`StaggerText`, perfil luxo/impacto) |
| scale-pop | spring subamortecido 0,85 → 1 (`SPRING.pop`) |
| decode | `random(seed+frame)` sobre um charset até o frame de travar (`Scramble`) |
| marca-texto/sublinhado/círculo | `@remotion/rough-notation` (`Marker`) |

## Grupos e linhas que chegam aos poucos

- **Grupo que chega em sequência fica centrado como um só:** o 1º nasce no centro; a cada chegada o grupo inteiro desliza até recentrar (`grupoCentrado` de `mapa.tsx`: as curvas se somam, nunca para e recomeça). Nunca deixe o 1º sozinho deslocado, esperando o espaço do próximo.
- **Linha no ritmo da fala:** cada palavra entra no ms em que é dita e a linha recentra a cada palavra (~0,5 s, `power3.out`) — `Enfase`. Alternativa: a linha inteira apagada e cada palavra acende quando dita. Revelar palavra a palavra **sem** recentrar deixa o começo torto: nunca. Título curto entra inteiro e a palavra-chave ganha o punch na hora dela.
- Meça larguras pelo prefixo da linha no navegador (`measureText` com o mesmo peso e `wordSpacing`), depois das fontes carregadas; somar palavras soltas desalinha os espaços. Contorno grosso come o espaço: devolva-o em `wordSpacing`.
- Texto digitado: ~23 caracteres/s, cada letra com borda suave (opacidade + desfoque); várias linhas com 3–4 f de defasagem.

## Detalhes

- **Tracking animado**: `letterSpacing` de 0,22 em → −0,01 em ao entrar (fecha e "puxa"). Display grande: −0,01 a −0,03 em; caixa-alta pequena: +0,05 a +0,12 em.
- **Peso variável**: `interpolate(frame, range, [300,800], {outputType: 'font-weight'})` em fonte variável.
- **Largura**: `fitText({text, withinWidth, fontFamily, fontWeight})` devolve `fontSize`; carregue a fonte antes (`await loadFont().waitUntilDone()` em `calculateMetadata`/`delayRender`).
- **Palavra de acento em outra fonte**: a frase em sans caixa-alta e só a palavra-chave numa serifa itálica (papel `fonte.acento` do design; no HF `var(--fonte-acento)`), na cor de destaque, ~1,4× maior e na própria linha. Uma por frase, só a palavra que carrega a ideia (o "sim", o nome do conceito); a frase constrói palavra a palavra recentrando e o acento chega por último.
- **Ênfase por palavra**: palavra-chave `scale 1 → 1,12 → 1` em 6–8 f + cor de destaque (só nela).
- `text-wrap: balance` (sem órfã); números `fontVariantNumeric: 'tabular-nums'`.
- Entrelinha 1,05–1,15 (display), 1,2–1,25 (legenda). Alinhamento: centro para frases curtas, esquerda para listas, nunca justificado.
- Texto sobre vídeo: `Scrim` (degradê preto 0→60%) + `WebkitTextStroke` 6–10 px com `paintOrder: 'stroke'`; contraste ≥ 4,5:1 (≥ 3:1 para texto ≥ 24 px em fundo sólido).

Tamanhos: `TEMA.tipo` e `g()` (escalam pela largura do vídeo).

## Pares de fontes (existem em `@remotion/google-fonts`)

Anton ou Bebas Neue + Inter (impacto) · Montserrat 800 + Inter 500 · Poppins 700 + Inter · **Playfair Display / Fraunces / DM Serif Display / Cormorant Garamond + Manrope/Inter (luxo)** · Space Grotesk / Sora (tech) · Bricolage Grotesque (editorial, variável). Máx. 2 famílias; `loadFont` no topo do módulo (em `tema.ts`).

## Legenda sincronizada

- `captionsDePalavras(palavras.json)` → `Caption[]` (`{text, startMs, endMs, timestampMs, confidence}`; `text` com **espaço antes**), o mesmo formato do `whisper.mjs` da `video-audio`.
- Páginas de 2–3 palavras (`paginaMs` 450, quebra em silêncio de 350 ms), palavra ativa em `TEMA.cores.destaque`, pop de 140 ms. A página some 150 ms depois da última palavra. Estilo (peso, contorno, caixa-alta) em `TEMA.legenda`.
- `origem="composicao"` (padrão): tempos da linha do tempo do vídeo, em qualquer ponto da árvore; a `Video` usa assim. `origem="fonte"`: dentro de `<Sequence trimBefore>`, os tempos da fonte valem sem somar offset.
- Base em `useZona().yTexto` (`baseline` muda). Em plano 3D ou material, confira no still que não cubra rosto nem produto. Revise nomes, marcas e números.
- **Legenda ao lado do rosto** (vlog, entrevista, conversa em plano aberto; só HyperFrames): `brief.legenda_posicao: "rosto"`. A legenda mora na cena: fica ao lado do rosto de quem fala, a ~0,7 altura de rosto do centro dele, no lado com mais espaço (por trecho; `legenda_lado` força), girada `legenda_angulo` graus (padrão 14) em direção ao rosto, e anda com ele e com a câmera (punch e zoom levam junto). Precisa do `rosto` do `camera.json` (`camera.py` com o rosto detectado) e vale só no plano gravado, no layout cheio e sem reenquadro; volta para baixo onde não há rosto, onde não cabe dentro da margem e fora do plano gravado. Com um `Credito` na tela, a legenda vai para o outro lado do rosto. 2–3 palavras por página, corpo menor que a de baixo; confira nos stills que não cobre o outro rosto nem a pauta.
- Estilos prontos: Elements (Popping Word, Word Highlight, Moving Pill) via `npx remotion elements use <url>` (≥ 4.0.543).
