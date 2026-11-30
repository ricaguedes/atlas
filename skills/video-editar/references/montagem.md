# Montagem: componentes, proxy e voz da edição

Leia na fase B (projeto, `PlanoMaterial`, `voz_editada.wav`). O projeto Remotion, o `staticFile`, o `public/` por link e a composição final `Video` estão no `contratos.md` (seção "Projeto Remotion"); API do Remotion nas skills oficiais do projeto.

## O que entra em `remotion/src/editar/`

O `criar_projeto.py --modelo editar` copia `assets/` desta skill, sem sobrescrever o que já existe:

| arquivo | papel |
|---|---|
| `edl.ts` | zod do `edl.json`, `carregarEdl()` (chame no `calculateMetadata`), `trechosEmFrames()`, `duracaoEmFrames()` |
| `PlanoMaterial.tsx` | `<PlanoMaterial plano edl />`: imagem **muda** do plano `material` |
| `Composicoes.tsx` | `<ComposicoesEditar />` (no `Root.tsx`): `VozEditada` (só áudio) e `PreviaEdicao` (só imagem do EDL) |
| `Reenquadro.tsx` | janela vertical sobre fonte 16:9 (fonte horizontal para entrega vertical) |

Importam `../tema` (`TEMA`, só para o fundo) e nada mais: legenda, transições, trilha e efeitos são da `video-motion`.

## `PlanoMaterial`

`plano.midia` decide o que desenha, sempre sem som:
- `plano/edl.json`: a timeline inteira, um trecho por `<Series.Sequence durationInFrames>` com `trimBefore` no `<Video>` do proxy. Exige a prop `edl`.
- `arquivo#ini-fim` (segundos da fonte; sem `#`, do início): um clipe, sem fala e sem corte por transcrição.
- imagem (`jpg`, `png`, `webp`…): foto em `cover` por `<CanvasImage>`. Movimento (Ken Burns) é da `video-motion`.

O dono da composição `Video` carrega o EDL uma vez (`carregarEdl()` no `calculateMetadata`) e passa `edl`; a duração do plano vem do `shotlist` (`duracao_frames`), que deve ser `duracaoEmFrames(edl)` para a timeline inteira.

## `VozEditada`: o som da edição

```bash
cd <projeto>/remotion && npx remotion render VozEditada ../audio/voz_editada.wav --codec=wav
```

Só áudio (não renderiza imagem, leva segundos): cada trecho toca o som original com `trimBefore`, fade de ~30 ms nas bordas. WAV 48 kHz estéreo. Mesma conta de frames da imagem, então `ffprobe` dá `frames / fps` (diferença de até 1 frame para o `duracao_ms` do EDL). Refaça sempre que o `edl.json` mudar. Transcrição e `palavras.json`: etapa B4 do `SKILL.md`.

## Proxy H.264 (HEVC, VFR, HDR, 4K)

```bash
python3 <skills>/video-editar/scripts/proxies.py <projeto> [--simular] [--todos]
```

O Chrome do render não decodifica HEVC/ProRes (cai em `OffthreadVideo`, lento) e VFR dessincroniza. O script gera `proxies/<mesmo-nome>.mp4`: H.264 CFR 30 fps, keyframe a cada 1 s (`-g` = fps: o seek do Remotion não trava), lado maior 1920, `crf 18`, AAC, rotação do celular já aplicada, **mesma duração**; então transcrição, silêncio e EDL valem para original e proxy. Só gera para quem precisa (4K H.264 também, por peso). HDR (`arib-std-b67`/`smpte2084`) usa tonemap com `zscale`: sem ele o script avisa que a cor sai lavada (`ffmpeg -filters | grep zscale`). O `edl.json` registra `proxy`; a composição usa `proxy ?? arquivo`, e o render final também.

## Olhar a edição

Stills das emendas em `_organizacao/folhas/` (`saidas/revisao` é da `video-revisao`):

```bash
cd <projeto>/remotion && npx remotion still PreviaEdicao ../_organizacao/folhas/emenda_t02.jpg --frame=54 --scale=0.5
```

O `montar_edl.py --validar` lista o frame de cada emenda. Com a `Video` pronta, veja também o frame do gancho e o último.

## Problemas comuns

- "falling back to OffthreadVideo" / render lento: HEVC/ProRes; gere proxy.
- Áudio ou imagem defasados: fonte VFR; proxy com CFR.
- `voz_editada.wav` com duração diferente da imagem: o `edl.json` mudou depois do render; refaça.
- Arquivo não encontrado: link quebrado (`ls -la remotion/public`) ou `staticFile` sem o caminho do contrato (`brutos/video/…`).
- `PlanoMaterial` pede `edl` e a tela sai preta: o `calculateMetadata` da `Video` não carregou o EDL.
