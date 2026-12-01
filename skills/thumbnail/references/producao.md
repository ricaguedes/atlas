# Produção da capa

Leia no passo 4–5 (material e produção).

## Material

| peça | de onde | cuidado |
|---|---|---|
| pessoa recortada (PNG com alpha) | frame do vídeo → skill `video-vfx` (recorte de pessoa); foto → `fotos-produto` (`recortar.py`, serve para gente também) | frame nítido, olhos abertos, boca natural; recorte com cabelo limpo; tamanho original ≥ altura da capa |
| produto | `fotos-produto` (recorte e padronização, fiel) | o produto da capa é o do vídeo: mesma cor, modelo, embalagem |
| fundo | cor ou degradê dos tokens; desfoque do próprio frame; cena da `video-ia` | IA: sem rosto de pessoa real, sem trocar o produto, sem objeto que não aparece no vídeo |
| foto de banco, ícone, fonte | skill `acervo` | licença registrada |

Frame para tirar do vídeo: `ffmpeg -ss <s> -i video.mp4 -frames:v 1 frame.png` no momento-prova.

## Modelos (`assets/`)

Todos leem `tokens.css` (`--primary`, `--primary-foreground`, `--accent`, `--accent-foreground`, `--foreground`, `--background`, `--muted`, `--radius`, `--fonte-titulo`) e opcionalmente `fontes.css`. Renderizam em 1920×1080 (16:9) e 1080×1920 (9:16).

| modelo | tamanho | para |
|---|---|---|
| `rosto-objeto-16x9.html` | 1920×1080 | pessoa à esquerda, objeto à direita, texto no alto à direita |
| `antes-depois-16x9.html` | 1920×1080 | duas metades com rótulos curtos e divisória |
| `heroi-16x9.html` | 1920×1080 | um objeto grande; texto opcional no alto à esquerda |
| `vertical-9x16.html` | 1080×1920 | capa de Shorts, Reels, TikTok; tudo dentro do centro 4:5 |

Campos do JSON do `capa.py` (exemplo completo em `capa.py --help`): `modelo`, `tokens` (caminho do `tokens.css`), `fontes` (opcional), `saida` (.png ou .jpg), `texto` (0–3 palavras; vazio = sem texto; `*palavra*` = destaque), `campos` (os `{{chave}}` do modelo: valor com extensão de imagem é imagem; o resto é texto e conta palavras, como rótulos e selo), `css` (ajuste fino, ex.: mover o texto). Ajuste sempre no JSON ou no modelo, nunca no PNG (a próxima versão perderia o ajuste).

- Peso da fonte: `:root{--peso-capa:400}` no `css` quando a fonte de título só tem um peso (evita negrito falso).
- Entrelinha ≥ 1,25 nos modelos: menos que isso o `render.py` acusa texto estourando com fontes de ascendente alta.

## Composição

Regras de foco, rosto, texto e contraste: SKILL.md §Produção. Aqui, o acabamento:

- **Rosto** ≥ ~10% da área total, olhos no terço de cima.
- **Olhar** da pessoa aponta para o objeto ou para o texto, não para fora da capa.
- **Texto**: `--fonte-titulo` grossa, caixa alta, contorno de 6–10 px ou faixa sólida atrás quando o fundo é movimentado; `--accent` em no máximo 1 palavra.
- **Cor**: sujeito e fundo em cores opostas no círculo; saturação alta, mas pele com cor real. Use a cor da marca no fundo ou no texto, não nos dois.
- **Profundidade**: sujeito nítido e iluminado, fundo desfocado ou escurecido 20–40%; sombra suave atrás do recorte.
- **Borda**: não deixe a borda toda branca nem toda preta.
- **Rosto em capa de criança**: evite; se o vídeo exigir, só com autorização dos responsáveis.

## Do 16:9 para o 9:16

Não estique nem corte a 16:9: remonte no `vertical-9x16.html` com o mesmo ponto focal maior e o texto acima dele, dentro do centro 4:5. Confira com `checar_thumb.py --plataforma reels`.

## Tamanho do arquivo

O `capa.py` grava PNG (para checar) e, se `saida` terminar em `.jpg`, JPG qualidade 90 em sRGB. Acima de 2 MB: JPG, ou reduza para 1920×1080.
