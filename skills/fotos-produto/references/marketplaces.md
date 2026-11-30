# Marketplaces, redes e catálogo

Leia ao escolher destino, ao validar uma foto principal e ao montar catálogo. Conferido em 30/11/2026 (busca na web e documentação dos próprios serviços); a página oficial do Mercado Livre não abriu para leitura automática, então os números dele vêm de guias de vendedor e da documentação de API: **valide na API de diagnóstico de imagens antes de associar a foto ao anúncio**. Regra de plataforma muda: reconfira a fonte antes de publicar em lote. Os números que os scripts usam moram em `assets/destinos.json`.

## Foto principal (fundo branco)

| plataforma | tamanho | produto no quadro | formato e peso | proibido |
|---|---|---|---|---|
| Mercado Livre | 1200×1200 recomendado (liga o zoom); mín. 500; máx. 1920 | inteiro, centralizado; guias citam de 70% a 95% (a skill usa ≈ 84%) | JPG/PNG, até 10 MB | texto, logo, marca d'água, borda, colagem, contato |
| Amazon | ≥ 1000 px no maior lado (1600+ liga o zoom); mín. 500 | ≥ 85%, inteiro, sem corte | JPEG preferido, TIFF, PNG, GIF; até 10 MB | texto, logo, borda, ilustração, mockup |
| Shopee | 1024×1024 recomendado; mín. 500; 1:1 | inteiro | JPG/PNG, até 2 MB; até 8 fotos | fundo poluído, filtro pesado |
| Meta (Instagram Shopping, Facebook Shops) | mín. 500×500; 1080×1080 recomendado, 1:1 | livre | JPEG/PNG, < 8 MB | texto promocional, marca d'água, "imagem em breve" |

- Fundo branco puro = RGB 255,255,255 (Amazon e Mercado Livre medem). Sombra e reflexo na foto principal arriscam reprovação automática: `sombra: nenhuma`.
- As fotos seguintes (2ª em diante) podem ser em uso, escala, detalhe e embalagem. Estas são livres de fundo branco; evite texto sobreposto.
- Categoria especial (roupa, calçado, óculos em modelo, cosmético) tem regra própria: confira a categoria antes.
- Foto real do produto vendido. Imagem gerada ou editada que muda o que o cliente recebe é publicidade enganosa.

## Redes sociais

- Feed do Instagram aceita de 1,91:1 a 4:5; **4:5 (1080×1350)** ocupa mais tela no celular. Stories e Reels: 9:16 (1080×1920), largura mínima 600; deixe ~14% de topo e de rodapé livres (interface). Imagem maior que 4:5 de altura é cortada.
- Catálogo do Meta mostra o produto em quadrado: conserve o produto no centro mesmo nas versões 4:5.
- Fundo da marca ou cena ajudam a reconhecer a loja no feed; mantenha a mesma paleta, margem e luz em todas.

## Loja própria

1600×1600 (zoom em tela retina), WebP, ≤ 400 KB por imagem; mesma proporção em toda a galeria (a grade quebra com proporções misturadas); `alt` descritivo. Primeira imagem: produto sozinho; depois detalhe, escala (mão, modelo, régua), embalagem.

## Boas práticas de catálogo

- **Série de fotos por produto:** frente inteira, detalhe do acabamento/costura, escala (referência de tamanho), em uso. Acessório e objeto pequeno: sempre uma foto com medida.
- **Consistência vale mais que beleza isolada:** mesma escala aparente, mesma margem, mesma direção de luz e mesmo fundo entre todos os produtos de uma coleção.
- **Cor fiel:** a cor da foto é a que o cliente espera receber. Não saturar; metal polido, tecido de cor viva e plástico brilhante são os mais traiçoeiros.
- **Nome do arquivo = código do produto** (rastreia foto ↔ item, evita troca). Dados (nome, preço, descrição) vêm do usuário; a skill nunca inventa preço.
- **PDF:** poucas páginas por vez (6 produtos por página em A4 lê bem), capa com marca, rodapé com contato; imagem a 1200 px e ≤ 600 KB mantém o PDF leve para WhatsApp.
- **Acessibilidade e SEO:** texto alternativo com o nome e o material; nome do arquivo sem acento e sem espaço.
