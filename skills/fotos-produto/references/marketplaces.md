# Marketplaces, redes e catálogo

Conferido em 30/11/2026 (documentação dos serviços). Os números do Mercado Livre vêm de guias de vendedor e da API (a página oficial não abriu): **valide na API de diagnóstico de imagens antes de associar a foto ao anúncio**. Regra de plataforma muda: reconfira antes de publicar em lote. Os números dos scripts moram em `assets/destinos.json`.

## Foto principal (fundo branco)

| plataforma | tamanho | produto no quadro | formato e peso | proibido |
|---|---|---|---|---|
| Mercado Livre | 1200×1200 (liga o zoom); mín. 500; máx. 1920 | inteiro, centralizado; guias citam 70% a 95% (skill: ≈ 84%) | JPG/PNG, até 10 MB | texto, logo, marca d'água, borda, colagem, contato |
| Amazon | ≥ 1000 px no maior lado (1600+ liga o zoom); mín. 500 | ≥ 85%, inteiro | JPEG preferido, TIFF, PNG, GIF; até 10 MB | texto, logo, borda, ilustração, mockup |
| Shopee | 1024×1024; mín. 500; 1:1 | inteiro | JPG/PNG, até 2 MB; até 8 fotos | fundo poluído, filtro pesado |
| Meta (Instagram Shopping, Facebook Shops) | mín. 500×500; 1080×1080 recomendado, 1:1 | livre | JPEG/PNG, < 8 MB | texto promocional, marca d'água, "imagem em breve" |

- Fundo branco puro = RGB 255,255,255 (Amazon e Mercado Livre medem). Sombra e reflexo na foto principal arriscam reprovação automática: `sombra: nenhuma`.
- Da 2ª foto em diante o fundo é livre (uso, escala, detalhe); evite texto sobreposto.
- Categoria especial (roupa, calçado, óculos em modelo, cosmético) tem regra própria: confira antes.

## Redes sociais

Feed do Instagram aceita de 1,91:1 a 4:5; **4:5 (1080×1350)** ocupa mais tela; acima disso corta. Stories e Reels: 9:16 (1080×1920), largura mínima 600; ~14% de topo e de rodapé livres. Catálogo do Meta mostra o produto em quadrado: mantenha-o no centro mesmo nas versões 4:5.

## Loja própria

1600×1600, WebP, ≤ 400 KB; mesma proporção em toda a galeria; `alt` descritivo. Primeira imagem: produto sozinho; depois detalhe, escala (mão, régua), embalagem.

## Boas práticas de catálogo

- **Série por produto:** frente inteira, detalhe, escala, em uso.
- **Consistência vale mais que beleza isolada:** mesma escala aparente, margem, luz e fundo na coleção.
- **Cor fiel:** a cor da foto é a que o cliente recebe; não saturar (metal polido, tecido vivo e plástico brilhante enganam).
- **Nome do arquivo = código do produto**, sem acento nem espaço. Nome, preço e descrição vêm do usuário; nunca invente preço.
- **PDF:** 6 produtos por página em A4, capa com marca, rodapé com contato; imagem a 1200 px e ≤ 600 KB mantém o PDF leve para WhatsApp.
