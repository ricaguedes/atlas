# Provedores de voz: chamadas, preços, instalação

Conferido em 2026-11-30. Preço e nome de modelo mudam: confira antes de gastar.

## Gemini TTS (Google AI Studio, `GEMINI_API_KEY`)

- Modelos: `gemini-3.8-flash-tts` (padrão), `gemini-3.8-flash-lite-tts` (mais barato, menos expressivo). Os `gemini-2.5-*-preview-tts` e `gemini-3.1-flash-tts-preview` são antigos: não use.
- API atual: **Interactions** (`POST https://generativelanguage.googleapis.com/v1beta/interactions`, cabeçalho `x-goog-api-key`). Corpo: `input[0].content[0] = {type:"text", text, annotations:[{type:"speech_metadata", style}]}`, `response_format:{type:"audio"}`, `generation_config.speech_config:[{voice}]`. Resposta: áudio base64 em `steps[].content[]` com `type:"audio"` (WAV 24 kHz mono 16 bit). O script procura esse nó em qualquer ponto da resposta.
- 30 vozes pré-prontas (ex.: `Kore`, `Puck`, `Charon`, `Zephyr`, `Fenrir`, `Leda`, `Aoede`); padrão do script: `Kore` (feminina) e `Puck` (masculina). Português incluído (mais de 130 idiomas). Estilo por texto livre em `speech_metadata.style`; o script monta "emoção X, tom Y, português do Brasil, natural". Tags inline como `<pause>` existem, mas o script não as usa.
- Máximo 2 locutores por chamada (`speech_config.speakers`); o script chama uma vez por fala.
- Preço (até 31/12/2026; depois dobra): flash US$ 0,50/M tokens de texto + US$ 9/M de áudio; flash-lite US$ 0,50 + US$ 6. Áudio = 25 tokens/s. Não há faixa grátis nos modelos 3.8. Batch custa metade (não usado).
- Não devolve tempo por palavra: o `narrar.mjs` alinha com whisper.cpp.
- **Não testado com chave real**: o formato da requisição segue a documentação; o caminho foi testado contra um servidor falso (`scripts/test_provedores.mjs`).

## ElevenLabs (`ELEVENLABS_API_KEY`)

- `POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128`, cabeçalho `xi-api-key`, corpo `{text, model_id, language_code:"pt"}`. Resposta: `audio_base64` + `alignment` (`characters`, `character_start_times_seconds`, `character_end_times_seconds`). O script agrupa os caracteres em palavras e casa com as do roteiro.
- Modelo padrão `eleven_multilingual_v2` (suporta pt). `eleven_v3` (`ELEVENLABS_MODEL=eleven_v3`) aceita tags de emoção em inglês; o script traduz `emocao` (animada → `[excited]` etc.). Flash/Turbo são metade do preço e mais secos.
- Preço (agregadores, conferir no painel): US$ 0,08 por 1000 caracteres em v3/multilingual v2; US$ 0,04 em Flash/Turbo. Planos pagos liberam uso comercial; clonar voz exige consentimento da pessoa.
- `voice_id`: use o `personagens[].voz` ou `brief.voz.voz` (20 caracteres). Os padrões do script (`21m00Tcm4TlvDq8ikWAM`, `pNInz6obpgDQGcFmaJgB`) são vozes pré-feitas **não verificadas**; escolha uma na biblioteca da conta.
- **Não testado com chave real** (só contra servidor falso).

## Kokoro (grátis, local)

- `kokoro-js@1.2.1` (npm) + modelo `onnx-community/Kokoro-82M-v1.0-ONNX` (q8, ~90 MB, baixa na 1ª vez para `~/.cache/estudio/kokoro/node_modules`; `KOKORO_DIR` troca a pasta). Roda em CPU no Node 24 do Mac (testado): ~25 s para 14 s de narração (carga do modelo + síntese + whisper), sem GPU.
- O pacote só fonemiza inglês. O script usa o **espeak-ng** nativo (`espeak-ng -v pt-br --ipa`), mantém a pontuação (pausa e entonação) e entrega os fonemas ao modelo (`generate_from_ids`). Vozes pt-BR: `pf_dora` (F), `pm_alex` (M), `pm_santa` (M).
- Instalar: `node narrar.mjs --instalar` (também instala o whisper.cpp); espeak-ng: mac `brew install espeak-ng`, Windows `winget install eSpeak-NG.eSpeak-NG`, Linux `apt install espeak-ng` (testado: 1.52.0). `ESPEAK_NG` aponta o binário se não estiver no PATH. `KOKORO_DTYPE=fp32` melhora um pouco e pesa mais.
- Qualidade: inteligível (releitura por whisper confirmou), prosódia mais plana que as pagas; sem controle de emoção. `--velocidade 0.9` ajuda em frases longas.

## whisper.cpp (alinhamento e transcrição)

- Um só, em `scripts/whisper.mjs` (`instalar`, `transcrever`): `@remotion/install-whisper-cpp` instala em `~/.cache/estudio/whisper/<versão>/` (Windows `%USERPROFILE%\.cache\estudio\whisper`; `WHISPER_DIR` troca a base) o whisper.cpp 1.9.6 (Windows 1.6.0, binário pronto) e os modelos `large-v3-turbo` (1,6 GB, transcrição) e `small` (466 MB, alinhamento de TTS). Mac/Linux compilam com cmake na 1ª vez (testado no Apple Silicon, com Metal). O binário do 1.9.6 é `build/bin/whisper-cli`: o script pergunta o caminho ao helper, nunca fixa.
- O `narrar.mjs` transcreve **cada fala** (`language: pt`, token com tempo), casa as palavras ouvidas com as do roteiro (alinhamento de sequência tolerante a "3" × "três") e interpola o que não casou. Depois ajusta as bordas pelo sinal: pausa real (≥ 120 ms, ou ≥ 50 ms onde há vírgula/ponto) encerra a palavra; silêncio curto antes de p/t/k é o fecho da próxima. `--whisper-modelo large-v3-turbo` alinha melhor e é mais lento.
- Toda voz sem tempo nativo (Gemini, Kokoro, `say`) passa por este alinhamento.

## say (macOS)

`say -v Luciana` (também `Reed`, `Sandy`, `Flo`, `Eddy`, `Shelley`, `Rocko`, `Grandma`, `Grandpa`: pt_BR). Voz robótica, só para rascunho.

## Cache e idempotência

`audio/.cache/<hash>.wav|json` guarda a faixa de cada fala e seus tempos; `audio/.cache/manifesto.json` evita refazer quando a entrada é igual. Mudou provedor, voz, texto, emoção, tom ou velocidade: só aquela fala é regerada. `--forcar` ignora tudo.
