---
name: video-editar
description: 'Tarefas pontuais em material gravado: cortar silêncios e vícios de fala, legenda automática pt-BR em vídeo já gravado, organizar e inventariar uma pasta de mídia, reenquadrar 16:9 para 9:16. Também é a etapa do caminho `editar` do pacote `video`. Gatilhos: "corta os silêncios", "tira os ahn", "põe legenda neste vídeo", "organiza essa pasta de mídia". Also: remove silences and filler words, auto-captions, jump cuts.'
---

# Vídeo: editar material gravado

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Pastas, JSON, projeto Remotion e transcrição única: `<skills>/video/references/contratos.md`. Entregas: `plano/edl.json`, `audio/voz_editada.wav`, `audio/palavras.json` (e `PlanoMaterial` em `remotion/src/editar/`). Efeitos, legenda, trilha, mix e render final: `video-motion`, `video-audio`, `video-revisao`.

## Regras duras

1. **Nunca** apague nem sobrescreva material bruto; mover ou renomear só com OK. Organizar = dry-run, mostrar, OK, aplicar (reversível).
2. Edição só no Remotion; ffmpeg só para analisar, proxy, extrair frames e medir. Corte **não destrutivo**: nunca reencodar a fonte.
3. **Só corte o que o usuário aprovou** (proposta aprovada junto com o roteiro); sem OK, nada de `edl.json`.
4. Nunca cortar dentro de palavra; folga 30–200 ms; fade de 30 ms em toda emenda; ponto de corte preferido em silêncio ≥ 400 ms (detalhes: `references/corte-transcricao.md` §4).
5. Clipes entram **mudos**; o som é só `audio/mix.wav` (`video-audio`). `voz_editada.wav` é entrada do mix, não faixa do vídeo.
6. Nada do conteúdo do usuário (nomes, marcas, falas) entra nas skills. API do Remotion: as skills oficiais em `remotion/.agents/skills` vencem.

## Pré-requisitos (1ª vez)

`node -v` ≥ 22 (mac `brew install node`; Windows `winget install OpenJS.NodeJS.LTS`), `ffmpeg` (mac `brew install ffmpeg`; Windows `winget install Gyan.FFmpeg`), `python3` 3.9+ (Windows: `python` ou `py`). A transcrição é instalada pela `video-audio` no 1º uso (~1,6 GB). Opcional: PySceneDetect (`python3 -m pip install "scenedetect[opencv-headless]"`).

## Fase A: antes do roteiro (só análise, sem projeto Remotion)

```bash
python3 <skills>/video-editar/scripts/organizar_midia.py <projeto>              # A1 (dry-run; depois --aplicar ou --desfazer)
python3 <skills>/video-editar/scripts/folha_contato.py <projeto>/brutos/video   # A2
python3 <skills>/video-editar/scripts/transcrever.py <projeto>                  # A3: vídeos com áudio, pulando o cache
python3 <skills>/video-editar/scripts/silencios.py <projeto>/brutos/video/<arquivo>                              # A4
python3 <skills>/video-editar/scripts/propor_cortes.py <projeto>/_organizacao/transcricoes/<arquivo>.json --silencios <projeto>/_organizacao/silencios/<arquivo>.json
```

- **A1. Organizar.** Pergunte onde está o material; arquivos soltos: **copie** para o projeto. Dry-run, mostre de/para e duplicatas, OK, aplique (`references/organizar-pasta.md`).
- **A2. Assistir.** Folha de contato de cada vídeo; **olhe as imagens** e preencha "o que tem" e "uso no vídeo" no `inventario.md` (vários takes num arquivo: `cenas.py`, opcional).
- **A3. Transcrever** (só clipes com fala). Cache em `_organizacao/transcricoes/<nome>.json` (`Caption[]`); nomes, marcas e termos em `_organizacao/glossario.txt`. Música ou sala sem voz gera texto inventado: confira a `confidence` e ouça antes de propor corte.
- **A4. Propor cortes.** Gera `plano/cortes-proposta-<arquivo>.md/.json` (candidatos `c01…`). Leia a seção "Falas" inteira e some o que a regra não pega (tropeço, trecho fraco). Material sem fala: pule A3 e A4 (o corte vem do roteiro). `references/corte-transcricao.md`.
  Vídeo de referência: `referencia.py <vídeo>... --projeto <projeto>` mede ritmo de cortes, plano médio e LUFS, gera a folha para a legenda e grava `plano/referencia.md`; anote ali a legenda (palavras por página, posição em % do quadro). Esses números vencem os padrões das skills.
- **A5. Aprovação.** Inventário e proposta vão à `video-roteiro`; a lista de cortes entra **na mesma mensagem de aprovação do roteiro** (forma: `corte-transcricao.md` §3). Espere o OK. Chamada direta ("tira os silêncios deste vídeo"): sem roteiro; mostre a lista, OK, fase B.

## Fase B: depois da aprovação

```bash
python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo editar   # B1
python3 <skills>/video-editar/scripts/proxies.py <projeto>                     # B1: H.264 CFR para HEVC/VFR/HDR/4K
python3 <skills>/video-editar/scripts/montar_edl.py <projeto> --fonte brutos/video/<arq> --proposta plano/cortes-proposta-<arq>.json --aprovar c01,c03   # B2
python3 <skills>/video-editar/scripts/montar_edl.py <projeto> --validar        # B2
cd <projeto>/remotion                               # B3 (PowerShell não tem &&)
npx remotion render VozEditada ../audio/voz_editada.wav --codec=wav
ffprobe -v error -show_entries format=duration -of csv=p=0 ../audio/voz_editada.wav   # = duracao_ms do EDL, até 1 frame
python3 <skills>/video-editar/scripts/palavras_json.py <projeto>               # B4: grava audio/palavras.json
```

- **B1. Projeto e proxy.** Confira que `src/Root.tsx` renderiza `<ComposicoesEditar />` (import de `./editar/Composicoes`); se não, acrescente. `references/montagem.md`.
- **B2. Timeline.** Mais de uma fonte: repita com `--acrescentar`, na ordem do roteiro. Planos `rota: "material"` usam `midia: "plano/edl.json"` (timeline inteira) ou `arquivo#ini-fim` (clipe mudo sem fala, em segundos). Formato e regras: `references/corte-transcricao.md`. Fonte horizontal para entrega vertical: `references/reenquadrar.md`.
- **B3. Voz da edição** (composição `VozEditada`, só áudio). O mix usa esse arquivo como voz sozinho (sem `audio/narracao.wav`); `--limpar-voz` se foi gravada no celular.
- **B4. Palavras para a legenda.** Saem das transcrições das fontes (A3) e do EDL, nunca de transcrever `voz_editada.wav` (conta: `corte-transcricao.md` §7). Releia as de baixa confiança listadas (nome, marca, número), corrija **uma vez** em `_organizacao/transcricoes/<fonte>.json` (mantenha o espaço antes da palavra) e rode de novo.
- **B5. Olhar as emendas.** O `--validar` imprime o frame de cada uma; veja um still de cada (comando em `montagem.md` §Olhar a edição). Troca de roupa, objeto ou enquadramento, ou sobra de palavra cortada: corrija o EDL e refaça B2–B4. `emenda: inseguro` (meio da fala): empurre para uma pausa ou mantenha; não confie só no ASR. Stills de QA e render final: `video-revisao`.
- **B6. Passar adiante.** Atualize `etapa` e decisões em `projeto.md`. Próximas: `video-audio` (trilha, batidas, mix com `audio/voz_editada.wav` como voz), `video-motion` (`Video` usa `<PlanoMaterial>` e `audio/palavras.json`), `video-revisao`. EDL mudou depois do B3: refaça B3 e B4.

## Multiagentes
Análise da pasta: um agente por lote (`references/organizar-pasta.md`); mover, renomear e gravar `edl.json`, um agente só. Papéis: `<skills>/estudio/references/metodo.md`.
