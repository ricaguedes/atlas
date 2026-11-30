# Catálogo de estilos visuais

Leia no fim da entrevista (passo 1) para recomendar o estilo, e no caminho A ou B ao gravar os tokens. Fonte única do efeito de cada estilo em raio, sombra, borda, desfoque e movimento. A chave entre crases vai em `estilo` do `tokens.json` (`$extensions.estudio.design.estilo`); o `tokens.py` só aceita as chaves dos títulos deste arquivo. Vídeo: perfil da skill `video-motion`; 3D: preset de cenário e acabamento da `video-3d`.

## Regra de mistura

**1 estilo base + no máximo 1 de acento.** O base decide raio, sombra, borda e movimento de tudo; o tipo citado em cada estilo só orienta quando a marca ainda não tem fontes (fontes de marca vêm da `identidade`); o acento aparece num lugar só (uma seção, um componente, o vídeo de lançamento). O `tokens.py` recusa mais de um acento.

| mistura | por quê |
|---|---|
| bom: `minimalista` + `bento` | grade bento na seção de recursos; o resto quieto |
| bom: `luxo-editorial` + `glassmorphism` | vidro só no menu sobre a foto grande |
| bom: `organico` + `ilustrado` | ilustração nos estados vazios e no 404; o resto segue o orgânico |
| bom: `tech-escuro` + `bento` | painel de números em grade |
| ruim: `neumorfismo` + `brutalismo` | relevo suave contra borda dura: um anula o outro |
| ruim: `glassmorphism` em tudo + `retro-y2k` + `tech-escuro` | três climas, nenhum manda; texto ilegível sobre vidro |
| ruim: `luxo-editorial` + `cartoon` | promete exclusividade e brincadeira ao mesmo tempo |
| ruim: `skeuomorfico` base num sistema denso | textura e relevo em cada célula cansam e escondem dado |

## Recomendar pela entrevista

| público, setor ou objetivo | recomendada | alternativas |
|---|---|---|
| sistema, painel, SaaS de operação | `minimalista` | `material`, `flat` |
| landing de produto digital, portfólio de recursos | `bento` (acento) sobre `minimalista` | `tech-escuro` |
| luxo, acessórios de luxo, moda, hotel, arquitetura | `luxo-editorial` | `minimalista` |
| comida artesanal, café, natural, bem-estar | `organico` | `ilustrado`, `flat` |
| infantil, educação lúdica, jogo casual | `ilustrado` | `clay-3d`, `flat` |
| marca jovem, criadores, cultura, evento | `neo-brutalismo` | `retro-y2k` |
| fintech, cripto, IA, ferramenta de dev | `tech-escuro` | `glassmorphism` (acento) |
| app de celular com público amplo | `material` | `flat` |
| varejo popular, promoção | `flat` | `neo-brutalismo` |
| saúde, governo, público idoso | `minimalista` (AAA) | `material` |
| música, áudio, câmera, produto físico premium | `skeuomorfico` (acento) | `luxo-editorial` |

Ofereça 2–3 opções com a recomendada marcada e uma frase do porquê. O escolhido entra no resumo da direção, no `tokens.json`, no `DESIGN.md` e na marca do cliente.

## Estilos

### Glassmorphism (`glassmorphism`)
- **Clima:** leve, tecnológico, camadas. **Serve:** acento em app, cartão sobre foto ou gradiente com motivo, menu flutuante. **Evite:** base de sistema denso, texto longo, fundo liso (vidro sem nada atrás é só cinza).
- **Risco:** contraste instável (o fundo muda atrás do texto). Texto só sobre vidro com fundo opaco ≥ 70% ou scrim; meça no pior ponto do fundo. `backdrop-filter` pesa em celular fraco.
- **Tokens:** raio 16–24 px; sombra suave grande; borda 1 px branca 20–40%; desfoque 12–24 px (`desfoque.superficie`); `card` com alfa (`#ffffffb3`); tipo sans limpa; movimento 250–350 ms suave.
- **Vídeo e post:** perfil `luxo`; 3D preset `estudio` (cartões translúcidos e bokeh); post com cartão de vidro sobre foto desfocada do produto.

### Neumorfismo (`neumorfismo`)
- **Clima:** macio, tátil, calmo. **Serve:** acento em controle isolado (botão de player, interruptor), conceito. **Evite:** como base: quase nunca passa em acessibilidade.
- **Risco:** borda e estado quase invisíveis (relevo claro sobre fundo claro < 3:1). Todo controle precisa de borda ou ícone com ≥ 3:1 e foco com anel `ring` visível.
- **Tokens:** fundo e superfície da mesma cor; 2 sombras opostas (clara em cima à esquerda, escura embaixo à direita); raio 16–24 px; sem borda; tipo sans arredondada; movimento curto, pressionar inverte a sombra (`inset`).
- **Vídeo e post:** perfil `luxo` lento; 3D `estudio` com luz frontal suave; post monocromático com um botão em relevo.

### Flat (`flat`)
- **Clima:** direto, claro, popular. **Serve:** varejo, serviço, app simples, infográfico. **Evite:** quando o produto pede valor alto percebido.
- **Risco:** hierarquia some sem sombra; use cor, tamanho e espaço. Estado de foco precisa de anel.
- **Tokens:** sombra nenhuma; borda 0–1 px; raio 4–8 px; cores chapadas saturadas; tipo sans geométrica ou grotesca; movimento rápido 150 ms.
- **Vídeo e post:** perfil `impacto`; 3D: estilo flat da `video-3d` (material básico, sem tone mapping); post em blocos de cor chapada com ícone.

### Material (`material`)
- **Clima:** sistemático, confiável, familiar ao Android. **Serve:** app de celular, sistema de público amplo. **Evite:** marca que precisa parecer única.
- **Risco:** cara de "app genérico do Google": personalize cor, tipo e forma.
- **Tokens:** elevação por sombra em níveis (sm, md); raio 12–16 px (botão pílula); paleta tonal; tipo sans neutra com escala clara; movimento 200–300 ms com curva de entrada.
- **Vídeo e post:** perfil `impacto` moderado; 3D `estudio`; post com cartões e ícones de uma família.

### Minimalista / suíço (`minimalista`)
- **Clima:** preciso, calmo, inteligente. **Serve:** sistema, saúde, consultoria, portfólio, arquitetura. **Evite:** público que espera festa e promoção.
- **Risco:** virar genérico sem um elemento memorável; cinza claro demais no texto de apoio.
- **Tokens:** grade rígida e muito espaço; raio 0–6 px; sombra nenhuma ou mínima; borda fina; tipo grotesca com escala forte (1.333); movimento curto e raro.
- **Vídeo e post:** perfil `luxo` seco (cortes limpos, `MaskLine`); 3D `estudio` com fundo neutro; post com tipografia grande e muito branco.

### Bento grid (`bento`)
- **Clima:** organizado, moderno, "tudo à vista". **Serve:** acento em seção de recursos, painel, portfólio, perfil de links. **Evite:** como página inteira; conteúdo que é sequência (passo a passo).
- **Risco:** células iguais e sem hierarquia (cara de IA); uma célula maior manda.
- **Tokens:** raio 16–24 px; espaço entre células 12–16 px; superfície `card` sem sombra ou com sombra sm; tipo da base; movimento: hover discreto por célula.
- **Vídeo e post:** perfil `impacto` (células entrando em sequência); 3D `estudio`; carrossel com um card por célula.

### Brutalismo e neo-brutalismo (`brutalismo`, `neo-brutalismo`)
- **Clima:** cru, honesto, irreverente; o neo é colorido e divertido. **Serve:** cultura, evento, criadores, marca jovem, ferramenta indie. **Evite:** saúde, finanças conservadoras, público idoso.
- **Risco:** confusão proposital vira confusão real: mantenha uma ação primária clara e alvos ≥ 44 px. Cor ácida como texto reprova contraste.
- **Tokens:** borda 2–3 px preta; sombra sólida deslocada sem desfoque (`4px 4px 0 #000`) no neo; raio 0 (bruto) ou 4–8 (neo); cores saturadas chapadas; tipo grotesca pesada ou mono; movimento seco, sem curva suave.
- **Vídeo e post:** perfil `impacto` com `GlitchHit` e cortes secos (neo: `divertido`); 3D flat; post com blocos e bordas grossas.

### Cartoon / ilustrado (`ilustrado`)
- **Clima:** acolhedor, lúdico, humano. **Serve:** infantil, educação, comida, serviço próximo. **Evite:** jurídico, saúde séria.
- **Risco:** ilustrações de estilos diferentes (banco misturado); fixe um estilo e uma paleta.
- **Tokens:** raio 12–20 px; borda 2 px da cor do texto; sombra sólida curta ou nenhuma; tipo sans arredondada; movimento com overshoot.
- **Vídeo e post:** perfil `divertido`; 3D: personagem VRM (toon) no preset `aconchegante` ou `interior`; post com ilustração de uma família.

### 3D clay (`clay-3d`)
- **Clima:** fofo, tátil, amigável. **Serve:** acento em app de consumo, onboarding, educação, landing de produto digital. **Evite:** como base de tela (pesa e cansa).
- **Risco:** imagens 3D pesadas no carregamento; estilo de render diferente entre peças.
- **Tokens:** raio 20–32 px; sombra macia grande; cores pastel com 1 saturada; tipo sans arredondada; movimento com mola.
- **Vídeo e post:** perfil `divertido`; 3D: material fosco, luz suave de 3 pontos, preset `estudio`; post com um objeto 3D central.

### Retrô / Y2K (`retro-y2k`)
- **Clima:** nostálgico, ousado, pop. **Serve:** moda jovem, música, evento, campanha temporária. **Evite:** marca que precisa durar 10 anos sem refazer.
- **Risco:** passar do ponto (cromado, gradiente e brilho em tudo); envelhece rápido.
- **Tokens:** raio grande ou pílula; gradiente com motivo e brilho pontual; borda 1–2 px; tipo display de época no título e sans neutra no texto; movimento elástico.
- **Vídeo e post:** perfil `divertido` com `GlitchHit`, grão e brilho (`Finishing`); 3D `estudio` com materiais brilhantes; post com tipografia de época.

### Luxo / editorial (`luxo-editorial`)
- **Clima:** exclusivo, calmo, sofisticado. **Serve:** acessórios de luxo, cosméticos premium, moda, hotel, gastronomia alta, arquitetura. **Evite:** promoção, preço como mensagem principal.
- **Risco:** texto fino e pequeno ilegível; dourado como texto reprova contraste.
- **Tokens:** raio 0–4 px; sem sombra; muito espaço; serifa de alto contraste no título + sans discreta; neutro profundo + 1 cor contida; movimento lento 300–400 ms.
- **Vídeo e post:** perfil `luxo` (`MaskLine`, `ShinySweep`, `KenBurns`); 3D `estudio` escuro, luz de recorte; post com foto grande e tipografia pequena.

### Orgânico / natural (`organico`)
- **Clima:** acolhedor, artesanal, terroso. **Serve:** café, padaria, bem-estar, cosmético natural, agro. **Evite:** tecnologia de ponta, finanças.
- **Risco:** o clichê creme + terracota; tire cor e textura da matéria-prima real do negócio.
- **Tokens:** raio 12–24 px (ou formas irregulares em imagem); sombra suave e quente; borda nenhuma; textura leve só em fundo de seção; serifa suave ou humanista; movimento calmo 250–350 ms.
- **Vídeo e post:** perfil `luxo` quente (`KenBurns`, grão leve); 3D `aconchegante`; post com foto real do produto e fundo de matéria.

### Tech escuro (`tech-escuro`)
- **Clima:** preciso, potente, noturno. **Serve:** ferramenta de dev, IA, fintech, jogo, painel. **Evite:** público leigo ou idoso, comida.
- **Risco:** preto puro e neon cansam; texto cinza sobre quase-preto reprova; brilho em tudo.
- **Tokens:** fundo L 0,14–0,20; superfícies em degraus de claridade (sem sombra); borda 1 px sutil; 1 cor saturada de acento; grotesca + mono para dado; movimento rápido e preciso.
- **Vídeo e post:** perfil `impacto` (`Counter`, `Scramble`, `GlitchHit` raro); 3D `estudio` em modo escuro; post escuro com número grande.

### Skeuomórfico / tátil (`skeuomorfico`)
- **Clima:** físico, artesanal, premium. **Serve:** acento em produto de áudio, câmera, instrumento, jogo, app de nicho. **Evite:** sistema de dados, tela pequena densa.
- **Risco:** textura e relevo escondem a hierarquia; pesa no carregamento.
- **Tokens:** sombras em camadas e `inset`; gradiente sutil de material; borda com brilho em cima; raio do objeto real; tipo com caráter; movimento com inércia.
- **Vídeo e post:** perfil `luxo` com `Camera25D`; 3D `interior` com material realista (ou Blender, `video-3d`); post com close do material.

## Desfoque no `tokens.json`

Só estilos que usam vidro precisam:

```json
"desfoque": { "$type": "dimension", "superficie": { "$value": { "value": 16, "unit": "px" } } }
```

O `tokens.py` gera `--desfoque-superficie` no `tokens.css` e `--blur-superficie` no Tailwind (`backdrop-blur-superficie`).
