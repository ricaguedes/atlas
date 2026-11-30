# IA em foto de produto: cena, fidelidade e custo

Leia antes de qualquer geração por IA. Conferido em 30/11/2026. API, modelos, preços e chave: `<skills>/video-ia/references/api-gemini.md` (fonte única). Modelo padrão: `gemini-nano-banana-2.1` (US$ 0,034 por imagem 1K; imagem de referência ≈ US$ 0,0008). Proporções aceitas: 1:1, 5:4, 4:5, 16:9, 9:16, 3:2, 2:3 (o `ia.py` escolhe a mais próxima do destino).

## Por que `cena` primeiro

Em benchmark público de e-commerce (4.250 gerações, 2026) o melhor modelo manteve o produto fiel em só 29% dos casos (logo/texto deformado 20%, peça faltando ou mudada 12%, estampa redesenhada 11%, cor trocada 8%).

| modo | o que a IA faz | fidelidade | quando |
|---|---|---|---|
| `ia.py cena` + `padronizar.py --fundo` | só o fundo, **sem produto**; o recorte real entra por cima | 100% (pixels reais) | padrão: post, story, loja, capa de catálogo |
| `ia.py produto` | refaz o produto na cena a partir do recorte | **não garantida** | lifestyle/mockup pedido; nunca marketplace principal |
| fal `bria/product-shot` (~US$ 0,04) ou `bria/replace-background` | cena integrada sem GPU | melhor que prompt genérico, não garantida | `fal_run.py --simular` da `video-vfx` e confira a licença |

`cena` + `--sombra contato` integra bem sem arriscar o produto.

## Fluxo com custo

1. `ia.py cena "<descrição>" --destino instagram-feed --variacoes 2 --simular` (ou `produto <recortes> --cena "…"`). Grava item `real: false` em `plano/custo.json` (etapa `fotos-produto`) e placeholder `simulado: true`.
2. Mostre o total estimado e **espere o OK**. `orcamento_usd: 0` no `plano/brief.json` = não use IA (o script recusa).
3. Mesmo comando sem `--simular`, com `GEMINI_API_KEY` no ambiente (nunca em arquivo). O script recusa gerar sem estimativa prévia, soma o gasto real (`real: true`) e **para com código 4 ao passar de 1,5x o estimado**: pare e pergunte. Outro modo ou tamanho é estimativa nova.
4. Sem chave: só `--simular`; diga no final que a chave permitiria gerar (a chamada real foi testada só contra servidor falso). Primeira geração real: 1 imagem em 1K antes do lote.

## Prompts

`ia.py` monta o prompt em inglês; descreva a cena com material e luz concretos, espaço vazio onde o produto entra e câmera igual à da foto (perspectiva diferente deixa o recorte falso). Sem texto, logo, outros produtos nem mãos. Bloqueio de segurança = resposta sem imagem: reescreva a descrição.

## Conferir e avisar

1. `contato.py fotos/recortes fotos/ia --saida fotos/contato_ia.jpg`, com o original ao lado: forma, número de peças, cor, estampa, rótulo, logo, proporção. Zoom no texto.
2. Diferença: gere de novo (2 a 3 gerações por imagem é normal) ou volte a `cena`; se não some, não publique.
3. Diga, em uma linha por imagem, **o que a IA mudou**, mesmo com a imagem bonita.
4. Cada arquivo de IA tem SynthID e linha em `licencas.md` (modelo, termos, e `PRODUTO REDESENHADO PELA IA` no modo `produto`). Plataformas pedem rótulo de "conteúdo gerado por IA": avise. Direito autoral sobre imagem gerada varia por país: não prometa exclusividade.
5. Nada de pessoa real reconhecível, menor, marca ou logotipo de terceiros. Marketplace: foto principal sempre real; IA só nas seguintes, rotuladas.

## Fundos de banco (sem IA)

Skill `acervo` (`acervo.py buscar imagem "..."` e `texturas`, preferindo CC0): `baixar` registra a licença em `licencas.md`; use o arquivo como `padronizar.py --fundo`. Evite pessoa e marca de terceiros.
