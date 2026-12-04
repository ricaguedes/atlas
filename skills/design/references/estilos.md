# Catálogo de estilos visuais

Fonte única do efeito de cada estilo em raio, sombra, borda, desfoque e movimento; como cada técnica de motion citada aqui é feita (fundo, pop, sticker, cursor…): `<skills>/video-motion/references/curvas-e-tempo.md` §Técnicas. A chave entre crases vai em `$extensions.estudio.design.estilo`; o `tokens.py` só aceita as chaves dos títulos daqui. Perfil de vídeo: `video-motion`; preset 3D: `video-3d`.

## Regra de mistura

**1 estilo base + no máximo 1 de acento** (o `tokens.py` recusa mais). O base decide raio, sombra, borda e movimento de tudo; o tipo citado em cada estilo só orienta quando a marca não tem fontes; o acento aparece num lugar só (uma seção, um componente, o vídeo de lançamento).

- Bom: `minimalista` + `bento` (grade só na seção de recursos); `luxo-editorial` + `glassmorphism` (vidro só no menu sobre a foto).
- Ruim: estilos que se anulam (`neumorfismo` + `brutalismo`) ou prometem o oposto (`luxo-editorial` + `ilustrado`).

## Recomendar pela entrevista

| público, setor ou objetivo | recomendada | alternativas |
|---|---|---|
| sistema, painel, SaaS de operação | `minimalista` | `material`, `flat` |
| landing de produto digital, portfólio de recursos | `bento` (acento) sobre `minimalista` | `tech-escuro` |
| luxo, acessórios de luxo, moda, hotel, arquitetura | `luxo-editorial` | `minimalista` |
| comida artesanal, café, natural, bem-estar | `organico` | `ilustrado`, `flat` |
| infantil, educação lúdica, jogo casual | `ilustrado` | `clay-3d`, `flat`, `papercraft` (acento) |
| varejo jovem, comida, lançamento divertido, criadores | `sticker-colagem` (acento) | `neo-brutalismo`, `ilustrado` |
| explicação, aula, conteúdo de criador | `doodle` | `ilustrado`, `minimalista` |
| marca jovem, criadores, cultura, evento | `neo-brutalismo` | `retro-y2k` |
| fintech, cripto, IA, ferramenta de dev | `tech-escuro` | `glassmorphism` (acento) |
| app de celular com público amplo | `material` | `flat` |
| varejo popular, promoção | `flat` | `neo-brutalismo` |
| saúde, governo, público idoso | `minimalista` (AAA) | `material` |
| música, áudio, câmera, produto físico premium | `skeuomorfico` (acento) | `luxo-editorial` |

O escolhido entra no resumo da direção, no `tokens.json`, no `DESIGN.md` e na marca do cliente.

## Estilos

### Glassmorphism (`glassmorphism`)
- **Serve:** acento em app, cartão sobre foto ou gradiente com motivo, menu flutuante. **Evite:** base de sistema denso, texto longo, fundo liso.
- **Risco:** contraste instável. Texto só sobre vidro com fundo opaco ≥ 70% ou scrim; meça no pior ponto do fundo. `backdrop-filter` pesa em celular fraco.
- **Tokens:** raio 16–24 px; sombra suave grande; borda 1 px branca 20–40%; desfoque 12–24 px (`desfoque.superficie`); `card` com alfa (`#ffffffb3`); tipo sans limpa; movimento 250–350 ms suave.
- **Vídeo/post:** perfil `luxo`; 3D preset `estudio` (cartões translúcidos e bokeh); post com cartão de vidro sobre foto desfocada do produto.

### Neumorfismo (`neumorfismo`)
- **Serve:** acento em controle isolado (botão de player, interruptor), conceito. **Evite:** como base (quase nunca passa em acessibilidade).
- **Risco:** borda e estado quase invisíveis. Todo controle precisa de borda ou ícone com ≥ 3:1 e anel de foco `ring` visível.
- **Tokens:** fundo e superfície da mesma cor; 2 sombras opostas (clara em cima à esquerda, escura embaixo à direita); raio 16–24 px; sem borda; tipo sans arredondada; movimento curto, pressionar inverte a sombra (`inset`).
- **Vídeo/post:** perfil `luxo` lento; 3D `estudio` com luz frontal suave; post monocromático com um botão em relevo.

### Flat (`flat`)
- **Serve:** varejo, serviço, app simples, infográfico. **Evite:** quando o produto pede valor alto percebido.
- **Risco:** hierarquia some sem sombra; use cor, tamanho e espaço. Estado de foco precisa de anel.
- **Tokens:** sombra nenhuma; borda 0–1 px; raio 4–8 px; cores chapadas saturadas; tipo sans geométrica ou grotesca; movimento rápido 150 ms.
- **Vídeo/post:** perfil `impacto`; 3D: estilo flat da `video-3d` (material básico, sem tone mapping); post em blocos de cor chapada com ícone.

### Material (`material`)
- **Serve:** app de celular, sistema de público amplo. **Evite:** marca que precisa parecer única.
- **Risco:** cara de "app genérico do Google": personalize cor, tipo e forma.
- **Tokens:** elevação por sombra em níveis (sm, md); raio 12–16 px (botão pílula); paleta tonal; tipo sans neutra com escala clara; movimento 200–300 ms com curva de entrada.
- **Vídeo/post:** perfil `impacto` moderado; 3D `estudio`; post com cartões e ícones de uma família.

### Minimalista / suíço (`minimalista`)
- **Serve:** sistema, saúde, consultoria, portfólio, arquitetura. **Evite:** público que espera festa e promoção.
- **Risco:** virar genérico sem um elemento memorável; cinza claro demais no texto de apoio.
- **Tokens:** grade rígida e muito espaço; raio 0–6 px; sombra nenhuma ou mínima; borda fina; tipo grotesca com escala forte (1.333); movimento curto e raro.
- **Vídeo/post:** perfil `luxo` seco (cortes limpos, `MaskLine`); 3D `estudio` com fundo neutro; post com tipografia grande e muito branco.

### Bento grid (`bento`)
- **Serve:** acento em seção de recursos, painel, portfólio, perfil de links. **Evite:** como página inteira; conteúdo que é sequência (passo a passo).
- **Risco:** células iguais e sem hierarquia (cara de IA); uma célula maior manda.
- **Tokens:** raio 16–24 px; espaço entre células 12–16 px; superfície `card` sem sombra ou com sombra sm; tipo da base; movimento: hover discreto por célula.
- **Vídeo/post:** perfil `impacto` (células entrando em sequência); 3D `estudio`; carrossel com um card por célula.

### Brutalismo e neo-brutalismo (`brutalismo`, `neo-brutalismo`)
- **Serve:** cultura, evento, criadores, marca jovem, ferramenta indie. **Evite:** saúde, finanças conservadoras, público idoso.
- **Risco:** mantenha uma ação primária clara e alvos ≥ 44 px. Cor ácida como texto reprova contraste.
- **Tokens:** borda 2–3 px preta; sombra sólida deslocada sem desfoque (`4px 4px 0 #000`) no neo; raio 0 (bruto) ou 4–8 (neo); cores saturadas chapadas; tipo grotesca pesada ou mono; movimento seco, sem curva suave.
- **Vídeo/post:** perfil `impacto` com `GlitchHit` e cortes secos (neo: `divertido`); 3D flat; post com blocos e bordas grossas.

### Cartoon / ilustrado (`ilustrado`)
- **Serve:** infantil, educação, comida, serviço próximo. **Evite:** jurídico, saúde séria.
- **Risco:** ilustrações de estilos diferentes; fixe um estilo e uma paleta.
- **Tokens:** raio 12–20 px; borda 2 px da cor do texto; sombra sólida curta ou nenhuma; tipo sans arredondada; movimento com overshoot.
- **Vídeo/post:** perfil `divertido`; 3D: personagem VRM (toon) no preset `aconchegante` ou `interior`; post com ilustração de uma família.

### 3D clay (`clay-3d`)
- **Serve:** acento em app de consumo, onboarding, educação, landing de produto digital. **Evite:** como base de tela (pesa e cansa).
- **Risco:** imagens 3D pesadas no carregamento; estilo de render diferente entre peças.
- **Tokens:** raio 20–32 px; sombra macia grande; cores pastel com 1 saturada; tipo sans arredondada; movimento com mola.
- **Vídeo/post:** perfil `divertido`; 3D: material fosco, luz suave de 3 pontos, preset `estudio`; post com um objeto 3D central.

### Retrô / Y2K (`retro-y2k`)
- **Serve:** moda jovem, música, evento, campanha temporária. **Evite:** marca que precisa durar 10 anos sem refazer.
- **Risco:** passar do ponto (cromado, gradiente e brilho em tudo); envelhece rápido.
- **Tokens:** raio grande ou pílula; gradiente com motivo e brilho pontual; borda 1–2 px; tipo display de época no título e sans neutra no texto; movimento elástico.
- **Vídeo/post:** perfil `divertido` com `GlitchHit`, grão e brilho (`Finishing`); 3D `estudio` com materiais brilhantes; post com tipografia de época.

### Luxo / editorial (`luxo-editorial`)
- **Serve:** luxo, cosmético premium, moda, hotel, arquitetura. **Evite:** promoção, preço como mensagem principal.
- **Risco:** texto fino e pequeno ilegível; dourado como texto reprova contraste.
- **Tokens:** raio 0–4 px; sem sombra; muito espaço; serifa de alto contraste no título + sans discreta; neutro profundo + 1 cor contida; movimento lento 300–400 ms.
- **Vídeo/post:** perfil `luxo` (`MaskLine`, `ShinySweep`, `KenBurns`); 3D `estudio` escuro, luz de recorte; post com foto grande e tipografia pequena.

### Orgânico / natural (`organico`)
- **Serve:** café, padaria, bem-estar, natural. **Evite:** tecnologia de ponta, finanças.
- **Risco:** o clichê creme + terracota; tire cor e textura da matéria-prima real do negócio.
- **Tokens:** raio 12–24 px (ou formas irregulares em imagem); sombra suave e quente; borda nenhuma; textura leve só em fundo de seção; serifa suave ou humanista; movimento calmo 250–350 ms.
- **Vídeo/post:** perfil `luxo` quente (`KenBurns`, grão leve); 3D `aconchegante`; post com foto real do produto e fundo de matéria.

### Tech escuro (`tech-escuro`)
- **Serve:** ferramenta de dev, IA, fintech, jogo, painel. **Evite:** público leigo ou idoso, comida.
- **Risco:** preto puro e neon cansam; texto cinza sobre quase-preto reprova; brilho em tudo.
- **Tokens:** fundo L 0,14–0,20; superfícies em degraus de claridade (sem sombra); borda 1 px sutil; 1 cor saturada de acento; grotesca + mono para dado; movimento rápido e preciso.
- **Vídeo/post:** perfil `impacto` (`Counter`, `Scramble`, `GlitchHit` raro); 3D `estudio` em modo escuro; post escuro com número grande.

### Skeuomórfico / tátil (`skeuomorfico`)
- **Serve:** acento em produto de áudio, câmera, instrumento, jogo, app de nicho. **Evite:** sistema de dados, tela pequena densa.
- **Risco:** textura e relevo escondem a hierarquia; pesa no carregamento.
- **Tokens:** sombras em camadas e `inset`; gradiente sutil de material; borda com brilho em cima; raio do objeto real; tipo com caráter; movimento com inércia.
- **Vídeo/post:** perfil `luxo` com `Camera25D`; 3D `interior` com material realista (ou Blender, `video-3d`); post com close do material.

### Sticker / colagem (`sticker-colagem`)
- **Serve:** varejo jovem, comida, moda casual, criadores, lançamento divertido. **Evite:** luxo, saúde, jurídico.
- **Risco:** virar bagunça; no máximo 3–5 recortes por tela, um herói maior, e o texto num bloco limpo.
- **Tokens:** raio 16–24 px; contorno branco grosso (6–10 px) e sombra sólida curta nos recortes; fundo com padrão (xadrez, pontos, listras); tipo display arredondada; movimento com overshoot forte.
- **Vídeo/post:** perfil `divertido`; fundo `xadrez` rolando; recortes com `Receitas.sticker` (contorno, sombra, inclinação sorteada, pop com 13% de overshoot) e `squash` no pouso; post em colagem sobre fundo padronizado.

### Rabisco / doodle (`doodle`)
- **Serve:** educação, explicação, marca próxima e simples, conteúdo de criador. **Evite:** marca premium, dado financeiro sério.
- **Risco:** traço de espessuras diferentes e cara de amador; um traço só (2–4 px), uma cor de destaque.
- **Tokens:** raio 8–16 px; borda 2–3 px da cor do texto, levemente irregular em ilustração; sem sombra; fundo papel claro ou `grade`; tipo manuscrita só no destaque e sans no resto; movimento "on twos".
- **Vídeo/post:** perfil `divertido`; fundo `grade` ou `pontos`; tremido de desenho (`Receitas.tremido`, troca a cada 2 quadros), marca-texto e máquina de escrever; post com setas e círculos desenhados sobre a foto.

### Papercraft / pop-up de papel (`papercraft`)
- **Serve:** lançamento divertido, infantil, comida, turismo, marca artesanal, vídeo de marca que precisa ser lembrado. **Evite:** sistema, dado sério, luxo minimalista.
- **Risco:** pesado (3D no navegador) e fácil de parecer maquete de criança; um mundo denso e coeso, peças grossas, paleta da marca.
- **Tokens:** cores chapadas foscas (papel), sombra suave tingida pela cor do mundo, borda fina escura de corte, tipo arredondada.
- **Vídeo/post:** feito pela skill externa `papercraft` (MIT; instale com a skill `criar-skill`: `skill.py instalar "https://github.com/xikhar/papercraft#skills/papercraft"`): mundo de peças de cartolina que dobram em dobradiças, lente de maquete, som de papel; exporta Reels 9:16, quadrado e 4K. O clipe pronto entra no vídeo como plano `ia`/`material` com `midia`.

## Desfoque no `tokens.json`

Só estilos com vidro: `"desfoque": { "$type": "dimension", "superficie": { "$value": { "value": 16, "unit": "px" } } }` → `--desfoque-superficie` no `tokens.css` e `backdrop-blur-superficie` no Tailwind.
