# Licenças, APIs pagas, custo e instalação

Leia antes de usar modelo novo, gastar com fal/Replicate ou instalar o que falta. Conferido em 30/11/2026.

## Regra de licença

Assuma **uso comercial**. Modelo NC fica BLOQUEADO (erro 4, com a alternativa). `--pesquisa` só a pedido explícito e para uso pessoal; avise que não entra em vídeo de marca. Lista lida pelos scripts: `scripts/licencas.json` (`vfx_doctor.py --licencas`). Modelo fora da lista: confira a licença no repositório/HF e diga ao usuário.

| ferramenta / peso | licença | uso comercial |
|---|---|---|
| BiRefNet, BEN2-base, rembg (u2net), MODNet, SAM 2/2.1, OpenCV (CSRT), MediaPipe, COLMAP/GLOMAP, MapAnything, Brush, gsplat, nerfstudio, msplat, Spark, GaussianSplats3D, TRELLIS/TRELLIS.2, TripoSR, LaMa, RIFE, FILM, Real-ESRGAN, spandrel | MIT / Apache / BSD-3 | sim |
| Apple Vision / Object Capture | API do sistema | sim |
| RVM | GPL-3.0 | sim como ferramenta (saída livre); não embutir em produto distribuído |
| ffmpeg-full, vidstab, ComfyUI, Gyroflow, Blender | GPL | ok como ferramenta; não embutir |
| **OpenSplat** | AGPL-3.0 | cuidado (copyleft de rede) |
| SAM 3/3.1 | SAM License (Meta) | sim; crédito em publicação, sem engenharia reversa |
| VGGT | 1B original CC BY-NC; `VGGT-1B-Commercial` Meta | só o Commercial |
| Depth Anything V2 | Small Apache; **Base/Large CC BY-NC** | só Small |
| Depth Anything 3 | Small/Base Apache; **Large/Giant NC** | só Small/Base |
| Stable Fast 3D | Stability Community | grátis até US$ 1 mi/ano de receita |
| Hunyuan3D 2.x | Tencent Community | não vale em UE, Reino Unido e Coreia do Sul |
| DiffuEraser (usa ProPainter de prior) | Apache | duvidoso |
| GFPGAN | Apache (código) | sim, com parcimônia |
| IC-Light | pesos sem licença clara | cautela |
| **MatAnyone 1/2**, **ProPainter**, **CodeFormer** | S-Lab NC | **NÃO** |
| **BRIA RMBG-2.0** | CC BY-NC | **NÃO** sem contrato |
| **CoTracker3** | CC BY-NC 4.0 | **NÃO** → CSRT, SAM 2, TAPNet |
| **DUSt3R / MASt3R** | CC BY-NC-SA 4.0 | **NÃO** |
| **MiniMax-Remover** | CC BY-NC | **NÃO** |
| **Depth Pro (Apple)** | pesquisa | **NÃO** |
| fal.ai / Replicate | "Commercial use" por modelo | cheque o modelo por trás |

Toda saída entra em `<projeto>/licencas.md` (o script escreve a linha).

## Fluxo de custo (decisão do dono: aprova uma vez, junto com o roteiro)

1. Ao planejar, cada passo pago roda com `--simular`: `quantidade × preço` (segundos, megapixels, objetos) vira item `real: false` em `plano/custo.json` + placeholder com `.json` `"simulado": true`. Mostre o `custo.json` **com o roteiro**.
2. Após o OK, mesmo comando sem `--simular`, sem pedir confirmação de novo. Sem estimativa prévia o script recusa (`--sem-estimativa` só se o gasto foi aprovado no chat).
3. Execução real grava `real: true`. `total_real` > **1,5×** `total_estimado` → PARA (erro 3): pergunte; se aprovar, `--ok-excedente`.
4. Mesma entrada (hash no `.json`) não paga de novo; entrada nova = `vNN+1`. A `video-revisao` reprova arquivo `simulado`.
5. Chaves só em variável de ambiente: `FAL_KEY`, `REPLICATE_API_TOKEN`. Sem chave, pago só roda `--simular`; diga no final o que melhoraria com a chave.
6. Preços em `scripts/precos.json` (`fal_run.py --listar`). Reconfira antes de gastar: `curl -sL https://fal.ai/models/<id>/llms.txt | grep -A2 "## Pricing"`. Fora da tabela: `--preco-unit` e `--unidade`.
7. Nomes de parâmetro (`video_url`, `image_url`, `output_container_and_codec`…) vêm da página do modelo; o script não valida. Chamadas reais **não testadas** (sem chave); fluxo validado contra servidor falso local (fila, upload, download, custo, parada em 1,5×).

## Tabela de preços usada (fal, 30/11/2026)

| uso | modelo | preço |
|---|---|---|
| recorte | `bria/video/background-removal/v3` | US$ 0,05/s (webm_vp9, mov_proresks…) |
| recorte | `veed/video-background-removal` | US$ 0,0225 / 30 quadros |
| tirar chroma + despill | `bria/video/background-removal/green-screen-despill` | US$ 0,05/s |
| segmentar por texto | `fal-ai/sam-3/video` | US$ 0,005 / 16 quadros |
| remover objeto | `bria/bria_video_eraser/erase/mask` | US$ 0,14/s, ≤ 5 s |
| remover objeto + sombra | `fal-ai/void-video-inpainting` | US$ 0,05/vídeo |
| upscale | `fal-ai/seedvr/upscale/video`, `fal-ai/topaz/upscale/video` | US$ 0,001/MP; US$ 0,02/s |
| profundidade | `fal-ai/depth-anything-video` | US$ 0,04/s |
Foto → 3D: tabela em `captura-3d.md`. Replicate: `arielreplicate/robust_video_matting` ~US$ 0,009/run, `meta/sam-2-video` ~0,03, `firtoz/trellis` ~0,04.

## Instalação (mac / Windows)

`vfx_doctor.py` (Windows: `python`) lista o que existe e o comando do que falta.

| item | mac | Windows |
|---|---|---|
| venv (torch, opencv, mediapipe, spandrel) | `vfx_doctor.py --instalar py` (uv; ~3 GB em `~/.cache/estudio/vfx-venv`) | igual; com NVIDIA, depois `uv pip install torch --index-url https://download.pytorch.org/whl/cu124` |
| ffmpeg-full (vidstab) | `brew install ffmpeg-full` (em `/opt/homebrew/opt/ffmpeg-full/bin`) | build "full" do gyan.dev |
| COLMAP | `brew install colmap` (só CPU) | binário em github.com/colmap/colmap/releases |
| Swift (Vision, Object Capture) | `xcode-select --install` | não existe: `--motor rvm`, COLMAP/Brush ou API |
| RIFE / Brush | `vfx_doctor.py --instalar rife` / `brush` | igual (zip do Windows) |

uv, ffmpeg e node 22+: brew no mac; no Windows `winget install astral-sh.uv`, `Gyan.FFmpeg`, `OpenJS.NodeJS.LTS`.
Windows: só documentado, **não testado**. O instalador cria `~/.cache/estudio/{vfx-venv,vfx-bin,vfx-modelos}`; apagar a pasta limpa tudo.

## Outros caminhos que existem (não usados por padrão)

Padrão = scripts + HTTP puro. Existem: MCP do fal (`claude mcp add --transport http --scope user fal https://mcp.fal.ai/mcp-relay`), `replicate-mcp`, `comfy-cli`/`Comfy-Org/comfy-mcp` (só se o usuário já tem workflows ComfyUI).
