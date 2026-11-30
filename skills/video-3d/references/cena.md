# Cena 3D: enquadramento, cenário, pose, ajustes e diagnóstico

Código em `assets/video3d/` (vira `remotion/src/video3d/`; depois de atualizar o pacote, `projeto3d.mjs atualizar`).

## Entradas

- `Plano3D`: `plano`, `elenco`, `visemas`, `marca`, `largura`, `altura`, `handheld`, `duracao` (padrão: a da `Sequence` pai = `duracao_frames + T`). Só `rota: "codigo"`.
- JSON: `lerDados3D()` (`Video3D.tsx`) via `staticFile`; `TRANSICAO` dá o T de cada `transicao_saida`.
- `marca` (`Marca`): `fundo fundo2 chao luzChave luzRecorte`, `destaque` opcional; `marcaDeTema({ fundo, marca, destaque, texto })` (`util3d.ts`) deriva do `tema.ts`. Sem `marca`: `MARCA_PADRAO`.
- Personagem fora do `elenco.json` gera erro claro; `visemas.json` é filtrado por `personagem`.
- Teste só 3D: `<Composition id="Video3D" component={Video3D} defaultProps={props3DPadrao} calculateMetadata={calcularMetadados} durationInFrames={150} fps={30} width={1080} height={1920} />`

## Medição do corpo (rig.ts, `medirMarcas`)

Na pose parada, após normalizar (altura 1,8, pés em y=0): `topo`, `olhos` (ou 50% da cabeça), `queixo`, `pescoco`, `ombros`, `quadril`, `pes` e, pelos **vértices**, `larguraCabeca`, `larguraOmbros` (braços inclusos), `larguraCorpo`. Osso ausente vira proporção da altura. `extensaoAcao` roda a ação em 8 instantes e devolve mãos e cotovelos.

## Câmera (Camera.tsx, `compor` e `calcularCamera`)

**Lente** (mm no lado maior do quadro 36 mm): `close` 50 (39,6° vertical em 9:16), `medio` 40, `aberto` 35. Em paisagem: FOV vertical = `2·atan(tan(FOVlongo/2)/aspecto)`. Distância = `vis / (2·tan(fov/2))` (close ≈ 1,1 m, aberto ≈ 2 m).

**Altura visível `vis`** e linha dos olhos `f` (fração do topo do quadro):

| nome | `vis` inicial | resto |
|---|---|---|
| `close` | `(topo − queixo) / 0,33` (cabeça ocupa 1/3) | largura mínima: ombros × 0,8 ou cabeça × 0,85 |
| `medio` | pé do quadro na cintura (¼ do quadril ao ombro); ombros ≤ 62% da largura | |
| `aberto` | pé do quadro 0,22 abaixo dos pés | sobra de quadro: 55% acima, 45% de chão |

`f = 1/3`; se o espaço acima da cabeça passar de 10% (7% no close) sobe a linha dos olhos até no mínimo 0,2. **Largura é restrição dura** (ombros, cabeça, `larguraCorpo` no aberto, grupo inteiro); depois o gesto (pontos de `extensaoAcao` na faixa vertical, margem 0,17 para a mão) alarga até 1,6×. `parado`/`falar` não alarga.

**Sem distorção**: câmera na horizontal (`camY` ≈ olhos; no aberto 60% entre quadril e olhos); o enquadramento vem do **deslocamento de lente** (`setViewOffset`): `sy = (alvoY − camY)/vis`.

**Movimentos** (easing in-out cúbico sobre a `Sequence`): `dolly-in` `vis` ×1,1→0,9, `dolly-out` o inverso, `orbita` ±0,22 rad, `pan` ±0,12 m. **Mão leve**: `handheld` × (0,006 m em x, 0,005 m em y, 0,13° de rolagem), senos com fase de `random(plano.id)`.

**Dois ou mais personagens** (o 1º é o foco):

- `close` → sobre-o-ombro: câmera a 0,55 rad para o lado do 2º, quadro 18% mais aberto, foco deslocado 15% da largura para o lado oposto, 2º de costas (giro −1,15 rad) na borda, foco virado 0,4 rad para ele.
- `medio`/`aberto` → plano conjunto: espaçamento `0,8 × (larg1 + larg2)/2 + 0,25`, quadro centrado nos extremos. Dois largos em 9:16 ficam pequenos: `aberto` curto ou `close` alternado por fala.
- `posicao` só define a ordem (esquerda < centro < direita). Com **1 personagem**, `esquerda`/`direita` desloca o corpo até 14% da largura (quadro até 1,25×, 5% de folga) e o vira 0,2 rad para o centro.

## Cenário (Cenario.tsx + props.tsx + segmentos.tsx)

`escolherPreset(plano.cenario)`: texto livre, sem acento, casa por palavra. Primeiro o **segmento** (negócio, abaixo) → `interior`; senão `extern|parque|rua|jardim|praia|natureza|ambiente` → externo; `aconcheg|casa|sala|quarto|cafe|cozinha|loja` → aconchegante; resto → estudio.

Presets: `estudio` (céu `fundo` → `fundo2`, névoa 5–26, 18 discos de bokeh), `ambiente-externo` (névoa 5–46, morros, 10 árvores), `aconchegante` (sala morna com janela, estante, abajur), `interior` (a mesma sala, parede mais clara, com os objetos do segmento).

**Segmentos** (`SEGMENTOS` em `segmentos.tsx`): objetos (`OBJETOS`) feitos de primitivos (caixa, cilindro, esfera, cone, toro) em metros, cor por token (`destaque`, `luz`, `recorte`, `madeira`, `escuro`, `claro`, `pao` ou mistura `a+b:0.4`). O objeto fica atrás do personagem (z −1 a −3; balcão a 1,7 m) e dentro do quadro 9:16 (±0,9 m em close, ±1,3 m em aberto). Casam, nesta ordem: `padaria` (confeitaria, pão, bolo), `escritório` (contabilidade, advocacia), `loja de roupas` (moda, boutique), `consultório` (clínica, dentista, psicologia). Objeto citado no `cenario` que não está no segmento não aparece: acrescente-o em `SEGMENTOS`.

Comum: **sombra de contato** por personagem + sombra suave da chave, `RoomEnvironment` a 0,22, exposição 0,8. **Luz**: chave quente (frente-esquerda), preenchimento frio fraco, **dois recortes por trás** (`luzRecorte` forte, `luzChave` do outro lado), hemisfério fraco. Cores só de `Paleta` (`tom()`/`mistura()` em `util3d.ts`). Bokeh, halo e deriva usam `random(seed)`; `seed` = texto do `cenario`. Estilo "flat/cartoon": `meshBasicMaterial` no chão e `NoToneMapping`. Props reais (HDRI, GLB CC0): `lerModelo` no preset.

## Pose, rosto e vida (rig.ts, poseVrm.ts)

Por frame, nesta ordem: pesos das ações → `action.time`/peso → `mixer.update(0)` → rosto → pose procedural (VRM) → cabeça.

- Ação de uma vez: peso 1 até `duração − 0,25 s`, depois cai para `parado`/`falar`. Em loop: `t % duração`. `falar` (se houver clipe) entra pelo envelope da fala; sem clipe, o corpo fica no `parado`.
- **Boca**: `pesosVisema` interpola o quadro atual e o anterior em 0,1 s; abertura = soma de `ABERTURA[visema] × peso`.
- **Piscar**: 1 por ~3,2 s, `random(seed-janela)`, 0,22 s; `seed` = id do personagem.
- **Expressão**: sobe em 0,5 s, "respira" ±10%. VRM: `feliz` = `relaxed` 0,6; `triste` 0,5; `bravo` 0,4; `surpreso` 0,5 (teto 0,6). `isBinary` (0/1 acima de 0,5) com `happy`/`relaxed` não modera: sorriso só por `ee` 0,28; as demais binárias valem 1. GLB: morphs por nome, peso 0,5.
- **Cabeça**: olha para a câmera (×0,6 yaw, ×0,5 pitch, limites ±0,8/±0,5 rad), balanço de 0,35 Hz e **desvio de olhar** (0,1–0,2 rad por ~0,6 s, a cada ~2,4 s falando, ~4 s calado). Por expressão: `feliz` gesto ×1,25; `triste` cabeça 0,14 rad para baixo e gesto ×0,6; `bravo` ×1,1; `surpreso` cabeça para trás 0,08 rad. `concordar` (pitch até 0,2 rad) e `negar` (yaw ±0,3) para quem não tem clipe.
- **VRM (poseVrm.ts)**: braço em `abd` (abaixo da horizontal; π/2 = colado), `frente`, `rolagem`, `cotovelo`, `punho`. **Limites** (`LIMITES`): `abd` 0,35–1,52, `frente` −0,15–0,95, `rolagem` −1,75–0,35, `cotovelo` 0,05–2,5, `punho` ±0,5. Repouso: `abd` 1,4, cotovelo 0,25. O esquerdo recebe a fala 0,12 s depois do direito. `acenar` (2 s, sobe em 0,3 s, desce nos últimos 0,45 s ou antes do corte): `abd` 1,3, `frente` 1,0, rolagem −1,5, cotovelo 1,85 ± 0,34 a 2,1 Hz, punho ±0,3; a cabeça começa 0,1 s antes.
- `offset` de osso é em pitch/yaw/roll do personagem, não dos eixos do osso (vale em qualquer rig).

## Desempenho medido (Mac Apple Silicon, concurrency 2)

- 330 frames 540×960 (`--scale=0.5`), 4 planos: 15 a 18 s. 1080×1920: ~0,3 a 0,5 s por frame; 60 s = 1800 frames ≈ 10 a 15 min.
- Acima de ~1000 frames divida (`--frames=0-899`, `900-1799`) e junte com ffmpeg concat. VRM de 10 MB: parse ~1 s por plano + ~0,3 s para medir larguras.

## Checagem do still (olhe a imagem)

Olhos em ~1/3 do topo; queixo acima de y≈1250 em 1080×1920 (legenda até y 1400; close/médio/aberto medem 350–900); folga pequena acima da cabeça; ombros/braço/mão dentro do quadro; olhos abertos; boca em formas diferentes nos frames de fala; fundo com camadas, sombra de contato nos pés, contorno de luz no cabelo.

## Diagnóstico

| sintoma | causa e conserto |
|---|---|
| timeout "Waiting for R3F to render frame" | carga em loop (chave do cache instável) ou erro no GLB. `still --log=verbose --timeout=60000` |
| personagem pequeno ou off-center | largura/gesto alargou o quadro: confira `larguraCorpo`/`larguraCabeca` e o teto 1,6× em `compor`; sem gesto use `parado` |
| pés cortados no `aberto` | pé do quadro fixo em `pes − 0,22`; pé longo pede mais |
| olhos fechados o tempo todo | expressão binária ou peso alto |
| braço atravessa o corpo/sai do quadro | `LIMITES` em `poseVrm.ts`; reduza `abd`/`frente` |
| mesma pose em frames diferentes | ação sem clipe em `animacoes`: cai em `parado` |
| frame do vídeo ≠ still | estado acumulado entre frames; PSNR (`ffmpeg -lavfi psnr`) deve ficar > ~30 dB |
| boca não mexe no GLB | `boca` é `nenhuma` ou falta morph/osso; `inspecionar` e `boca_alvo` |
| braços em T | `aplicarPoseVrm` só roda em VRM; GLB sem clipe `parado` fica em T-pose: ache um Idle |
| sombra serrilhada | suba `shadow-mapSize` ou reduza `shadow-camera-*` |
