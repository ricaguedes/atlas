# Câmera do material gravado e reenquadro 16:9 → 9:16

Leia ao pôr câmera na edição (alternância de plano, punch, trava, zoom, lateral) ou ao reenquadrar fonte horizontal para entrega vertical.

## Câmera: `camera.py`

```bash
python3 <skills>/video-editar/scripts/camera.py <projeto>              # grava plano/camera.json
python3 <skills>/video-editar/scripts/camera.py <projeto> --validar    # só confere o camera.json existente
```

Lê `plano/edl.json`, `plano/mapa.json` (opcional) e `audio/palavras.json` (opcional: leva punch e zoom ao início da palavra, ±0,6 s). O rosto vem de `<skills>/video-vfx/scripts/track_rosto.py` (MediaPipe), rodado no proxy de cada trecho, com cache em `gerado/vfx`; sem MediaPipe, ou `--sem-rosto`: centro do quadro e aviso. Preferência do estúdio: `--fechado 1.18`, `--aberto 1.0`, `--lateral 1.4`. Rode **depois** do EDL e do `mapa.json` aprovado; refaça sempre que um dos dois mudar (o render para com aviso se a duração não bater).

Nada de cor, texto ou efeito: só escala e posição da imagem (a timeline inteira, já reenquadrada).

## O que o script faz

**Base (todo vídeo):**
- A cada corte do EDL o plano alterna entre aberto (1,0) e fechado (1,18) e disfarça o jump cut. O plano de cada corte sai do ponto onde a câmera **de fato** terminou o trecho anterior (o mais distante dos dois); o corte muda ≥ 5% (senão, aviso).
- 1º trecho e troca de fonte (cenário novo) começam abertos.
- Aproximação lenta e contínua por baixo de tudo: 3 a 6% por trecho (cresce com a duração), numa camada própria que multiplica a escala; zera no corte.
- Plano fechado: olhos a ~35% da altura da tela (usa as âncoras de olho do rastreio), rosto centrado.

**Itens do `mapa.json`** (tempos já na linha do tempo final):

| item | movimento | curva e tempo |
|---|---|---|
| `camera[]` `punch` | entra 6% acima de um alvo de +8% e assenta; solta em `fim_ms` | subida 0,1 s `power2.out`; assenta 0,3 s `power2.out`; solta 0,4 s `power2.inOut` |
| `camera[]` `trava` | segue o rosto: ele fica parado na tela, escala ≥ 1,2, olhos a 35% | entra 0,3 s `power2.out`; solta 0,4 s `power2.inOut` (só se termina no meio do trecho) |
| `camera[]` `foco` | zoom de `escala` (1,35–3,7) no ponto `alvo` [x, y] do quadro (HUD, contador, personagem, item), de `ms` a `fim_ms` (mín. 1 s) | `entrada` 0 = seco em 2 quadros; 0,3–1 s = zoom rápido `power3.out`; segura e sai seco em 2 quadros; vira `punch` forte para o som |
| `camera[]` `zoom` | speed ramp até +25%, **pico de velocidade em `ms`** (a palavra) e chegada em `fim_ms`; fica no close até o corte | `rampa(pico)`: `power3` acelera, `power3` freia |
| `lateral-esq` / `lateral-dir` | rosto vai ao terço oposto (escala 1,4) só enquanto o item está na tela; volta à base depois | aproximação 0,3 s antes, volta 0,7 s, `power2.inOut` |
| item que **entra num corte** (`inicio_ms` = corte, ±2 frames) | nos últimos 0,22 s antes do corte a câmera acelera para dentro do rosto: +18% tela-cheia, +14% ênfase, +12% lateral, +10% sobreposição | `power4.in` |
| item com `saida` cima/baixo/esq/dir que **termina num corte** | no trecho seguinte a câmera chega andando na mesma direção (deslocamento 5%, escala 1,1× o alvo) e freia | 0,5 s `expo.out`; vem do lado oposto da saída |
| `tela-cheia` | nada: movimento de `camera[]` sob ele é ignorado com aviso | — |

Lateral que começa a menos de 0,3 s do início do trecho já parte no terço (o corte esconde a chegada). Todo movimento parte do estado em que a câmera está; a base volta depois do movimento.

## Checagens (erro = não grava; aviso = grava e lista)

- **erro:** borda do quadro à mostra (deslocamento limitado pela margem `(1 − 1/escala)/2`); salto de escala > 15% ou de posição > 6% de um quadro para o outro fora de corte e fora de tela-cheia; dois movimentos que se sobrepõem na camada principal.
- **aviso:** corte com mudança < 5%; escala > 1,6 (perde nitidez); olhos fora de 35% ± 7% no plano fechado; trava ou lateral que encostou na margem (rosto perto da borda); movimento ignorado por sobrepor outro ou cair sob tela-cheia (prioridade: chegada, lateral, `camera[]`, entrada); `saida` em item que não termina num corte; sem rosto.

## `plano/camera.json`

```json
{ "versao": 1, "fps": 30, "largura": 1080, "altura": 1920, "duracao_frames": 630,
  "quadros": [[1.0, 0.5, 0.5], [1.006, 0.5, 0.5]],
  "trechos": [ { "id": "t01", "fonte": "a", "inicio_frame": 0, "fim_frame": 90, "plano": "aberto", "escala_base": 1.0, "deriva": 0.036 } ],
  "movimentos": [ { "id": "cam01", "tipo": "punch", "inicio_frame": 177, "fim_frame": 210, "curva": "power2.out", "de": [1.0, 0.5, 0.5], "para": [1.04, 0.5, 0.5] } ],
  "escondido": [[90, 150]],
  "eventos": [ { "id": "cam01", "ms": 6000, "tipo": "punch", "forca": "media" } ],
  "avisos": [] }
```

- `rosto[f] = [fx, fy, fh]` (ou `null` sem rosto naquele trecho): centro e altura do rosto no material, antes da câmera (0 a 1). O HyperFrames prende nele a legenda ao lado do rosto e os objetos da cena (`video-motion`, `tipografia-e-legenda.md`).
- `quadros[f] = [escala, cx, cy]`, um por frame da linha do tempo final, com a curva já embutida. `escala` ≥ 1; `(cx, cy)` = ponto da imagem (0 a 1) que fica no centro da tela. Deslocamento visível = `translate(L/2, A/2) scale(e) translate(−cx·L, −cy·A)`.
- `movimentos[]`: só a camada principal (a deriva não entra); `tipo`: `punch|trava|zoom|foco|lateral|entrada|chegada`. Ids do mapa (`cam01`, `mo02`), com `-volta`, `-entrada`, `-chegada`.
- `escondido`: janelas de tela-cheia (onde um salto não aparece) e as janelas de entrada e saída de cada `foco` (onde o salto é o efeito). `eventos[]` (para a `video-audio`): `tipo` `punch|chegada|rampa|alternancia|trava`, `forca` `leve|media|forte`. A aceleração antes do corte e o zoom viram `rampa`; cada troca de plano com mudança ≥ 5% vira `alternancia` (`altNN`); lateral não gera som.

## No motor

HyperFrames: o `montar_hf.py` aplica `quadros[f]` ao contêiner do material, quadro a quadro (mesma conta de transformação). Remotion: `assets/Camera.tsx` (`<Camera camera={…}>`, só `useCurrentFrame`) envolve a timeline dentro do `PlanoMaterial`, **por cima** do `Reenquadro`. `carregarEdl()` já lê `plano/camera.json` ao lado do EDL e põe em `edl.camera`; sem o arquivo nada muda. O plano do EDL começa no frame 0 da `Video` (contrato), então o frame local é o da linha do tempo.

## Revisão por número

Peça por id: "cam07 mais lento", "cam05 mais forte", "mo02 sem câmera". Ajuste o `mapa.json` (ou as flags) e rode de novo; não edite o `camera.json` à mão (é regerado). Olhe stills do meio de cada movimento e dos planos fechados (`montar_hf.py <projeto> --render stills --quadros N,M --escala 0.5`).

## Reenquadrar 16:9 para 9:16 (opcional)

Só para fonte horizontal com entrega 1080×1920. `assets/Reenquadro.tsx` (em `src/editar/`): o vídeo é escalado para a **altura** da composição (1920×1080 vira 3413×1920) e uma janela de 1080 px desliza entre **focos** `{frame, x}`: `x` de 0 (esquerda) a 1 (direita) = centro do assunto; `frame` **local ao trecho**. Entre focos, `Easing.inOut(Easing.cubic)`; limitado às bordas. Um foco só = recorte fixo. Sempre mudo.

No EDL, acrescente ao trecho `"focos": [{"frame": 0, "x": 0.3}, {"frame": 90, "x": 0.62}]` e rode `montar_edl.py --validar`; refazer o `montar_edl.py` apaga os `focos` (acrescente por último). O `PlanoMaterial` assume 16:9 nesses trechos. Outra proporção ou fora do EDL: `<Reenquadro src trimBefore fonteLargura fonteAltura focos />`. `camera.py` leva os `focos` em conta ao localizar o rosto. Focos automáticos por rosto: `<skills>/video-vfx/scripts/reenquadrar.py`.

1. Pela folha de contato, anote onde está o assunto: um foco por mudança de posição, ≥ 1 s entre focos.
2. Gravação de tela: recorte fixo por trecho e corte entre áreas, em vez de pan longo. Pessoa falando: rosto no centro; duas pessoas: um foco por quem fala, trocado no corte.
3. O recorte joga fora ~65% da largura: confira texto pequeno no still em tamanho real; se não ler, fonte inteira com faixas (`objectFit="contain"`). Legenda e marca dentro da zona segura (`contratos.md`).
