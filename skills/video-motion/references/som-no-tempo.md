# Imagem reagindo ao áudio

Leia quando: fazer a imagem pulsar com o grave ou cair na batida. Som em si (sfx, trilha, ducking, níveis, mix, BPM e `batidas.json`): skill `video-audio`. Nenhum componente de motion toca áudio; só a composição `Video` toca `audio/mix.wav`.

## Pulso no grave (`useBass`)

`useWindowedAudioData` + `visualizeAudio({numberOfSamples: 128})`, média dos 32 primeiros bins → `scale: 1 + 0,5 * bass`. Use `src` do contrato (`audio/mix.wav`). Dentro de `<Sequence>` o `frame` vem do pai.

## Batidas

- Fonte: `audio/batidas.json` (`batidas_ms`, `fortes_ms`), carregado pela `Video` em `dados.batidas` (e passado ao plano de `planos.tsx` se precisar, lendo com `lerJson`). `framesDeBatidas(ms)` converte para frames.
- `useBeatPulse(ms, decayMs)` dá um pulso 0→1 que cai exponencialmente depois de cada batida; `PunchIn` usa o pulso (amount 0,04–0,08). Use `fortes_ms` para o tempo forte.
- Corte e acento na batida ou 1 f antes (o olho antecipa); transição ≤ 1 batida.
