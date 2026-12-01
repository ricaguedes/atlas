# Formatos de peça

Leia ao escolher a peça e antes de mandar para a gráfica. **Esta tabela é lida pelo `arte.py` e pelo `prova.py`** (coluna `id`): mude o número aqui, não no script. Gráfica diferente pede gabarito diferente: confira o do produto escolhido e, se mudar, passe `"grafica": {"sangria_mm": N, "seguranca_mm": N}` no `arte.json`.

Convenção: arquivo = final + 2 × sangria. Segurança = distância do **corte** até qualquer texto ou logo. Texto mín. = menor letra aceita na peça (pt no impresso, px no digital). Sem `modelo`: não é peça de texto (veja a nota).

## Impressos

| id | peça | final | sangria mm | segurança | dpi | texto mín. | peso máx. | modelo | faces | notas |
|---|---|---|---|---|---|---|---|---|---|---|
| `cartao-9x5` | cartão de visita (padrão BR) | 90×50 mm | 3 | 4 mm | 300 (mín. 240) | 7 pt | — | cartao | 2 | frente = marca; verso = contato |
| `flyer-a6` | flyer/panfleto A6 | 105×148 mm | 3 | 4 mm | 300 (mín. 240) | 8 pt | — | peca | 1 | panfleto 90–115 g; flyer 150–250 g |
| `flyer-a5` | flyer A5 | 148×210 mm | 3 | 5 mm | 300 (mín. 240) | 8 pt | — | peca | 1 | frente e verso = rode duas peças |
| `flyer-a4` | flyer/cartaz A4 | 210×297 mm | 3 | 5 mm | 300 (mín. 240) | 9 pt | — | peca | 1 | |
| `cartaz-a3` | cartaz A3 | 297×420 mm | 3 | 8 mm | 300 (mín. 240) | 12 pt | — | peca | 1 | título lido a 3 m: maiúscula ≥ 25 mm |
| `folder-a4-3dobras` | folder 3 painéis (2 vincos, tipo carta) | 297×210 mm | 3 | 5 mm | 300 (mín. 240) | 8 pt | — | folder | 2 | painéis 100/100/97 mm: o que dobra para dentro é 3 mm mais estreito; nada atravessa o vinco |
| `banner-60x90` | banner de lona | 600×900 mm | 20 | 40 mm | 150 (mín. 100) | 28 pt | — | peca | 1 | sangria e ilhós variam com o acabamento (bastão ou ilhós a cada ~50 cm): confira o gabarito |
| `banner-80x120` | banner de lona | 800×1200 mm | 20 | 50 mm | 150 (mín. 100) | 36 pt | — | peca | 1 | idem |

## Digitais

| id | peça | final | sangria mm | segurança | dpi | texto mín. | peso máx. | modelo | faces | notas |
|---|---|---|---|---|---|---|---|---|---|---|
| `anuncio-1x1` | anúncio Meta quadrado | 1080×1080 px | 0 | 64 px | — | 28 px | — | peca | 1 | |
| `anuncio-4x5` | anúncio Meta feed vertical | 1080×1350 px | 0 | 64 px | — | 28 px | — | peca | 1 | a grade do perfil corta em 3:4: o essencial no centro |
| `anuncio-9x16` | anúncio Stories/Reels, status | 1080×1920 px | 0 | contrato de vídeo | — | 32 px | — | peca | 1 | zona segura: a do contrato de vídeo (`<skills>/video/references/contratos.md`); confira também o guia do Gerenciador de Anúncios |
| `banner-site` | hero de site (desktop) | 1920×600 px | 0 | 80 px | — | 24 px | 500 KB | peca | 1 | prefira título e botão em HTML no site; versão celular: `anuncio-4x5` |
| `google-300x250` | Google display (upload) retângulo | 300×250 px | 0 | 12 px | — | 12 px | 150 KB | peca | 1 | outros tamanhos do upload: 336×280, 728×90, 300×600, 320×50 (mesmo limite de 150 KB) |
| `google-responsivo` | Google display responsivo / PMax | 1200×628, 1200×1200, 900×1600 px | 0 | — | — | — | 5120 KB | — | 1 | **sem texto, logo ou botão na imagem** (política): foto limpa pela `fotos-produto`; texto nos campos (`copy`); logo à parte 1:1 e 4:1 |

Post e carrossel orgânicos não estão aqui: são da `conteudo`.

## Distância de leitura → tamanho de letra

- Altura da maiúscula ≈ **distância ÷ 120** para leitura confortável (regra de sinalização: 1 polegada a cada 10 pés). Máximo legível ≈ distância ÷ 360.
- Corpo da fonte ≈ altura da maiúscula ÷ 0,7. Ex.: banner lido a 3 m → maiúscula 25 mm → fonte ~36 mm (~100 pt) no título.
- Tela: o post 1080 px é visto com ~360 px de largura (÷ 3): 28 px viram ~9 px na tela; abaixo disso, ninguém lê.

## Exportar

- Impresso: arquivos e nomes como o `arte.py` gera (SKILL.md §4). Foto no dpi da coluna `dpi`: ideal e, entre parênteses, o mínimo **efetivo** no tamanho em que aparece; lona é medida em escala real.
- Digital: PNG para arte com texto e cor chapada; JPG qualidade 85–90 só para foto pura; sempre sRGB.
