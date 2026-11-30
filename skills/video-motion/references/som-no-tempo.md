# Imagem reagindo ao áudio

Imagem pulsando com o grave ou caindo na batida. Som em si (sfx, trilha, mix, BPM): skill `video-audio`.

## Pulso no grave (`useBass`)

`useWindowedAudioData` + `visualizeAudio({numberOfSamples: 128})`, média dos 32 primeiros bins → `scale: 1 + 0,5 * bass`. Use `src` do contrato (`audio/mix.wav`). Dentro de `<Sequence>` o `frame` vem do pai.

## Batidas

- `audio/batidas.json` chega pela `Video` em `dados.batidas` (plano de `planos.tsx` lê com `lerJson`); `framesDeBatidas(ms)` converte para frames.
- `useBeatPulse(ms, decayMs)` dá um pulso 0→1 que cai exponencialmente depois de cada batida; `PunchIn` usa o pulso (amount 0,04–0,08). Use `fortes_ms` para o tempo forte.
- Corte e acento na batida ou 1 f antes (o olho antecipa); transição ≤ 1 batida.
