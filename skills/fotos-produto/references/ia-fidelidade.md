# IA em foto de produto: cena, fidelidade e custo

Leia antes de qualquer geração por IA. Conferido em 30/11/2026. API, modelos, preços e chave: `<skills>/video-ia/references/api-gemini.md` (fonte única; `ia.py` usa o mesmo código e a mesma tabela de preços). Modelo padrão: `gemini-nano-banana-2.1` (US$ 0,034 por imagem 1K; entrada de imagem de referência ≈ US$ 0,0008). Proporções de imagem aceitas: 1:1, 5:4, 4:5, 16:9, 9:16, 3:2, 2:3 (o `ia.py` escolhe a mais próxima do destino).

## Por que `cena` primeiro

Modelos de imagem reinterpretam o produto. Em benchmark público de e-commerce (4.250 gerações, 2026), o melhor modelo base manteve o produto totalmente fiel em apenas 29% dos casos; falhas: logo/texto deformado (20%), peça faltando ou mudada (12%), estampa redesenhada (11%), cor trocada (8%). Fórum oficial do Gemini também relata logo alterado mesmo pedindo "idêntico". Texto impresso, rótulo, estampa, detalhe pequeno e número de peças são os primeiros a errar.

| modo | o que a IA faz | fidelidade | quando |
|---|---|---|---|
| `ia.py cena` + `padronizar.py --fundo` | só o fundo (mesa, mármore, luz), **sem produto**; o recorte real entra por cima | 100% (pixels reais) | padrão para post, story, loja, capa de catálogo |
| `ia.py produto` | recebe o recorte como referência e refaz o produto na cena | **não garantida** | lifestyle/mockup que o usuário pediu; nunca marketplace principal |
| API especializada (opcional) | ex.: fal `bria/product-shot` (~US$ 0,04, treinado em dados licenciados) ou `bria/replace-background` | melhor que prompt genérico, ainda não garantida | usuário quer cena integrada sem GPU; rode `fal_run.py --simular` da `video-vfx` e confira a licença do modelo |

Combine: cena gerada por `cena` + `--sombra contato` no `padronizar.py` dá integração boa (sombra sob a base) sem arriscar o produto.

## Fluxo com custo

1. `ia.py cena "<descrição>" --destino instagram-feed --variacoes 2 --simular` (ou `produto <recortes> --cena "…"`). Sem rede nem chave: grava item `real: false` em `plano/custo.json` (etapa `fotos-produto`), cria placeholder `simulado: true`.
2. Mostre ao usuário o total estimado e **espere o OK**. `orcamento_usd: 0` no `plano/brief.json` = não use IA (o script recusa).
3. Mesmo comando sem `--simular`, com `GEMINI_API_KEY` no ambiente (nunca em arquivo). O script recusa gerar sem estimativa prévia, soma o gasto real (`real: true`) e **para com código 4 ao passar de 1,5x o estimado**: pare e pergunte. Estimativa nova de outro modo ou outro tamanho é item separado.
4. Chave ausente: tudo roda só em `--simular`; diga no final que a chave permitiria gerar de verdade. A chamada real do `ia.py` foi testada só contra um servidor falso local (sem chave), como a `video-ia`.
5. Primeira geração real de um projeto: 1 imagem em 1K antes do lote.

## Prompts

`ia.py` monta o prompt em inglês (o modelo é avaliado em inglês). Descreva a cena em português ou inglês; use materiais e luz concretos:

- cena: `"mesa de madeira clara, luz de janela à esquerda, folha de eucalipto fora do centro"`. Peça espaço vazio onde o produto entra; evite objetos grandes no centro. Câmera: de frente ou levemente de cima, igual à foto do produto (perspectiva diferente deixa o recorte falso).
- produto: o prompt já manda "manter idêntico (forma, cor, material, acabamento, estampa, texto, logo), não adicionar, remover nem melhorar". Mesmo assim confira.
- Sempre: sem texto, sem logo, sem outros produtos, sem mãos (a menos que peça). Bloqueio de segurança = resposta sem imagem: reescreva a descrição.

## Conferir e avisar

1. `contato.py fotos/recortes fotos/ia --saida fotos/contato_ia.jpg` e olhe com o original ao lado: forma, número de peças, cor, estampa, rótulo, tampa ou zíper, logo, proporção. Zoom no que tem texto.
2. Achou diferença: gere de novo (descartar é esperado: 2 a 3 gerações por imagem) ou volte ao modo `cena`. Diferença que não some: não publique.
3. Diga ao usuário, em uma linha por imagem, **o que a IA mudou** ("o texto do rótulo saiu ilegível", "a cor ficou 10% mais clara"), mesmo quando a imagem está bonita.
4. Cada arquivo de IA tem SynthID e linha em `licencas.md` (modelo, termos, e `PRODUTO REDESENHADO PELA IA` no modo `produto`). Plataformas de anúncio pedem rótulo de "conteúdo gerado por IA": avise. Direito autoral sobre imagem gerada varia por país: não prometa exclusividade.
5. Nada de pessoa real reconhecível, menor, marca ou logotipo de terceiros.
6. Marketplace: a foto principal é sempre a real, em fundo branco. IA fica nas fotos seguintes, rotuladas conforme a regra da plataforma.

## Fundos de banco (sem IA)

Cena e textura reais, com licença: skill `acervo` (`acervo.py buscar imagem "white marble surface, soft window light"` e `texturas`, preferindo CC0 como Poly Haven e ambientCG). `baixar` registra a licença em `licencas.md`; use o arquivo como `padronizar.py --fundo`. Pessoa em primeiro plano e marca de terceiros no fundo: evite.
