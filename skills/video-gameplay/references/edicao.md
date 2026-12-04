# Edição de gameplay: estilos, tipos e números

Medido em 2026-12 em 9 vídeos de criadores grandes de Fortnite (Shorts inteiros; vídeos longos só no 1º minuto). Números são alvo de partida, não lei: a referência do usuário (`referencia.py`) vale mais.

## Estilos (escolha um por vídeo e diga ao usuário)

| estilo | base | ritmo | o que segura |
|---|---|---|---|
| **Short dividido** | rosto em cima, jogo embaixo (9:16) | corte no jogo a cada 2,4–2,8 s; 3 cortes nos 3 primeiros s | legenda palavra a palavra quase contínua, reação do rosto, payoff no fim |
| **Vídeo longo do YouTube** (notícia, desafio, história com várias telas) | rosto + provas, ou gameplay com câmera no canto e placar | 11–25 cortes/min conforme o tipo | guia de vídeo longo desta skill (medido em vídeos inteiros) |
| **Gameplay corrido** (longo) | jogo em tela cheia, rosto em PiP no canto | 6–13 s por plano; trechos de 15–50 s sem corte | a jogada em si e a narração; insertos raros (zoom num ícone, mapa) |
| **Montagem relâmpago** | imagens e trechos curtos | 1 corte por segundo na abertura, depois 1,0–1,6 s | zoom em degrau entre cortes (1,4–3×), memes de reação a cada 20–30 s |

Short de uma jogada só (uma eliminação longa, uma vitória): pode segurar 8–25 s sem corte se a ação não para.

## Tipos de edição

1. **Layout dividido 9:16**: rosto em 28–40% da altura (padrão do pacote 40%; 28–35% quando a câmera é pequena ou o jogo pede espaço), jogo no resto, fio de 2–4 px na cor de destaque entre os dois. Nos criadores medidos o rosto quase nunca corta (gravam o rosto à parte ou cortam só dentro de uma jogada); numa gravação única os dois cortam juntos: prefira momentos longos e bordas em que a reação continua. `layout.py --tipo dividido`.
2. **Câmera do rosto em PiP** (longo): canto do quadro, ~22–25% da largura × ~30% da altura, jogo em tela cheia. Normalmente já vem assim da gravação (cena do programa de stream); não remonte.
3. **Legenda palavra a palavra** (Shorts): 1–3 palavras por cartão, 0,5–1 s cada (até ~2 s com 2 palavras), caixa-alta grossa com contorno ou caixa translúcida; sobre a emenda rosto/jogo (~38–40% da altura) ou a ~70%. Palavra ativa na cor de destaque. No longo: 2–3 palavras pequenas embaixo, ou só texto de ênfase.
4. **Punch-in no corte** (rosto): a cada corte o enquadramento alterna entre 2–3 níveis, razão 1,12–1,75× (mediana 1,4–1,5×), sem movimento dentro do plano: `camera.py --fechado 1.4`. Sobre imagem parada (montagem): até 2–3×.
5. **Punch no evento do jogo**: na eliminação, no contador, na vitória e na reação forte (`cortar.py --mapa`); o som acompanha (`eventos_sfx.py`). Nunca dois punches a menos de 1,5 s.
6. **Texto de ênfase**: 1–3 palavras grossas, branco ou amarelo com contorno preto, a ~75–85% da altura; a palavra-chave numa segunda cor (vermelho para perigo ou perda, verde para ganho). No mapa: item `enfase` ou `sobreposicao` na palavra dita.
7. **Inserto de print** (notícia, post, tweet): fundo escuro, print com ~90% da largura, marca-texto na frase-chave (`Receitas.marcador`), empurrão lento 1,05–1,2× em 1–3 s; 2–6 s na tela.
8. **Cartão de número**: fundo escuro, número grande + rótulo curto colorido, seta animada; 4–6 s (`Receitas.contador`, `seta`).
9. **Rótulo no jogo**: seta ou fio até o personagem, o item ou o HUD com 1–2 palavras (`Receitas.rotulo`, `seta`, `contorno` no contador).
10. **Reação curta** (1–2 s): só com imagem ou clipe com licença ou do próprio criador; meme tirado de filme, série ou rede é proibido (`direitos.md`).
11. **Vinheta de abertura** (longo, opcional): 1–6 s; acima disso perde gente. Peça aprovada do cliente se houver (`estudio.py mostrar`).
12. **Transição**: corte seco é o padrão; flash branco de 1 quadro a 0,5 s em virada de assunto; dissolve quase nunca.
13. **CTA final**: o código do mapa, o canal ou "segue para mais" grande, na cor de destaque, nos últimos 2–3 s, junto com a legenda; ou o próprio jogo pedindo o like. Sem cartela longa depois do payoff.
14. **Congelado** só em tela parada que precisa ser lida (mapa, print, cartão); congelar a ação com texto não apareceu nas medidas.

## Abertura (primeiros 3 s)

- Short: o layout e a legenda desde o quadro 0; a frase-gancho dita (ou o payoff do `--gancho`) antes de 2 s; 2–3 cortes no jogo.
- Longo com rosto: palavra grande na primeira frase, primeiro inserto até ~8 s.
- Abrir com vinheta muda ou tela preta só no estilo gameplay corrido, e curta.

## Som

- **Voz acima do jogo:** voz e jogo chegam misturados na gravação (`voz_editada.wav`); o `mixar.py` só abaixa a trilha. Para o jogo cair 8–12 dB sob a fala, grave em faixas separadas (programa de stream com áudio multipista) ou separe antes (`separar.py` da `video-audio`). Trilha extra, se houver, mais baixa que o jogo.
- **Loudness:** Shorts medidos entre −7 e −16 LUFS (comprimidos: p10–p90 dentro de 8–10 dB); entregue a −14 LUFS e −1 dBTP (o pico de quem passa de 0 dBFS é defeito, não estilo).
- **Efeitos:** nos Shorts com rosto, poucos e só nos eventos (1,5–2,6 por minuto acima de +9 dB); no gameplay corrido o próprio jogo dá 15–35 saltos por minuto, então efeito de edição só no punch e na troca de bloco. Densidade e camadas: `<skills>/video-audio/references/mix-musica-sfx.md`.

## Antes de mostrar

1. Os 2 primeiros segundos mostram ou prometem o melhor momento?
2. Algum trecho de jogo passa de ~8 s (Short) sem corte, punch ou texto, sem que a ação segure?
3. Nenhuma reação ficou cortada pela metade e a legenda não cobre a mira nem o HUD que importa?
4. Este vídeo é diferente do anterior do mesmo criador (gancho, ordem, ênfases)?
