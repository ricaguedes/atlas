# Licenças: como o script decide e o que fica registrado

Dono único da tabela de normalização (código em `scripts/_licenca.py`). Não é aconselhamento jurídico: em dúvida sobre uso em publicidade grande, pergunte ao cliente.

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

- `<projeto>/licencas.md`, uma linha por arquivo ou pasta: `- <caminho>: <licença> [atribuição obrigatória] — <url da página> (<autor>)`. Mesma linha não duplica; outra licença para o mesmo caminho substitui. A `video-revisao` copia para o `entrega.md`.
- `<projeto>/acervo/_fontes.json`: referência (`fonte:id`), título, autor, data e flags. Serve para não baixar duas vezes e para o `creditos`. Não edite à mão.

## Crédito (CC BY e Unsplash)

Formato de `creditos`: `"<título>" por <autor> — <licença> — <url>`. Coloque no `entrega.md` e, quando o vídeo for postado, na descrição ou no comentário fixado. Em site, no rodapé ou numa página de créditos. Sem crédito possível no veículo (outdoor, story sem legenda): troque por CC0, Pexels ou Pixabay.

## Casos de borda

- **Pessoa identificável:** a licença do banco não vale como autorização de imagem. Evite rosto em peça de venda ou saúde; nunca sugira apoio nem associe a tema ofensivo.
- **Marca ou logotipo visível:** apague, cubra ou troque a foto. Ícone de marca (conjunto de logotipos) só para citar a própria marca do cliente.
- **Wikimedia:** restrição declarada vira bloqueio no script; imagem de obra de arte ou monumento recente pode ter direito de autor de terceiro mesmo com a foto livre: prefira outra.
- **Música com Content ID:** algumas faixas CC BY são reivindicadas por terceiros em plataformas. Se o post for sinalizado, a página da faixa e o `licencas.md` são a defesa.
- **Atualização de termos:** o registro guarda a data do download; os termos valem como estavam nesse dia.
