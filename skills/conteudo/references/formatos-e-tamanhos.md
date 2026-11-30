# Formatos, tamanhos e legibilidade (conferido em 2026-11)

Plataformas mudam medidas: reconfira se a data estiver velha.

## Tabela

| formato | px | proporção | limite |
|---|---|---|---|
| carrossel do Instagram (padrão) | 1080×1350 | 4:5 | 2 a 20 cards; ideal 5 a 10 |
| post único | 1080×1350 | 4:5 | 1 imagem |
| post quadrado (só se o canal já usa) | 1080×1080 | 1:1 | |
| stories | 1080×1920 | 9:16 | quadros curtos, sem texto longo |
| capa de reels (o reels é da skill `video`) | 1080×1920 | 9:16 | |
| carrossel de fotos do TikTok | 1080×1920 | 9:16 | até 35; ideal 5 a 10 |
| documento do LinkedIn (PDF) | 1080×1350 | 4:5 | até 300 páginas; ideal 5 a 12 |

`formato` do `carrossel.json` = `4x5` (padrão), `1x1` ou `9x16`. LinkedIn: gere em 4x5 e junte os PNGs em PDF (`ffmpeg` ou "imprimir em PDF"). Menos de 10 MB por imagem; PNG para texto, JPG para foto.

## Regras de espaço

- Todo card tem o mesmo tamanho (misturar 4:5 com 1:1 faz a plataforma cortar).
- Grade do perfil 3:4: 34 px de cada lado do 4:5 somem. A margem do modelo (96 px) protege; mínimo no 4:5: 90 a 120 px.
- Stories e 9:16: zona segura de `<skills>/video/references/contratos.md` (texto em y 220–1500, base ≤ 1400); a margem do modelo 9x16 já segue.

## Tipografia no celular

A imagem de 1080 px é vista com ~390 px de largura (~36% do tamanho).

| papel | mínimo no card | no celular |
|---|---|---|
| título da capa | 100 px | ~36 px |
| título de ideia | 72 px | ~26 px |
| texto de apoio | 44 px | ~16 px |
| rodapé, rótulo | 36 px | ~13 px, só o que não é conteúdo |

- Título até 8 palavras; texto até 25 palavras por card. Passou disso, são dois cards.
- Contraste AA: texto normal 4,5:1; título grande 3:1. Texto sobre foto fica em **bloco sólido**.
- Cor nunca é o único sinal (destaque também em negrito). Peso: título 700 a 800, texto 400 com o dado-chave em 700.

## Estrutura do carrossel

- **Capa:** o gancho (promessa concreta, número ou pergunta que o público se faz). **Ideias:** título diz a ideia, texto prova em 1 ou 2 frases; numere só quando a ordem importa. **CTA:** uma ação, com verbo e ganho ("Peça pelo WhatsApp"), mais o perfil.
- O 2º card precisa funcionar sozinho (quem não desliza na 1ª vez costuma ver o 2º); cada card termina pedindo o próximo.

## Imagem e direito

- Foto do cliente só com autorização de quem aparece; nada de pessoa real sugerindo que apoia o produto.
- Foto de banco é igual para todo mundo: apoio, não identidade.
- CC BY e CC BY-SA exigem crédito na legenda; CC BY-SA faz a peça derivada herdar a licença (prefira CC0, Pexels, Pixabay).
- Foto com menos de 1080 px no lado menor sai borrada: escolha outra.
- Logo e marca de terceiros só com autorização.
