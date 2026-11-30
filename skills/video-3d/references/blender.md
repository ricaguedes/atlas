# Blender headless (opção avançada, não é a rota padrão)

Use só quando o usuário pede visual de cinema (Cycles, câmera com profundidade de campo) ou o plano é "herói" curto (3 a 8 s) que o three.js não entrega. O resto continua em Remotion; o Blender entrega um MP4 ou PNGs que entram como `rota: "material"`/`OffthreadVideo`. Blender não estava instalado onde esta skill foi testada: os comandos abaixo vêm da documentação e **não foram executados aqui**.

## Quando vale

| | Remotion + three.js | Blender |
|---|---|---|
| tempo por frame (1080p) | ~0,3 a 0,5 s | Eevee: segundos; Cycles: 15 a 30 s (Mac, 64 amostras) |
| 60 s a 30 fps (1800 frames) | 10 a 15 min | de ~1 h (Eevee) a 6 h ou mais (Cycles) |
| iterar | segundos (still) | minutos |
| lip sync | visemas por frame | shape keys por script (mesmo `visemas.json`) |

Instalar: Blender 5.x em blender.org (mac: `brew install --cask blender`; Windows: instalador ou `winget install BlenderFoundation.Blender`). Licença GPL; saída é sua.

## Comando básico

```bash
blender -b cena.blend -P gerar.py -- --saida gerado/blender/p03_ --inicio 0 --fim 89
```
`-b` sem janela; `-P` roda o Python; depois de `--` vão os argumentos (leia com `sys.argv[sys.argv.index('--')+1:]`). Em `gerar.py`:

```python
import bpy, sys
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'      # rápido; 'CYCLES' só no plano herói
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 1080, 1920, 30
sc.frame_start, sc.frame_end = 0, 89
sc.render.image_settings.file_format = 'PNG'   # sequência de PNG (retomável), depois ffmpeg
sc.render.filepath = '//../gerado/blender/p03_'
bpy.ops.import_scene.gltf(filepath=bpy.path.abspath('//../elenco/modelos/ana.glb'))
bpy.ops.render.render(animation=True)
```
Boca: com `visemas.json`, a cada frame grave `obj.data.shape_keys.key_blocks[nome].value = peso` e `keyframe_insert('value', frame=f)`.

## Regras

- Saída em **sequência de PNG** em `gerado/blender/` (retoma de onde parou) e monte com ffmpeg; nunca sobrescreva (`v01`, `v02`).
- Teste 1 frame antes (`-f 10` renderiza só o frame 10) e olhe a imagem. Estime o tempo total antes de rodar o plano inteiro e diga ao usuário.
- Mac: `--gpu-backend metal` (Eevee em modo headless puro não foi confirmado: teste primeiro).
- Comando longo pela fila de comandos pesados do ambiente (se houver), em partes de no máximo 10 min.
- O mesmo GLB/VRM do elenco serve (licenças iguais). Mixamo/Quaternius importam bem; VRM exige o add-on VRM.
