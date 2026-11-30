# Licenças: como o script decide e o que fica registrado

Dono único da tabela de normalização (código: `scripts/_licenca.py`). Não é aconselhamento jurídico: publicidade grande em dúvida, pergunte ao cliente.

## Famílias

| família | comercial | crédito | observação |
|---|---|---|---|
| CC0, domínio público | sim | não | sem restrição |
| CC BY | sim | **obrigatório** | título, autor, fonte e licença |
| CC BY-SA | sim, com ressalva | **obrigatório** | obra derivada herda a licença; prefira outra fonte |
| CC BY-NC, NC-SA, NC-ND | **não** | | bloqueado |
| CC BY-ND | **não** | | corte, cor e recorte contam como adaptação: bloqueado |
| Pexels, Pixabay | sim | não | não revender o arquivo sem alterar; não usar como marca; pessoa e logotipo visíveis só sem sugerir apoio |
| Unsplash | sim | **obrigatório** (regra da API) | não compilar para concorrer com a Unsplash |
| Lottie Simple | sim | não | ao redistribuir, manter os mesmos termos |
| OFL, Apache, MIT, ISC, BSD, Google Fonts | sim | aviso de licença | manter o texto da licença ao redistribuir o arquivo (site, pacote); fonte OFL não se vende isolada |
| Sampling+, somente editorial, GPL, direitos reservados, desconhecida | **não** | | bloqueado |

Modo `--licenca cc0`: só CC0 e domínio público.

## O que o script grava

- `<projeto>/licencas.md`, uma linha por arquivo ou pasta: `- <caminho>: <licença> [atribuição obrigatória] — <url da página> (<autor>)`. Não duplica; outra licença no mesmo caminho substitui. A `video-revisao` copia para o `entrega.md`.
- `<projeto>/acervo/_fontes.json`: `fonte:id`, título, autor, data e flags (evita baixar duas vezes; alimenta `creditos`). Não edite à mão.

## Crédito (CC BY e Unsplash)

Formato: `"<título>" por <autor> — <licença> — <url>`. Vai no `entrega.md`, na descrição ou comentário fixado do post, ou no rodapé/página de créditos do site. Veículo sem lugar para crédito (outdoor, story sem legenda): troque por CC0, Pexels ou Pixabay.

## Casos de borda

- **Pessoa identificável:** licença de banco não é autorização de imagem. Evite rosto em peça de venda ou saúde.
- **Logotipo visível na foto:** apague, cubra ou troque.
- **Wikimedia:** obra de arte ou monumento recente pode ter direito de autor de terceiro mesmo com a foto livre: prefira outra.
- **Content ID:** faixa CC BY pode ser reivindicada por terceiros; a página da faixa e o `licencas.md` são a defesa.
- **Termos mudam:** valem como estavam na data do download (o registro guarda).
