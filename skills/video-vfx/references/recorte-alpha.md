# Recorte, chroma e camadas (alpha)

## Escolher o motor (`matte.py --motor`)

Medido num clipe 540x960, Mac M-series 16 GB sob carga (tempos pessimistas).

| motor | quando | velocidade | qualidade | licença |
|---|---|---|---|---|
| `rvm` (padrão) | pessoa, cabelo | ~12 fps (MPS) | melhor borda e cabelo; ignora objeto segurado | GPL-3 (ferramenta; a saída é livre) |
| `apple --modo person` | Mac sem instalar nada | ~9 fps | média, deixa blocos do fundo | sistema |
| `apple --modo foreground` | pessoa + objeto na mão, produto | ~19 fps | borda ótima, leva o que estiver perto | sistema |
| `birefnet` | objeto/produto isolado | ~1,5 s/quadro | bom; só clipe curto | MIT |
| `remotion` (modnet/ben2-base) | já dentro do projeto Remotion | ~2,6 fps | bom; leva parte do objeto | Apache/MIT |
| `fal-bria` | sem GPU, qualidade de estúdio | rede | alta | comercial, pago |

`sam2.py` (clique) isola um objeto: um clique pega só a parte (rosto); marque 2–3 pontos e use `--negativo`; borda dura. Em dúvida: `rvm`. Pessoa + objeto junto (relógio no pulso): `apple --modo foreground` ou `birefnet`. MatAnyone e RMBG-2.0: bloqueados.

## Receita

- `matte.py <video>#ini-fim --projeto . --plano p03 [--mascara] [--fps 30]` grava `p03_recorte_vNN.webm` (VP9 alpha) e `p03_base_vNN.mp4` (mesmo trecho, mudo, mesmo frame 0): use o `base` (ou o `midia` cortado igual) como camada de baixo.
- Bordas: `--erodir 1` tira halo claro, `--dilatar 2` engrossa, `--suavizar 1` amacia, `--tmix 3` tira pisca da máscara.
- O modelo roda em `--lado 960`; a máscara é esticada ao base (`--lado-saida 1920`). 16 GB: não suba `--lado`; 4K vira 1920 antes.
- `--formato mov` = ProRes 4444 (editor externo; 79 MB para 4 s contra 0,8 MB do WebM). Remotion: WebM.
- WebM alpha: `ffprobe` mostra `yuv420p` + `alpha_mode=1` (normal); para LER alpha force `-c:v libvpx-vp9` antes do `-i`. Safari não toca; Lambda pisca nas emendas (renderize local).
- Conferir: `ffmpeg -f lavfi -i color=c=0x00b140:s=1080x1920 -c:v libvpx-vp9 -i recorte.webm -filter_complex "[0][1]overlay=shortest=1" -ss 0.5 -frames:v 1 chk.png` e olhe (halo, buraco no cabelo, legenda recortada).

## Chroma key (`ffx.py chroma`)

Fundo verde/azul real e iluminado: chroma vence a IA (determinístico, sem tremida). `--cor auto` = mediana dos 4 cantos (com pessoa no canto, passe `--cor 00b140`). `--similaridade` 0,08–0,2 (sobe = tira mais), `--mistura` = suavidade. `--despill` alto amarela dourado, metal e pele: comece em 0,3 e compare. API: `bria/video/background-removal/green-screen-despill`.

## Camadas no Remotion (componentes em `src/vfx/`)

Alpha entra por `<Video>` de `@remotion/media` (detecta sozinho).

| `vfx` do plano | componente | efeito |
|---|---|---|
| `recorte-pessoa` | `RecortePessoa` | pessoa em camada própria; opcional `contorno`, `sombra`, `fundo` |
| `texto-atras` | `TextoAtras` | fundo → texto → pessoa (`TextBehind`/`StaggerText` da video-motion); texto = prop `texto` ou `texto_tela` |
| `troca-fundo` | `TrocaFundo` | pessoa sobre imagem/vídeo (caminho do contrato) ou cor/gradiente do `TEMA` |
| `sticker` | `Sticker` | contorno grosso (SVG `feMorphology`) + sombra sobre fundo chapado |

- `["troca-fundo", "texto-atras"]` nessa ordem (texto entre o fundo novo e a pessoa).
- Plano com `texto_tela` e `texto-atras`: a montagem pula o `TextoTela` genérico (senão duplica).
- Blur de fundo: só na camada de baixo, raio moderado (senão halo na borda).
- Sticker: `contorno={{cor, largura}}` (6–12 px em 1080), cor do `TEMA`.
- Recorte parcial no tempo: `<Sequence>`; o WebM começa no mesmo frame do vídeo de baixo.

## `@remotion/video-matting` (motor `remotion`)

Node com WebGPU; não roda em serverless nem Safari. Versões EXATAS (mediabunny duplicado dá "primary video track cannot be decoded"): no `remotion/`, `npm i --save-exact @remotion/video-matting@<versão do remotion> @huggingface/transformers@4.2.0 mediabunny@1.66.0 @mediabunny/server@1.66.0`. O `matte.py` confere o `package.json` e imprime o que falta. Modelos: `modnet` (pessoa, padrão, 26 MB), `ben2-base` (geral, 219 MB).
