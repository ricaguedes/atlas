# Mix, trilha, batidas e SFX

Dono único dos números de mix e da fórmula do BPM. Outras skills apontam para cá.

## Cadeia do `mixar.py`

1. **Voz**: `highpass 80 Hz` + compressor leve (razão 2), ganho para `--voz-lufs` (−16), estéreo, estende com silêncio até o fim do vídeo. A duração do mix é `max(narração, fim do shotlist)`. `--limpar-voz` (voz de celular) troca por: highpass 100 Hz, `afftdn` (redução de 14 dB; o piso de ruído é medido nas pausas da própria gravação) ou `arnndn` se `ARNNDN_MODELO` apontar um modelo `.rnnn`, de-esser, EQ de presença (+2,5 dB em 3,2 kHz) e compressor mais firme (razão 3). Sem narração a voz é pulada.
2. **Trilha**: repete em loop até a duração, `afade` de entrada (0,5 s) e saída (1,5 s), ganho para `--trilha-lufs` (−22 LUFS medido na trilha inteira; sem voz, −2 LU do alvo).
3. **Ducking**: `sidechaincompress` com a voz como sidechain, razão 4:1, ataque 60 ms, soltura 350 ms. O limiar vem de `--duck-db` (12) para a voz típica (~ −20 dBFS RMS). O relatório mede o abaixamento real (média da trilha dentro das falas, sem os 150 ms de cada ponta, com e sem ducking).
4. **Recuo antes do impacto**: a trilha cai `--recuo-db` (6 dB, rampa de 20 ms) nos 5 frames antes de cada `hit` e `sub-drop` (0 desliga). O silêncio antes do golpe é o que o faz soar forte.
5. **SFX**: cada um com `adelay` na posição do shotlist, ganho `--sfx-db` (−12 dB) mais o ajuste relativo de cada som (tabela abaixo). Todos têm pico −3 dBFS (sintéticos por construção).
6. **Soma** sem normalização automática (`amix normalize=0`). Se os picos não deixam chegar ao alvo (o loudnorm linear não consegue subir sem estourar o true peak), o ganho é aplicado antes e um limitador (teto −1,7 dBFS, ataque 5 ms) segura os picos; o relatório avisa. Depois **loudnorm em 2 passes**: passe 1 mede, passe 2 aplica `measured_*` com `linear=true`; o arquivo final é medido com `ebur128` (LUFS integrado, LRA, true peak). Saída `pcm_s16le` 48 kHz estéreo.

Alvos: −14 LUFS e −1 dBTP para Reels/TikTok/Shorts (as redes não publicam alvo oficial; −14 é o padrão seguro). YouTube longo e podcast: `--lufs -16`. Aprovado = LUFS dentro de ±1 do alvo e true peak ≤ limite + 0,1; senão o código de saída é 3.

Fora do alvo: pico alto por sfx (baixe `--sfx-db`), voz muito dinâmica, trilha muito mais alta que a voz (confira `--trilha-lufs`) ou trilha com graves e picos demais para o nível (comprima ou troque a faixa). Nunca corrija com ganho depois do mix.

## Níveis (referência)

| elemento | nível relativo à voz |
|---|---|
| voz | 0 (−16 LUFS antes do mix) |
| trilha onde não há voz | −6 dB |
| trilha sob a voz | −18 dB (−6 menos 12 de ducking) |
| sfx | −12 dB, mais o ajuste do som |

Fala parece 2–3 dB mais alta que música no mesmo LUFS: não suba a trilha para "compensar". 54–68% das views começam sem som: legenda sempre que `brief.legenda`.

## SFX canônicos

Nomes válidos (outro nome é erro). Sem arquivo em `audio/sfx/<nome>.*`, o `mixar.py` sintetiza com ffmpeg e guarda em `audio/.cache/sfx/<nome>.v2.<0-2>.wav`; um arquivo seu com o mesmo nome vence (sem variação).

| nome | duração | som | ajuste | âncora |
|---|---|---|---|---|
| `whoosh` | 0,46 s | ruído rosa, corte e volume em sino; pico no centro | 0 dB | centro (automático) ou fim (`@fim`) |
| `whip` | 0,28 s | mais curto e agudo, ataque rápido | 0 dB | fim (`@fim`) |
| `hit` | 1,1 s | seno de 140 para 42 Hz + estalo | +3 dB | ataque |
| `riser` | 2,0 s | ruído que abre o filtro e sobe de volume + glissando; termina no pico | −2 dB | fim (`@fim`) |
| `pop` | 0,18 s | bolha: seno curto com queda de tom | −2 dB | ataque |
| `ding` | 1,3 s | sino com parciais inarmônicos | −2 dB | ataque |
| `click` | 0,08 s | estalo seco | −4 dB | ataque |
| `sub-drop` | 1,8 s | seno de 96 para 26 Hz, cauda longa | +3 dB | ataque |

- **Posição.** O transiente cai no instante do evento: o ataque (1ª amostra a −30 dB do pico) é medido em cada arquivo e descontado. Whoosh, whip e riser, que não têm ataque, entram no início; com `@fim` terminam no fim do plano. Os outros têm o ataque no fim do plano. Camadas típicas: `riser@fim` no plano que leva ao corte e `hit` no plano seguinte; o recuo da trilha acontece sozinho.
- **Variação e teto.** Cada nome sintético tem 3 tomadas (tom ±8%, duração ±10%, ruído com semente própria), reveladas em ordem: a n-ésima vez que o nome aparece usa a tomada n mod 3, sempre a mesma para o mesmo shotlist. Mais de 1 sfx a cada 2,5 s (o whoosh automático conta) soa genérico: o `mixar.py` avisa; tire os que não têm causa na tela.
- **Whoosh automático.** Em `transicao_saida` `whip` ou `zoom`, o centro do whoosh cai em `inicio_frame(plano seguinte) + T/2` (T = 10 frames; o plano seguinte começa em `inicio_frame` e a transição ocupa os T primeiros frames). Não liste o whoosh no plano.
- Sfx de arquivo seu: pico perto de −3 dBFS; silêncio no início não atrapalha (o ataque é medido). Bibliotecas externas (freesound.org filtrando CC0; pacotes gratuitos de estúdios): confira a licença e passe `--sfx-licenca`.

## BPM e batidas

`batidas.py` mede a trilha (PCM mono via ffmpeg, graves e resto em separado, energia a cada 5 ms; numpy se houver, senão Python puro) e grava `audio/batidas.json` `{bpm, batidas_ms, fortes_ms}`: BPM por autocorrelação (faixa 70–180, prior em 120) com ajuste fino de BPM e fase, batidas coladas ao ataque mais próximo, fortes = 1º tempo de um compasso 4/4 estimado. Medido em trilhas sintéticas de 90 a 140 BPM: erro de BPM < 0,2 e de batida ≈ 5 ms.

- **Fórmula:** frames por batida = `fps × 60 / BPM` (100 BPM a 30 fps = 18 frames). Para o motion: `beatFrame(n) = round(batidas_ms[n] × fps / 1000)`.
- Corte e entrada de elementos na batida deixam o vídeo "no ritmo"; entradas grandes e trocas de cena nos `fortes_ms`, detalhes nas batidas comuns. O `cronometrar.py` já encaixa planos sem fala na batida (±6 frames).
- BPM conhecido (página da faixa): `batidas.py --bpm N` mede só a fase. Trilha curta, sem percussão ou ambiente: avisa "grade pouco nítida"; confira de ouvido.

## Música gerada (ElevenLabs Music, opcional e paga)

`POST https://api.elevenlabs.io/v1/music`, cabeçalho `xi-api-key`, corpo `{"prompt": "...", "music_length_ms": 30000, "force_instrumental": true, "model_id": "music_v1"}` (3 s a 10 min; `music_v2`, `music_v2_5` existem). A resposta é o arquivo de áudio (salve como `audio/trilha.mp3`). Peça duração igual à do vídeo mais 3 s. Uso comercial depende do plano: confira antes de publicar. **Não testado** (sem chave). Sem chave, use música livre.

## Música livre e efeitos de banco

Use a skill `acervo`: ela busca, filtra licença comercial, baixa e registra em `licencas.md` (crédito incluído).
- Trilha: `python3 <skills>/acervo/scripts/acervo.py baixar musica <fonte>:<id> --projeto <projeto> --como trilha` (grava `audio/trilha.*`).
- Efeito real no lugar do sintético: `... baixar sfx <fonte>:<id> --projeto <projeto> --como <nome canônico>` (grava `audio/sfx/<nome>.wav`, que o mix usa primeiro).
Licença exigindo crédito: ponha também no texto da postagem.
