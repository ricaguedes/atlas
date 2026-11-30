# Cena 3D: enquadramento, cenário, pose, ajustes e diagnóstico

Código em `assets/video3d/` (vira `remotion/src/video3d/` pelo `criar_projeto.py`; depois de atualizar o pacote, `projeto3d.mjs atualizar`).

## Entradas

- `Plano3D`: `plano` (shotlist com `inicio_frame`, `duracao_frames`), `elenco`, `visemas`, `marca`, `largura`, `altura`, `handheld`, `duracao` (padrão: a da `Sequence` pai = `duracao_frames + T`). Planos com `rota` diferente de `codigo` não passam por aqui.
- Carregar os JSON: `lerDados3D()` (`Video3D.tsx`) via `staticFile`. `TRANSICAO` dá o T de cada `transicao_saida`.
- `marca` (`Marca`): `fundo fundo2 chao luzChave luzRecorte` e `destaque` opcional. `marcaDeTema({ fundo, marca, destaque, texto })` (`util3d.ts`) deriva tudo do `tema.ts`: fundo escuro gera cena escura. Sem `marca`, usa `MARCA_PADRAO` (azul claro).
- Personagem em `plano.personagens` fora do `elenco.json` gera erro claro; `visemas.json` é filtrado por `personagem`.
- Registrar só os planos 3D para teste:
  `<Composition id="Video3D" component={Video3D} defaultProps={props3DPadrao} calculateMetadata={calcularMetadados} durationInFrames={150} fps={30} width={1080} height={1920} />`

## Medição do corpo (rig.ts, `medirMarcas`)

Na pose parada, depois de normalizar (altura 1,8, pés em y=0), mede em unidades da cena: `topo`, `olhos` (ossos dos olhos, ou 50% da cabeça), `queixo`, `pescoco`, `ombros`, `quadril`, `pes` e três larguras pelos **vértices** (com pele): `larguraCabeca`, `larguraOmbros` (faixa do ombro, braços inclusos), `larguraCorpo`. Osso que falta vira proporção da altura. `extensaoAcao` roda a ação em 8 instantes e devolve onde ficam mãos e cotovelos (referencial do personagem).

## Câmera (Camera.tsx, `compor` e `calcularCamera`)

**Lente** (mm no lado maior do quadro 36 mm): `close` 50 (39,6° vertical em 9:16), `medio` 40, `aberto` 35. Em paisagem o FOV vertical sai de `2·atan(tan(FOVlongo/2)/aspecto)`. Distância = `vis / (2·tan(fov/2))` (close ≈ 1,1 m, aberto ≈ 2 m).

**Altura visível `vis`** e linha dos olhos `f` (fração do topo do quadro):

| nome | `vis` inicial | resto |
|---|---|---|
| `close` | `(topo − queixo) / 0,33` (cabeça ocupa 1/3) | largura mínima: ombros × 0,8 ou cabeça × 0,85 |
| `medio` | pé do quadro na cintura (¼ do quadril ao ombro); ombros ≤ 62% da largura | |
| `aberto` | pé do quadro 0,22 abaixo dos pés (a ponta do pé vem para a câmera) | sobra de quadro: 55% acima, 45% de chão |

`f = 1/3`; se o espaço acima da cabeça passar de 10% (7% no close) sobe a linha dos olhos até no mínimo 0,2. **Largura é restrição dura** (ombros, cabeça, `larguraCorpo` no aberto, grupo inteiro); depois o gesto (pontos de `extensaoAcao` dentro da faixa vertical, margem 0,17 para a mão) alarga até 1,6×. Ação `parado`/`falar` não alarga.

**Sem distorção**: a câmera olha na horizontal (verticais retas, `camY` ≈ olhos, no aberto 60% entre quadril e olhos) e o enquadramento vem do **deslocamento de lente** (`setViewOffset`): `sy = (alvoY − camY)/vis` leva os olhos ao terço.

**Movimentos** (easing in-out cúbico sobre a duração da `Sequence`): `dolly-in` `vis` ×1,1→0,9 (olhos seguem no terço), `dolly-out` o inverso, `orbita` ±0,22 rad, `pan` ±0,12 m. **Mão leve**: `handheld` × (0,006 m em x, 0,005 m em y, 0,13° de rolagem), dois senos com fase de `random(plano.id)`.

**Dois ou mais personagens** (o 1º é o foco):

- `close` → sobre-o-ombro: câmera a 0,55 rad para o lado do 2º, quadro 18% mais aberto, foco deslocado 15% da largura para o lado oposto, 2º de costas (giro −1,15 rad) na borda e foco virado 0,4 rad para ele.
- `medio`/`aberto` → plano conjunto: espaçamento `0,8 × (larg1 + larg2)/2 + 0,25`, quadro centrado nos extremos dos corpos. Dois personagens largos em 9:16 ficam pequenos: prefira `aberto` curto ou alterne `close` por fala.
- `posicao` só define a ordem (esquerda < centro < direita); a distância vem da largura dos corpos. Com **1 personagem**, `esquerda`/`direita` desloca o corpo em até 14% da largura (lente deslocada; abre o quadro até 1,25× e deixa 5% de folga para ombros e gesto) e o vira 0,2 rad para o centro.

## Cenário (Cenario.tsx + props.tsx + segmentos.tsx)

`escolherPreset(plano.cenario)`: texto livre, sem acento, casa por palavra. Primeiro o **segmento** (negócio, abaixo) → `interior`; senão `extern|parque|rua|jardim|praia|natureza|ambiente` → externo; `aconcheg|casa|sala|quarto|cafe|cozinha|loja` → aconchegante; resto → estudio.

| preset | fundo | props |
|---|---|---|
| `estudio` | céu `fundo` → horizonte `fundo2`, névoa 5–26 | halo atrás do personagem, 4 cartões translúcidos em camadas, plataforma redonda com anel, 4 esferas flutuantes, 18 discos de bokeh |
| `ambiente-externo` | céu saturado, névoa 5–46 | 3 camadas de morros (perspectiva atmosférica), 10 árvores low-poly, nuvens à deriva, sol baixo |
| `aconchegante` | parede, rodapé, piso e tapete mornos (`luzChave` misturada) | janela com brilho, estante com livros e planta, abajur com luz pontual, varal de luzinhas, bokeh quente |
| `interior` | a mesma sala, parede mais clara | os objetos do segmento (tabela abaixo) |

**Segmentos** (`SEGMENTOS` em `segmentos.tsx`): lista de objetos (`OBJETOS`: balcão, cesta de pães, vitrine, mesa, arara, maca…), cada um uma lista de primitivos (caixa, cilindro, esfera, cone, toro) em metros, com a cor por token da marca (`destaque`, `luz`, `recorte`, `madeira`, `escuro`, `claro`, `pao` ou mistura `a+b:0.4`); nada de hex. O objeto fica atrás do personagem (z −1 a −3; o balcão a 1,7 m) e dentro do quadro de 9:16 (±0,9 m em close, ±1,3 m em aberto). Casam, nesta ordem: `padaria` (confeitaria, pão, bolo), `escritório` (contabilidade, advocacia), `loja de roupas` (moda, boutique), `consultório` (clínica, dentista, psicologia). Objeto citado no `cenario` que não está no segmento não aparece: acrescente-o em `SEGMENTOS`.

Comum: esfera de céu em gradiente (não tonemapped, cor fiel ao token), chão com **sombra de contato** (disco suave por personagem) + sombra suave da chave, ambiente `RoomEnvironment` a 0,22, exposição 0,8. **Luz**: chave quente (frente-esquerda, sombra suave), preenchimento frio fraco, **dois recortes por trás** (`luzRecorte` forte de um lado, `luzChave` do outro) que contornam cabelo e ombros, hemisfério fraco. Todas as cores vêm de `Paleta`, derivada dos tokens por `tom()`/`mistura()` (`util3d.ts`): nada de hex. Bokeh, halo e deriva usam `random(seed)` e o frame; o `seed` é o texto do `cenario`, então o mesmo cenário repete entre planos.

Estilo "flat/cartoon": troque `meshStandardMaterial` do chão por `meshBasicMaterial` e `toneMapping` por `NoToneMapping`. Props de verdade (HDRI, GLB CC0 de Poly Haven/Poly Pizza): carregue com `lerModelo` dentro do preset.

## Pose, rosto e vida (rig.ts, poseVrm.ts)

Por frame, nesta ordem: pesos das ações → `action.time`/peso → `mixer.update(0)` → rosto → pose procedural (VRM) → cabeça.

- Ação de uma vez: peso 1 até `duração − 0,25 s`, depois cai para `parado`/`falar`. Em loop: `t % duração`. `falar` (se houver clipe) entra pelo envelope da fala; sem clipe, o corpo fica no `parado`.
- **Boca**: `pesosVisema` interpola o quadro atual e o anterior em 0,1 s. Abertura = soma de `ABERTURA[visema] × peso`.
- **Piscar**: 1 por ~3,2 s, instante sorteado por `random(seed-janela)`, 0,22 s. `seed` = id do personagem.
- **Expressão**: sobe em 0,5 s e "respira" ±10%. VRM: `feliz` = `relaxed` 0,6; `triste` 0,5; `bravo` 0,4; `surpreso` 0,5 (teto 0,6). Expressão `isBinary` (0/1 acima de 0,5) com `happy`/`relaxed`: não modera, então sorriso só por `ee` 0,28; as demais binárias valem 1. GLB: morphs por nome, peso 0,5.
- **Cabeça**: olha para a câmera (×0,6 yaw, ×0,5 pitch, limites ±0,8/±0,5 rad) + balanço de 0,35 Hz, inclina com a fala, deriva lenta e **desvia o olhar** (0,1–0,2 rad por ~0,6 s, a cada ~2,4 s falando e ~4 s calado; sorteio por `random(seed-ciclo)`). A expressão soma atitude: `feliz` inclina 0,05 rad e gesto ×1,25; `triste` cabeça 0,14 rad para baixo e gesto ×0,6; `bravo` ×1,1; `surpreso` cabeça para trás 0,08 rad. `concordar` (pitch até 0,2 rad, 1,5 Hz·0,8) e `negar` (yaw ±0,3) existem para quem não tem clipe.
- **VRM (poseVrm.ts)**: braço em parâmetros anatômicos `abd` (abaixo da horizontal; π/2 = colado), `frente`, `rolagem`, `cotovelo`, `punho`, convertidos em quaternion (ordem YZX; o direito é o espelho). **Limites** (`LIMITES`): `abd` 0,35–1,52, `frente` −0,15–0,95, `rolagem` −1,75–0,35, `cotovelo` 0,05–2,5, `punho` ±0,5: o braço nunca passa da linha do ombro nem entra no corpo. Repouso: `abd` 1,4, cotovelo 0,25, dedos curvos. Fala: antebraço sobe, braços avançam e o punho acompanha (envelope da fala × amplitude da expressão); o esquerdo recebe a fala 0,12 s depois do direito, nunca em uníssono. `acenar` (2 s, sobe em 0,3 s, desce nos últimos 0,45 s ou antes do corte): antecipação (o braço desce 0,08 rad nos primeiros 0,2 s), `abd` 1,3, `frente` 1,0, rolagem −1,5, cotovelo 1,85 ± 0,34 a 2,1 Hz, punho ±0,3, mão aberta; a cabeça começa 0,1 s antes do braço. Quadril, espinha, peito e ombros oscilam (0,11–0,27 Hz, fase sorteada).
- Offset de osso (`offset`) é em pitch/yaw/roll do personagem, não dos eixos do osso: funciona em qualquer rig.

## Desempenho medido (Mac Apple Silicon, concurrency 2)

- 330 frames 540×960 (`--scale=0.5`), 2 planos VRM + 2 planos GLB/VRM: 15 a 18 s de render.
- 1080×1920: ~0,3 a 0,5 s por frame. 60 s = 1800 frames ≈ 10 a 15 min. Acima de ~1000 frames divida (`--frames=0-899`, `900-1799`) e junte com ffmpeg concat.
- VRM de 10 MB: parse ~1 s por plano mais ~0,3 s para medir as larguras pelos vértices.

## Checagem do still (olhe a imagem)

Olhos em ~1/3 do topo; queixo acima de y≈1250 em 1080×1920 (a legenda ocupa até y 1400; close/médio/aberto medem 350–900); cabeça com folga pequena acima; ombros/braço/mão dentro do quadro; olhos abertos (piscar só nos frames certos); boca em formas diferentes nos frames de fala; fundo com camadas e sombra de contato nos pés; contorno de luz no cabelo.

## Diagnóstico

| sintoma | causa e conserto |
|---|---|
| timeout "Waiting for R3F to render frame" | carga em loop (chave do cache instável) ou erro no GLB. `still --log=verbose --timeout=60000` |
| personagem pequeno ou off-center | largura/gesto alargou o quadro: confira `larguraCorpo`/`larguraCabeca` e o teto 1,6× em `compor`; sem gesto use `parado` |
| pés cortados no `aberto` | pé do quadro fixo em `pes − 0,22`; modelos com pé longo pedem mais |
| olhos fechados o tempo todo | expressão binária ou peso alto: ver "Expressão" acima |
| braço atravessa o corpo/sai do quadro | `LIMITES` em `poseVrm.ts`; reduza `abd`/`frente` do gesto |
| mesma pose em frames diferentes | ação sem clipe no mapa (`animacoes`): cai em `parado` |
| frame do vídeo ≠ still | algo acumula estado entre frames; compare PSNR (`ffmpeg -lavfi psnr`), deve ficar > ~30 dB |
| boca não mexe no GLB | `boca` é `nenhuma` ou falta morph/osso; `inspecionar` mostra; use `boca_alvo` |
| VRM com braços em T | `aplicarPoseVrm` só roda em VRM; GLB humanoide sem clipe `parado` fica em T-pose: ache um clipe Idle |
| sombra serrilhada | suba `shadow-mapSize` ou reduza `shadow-camera-*` |
