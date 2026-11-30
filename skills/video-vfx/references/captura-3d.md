# Captura 3D de objeto (fotos, vídeo ou uma foto só)

## Antes: vale a pena?

Objeto **brilhante ou transparente** (metal polido, pedra, vidro, espelho) sai com geometria derretida: use o próprio vídeo com recorte (`matte.py`), ou o 3D só como silhueta / com material PBR manual. Peça fosca (cerâmica, calçado, caixa, embalagem) funciona bem.

## Rotas

| rota | entrada | onde roda | saída | custo |
|---|---|---|---|---|
| Apple Object Capture | 20–100 fotos ou vídeo em volta | Mac | OBJ → GLB | grátis |
| COLMAP + Brush (splat) | vídeo com paralaxe | Mac/Windows | `.ply` (não é malha) | grátis |
| image-to-3D por API | **1 foto** | fal/Replicate | GLB | US$ 0,02–0,80 |
| TRELLIS.2 local | 1 foto | MLX em 16 GB ~21 min/objeto; MPS estoura (~18 GB) | GLB | só com tempo de sobra |

## Object Capture (`captura3d.py objcapture`)

`captura3d.py objcapture brutos/video/giro.mp4#0-12 --fps 3 --detalhe reduced --projeto . --plano p06`, depois `captura3d.py glb gerado/vfx/p06_objeto_v01.obj --projeto . --plano p06 [--otimizar]`.
- Detalhe: `preview` (teste: 25 quadros em ~8 s), `reduced` (padrão), `medium`, `full`, `raw`. Vídeo = `--ordem sequential`; fotos soltas = `unordered`.
- Volta completa, objeto fosco em fundo liso sem sombra móvel, 20+ quadros nítidos. Pouca sobreposição = "não gerou o modelo"; órbita incompleta = malha parcial.
- `--formato obj` → GLB com `obj2gltf` (npx, Apache-2.0, validado). `.usdz` com `usd2gltf` **falha** nas texturas (erro de UV).
- `--otimizar` = `gltf-transform optimize` (meshopt + WebP, 3–10× menor). GLB vai para `elenco/modelos/` da video-3d; o script escreve a linha em `licencas.md`.
- Olhe sempre um still do GLB (`useLoader(GLTFLoader)` num `ThreeCanvas`) antes de usar.

## Gaussian splat (`captura3d.py brush`)

COLMAP + Brush v0.3.0 (`vfx_doctor.py --instalar brush`): `--passos 15000`, resolução 1080, exige paralaxe. `.ply` grande → `.spz` e Spark (`@sparkjsdev/spark`, MIT, three ≥ r180). **Não testado** (só `--help`); no Remotion a ordenação dos splats é assíncrona: `delayRender` a cada frame. Alternativas: msplat (Apache, Metal); nerfstudio/gsplat só CUDA; OpenSplat é AGPL (evitar).

## Foto → 3D por API

`fal_run.py fal-ai/trellis-2 -e image_url=brutos/imagem/produto.png --projeto . --plano p06 --sufixo objeto3d --simular`.

| modelo (fal, 30/11/2026) | US$/objeto | nota |
|---|---|---|
| `fal-ai/trellis-2` | 0,25 (512p) / 0,30 (1024p) / 0,35 (1536p) | MIT, melhor padrão |
| `fal-ai/trellis` | 0,02 | qualidade menor, bom rascunho |
| `tripo3d/tripo/v2.5/image-to-3d` | 0,20 sem textura / 0,30 / 0,40 HD | |
| `fal-ai/hunyuan3d/v2` | 0,16 | licença Tencent: não vale em UE/UK/Coreia; Brasil ok |
| `fal-ai/meshy/v6/image-to-3d`, `fal-ai/hyper3d/rodin/v2` | 0,80 / 0,40 | |
| Replicate `firtoz/trellis`, `ndreca/hunyuan3d-2` | ~0,04 | via `replicate_run.py` |

Foto de entrada: objeto inteiro, fundo liso (`matte.py --motor birefnet`), luz difusa, 1024+ px. Nomes de parâmetro (`image_url`, `images`…): confira na página do modelo antes da chamada real.

## GLB no Remotion

`useLoader(GLTFLoader, staticFile(...))` dentro de `ThreeCanvas` (`MatchMove` faz isso). Metal: `MeshPhysicalMaterial` `metalness=1`, `roughness` baixo e HDRI (gire o **HDRI**, não a peça), senão fica preto. Normal/rugosidade ruidosos de GLB por IA dão reflexo pontilhado: desligue e use valores fixos. Giro em loop: `2π · frame / durationInFrames`, linear. Animação: `AnimationMixer.setTime(frame/fps)`. Elenco e licenças: `<skills>/video-3d`.
