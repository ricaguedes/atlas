# Fundamentos da peça gráfica

Leia antes do primeiro layout da conversa e ao revisar. Números são piso, não meta. O `prova.py` mede o que dá (níveis, salto, contraste, letra mínima, segurança); o resto é olho.

## 1. Hierarquia

- **1 elemento dominante** (foto, oferta ou título) com 30–50% da área; o resto subordinado.
- **3 níveis de texto**: N1 chamada/oferta, N2 apoio (subtítulo, preço, data), N3 detalhe (endereço, contato, letra miúda). Salto ≥ 1,5× entre níveis (o `arte.py` usa 1,6× e só encolhe o N1 até 1,5× o N2).
- Diferencie por **tamanho + peso + cor** juntos; se é diferente, que seja muito diferente.
- Teste dos 3 s: olhando a miniatura (25%), dá para dizer o que a peça vende e o que fazer?

## 2. Grade, alinhamento e respiro

- Margem de segurança pela tabela de formatos da peça; no digital 1080 px, 60–80 px (~6%).
- Tudo encosta em uma linha: alinhe à esquerda ou num eixo forte; centralizado só em peça curta e formal (convite).
- Proximidade: espaço entre grupos ≥ 2× o espaço dentro do grupo.
- Peça de impacto (anúncio, cartaz): 30–40% sem nada. Faltou espaço: corte texto.
- Leitura **Z** em peça com pouco texto (marca → informação → imagem → CTA no fim); **F** em folder e cardápio (títulos à esquerda, blocos escaneáveis).
- Ponto focal num cruzamento dos terços ou num eixo forte; equilíbrio assimétrico vence simetria parada.

## 3. Tipografia

- Até 2 famílias (título + texto) e 3 pesos, as dos tokens.
- Texto corrido: entrelinha 120–145%, linha de 45–75 caracteres. Título grande: entrelinha 95–115%.
- CAIXA ALTA só em rótulo curto, com espaçamento +5% a +12%; nunca em bloco.
- Quebra do título pensada: não separe "R$" do valor, nem artigo da palavra.
- Preço no padrão "R$ 49,90"; números de tabela alinhados.

## 4. Cor

- **60-30-10**: 60% fundo/neutro, 30% cor da marca, 10% acento numa função só (CTA ou oferta).
- Contraste ≥ 4,5:1; texto grande (≥ 24 px de tela ou 18,66 px negrito) ≥ 3:1. No anúncio de feed, "grande" é ~72 px no arquivo 1080 (ele é visto a ~1/3).
- Impresso: texto fino colorido sobre cor média some; preto e branco ganham. Cor neon de tela não existe em CMYK.

## 5. Imagem e texto sobre foto

- 1 imagem forte > colagem de 5. Produto e cliente reais > banco genérico. Rosto olhando para o texto conduz o olhar.
- Texto sobre foto: área calma da foto ou **faixa** (cor sólida, ou ≥ 50% de cobertura). Sombra e contorno não resolvem.
- Corte (foco) da foto escolhido: campo `"foco": "50% 35%"` no `arte.json`.

## 6. Mensagem e CTA

- Uma mensagem, um CTA com verbo + canal ("Peça pelo WhatsApp", "Aponte a câmera"). Chamada ≤ 7 palavras.
- O anúncio repete a promessa, as cores e a foto da página de destino.
- Pouco texto na imagem do anúncio (chamada + oferta + CTA): a regra dos 20% caiu, mas texto demais ainda rende menos.

## 7. Tamanho pela distância

Mínimos por peça e a regra da distância de leitura: na tabela de formatos. Outdoor: até 7 palavras, lido em 5–7 s.
