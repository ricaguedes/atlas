# Licenças, APIs pagas, custo e instalação

Leia antes de usar qualquer modelo novo, antes de gastar com fal/Replicate e para instalar o que falta. Conferido em 30/11/2026.

## Regra de licença

Assuma **uso comercial** (vídeo de marca, anúncio). Modelo não comercial (NC) fica BLOQUEADO: os scripts saem com erro 4 e mostram a alternativa. Só libere (`--pesquisa`) se o usuário pedir explicitamente e for uso pessoal; avise que não entra em vídeo de marca. A lista que os scripts leem é `scripts/licencas.json` (`vfx_doctor.py --licencas` imprime). Nome de modelo fora das listas: confira a licença no repositório/HF e diga ao usuário.

| ferramenta / peso | licença | uso comercial |
|---|---|---|
| RVM | GPL-3.0 (código e pesos) | sim como ferramenta; a saída não vira GPL; não embutir no produto distribuído |
| BiRefNet, BEN2-base, rembg (u2net) | MIT / Apache | sim |
| MODNet (Remotion) | Apache-2.0 | sim |
| **MatAnyone 1/2** | S-Lab non-commercial | **NÃO** |
| **BRIA RMBG-2.0** | CC BY-NC | **NÃO** sem contrato |
| SAM 2/2.1 | Apache-2.0 | sim |
| SAM 3/3.1 | SAM License (Meta) | sim; exige crédito em publicação, proíbe engenharia reversa |
| OpenCV (CSRT), MediaPipe | Apache-2.0 | sim |
| **CoTracker3** | CC BY-NC 4.0 | **NÃO** → CSRT, SAM 2, TAPNet |
| COLMAP / GLOMAP | BSD-3 | sim |
| **DUSt3R / MASt3R** | CC BY-NC-SA 4.0 | **NÃO** |
| VGGT | 1B original CC BY-NC; `VGGT-1B-Commercial` licença Meta | só o Commercial |
| MapAnything | Apache-2.0 | sim |
| Depth Anything V2 | Small Apache; **Base/Large CC BY-NC** | só Small |
| Depth Anything 3 | Small/Base Apache; **Large/Giant NC** | só Small/Base |
| **Depth Pro (Apple)** | pesquisa | **NÃO** |
| Apple Vision / Object Capture | API do sistema | sim |
| Brush, gsplat, nerfstudio, msplat | Apache-2.0 | sim |
| **OpenSplat** | AGPL-3.0 | cuidado (copyleft de rede) |
| Spark, GaussianSplats3D | MIT | sim |
| TRELLIS / TRELLIS.2, TripoSR | MIT | sim |
| Stable Fast 3D | Stability Community | grátis até US$ 1 mi/ano de receita |
| Hunyuan3D 2.x | Tencent Community | não vale em UE, Reino Unido e Coreia do Sul |
| **ProPainter**, **MiniMax-Remover** | S-Lab NC / CC BY-NC | **NÃO** |
| LaMa, DiffuEraser (usa ProPainter de prior) | Apache | LaMa sim; DiffuEraser duvidoso |
| RIFE, FILM | MIT / Apache | sim |
| Real-ESRGAN (código e pesos), spandrel | BSD-3 / MIT | sim |
| GFPGAN | Apache (código) | sim, com parcimônia |
| **CodeFormer** | S-Lab NC | **NÃO** |
| IC-Light | pesos sem licença clara | cautela |
| ffmpeg-full, vidstab, ComfyUI, Gyroflow, Blender | GPL | ferramenta de linha de comando: ok; não embutir |
| fal.ai / Replicate | "Commercial use" por modelo | o serviço assume; cheque o modelo por trás |

Toda saída gerada entra em `<projeto>/licencas.md` (os scripts escrevem a linha).

## Fluxo de custo (decisão do dono: aprova uma vez, junto com o roteiro)

1. Ao planejar, para cada passo pago rode o script com `--simular`: calcula `quantidade × preço` (segundos do clipe, megapixels, por objeto), grava item `real: false` em `plano/custo.json` e cria um arquivo placeholder com `.json` `"simulado": true`. Mostre o `custo.json` ao usuário **com o roteiro**.
2. Depois do OK do roteiro, rode o mesmo comando sem `--simular`. Não peça confirmação de novo. O script recusa se não houver estimativa prévia (use `--sem-estimativa` só se o usuário aprovou o gasto no chat).
3. Cada execução real grava item `real: true`. Se `total_real` passar de **1,5×** `total_estimado`, o script PARA (erro 3): pergunte ao usuário; se aprovar, `--ok-excedente`.
4. Mesma entrada = reaproveita o arquivo (hash no `.json`): não paga de novo. Entrada nova = `vNN+1`.
5. A `video-revisao` reprova entrega com arquivo `simulado`. Troque pelo real antes.
6. Chaves só em variável de ambiente: `FAL_KEY`, `REPLICATE_API_TOKEN`. Sem chave, tudo pago roda só com `--simular` e o final diz o que ficaria melhor com a chave.
7. Preços (USD) estão em `scripts/precos.json` (`fal_run.py --listar`). Reconfira antes de gastar: `curl -sL https://fal.ai/models/<id>/llms.txt | grep -A2 "## Pricing"`. Modelo fora da tabela: `--preco-unit` e `--unidade`.
8. Os nomes dos parâmetros de cada modelo (`video_url`, `image_url`, `output_container_and_codec`…) vêm da página do modelo; o script não os valida. Chamadas reais aos serviços **não foram testadas** (sem chave); o fluxo foi validado contra um servidor falso local (fila, upload, download, custo, parada em 1,5×).

## Tabela de preços usada (fal, 30/11/2026)

| uso | modelo | preço |
|---|---|---|
| recorte | `bria/video/background-removal/v3` | US$ 0,05/s (webm_vp9, mov_proresks…) |
| recorte | `veed/video-background-removal` | US$ 0,0225 / 30 quadros |
| tirar chroma + despill | `bria/video/background-removal/green-screen-despill` | US$ 0,05/s |
| segmentar por texto | `fal-ai/sam-3/video` | US$ 0,005 / 16 quadros |
| remover objeto | `bria/bria_video_eraser/erase/mask` | US$ 0,14/s, ≤ 5 s |
| remover objeto + sombra | `fal-ai/void-video-inpainting` | US$ 0,05/vídeo |
| foto → 3D | `fal-ai/trellis-2` | US$ 0,25–0,35 |
| upscale | `fal-ai/seedvr/upscale/video`, `fal-ai/topaz/upscale/video` | US$ 0,001/MP; US$ 0,02/s |
| profundidade | `fal-ai/depth-anything-video` | US$ 0,04/s |
Replicate: `arielreplicate/robust_video_matting` ~US$ 0,009/run, `meta/sam-2-video` ~0,03, `firtoz/trellis` ~0,04.

## Instalação (mac / Windows)

Rode `python3 <skills>/video-vfx/scripts/vfx_doctor.py` (Windows: `python`): lista o que existe e o comando do que falta.

| item | mac | Windows |
|---|---|---|
| ambiente Python isolado (torch, opencv, mediapipe, spandrel) | `vfx_doctor.py --instalar py` (uv; ~3 GB em `~/.cache/estudio/vfx-venv`, fora da skill) | igual; com NVIDIA, depois `uv pip install torch --index-url https://download.pytorch.org/whl/cu124` |
| uv | `brew install uv` | `winget install astral-sh.uv` |
| ffmpeg | `brew install ffmpeg` | `winget install Gyan.FFmpeg` |
| ffmpeg-full (vidstab) | `brew install ffmpeg-full` (fica em `/opt/homebrew/opt/ffmpeg-full/bin`) | build "full" do gyan.dev |
| COLMAP | `brew install colmap` (só CPU) | binário em github.com/colmap/colmap/releases |
| Swift (Vision, Object Capture) | `xcode-select --install` | não existe: use `--motor rvm`, COLMAP/Brush ou API |
| RIFE / Brush | `vfx_doctor.py --instalar rife` / `brush` | igual (zip do Windows) |
| node 22+ | `brew install node` | `winget install OpenJS.NodeJS.LTS` |

Windows inteiro foi só documentado, **não testado** (RVM em CUDA/CPU, Brush `.zip`, COLMAP binário, ffmpeg gyan).
O instalador cria `~/.cache/estudio/{vfx-venv,vfx-bin,vfx-modelos}`; apagar a pasta limpa tudo.

## Outros caminhos que existem (não usados por padrão)

MCP do fal (`claude mcp add --transport http --scope user fal https://mcp.fal.ai/mcp-relay`), `replicate-mcp`, `comfy-cli`/`Comfy-Org/comfy-mcp` (só vale se o usuário já tem workflows ComfyUI), `fal-ai-community/skills` (MIT; `video-compositing`). O caminho padrão aqui são os scripts + HTTP puro, sem MCP.
