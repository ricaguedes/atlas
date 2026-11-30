# Profundidade, parallax, remoção de objeto e pós (slow-mo, upscale, estabilização)

Preços das APIs: `licencas-apis.md`.

## Profundidade (`profundidade.py`)

Depth Anything V2 **Small** (Apache-2.0; Base/Large NC, bloqueados). Mapa cinza 8 bits, perto = claro, relativo. ~0,3 s/quadro em 540x960 (MPS); 1ª chamada ~5 s. Vídeo: normalização única no clipe + `--tmix 3`; sai `.mp4` cinza no mesmo fps. Alternativas: Video-Depth-Anything Small (estável no tempo), Depth Anything 3 Small/Base, API `fal-ai/depth-anything-video` (confirme o modelo por trás: Large é NC).

## Parallax 2.5D de foto (`Parallax`)

`profundidade.py foto.jpg --projeto . --plano p06`, depois `vfx: ["parallax"]` com `midia` = a foto. Malha de 160 segmentos (`relevo` 0,16), câmera com `amplitude` 0,04 e `movimento` drift|dolly|orbita. Acima de ~0,06 as bordas esticam (furo): preencha com LaMa (Apache) ou `cv2.inpaint`, ou reduza. Em vídeo use foco/névoa, ou fatie 3–5 camadas por limiar do mapa com `translateX` proporcional.

## Foco seletivo e névoa (`profundidade.py --efeito foco|nevoa`)

Gera novo clipe/foto em `gerado/vfx/`. Foco: `--foco 0..1` (1 = mais perto nítido), `--desfoque` sigma, `--forca` contraste da máscara. Névoa: `--cor` hex e `--forca`. Rack focus sem profundidade: `RackFocus` da video-motion.

## Remover objeto

Local é fraco (ProPainter/MiniMax-Remover NC; DiffuEraser pede ~30 GB).
- **Logo fixa pequena:** `ffx.py delogo --retangulo x y w h` (grátis).
- **Objeto em movimento (API):** máscara SAM 2 (`sam2.py`, 2–3 cliques) ou `fal-ai/sam-3/video` (texto) → dilate 8–20 px (apertada deixa contorno fantasma) → `fal_run.py bria/bria_video_eraser/erase/mask` (≤ 5 s) ou `fal-ai/void-video-inpainting` (tira sombra e reflexo). Trechos de ≤ 5 s emendados com `<Sequence>`; `--definir-midia`.
- Foto: LaMa (por quadro em vídeo pisca).

## Câmera lenta (`slowmo.py`)

RIFE ncnn-vulkan (MIT; `vfx_doctor.py --instalar rife`, 830 MB de download, 45 MB em disco): 30 → 60 quadros 1080x1920 em ~11 s. `--motor ffmpeg` = `minterpolate` (sem instalar, mais artefato). `--fator 2|3|4`. Sai vídeo mais LONGO no mesmo fps: ajuste `duracao_s_estimada`. `playbackRate` baixo no Remotion só repete quadro. API: `fal-ai/rife/video`, Replicate `google-research/frame-interpolation`.

## Upscale (`upscale.py`, `ffx.py nitidez`)

Real-ESRGAN x4plus/x2plus via `spandrel` (BSD-3): ladrilhos de 384 px, ~4–11 s/quadro (MPS) → 10 s de vídeo = 20–50 min; recusa > 90 quadros sem `--forcar`. Clipe longo: `fal-ai/seedvr/upscale/video` (≈ US$ 0,25 por 1080p×121 quadros) ou `fal-ai/topaz/upscale/video` (até 1080p). Sem IA: `ffx.py nitidez` (lanczos + unsharp, 1,6 s/60 quadros). Real-ESRGAN inventa textura (cuidado com rosto); rosto: GFPGAN (CodeFormer é NC).

## Estabilização, ruído, flicker, cor

- `ffx.py estabilizar`: `vidstab` 2 passes (`ffmpeg-full`) ou `deshake` nativo (mais fraco, 1,4 s). Corta/zoom leve nas bordas: avise. Giroscópio: Gyroflow (GPL-3).
- Denoise: `hqdn3d=4:3:6:4.5` (rápido), `nlmeans` (lento). Flicker de exposição: `deflicker=mode=pm:size=10`; de máscara: `--tmix`.
- Cor entre clipes: `lut3d=arquivo.cube` ou `Graded`/`Finishing` da video-motion (grade única no fim). IC-Light em vídeo pisca.
- Troca de céu (não testado): `fal-ai/sam-3/video` com `prompt: "sky"` → alpha → céu novo por baixo + igualar cor.
- ffmpeg do brew tem `colorspace`, não tem `zscale`/`libvidstab`/`libplacebo`.

## Partículas e simulação sem IA

Não é desta skill: `video-motion` (`@remotion/noise`, `@remotion/motion-blur`, `@remotion/light-leaks`, `@remotion/paths`) e `video-3d`.
