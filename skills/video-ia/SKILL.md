---
name: video-ia
description: 'Etapa do pacote `video`. Gera por IA (Google AI Studio / Gemini API) a folha de personagem, keyframes e clipes de vídeo dos planos com rota "ia", com consistência de personagem e custo estimado antes. Use quando o shotlist tiver planos "ia", para cenas realistas ou impossíveis em código, ou quando pedirem "vídeo por IA", "Veo", "Nano Banana", "gerar clipe", "AI video", "character sheet", "keyframe".'
---

# video-ia — personagem e clipes por IA

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Contratos (shotlist rota `ia` e `midia`, `elenco.json`, `custo.json`, `licencas.md`, pasta `gerado/ia/`): `<skills>/video/references/contratos.md`. Detalhes da API, modelos, limites e preços: `references/api-gemini.md` (conferido em 30/11/2026; **Veo foi desligado**, o modelo de vídeo hoje é o Gemini Omni Flash). Outros provedores (Kling, Seedance, Wan): `references/alternativas.md`.

## Regras críticas

1. **Custo antes.** Rode `custo.py` (grava a estimativa em `plano/custo.json`), mostre o total ao usuário junto com o roteiro e só gere depois do OK. `orcamento_usd: 0` no brief = não use esta skill (os scripts recusam).
2. **Chave só em `GEMINI_API_KEY`** (variável de ambiente). Sem chave, rode tudo com `--simular` e diga no final o que a chave melhoraria.
3. **Folha de personagem primeiro** e anexada a todo clipe do personagem. Sem âncora visual o rosto muda de plano para plano.
4. **Gasto real acima de 1,5× o estimado: pare e pergunte.** `personagem.py`, `keyframe.py` e `clipe.py` somam o gasto real (itens `real: true` do `custo.json`) e param sozinhos, código 4.
5. **Placeholder `--simular` nunca vai para a revisão nem para o render** (o `.json` ao lado traz `"simulado": true`).
6. Prompt em **inglês**; o áudio do clipe é descartado (`muted`): a voz vem do video-audio.

## IA ou código (video-3d)?

| situação | rota |
|---|---|
| mundo realista, pele, tecido, água, multidão, movimento orgânico, câmera cinematográfica | **ia** |
| personagem falando com a boca sincronizada com a narração, mesma pose repetida, texto/logo/UI na tela, plano exato de câmera | **código** (video-3d / video-motion) |
| precisa ser idêntico em vários vídeos, ou orçamento zero | **código** |
| plano longo (mais de 15 s) | código, ou divida em dois planos `ia` |

Misture: IA nos planos de "emoção" e código nos de fala e texto. O modelo não faz lip-sync confiável com a sua narração e escreve texto torto em plano em movimento.

## Fluxo

```bash
S=<skills>/video-ia/scripts            # rode de dentro da pasta do projeto, ou use --projeto <pasta>
python3 $S/custo.py                    # tabela + estimativa em plano/custo.json (mostre ao usuário; já conta 1 keyframe por plano com personagem)
python3 $S/personagem.py --candidatas 2   # elenco/referencias/<id>.png (+ <id>_c01, _c02); preenche só `referencia` no elenco.json
python3 $S/personagem.py --adotar ana:c02 # se a 2ª candidata for melhor (a antiga fica como _anteriorNN)
python3 $S/keyframe.py                 # OBRIGATÓRIO em plano com personagem: gerado/ia/<plano>_frame_ini.png (--nova: altNN; --adotar p01:alt01)
python3 $S/clipe.py --variacoes 2      # gerado/ia/<plano>_vNN.mp4 (+ .json com prompt, custo, hash, cortes); plano sem midia recebe a v01
python3 $S/clipe.py --rejeitar p01=v01 # revisão reprovou: a variação sai da conta e a midia passa para a próxima aprovada
python3 $S/clipe.py --escolher p01=v02 # escolha explícita: grava planos[].midia = "gerado/ia/p01_v02.mp4" no shotlist (.bak)
```

- Todo script tem `--help` e `--simular` (monta a requisição, mostra custo, grava placeholder). Idempotentes: o mesmo plano com a mesma entrada não regera; mudou o prompt, a folha ou a duração, gera nova versão (`vNN` seguinte), nunca sobrescreve.
- **Plano com personagem: `keyframe.py` antes do clipe, sempre** (o `clipe.py` recusa sem ele). Olhe o still (rosto, roupa, cenário, luz) e só então gere o vídeo: imagem custa US$ 0,03–0,05; duas variações de 5 s em 720p custam ~US$ 0,70. Still ruim: `--nova`, olhe, `--adotar`.
- **Retomável:** o clipe roda em segundo plano no servidor e o id vai para `gerado/ia/<plano>_vNN.pendente.json` antes de esperar. Timeout ou queda (`--espera S`, padrão 900): rode o mesmo comando de novo, ele só consulta o id (não cria outra geração, não paga de novo). Nunca apague o `.pendente.json` à mão.
- Olhe a folha de cada personagem antes de seguir (abra a imagem): mãos, rosto e roupa iguais nas vistas? Se não, `--candidatas` de novo, com a `descricao_visual` mais concreta no `roteiro.json`.
- Use `--resolucao 360p` nos testes (US$ 0,02/s) e `720p` no final; 1080p custa 1,5×.
- Prompt manual de um plano: `prompt_ia` do plano no shotlist (inglês), mais `prompt_ia_frame_ini` / `prompt_ia_frame_fim` para os keyframes; vale mais que o montado pelo script.
- Cada arquivo gerado ganha uma linha em `<projeto>/licencas.md` (modelo e termos); placeholder de `--simular` não entra.
- O keyframe vira o primeiro frame do clipe e é a única imagem enviada (carrega a identidade; a folha só vai em plano sem keyframe). Loop perfeito (vitrine, fundo): o mesmo arquivo como `_frame_ini.png` e `_frame_fim.png`, até 10 s.
- Duração do clipe = duração do plano arredondada para cima (mínimo 3 s, máximo 15 s; 10 s com dois frames). Sobra é cortada no Remotion.

## Prompts de vídeo que funcionam

Estrutura (o `clipe.py` monta assim): **plano e movimento de câmera → estilo → sujeito e ação única → cenário → luz → "single continuous shot" → "no dialogue, no music"**. Com keyframe o prompt só traz câmera, ação, expressão e luz ("keep the person and the place exactly as in the image"): não redescreva a imagem.
- Nada de *hyperrealistic, 8k, masterpiece*: lente em mm, luz motivada (fonte e direção), textura de pele natural.

- Uma ação por clipe, verbos físicos concretos. "Make it move" rende pouco; "slow dolly-in while she lifts the cup" rende.
- Sem pedir corte, o modelo inventa vários cortes: escreva *single continuous shot, no scene cuts*.
- Negativas vão no texto (`No dialogue. No text on screen.`); não há parâmetro de negativo nem de seed.
- Linha do tempo em um clipe: `[0-5s] ... [5-10s] ...`.
- Evite: mãos em close, dedos contando, multidão com rostos nítidos, texto legível, logotipo, mais de 2 personagens com referência.

Exemplos (escreva o do seu plano no mesmo molde):

```
Close-up, slow dolly-in. Soft 3D cartoon style, warm pastel colors. Ana (curly auburn hair, round yellow glasses,
mustard cardigan) waves at the camera and smiles. Bright small shop window behind her, soft window key light from
frame-left, warm. Single continuous shot, no scene cuts. No dialogue. No music.

Handheld medium shot of a street vendor pouring tea into a glass in slow motion, steam rising, warm late-afternoon
backlight, shallow depth of field. Single continuous shot. Sound design: only light street ambience. No dialogue.

Static wide shot of an empty store shelf; products slide into place one by one from the left, each with a soft pop.
Clean white studio light, vertical 9:16. No text, no logos.
```

## Consistência

- `descricao_visual` é âncora fixa: rosto, olhos, cabelo, corpo e **cada peça de roupa com a cor**; muda só expressão, pose, câmera, luz e cenário; nunca parafraseie ("âmbar" não vira "amarelo"). O `estilo_visual` do brief entra em todos.
- **Luz fixa por cenário:** planos com o mesmo `cenario` repetem a mesma `luz` palavra por palavra (o script herda a do 1º plano que a definir; padrão: fonte + direção). Escreva-a no 1º plano: `"luz": "soft window key light from frame-left, warm"`.
- No máximo 2 personagens por clipe com referência (limite do modelo: 6 imagens, 3 por personagem).
- Sequência de planos do mesmo cenário: use o último frame do clipe escolhido como `_frame_ini.png` do plano seguinte (`ffmpeg -sseof -0.1 -i clipe.mp4 -frames:v 1 -update 1 <plano>_frame_ini.png`).
- Não há seed: o mesmo prompt gera clipes diferentes. A consistência vem das imagens, não de parâmetro.

## Descarte e revisão

Espere **2 a 3 gerações por plano** (padrão do script: 2; o custo já conta isso). O `clipe.py` mede troca de cena com o ffmpeg e grava `cortes: [s]` no `.json` (avisa na hora; `--escolher` sem valor prefere clipe sem corte). Antes de escolher, gere a folha de contato e olhe, descrevendo cada quadro como um estranho, nomeando cada objeto: o que precisa de explicação, rejeite.

```bash
ffmpeg -y -i gerado/ia/p01_v01.mp4 -vf "fps=2,scale=180:-1,tile=5x2" -frames:v 1 -update 1 gerado/ia/p01_v01_contato.png
```

Rejeite: mãos ou rostos deformados, rosto diferente da folha, roupa mudando, objeto que some, texto ilegível, cortes acusados no `.json`, câmera que não fez o movimento. Se as 2 primeiras falharam por motivo diferente, reescreva o `prompt_ia` antes da 3ª; mesma falha duas vezes = simplificar a ação ou trocar o plano para a rota código. Reprovada: `clipe.py --rejeitar`; preferida entre as boas: `--escolher`.

## Encaixe no Remotion

A composição `Video` (video-motion) toca `plano.midia` da rota `ia`, muda, com `staticFile(plano.midia)`; não copie nada para `public/`. Clipe mais curto que o plano: `playbackRate` entre 0.85 e 1, ou encurte o plano. O 720p sobe para 1080 com `objectFit: "cover"`; para planos em câmera lenta ou zoom, gere 1080p. Cortes entre clipes IA: corte seco ou whip; fusão (fade) revela diferença de iluminação.

## Licenças e termos

- O Google guarda a interação 55 dias (`store:true`). Todo vídeo e imagem sai com marca d'água invisível SynthID. A responsabilidade pelo conteúdo e pelo uso é do usuário; leia os termos vigentes em `ai.google.dev/gemini-api/terms` e a política de uso proibido.
- Não gere pessoa real reconhecível, menor de idade, marca ou logotipo de terceiros. Plataformas de anúncio e redes pedem rótulo de "conteúdo gerado por IA": avise o usuário na entrega.
- A proteção de direitos autorais de obra gerada por IA varia por país: não prometa exclusividade.
- Liste na mensagem final os modelos usados (estão no `licencas.md`), o `total_real` do `custo.json` e a data.

## Armadilhas

- **Veo não existe mais** na Gemini API. Não escreva `veo-*`, `predictLongRunning` nem `generateContent` para vídeo.
- Aspect 1:1 não existe; só 9:16 e 16:9 (sai do `largura`/`altura` do shotlist).
- 8 pedidos/min e 40/dia no Tier 1: plano grande leva mais de um dia. O script espera e tenta de novo em 429.
- Resposta sem vídeo = bloqueio de segurança (pessoa real, menor, violência): reescreva a descrição, não insista no mesmo prompt.
- Na primeira geração real de um projeto, gere 1 plano em 360p antes do lote e confira `gerado/ia/` e o `custo.json`.
