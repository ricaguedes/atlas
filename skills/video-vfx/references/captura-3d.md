# Captura 3D de objeto (fotos, vídeo ou uma foto só)

Leia quando o pedido for "escanear/virar 3D", "objeto 3D a partir de fotos" ou "foto → modelo 3D" para a video-3d.

## Antes: vale a pena?

Objeto **brilhante ou transparente** (metal polido, pedra, vidro, espelho) quebra fotogrametria e image-to-3D (geometria derretida). Para vídeo de produto brilhante real, o melhor é o próprio vídeo com recorte (`matte.py`), não refazer em 3D. Use 3D só como silhueta, ou com material PBR manual por cima da forma. Peça fosca, cerâmica, calçado, caixa, embalagem: funciona bem.

## Rotas

| rota | entrada | onde roda | saída | custo |
|---|---|---|---|---|
| Apple Object Capture | 20–100 fotos ou vídeo girando em volta | Mac (GPU Apple) | pasta OBJ → GLB | grátis |
| COLMAP + Brush (Gaussian splat) | vídeo com paralaxe | Mac/Windows | `.ply` (splat, não é malha) | grátis |
| image-to-3D por API | **1 foto** | fal/Replicate | GLB | US$ 0,02–0,80 |
| TRELLIS.2 local | 1 foto | MLX em 16 GB ~21 min/objeto; MPS estoura (~18 GB) | GLB | só com tempo de sobra |

## Object Capture (`captura3d.py objcapture`)

`captura3d.py objcapture brutos/video/giro.mp4#0-12 --fps 3 --detalhe reduced --projeto . --plano p06`, depois `captura3d.py glb gerado/vfx/p06_objeto_v01.obj --projeto . --plano p06 [--otimizar]`.
- Detalhe: `preview` (teste rápido: 25 quadros em ~8 s), `reduced` (padrão, bom para vídeo), `medium`, `full`, `raw`. Vídeo = `--ordem sequential`; fotos soltas = `unordered`.
- Filme dando a volta completa, objeto fosco sobre fundo liso e sem sombra móvel, 20+ quadros nítidos. Poucas fotos ou pouca sobreposição = "não gerou o modelo".
- Saída `--formato obj` (pasta com .obj/.mtl/textura) converte para GLB com `obj2gltf` (npx, Apache-2.0): validado. O `.usdz` com `usd2gltf` **falha** nas texturas do Object Capture (erro de UV); use obj.
- `--otimizar` roda `gltf-transform optimize` (meshopt + WebP): 3–10× menor. GLB pronto para `elenco/modelos/` da video-3d; registre a licença em `licencas.md` (o script já escreve a linha; foto do próprio usuário = sem restrição).
- Validação: a malha de teste saiu parcial porque o vídeo não era uma órbita completa. Olhe sempre um still do GLB (`useLoader(GLTFLoader)` num `ThreeCanvas`) antes de usar.

## Gaussian splat (`captura3d.py brush`)

Roda COLMAP e depois o Brush v0.3.0 (Rust/WebGPU; binário arm64/Windows/Linux via `vfx_doctor.py --instalar brush`): `--passos 15000`, resolução 1080. Precisa de paralaxe como o match-move. Resultado `.ply` grande: converta para `.spz` e carregue com Spark (`@sparkjsdev/spark`, MIT, exige three ≥ r180). **Não testado aqui** (só `--help`); no Remotion a ordenação dos splats é assíncrona: espere ficar pronto (`delayRender`) a cada frame. Alternativas: msplat (Apache, Metal), nerfstudio/gsplat só com CUDA, OpenSplat é AGPL (evitar).

## Foto → 3D por API

Orçamento primeiro (`--simular` grava a estimativa em `custo.json`):
`fal_run.py fal-ai/trellis-2 -e image_url=brutos/imagem/produto.png --projeto . --plano p06 --sufixo objeto3d --simular`.

| modelo (fal) | US$/objeto | nota |
|---|---|---|
| `fal-ai/trellis-2` | 0,25 (512p) / 0,30 (1024p) / 0,35 (1536p) | MIT, melhor padrão |
| `fal-ai/trellis` | 0,02 | qualidade menor, bom rascunho |
| `tripo3d/tripo/v2.5/image-to-3d` | 0,20 sem textura / 0,30 / 0,40 HD | |
| `fal-ai/hunyuan3d/v2` | 0,16 | licença Tencent: não vale em UE/UK/Coreia; Brasil ok |
| `fal-ai/meshy/v6/image-to-3d`, `fal-ai/hyper3d/rodin/v2` | 0,80 / 0,40 | |
| Replicate `firtoz/trellis`, `ndreca/hunyuan3d-2` | ~0,04 | via `replicate_run.py` |

Foto de entrada: objeto inteiro, fundo liso (recorte antes com `matte.py --motor birefnet` em foto), luz difusa, 1024+ px. Os nomes dos parâmetros de entrada (`image_url`, `images`…) vêm da página do modelo: confira no contrato antes da chamada real.

## GLB no Remotion

`useLoader(GLTFLoader, staticFile(...))` dentro de `ThreeCanvas` com Suspense (`MatchMove` faz isso). Metal: `MeshPhysicalMaterial` com `metalness=1`, `roughness` baixo e ambiente HDRI (gire o **HDRI**, não a peça, para o brilho correr), senão fica preto. Mapas de normal/rugosidade ruidosos de GLB gerado por IA dão reflexo pontilhado: desligue-os e use valores fixos. Giro de produto em loop: `2π · frame / durationInFrames`, linear (o 360° cai no quadro N, que não é renderizado). Animação: `AnimationMixer.setTime(frame/fps)`. Contrato do elenco e licenças: `<skills>/video-3d`.
