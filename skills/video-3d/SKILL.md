---
name: video-3d
description: 'Etapa do pacote `video`. Produz planos de animação 3D com personagens em código (Remotion + three.js/react-three-fiber): fala sincronizada à narração (visemas), enquadramento de cinema, cenário com luz de 3 pontos, gestos e piscar. Use para planos com rota "codigo" do shotlist, "personagem 3D falando", "animação 3D", "avatar VRM/GLB", "lip sync", "3D character animation, talking character, Remotion three".'
disable-model-invocation: true
---

# video-3d — personagens 3D em código

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Rota padrão 3D do pacote: GLB/VRM + Remotion. Pastas e JSON (shotlist, elenco, visemas, licencas.md, projeto Remotion, `staticFile`): `<skills>/video/references/contratos.md`. Entrega o componente `Plano3D`; a composição final `Video` é da video-motion.

## Regras críticas (nunca violar)

1. **Nada de `useFrame`**, `useEffect` com relógio, CSS animation ou `Math.random()`. Pose, câmera e cenário são função pura do frame (`random(seed)` do Remotion; ruído e respiração = senos com fase sorteada por semente).
2. `ThreeCanvas` com `width` e `height` explícitos (o `Plano3D` já faz).
3. Carregar GLB/VRM só via `staticFile` e **Suspense** (`lerPersonagem`). Chave do cache estável (`plano.id`); `useId` recarrega para sempre.
4. `Plano3D` vai dentro de `<Sequence from={inicio_frame} durationInFrames={duracao_frames + T} premountFor={30}>` (T da transição: a animação continua além de `duracao_frames`). Nenhum componente desta skill toca áudio.
5. Mac 16 GB: `--concurrency=2`, prévia `--scale=0.5`, comandos pesados na fila do ambiente. Render longo: em partes.
6. Só personagem com licença registrada em `licencas.md` (raiz do projeto). Sem licença clara, não entra.
7. Cores só por tokens da marca (`Marca`, de `marcaDeTema` sobre o `tema.ts`). Nada de hex solto.

## Fluxo

1. **Projeto**: `python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo 3d` instala os pacotes, copia `assets/video3d` para `remotion/src/video3d` (sem sobrescrever) e liga `remotion/public/<pasta>` às pastas do projeto. Depois de atualizar o pacote: `node <skills>/video-3d/scripts/projeto3d.mjs atualizar --projeto <projeto>`.
2. **Elenco** (um por personagem do `roteiro.json`): leia `references/elenco.md`. A aparência vem do modelo, não do `descricao_visual`: avise o usuário.
   - **Banco** (Sketchfab, Poly Haven): só pelo `acervo` (`acervo.py baixar 3d … --elenco`, grava a licença); depois `elenco.mjs registrar <arquivo> --id <id> --projeto <projeto>`.
   - **Catálogo de teste** (3 modelos): `elenco.mjs catalogo` lista; `baixar <fonte> --id <id>` baixa, grava `elenco.json` e a linha em `licencas.md`.
   - **Arquivo próprio** (Mixamo, Quaternius…): copie para `elenco/modelos/` e `registrar <arquivo> --id <id> --licenca "tipo — url"`.
   - `elenco.mjs inspecionar <arquivo>` mostra clipes, morphs, ossos, expressões e licença VRM. Ajuste o mapa com `--mapa acenar=Wave,parado=Idle` e a boca com `--boca-alvo <morph|osso>`.
   - Em `projeto.md`: `etapa: elenco`.
3. **Ver antes de render**: `npx remotion still src/index.ts <composição> out.png --frame=N` em 3 frames por plano (início, meio com fala, fim), com a checagem de `references/cena.md` (Checagem do still). Corrija e repita.
4. **Prévia**: `render ... --scale=0.5 --concurrency=2`; `ffprobe` (duração, 30 fps). Movimento: `ffmpeg -i previa.mp4 -vf "fps=4,scale=180:-1,tile=6x2" -frames:v 1 -update 1 tira.png` e procure pose congelada, braço atravessando o corpo, salto entre planos.
5. Entregue à `video-motion` (monta `Video`, títulos, legendas) e à `video-revisao`. Em `projeto.md`: `etapa: cenas`.

Teste só 3D: composição `Video3D` (`video3d/Video3D.tsx`) no `Root.tsx`; props em `references/cena.md`.

## O que a cena faz (`assets/video3d/`)

`Plano3D.tsx` (shotlist → canvas + cenário + câmera + personagens), `Camera.tsx`, `Cenario.tsx` + `props.tsx` + `segmentos.tsx`, `Personagem.tsx` + `rig.ts`, `poseVrm.ts` (VRM sem clipes), `visemas.ts`, `carregar.ts` (pés em y=0, altura 1,8), `util3d.ts`, `tipos.ts`, `Video3D.tsx` (TESTE). Fórmulas e ajustes: `references/cena.md`.

## Decisões que a skill já toma

- **Enquadramento** `close`/`medio`/`aberto` calculado dos ossos, olhos em 1/3 do topo; 2 personagens: sobre-o-ombro (`close`) ou plano conjunto. **Cenário** (`cenario`, texto livre) e `posicao`: `references/cena.md` (Câmera, Cenário). Negócio novo = uma linha em `SEGMENTOS` (`segmentos.tsx`).
- **`expressao`** (`feliz triste bravo surpreso neutro`, peso 0,3–0,6). **Vida**: respiração, piscar, desvio de olhar, câmera na mão leve (`handheld`, padrão 0,6; 0 = tripé; `camera.handheld` do plano vence).
- Ações garantidas (VRM, sem clipe): as de `<skills>/video-roteiro/references/rotas.md`. `parado falar andar correr dancar` repetem; as demais tocam uma vez e voltam com crossfade de 0,25 s. GLB: clipes do mapa `animacoes`; sem clipe cai em `parado`.
- `boca`: `morph` (Oculus, ARKit `jawOpen`, vogais ou `boca_alvo`), `mandibula` (osso; sem osso, pulso na cabeça), `nenhuma`. `boca_alvo` do `elenco.json` vale antes da busca automática.
- Física de cabelo/roupa do VRM desligada (não determinística por frame).

## Quando ler as references

- `references/elenco.md`: antes de escolher ou baixar personagem.
- `references/cena.md`: ao ajustar enquadramento, cenário, pose, desempenho, ou quando algo sair torto.
- `references/blender.md`: só para visual de cinema ("Pixar") ou plano herói que o three.js não entrega.

## Armadilhas

- Tela preta no primeiro frame: o modelo carregou fora do Suspense; use `lerPersonagem`.
- Pose "grudada" entre frames: o `AnimationMixer` só reescreve o osso se o valor mudou; `aplicar` restaura o valor limpo antes do offset. Não mexa em osso fora de `aplicar`/`aplicarPoseVrm`.
- Expressão que fecha os olhos: o VRM pode marcá-la como binária (ignora peso); `inspecionar` não mostra, confira no still.
- Modelo cabeçudo ou com acessório grande alarga o quadro (largura vem dos vértices): ajuste `ALTURA`/escala só no modelo.
- `sil` seguido de pausa longa fecha a boca; `PP` fecha de verdade. Não suavize a rampa de 0,1 s.
- Render travando: baixe `--concurrency`, use `--scale`, divida em partes.
- Versões conferidas em 2026-11-30: remotion 4.0.547, three 0.187, @react-three/fiber 9.8, @pixiv/three-vrm 3.6.
