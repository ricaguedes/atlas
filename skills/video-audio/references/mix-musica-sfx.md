# Mix, trilha, batidas e SFX

Dono único dos números de mix e da fórmula do BPM.

## Cadeia do `mixar.py`

1. **Voz**: `highpass 80 Hz` + compressor leve (razão 2), ganho para `--voz-lufs` (−16), estéreo, silêncio até o fim. Duração do mix = `max(narração, fim do shotlist)`. `--limpar-voz` (celular) troca por: highpass 100 Hz, `afftdn` (−14 dB; piso medido nas pausas da gravação) ou `arnndn` se `ARNNDN_MODELO` apontar um `.rnnn`, de-esser, EQ de presença (+2,5 dB em 3,2 kHz) e compressor razão 3. Sem narração, pulada.
2. **Trilha**: loop até a duração, `afade` de entrada (0,5 s) e saída (1,5 s), ganho para `--trilha-lufs` (−22 LUFS na trilha inteira; sem voz, −2 LU do alvo).
3. **Ducking**: `sidechaincompress` pela voz, razão 4:1, ataque 60 ms, soltura 350 ms; limiar de `--duck-db` (12) para voz típica (~ −20 dBFS RMS). O relatório mede o abaixamento real (trilha dentro das falas, sem 150 ms de cada ponta, com e sem ducking).
4. **Recuo antes do impacto**: a trilha cai `--recuo-db` (6 dB, rampa de 20 ms) nos 5 frames antes de cada `hit` e `sub-drop` (0 desliga). **Parada seca**: plano com `"trilha": "para"` fica sem trilha (rampa de 10 ms).
5. **SFX**: `adelay` na posição do shotlist (alinhada pelo papel, abaixo), ganho `--sfx-db` (−12 dB) + o ajuste de cada som (tabela abaixo); sintéticos com pico −3 dBFS. Depois do mix, compara cada sfx com a voz (aviso se mais alto).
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

| nome | duração | som | ajuste | alinha pelo |
|---|---|---|---|---|
| `whoosh` | 0,46 s | ruído rosa, corte e volume em sino; pico no centro | 0 dB | pico |
| `whip` | 0,28 s | mais curto e agudo, ataque rápido | 0 dB | pico |
| `hit` | 1,1 s | seno de 140 para 42 Hz + estalo | +3 dB | ataque |
| `riser` | 2,0 s | ruído que abre o filtro e sobe de volume + glissando; termina no pico | −2 dB | fim do som |
| `pop` | 0,18 s | bolha: seno curto com queda de tom | −2 dB | ataque |
| `ding` | 1,3 s | sino com parciais inarmônicos | −2 dB | ataque |
| `click` | 0,08 s | estalo seco | −4 dB | ataque |
| `sub-drop` | 1,8 s | seno de 96 para 26 Hz, cauda longa | +3 dB | ataque |

- **Alinhamento pelo papel** (o instante do evento é o início do plano, `@segundos` ou `@fim`): impacto (`hit`, `sub-drop`) com o transiente no quadro do evento; `whoosh` e `whip` com o **pico de energia** (RMS em quadros de 10 ms, centro da região a 1,5 dB do máximo; não o ataque) no evento; `pop`, `click` e `ding` começam no evento (1ª amostra a −30 dB do pico, silêncio inicial não conta); `riser` termina no evento. Camada típica: `riser@3.2` + `hit@3.2` + `sub-drop` 1 quadro depois. O relatório mostra o instante do evento e quando o som começa; pico ou ataque que não cabe antes de 0 s dá aviso.
- **Variação.** 3 tomadas por nome sintético (tom ±8%, duração ±10%, ruído com semente própria): a n-ésima ocorrência usa a tomada n mod 3 (determinístico). O mesmo arquivo não volta em menos de 20 s (aviso).
- **Densidade (regra única).** Conta **momentos**, não sfx: sons a até 4 quadros um do outro são camadas do mesmo evento e contam 1; no máximo 3 camadas por momento. Corpo: no máximo 1 momento a cada 2,5 s; gancho (até `mapa.gancho_fim_ms`, padrão 4 s): 1 a cada 1,2 s. O whoosh automático conta. O `mixar.py` avisa; o `eventos_sfx.py` já propõe dentro dela.
- **Whoosh automático** (`whip`/`zoom`, não liste): pico em `inicio_frame(plano seguinte) + T/2` (T = 10 frames).
- Sfx de arquivo: pico perto de −3 dBFS (silêncio no início não atrapalha); de banco externo, confira a licença e passe `--sfx-licenca`.

## Proposta de sfx por eventos (`eventos_sfx.py`)

Junta, no tempo do vídeo final, só o que **aparece**; escreve `plano/sfx-proposta.md` (sfx01…) e `.json`. Rode depois de `cronometrar.py`, do `edl.json`, do `mapa.json` e do `camera.json`.

| evento | som |
|---|---|
| corte do EDL com `alternancia` na câmera | `whip` (forte: `whoosh`), pico na emenda; jump cut sem mudança: nada |
| câmera `chegada` (pico onde freia) e `rampa` (pico no quadro mais rápido) | `whip` leve, `whoosh` médio e forte |
| câmera `punch` | `hit` (leve: `pop`); `trava` e aproximação lenta: nada; qualquer câmera sob `tela-cheia`: nada |
| entrada/saída de item do mapa, gatilho | tela-cheia e lateral `whoosh`; sobreposição `whip`; ênfase e gatilho `pop`; saída com movimento `whip` |
| `whip`/`zoom` do shotlist | whoosh automático do mix; `corte` entre rotas diferentes: `whip` leve |

- **Um protagonista por evento**; camadas: principal, grave (`sub-drop` só nos fortes, 1 a cada 20 s), apoio (`riser` que termina no evento: só no ápice e em `hit` forte, com 2 s livres e 0,5 s de respiro, 1 a cada 20 s), doce (`click` 1 quadro antes, quando o grave não cabe).
- **Escalada:** o maior impacto (hit + sub-drop + riser) vai no ápice do gancho (o evento mais forte até `gancho_fim_ms`, o último em caso de empate); antes dele nada acima de médio; no corpo nada acima de forte, sem riser de novo em menos de 20 s.
- **Poda:** maior peso primeiro, dentro da regra de densidade; o que perde vira linha em "Descartados" com o motivo. Sem saída de mesmo papel (whoosh↔whip, pop↔click), o repetido em 20 s sai.
- **Revisão por número:** `--ajustar "sfx05 tira"`, `"sfx03 um frame antes"`, `"sfx03 2 frames depois"`, `"sfx07 troca"` (outro som do mesmo papel). Nível em dB não existe no shotlist: `--sfx-db`. `--aplicar` troca só o que veio da rodada anterior; `sfx` que já estava no shotlist fica e conta como fixo.
- **Biblioteca do usuário:** `--indexar <pasta>` grava `audio/sfx/indice.json` (duração útil sem o silêncio inicial, tempo até o pico, forma seco/sino/crescendo). Escolher o arquivo por evento ainda não existe: o shotlist só aceita o nome canônico (um arquivo por nome). Com CLAP instalado, `--buscar "<descrição em inglês>"` ordena a biblioteca por semelhança (`ferramentas-audio.md`).

## Padrões medidos (vlog-documentário longo)

Medidos com `separar.py` (voz × resto) e espectrograma num perfil de ~44 min de um canal grande; servem de alvo quando o pedido é "nesse estilo".
- **A trilha muda de nível por trecho, não fica fixa:** o que não é voz soma ~−26 LUFS na abertura e na apresentação e cai para −32 a −39 LUFS no corpo do vlog (6–13 dB a menos). Sob a voz, o ducking medido foi ~9 dB.
- **SFX não vai em todo corte:** só ~1 em cada 3 cortes tem um evento sonoro acima do acaso. O som marca **troca de bloco e revelação**, não a montagem miúda.
- **Troca de bloco = `riser` (~0,5–0,6 s) que termina exatamente no corte + `hit`/`sub-drop` com ruído no quadro do corte, e a música troca ali** (outra faixa ou outra parte da mesma). É o maior evento de cada bloco.
- **Parada seca:** na resposta de uma pergunta de efeito, a trilha (e o grave por baixo) corta a zero no corte da resposta; a fala entra no silêncio. Vale mais que qualquer impacto.
- **Grave de tensão:** sob a frase provocadora, um grave sustentado (~2 s, < 150 Hz) entra com a frase e sai com ela.
- **`whoosh` agudo** (energia de 5 a 14 kHz) no corte que entra num gráfico de tela cheia; **`ding`** (sino tonal) na frase de efeito escrita em acento.
- No `eventos_sfx.py`: marque esses pontos em `storyboard.batidas` com `forca` "forte" e deixe a densidade do corpo baixa; a parada seca é `"trilha": "para"` no plano da resposta, no shotlist (o `mixar.py` cala a trilha no plano inteiro, com rampa de 10 ms, e ela volta no plano seguinte).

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

## Epidemic Sound (opcional, assinatura paga)

Só para quem já assina. Conector, planos e licença: `<skills>/acervo/references/fontes.md`; chave sempre em variável de ambiente, nunca no chat nem em arquivo. Pergunte o plano e o uso (canal próprio, cliente, anúncio) antes de baixar.
- **Trilha:** busque por descrição ou por "parecido com" uma faixa de referência; peça o **recorte no tamanho exato do vídeo** (`duracao_s` do shotlist, até 5 min: começo, meio e fim fechados, sem loop). Salve o arquivo em `brutos/audio/` e entre pela troca de sempre: `python3 <skills>/video-audio/scripts/musica.py <projeto> --arquivo brutos/audio/<faixa> --licenca "Epidemic Sound, plano <x> — <url da faixa>"`. Stems (sem bateria, só base) servem para a trilha não competir com a fala.
- **SFX:** busque pelo papel ("short bright whoosh", "deep cinematic hit") e salve como `audio/sfx/<nome canônico>.<ext>`; rode `mixar.py --sfx-licenca "Epidemic Sound, plano <x> — <url>"` (grava uma linha por arquivo em `licencas.md`). Um arquivo por nome: troque o arquivo para mudar o som.
- Sem assinatura a conta grátis só busca e ouve: não baixe nem use prévia.

## Música livre e efeitos de banco

Skill `acervo` (busca, filtra licença comercial, baixa e registra em `licencas.md`):
- Trilha: `python3 <skills>/acervo/scripts/acervo.py baixar musica <fonte>:<id> --projeto <projeto> --como trilha` (grava `audio/trilha.*`).
- Efeito real no lugar do sintético: `... baixar sfx <fonte>:<id> --projeto <projeto> --como <nome canônico>` (grava `audio/sfx/<nome>.wav`, que o mix usa primeiro).
Licença com crédito: ponha também no texto da postagem.
