---
name: video-ia
description: 'Etapa do pacote `video`. Gera por IA (Google AI Studio / Gemini API) a folha de personagem, keyframes e clipes de vídeo dos planos com rota "ia", com consistência de personagem e custo estimado antes. Use quando o shotlist tiver planos "ia", para cenas realistas ou impossíveis em código, ou quando pedirem "vídeo por IA", "Veo", "Nano Banana", "gerar clipe", "AI video", "character sheet", "keyframe".'
disable-model-invocation: true
---

# video-ia — personagem e clipes por IA

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Contratos (shotlist rota `ia` e `midia`, `elenco.json`, `custo.json`, `licencas.md`, pasta `gerado/ia/`): `<skills>/video/references/contratos.md`. API, modelos, limites e preços: `references/api-gemini.md` (**Veo foi desligado**; vídeo hoje é o Gemini Omni Flash). Outros provedores (Kling, Seedance, Wan): `references/alternativas.md`.

## Regras críticas

1. **Custo antes.** Rode `custo.py` (grava `plano/custo.json`), mostre o total ao usuário com o roteiro e só gere depois do OK. `orcamento_usd: 0` no brief = não use esta skill (os scripts recusam).
2. **Chave só em `GEMINI_API_KEY`** (variável de ambiente). Sem chave, tudo com `--simular`; diga no final o que a chave melhoraria.
3. **Folha de personagem primeiro**, anexada a todo clipe do personagem (sem âncora o rosto muda entre planos).
4. **Gasto real acima de 1,5× o estimado: pare e pergunte.** `personagem.py`, `keyframe.py` e `clipe.py` somam o gasto real (itens `real: true` do `custo.json`) e param sozinhos, código 4.
5. **Placeholder `--simular` nunca vai para a revisão nem para o render** (o `.json` ao lado traz `"simulado": true`).
6. Prompt em **inglês**; o áudio do clipe é descartado (`muted`): a voz vem do video-audio.

## IA ou código (video-3d)?

- **ia**: mundo realista, pele, tecido, água, multidão, movimento orgânico, câmera cinematográfica.
- **código** (video-3d / video-motion): fala com boca sincronizada à narração (o modelo não faz lip-sync confiável), mesma pose repetida, texto/logo/UI, câmera exata, idêntico em vários vídeos, orçamento zero.
- Plano de mais de 15 s: código, ou divida em dois planos `ia`. Misture: IA nos planos de emoção, código nos de fala e texto.

## Fluxo

```bash
S=<skills>/video-ia/scripts            # rode de dentro da pasta do projeto, ou use --projeto <pasta>
python3 $S/custo.py                    # estimativa em plano/custo.json (já conta 1 keyframe por plano com personagem)
python3 $S/personagem.py --candidatas 2   # elenco/referencias/<id>.png (+ _c01, _c02); preenche só `referencia` no elenco.json
python3 $S/personagem.py --adotar ana:c02 # a antiga fica como _anteriorNN
python3 $S/keyframe.py                 # OBRIGATÓRIO em plano com personagem: gerado/ia/<plano>_frame_ini.png (--nova: altNN; --adotar p01:alt01)
python3 $S/clipe.py --variacoes 2      # gerado/ia/<plano>_vNN.mp4 (+ .json com prompt, custo, hash, cortes); plano sem midia recebe a v01
python3 $S/clipe.py --rejeitar p01=v01 # a variação sai da conta e a midia passa para a próxima aprovada
python3 $S/clipe.py --escolher p01=v02 # grava planos[].midia = "gerado/ia/p01_v02.mp4" no shotlist (.bak)
```

- Todo script tem `--help` e `--simular` (monta a requisição, mostra custo, grava placeholder). Idempotentes: mesma entrada não regera; mudou prompt, folha ou duração, gera a `vNN` seguinte, nunca sobrescreve.
- **Plano com personagem: `keyframe.py` antes do clipe, sempre** (o `clipe.py` recusa sem ele). Olhe o still antes do vídeo: imagem custa US$ 0,03–0,05; duas variações de 5 s em 720p, ~US$ 0,70.
- **Retomável:** o id do clipe vai para `gerado/ia/<plano>_vNN.pendente.json` antes de esperar. Timeout ou queda (`--espera S`, padrão 900): rode o mesmo comando, ele só consulta o id (não paga de novo). Nunca apague o `.pendente.json` à mão.
- Folha com mãos, rosto ou roupa diferentes entre vistas: `--candidatas` de novo, com a `descricao_visual` mais concreta no `roteiro.json`.
- `--resolucao 360p` nos testes (US$ 0,02/s), `720p` no final; 1080p custa 1,5×.
- Prompt manual: `prompt_ia` do plano (inglês), mais `prompt_ia_frame_ini` / `prompt_ia_frame_fim` para os keyframes; vale mais que o montado.
- Cada arquivo gerado ganha uma linha em `<projeto>/licencas.md` (placeholder `--simular` não entra).
- O keyframe vira o primeiro frame do clipe e é a única imagem enviada (a folha só vai em plano sem keyframe). Loop perfeito: o mesmo arquivo como `_frame_ini.png` e `_frame_fim.png`, até 10 s.
- Duração do clipe = a do plano arredondada para cima (3 a 15 s; 10 s com dois frames); a sobra é cortada na montagem.

## Prompts de vídeo que funcionam

Estrutura (o `clipe.py` monta assim): **câmera e movimento → estilo → sujeito e ação única → cenário → luz → "single continuous shot" → "no dialogue, no music"**. Com keyframe o prompt só traz câmera, ação, expressão e luz ("keep the person and the place exactly as in the image").
- Nada de *hyperrealistic, 8k, masterpiece*: lente em mm, luz motivada (fonte e direção).
- Uma ação por clipe, verbos físicos ("slow dolly-in while she lifts the cup"). Sem pedir corte o modelo inventa vários: *single continuous shot, no scene cuts*. Negativas vão no texto. Linha do tempo: `[0-5s] ... [5-10s] ...`.
- Evite: mãos em close, multidão com rostos nítidos, texto legível, logotipo.

## Consistência

- `descricao_visual` é âncora fixa: rosto, olhos, cabelo, corpo e **cada peça de roupa com a cor**; muda só expressão, pose, câmera, luz e cenário; nunca parafraseie. O `estilo_visual` do brief entra em todos.
- **Luz fixa por cenário:** planos com o mesmo `cenario` repetem a mesma `luz` palavra por palavra (o script herda a do 1º plano que a definir; fonte + direção): `"luz": "soft window key light from frame-left, warm"`.
- No máximo 2 personagens por clipe com referência (limite do modelo: 6 imagens, 3 por personagem).
- Planos seguidos do mesmo cenário: o último frame do clipe escolhido vira o `_frame_ini.png` do próximo (`ffmpeg -sseof -0.1 -i clipe.mp4 -frames:v 1 -update 1 <plano>_frame_ini.png`).

## Descarte e revisão

Espere **2 a 3 gerações por plano** (padrão: 2; o custo já conta). O `clipe.py` mede troca de cena com o ffmpeg e grava `cortes: [s]` no `.json` (`--escolher` sem valor prefere clipe sem corte). Antes de escolher, gere a folha de contato e descreva cada quadro como um estranho, nomeando cada objeto: o que precisa de explicação, rejeite.

```bash
ffmpeg -y -i gerado/ia/p01_v01.mp4 -vf "fps=2,scale=180:-1,tile=5x2" -frames:v 1 -update 1 gerado/ia/p01_v01_contato.png
```

Rejeite: mãos ou rostos deformados, rosto diferente da folha, roupa mudando, objeto que some, texto ilegível, cortes no `.json`, câmera que não fez o movimento. Se as 2 primeiras falharam por motivos diferentes, reescreva o `prompt_ia` antes da 3ª; mesma falha duas vezes = simplificar a ação ou trocar o plano para a rota código. Reprovada: `clipe.py --rejeitar`; preferida: `--escolher`.

## Encaixe na montagem

A video-motion põe `plano.midia` da rota `ia` como clipe mudo (`#ini-fim` em segundos corta o começo): HyperFrames pelo `montar_hf.py`; Remotion com `staticFile(plano.midia)`. Nada é copiado. Clipe mais curto que o plano: encurte o plano (no Remotion também `playbackRate` 0.85–1). 720p sobe para 1080 em cover; câmera lenta ou zoom: gere 1080p. Entre clipes IA: corte seco ou whip (fade revela diferença de luz).

## Licenças e termos

- O Google guarda a interação 55 dias; todo vídeo e imagem leva marca d'água invisível SynthID. Conteúdo e uso são responsabilidade do usuário (`ai.google.dev/gemini-api/terms` e política de uso proibido).
- Não gere pessoa real reconhecível, menor de idade, marca ou logotipo de terceiros. Anúncios e redes pedem rótulo de "conteúdo gerado por IA": avise na entrega. Direito autoral de obra de IA varia por país: não prometa exclusividade.
- Na mensagem final liste os modelos usados (`licencas.md`), o `total_real` do `custo.json` e a data.

## Armadilhas

- Nada de `veo-*`, `predictLongRunning` nem `generateContent` para vídeo.
- Só 9:16 e 16:9 (1:1 não existe; sai do `largura`/`altura`). Tier 1: 8 pedidos/min e 40/dia (o script espera em 429).
- Resposta sem vídeo = bloqueio de segurança (pessoa real, menor, violência): reescreva a descrição.
- Na 1ª geração real de um projeto, 1 plano em 360p antes do lote; confira `gerado/ia/` e o `custo.json`.
