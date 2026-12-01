# Mix, trilha, batidas e SFX

Dono único dos números de mix e da fórmula do BPM.

## Cadeia do `mixar.py`

1. **Voz**: `highpass 80 Hz` + compressor leve (razão 2), ganho para `--voz-lufs` (−16), estéreo, silêncio até o fim. Duração do mix = `max(narração, fim do shotlist)`. `--limpar-voz` (celular) troca por: highpass 100 Hz, `afftdn` (−14 dB; piso medido nas pausas da gravação) ou `arnndn` se `ARNNDN_MODELO` apontar um `.rnnn`, de-esser, EQ de presença (+2,5 dB em 3,2 kHz) e compressor razão 3. Sem narração, pulada.
2. **Trilha**: loop até a duração, `afade` de entrada (0,5 s) e saída (1,5 s), ganho para `--trilha-lufs` (−22 LUFS na trilha inteira; sem voz, −2 LU do alvo).
3. **Ducking**: `sidechaincompress` pela voz, razão 4:1, ataque 60 ms, soltura 350 ms; limiar de `--duck-db` (12) para voz típica (~ −20 dBFS RMS). O relatório mede o abaixamento real (trilha dentro das falas, sem 150 ms de cada ponta, com e sem ducking).
4. **Recuo antes do impacto**: a trilha cai `--recuo-db` (6 dB, rampa de 20 ms) nos 5 frames antes de cada `hit` e `sub-drop` (0 desliga).
5. **SFX**: `adelay` na posição do shotlist, ganho `--sfx-db` (−12 dB) + o ajuste de cada som (tabela abaixo); sintéticos com pico −3 dBFS.
6. **Soma** sem normalização (`amix normalize=0`). Picos que impedem o alvo (loudnorm linear não sobe sem estourar o true peak): ganho antes e limitador (teto −1,7 dBFS, ataque 5 ms), com aviso. Depois **loudnorm em 2 passes** (mede; aplica `measured_*` com `linear=true`) e medida final com `ebur128` (LUFS integrado, LRA, true peak). Saída `pcm_s16le` 48 kHz estéreo.

Alvos: −14 LUFS e −1 dBTP para Reels/TikTok/Shorts (sem alvo oficial das redes; −14 é o seguro). YouTube longo e podcast: `--lufs -16`. Aprovado = LUFS a ±1 do alvo e true peak ≤ limite + 0,1; senão saída 3.

Fora do alvo: pico de sfx (baixe `--sfx-db`), voz muito dinâmica, trilha alta demais (`--trilha-lufs`) ou com graves e picos demais (comprima ou troque a faixa).

## Níveis (referência)

| elemento | nível relativo à voz |
|---|---|
| voz | 0 (−16 LUFS antes do mix) |
| trilha onde não há voz | −6 dB |
| trilha sob a voz | −18 dB (−6 menos 12 de ducking) |
| sfx | −12 dB, mais o ajuste do som |

Fala parece 2–3 dB mais alta que música no mesmo LUFS: não suba a trilha para "compensar".

## SFX canônicos

Outro nome é erro. Sem arquivo em `audio/sfx/<nome>.*`, o `mixar.py` sintetiza em `audio/.cache/sfx/<nome>.v2.<0-2>.wav`; arquivo seu de mesmo nome vence (sem variação).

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

- **Posição.** O ataque (1ª amostra a −30 dB do pico) é medido em cada arquivo e cai no instante do evento. Whoosh, whip e riser (sem ataque) entram no início; com `@fim` terminam no fim do plano. Camada típica: `riser@fim` no plano que leva ao corte e `hit` no seguinte.
- **Variação e teto.** 3 tomadas por nome sintético (tom ±8%, duração ±10%, ruído com semente própria): a n-ésima ocorrência usa a tomada n mod 3 (determinístico). Mais de 1 sfx a cada 2,5 s (o whoosh automático conta) soa genérico: o `mixar.py` avisa; tire os sem causa na tela.
- **Whoosh automático** (`whip`/`zoom`, não liste): centro em `inicio_frame(plano seguinte) + T/2` (T = 10 frames).
- Sfx de arquivo: pico perto de −3 dBFS (silêncio no início não atrapalha); de banco externo, confira a licença e passe `--sfx-licenca`.

## BPM e batidas

`batidas.py` (numpy se houver, senão Python puro): BPM por autocorrelação (70–180, prior em 120) com ajuste fino de BPM e fase, batidas coladas ao ataque mais próximo, fortes = 1º tempo de um 4/4 estimado. Em trilhas sintéticas de 90 a 140 BPM: erro de BPM < 0,2 e de batida ≈ 5 ms.

- **Fórmula:** frames por batida = `fps × 60 / BPM` (100 BPM a 30 fps = 18 frames). Para o motion: `beatFrame(n) = round(batidas_ms[n] × fps / 1000)`.
- Entradas grandes e trocas de cena nos `fortes_ms`; detalhes nas batidas comuns.
- `--bpm N` mede só a fase. Trilha curta, sem percussão ou ambiente: "grade pouco nítida".

## Música gerada por IA

Conferido em 2026-12-01 (`ai.google.dev/gemini-api/docs/music-generation`).
- **Lyria (Google AI Studio, padrão)**: `musica.py`, mesma `GEMINI_API_KEY` da `video-ia`. `lyria-3-clip-preview` = 30 s fixos (vídeo curto: o mix faz o loop); `lyria-3.5` = faixa com começo, meio e fim, duração pedida no prompt (até ~3 min; vídeo mais longo, o mix repete). MP3 44,1 kHz estéreo com SynthID inaudível. Preço por faixa em `<skills>/video-ia/assets/precos.json`: em 2026-12-01 ainda não está na página oficial (valor de terceiros); confira no faturamento depois da 1ª geração.
- **Prompt que funciona**: gênero, 2–3 instrumentos, clima, BPM (o vídeo tem ritmo de corte: 90–110 calmo, 120–128 animado), estrutura ("intro curta, cresce aos 0:15, final limpo"). Nome de artista e letra protegida são bloqueados: descreva o som ("violão dedilhado estilo MPB"). Sempre instrumental (o script acrescenta).
- **Cada geração sai diferente**, mesmo com o mesmo prompt: gere, ouça e regenere (a anterior vai para `audio/trilhas/vNN` com licença e prompt; a mesma troca vale para a trilha do `acervo`). Teste o estilo no clip e só então gere a faixa longa.
- **Uso**: o Google não reivindica a propriedade do que é gerado (`ai.google.dev/gemini-api/terms`); antes de publicar comercialmente, e sempre antes de distribuir a música em si (Spotify, distribuidora), leia os termos vigentes.
- **ElevenLabs Music** (alternativa paga): `POST https://api.elevenlabs.io/v1/music`, `xi-api-key`, `{"prompt": "...", "music_length_ms": 30000, "force_instrumental": true, "model_id": "music_v1"}`; uso comercial depende do plano. Não testado.
- **Suno** não tem API pública: o usuário gera no site ou app, põe o arquivo em `brutos/audio/` e diz o plano dele (o gratuito não permite uso comercial). Entra pela mesma troca: `musica.py <projeto> --arquivo brutos/audio/<faixa> --licenca "Suno, plano <x> — suno.com"` (vale para qualquer faixa do usuário; nunca copie por cima de `audio/trilha.*`).

## Música livre e efeitos de banco

Skill `acervo` (busca, filtra licença comercial, baixa e registra em `licencas.md`):
- Trilha: `python3 <skills>/acervo/scripts/acervo.py baixar musica <fonte>:<id> --projeto <projeto> --como trilha` (grava `audio/trilha.*`).
- Efeito real no lugar do sintético: `... baixar sfx <fonte>:<id> --projeto <projeto> --como <nome canônico>` (grava `audio/sfx/<nome>.wav`, que o mix usa primeiro).
Licença com crédito: ponha também no texto da postagem.
