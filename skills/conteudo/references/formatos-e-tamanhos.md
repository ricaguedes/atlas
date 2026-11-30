# Formatos, tamanhos e legibilidade (conferido em 2026-11)

Plataformas mudam medidas; confira o número que decide o trabalho se a data acima estiver velha.

## Tabela

| formato | px | proporção | limite | uso |
|---|---|---|---|---|
| carrossel do Instagram (padrão) | 1080×1350 | 4:5 | 2 a 20 cards; ideal 5 a 10 | ensinar, listar, salvar |
| post único | 1080×1350 | 4:5 | 1 imagem | aviso, promoção, frase |
| post quadrado | 1080×1080 | 1:1 | | só se o canal já usa quadrado |
| stories | 1080×1920 | 9:16 | quadros curtos, sem texto longo | enquete, bastidor, lembrete |
| capa de reels | 1080×1920 | 9:16 | | a skill `video` entrega o reels |
| carrossel de fotos do TikTok | 1080×1920 | 9:16 | até 35; ideal 5 a 10 | passo a passo em foto |
| documento do LinkedIn (PDF) | 1080×1350 | 4:5 | até 300 páginas; ideal 5 a 12 | conteúdo técnico, B2B |

No script: `formato` do `carrossel.json` = `4x5` (padrão), `1x1` ou `9x16`. LinkedIn: gere em 4x5 e junte os PNGs em PDF (`ffmpeg` ou "imprimir em PDF" do navegador). Arquivo menor que 10 MB por imagem; PNG para texto, JPG para foto.

## Regras de espaço

- **Todo card do carrossel tem o mesmo tamanho.** Misturar 4:5 com 1:1 faz a plataforma cortar o resto.
- **Grade do perfil:** o feed mostra 3:4, então 34 px de cada lado do 4:5 somem na grade. A margem do modelo (96 px) já protege; capa com texto encostado na borda perde letra no perfil.
- **Stories e 9:16:** a zona segura é a do contrato em `<skills>/video/references/contratos.md` (texto em y 220–1500, base ≤ 1400). A margem do modelo 9x16 já segue.
- **Margem mínima no 4:5:** 90 a 120 px nas bordas.

## Tipografia no celular

A imagem de 1080 px é vista com ~390 px de largura, então tudo vale ~36% do tamanho.

| papel | mínimo no card | resultado no celular |
|---|---|---|
| título da capa | 100 px | ~36 px, lê de relance |
| título de ideia | 72 px | ~26 px |
| texto de apoio | 44 px | ~16 px |
| rodapé, rótulo | 36 px | ~13 px, só o que não é conteúdo |

- Título até 8 palavras; texto até 25 palavras por card. Passou disso, é dois cards.
- Contraste AA: texto normal 4,5:1; título grande 3:1. Texto sobre foto fica em **bloco sólido**, nunca direto sobre a imagem.
- Cor nunca é o único sinal (destaque também em negrito).
- Peso: título 700 a 800, texto 400 com o dado-chave em 700.

## Estrutura do carrossel

1. **Capa (card 1):** o gancho. Decide se alguém desliza. Promessa concreta, número ou pergunta que o público se faz. Vale como um anúncio de 1 segundo.
2. **Ideias (cards 2 a N-1):** uma ideia por card; título diz a ideia, texto prova em 1 ou 2 frases. Numerar só quando a ordem importa ou o título promete um número.
3. **CTA (último card):** uma ação só, com verbo e o que a pessoa ganha ("Peça pelo WhatsApp"), mais o perfil. Sem 3 pedidos juntos.
4. **Ritmo:** de 5 a 10 cards; cada card termina pedindo o próximo (informação que continua). 20 cards só se o conteúdo for referência para salvar.
5. **Segundo card forte:** quem não desliza na 1ª vez costuma ver o 2º; ele precisa funcionar sozinho.

## Imagem e direito

- Foto: do cliente (com autorização de quem aparece) ou da skill `acervo` com linha em `licencas.md`. Foto de banco é igual para todo mundo: apoio, não identidade.
- Licença CC BY e CC BY-SA exigem crédito na legenda; CC BY-SA faz a peça derivada herdar a licença (prefira CC0, Pexels, Pixabay).
- Resolução: foto com menos de 1080 px no lado menor sai borrada no card; escolha outra.
- Logo e marca de terceiros só com autorização. Nada de pessoa real sugerindo que apoia o produto.
