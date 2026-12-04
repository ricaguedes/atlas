---
name: video-editar
description: 'Tarefas pontuais em material gravado: cortar silêncios e vícios de fala, legenda automática pt-BR em vídeo já gravado, organizar e inventariar uma pasta de mídia, reenquadrar 16:9 para 9:16. Também é a etapa do caminho `editar` do pacote `video`. Gatilhos: "corta os silêncios", "tira os ahn", "põe legenda neste vídeo", "organiza essa pasta de mídia". Also: remove silences and filler words, auto-captions, jump cuts.'
disable-model-invocation: true
---

# Vídeo: editar material gravado

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Pastas, JSON, projeto de render e transcrição única: `<skills>/video/references/contratos.md`. Entregas: `plano/edl.json`, `audio/voz_editada.wav`, `audio/palavras.json` (no motor Remotion, também `PlanoMaterial` em `remotion/src/editar/`). Efeitos, legenda, trilha, mix e render final: `video-motion`, `video-audio`, `video-revisao`.

## Regras duras

1. **Nunca** apague nem sobrescreva material bruto; mover ou renomear só com OK. Organizar = dry-run, mostrar, OK, aplicar (reversível).
2. Edição só pelo motor do projeto (HyperFrames; Remotion no secundário); ffmpeg só para analisar, proxy, extrair frames, medir e a voz editada. Corte **não destrutivo**: nunca reencodar a fonte.
3. **O 1º corte é automático só no risco baixo** (pausa longa, silêncio de ponta, vício isolado, nota de edição). O risco alto (refação, dúvida de take, hesitação colada, fala engolida) fica **marcado** e só sai com OK do usuário; na dúvida, não corta e marca. Preferência do estúdio "cortes: mostrar a lista antes": lista, OK, corte.
4. Nunca cortar dentro de palavra; folga 30–200 ms; fade de 30 ms em toda emenda; ponto de corte preferido em silêncio ≥ 400 ms (detalhes: `references/corte-transcricao.md` §4).
5. Clipes entram **mudos**; o som é só `audio/mix.wav` (`video-audio`). `voz_editada.wav` é entrada do mix, não faixa do vídeo.
6. Nada do conteúdo do usuário (nomes, marcas, falas) entra nas skills. Sintaxe do motor: a skill oficial `hyperframes` (ou, no Remotion, as de `remotion/.agents/skills`) vence.

## Pré-requisitos (1ª vez)

`node -v` ≥ 22 (mac `brew install node`; Windows `winget install OpenJS.NodeJS.LTS`), `ffmpeg` (mac `brew install ffmpeg`; Windows `winget install Gyan.FFmpeg`), `python3` 3.9+ (Windows: `python` ou `py`). A transcrição é instalada pela `video-audio` no 1º uso (~1,6 GB). Opcional: PySceneDetect (`python3 -m pip install "scenedetect[opencv-headless]"`).

## Fase A: antes do roteiro (análise; o 1º corte do A5 usa a Fase B)

```bash
python3 <skills>/video-editar/scripts/organizar_midia.py <projeto>              # A1 (dry-run; depois --aplicar ou --desfazer)
python3 <skills>/video-editar/scripts/folha_contato.py <projeto>/brutos/video   # A2
python3 <skills>/video-editar/scripts/transcrever.py <projeto>                  # A3: vídeos com áudio, pulando o cache
python3 <skills>/video-editar/scripts/silencios.py <projeto>/brutos/video/<arquivo>                              # A4
python3 <skills>/video-editar/scripts/propor_cortes.py <projeto>/_organizacao/transcricoes/<arquivo>.json --silencios <projeto>/_organizacao/silencios/<arquivo>.json
python3 <skills>/video-editar/scripts/transcrever.py <projeto>/brutos/video/<arquivo> --trecho 12.3-15.8   # só se a proposta alertar fala engolida
```

- **A1. Organizar.** Pergunte onde está o material; arquivos soltos: **copie** para o projeto. Dry-run, mostre de/para e duplicatas, OK, aplique (`references/organizar-pasta.md`).
- **A2. Assistir.** Folha de contato de cada vídeo; **olhe as imagens** e preencha "o que tem" e "uso no vídeo" no `inventario.md` (vários takes num arquivo: `cenas.py`, opcional).
- **A3. Transcrever** (só clipes com fala). Cache em `_organizacao/transcricoes/<nome>.json` (`Caption[]`); nomes, marcas e termos em `_organizacao/glossario.txt`. Música ou sala sem voz gera texto inventado: confira a `confidence` e ouça antes de propor corte. Gravou "nota de edição … fim da nota"? Elas ficam na transcrição e são tratadas no A4 (`references/gravacao.md`).
- **A4. Propor cortes.** Gera `plano/cortes-proposta-<arquivo>.md/.json`: candidatos `c01…` com risco, `marcadores[]` (`k01…`, tempo da fonte), `notas[]` (instruções faladas, com a etapa provável) e alertas de fala engolida com o comando que retranscreve só o trecho (rode e refaça o A4). Leia a seção "Falas" inteira e some o que a regra não pega (tropeço, trecho fraco). Material sem fala: pule A3 e A4 (o corte vem do roteiro). `references/corte-transcricao.md`.
  Vídeo de referência: `referencia.py <vídeo>... --projeto <projeto>` mede ritmo de cortes, plano médio e LUFS, gera a folha para a legenda e grava `plano/referencia.md`; anote ali a legenda (palavras por página, posição em % do quadro). Esses números vencem os padrões das skills.
- **A5. Primeiro corte.** Padrão: B1, B2 com `--auto`, B3 e a prévia (`corte-transcricao.md` §5). Mostre a prévia e a lista curta (duração antes → depois, o que saiu, o que ficou marcado, notas de edição) na **mesma mensagem de aprovação do roteiro** (`video-roteiro`; forma: `corte-transcricao.md` §3); chamada direta ("tira os silêncios"): sem roteiro, só a prévia e a lista. Marcado só sai com o OK: `--auto --aprovar c05` e refaça B2–B4. Preferência "mostrar a lista antes": mostre a proposta, espere o OK, B2 com `--aprovar`. Notas de `camera`, `motion` e `som` seguem para essas etapas.

## Fase B: montar (no A5 automático logo após o A4; no modo lista, depois do OK)

```bash
python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo editar   # B1
python3 <skills>/video-editar/scripts/proxies.py <projeto>                     # B1: H.264 CFR para HEVC/VFR/HDR/4K
python3 <skills>/video-editar/scripts/montar_edl.py <projeto> --fonte brutos/video/<arq> --auto   # B2 (modo lista: --proposta plano/cortes-proposta-<arq>.json --aprovar c01,c03)
python3 <skills>/video-editar/scripts/montar_edl.py <projeto> --validar        # B2
python3 <skills>/video-editar/scripts/voz_editada.py <projeto>                # B3: audio/voz_editada.wav (ffmpeg, mesma conta de frames)
python3 <skills>/video-editar/scripts/palavras_json.py <projeto>               # B4: grava audio/palavras.json
```

- **B1. Projeto e proxy.** HyperFrames: nada a conferir (o `montar_hf.py` monta o material pelo EDL). Remotion: confira que `src/Root.tsx` renderiza `<ComposicoesEditar />`; `references/montagem.md`.
- **B2. Timeline.** Mais de uma fonte: repita com `--acrescentar`, na ordem do roteiro. Planos `rota: "material"` usam `midia: "plano/edl.json"` (timeline inteira) ou `arquivo#ini-fim` (clipe mudo sem fala, em segundos). O relatório mostra cortes, marcadores e notas com o tempo no vídeo final. Formato e regras: `references/corte-transcricao.md`. Fonte horizontal para entrega vertical: `references/camera.md`.
- **B3. Voz da edição** (`voz_editada.py`: ffmpeg pela mesma conta de frames da imagem; confere a duração com o EDL). O mix usa esse arquivo como voz sozinho (sem `audio/narracao.wav`); `--limpar-voz` se foi gravada no celular.
- **B4. Palavras para a legenda.** Saem das transcrições das fontes (A3) e do EDL, nunca de transcrever `voz_editada.wav` (conta: `corte-transcricao.md` §7). Releia as de baixa confiança listadas (nome, marca, número), corrija **uma vez** em `_organizacao/transcricoes/<fonte>.json` (mantenha o espaço antes da palavra) e rode de novo.
- **B4b. Câmera** (opcional, pessoa falando para a câmera): `python3 <skills>/video-editar/scripts/camera.py <projeto>` (depois do EDL e do `mapa.json`; refaça se um dos dois mudar) grava `plano/camera.json`; regras, formato e flags em `references/camera.md`.
- **B5. Olhar as emendas.** O `--validar` imprime o frame de cada uma; veja um still de cada (comando em `montagem.md` §Olhar a edição). Troca de roupa, objeto ou enquadramento, ou sobra de palavra cortada: corrija o EDL e refaça B2–B4. `emenda: inseguro` (meio da fala): empurre para uma pausa ou mantenha; não confie só no ASR. Stills de QA e render final: `video-revisao`.
- **B6. Passar adiante.** Atualize `etapa` e decisões em `projeto.md` (inclusive marcadores ainda abertos e notas de outras etapas). Próximas: `video-audio` (trilha, batidas, mix com `audio/voz_editada.wav` como voz), `video-motion` (monta o material pelo EDL, a câmera e a legenda de `audio/palavras.json`), `video-revisao`. EDL mudou depois do B3: refaça B3, B4 e o `cronometrar.py`; se já havia mapa, retemporize-o (`mapa.py falas`, `edl_duracao_ms` novo) e refaça `camera.py` e os sfx (eles recusam o mapa velho).

## Multiagentes
Análise da pasta: um agente por lote (`references/organizar-pasta.md`); mover, renomear e gravar `edl.json`, um agente só. Papéis: `<skills>/estudio/references/metodo.md`.
