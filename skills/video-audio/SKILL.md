---
name: video-audio
description: 'Etapa do pacote `video`. Áudio do vídeo: narração TTS pt-BR (paga ou grátis) com tempo por palavra, transcrever a fala do vídeo, visemas para a boca do personagem, trilha (inclusive música original gerada por IA), efeitos sonoros e mix -14 LUFS. Use após o roteiro aprovado ou ao pedir narração, voz, locução, trilha, gerar música, sfx, mixagem, loudness, limpar voz de celular. Also: TTS, voiceover, lip sync, AI music, Lyria, Suno track, audio mix, beat detection.'
disable-model-invocation: true
---

# Vídeo — áudio

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Formatos e pastas: `<skills>/video/references/contratos.md` (`palavras.json`, `batidas.json`, `visemas.json`, `shotlist.json`, `custo.json`, `licencas.md`). Scripts em `<skills>/video-audio/scripts/`, todos com `--help`. Requer Node 22+, Python 3.9+ e ffmpeg (mac `brew install ffmpeg`; Windows `winget install Gyan.FFmpeg`, e `python` ou `py` no lugar de `python3`).

## Regras críticas

1. **O áudio é o relógio.** Narre antes de montar cenas; nenhum plano tem tempo sem `cronometrar.py` (sem narração também: estimativa encaixada nas batidas).
2. **`audio/mix.wav` é a única fonte de som**: `mixar.py` põe voz, trilha, sfx e o whoosh das transições; nenhum componente toca `<Audio>` (sfx dobrado).
3. Provedor pago só com chave (variável de ambiente) **e** `orcamento_usd > 0`. Antes de gastar, `--simular` grava a estimativa em `plano/custo.json` (`real: false`; tudo grátis não grava); a narração paga grava o gasto (`real: true`). Sem chave/orçamento cai sozinho para Kokoro e depois `say`; diga no final o que a chave melhoraria.
4. Mix final −14 LUFS / −1 dBTP (níveis, cadeia e BPM: `references/mix-musica-sfx.md`). Saída 3 do `mixar.py` = fora do alvo: refaça o mix, nunca ganho depois (normalizar duas vezes estraga o alvo).
5. Trilha, sfx de arquivo e modelos de voz em `<projeto>/licencas.md`; sem licença clara, não use. Chave de API nunca em arquivo do projeto nem no chat.

## Fluxo

```bash
S=<skills>/video-audio/scripts
node $S/narrar.mjs --instalar          # 1x: Kokoro em ~/.cache/estudio/kokoro e whisper.cpp em ~/.cache/estudio/whisper
node $S/narrar.mjs --simular           # provedor, requisição, custo estimado (nada é chamado)
node $S/narrar.mjs [--pausas f02=900]  # audio/narracao.wav + audio/palavras.json
python3 $S/compor_voz.py               # narração + trechos gravados (plano/sequencia.json) -> mesma audio/narracao.wav, palavras.json e plano/sequencia_tempos.json
python3 $S/visemas.py                  # audio/visemas.json (só se há personagem com boca animada)
python3 $S/musica.py <projeto> --descricao "..."  # audio/trilha.mp3 pelo Lyria (--simular: sem custo)
python3 $S/batidas.py                  # audio/batidas.json a partir de audio/trilha.*
python3 $S/cronometrar.py              # inicio_frame/duracao_frames em plano/shotlist.json
python3 $S/eventos_sfx.py <projeto> [--aplicar]   # plano/sfx-proposta.md; --aplicar grava o `sfx` do shotlist
python3 $S/mixar.py [--limpar-voz]     # audio/mix.wav + relatório de medidas
python3 $S/separar.py <arquivo[#ini-fim]> --projeto . [--faixas 4]   # gerado/audio/<nome>_separar_vNN/voz.wav + sem_voz.wav (Demucs, opcional)
python3 $S/eventos_sfx.py <projeto> --indexar <pasta> | --buscar "short bright whoosh"   # biblioteca do usuário; busca por descrição com CLAP (opcional)
node $S/whisper.mjs transcrever <arquivo> --saida <json> [--modelo large-v3-turbo|small] [--glossario <txt>] [--alinhar whisperx]
```

1. **Narrar.** Lê `plano/roteiro.json` e `brief.voz`; uma chamada por fala (cache por texto+voz+emoção: mudar uma fala refaz só ela). Pausas: `--pausa-ms` (450), `--pausas f01=900`, `--inicio-ms` (200), `--cauda-ms` (800). Voz: `personagens[].voz` → `brief.voz.voz` → padrão feminino/masculino; texto livre ("masculina grave") vira o padrão do gênero, com aviso. `falas: []` não narra.
2. **Conferir** no log `tempo=elevenlabs|whisper|proporcional`. Proporcional é aproximado (rode `--instalar`; `--alinhar proporcional` só em último caso: boca e legenda fora do tempo). Whisper erra ±100–150 ms em fala contínua: basta para legenda e boca; lip sync mais fino, ElevenLabs.
   Anúncio de depoimento (narração + pessoas gravadas): descreva as partes em `plano/sequencia.json` e rode `compor_voz.py` (formato no `--help`); ele corta pelo som, nunca no tempo do whisper, e deixa uma só voz em `audio/narracao.wav`, com `plano/sequencia_tempos.json` para posicionar os planos.
3. **Visemas** (caminho `3d`): regras pt-BR para Oculus 15, boca 33 ms antes do som, `sil` nas pausas.
4. **Batidas** (com trilha): BPM, batidas e fortes (1º tempo do compasso). `--bpm N` fixa o andamento; `--duracao-s` estende a grade além do fim da trilha (o mix repete em loop). "Grade pouco nítida": confira de ouvido.
5. **Cronometrar** (regras do contrato). Plano sem fala ocupa a pausa entre falas (estimativa escalada, aviso fora de ×0,5–×2) e vai para a batida mais próxima (±6 frames) sem invadir a fala vizinha. Sem `palavras.json`: `round(duracao_s_estimada × fps)` encadeado. Aviso "só N frames de pausa": aumente `--pausas` e rode de novo. Mudou narração (ou trilha): rode de novo (e `batidas.py`).
6. **SFX por eventos.** Depois de corte, mapa e câmera travados (sem `mapa.json` ou `camera.json` usa só o shotlist e o EDL; cortes do EDL ficam mudos se não sabe quais mudam o enquadramento). Mostre `plano/sfx-proposta.md` ao usuário e ajuste por número: `--ajustar "sfx05 tira" "sfx03 um frame antes" "sfx07 troca"` (o ajuste sobrevive a nova rodada); `--aplicar` grava `nome@segundos` no shotlist. Pasta de sons do usuário: `--indexar <pasta>` (duração útil, pico, forma).
7. **Mixar.** O relatório traz voz, trilha, ducking medido, cada sfx com o instante do evento e o início do som, LUFS, dBTP e os avisos de sfx (densidade, arquivo repetido, camadas demais, mais alto que a voz, pico que não cabe antes do evento): corrija no shotlist e mixe de novo; entregue as medidas à `video-revisao`.

Caminho `editar`: sem `narracao.wav`, o `mixar.py` usa `audio/voz_editada.wav` (B3 da `video-editar`); o plano `midia: "plano/edl.json"` é o 1º e dura o EDL, travado. Trilha e BPM antes da motion; o mix por último.

## Transcrição

`whisper.mjs` é o único whisper.cpp do pacote (fala gravada e alinhamento de TTS; instalação em `references/provedores.md`). Devolve `Caption[]` em palavras inteiras (`text` com espaço antes). Padrão `large-v3-turbo`; `small` basta para alinhar TTS e rascunho. `--glossario <txt>` (um termo por linha): termo quase acertado é avisado, nunca trocado. `--alinhar whisperx` (opcional) refina início e fim de cada palavra no sinal (medido: erro mediano 43 ms contra 640 ms do whisper.cpp puro; ~10 s a mais por minuto) e cai sozinho para o whisper.cpp se não estiver instalado. Voz com música ou barulho de fundo: separe antes com `separar.py`.

## Provedor de voz

| provedor | custo ~30 s (420 caracteres) | pt-BR | tempo por palavra | quando |
|---|---|---|---|---|
| `gemini` (`gemini-3.8-flash-tts`) | ~US$ 0,007 (dobra em 2027) | muito boa; estilo por texto (`emocao`, `tom`) | não (whisper) | padrão com chave |
| `elevenlabs` (`eleven_multilingual_v2`) | ~US$ 0,035 | excelente; voz clonada | sim, por caractere | lip sync preciso, voz da marca |
| `kokoro` (local) | 0 | boa, mais monótona; `pf_dora`, `pm_alex`, `pm_santa` | whisper | grátis, padrão sem chave |
| `say` (só mac, Luciana) | 0 | robótica | whisper | último recurso |

Preços e chamadas: `references/provedores.md` (leia ao usar Gemini/ElevenLabs ou se algo falhar). Modelos por variável: `GEMINI_TTS_MODEL`, `ELEVENLABS_MODEL`.

## Pronúncia e emoção

Escrita para voz: `video-roteiro`. `audio/pronuncias.json` vale antes do TTS; `palavras.json` e legenda mantêm a grafia original. Teste a frase com Kokoro antes de pagar; o script avisa dígito que sobrou. `emocao` vira estilo no Gemini e tag no ElevenLabs v3; Kokoro e `say` ignoram.

## Trilha e SFX

- Trilha instrumental, sem vocal, em `audio/trilha.wav|mp3` (o mix repete em loop e faz fade). De onde vem, nesta ordem: (1) faixa do usuário, inclusive do Suno: `python3 $S/musica.py <projeto> --arquivo <faixa> --licenca "<plano ou licença> — <fonte>"`; (2) **Epidemic Sound**, só se o usuário é assinante (conector MCP; música recortada no tamanho exato do vídeo, mesma entrada do `--arquivo`, com `--licenca "Epidemic Sound, plano <x> — <url>"`; conector, planos e licença: `<skills>/acervo/references/fontes.md`, uso: `references/mix-musica-sfx.md`); (3) **Lyria** com chave Gemini: `musica.py <projeto> --descricao "<estilo, instrumentos, clima>" [--bpm N]` (centavos por faixa; `--simular` mostra o preço e grava a estimativa; saída 3 = sem orçamento no brief: pergunte; ouça antes de seguir); (4) banco grátis do `acervo`. Todos trocam a trilha do mesmo jeito: a anterior vai para `audio/trilhas/` com a licença, e a nova já entra com a linha em `licencas.md`. Nunca copie por cima de `audio/trilha.*`. Prompt, modelos e termos: `references/mix-musica-sfx.md`. Sem música (`brief.musica`): nada de `trilha.*` em `audio/`.
- SFX: sintaxe no contrato (`nome`, `nome@segundos`, `nome@fim`); sons, alinhamento por papel, regra de densidade e a proposta por eventos em `references/mix-musica-sfx.md`. Sem arquivo em `audio/sfx/<nome>.*` é sintetizado (sem rede, sem licença); arquivo seu ou do Epidemic vence e vai para `licencas.md` (`--sfx-licenca "<licença> — <url>"`). Um sfx por evento com causa na tela, nunca um por palavra: quem decide é o `eventos_sfx.py`, não o texto da fala.

## Ferramentas locais opcionais

Demucs (separar voz e música: `separar.py`, quando usar em vez de `--limpar-voz`), CLAP (buscar sfx por descrição em inglês) e WhisperX (alinhar palavras): números medidos, licenças e instalação mac/Windows em `references/ferramentas-audio.md` (leia ao usar uma delas). Instalam no ambiente da `video-vfx`: `python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar demucs|clap|whisperx`.

## Armadilhas

1. Narração antes do roteiro aprovado: cada mudança de texto refaz o áudio e o tempo de todos os planos.
2. Kokoro sem `espeak-ng` não fonemiza pt-BR (instalação: `provedores.md`).
3. Modelo TTS do Gemini muda de nome rápido; 404: confira a página de preços e use `GEMINI_TTS_MODEL`.
