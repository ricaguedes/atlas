# Recorte, chroma e camadas (alpha)

Leia quando for recortar pessoa/objeto, tirar fundo verde, trocar fundo, pôr texto atrás da pessoa ou fazer sticker.

## Escolher o motor (`matte.py --motor`)

Medido no mesmo clipe 540x960 (pessoa à mesa, caixa à frente), Mac M-series 16 GB, sob carga alta (tempos pessimistas).

| motor | quando | velocidade | qualidade | licença |
|---|---|---|---|---|
| `rvm` (padrão) | pessoa, cabelo | ~12 fps (MPS) | melhor borda e cabelo; ignora objeto segurado | GPL-3 (ferramenta; a saída é livre) |
| `apple --modo person` | Mac sem instalar nada | ~9 fps | média, deixa blocos do fundo | sistema |
| `apple --modo foreground` | pessoa + objeto na mão, produto | ~19 fps | borda ótima, leva o que estiver perto | sistema |
| `birefnet` | objeto/produto isolado | ~1,5 s/quadro | bom; só clipe curto | MIT |
| `remotion` (modnet/ben2-base) | já dentro do projeto Remotion | ~2,6 fps | bom; leva parte do objeto | Apache/MIT |
| `fal-bria` | sem GPU, qualidade de estúdio | rede | alta | comercial, US$ 0,05/s |

`sam2.py` (clique) isola um objeto escolhido; um clique só pega a parte (rosto), marque 2–3 pontos e use `--negativo`; borda dura. Em dúvida: `rvm`. Pessoa com objeto que deve ficar junto (relógio no pulso): `apple --modo foreground` ou `birefnet`.
**Nunca** MatAnyone, RMBG-2.0 sem contrato (ver `licencas-apis.md`).

## Receita

- Recorte o material LIMPO. Legenda, logo ou texto queimado no bruto também vira "pessoa" no alpha (testado: a palavra da legenda apareceu recortada).
- `matte.py <video>#ini-fim --projeto . --plano p03 [--mascara] [--fps 30]` grava `p03_recorte_vNN.webm` (VP9 alpha) e `p03_base_vNN.mp4` (o mesmo trecho, mudo). Os dois têm o mesmo frame 0: use o `base` como camada de baixo, ou o próprio `midia` cortado igual.
- Bordas: `--erodir 1` tira halo claro, `--dilatar 2` engrossa (contorno), `--suavizar 1` amacia, `--tmix 3` tira pisca da máscara.
- Limite de resolução: o modelo roda em `--lado 960`; a máscara é esticada ao tamanho do base (`--lado-saida 1920`).
- `--formato mov` = ProRes 4444 (troca com editor externo; 79 MB para 4 s contra 0,8 MB do WebM). Para o Remotion use WebM.
- WebM com alpha: `ffprobe` mostra `yuv420p` + tag `alpha_mode=1` (normal). Para LER alpha no ffmpeg force `-c:v libvpx-vp9` antes do `-i`. Safari não toca; render no Lambda pisca nas emendas (renderize local).
- Conferir: `ffmpeg -f lavfi -i color=c=0x00b140:s=1080x1920 -c:v libvpx-vp9 -i recorte.webm -filter_complex "[0][1]overlay=shortest=1" -ss 0.5 -frames:v 1 chk.png` e olhe a imagem (halo, buraco no cabelo, legenda recortada).
- Memória 16 GB: não suba `--lado`; clipe de 4K vira 1920 antes.

## Chroma key (`ffx.py chroma`)

Fundo verde/azul real e iluminado: chroma é melhor e mais barato que IA (determinístico, sem tremida). `--cor auto` mede a mediana dos 4 cantos (cantos com pessoa estragam: passe `--cor 00b140`). `--similaridade` 0,08–0,2 (sobe = tira mais), `--mistura` = suavidade. `--despill` alto esmaece dourado, metal polido e pele (o objeto brilhante fica amarelado): comece em 0,3 e compare a cor. API equivalente: `bria/video/background-removal/green-screen-despill` (US$ 0,05/s).

## Camadas no Remotion (componentes em `src/vfx/`)

Todos recebem `{plano, children}`; children = o plano já renderizado. Alpha entra por `<Video>` de `@remotion/media` (detecta sozinho).

| `vfx` do plano | componente | efeito |
|---|---|---|
| `recorte-pessoa` | `RecortePessoa` | pessoa em camada própria; opcional `contorno`, `sombra`, `fundo` |
| `texto-atras` | `TextoAtras` | fundo → texto → pessoa. Usa o `TextBehind` e o `StaggerText` da video-motion. Texto = prop `texto` ou `texto_tela` |
| `troca-fundo` | `TrocaFundo` | pessoa sobre imagem/vídeo (caminho do contrato) ou cor/gradiente do `TEMA` |
| `sticker` | `Sticker` | contorno grosso (SVG `feMorphology`, uniforme) + sombra sobre fundo chapado |

- Troca de fundo + texto atrás juntos: `["troca-fundo", "texto-atras"]` nessa ordem (o texto entra entre o fundo novo e a pessoa).
- Se o plano tem `texto_tela` e `texto-atras`, o `TextoTela` genérico da montagem duplicaria o texto: a montagem deve pular o dele.
- Blur de fundo: desfoque só na camada de baixo e com raio moderado (halo na borda da pessoa).
- Contorno/glow de sticker: `contorno={{cor, largura}}` (largura 6–12 px em 1080). Cor sempre do `TEMA`.
- Recorte parcial no tempo: componha com `<Sequence>`; o WebM precisa começar no mesmo frame do vídeo de baixo.

## `@remotion/video-matting` (motor `remotion`)

Roda em Node com WebGPU (sem navegador); não roda em serverless nem Safari. Exige versões EXATAS iguais (mediabunny duplicado dá "primary video track cannot be decoded"): no `remotion/`, `npm i --save-exact @remotion/video-matting@<versão do remotion> @huggingface/transformers@4.2.0 mediabunny@1.66.0 @mediabunny/server@1.66.0`. O `matte.py` confere o `package.json` e imprime o comando que falta. Modelos: `modnet` (pessoa, padrão, 26 MB) e `ben2-base` (geral, 219 MB).
