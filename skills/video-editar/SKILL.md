---
name: video-editar
description: 'Tarefas pontuais em material gravado: cortar silêncios e vícios de fala, legenda automática pt-BR em vídeo já gravado, organizar e inventariar uma pasta de mídia, reenquadrar 16:9 para 9:16. Também é a etapa do caminho `editar` do pacote `video`. Gatilhos: "corta os silêncios", "tira os ahn", "põe legenda neste vídeo", "organiza essa pasta de mídia". Also: remove silences and filler words, auto-captions, jump cuts.'
---

# Vídeo: editar material gravado

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Pastas, JSON, projeto Remotion e transcrição única: `<skills>/video/references/contratos.md`. Aqui o material bruto vira três entregas: `plano/edl.json`, `audio/voz_editada.wav` e `audio/palavras.json` (e o componente `PlanoMaterial` em `remotion/src/editar/`). Efeitos, legenda, trilha, mix e render final são de `video-motion`, `video-audio` e `video-revisao`.

## Regras duras

1. **Nunca** apague, mova sem OK, renomeie sem OK nem sobrescreva material bruto. Organizar = dry-run, mostrar, OK do usuário, aplicar (reversível).
2. Edição só no Remotion. ffmpeg só para analisar, gerar proxy, extrair frames e medir. Corte **não destrutivo**: nunca reencodar a fonte para cortar.
3. **Só corte o que o usuário aprovou.** A proposta de cortes é aprovada junto com o roteiro; sem OK, nada de `edl.json`.
4. Nunca cortar dentro de palavra; folga de 30–200 ms; fade de áudio de 30 ms em toda emenda; preferir ponto de corte em silêncio ≥ 400 ms.
5. No vídeo final os clipes entram **mudos**. O som é só `audio/mix.wav` (a `video-audio` mixa). `voz_editada.wav` é entrada do mix, não faixa do vídeo.
6. Nada do conteúdo do usuário (nomes, marcas, falas) entra nas skills. Dúvida de API do Remotion: as skills oficiais ficam em `remotion/.agents/skills` e vencem.

## Pré-requisitos (1ª vez)

`node -v` ≥ 22 (mac `brew install node`; Windows `winget install OpenJS.NodeJS.LTS`), `ffmpeg` (mac `brew install ffmpeg`; Windows `winget install Gyan.FFmpeg`), `python3` 3.9+ (Windows: `python` ou `py` no lugar de `python3` nos comandos). A transcrição é instalada pela `video-audio` no 1º uso (baixa ~1,6 GB). Opcional: PySceneDetect (`python3 -m pip install "scenedetect[opencv-headless]"`).

## Fase A: antes do roteiro (só análise, sem projeto Remotion)

### A1. Organizar a pasta
Pergunte onde está o material. Arquivos soltos: **copie** para a pasta do projeto. Rode o dry-run, mostre o de/para e as duplicatas, pergunte se aplica, aplique. `references/organizar-pasta.md`.
```bash
python3 <skills>/video-editar/scripts/organizar_midia.py <projeto>     # depois --aplicar (ou --desfazer)
```

### A2. Assistir
Folha de contato de cada vídeo; **olhe as imagens** e preencha "o que tem" no `inventario.md`. Vídeo longo com vários takes: `cenas.py` (opcional).
```bash
python3 <skills>/video-editar/scripts/folha_contato.py <projeto>/brutos/video
```

### A3. Transcrever (só clipes com fala)
Transcrição única do pacote, com cache em `_organizacao/transcricoes/<nome>.json` (`Caption[]`). Nomes de pessoas, marcas e termos do tema vão em `_organizacao/glossario.txt` (um por linha).
```bash
python3 <skills>/video-editar/scripts/transcrever.py <projeto>         # todos os vídeos com áudio, pulando o que está em cache
```
Música ou sala sem voz gera texto inventado: confira a `confidence` e ouça antes de propor corte.

### A4. Propor cortes
```bash
python3 <skills>/video-editar/scripts/silencios.py <projeto>/brutos/video/<arquivo>
python3 <skills>/video-editar/scripts/propor_cortes.py <projeto>/_organizacao/transcricoes/<arquivo>.json --silencios <projeto>/_organizacao/silencios/<arquivo>.json
```
Gera `plano/cortes-proposta-<arquivo>.md/.json` (candidatos `c01…`). Leia a seção "Falas" inteira e some o que a regra não pega (tropeço, trecho fraco). Material sem fala (música, ambiente): pule A3 e A4; o corte vem do roteiro. `references/corte-transcricao.md`.
Usuário mandou vídeo de referência? `referencia.py <vídeo>... --projeto <projeto>` mede ritmo de cortes, plano médio e LUFS, gera a folha para a legenda e grava `plano/referencia.md`. Anote ali a legenda (palavras por página, posição em % do quadro): esses números vencem os padrões das skills.

### A5. Entregar à aprovação
Passe o inventário e a proposta à `video-roteiro`. A lista de cortes entra **na mesma mensagem de aprovação do roteiro**, em português simples e curta: o que sai, onde, quanto o vídeo encolhe; recomendados os de risco baixo, decisão do usuário nos de risco alto (refação). Espere o OK.
Chamada direta (ex.: "tira os silêncios deste vídeo"): sem roteiro; mostre a lista, espere o OK e vá à fase B.

## Fase B: depois da aprovação

### B1. Projeto Remotion e proxy
```bash
python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo editar
python3 <skills>/video-editar/scripts/proxies.py <projeto>              # H.264 CFR para HEVC/VFR/HDR/4K
```
O projeto recebe `src/editar/` (`PlanoMaterial`, `Composicoes`, `edl.ts`, `Reenquadro`). Confira que `src/Root.tsx` renderiza `<ComposicoesEditar />` (import de `./editar/Composicoes`); se não, acrescente. `references/montagem.md`.

### B2. Gravar a timeline
```bash
python3 <skills>/video-editar/scripts/montar_edl.py <projeto> --fonte brutos/video/<arq> --proposta plano/cortes-proposta-<arq>.json --aprovar c01,c03
python3 <skills>/video-editar/scripts/montar_edl.py <projeto> --validar
```
Mais de uma fonte: repita com `--acrescentar`, na ordem do roteiro. Os planos `rota: "material"` do shotlist usam `midia: "plano/edl.json"` (timeline inteira) ou `arquivo#ini-fim` (clipe mudo sem fala, em segundos). Formato e regras: `references/corte-transcricao.md`. Fonte horizontal para entrega vertical: `references/reenquadrar.md`.

### B3. Voz da edição
Renderize só o áudio dos trechos (composição `VozEditada`, som original, fade de 30 ms nas emendas) e confira a duração. Comandos dentro de `<projeto>/remotion` (no PowerShell não existe `&&`):
```bash
npx remotion render VozEditada ../audio/voz_editada.wav --codec=wav
ffprobe -v error -show_entries format=duration -of csv=p=0 ../audio/voz_editada.wav   # = duracao_ms do EDL, até 1 frame
```
O mix usa esse arquivo como voz sozinho (sem `audio/narracao.wav`); `--limpar-voz` se foi gravada no celular.

### B4. Palavras para a legenda
```bash
python3 <skills>/video-editar/scripts/palavras_json.py <projeto>        # grava audio/palavras.json
```
Sai das transcrições das fontes (A3) e do EDL: tempo da timeline = palavra − início do trecho + posição do trecho; palavra cortada pela borda sai. Não se transcreve nada depois do corte. Releia as palavras de baixa confiança que o script lista (nome, marca, número) e corrija **uma vez**, em `_organizacao/transcricoes/<fonte>.json` (mantenha o espaço antes da palavra); rode de novo. A legenda sai daqui: um relógio só, o da timeline.

### B5. Olhar as emendas
O `--validar` imprime o frame de cada emenda. Veja um still de cada uma, com `--scale=0.5`, em `_organizacao/folhas/` (dentro de `<projeto>/remotion`):
```bash
npx remotion still PreviaEdicao ../_organizacao/folhas/emenda_t02.jpg --frame=54 --scale=0.5
```
Troca de roupa, objeto ou enquadramento na emenda, ou sobra de palavra cortada: corrija o EDL e refaça B2–B4. Os stills de QA e o render final são da `video-revisao`.

### B6. Passar adiante
Atualize `etapa` e as decisões em `projeto.md`. Próximas: `video-audio` (trilha, batidas, mix com `audio/voz_editada.wav` como voz), `video-motion` (a composição `Video` usa `<PlanoMaterial>` e `audio/palavras.json`), `video-revisao`. EDL mudou depois do B3: refaça B3 e B4.

## Multiagentes
Organizar a pasta: a análise pode dividir um agente por lote (`references/organizar-pasta.md`); mover, renomear e gravar `edl.json`, um agente só. Divisão por papel e perguntas com opções: `<skills>/estudio/references/metodo.md`.

## Armadilhas

- Nome próprio, marca e número saem errados na transcrição: use o glossário e releia o JSON.
- Corte cai no meio da fala (`emenda: inseguro`): empurre para uma pausa ou mantenha; não confie só no ASR.
- Transcrever um arquivo já cortado: os tempos do EDL são da fonte; a legenda sai das transcrições das fontes (B4), nunca de `voz_editada.wav`.
- Fonte HEVC/VFR direto no Remotion: render lento ou áudio defasado; use proxy.
- `--aplicar` não recalcula o plano: arquivo novo na pasta exige novo dry-run.
