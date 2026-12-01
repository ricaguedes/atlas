# Montagem: componentes, proxy e voz da edição

Leia na fase B. Projeto de render (HyperFrames principal, Remotion secundário): `contratos.md` (seção "Projeto de render"). No HyperFrames o `montar_hf.py` (video-motion) monta o material pelo `timeline.json`: um `<video>` por trecho, com início na fonte exato; nada a copiar. As seções abaixo sobre `src/editar/` valem para o motor Remotion.

## O que entra em `remotion/src/editar/`

O `criar_projeto.py --modelo editar` copia `assets/` desta skill (sem sobrescrever):

| arquivo | papel |
|---|---|
| `edl.ts` | zod do `edl.json`, `carregarEdl()` (chame no `calculateMetadata`; traz `plano/camera.json` em `edl.camera` quando existe), `trechosEmFrames()`, `duracaoEmFrames()` |
| `PlanoMaterial.tsx` | `<PlanoMaterial plano edl />`: imagem **muda** do plano `material` |
| `Composicoes.tsx` | `<ComposicoesEditar />` (no `Root.tsx`): `VozEditada` (só áudio) e `PreviaEdicao` (só imagem do EDL) |
| `Reenquadro.tsx` | janela vertical sobre fonte 16:9 (fonte horizontal para entrega vertical) |
| `Camera.tsx`, `cameraDados.ts` | câmera do material (`plano/camera.json`) por cima do reenquadro; sem o arquivo, nada muda |

Importam só `../tema` (`TEMA`, para o fundo); legenda, transições, trilha e efeitos são da `video-motion`.

## `PlanoMaterial`

`plano.midia` decide o que desenha, sempre sem som:
- `plano/edl.json`: a timeline inteira, um trecho por `<Series.Sequence durationInFrames>` com `trimBefore` no `<Video>` do proxy. Exige a prop `edl`.
- `arquivo#ini-fim` (segundos da fonte; sem `#`, do início): um clipe, sem fala e sem corte por transcrição.
- imagem (`jpg`, `png`, `webp`…): `cover` por `<CanvasImage>`; movimento (Ken Burns) é da `video-motion`.

A `Video` carrega o EDL uma vez (`carregarEdl()` no `calculateMetadata`) e passa `edl`; a duração do plano vem do `shotlist` (`duracao_frames`), que deve ser `duracaoEmFrames(edl)` para a timeline inteira.

## Voz editada: o som da edição

Comando: B3 do `SKILL.md` (`voz_editada.py`, ffmpeg, leva segundos; vale nos dois motores): cada trecho sai da fonte pelos mesmos frames da imagem, fade de ~30 ms nas bordas; WAV 48 kHz estéreo. Mesma conta de frames da imagem: `ffprobe` dá `frames / fps` (até 1 frame de diferença do `duracao_ms` do EDL). Refaça sempre que o `edl.json` mudar.

## Proxy H.264 (HEVC, VFR, HDR, 4K)

```bash
python3 <skills>/video-editar/scripts/proxies.py <projeto> [--simular] [--todos]
```

O Chrome do render não decodifica HEVC/ProRes (cai em `OffthreadVideo`, lento) e VFR dessincroniza. Gera `proxies/<mesmo-nome>.mp4`: H.264 CFR 30 fps, keyframe a cada 1 s (`-g` = fps, para o seek não travar), lado maior 1920, `crf 18`, AAC, rotação aplicada, **mesma duração** (transcrição, silêncio e EDL valem para os dois). Só para quem precisa (4K H.264 também, por peso). HDR (`arib-std-b67`/`smpte2084`) usa tonemap com `zscale`; sem ele, aviso de cor lavada (`ffmpeg -filters | grep zscale`). O `edl.json` registra `proxy`; composição e render final usam `proxy ?? arquivo`.

## Olhar a edição

Stills das emendas em `_organizacao/folhas/` (`saidas/revisao` é da `video-revisao`):

```bash
python3 <skills>/video-motion/scripts/montar_hf.py <projeto> --render stills --quadros 53,54 --escala 0.5 --pasta folhas   # quadros vizinhos de cada emenda
```
(Remotion: `npx remotion still PreviaEdicao … --frame=54 --scale=0.5` em `remotion/`.)

Frames das emendas: `montar_edl.py --validar`. Com a `Video` pronta, veja também o gancho e o último frame.

## Problemas comuns

- "falling back to OffthreadVideo" / render lento: HEVC/ProRes; gere proxy.
- Áudio ou imagem defasados: fonte VFR; proxy com CFR.
- `voz_editada.wav` com duração diferente da imagem: o `edl.json` mudou depois do render; refaça.
- Arquivo não encontrado: link quebrado (`ls -la remotion/public`) ou `staticFile` sem o caminho do contrato (`brutos/video/…`).
- `PlanoMaterial` pede `edl` e a tela sai preta: o `calculateMetadata` da `Video` não carregou o EDL.
