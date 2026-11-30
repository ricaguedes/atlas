# Profundidade, parallax, remoção de objeto e pós (slow-mo, upscale, estabilização)

Leia quando o pedido for "foto 3D/parallax", "foco seletivo", "névoa", "tirar objeto", "câmera lenta", "melhorar qualidade", "estabilizar".

## Profundidade (`profundidade.py`)

Depth Anything V2 **Small** (Apache-2.0; Base/Large são NC e bloqueados). Mapa cinza 8 bits, perto = claro, relativo (não é metro). ~0,3 s/quadro em 540x960 (MPS); 1ª chamada ~5 s. Vídeo: normalização única no clipe todo (menos pisca) + `--tmix 3`; sai `.mp4` cinza do mesmo fps. Teste 10 quadros antes de rodar clipe longo. Alternativas: Video-Depth-Anything Small (consistente no tempo), Depth Anything 3 Small/Base, API `fal-ai/depth-anything-video` (US$ 0,04/s; confirme o modelo por trás: Large é NC).

## Parallax 2.5D de foto (`Parallax`)

`profundidade.py foto.jpg --projeto . --plano p06`, depois `vfx: ["parallax"]` com `midia` = a foto. O componente desloca uma malha 160 segmentos pelo mapa (`relevo` 0,16) e move a câmera poucos centímetros (`amplitude` 0,04; `movimento` drift|dolly|orbita). Acima de ~0,06 as bordas de oclusão esticam (furo): preencha com LaMa (Apache) ou `cv2.inpaint` no fundo, ou reduza. Para vídeo, "foto 3D" por quadro não é prático: use foco/névoa abaixo ou fatie 3–5 camadas por limiar do mapa com `translateX` proporcional.

## Foco seletivo e névoa (`profundidade.py --efeito foco|nevoa`)

Resultado é novo clipe/foto em `gerado/vfx/`. Foco: `--foco 0..1` (1 = plano mais perto nítido), `--desfoque` sigma, `--forca` contraste da máscara. Névoa: `--cor` hex e `--forca`. Em ffmpeg o formato `gbrp` é obrigatório no `maskedmerge` (sem ele vira cinza). Foco que se anima (rack focus) sem máscara de profundidade: `RackFocus` da video-motion.

## Remover objeto

Local é fraco: ProPainter e MiniMax-Remover são NC (bloqueados), DiffuEraser pede ~30 GB. Receitas:
- **Marca/logo fixa pequena:** `ffx.py delogo --retangulo x y w h` (grátis, instantâneo).
- **Objeto em movimento (API):** máscara por SAM 2 (`sam2.py` com 2–3 cliques, ou `fal-ai/sam-3/video` por texto) → dilate 8–20 px → `fal_run.py bria/bria_video_eraser/erase/mask` (US$ 0,14/s, até 5 s) ou `fal-ai/void-video-inpainting` (US$ 0,05/vídeo; remove também sombra e reflexo). Divida o clipe em trechos de ≤ 5 s e emende com `<Sequence>`. Máscara apertada deixa contorno fantasma. Saída substitui o clipe: `--definir-midia`.
- Uma foto: LaMa; por quadro em vídeo pisca.

## Câmera lenta (`slowmo.py`)

RIFE ncnn-vulkan (MIT; `vfx_doctor.py --instalar rife`, 830 MB de download, 45 MB em disco): 30 → 60 quadros 1080x1920 em ~11 s. `--motor ffmpeg` = `minterpolate` (sem instalar, mais artefatos com a mão passando na frente). `--fator 2|3|4`. Sai vídeo mais LONGO no mesmo fps: ajuste `duracao_s_estimada` do plano. O Remotion não cria quadros: `playbackRate` baixo sem esta etapa só repete quadro. API: `fal-ai/rife/video`, Replicate `google-research/frame-interpolation`.

## Upscale (`upscale.py`, `ffx.py nitidez`)

Real-ESRGAN x4plus/x2plus via `spandrel` (BSD-3, pesos baixados 1x): ladrilhos de 384 px, ~4–11 s/quadro (MPS) → 10 s de vídeo = 20–50 min. O script recusa mais de 90 quadros sem `--forcar`. Clipe longo: API `fal-ai/seedvr/upscale/video` (US$ 0,001/MP ≈ US$ 0,25 por 1080p×121 quadros) ou `fal-ai/topaz/upscale/video` (US$ 0,02/s até 1080p). Barato sem IA: `ffx.py nitidez` (lanczos + unsharp, 1,6 s/60 quadros). Real-ESRGAN inventa textura: cuidado com rosto. Restauração de rosto: GFPGAN (Apache); CodeFormer é NC.
O binário `realesrgan-ncnn-vulkan` de macOS dá segfault e não traz modelos: não use.

## Estabilização, ruído, flicker, cor

- `ffx.py estabilizar`: `vidstab` 2 passes (precisa `brew install ffmpeg-full`; Windows: build "full" do gyan.dev) ou `deshake` nativo (mais fraco, 1,4 s). Corta/zoom leve nas bordas: avise. Giroscópio: Gyroflow (GPL-3, app).
- Denoise: `hqdn3d=4:3:6:4.5` (rápido), `nlmeans` (lento). Flicker de exposição: `deflicker=mode=pm:size=10`; flicker de máscara: `--tmix`.
- Cor entre clipes: `lut3d=arquivo.cube` ou `Graded`/`Finishing` da video-motion (grade única no fim da cadeia). Relight (IC-Light) não vale em vídeo (pisca).
- Troca de céu: máscara "sky" com SAM 3 por texto (`fal-ai/sam-3/video`, `prompt: "sky"`, US$ 0,005/16 quadros) → alpha → céu novo por baixo + igualar cor no Remotion. Não testado.
- `zscale`, `libvidstab`, `libplacebo` não existem no ffmpeg padrão do brew; `colorspace` existe.

## Partículas e simulação sem IA

Não é desta skill: `video-motion` (`@remotion/noise`, `@remotion/motion-blur`, `@remotion/light-leaks`, `@remotion/paths`) e `video-3d`. Regra: tudo em função do frame, `random(seed)`, simulação com estado pré-calculada num `useMemo`.
