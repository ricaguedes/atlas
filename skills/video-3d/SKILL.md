---
name: video-3d
description: 'Etapa do pacote `video`. Produz planos de animação 3D com personagens em código (Remotion + three.js/react-three-fiber): fala sincronizada à narração (visemas), enquadramento de cinema, cenário com luz de 3 pontos, gestos e piscar. Use para planos com rota "codigo" do shotlist, "personagem 3D falando", "animação 3D", "avatar VRM/GLB", "lip sync", "3D character animation, talking character, Remotion three".'
---

# video-3d — personagens 3D em código

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Rota padrão 3D do pacote: GLB/VRM + Remotion. Pastas e JSON (shotlist, elenco, visemas, licencas.md, projeto Remotion, `staticFile`): `<skills>/video/references/contratos.md`. Entrega o componente `Plano3D`; a composição final `Video` é da video-motion.

## Regras críticas (nunca violar)

1. **Nada de `useFrame`**, `useEffect` com relógio, CSS animation ou `Math.random()`. Toda pose, câmera e cenário são função pura do frame (`random(seed)` do Remotion). Ruído de câmera e respiração usam senos com fase sorteada por semente.
2. `ThreeCanvas` com `width` e `height` explícitos (o `Plano3D` já faz).
3. Carregar GLB/VRM só via `staticFile` e **Suspense** (`lerPersonagem`). Chave do cache estável (`plano.id`); `useId` recarrega para sempre.
4. `Plano3D` vai dentro de `<Sequence from={inicio_frame} durationInFrames={duracao_frames + T} premountFor={30}>`. Ele pode durar além de `duracao_frames` (T da transição): a animação continua. Nenhum componente desta skill toca áudio.
5. Mac 16 GB: `--concurrency=2`, prévia `--scale=0.5`, comandos pesados na fila do ambiente. Render longo: divida em partes.
6. Só personagem com licença registrada em `licencas.md` (raiz do projeto). Sem licença clara, não entra.
7. Cores da cena só por tokens da marca (`Marca`, derivado do `tema.ts` por `marcaDeTema`). Nada de hex solto no componente.

## Fluxo

1. **Projeto**: `python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo 3d` instala os pacotes e copia `assets/video3d` para `remotion/src/video3d` (sem sobrescrever) e liga `remotion/public/<pasta>` às pastas do projeto. Depois de atualizar o pacote: `node <skills>/video-3d/scripts/projeto3d.mjs atualizar --projeto <projeto>`.
2. **Elenco** (um por personagem do `roteiro.json`): leia `references/elenco.md`. A aparência vem do modelo escolhido, não do `descricao_visual`: avise o usuário.
   - **Banco** (Sketchfab, Poly Haven): só pelo `acervo` (`acervo.py baixar 3d … --elenco`), que grava a licença; depois `elenco.mjs registrar <arquivo> --id <id> --projeto <projeto>`.
   - **Catálogo de teste** (3 modelos): `elenco.mjs catalogo` lista; `baixar <fonte> --id <id>` baixa, inspeciona, grava `elenco.json` e a linha em `licencas.md`.
   - **Arquivo próprio** (Mixamo, Quaternius…): copie para `elenco/modelos/` e `registrar <arquivo> --id <id> --licenca "tipo — url"`.
   - `elenco.mjs inspecionar <arquivo>` mostra clipes, morph targets, ossos, expressões e licença VRM. Ajuste o mapa com `--mapa acenar=Wave,parado=Idle` e a boca com `--boca-alvo <morph|osso>`.
   - Em `projeto.md`: `etapa: elenco`.
3. **Ver antes de render**: `npx remotion still src/index.ts <composição> out.png --frame=N` em 3 frames por plano (início, meio com fala, fim). Olhe a imagem com a checagem de `references/cena.md` (olhos no terço superior, headroom pequeno, braço dentro do quadro, olhos abertos, fundo com profundidade). Corrija e repita.
4. **Prévia**: `render ... --scale=0.5 --concurrency=2`; `ffprobe` (duração, 30 fps). Um still não mostra movimento: `ffmpeg -i previa.mp4 -vf "fps=4,scale=180:-1,tile=6x2" -frames:v 1 -update 1 tira.png` e olhe: pose congelada, braço atravessando o corpo, salto entre planos.
5. Entregue à `video-motion` (que monta `Video`, títulos e legendas) e à `video-revisao`. Em `projeto.md`: `etapa: cenas`.

Para ver só os planos 3D, registre a composição de teste `Video3D` (`video3d/Video3D.tsx`, com `calcularMetadados`) no `Root.tsx`.

## O que a cena faz (`assets/video3d/`)

| arquivo | papel |
|---|---|
| `Plano3D.tsx` | uma entrada do shotlist → canvas + cenário + câmera + personagens |
| `Camera.tsx` | composição pelos ossos (olhos no terço superior), lente 35–50 mm, movimentos, mão leve |
| `Cenario.tsx` + `props.tsx` + `segmentos.tsx` | presets `estudio`, `ambiente-externo`, `aconchegante` e `interior` (sala + objetos do negócio citado no `cenario`); chão, sombra de contato, 4 luzes, névoa |
| `Personagem.tsx` + `rig.ts` | clipe, crossfade, boca, piscar, expressão, olhar, medição do corpo |
| `poseVrm.ts` | VRM sem clipes: respiração, braços com limites e atraso, acenar com antecipação, concordar, negar |
| `visemas.ts` | Oculus 15 → vogais VRM / `jawOpen` / abertura; piscar determinístico |
| `carregar.ts`, `util3d.ts`, `tipos.ts` | GLB/VRM por `staticFile` (pés em y=0, altura 1,8); cores da marca; tipos |
| `Video3D.tsx` | composição de TESTE: `Sequence` por plano `codigo` + áudio da prévia |

Props, fórmulas e ajustes: `references/cena.md`.

## Decisões que a skill já toma

- **Enquadramento por nome** (calculado dos ossos, não de números fixos): `close` = cabeça + ombros, `medio` = quadril para cima, `aberto` = corpo inteiro com chão. Linha dos olhos em 1/3 do topo; headroom ≤ 10% (sobe a linha dos olhos se sobrar espaço). Gesto de braço alarga o quadro até 1,6×.
- **Dois personagens**: `close` vira sobre-o-ombro (o 2º de costas na borda, foco fora do centro); `medio`/`aberto` viram plano conjunto, espaçado pela largura real dos corpos.
- **Cenário** vem do campo `cenario` (texto livre, casa por palavra). **Negócio citado** (`padaria`, `escritório`, `loja de roupas`, `consultório`) vira sala com os objetos dele (balcão, cesta de pães, arara, maca…), nas cores da marca; sem negócio, "externo"/"casa" escolhem preset; senão `estudio`. Negócio novo = uma linha em `SEGMENTOS` (`segmentos.tsx`); objeto não listado no `cenario` não aparece. O mesmo `cenario` repete o mesmo cenário em planos diferentes.
- **`posicao`** com 1 personagem: `esquerda`/`direita` tira-o do centro (até 14% da largura, o quadro abre até 1,25× para caber ombros e gesto) e vira o corpo 0,2 rad para o centro; alterne entre planos para variar. Com 2+, só define a ordem.
- **`expressao`** muda rosto, inclinação da cabeça e amplitude do gesto (`triste` fecha o corpo, `feliz` abre); **desvio de olhar** periódico e braço esquerdo atrasado 0,12 s ao falar: o personagem não congela.
- **Vida**: respiração e troca de peso (VRM), balanço de cabeça, piscar, câmera na mão leve (`handheld`, padrão 0,6; 0 = tripé; `camera.handheld` do plano vence).
- **Expressões** `feliz triste bravo surpreso neutro` com peso 0,3–0,6 e olhos abertos. Expressão binária (0/1) que fecha os olhos vira sorriso só pela boca.
- Ações garantidas (VRM, sem clipe): as de `<skills>/video-roteiro/references/rotas.md`. `parado falar andar correr dancar` repetem; as demais tocam uma vez e voltam com crossfade de 0,25 s. GLB: clipes do mapa `animacoes`; ação sem clipe cai em `parado`.
- `boca`: `morph` (Oculus, ARKit `jawOpen`, vogais ou `boca_alvo`), `mandibula` (osso; sem osso, pulso na cabeça), `nenhuma`. `boca_alvo` do `elenco.json` vale antes da busca automática.
- Física de cabelo/roupa do VRM fica desligada (não é determinística por frame).

## Quando ler as references

- `references/elenco.md`: antes de escolher ou baixar personagem (fontes, licença, formatos).
- `references/cena.md`: ao ajustar enquadramento, cenário, pose, desempenho, ou quando algo sair torto.
- `references/blender.md`: só se o usuário pedir visual de cinema ("Pixar") ou plano herói que o three.js não entrega.

## Armadilhas

- Tela preta no primeiro frame: o modelo carregou fora do Suspense; use `lerPersonagem`.
- Pose "grudada" entre frames: o `AnimationMixer` só reescreve o osso se o valor mudou; `aplicar` restaura o valor limpo antes de somar offset. Não mexa em osso fora de `aplicar`/`aplicarPoseVrm`.
- Expressão que fecha os olhos: o VRM pode marcá-la como binária (ignora peso). `inspecionar` não mostra isso; confira no still.
- Modelo cabeçudo ou com acessório grande (braço mecânico) alarga o quadro: a largura vem dos vértices; ajuste `ALTURA`/escala só no modelo.
- `sil` seguido de pausa longa fecha a boca; `PP` fecha de verdade. Não suavize a rampa de 0,1 s.
- Render travando: baixe `--concurrency`, use `--scale`, divida em partes, feche outros apps.
- Versões conferidas em 2026-11-30: remotion 4.0.547, three 0.187, @react-three/fiber 9.8, @pixiv/three-vrm 3.6.
