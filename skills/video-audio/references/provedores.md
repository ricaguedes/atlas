# Provedores de voz: chamadas, preços, instalação

Conferido em 2026-11-30. Preço e nome de modelo mudam: confira antes de gastar.

## Gemini TTS (Google AI Studio, `GEMINI_API_KEY`)

- Modelos: `gemini-3.8-flash-tts` (padrão), `gemini-3.8-flash-lite-tts` (mais barato, menos expressivo). Não use `gemini-2.5-*-preview-tts` nem `gemini-3.1-flash-tts-preview`.
- API atual: **Interactions** (`POST https://generativelanguage.googleapis.com/v1beta/interactions`, cabeçalho `x-goog-api-key`). Corpo: `input[0].content[0] = {type:"text", text, annotations:[{type:"speech_metadata", style}]}`, `response_format:{type:"audio"}`, `generation_config.speech_config:[{voice}]`. Resposta: áudio base64 em `steps[].content[]` com `type:"audio"` (WAV 24 kHz mono 16 bit), procurado em qualquer ponto da resposta.
- 30 vozes (ex.: `Charon`, `Zephyr`); padrão `Kore` (feminina) e `Puck` (masculina). Estilo em `speech_metadata.style`: o script monta "emoção X, tom Y, português do Brasil, natural". Uma chamada por fala.
- Preço (até 31/12/2026; depois dobra): flash US$ 0,50/M tokens de texto + US$ 9/M de áudio; flash-lite US$ 0,50 + US$ 6. Áudio = 25 tokens/s. Sem faixa grátis nos 3.8.
- Sem tempo por palavra: alinhado com whisper.cpp.
- **Não testado com chave real** (só contra servidor falso, `scripts/test_provedores.mjs`).

## ElevenLabs (`ELEVENLABS_API_KEY`)

- `POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128`, cabeçalho `xi-api-key`, corpo `{text, model_id, language_code:"pt"}`. Resposta: `audio_base64` + `alignment` (`characters`, `character_start_times_seconds`, `character_end_times_seconds`), agrupado em palavras e casado com o roteiro.
- Padrão `eleven_multilingual_v2`. `eleven_v3` (`ELEVENLABS_MODEL=eleven_v3`) aceita tags de emoção; o script traduz `emocao` (animada → `[excited]`). Flash/Turbo: metade do preço, mais secos.
- Preço (agregadores, conferir no painel): US$ 0,08 por 1000 caracteres em v3/multilingual v2; US$ 0,04 em Flash/Turbo. Planos pagos liberam uso comercial; clonar voz exige consentimento da pessoa.
- `voice_id` (20 caracteres) de `personagens[].voz` ou `brief.voz.voz`. Os padrões do script (`21m00Tcm4TlvDq8ikWAM`, `pNInz6obpgDQGcFmaJgB`) **não foram verificados**; escolha na biblioteca da conta.
- **Não testado com chave real** (só contra servidor falso).

## Kokoro (grátis, local)

- `kokoro-js@1.2.1` + `onnx-community/Kokoro-82M-v1.0-ONNX` (q8, ~90 MB, baixa na 1ª vez para `~/.cache/estudio/kokoro/node_modules`; `KOKORO_DIR` troca). CPU no Mac (testado): ~25 s para 14 s de narração, com whisper.
- O pacote só fonemiza inglês: o script usa o **espeak-ng** nativo (`espeak-ng -v pt-br --ipa`, mantendo a pontuação) e `generate_from_ids`. Vozes pt-BR: `pf_dora` (F), `pm_alex` (M), `pm_santa` (M).
- Instalar: `node narrar.mjs --instalar` (também instala o whisper.cpp); espeak-ng: mac `brew install espeak-ng`, Windows `winget install eSpeak-NG.eSpeak-NG`, Linux `apt install espeak-ng` (testado: 1.52.0). `ESPEAK_NG` aponta o binário se não estiver no PATH. `KOKORO_DTYPE=fp32` melhora um pouco e pesa mais.
- Inteligível, prosódia mais plana, sem emoção. `--velocidade 0.9` ajuda em frases longas.

## whisper.cpp (alinhamento e transcrição)

- `scripts/whisper.mjs` (`instalar`, `transcrever`): `@remotion/install-whisper-cpp` instala em `~/.cache/estudio/whisper/<versão>/` (Windows `%USERPROFILE%\.cache\estudio\whisper`; `WHISPER_DIR` troca a base; nada no projeto) o whisper.cpp 1.9.6 (Windows 1.6.0, binário pronto) e os modelos `large-v3-turbo` (1,6 GB) e `small` (466 MB). Mac/Linux compilam com cmake na 1ª vez (testado no Apple Silicon, Metal). Binário `build/bin/whisper-cli`: caminho perguntado ao helper, nunca fixo.
- Voz sem tempo nativo (Gemini, Kokoro, `say`): o `narrar.mjs` transcreve **cada fala**, casa com o roteiro (tolerante a "3" × "três"), interpola o resto e ajusta as bordas pelo sinal (pausa ≥ 120 ms, ou ≥ 50 ms em vírgula/ponto, encerra a palavra; silêncio curto antes de p/t/k é o fecho da próxima). `--whisper-modelo large-v3-turbo` alinha melhor, mais lento.

## VoiceStudio (grátis, local, opcional; não integrado ao `narrar.mjs`)

App aberto (AGPL-3.0, `github.com/debpalash/VoiceStudio`, conferido em 2026-12-01) que roda no computador: clonar a própria voz, desenhar voz, **dublar um vídeo** para outro idioma no tempo da fala original, transcrever; tem API local e MCP. Use quando o usuário quer narrar com a voz dele sem pagar, ou dublar um vídeo pronto. A faixa gerada entra como `audio/narracao.wav` (o `narrar.mjs` alinha os tempos com o whisper) ou, na dublagem, como voz nova do vídeo.
- **Licença do modelo, não do app:** o modelo padrão (OmniVoice) é **não comercial** (CC BY-NC). Para vídeo de negócio, escolha no gerenciador de modelos um com licença comercial (ex.: Apache-2.0) e anote modelo e licença em `licencas.md`.
- Clonar voz só da própria pessoa ou com consentimento por escrito dela.

## say (macOS)

`say -v Luciana` (outras pt_BR: `Reed`, `Sandy`, `Flo`, `Eddy`…). Robótica, só rascunho.

## Cache e idempotência

`audio/.cache/<hash>.wav|json` (faixa e tempos de cada fala) + `audio/.cache/manifesto.json`. Mudou provedor, voz, texto, emoção, tom ou velocidade: só aquela fala é regerada. `--forcar` ignora.
