---
name: video-vfx
description: 'Etapa do pacote `video`. Efeitos visuais de vídeo, local ou por API (fal/Replicate): recorte de pessoa com alpha, texto atrás da pessoa, troca de fundo, chroma key, rastreamento de objeto/rosto, match-move, captura 3D de objeto, profundidade e parallax, remover objeto, câmera lenta, upscale, estabilizar. Use para "tirar o fundo do vídeo", "texto atrás", "rastrear", "objeto 3D", "slow motion". Also: remove video background, rotoscoping, tracking, depth, inpainting, VFX.'
---

# video-vfx — efeitos visuais por script

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Prepara arquivos (recorte com alpha, máscaras, JSON de track/câmera, GLB, vídeo tratado) em `gerado/vfx/` e os componentes Remotion que os usam. Roda entre `video-editar` e `video-motion`, ou sozinha (caminho `vfx`). Pastas e JSON: `<skills>/video/references/contratos.md`. Scripts em `<skills>/video-vfx/scripts/`, componentes em `assets/`, detalhes em `references/`.

## Regras críticas

1. Primeiro `python3 <skills>/video-vfx/scripts/vfx_doctor.py`: mostra o que está instalado, quais técnicas ficam disponíveis e como instalar o que falta (mac e Windows). Ambiente Python isolado: `vfx_doctor.py --instalar py` (fora da skill, ~3 GB, só se faltar).
2. **Local primeiro; API só quando o local é fraco ou não existe** (remoção de objeto em vídeo, foto→3D, qualidade de estúdio sem GPU).
3. **Licença:** modelo não comercial é BLOQUEADO (erro 4). Só `--pesquisa`, e só se o usuário pedir explicitamente para uso pessoal. Tabela: `references/licencas-apis.md`.
4. **Pago:** `--simular` em todo script pago; a estimativa entra em `plano/custo.json` (`real: false`) e o usuário aprova junto com o roteiro. Depois do OK, rode sem `--simular` sem pedir de novo; **pare se o gasto real passar de 1,5×** o estimado (o script já para). Chave só em variável de ambiente.
5. Nunca altere o bruto. Saída = `gerado/vfx/<plano>_<tipo>_vNN.<ext>` + `.json` ao lado (hash, ferramenta, `simulado`). Mesma entrada reaproveita; entrada nova ganha `vNN+1`. Arquivo `simulado: true` não entra na entrega.
6. Recorte o material **limpo** (sem legenda/logo queimados). Trabalhe sempre num trecho (`arquivo#ini-fim`, igual ao `midia` do shotlist), nunca no clipe todo.
7. Medir antes de prometer: teste 10 quadros e extrapole (modelo por quadro em CPU leva minutos). Mac 16 GB: lado de trabalho ≤ 960.
8. Validar olhando: still com recorte sobre cor chapada, `--prever` do track, still do Remotion; `ffprobe` da saída. Edição final só em Remotion (ffmpeg só gera insumos).
9. Comando pesado (modelo, COLMAP, render) entra na fila de comandos pesados do ambiente, se houver. Cada script tem `--help`.

## Fluxo

1. **Entender** o efeito pedido e escolher na tabela abaixo. Plano com efeito ganha em `shotlist.json` o campo `vfx` (tokens da seção Componentes) e `midia` com o trecho (`brutos/video/x.mp4#4.0-6.5`).
2. **Doctor**, depois (se pago) `--simular` para o custo ir ao roteiro.
3. **Gerar** com o script. Idempotente: pode repetir.
4. **Conferir** a saída (regra 8). Corrija parâmetros (`--dilatar`, `--tmix`, `--fps`…) e gere nova versão.
5. **Entregar à montagem:** saída que **substitui o clipe** (`estabilizar`, `slowmo`, `upscale`, `delogo`, remoção por API) vai em `midia` com `--definir-midia`; saída que é **camada** (recorte, profundidade, track, câmera, GLB) fica no manifesto `gerado/vfx/manifesto.json`, que os componentes leem pelo `plano.id`. Atualize `projeto.md`.
6. Licença de cada saída vai sozinha para `licencas.md`; custo real para `custo.json`.

## Técnica → ferramenta → saída → Remotion

| técnica | local (padrão) | API | saída | Remotion (`vfx`) |
|---|---|---|---|---|
| recorte de pessoa | `matte.py` motor `rvm`; `apple` (Swift, mac); `remotion` (@remotion/video-matting) | `fal-bria` (US$ 0,05/s) | `_recorte` WebM alpha (+ `_base`, `_mascara`) | `recorte-pessoa` |
| texto atrás da pessoa | recorte + `TextoAtras` | — | — | `texto-atras` |
| troca de fundo / sticker | recorte + `TrocaFundo`/`Sticker` (contorno) | — | — | `troca-fundo`, `sticker` |
| objeto/produto isolado | `matte.py --motor birefnet`; `sam2.py` (clique) | `fal-ai/sam-3/video` | máscara / alpha | camada |
| chroma key | `ffx.py chroma` (amostra a cor) | green-screen-despill | WebM/ProRes alpha | camada |
| ponto/objeto que se move | `track_caixa.py` (CSRT) | — | `_track-<alvo>` JSON | `track:<alvo>` |
| rosto / pose / mão | `track_rosto.py` (MediaPipe) | — | `_track-rosto` JSON | `track:rosto` |
| 16:9 → 9:16 por rosto | `reenquadrar.py` | — | `_reenquadro` JSON | `reenquadro-rosto` |
| match-move (câmera 3D) | `colmap_camera.py` (exige paralaxe) | — | `_camera` JSON | `match-move` |
| captura 3D por fotos/vídeo | `captura3d.py objcapture` (mac) → `glb`; `brush` (splat) | foto→3D: `fal_run.py fal-ai/trellis-2` | GLB para a video-3d | `match-move` ou video-3d |
| profundidade, foco, névoa | `profundidade.py` (Depth Anything V2 Small) | `fal-ai/depth-anything-video` | PNG/MP4 cinza, clipe tratado | `parallax` (foto) |
| remover objeto | `ffx.py delogo` (marca fixa) | Bria Eraser, VOID (máscara via `sam2.py`) | clipe → `midia` | — |
| câmera lenta | `slowmo.py` (RIFE; `--motor ffmpeg` sem instalar) | `fal-ai/rife/video` | clipe → `midia` | — |
| upscale | `upscale.py` (Real-ESRGAN, ≤ 90 quadros); `ffx.py nitidez` | SeedVR, Topaz | clipe/foto → `midia` | — |
| estabilizar | `ffx.py estabilizar` (vidstab ou deshake) | — | clipe → `midia` | — |

Genéricos pagos: `fal_run.py` e `replicate_run.py` (`--listar` mostra modelos, preço, licença). Entrada `-e chave=arquivo|url`, parâmetros `-p chave=valor`.

## Exemplo mínimo (recorte + texto atrás)

```bash
python3 <skills>/video-vfx/scripts/matte.py brutos/video/a.mp4#4.0-6.5 --projeto . --plano p03 --fps 30 --mascara
# olhe o still sobre cor chapada (references/recorte-alpha.md), depois no shotlist: "vfx": ["texto-atras"], "texto_tela": "…"
```

## Componentes (`assets/`, copiados para `remotion/src/vfx/` pelo `criar_projeto.py`)

`index.ts` exporta cada efeito em PascalCase do nome do `vfx` (`texto-atras` → `TextoAtras`); todos recebem `{plano, children}` (children = o plano renderizado) e usam `../tema` e `../motion`.

| arquivo | exporta |
|---|---|
| `vfx.ts` | `useVfx`, `useVfxJson`, `useJson`, `PlanoVfx`, `cover`, `suavizar` (lê o manifesto `gerado/vfx/manifesto.json`; erro claro se faltar arquivo; segura o render até o JSON chegar) |
| `Recorte.tsx` | `RecortePessoa`, `TextoAtras`, `TrocaFundo`, `Sticker`, `Pessoa` |
| `Track.tsx` | `Track` (gráfico colado em caixa, rosto, pose ou mão; âncora, offset, rotação) |
| `Parallax.tsx` | `Parallax` (foto + profundidade, câmera em função do frame) |
| `MatchMove.tsx` | `MatchMove` (GLB com a câmera do COLMAP) |
| `ReenquadroRosto.tsx` | `ReenquadroRosto` (janela 9:16 que segue `centerX`) |

Vídeos entram mudos (o som é só `audio/mix.wav`). Sem `useFrame`, sem `Math.random()`. Dependências: as do `criar_projeto.py` (`@remotion/media`, `@remotion/three`, `three`, `@react-three/fiber`; `@remotion/video-matting` só para o motor `remotion`). Testado no Remotion 4.0.548.
Tokens do `vfx`: os da coluna Remotion acima; slow-mo, upscale, estabilizar e foco só geram arquivo e não têm token. Os scripts avisam token desconhecido do plano. Texto atrás e troca de fundo podem juntar: `["troca-fundo", "texto-atras"]`.

## Quando ler cada reference

- `references/recorte-alpha.md`: escolher motor de recorte, receita de alpha, chroma, camadas, sticker, `@remotion/video-matting`.
- `references/tracking-camera.md`: track, rosto, reenquadro 9:16, COLMAP → câmera, `Track`/`MatchMove`.
- `references/captura-3d.md`: Object Capture, splat, foto→3D por API, GLB na video-3d, objetos brilhantes.
- `references/profundidade-pos.md`: profundidade, parallax, foco/névoa, remoção, slow-mo, upscale, estabilização.
- `references/licencas-apis.md`: licenças, preços, fluxo de custo, instalação mac/Windows.

## Armadilhas

- Licença NC (MatAnyone, CoTracker3, Depth Pro, DA Base/Large, ProPainter, MiniMax, CodeFormer, RMBG-2, DUSt3R): bloqueados.
- Legenda/logo queimado no bruto vira parte do recorte: recorte o limpo e legende depois.
- WebM alpha: `libvpx-vp9 -pix_fmt yuva420p -auto-alt-ref 0`; para ler alpha no ffmpeg force `-c:v libvpx-vp9`; `ffprobe` mostra `yuv420p` (normal). Safari e render no Lambda não servem.
- Match-move exige paralaxe; zoom óptico e câmera parada não resolvem. Valide com still do objeto sobre o vídeo.
- Memória 16 GB/MPS: lado ≤ 960, fp16 instável, SAM 3/VGGT dependem de CUDA. rembg/BiRefNet em CPU ≈ 1 min/quadro.
- ffmpeg padrão do brew não tem `vidstab`/`zscale`/`libplacebo` (`ffmpeg-full`); `maskedmerge` exige `format=gbrp`; fonte `color=` sem `d=` não termina.
- Binário pronto envelhece: `realesrgan-ncnn-vulkan` de macOS dá segfault; use `upscale.py` (spandrel).
- `@remotion/video-matting` exige versões exatas de mediabunny/transformers e WebGPU; não roda em serverless.
- Objeto brilhante/transparente (metal polido, pedra, vidro) quebra fotogrametria e image-to-3D: prefira vídeo + recorte.
- Vídeo com `simulado: true` ou sem estimativa de custo não segue para a entrega.
