---
name: video-vfx
description: 'Etapa do pacote `video`. Efeitos visuais de vídeo, local ou por API (fal/Replicate): recorte de pessoa com alpha, texto atrás da pessoa, troca de fundo, chroma key, rastreamento de objeto/rosto, match-move, captura 3D de objeto, profundidade e parallax, remover objeto, câmera lenta, upscale, estabilizar. Use para "tirar o fundo do vídeo", "texto atrás", "rastrear", "objeto 3D", "slow motion". Also: remove video background, rotoscoping, tracking, depth, inpainting, VFX.'
disable-model-invocation: true
---

# video-vfx — efeitos visuais por script

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Gera em `gerado/vfx/` os insumos (alpha, máscara, JSON de track/câmera, GLB, clipe tratado) e os componentes Remotion que os usam. Roda entre `video-editar` e `video-motion`, ou sozinha (caminho `vfx`). Pastas e JSON: `<skills>/video/references/contratos.md`. Scripts em `scripts/` (todos com `--help`), componentes em `assets/`.

## Regras críticas

1. Primeiro `python3 <skills>/video-vfx/scripts/vfx_doctor.py`: o que está instalado, técnicas disponíveis e como instalar o que falta (venv: `--instalar py`, ~3 GB, fora da skill; `--instalar demucs|clap|whisperx` põem no mesmo venv as ferramentas de áudio da `video-audio`).
2. **Local primeiro; API só quando o local é fraco ou não existe** (remoção de objeto em vídeo, foto→3D, qualidade de estúdio sem GPU).
3. **Licença:** modelo não comercial é BLOQUEADO (erro 4); `--pesquisa` só se o usuário pedir explicitamente, para uso pessoal. Tabela: `references/licencas-apis.md`.
4. **Pago:** `--simular` primeiro (estimativa em `plano/custo.json`, aprovada junto com o roteiro); após o OK, rode sem `--simular` sem perguntar de novo; o script **para em 1,5×** o estimado. Chave só em variável de ambiente. Detalhes: `references/licencas-apis.md`.
5. Nunca altere o bruto. Saída = `gerado/vfx/<plano>_<tipo>_vNN.<ext>` + `.json` ao lado (hash, ferramenta, `simulado`). Mesma entrada reaproveita; entrada nova ganha `vNN+1`. `simulado: true` não entra na entrega.
6. Recorte o material **limpo** (legenda/logo queimados viram parte do recorte; legende depois). Trabalhe sempre num trecho (`arquivo#ini-fim`, igual ao `midia` do shotlist).
7. Medir antes de prometer: teste 10 quadros e extrapole. Mac 16 GB: lado de trabalho ≤ 960.
8. Validar olhando (recorte sobre cor chapada, `--prever` do track, still do Remotion) + `ffprobe`. Edição final só no Remotion; ffmpeg só gera insumos.
9. Comando pesado (modelo, COLMAP, render) vai na fila de pesados, se houver.

## Fluxo

1. Escolha a técnica na tabela abaixo. O plano ganha em `shotlist.json` o `vfx` (tokens) e `midia` com o trecho (`brutos/video/x.mp4#4.0-6.5`).
2. Gere (idempotente), confira (regra 8), ajuste (`--dilatar`, `--tmix`, `--fps`…) e gere nova versão.
3. Entregue à montagem: saída que **substitui o clipe** (`estabilizar`, `slowmo`, `upscale`, `delogo`, remoção por API) vai em `midia` com `--definir-midia`; saída que é **camada** (recorte, profundidade, track, câmera, GLB) fica em `gerado/vfx/manifesto.json`, lida pelo `plano.id`. Atualize `projeto.md`. Licença vai sozinha para `licencas.md`; custo real para `custo.json`.

## Técnica → ferramenta → saída → Remotion

| técnica | script local (API: ver references) | saída | `vfx` |
|---|---|---|---|
| recorte de pessoa | `matte.py` (`rvm`; `apple` no mac; `remotion`) | `_recorte` WebM alpha (+ `_base`, `_mascara`) | `recorte-pessoa` |
| texto atrás / troca de fundo / sticker | recorte + componente | — | `texto-atras`, `troca-fundo`, `sticker` |
| objeto/produto isolado | `matte.py --motor birefnet`; `sam2.py` (clique) | máscara / alpha | camada |
| chroma key | `ffx.py chroma` | WebM/ProRes alpha | camada |
| ponto/objeto que se move | `track_caixa.py` (CSRT) | `_track-<alvo>` JSON | `track:<alvo>` |
| rosto / pose / mão | `track_rosto.py` (MediaPipe) | `_track-<modo>` JSON | `track:rosto`; mão: `mao-palma`, `mao-dedos`, `mao-traco` |
| 16:9 → 9:16 por rosto | `reenquadrar.py` | `_reenquadro` JSON | `reenquadro-rosto` |
| match-move | `colmap_camera.py` | `_camera` JSON | `match-move` |
| captura 3D | `captura3d.py objcapture` (mac) → `glb`; `brush` (splat) | GLB | `match-move` ou video-3d |
| profundidade, foco, névoa | `profundidade.py` | mapa cinza / clipe tratado | `parallax` (foto) |
| remover objeto | `ffx.py delogo` (marca fixa) | clipe → `midia` | — |
| câmera lenta | `slowmo.py` (RIFE) | clipe → `midia` | — |
| upscale | `upscale.py` (≤ 90 quadros); `ffx.py nitidez` | clipe/foto → `midia` | — |
| estabilizar | `ffx.py estabilizar` | clipe → `midia` | — |

Genéricos pagos: `fal_run.py` e `replicate_run.py` (`--listar`: modelos, preço, licença). Entrada `-e chave=arquivo|url`, parâmetros `-p chave=valor`.

## Componentes (`assets/`, copiados para `remotion/src/vfx/` pelo `criar_projeto.py`)

`index.ts` exporta cada efeito em PascalCase do token (`texto-atras` → `TextoAtras`); todos recebem `{plano, children}` (children = o plano renderizado) e usam `../tema` e `../motion`. `vfx.ts` (`useVfx`, `useVfxJson`, `useJson`, `PlanoVfx`, `cover`, `suavizar`: lê `gerado/vfx/manifesto.json`, erro claro se faltar arquivo, segura o render até o JSON chegar); `Recorte.tsx` (`RecortePessoa`, `TextoAtras`, `TrocaFundo`, `Sticker`, `Pessoa`); `Track.tsx`; `Parallax.tsx`; `MatchMove.tsx`; `ReenquadroRosto.tsx`; `Mao.tsx` (`MaoPalma`, `MaoDedos`, `MaoTraco`: receitas em `tracking-camera.md`).

Vídeos entram mudos (som só em `audio/mix.wav`). Sem `useFrame`, sem `Math.random()`. Dependências: as do `criar_projeto.py` (`@remotion/video-matting` só para o motor `remotion`). Testado no Remotion 4.0.548.
Tokens = coluna `vfx` da tabela (slow-mo, upscale, estabilizar e foco não têm); os scripts avisam token desconhecido. Combinável: `["troca-fundo", "texto-atras"]`.

## Quando ler cada reference

`recorte-alpha.md` (motor, alpha, chroma, camadas), `tracking-camera.md` (track, mão, reenquadro, COLMAP), `captura-3d.md` (Object Capture, splat, foto→3D), `profundidade-pos.md` (profundidade, parallax, remoção, slow-mo, upscale, estabilização), `licencas-apis.md` (licenças, preços, custo, instalação).

## Armadilhas

- Licença NC (MatAnyone, CoTracker3, Depth Pro, DA Base/Large, ProPainter, MiniMax, CodeFormer, RMBG-2, DUSt3R): bloqueados.
- WebM alpha: `libvpx-vp9 -pix_fmt yuva420p -auto-alt-ref 0`; para ler alpha no ffmpeg force `-c:v libvpx-vp9`; `ffprobe` mostra `yuv420p` (normal). Safari e render no Lambda não servem.
- Match-move exige paralaxe (zoom óptico e câmera parada não servem).
- 16 GB/MPS: fp16 instável, SAM 3/VGGT dependem de CUDA; rembg/BiRefNet em CPU ≈ 1 min/quadro.
- ffmpeg do brew não tem `vidstab`/`zscale`/`libplacebo` (`ffmpeg-full`); `maskedmerge` exige `format=gbrp`; fonte `color=` sem `d=` não termina.
- `realesrgan-ncnn-vulkan` de macOS dá segfault; use `upscale.py` (spandrel).
- Objeto brilhante/transparente (metal polido, pedra, vidro) quebra fotogrametria e image-to-3D: prefira vídeo + recorte.
