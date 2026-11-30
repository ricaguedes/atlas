# Logo: tipos, construção, versões e ícones

Leia no passo 3. Medidas e tamanhos de ícone conferidos em 2026-11-30.

## Tipos

| tipo | o que é | serve para | cuidado |
|---|---|---|---|
| logotipo (wordmark) | o nome escrito com tipo próprio ou ajustado | nome curto e marcante, serviço, varejo local | nome longo não cabe em ícone: precisa de símbolo ou sigla |
| monograma / sigla | 1 a 3 iniciais desenhadas juntas | nome longo, moda, escritório, selo | letras soltas parecem genéricas; o desenho tem de unir as letras |
| símbolo (pictograma ou abstrato) | forma sem texto | app, avatar, favicon, marca que vai crescer | abstrato precisa de anos de exposição para ser reconhecido sozinho |
| combinado | símbolo + nome, separáveis | o padrão para pequeno negócio | os dois têm de funcionar sozinhos |
| emblema | nome dentro da forma (selo, brasão, rótulo) | tradição, cervejaria, café, clube | ilegível pequeno: tenha uma versão reduzida |
| mascote | personagem | público infantil, comunicação muito informal | caro de manter consistente; use a skill `video-ia` só com folha de personagem |

Padrão recomendado: **combinado**, com o símbolo servindo de ícone.

## Construção (SVG escrito em código)

- `viewBox` do símbolo quadrado (`0 0 100 100`); o desenho ocupa ~94% (margem de 3 por lado). Horizontal e vertical: `viewBox` justo no desenho, com 2–4 de folga.
- Formas da geometria simples: círculo, retângulo de canto arredondado, arco, curva de Bézier com poucos nós. Use números redondos; alinhe à grade de 2 ou 4 unidades.
- **Correção óptica:** círculo e ponta passam ~3% da linha de base e da altura do quadrado para parecerem do mesmo tamanho; linha horizontal fica ~10% mais fina que a vertical para parecer igual.
- Peso: traço mínimo de 6–8% do lado do símbolo (6 unidades em 100) para sobreviver a 16 px; vão (espaço entre formas) idem.
- Furos com `fill-rule="evenodd"` num `path` composto. Sem `mask`, `clipPath`, `filter`, gradiente ou imagem (o export avisa).
- Uma tinta só (`currentColor`); a parte de destaque leva `class="destaque"` e também `fill="currentColor"`, para cair no preto do `mono`.
- Nome: escreva com `<text>` (`font-family`, `font-size`, `letter-spacing`, `text-anchor`), uma linha por `<text>`. O export converte em curvas pela fonte dada. Ajuste o espaçamento entre pares problemáticos (AV, Te, LT, ro) com `<text>` separados ou `letter-spacing`.
- Alinhamento horizontal: altura do símbolo ≈ 1,3–1,6× a altura das maiúsculas do nome, centralizado na altura das maiúsculas (não na caixa do texto).
- Elementos de apoio (padrão de fundo, grafismo): derive do símbolo em código; se houver aleatoriedade, use semente fixa para o mesmo arquivo sair sempre igual.

Modelo:

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <path fill="currentColor" fill-rule="evenodd" d="M50 3a47 47 0 1 0 .01 0zM50 14a36 36 0 1 1-.01 0z"/>
  <path class="destaque" fill="currentColor" d="..."/>
</svg>
```

## IA de imagem (quando o código não dá)

Para forma orgânica, ilustração ou mascote. `logo_ia.py gerar` monta o prompt (símbolo chapado preto no branco, sem texto, sem degradê, original) a partir de um conceito em inglês, concreto e curto ("a fox head made of three leaves"). Gere 3 variações, escolha olhando, vetorize e **limpe**:

- apague manchas e nós a mais; feche curvas tortas; refaça à mão partes que deveriam ser geométricas (círculo perfeito, simetria);
- troque cores fixas por `currentColor`; ajuste o `viewBox` ao desenho;
- confira que não lembra marca conhecida (busca reversa de imagem pelo usuário, se houver dúvida). Imagem de IA não tem garantia de exclusividade: avise.

Vetorização: `vtracer` (padrão, `pip install vtracer`, versão 1.0+). Alternativa: `potrace` (mac `brew install potrace`; Windows: binário em potrace.sourceforge.net), que precisa de bitmap: `magick in.png -threshold 50% in.pbm && potrace -s in.pbm -o out.svg`.

## Versões obrigatórias (o export gera)

| versão | uso |
|---|---|
| horizontal (`logo-h`) | site, cabeçalho, assinatura de e-mail, documento |
| vertical (`logo-v`) | embalagem, fachada estreita, capa |
| símbolo (`simbolo`) | favicon, app, avatar, carimbo, marca d'água |
| cor | fundo claro |
| mono (preto) | impressão de uma cor, nota fiscal, carimbo, gravação |
| negativo (branco) | fundo escuro e sobre foto (com área escura atrás) |

## Área de respiro e tamanho mínimo

- **Respiro:** em volta do logo, nada a menos de `x` = 25% da altura do logo (no horizontal, perto da altura das maiúsculas do nome). O export desenha o diagrama (`respiro-<nome>.png`) para o manual.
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
