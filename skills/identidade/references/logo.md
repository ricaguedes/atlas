# Logo: tipos, construção, versões e ícones

Medidas e tamanhos de ícone conferidos em 2026-11-30.

## Tipos

| tipo | serve para | cuidado |
|---|---|---|
| logotipo (nome) | nome curto e marcante | nome longo não cabe em ícone: precisa de símbolo ou sigla |
| monograma / sigla | nome longo, moda, selo | o desenho tem de unir as letras |
| símbolo | app, avatar, marca que vai crescer | abstrato leva anos para ser reconhecido sozinho |
| combinado (símbolo + nome, separáveis) | **padrão** para pequeno negócio; o símbolo vira ícone | os dois funcionam sozinhos |
| emblema (nome dentro da forma) | tradição, cervejaria, clube | ilegível pequeno: versão reduzida |
| mascote | infantil, comunicação informal | caro de manter; `video-ia` só com folha de personagem |

## Construção (SVG escrito em código)

- `viewBox` do símbolo quadrado (`0 0 100 100`); o desenho ocupa ~94% (margem de 3 por lado). Horizontal e vertical: `viewBox` justo no desenho, com 2–4 de folga.
- Geometria simples com poucos nós; números redondos, grade de 2 ou 4 unidades.
- **Correção óptica:** círculo e ponta passam ~3% da linha de base e da altura do quadrado para parecerem do mesmo tamanho; linha horizontal fica ~10% mais fina que a vertical para parecer igual.
- Peso: traço mínimo de 6–8% do lado do símbolo (6 unidades em 100) para sobreviver a 16 px; vão (espaço entre formas) idem.
- Furos com `fill-rule="evenodd"` num `path` composto. Sem `mask`, `clipPath`, `filter`, gradiente ou imagem (o export avisa).
- Uma tinta só (`currentColor`); a parte de destaque leva `class="destaque"` e também `fill="currentColor"`, para cair no preto do `mono`.
- Nome: `<text>` (uma linha por `<text>`); o export converte em curvas pela fonte dada. Pares problemáticos (AV, Te, LT): `<text>` separados ou `letter-spacing`.
- Alinhamento horizontal: altura do símbolo ≈ 1,3–1,6× a altura das maiúsculas do nome, centralizado na altura das maiúsculas (não na caixa do texto).
- Grafismo de apoio: derive do símbolo em código; aleatoriedade só com semente fixa.

## IA de imagem (quando o código não dá)

`logo_ia.py gerar` monta o prompt (símbolo chapado preto no branco, sem texto) a partir de um conceito em inglês, concreto e curto ("a fox head made of three leaves"). 3 variações, escolha olhando, vetorize e **limpe**: manchas, nós a mais e curvas tortas; refaça à mão o que deveria ser geométrico; cores fixas → `currentColor`; `viewBox` justo. Confira que não lembra marca conhecida e avise que imagem de IA não tem garantia de exclusividade.

Vetorização: `vtracer` (padrão, `pip install vtracer`, versão 1.0+). Alternativa: `potrace` (mac `brew install potrace`; Windows: binário em potrace.sourceforge.net), que precisa de bitmap: `magick in.png -threshold 50% in.pbm && potrace -s in.pbm -o out.svg`.

## Versões obrigatórias (o export gera)

`logo-h` (site, documento), `logo-v` (embalagem, capa), `simbolo` (favicon, app, avatar, carimbo), cada um em `cor` (fundo claro), `mono` (preto: uma cor, carimbo, gravação) e `negativo` (branco: fundo escuro, sobre foto com área escura).

## Área de respiro e tamanho mínimo

- **Respiro:** nada a menos de `x` = 25% da altura do logo; o export desenha `respiro-<nome>.png` para o manual.
- **Tamanho mínimo:** horizontal ≥ 120 px de largura na tela e ≥ 25 mm impresso; símbolo ≥ 16 px e ≥ 8 mm; abaixo disso, use só o símbolo ou a versão simplificada.

## Ícones (pasta `icones/` do export)

| arquivo | regra |
|---|---|
| `favicon.ico` (16, 32, 48) + `favicon.svg` | aba do navegador; o 16 px tem de se reconhecer |
| `apple-touch-icon.png` 180 | opaco; o sistema arredonda os cantos |
| `icone-192.png`, `icone-512.png` | manifesto do site (PWA) |
| `maskable-512.png` | Android: desenho dentro do círculo central de 80% (o script usa 56% do lado) |
| `app-1024.png` | App Store e Expo: 1024 × 1024, **sem transparência**, sem texto pequeno; o sistema aplica a máscara |
| `avatar-1024.png` | redes sociais: recorte redondo, exibido a ~110 px; símbolo a 56% do lado |

Google Play pede ícone 512 × 512 (use `icone-512` com `--fundo` opaco se a loja recusar transparência). `head.html` traz as tags do `<head>` e o trecho do manifesto.

## Checklist do logo (antes de mostrar)

- [ ] Reconhece-se a 16 px (prévia ampliada) e no avatar redondo.
- [ ] Funciona em `mono` sem perder ideia; `negativo` aguenta o fundo escuro da marca.
- [ ] Nenhum detalhe some ou empasta pequeno; traço e vão ≥ 6% do lado.
- [ ] Nome legível a 120 px de largura; espaçamento entre letras ajustado.
- [ ] Original: não lembra logo de concorrente nem de marca famosa (pergunte ao usuário se ele vê alguma).
- [ ] Liga-se à diferença do brief, não só ao objeto do setor.
- [ ] SVG mestre sem `<text>`, `mask`, filtro, gradiente ou imagem; `viewBox` justo.
