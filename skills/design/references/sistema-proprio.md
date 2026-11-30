# Caminho B: design system feito pelo agente

Entrada: o resumo da direção aprovado (fontes da marca e estilo; raio, sombra, borda e movimento vêm do catálogo). Saída: `design/tokens.json`, a amostra aprovada e o `DESIGN.md`. Em `design/README.md`: "origem: feito pelo agente".

## 1. Plano antes dos valores

Em 5 linhas, antes de qualquer valor: 4–6 cores com nome do mundo do negócio e hex; fontes e papel; conceito de layout em 1 frase; o elemento memorável (um só) e onde; o que você faria por padrão para qualquer projeto parecido e como esta proposta foge disso. Item que serviria a qualquer cliente do segmento: troque e diga o que mudou.

## 2. Cor

Trabalhe em **OKLCH** (o script aceita `oklch()`). **Escala de 12 passos por matiz** (lógica Radix), clara e escura em separado:

| passo | uso | token shadcn típico |
|---|---|---|
| 1–2 | fundo da página, fundo sutil | `background`, `card` |
| 3–5 | fundo de componente: normal, hover, ativo | `muted`, `secondary`, `accent` |
| 6–8 | bordas: sutil, normal, forte/foco | `border` (6), `input` (8, ≥ 3:1), `ring` (8–9) |
| 9–10 | cor sólida e seu hover | `primary`, `destructive`, `chart-*` |
| 11 | texto de baixo contraste | `muted-foreground` |
| 12 | texto de alto contraste | `foreground`, `*-foreground` de fundos claros |

Partida no claro: L ≈ 0.99, 0.98, 0.96, 0.94, 0.92, 0.89, 0.85, 0.78, (marca), (marca −0.05), 0.50, 0.24. Croma baixo nos extremos e cheio no passo 9.

- **Neutros tingidos:** matiz da marca com croma 0.005–0.02.
- **Escuro:** fundo L 0.14–0.20; croma das saturadas −10–20%; `primary` sobe para L 0.70–0.80 com texto escuro por cima.
- **Status:** success, warning (texto escuro por cima), info, destructive; matiz puxada 5–15° para a da marca, sem perder o significado.
- **Gráfico:** 5 matizes bem separadas, L parecida, cada uma ≥ 3:1 sobre `card`; `chart-1` = marca.
- **Destaque:** ~10% da tela; nunca fundo de bloco grande.
- Alternativa: tonal do Material 3 (`primary` tom 40 / texto 100 no claro, 80 / 20 no escuro).
- Par solto: `tokens.py --par <texto> <fundo>`.

## 3. Tipografia

- Famílias da marca; confira pesos e acentos (latin) no Google Fonts e registre em `estudio.pesos`.
- Escala: 1.2 (densa), 1.25 (padrão), 1.333 (marketing); celular um degrau menor. Corpo 16 px (18 para idoso); nada abaixo de 12 px.
- Altura de linha 1.5 no corpo, 1.05–1.2 nos títulos; títulos grandes com −0.01 a −0.02 em. Tabela e preço: `tabular-nums`.

## 4. Espaço, forma, elevação

- Base 4 px: 4, 8, 12, 16, 24, 32, 48, 64, 96. Raio do estilo; interno = externo − espaçamento.
- Sombra (se o estilo usa) só em camada (menu, modal, toast, card elevado), 2 camadas (curta nítida + longa difusa), tingida com a cor do texto. No escuro, eleve clareando o fundo.
- Separe por espaço ou fundo antes de traçar borda.

## 5. Movimento

- Durações e curva do estilo, em tokens (`rapida` hover/foco, `media` modal/drawer/toast); saída mais curta que a entrada. Um momento orquestrado por página; nada em loop decorativo.
- `prefers-reduced-motion`: o `tokens.css` zera as durações; não anime fora delas.
- Vídeo: perfil do estilo (`impacto`, `luxo`, `divertido`) em `estudio.video.perfil`.

## 6. Componentes e estados

Estados: padrão, hover, foco (`ring` 2 px, afastamento 2 px), ativo, desabilitado, carregando, erro, vazio. Alvo ≥ 44 px.
- Erro: borda `destructive` + texto que diz como resolver + `aria-invalid`. Desabilitado: opacidade 0.5; motivo perto se não é óbvio. Carregando: indicador + verbo ("Salvando…"), largura estável. Vazio: o que é a área e uma ação.
- shadcn/ui ajustado só por tokens; não crie variante que um token resolve.

## 7. Gravar e provar

1. `design/tokens.json` a partir de `<skills>/design/assets/tokens.modelo.json` (temporada: arquivo à parte).
2. `tokens.py` até zero falhas; leia os avisos.
3. Amostra em claro e escuro (`?lado=1`); olhe você antes de mostrar.
4. `DESIGN.md` a partir de `<skills>/design/assets/DESIGN.modelo.md`, com o porquê de cada escolha.

No fim, ofereça montar o prompt do Claude Design depois (troca só o `tokens.json`).
