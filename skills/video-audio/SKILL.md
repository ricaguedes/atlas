---
name: video-audio
description: 'Etapa do pacote `video`. Áudio do vídeo: narração TTS pt-BR (paga ou grátis) com tempo por palavra, transcrever a fala do vídeo, visemas para a boca do personagem, trilha, efeitos sonoros e mix -14 LUFS. Use após o roteiro aprovado ou ao pedir narração, voz, locução, trilha, sfx, mixagem, loudness, limpar voz de celular. Also: TTS, voiceover, lip sync, audio mix, video transcription, beat detection.'
---

# Vídeo — áudio

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Formatos e pastas: `<skills>/video/references/contratos.md` (`palavras.json`, `batidas.json`, `visemas.json`, `shotlist.json`, `custo.json`, `licencas.md`). Scripts em `<skills>/video-audio/scripts/`, todos com `--help`. Requer Node 22+, Python 3.9+ e ffmpeg (mac `brew install ffmpeg`; Windows `winget install Gyan.FFmpeg`, e `python` ou `py` no lugar de `python3`).

## Regras críticas

1. **O áudio é o relógio.** Narre antes de montar cenas. Nenhum plano tem tempo sem passar por `cronometrar.py`. Vídeo sem narração também passa por ele (estimativa do plano, encaixada nas batidas).
2. **`audio/mix.wav` é a única fonte de som.** `mixar.py` põe voz, trilha, sfx e o whoosh das transições; o vídeo entra mudo e nenhum componente toca `<Audio>` por conta própria.
3. Provedor pago só com chave (variável de ambiente) **e** `orcamento_usd > 0`. Antes de gastar rode `--simular`: grava a estimativa em `plano/custo.json` (`real: false`; tudo grátis não grava nada); a narração paga grava o gasto efetivo (`real: true`). Sem chave/orçamento cai sozinho para Kokoro e depois `say`; diga no final o que a chave melhoraria.
4. Mix final −14 LUFS / −1 dBTP; níveis, cadeia e fórmula do BPM só em `references/mix-musica-sfx.md`. Código de saída 3 = fora do alvo: refaça o mix, nunca corrija com ganho depois.
5. Trilha, sfx de arquivo e modelos de voz entram em `<projeto>/licencas.md`. Sem licença clara, não use. Chave de API nunca em arquivo do projeto nem no chat.

## Fluxo

```bash
S=<skills>/video-audio/scripts
node $S/narrar.mjs --instalar          # 1x: Kokoro em ~/.cache/estudio/kokoro e whisper.cpp em ~/.cache/estudio/whisper
node $S/narrar.mjs --simular           # provedor, requisição, custo estimado (nada é chamado)
node $S/narrar.mjs [--pausas f02=900]  # audio/narracao.wav + audio/palavras.json
python3 $S/visemas.py                  # audio/visemas.json (só se há personagem com boca animada)
python3 $S/batidas.py                  # audio/batidas.json a partir de audio/trilha.*
python3 $S/cronometrar.py              # inicio_frame/duracao_frames em plano/shotlist.json
python3 $S/mixar.py [--limpar-voz]     # audio/mix.wav + relatório de medidas
node $S/whisper.mjs transcrever <arquivo> --saida <json> [--modelo large-v3-turbo|small] [--glossario <txt>]
```

1. **Narrar.** Lê `plano/roteiro.json` e `brief.voz`. Uma chamada por fala (cache por hash de texto+voz+emoção: mudar uma fala refaz só ela). Pausas: `--pausa-ms` (450), `--pausas f01=900`, `--inicio-ms` (200), `--cauda-ms` (800). Voz por fala: `personagens[].voz` → `brief.voz.voz` → padrão feminino/masculino; texto livre ("masculina grave") vira o padrão do gênero e o log avisa. `falas: []` não narra nada.
2. **Conferir** o log: `tempo=elevenlabs|whisper|proporcional`. Proporcional é aproximado (rode `--instalar`). O whisper erra ±100–150 ms em fala contínua: serve para legenda e boca; se o lip sync pedir mais, use ElevenLabs.
3. **Visemas** (caminho `3d`): regras pt-BR para Oculus 15, boca 33 ms antes do som, `sil` nas pausas.
4. **Batidas** (com trilha): BPM, batidas e fortes (1º tempo do compasso) da trilha. `--bpm N` fixa o andamento conhecido; `--duracao-s` estende a grade além do fim da trilha (o mix a repete em loop). Aviso de "grade pouco nítida": confira de ouvido.
5. **Cronometrar.** Plano com fala começa 6 frames antes da 1ª palavra e termina onde o próximo começa; 1º plano em 0; plano sem fala ocupa a pausa entre falas (estimativa escalada, com aviso fora de ×0,5–×2). Plano com `midia: "plano/edl.json"` (caminho `editar`) dura o que o EDL dura, travado: fora da escala e da batida. Sem `palavras.json`: `round(duracao_s_estimada × fps)` encadeado. Com `batidas.json`, o início de cada plano sem fala vai para a batida mais próxima (±6 frames) sem invadir a fala vizinha. Aviso "só N frames de pausa": aumente `--pausas` e rode de novo.
6. **Mixar** (cadeia e níveis em `references/mix-musica-sfx.md`). O relatório traz voz, trilha, ducking medido, cada sfx com seu instante, LUFS e dBTP. Entregue as medidas à `video-revisao`.

Caminho `editar`: a voz é `audio/voz_editada.wav` (render do B3 da `video-editar`); sem `narracao.wav` o `mixar.py` usa essa. O plano `midia: "plano/edl.json"` tem a duração do EDL e deve ser o 1º plano (a voz começa no frame 0).
Escolha trilha e BPM antes da motion; o mix vem por último.

## Transcrição

`whisper.mjs` é o único whisper.cpp do pacote (fala gravada e alinhamento de TTS): instala sozinho em `~/.cache/estudio/whisper/<versão>/` (`WHISPER_DIR` troca a base; nada vai para o projeto) e devolve `Caption[]` em palavras inteiras (`text` com espaço antes). Padrão `large-v3-turbo`; `small` basta para alinhar TTS e rascunho. `--glossario` aceita um `.txt` com um termo por linha; termos que a transcrição quase acertou são avisados, nunca trocados. Mac/Linux compilam na 1ª vez (precisa de cmake).

## Provedor de voz

| provedor | custo ~30 s (420 caracteres) | pt-BR | tempo por palavra | quando |
|---|---|---|---|---|
| `gemini` (`gemini-3.8-flash-tts`) | ~US$ 0,007 (dobra em 2027) | muito boa; estilo por texto (`emocao`, `tom`) | não (whisper) | padrão com chave |
| `elevenlabs` (`eleven_multilingual_v2`) | ~US$ 0,035 | excelente; voz clonada | sim, por caractere | lip sync preciso, voz da marca |
| `kokoro` (local) | 0 | boa, mais monótona; `pf_dora`, `pm_alex`, `pm_santa` | whisper | grátis, padrão sem chave |
| `say` (só mac, Luciana) | 0 | robótica | whisper | último recurso |

Preços e chamadas em `references/provedores.md` (leia ao usar Gemini/ElevenLabs ou se algo falhar). Modelos por variável: `GEMINI_TTS_MODEL`, `ELEVENLABS_MODEL`.

## Pronúncia e emoção

A escrita do texto para voz (tamanho de frase, números por extenso, pontuação) é da `video-roteiro`. Aqui:
- `audio/pronuncias.json` (`{"Marca":"escrita fonética"}`) é aplicado sempre antes do TTS; `palavras.json` e a legenda mantêm a grafia original. Teste a frase com Kokoro antes de pagar. O script avisa quando sobra dígito.
- `emocao` do roteiro vira instrução de estilo no Gemini e tag no ElevenLabs v3; Kokoro e `say` ignoram.

## Trilha e SFX

- Trilha instrumental, sem vocal, mais longa que o vídeo (o mix repete em loop e faz fade), em `audio/trilha.wav|mp3`. Fontes livres, música gerada e licenças: `references/mix-musica-sfx.md`. Trilha do `acervo` já traz a linha em `licencas.md` (com autor e crédito) e o mix não a troca; `--trilha-licenca "<licença> — <url>"` é só para trilha de fora do acervo (sem ela `licencas.md` fica "A CONFIRMAR" e o mix avisa). Sem música (`brief.musica`): não deixe `trilha.*` em `audio/`.
- SFX: nomes e sintaxe (`nome`, `nome@2.5`, `nome@fim`) no contrato (`shotlist.json`); cada som, posição, variação e teto em `references/mix-musica-sfx.md`. Sem arquivo em `audio/sfx/<nome>.*` o som é sintetizado (3 tomadas por nome, sem rede, sem licença); arquivo seu vence e vai para `licencas.md` (`--sfx-licenca`). Whoosh em `whip`/`zoom` é automático: não liste. Um sfx por evento com causa na tela, nunca um por palavra.

## Armadilhas

1. Narração gerada antes do roteiro aprovado: cada mudança de texto refaz o áudio e o tempo de todos os planos.
2. Mudou a narração? Rode `cronometrar.py` de novo (e `batidas.py` se trocou a trilha).
3. `--alinhar proporcional` só em último caso: boca e legenda saem fora do tempo.
4. Kokoro sem `espeak-ng` não fonemiza pt-BR (mac `brew install espeak-ng`, Windows `winget install eSpeak-NG.eSpeak-NG`).
5. Nome de modelo TTS do Gemini muda rápido; se der 404, confira a página de preços e use `GEMINI_TTS_MODEL`.
6. Normalizar duas vezes (ganho depois do `mixar.py`) estraga o alvo; refaça o mix.
7. Sfx duplicado (no `mix.wav` e como `<Audio>` no Remotion) soa dobrado.
