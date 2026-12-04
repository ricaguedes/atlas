---
name: video-gameplay
description: 'Etapa do pacote `video`. Vídeo de gameplay a partir da gravação da partida (Fortnite e outros jogos): acha os melhores momentos (picos de áudio, eliminação e vitória por OCR, falas), corta, põe a câmera do rosto em cima e o jogo embaixo (9:16), punch nas eliminações, legenda, efeitos e mix; Shorts, Reels, TikTok e vídeo longo do YouTube. Use para "edita minha gameplay", "clipes da live", "shorts da partida". Also: gameplay highlights, stream clips, facecam layout.'
disable-model-invocation: true
---

# video-gameplay — gravação de jogo vira vídeo

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`; esta etapa entra no caminho `editar` no lugar do 1º corte por fala. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Gravação longa → momentos com nota → o usuário escolhe → `plano/edl.json` (o corte de sempre) + `layout` → o resto do pacote (legenda, mapa, câmera, som, HyperFrames, revisão) trabalha igual. Pastas e JSON: `<skills>/video/references/contratos.md`. Scripts em `scripts/` (todos com `--help`).

## Regras críticas

1. **Direitos antes de editar** (`references/direitos.md`): a gravação é do usuário? De outro criador, só com autorização por escrito. Música licenciada do jogo desligada na gravação; nada de "som de meme" tirado de filme, série ou rede; trilha e efeitos só do pacote, do `acervo` ou com licença registrada. Jogo com política de fã (Fortnite): o aviso exigido vai na descrição.
2. **Edição própria em todo vídeo:** reação, legenda, contexto, cortes e ênfases do criador. Gameplay crua, compilação sem comentário e o mesmo modelo repetido em série perdem monetização: varie gancho, ordem e ênfases entre vídeos.
3. **O melhor momento abre o vídeo:** o payoff (ou a promessa dele) nos 2 primeiros segundos; o vídeo acaba logo depois do último payoff.
4. **Rosto e jogo são a mesma gravação e cortam juntos; zoom e punch são só do jogo.** Escolha bordas em que a reação não fica pela metade; no layout dividido a câmera mexe só no painel do jogo.
5. **Nunca altere a gravação.** Tudo sai pelo EDL e pelo HyperFrames (o `layout` não existe no Remotion: gameplay não usa rota `codigo` nem `vfx`); ffmpeg só analisa, faz prévia e a voz editada.
6. **OCR é aproximado até ser calibrado.** Na 1ª gravação de um jogo, confira as regiões (`momentos.py --calibrar`) e guarde o perfil ajustado no estúdio (`~/.config/estudio/gameplay/<jogo>.json`, passado em `--perfil`), nunca na pasta da skill.
7. Sem validar olhando (folhas dos momentos, prévia do layout, stills do motor), não diga que está bom.

## Fluxo

### 1. Brief (o que o pedido e o estúdio não respondem)

Formato (Short vertical, vídeo longo horizontal ou os dois a partir da mesma gravação), jogo, se há câmera do rosto, duração alvo, referência de estilo (meça com `<skills>/video-editar/scripts/referencia.py`; copie ritmo e técnica, nunca a identidade de outro canal) e onde vai publicar. Escolha o estilo em `references/edicao.md` §Estilos e diga em 1 linha. **Vídeo longo do YouTube** (10–30 min: notícia, desafio, história com várias telas): siga também `references/youtube-longo.md` (estrutura, placar sob a câmera, capítulos, provas, tensão, piada, áudio) e use as peças de vídeo longo do motor.

### 2. Projeto e gravação

`python3 <skills>/video/scripts/criar_projeto.py <pasta> --modelo editar`; a gravação em `brutos/video/` (`organizar_midia.py`, como todo vídeo). Com fala do criador, transcreva antes (`video-editar` fase A): a transcrição vira sinal de momento e é a fonte da legenda.

### 3. Momentos

`python3 <skills>/video-gameplay/scripts/momentos.py <projeto> brutos/video/<gravação> --perfil <jogo|generico> [--ocr]`
- Sinais: pico de áudio (reação, tiro), troca de cena, eventos do jogo por OCR em regiões fixas do HUD (eliminação, contador, vitória) e falas do perfil. Detalhes, instalação do OCR e calibração: `references/deteccao.md`.
- Saída: `plano/gameplay/momentos.md` (lista numerada com nota) e uma folha de 4 quadros por momento (`plano/gameplay/folhas/m01.jpg`…). **Olhe cada folha** e leia a fala do trecho: faz sentido sem contexto? Tem gancho e payoff claros? Repetido de outro?
- Mostre a proposta numa mensagem: quais momentos, em que ordem, qual abre (gancho), duração final estimada e o estilo. O usuário aprova ou troca por número; a aprovação vale como roteiro (registre em `decisoes:` do `projeto.md`: `- AAAA-MM-DD momentos aprovados pelo usuário: m03, m01, m07`).

### 4. Corte

`python3 <skills>/video-gameplay/scripts/cortar.py <projeto> --usar m03,m01,m07 --formato vertical|horizontal [--gancho m03] --mapa`
- Grava `plano/edl.json` (um trecho por momento, na ordem dada; `--gancho` repete ~2,5 s do pico no início), `plano/gameplay/eventos.json` (eventos no tempo final) e, com `--mapa`, um punch de câmera em cada eliminação, contador, vitória e reação forte no áudio (`camera[]` do mapa, origem `gameplay`).
- Bordas: o corte nunca cai no meio de palavra (com transcrição). Para começar antes ou acabar depois, mude `inicio_s`/`fim_s` do momento em `momentos.json` e rode de novo (o `montar_edl.py` refaria a gravação inteira: não use aqui). `fps` padrão 30, o mesmo do shotlist.
- O mapa criado aqui só tem `camera[]`: o `mapa.py validar` reprova até a etapa de mapa completar (esperado). Corte refeito com o mapa já cheio: o script não mexe e avisa para refazer o mapa.

### 5. Layout (vertical)

`python3 <skills>/video-gameplay/scripts/layout.py <projeto> [--tipo dividido|desfocado] [--proporcao 0.4] [--cam x,y,w,h] [--foco 0.5]`
- `dividido` (com câmera do rosto): rosto em cima (proporção: `references/edicao.md` §Tipos 1), jogo embaixo recortado na mira, fio de destaque na emenda e legenda sobre ela. A câmera do rosto é achada sozinha; errou, passe `--cam`.
- `desfocado` (sem câmera): o jogo inteiro no centro sobre ele mesmo desfocado, legenda embaixo do jogo.
- **Mostre `plano/gameplay/layout.jpg`** e ajuste antes de seguir. Vídeo horizontal: sem layout (a gravação ocupa o quadro).

### 6. Daqui em diante, o caminho `editar` da skill `video`

1. Som dos trechos: `voz_editada.py <projeto>` (`video-editar`): voz e jogo saem juntos da gravação; sem ele o vídeo fica mudo.
2. Legenda: `palavras_json.py` (`video-editar`), revisada como sempre.
3. Shotlist (formato da `video-roteiro`, sem roteiro novo): um plano `material` com `midia: "plano/edl.json"` (mais o plano do CTA, se houver), no mesmo fps do edl. `video-audio`: trilha (opcional, abaixo do jogo), `cronometrar.py`.
4. `video-motion` **mapa**: os punches de jogo já estão em `camera[]`; acrescente só o que explica ou dá ênfase (texto de 1–3 palavras na reação, print com marca-texto, cartão de número, rótulo no HUD, CTA final). Tipos e números: `references/edicao.md`.
5. Câmera: `camera.py <projeto> --sem-rosto` no layout dividido ou desfocado (o punch é no jogo); vídeo horizontal com o rosto em tela cheia: `camera.py` normal com `--fechado` do estilo.
6. `montar_hf.py` (stills na entrada de cada momento e em cada punch; olhe), `eventos_sfx.py` + `mixar.py` (−14 LUFS), `video-revisao`.
7. Entrega: a descrição leva o aviso do jogo (se houver) e os créditos de licença (`licencas.md`).

## Scripts

| script | faz |
|---|---|
| `momentos.py` | sinais da gravação → momentos com nota, `momentos.md`, folhas; `--calibrar T` desenha as regiões do perfil num quadro |
| `cortar.py` | momentos aprovados → `plano/edl.json`, eventos no tempo final, punches no mapa (`--mapa`), gancho (`--gancho`) |
| `layout.py` | câmera do rosto achada (ou dada) → `layout` no `edl.json` + prévia `layout.jpg` |

Perfis de jogo em `assets/perfis/` (`generico`, `fortnite`); formato em `references/deteccao.md`.

## Referências

- `references/edicao.md`: estilos de ritmo, os tipos de edição com números (layout, legenda, punch, insertos, cartões, CTA), som.
- `references/deteccao.md`: sinais, OCR no Mac, perfil de jogo e calibração, limites.
- `references/youtube-longo.md`: vídeo longo do YouTube (tipos, estrutura, quadro-base com placar, camadas de texto, provas, tensão, piada, áudio) e a peça do motor para cada técnica.
- `references/direitos.md`: política de fã do jogo, música e efeitos, regras das plataformas, gravação de terceiros.
