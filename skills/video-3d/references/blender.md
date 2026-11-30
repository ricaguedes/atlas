# Blender headless (opção avançada, não é a rota padrão)

Use só para visual de cinema (Cycles, profundidade de campo) ou plano "herói" curto (3 a 8 s) que o three.js não entrega. O Blender entrega MP4 ou PNGs que entram como `rota: "material"`/`OffthreadVideo`. Comandos abaixo vêm da documentação e **não foram executados aqui** (Blender não estava instalado).

## Quando vale

| | Remotion + three.js | Blender |
|---|---|---|
| tempo por frame (1080p) | ~0,3 a 0,5 s | Eevee: segundos; Cycles: 15 a 30 s (Mac, 64 amostras) |
| 60 s a 30 fps (1800 frames) | 10 a 15 min | de ~1 h (Eevee) a 6 h ou mais (Cycles) |
| iterar | segundos (still) | minutos |
| lip sync | visemas por frame | shape keys por script (mesmo `visemas.json`) |

Instalar: Blender 5.x (mac: `brew install --cask blender`; Windows: `winget install BlenderFoundation.Blender`). Licença GPL; a saída é sua.

## Comando básico

```bash
blender -b cena.blend -P gerar.py -- --saida gerado/blender/p03_ --inicio 0 --fim 89
```
`-b` sem janela; `-P` roda o Python; argumentos depois de `--` (`sys.argv[sys.argv.index('--')+1:]`). Em `gerar.py`:

```python
import bpy, sys
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'      # 'CYCLES' só no plano herói
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 1080, 1920, 30
sc.frame_start, sc.frame_end = 0, 89
sc.render.image_settings.file_format = 'PNG'   # sequência retomável, depois ffmpeg
sc.render.filepath = '//../gerado/blender/p03_'
bpy.ops.import_scene.gltf(filepath=bpy.path.abspath('//../elenco/modelos/ana.glb'))
bpy.ops.render.render(animation=True)
```
Boca: com `visemas.json`, a cada frame grave `obj.data.shape_keys.key_blocks[nome].value = peso` e `keyframe_insert('value', frame=f)`.

## Regras

- Saída em **sequência de PNG** em `gerado/blender/` (retoma de onde parou), montada com ffmpeg; nunca sobrescreva (`v01`, `v02`).
- Teste 1 frame antes (`-f 10`), olhe a imagem e estime o tempo total para o usuário.
- Mac: `--gpu-backend metal` (Eevee headless puro não confirmado: teste primeiro).
- Comando longo pela fila de comandos pesados, em partes de no máximo 10 min.
- O mesmo GLB/VRM do elenco serve (licenças iguais); VRM exige o add-on VRM.
