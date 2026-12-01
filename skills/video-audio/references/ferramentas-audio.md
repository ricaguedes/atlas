# Ferramentas locais de áudio: Demucs, CLAP, WhisperX

Conferido em 2026-12-01. Todas rodam no ambiente Python da `video-vfx` (fonte única da instalação): `python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar demucs|clap|whisperx` (Windows: `python`; precisa antes do `--instalar py`). Sem elas o pacote funciona como antes.

## Demucs: separar voz, música, bateria (`separar.py`)

- `demucs` 4.1.0, licença MIT (código e pesos `htdemucs`, ~80 MB, baixam no 1º uso). Mac: MPS (~3× mais rápido que CPU); Windows/Linux: CUDA se houver, senão CPU.
- `separar.py <arquivo[#ini-fim]> --projeto . [--faixas 2|4] [--modelo htdemucs_ft]` grava `gerado/audio/<nome>_separar_vNN/` (`voz.wav`, `sem_voz.wav`; com `--faixas 4` também `bateria.wav`, `baixo.wav`, `outros.wav`) + `separar.json`. Nunca toca `brutos/`. Mesma entrada reaproveita; licença vai para `licencas.md`.
- **Medido** (voz TTS + música sintética, 11 s): música na faixa de voz cai 27 dB (a música estava 4 dB abaixo da voz; fica 31 dB abaixo), voz fiel (SDR 18,5 dB), voz sobrando na faixa de música −33 dB. 11 s de áudio: 7,5 s em MPS; 60 s: 13 s em MPS, 40 s em CPU.
- **Quando usar:**
  - Gravação com música de fundo, para usar a voz no mix: `separar.py` e passe `voz.wav` como narração. O `mixar.py --limpar-voz` só tira chiado estacionário (mesma mistura: a música cai ~7 dB em relação à voz e a voz muda de timbre); não separa música. Chiado sem música: `--limpar-voz`. Música ou barulho de fundo variável: Demucs (depois, se sobrar chiado, `--limpar-voz`).
  - Tirar a música de um vídeo para pôr trilha nova: use `voz.wav` como áudio do vídeo.
  - Transcrever melhor: `whisper.mjs transcrever gerado/audio/<...>/voz.wav`.
- Vozes cantadas contam como "voz". Música de terceiros: separar não dá o direito de usá-la; confira a licença antes.

## CLAP: buscar efeito sonoro por descrição (`clap_sfx.py`)

- Modelo `laion/larger_clap_general` via `transformers` (pesos Apache-2.0, código LAION-CLAP CC0; ~0,75 GB, 1 vez). Só os 10 s iniciais de cada som entram no índice.
- `eventos_sfx.py <projeto> --indexar <pasta>` grava `audio/sfx/indice.json` como sempre e, com CLAP, também `audio/sfx/indice-clap.json` (incremental: só som novo ou alterado). `eventos_sfx.py <projeto> --buscar "deep long whoosh" -n 5` ordena os arquivos por semelhança (0 a 1; acima de ~0,15 já é parecido) e mostra duração útil e forma.
- **Consulta em inglês, curta e concreta** ("short bright whoosh", "heavy low impact", "soft click"); em português casa mal (medido). Traduza o pedido antes de buscar.
- **Medido** (10 sons sintéticos): o certo em 1º lugar em 8 de 10 consultas e entre os 3 primeiros em 10 de 10; indexar 10 sons: 11 s (modelo carregando). Sons reais devem ir melhor. O resultado só ordena candidatos: ouça antes de usar; o shotlist continua aceitando só os nomes canônicos (o arquivo escolhido entra como `audio/sfx/<nome>.<ext>`).

## WhisperX: alinhar palavras (opcional, `--alinhar whisperx`)

- `whisperx` 3.8.6 (BSD-2) + wav2vec2 pt-BR (`jonatasgrosman/wav2vec2-large-xlsr-53-portuguese`, Apache-2.0, ~1,2 GB, baixa no `--instalar`). O doctor instala com `--no-deps`: o pacote fixa `torch 2.8` e quebraria o resto do ambiente. Só o alinhamento é usado: o **texto continua sendo do whisper.cpp**; o WhisperX reposiciona início e fim de cada palavra no sinal.
- `node whisper.mjs transcrever <arq> --saida <json> --alinhar whisperx` (mesma saída `Caption[]`); sem o ambiente ou com qualquer falha avisa e entrega o tempo do whisper.cpp.
- **Medido** (69 palavras de voz do `say` com bordas exatas conhecidas, pausas de 30 ms a 600 ms): erro mediano de borda 43 ms (90 % dentro de 100 ms) contra 640 ms do whisper.cpp puro (6 % dentro de 100 ms); na narração contínua de TTS, 112 ms de diferença para o ajuste por sinal do `narrar.mjs`. Custo: ~10 s por minuto de fala em MPS ou CPU, além da transcrição (whisper.cpp: ~9 s por minuto no Metal).
- Contras: as bordas ficam coladas à voz (parte dos quadros com fala fica entre palavras) e palavra com número ou símbolo não é alinhada (mantém o tempo original). Em conversa real não há referência exata: contra as pausas do sinal os dois ficaram parecidos (mediana 77 × 90 ms).
- **Quando usar:** legenda palavra a palavra, corte por transcrição e animação presa à palavra em fala gravada. TTS narrado pelo `narrar.mjs` não precisa (já ajusta pelo sinal).
