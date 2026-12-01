# Estruturas de layout

Leia ao montar os 3 rascunhos e quando o usuário pedir "outro layout". Rascunho diferente = **estrutura** diferente (onde fica o dominante, como o texto se apoia), nunca a mesma estrutura em outra cor. As 3 primeiras são as do `arte.py` (`--layout`); as outras são variações que se montam com elas e com o conteúdo.

## As 3 do `arte.py`

| `--layout` | estrutura | dominante | use quando | evite quando |
|---|---|---|---|---|
| `foto` | foto sangrada na peça toda; faixa sólida da marca com o texto (base no retrato, metade esquerda no paisagem) | a foto | a foto é boa, real e conta a história sozinha (produto, ambiente, prato) | foto fraca, de banco genérico ou abaixo do dpi |
| `tipo` | campo limpo com a chamada grande na cor da marca; foto em tira sangrada embaixo (ou à direita) | a chamada | a mensagem é a força (novidade, aviso, data, frase de marca) ou não há foto boa | chamada longa (> 7 palavras) |
| `oferta` | metade foto, metade bloco da marca; a oferta (`destaque`) vira o nível 1 e a chamada o 2 | a oferta | preço, desconto, condição ou prazo decidem a compra | não há oferta concreta (sem `destaque` vira um split simples) |

## Variações (mesmas regras, outra montagem)

- **Split 50/50 paisagem**: foto de um lado, texto do outro; banner de site e cartão. É o `foto`/`oferta` em peça larga.
- **Faixa**: cor sólida atravessando a peça com 1 linha forte (data, oferta); bom em cartaz e banner lido de longe.
- **Moldura de respiro**: foto recortada (produto sem fundo, da `fotos-produto`) flutuando num campo amplo da cor de fundo; peça de luxo e lançamento.
- **Grade de produtos**: 2–4 itens iguais em módulos; cardápio e catálogo de 1 página. Precisa de leitura F e preços alinhados; mais de 4 itens pede folder.
- **Cardápio em F**: títulos de seção à esquerda, preço alinhado à direita, uma família de fonte em 2 pesos.

## Folder 3 painéis (tipo carta)

Face externa, da esquerda para a direita: **aba** (dobra para dentro; a mais estreita) · **contracapa** · **capa**. Face interna: **painel 1** · **painel 2** · **painel 3** (o verso da aba).
- Capa: uma das 3 estruturas (foto, tipo ou oferta), com a mensagem única.
- Aba: é o que a pessoa vê ao abrir a capa: o gancho para abrir o resto ("Como encomendar", "Por que nós").
- Contracapa: marca, endereço, horário, contato e CTA; costuma ser o painel escuro (`"escuro": true`).
- Internos: um assunto por painel; um deles pode ser escuro para criar ritmo (o da oferta ou do kit).
- Texto não atravessa o vinco; foto pode atravessar só se o corte no vinco não estragar o assunto.

## Cartão de visita

- Frente = marca (logo ou nome + 1 linha); verso = pessoa e contato. Nada de lista de serviços.
- Frente com foto só se a foto for a marca (produto icônico, fachada); senão `tipo` com a cor da marca.
- Verso: nome em N2, cargo e contatos em N3, QR à direita se houver link.

## Anúncio estático

- 1:1 e 4:5: `foto` (produto real) ou `oferta` (promoção). 9:16: respeite a zona segura (o texto fica no meio da tela).
- Estrutura: gancho visual ou oferta → prova (foto real, número verdadeiro) → CTA visual.

## Clichês que não são estrutura

Explosão "OFERTA", moldura em volta da peça, fitas e estrelas decorativas, mockup 3D falso, mosaico de 6 fotos, texto em arco, tudo centralizado em pilha.
