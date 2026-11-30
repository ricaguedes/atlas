# Tipografia e legenda

Leia quando: animar texto além do `StaggerText`/`MaskLine`, montar legenda dinâmica, escolher fontes ou tamanhos.

## Unidades e stagger

- Letras: `Intl.Segmenter('pt-BR', {granularity: 'grapheme'})` (nunca `split('')`: quebra acento e emoji). Palavras: `split(' ')`. Linhas: quebras explícitas ou `fitText`/`measureText` de `@remotion/layout-utils`.
- Mantenha `whiteSpace: 'pre'` e `display: 'inline-block'` para animar `translate/scale/rotate/filter` por unidade.
- Distribuições do atraso: linear `i*s`; do centro `|i−c|*s`; reverso; aleatório determinístico `random(\`k${i}\`)*janela`; ease na própria distribuição (`interpolate(i/(n−1), [0,1], [0,total], {easing})`). Stagger por letra: 1–2 f; por palavra: 2–4 f; total ≤ 12 f.

## Revelações (cada uma é uma "Animator Property")

| revelação | como |
|---|---|
| slide-up com máscara | `overflow:hidden` no pai, `translate: 0 110% → 0` (`MaskLine`) |
| blur-in | `filter: blur(12px→0)` + opacidade (`StaggerText`, perfil luxo/impacto) |
| scale-pop | spring subamortecido 0,85 → 1 (`SPRING.pop`) |
| wipe | `clipPath: inset(0 ${100-p*100}% 0 0)` |
| flip 3D | `rotateX(-90deg → 0)` com `perspective` no pai |
| typewriter | `slice(0, n)` + cursor; n linear por `interpolate` |
| decode | `random(seed+frame)` sobre um charset até o frame de travar (`Scramble`) |
| marca-texto/sublinhado/círculo | `@remotion/rough-notation` (`Marker`) |
| texto em path | SVG `<textPath href="#p" startOffset={`${p*100}%`}>` |

## Detalhes que separam amador de profissional

- **Tracking animado**: `letterSpacing` de 0,22 em → −0,01 em ao entrar (fecha e "puxa"). Display grande: −0,01 a −0,03 em; caixa-alta pequena: +0,05 a +0,12 em.
- **Peso variável**: `interpolate(frame, range, [300,800], {outputType: 'font-weight'})` em fonte variável.
- **Largura**: `fitText({text, withinWidth, fontFamily, fontWeight})` devolve `fontSize`; carregue a fonte antes (`await loadFont().waitUntilDone()` em `calculateMetadata`/`delayRender`).
- **Ênfase por palavra**: palavra-chave `scale 1 → 1,12 → 1` em 6–8 f + cor de destaque (só nela).
- `text-wrap: balance` evita órfã na última linha. Números: `fontVariantNumeric: 'tabular-nums'`.
- Entrelinha 1,05–1,15 (display), 1,2–1,25 (legenda). Alinhamento: centro para frases curtas, esquerda para listas, nunca justificado.
- Texto sobre vídeo: `Scrim` (degradê preto 0→60%) + `WebkitTextStroke` 6–10 px com `paintOrder: 'stroke'`; contraste ≥ 4,5:1 (≥ 3:1 para texto ≥ 24 px em fundo sólido).

## Tamanhos

Escala tipográfica e grade de 8 px: `TEMA.tipo` e `g()` em `tema.ts` (os componentes escalam pela largura do vídeo). Entrelinha e contraste, acima.

## Pares de fontes (existem em `@remotion/google-fonts`)

Anton ou Bebas Neue + Inter (impacto) · Montserrat 800 + Inter 500 · Poppins 700 + Inter · **Playfair Display / Fraunces / DM Serif Display / Cormorant Garamond + Manrope/Inter (luxo)** · Space Grotesk / Sora (tech) · Bricolage Grotesque (editorial, variável). Máx. 2 famílias; `loadFont` no topo do módulo (em `tema.ts`).

## Legenda sincronizada

- Um só componente: `Legenda` (`legenda.tsx`), com `captionsDePalavras(palavras.json)` → `Caption[]` (`{text, startMs, endMs, timestampMs, confidence}`; o `text` leva o **espaço antes**). Transcrição de fala gravada: `whisper.mjs` da `video-audio`, que já devolve `Caption[]`.
- Páginas de 2–3 palavras (`paginaMs` 450, quebra em silêncio de 350 ms), palavra ativa em `TEMA.cores.destaque`, pop de 140 ms. A página some 150 ms depois da última palavra. Estilo (peso, contorno, caixa-alta) em `TEMA.legenda`.
- `origem="composicao"` (padrão): tempos da linha do tempo do vídeo, em qualquer ponto da árvore; a `Video` usa assim. `origem="fonte"`: dentro de `<Sequence trimBefore>`, os tempos da fonte valem sem somar offset.
- Posição: base em `useZona().yTexto` (regra no SKILL; `baseline` muda). Em plano 3D ou de material, confira no still que a página não cubra rosto nem produto. Revise nomes de produto, marcas e números.
- Referências de estilo: Elements do Remotion (Popping Word, Word Highlight, Moving Pill) via `npx remotion elements use <url>` (≥ 4.0.543).
