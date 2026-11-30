# Caminho B: design system feito pelo agente

Leia quando não há Claude Design (Codex, sem conta, ou o usuário prefere). Entrada: o resumo da direção aprovado (entrevista), com as fontes da marca e o estilo; o estilo dá raio, sombra, borda e movimento (seção Tokens dele no catálogo). Saída: `design/tokens.json`, a amostra aprovada e o `DESIGN.md`. Registre em `design/README.md`: "origem: feito pelo agente".

## 1. Plano antes dos valores

Escreva em 5 linhas antes de escolher qualquer valor:
- 4–6 cores com nome do mundo do negócio ("verde-folha", "grafite") e hex;
- fontes e papel de cada uma;
- conceito de layout em 1 frase (alinhamento, densidade);
- o elemento memorável (um só) e onde ele aparece;
- o que você faria por padrão para qualquer projeto parecido, e como esta proposta foge disso.

Se um item é o que você faria para qualquer cliente do segmento, troque e diga o que mudou.

## 2. Cor

Trabalhe em **OKLCH** (luminosidade perceptual): mesma matiz, varie L; o script aceita `oklch()` e converte.

**Escala de 12 passos por matiz** (lógica do Radix Colors), clara e escura em separado (o escuro não é a inversão do claro):

| passo | uso | token shadcn típico |
|---|---|---|
| 1–2 | fundo da página, fundo sutil | `background`, `card` |
| 3–5 | fundo de componente: normal, hover, ativo | `muted`, `secondary`, `accent` |
| 6–8 | bordas: sutil, normal, forte/foco | `border` (6), `input` (8, ≥ 3:1), `ring` (8–9) |
| 9–10 | cor sólida e seu hover | `primary`, `destructive`, `chart-*` |
| 11 | texto de baixo contraste | `muted-foreground` |
| 12 | texto de alto contraste | `foreground`, `*-foreground` de fundos claros |

Partida no claro: L ≈ 0.99, 0.98, 0.96, 0.94, 0.92, 0.89, 0.85, 0.78, (marca), (marca −0.05), 0.50, 0.24. Croma baixo nos extremos e cheio no passo 9.

- **Neutros tingidos:** os cinzas usam a matiz da marca com croma 0.005–0.02. Cinza puro (C = 0) só por escolha.
- **Escuro:** fundo L 0.14–0.20 (preto puro cansa e some com sombras); reduza o croma das cores saturadas 10–20%; `primary` costuma subir de L (0.70–0.80) com texto escuro por cima.
- **Status:** success (verde), warning (âmbar, texto escuro por cima), info (azul), destructive (vermelho). Puxe a matiz 5–15° em direção à da marca para harmonizar, sem perder o significado.
- **Gráfico:** 5 matizes bem separadas, mesma L aproximada, cada uma ≥ 3:1 sobre `card`; `chart-1` = marca.
- **Destaque:** ocupa ~10% da tela; nunca fundo de bloco grande.
- Alternativa pronta: paleta tonal do Material 3 (tons 0–100): `primary` tom 40 / texto 100 no claro, tom 80 / texto 20 no escuro.
- Mediu: `tokens.py --par <texto> <fundo>` para testar um par antes de pôr no arquivo.

## 3. Tipografia

- Famílias: as da marca. Confira no Google Fonts os pesos que existem e o suporte a acentos (latin); registre em `estudio.pesos`.
- Escala modular: 1.2 (interface densa), 1.25 (padrão), 1.333 (marketing, títulos grandes); celular um degrau menor. Corpo 16 px (18 px para público idoso). Nada abaixo de 12 px.
- Linha de 45–75 caracteres; altura de linha 1.5 no corpo, 1.05–1.2 nos títulos; títulos grandes com espaçamento levemente negativo (−0.01 a −0.02 em).
- Hierarquia por peso e cor antes de tamanho; números de tabela e preço com `font-variant-numeric: tabular-nums`.

## 4. Espaço, forma, elevação

- Base 4 px; passos usados: 4, 8, 12, 16, 24, 32, 48, 64, 96. Comece com espaço demais e tire.
- Raio: o do estilo. Raio interno = raio externo − espaçamento.
- Sombra (quando o estilo usa) só em camada (menu, modal, toast, card elevado), em 2 camadas (curta e nítida + longa e difusa), tingida com a cor do texto, nunca o cinza `rgba(0,0,0,.1)` igual em tudo. No escuro, eleve clareando o fundo em vez de sombrear.
- Menos bordas: separe por espaço ou fundo levemente diferente antes de traçar linha.

## 5. Movimento

- Durações e curva: as do estilo, em tokens (`rapida` para hover e foco, `media` para modal, drawer e toast); saída mais curta que a entrada.
- Um momento orquestrado por página; movimento que responde à ação do usuário é bem-vindo; nada em loop decorativo.
- `prefers-reduced-motion`: o `tokens.css` zera as durações; não anime nada fora delas.
- Vídeo: o perfil do estilo (`impacto`, `luxo`, `divertido`) em `estudio.video.perfil`.

## 6. Componentes e estados

Cada componente tem: padrão, hover, foco visível (anel `ring` 2 px com afastamento 2 px), ativo, desabilitado, carregando, erro, vazio.
- Alvo de toque ≥ 44 × 44 px (o mínimo do WCAG 2.2 AA é 24 × 24).
- Erro: borda `destructive` + mensagem em texto que diz como resolver + `aria-invalid`; nunca só a cor.
- Desabilitado: opacidade 0.5 e cursor; explique o motivo perto quando não é óbvio.
- Carregando: indicador + verbo ("Salvando…"), botão com largura estável.
- Estado vazio: o que é a área e uma ação.
- Base: componentes do shadcn/ui ajustados só por tokens. Não crie variante que um token resolve.

## 7. Gravar e provar

1. `design/tokens.json` a partir de `<skills>/design/assets/tokens.modelo.json` (cada grupo explica a si mesmo em `$description`). Temporada: arquivo à parte só com o que muda.
2. `tokens.py` até zero falhas; leia os avisos.
3. Amostra (`design/gerado/amostra.html?lado=1`) em claro e escuro; olhe você antes de mostrar: hierarquia, estados, contraste, o elemento memorável.
4. `DESIGN.md` a partir de `<skills>/design/assets/DESIGN.modelo.md`, com o porquê de cada escolha.

No fim, ofereça: "Se quiser subir o nível depois, monto o prompt para o Claude Design e troco só o tokens.json; as telas não mudam."
