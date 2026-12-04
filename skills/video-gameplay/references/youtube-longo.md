# Vídeo longo do YouTube (10–30 min)

Medido em 2026-12 em vídeos inteiros (13, 17 e 26 min) de um canal grande de Fortnite em pt-BR, quadro a quadro, com áudio separado. Números são alvo de partida; a referência do usuário (`referencia.py`) vale mais. Peças do motor: componentes do mapa (`<skills>/video-motion/references/mapa.md` §15 e §16) e câmera `foco`.

## Três tipos (escolha um e diga ao usuário)

| tipo | base | ritmo medido | espinha |
|---|---|---|---|
| **Notícia / opinião** | rosto em tela cheia ~50% do tempo + provas ~50% | 22 cortes/min, plano mediano 2,3 s; rosto nunca > 7 s sem corte | capítulos numerados; cada fato com prova em ≤ 1 s |
| **Desafio longo** | gameplay com câmera do rosto no canto | 20–25 cortes/min no gameplay comentado (plano 2,5–3 s); montagem final ~40–60/min | contador do desafio sempre na tela |
| **História com várias telas** | gameplay de 2–3 pessoas alternado | ~11 trocas de tela/min no meio, ~19 no clímax (2 s cada) | placar por pessoa; o público sabe algo que um personagem não sabe |

O detector de cena (limiar 0,3) perde jump cut no mesmo cenário e conta giro de câmera do jogo como corte: meça o ritmo olhando folhas de 2 em 2 s.

## Estrutura

- **0–15 s:** começa no meio da ação ou na frase que resume a promessa. Sem vinheta, sem logo.
- **15–45 s:** a regra em 5–8 cartões de 2–4 s (ícones, rostos recortados com contorno, um título curto), cada um com som de entrada; o último mostra a virada. Notícia: gancho pessoal ou referência ao vídeo anterior (cartão da miniatura).
- **Até ~1:30:** a aposta concreta (prêmio, meta, número) com prova na tela.
- **Meio:** um ponto de tensão a cada 60–120 s; uma piada a cada 2–3 min; em notícia, capítulos de 40 s a 3 min (5–7 no vídeo), e a frase antes de cada capítulo é cortada no meio como gancho.
- **~60% do vídeo:** reapresente a promessa (rosto + prova + texto de 1–2 palavras).
- **Clímax:** acelera (o dobro de trocas por minuto); o mesmo instante mostrado por todos os pontos de vista em trechos de 0,5–2 s substitui o replay.
- **Final (20–75 s):** reação e um pedido curto (comentário ou like), corte seco. Sem tela final longa. Pedido de inscrição repetido não apareceu em nenhum dos vídeos.

## Quadro-base do gameplay

- Câmera do rosto (já vem da gravação): canto esquerdo, ~23–24% da largura × ~34% da altura, cantos arredondados (~10 px em 1280), sem borda; no meio da altura ou embaixo.
- **Selo/placar logo abaixo da câmera**, mesma largura, ~7% da altura (componente `Contador`, `dados` `x`, `y`, `w` medidos na folha): uma cor por pessoa (perigo/vilão, aliado); o número pula no quadro exato do evento (piscada ~0,2 s, escala 1 → 1,3 → 1 em ~1,2 s). No selo do dono do canal pode morar o CTA permanente (código, @) no lugar do placar.
- Contador do desafio (meta longa): sempre visível sob a câmera, forma curta no fim (`curto`: 1000 → "1K").
- A câmera some nos lances decisivos e nas montagens; volta depois.

## Texto (cada camada tem um papel)

| camada | aparência | regra |
|---|---|---|
| legenda | sans simples, 1–3 palavras, troca a cada ~0,5 s, centro-baixo | só nos trechos de narração e nas frases que o editor quer reforçar; não o vídeo inteiro |
| `Destaque` | caixa-alta branca grossa com contorno, pop 1,1 → 1 em 3 quadros | datas, horários, chamadas; fica 2–6 s atravessando cortes; formato `enfase` |
| `Conceito` | uma palavra em serifa itálica com ponto final, sobre preto | ~1 a cada 2 min, na hora em que é dita; entra com desfoque → nítido em 0,8 s |
| `Comentario` | minúsculas com ponto final, tom de chat, canto de cima | a voz do editor (ironia, suspense com reticências); 4–6 s |
| `Capitulo` | "PARTE N" pequeno + título grande em fundo escuro com grão; acende do cinza ao branco em ~1 s | ~4 s, fala parada; impacto ou whoosh na entrada |
| texto cinético | palavra por palavra em fundo preto, palavra-chave na cor de perigo | o momento mais forte; com a trilha cortada (`"trilha": "para"`) |

## Prova e explicação

- Toda afirmação de fato ganha prova na tela em ≤ 1 s: print em modo escuro sobre fundo preto com grão, entra com fade + desfoque → nítido em 0,5 s, empurrão lento (~3%/s), marca-texto na frase-chave (`Receitas.marcador`), 2–3 prints em cascata; 2–8 s.
- **Zoom no HUD:** câmera `foco` (`alvo` no contador, vida, mapa ou item; `escala` 2–3) por 1–2 s, para provar o que ele diz.
- Cartão de número: número grande + rótulo curto colorido + seta animada, 4–6 s.
- Mapa com área destacada, inventário ampliado com contorno no item, setas que batem 2–3 vezes por segundo.

## Encurtar o repetitivo

1. Narração gravada depois, no passado, sobre tarjas (`Tarjas`) e sem câmera, resumindo o que foi cortado (5–15 s, com legenda).
2. Montagem muda "fazendo X" com reticências animadas sobre o gameplay.
3. Reta final: montagem acelerada (~1 corte/s) com o contador ampliado.

## Tensão, piada, morte e vitória

- **Tensão:** `Tensao` (brilho colorido nas bordas pulsando ~2×/s) por 10–60 s nas lutas e quase encontros; `Comentario` com reticências; tela dividida com o placar empatado.
- **Piada/bordão:** `Encolhe` (vídeo a 60–85%, inclinado 3–10°, P&B; abaixe o som do jogo no trecho à mão, ainda não é automático) + reação curta de 1–4 s; um bordão próprio repetido a cada 6–8 min com a mesma entrada vira marca do canal. Imagem de meme só própria ou com licença (`direitos.md`).
- **Morte:** `Encolhe` em P&B a ~85% por 1–2 s, depois o rosto reage. **Vitória:** `Flash` + tela do vencedor.
- Sem câmera lenta nos vídeos de história; no desafio, só no lance (~0,5×, 2–4 s, `slowmo.py` da `video-vfx`).

## Efeitos de câmera e de cor (cada um com significado fixo)

Medidos em 31 momentos conferidos nos 3 vídeos. **Um efeito forte por momento**; cor e tremida nunca somam com zoom.

| efeito | números | quando | peça |
|---|---|---|---|
| punch no quadro inteiro (jogo, câmera e selo juntos) | 1 → 1,35–1,4× em 4–6 quadros, ancorado no lado da câmera do rosto; segura 1,5–3 s e volta seco | abate, ênfase, grito | `foco` com `alvo` no lado da câmera, `escala` 1,35, `entrada` 0,15 |
| zoom rápido até o personagem ou item | 1,8–3,7× em 0,3–1 s, desacelerando (`power3.out`); depois para (não segue o alvo) | achar o inimigo ao longe, preparar o tiro, revelar item | `foco` com `alvo`, `escala`, `entrada` 0,3–1; riser terminando no início + impacto |
| lance épico | zoom ~2× + bordas brancas desfocadas (~15–20% de cada lado) + câmera lenta (0,25–0,8×) + áudio abafado, 3–5 s | o tiro decisivo | `foco` + `Efeito` `bordas`; lentidão pré-renderizada (`slowmo.py` da `video-vfx`); abafar o áudio é manual |
| P&B que cai | corte seco já em 0,85×, encolhe linear até 0,61 em ~2,1 s inclinando −3°, sobre preto | deu errado, morte | `Encolhe` com `seco`, `escala` 0,85, `ate` 0,61, `giro` −3 |
| alarme vermelho | camada vermelha que apaga em ~0,6 s | notícia alarmante | `Efeito` `alarme` + impacto |
| branco | flash de 2–4 quadros ou lavada leitosa com desfoque de 0,3–0,6 s | troca de bloco, revelação, impacto | `Flash`, `Efeito` `lavada` |
| tremida | ~2 s, saltos de ±1–2% do quadro a 15/s, com borrão | o grito depois do abate (raro: 1 em 56 min) | `Efeito` `tremida` |
| negativo em estrobo | ~0,55 s invertido / ~0,7 s normal, ~4 s, com zoom 2× no item | piada "calculando" (1 vez por vídeo) | `Efeito` `negativo` |
| frito | contraste e saturação estourados, 0,5–1 s, só na imagem da piada | piada absurda (1 vez por vídeo) | `Efeito` `frito` |

Não aparecem (não invente): troca de matiz, tinta azul, contraste estourado no jogo, RGB separado no jogo (só em texto), desfoque pulsando, glitch e espelho no gameplay, zoom que segue o personagem, tremida em todo abate. O som "estourado" de propósito (earrape) aparece uma vez num original: não use, cansa e machuca o ouvido.

## Transições

Corte seco por padrão. Virada de bloco ou revelação: `Flash` branco (2–4 quadros, pico ~75%) com impacto sonoro no mesmo quadro (`storyboard.batidas` forte), ~3 por minuto na notícia. Dissolve e fade preto quase nunca.

## Áudio

- **Trilha o vídeo todo, abaixo da voz:** notícia ~21 LU abaixo; história 18 LU na explicação subindo até ~12 LU no clímax (+6 dB ao longo do vídeo); desafio ~14 LU na abertura e 22–25 LU sob o gameplay.
- **Troca de faixa por bloco, sempre igual:** a faixa para 1–1,5 s antes, impacto + `Flash` no corte, faixa nova. Faixa ambiente no fecho.
- **Efeitos:** densos nos cartões (~25/min: pop por entrada, whoosh, brilho na revelação, subida antes da troca), raros no gameplay (1–3/min); cada flash com impacto. O som da reação ou imagem engraçada pode passar a voz por 1–2 s.
- **Voz:** comprimida (LRA 2–5 LU) na narração; gritos e reações livres. Notícia: sem pausa acima de 0,4 s (~210–220 palavras/min).
- **Jogo sob a voz:** audível, no nível da trilha; abaixa na piada.
- **Master:** −14 LUFS e −1 dBTP. Os originais medidos ficaram entre −15,7 e −17,3 LUFS com pico acima de 0 (distorção): não copie.

## Montar no Atlas

| técnica | ferramenta |
|---|---|
| momentos, corte, gancho | `momentos.py`, `cortar.py --formato horizontal --gancho` |
| placar/contador sob a câmera | componente `Contador` (gatilho = evento) |
| capítulo, conceito, destaque, comentário, tarjas, flash, moldura de piada, tensão | componentes `Capitulo`, `Conceito`, `Destaque`, `Comentario`, `Tarjas`, `Flash`, `Encolhe`, `Tensao` |
| zoom no HUD | `camera[]` do mapa com `tipo: "foco"`, `alvo`, `escala` |
| jump cut no rosto | `camera.py --fechado 1.35` |
| crédito de quem aparece, item preso ao rosto | `Credito`, `"ancora": "rosto"` |
| trilha que para | `"trilha": "para"` no plano do shotlist |
| efeitos | `eventos_sfx.py` (punch, foco e batidas viram som) + `mixar.py` |

Ainda não automatizado: várias gravações sincronizadas numa história (o `cortar.py` trabalha uma gravação por vez; junte as outras com `montar_edl.py --fonte … --acrescentar`) e tela dividida entre duas gravações.
