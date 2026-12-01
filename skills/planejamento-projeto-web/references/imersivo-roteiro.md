# Site imersivo: roteiro antes de qualquer mídia (fases 1 e 3)

Leia quando o pedido for site ou landing onde a rolagem conta a história (vídeo que anda com a rolagem, hero em camadas, "estilo Apple", scrollytelling). Loja, sistema e painel continuam no fluxo normal; podem ganhar no máximo um hero imersivo.

Página imersiva com cara de IA erra de dois jeitos: bonita e esquecível, ou cheia de efeito com texto ilegível e as mesmas seis seções de sempre. A ordem abaixo evita os dois. **Nada é gerado, baixado ou pago antes de `docs/IMERSIVO.md` pronto e `impressao.py checar` aprovado.**

## 1. Perguntas que só esta modalidade tem

Junte à entrevista da fase 1 (pule o que o estúdio ou o pedido já responderam):
1. Clima em 3 a 5 palavras e até 3 referências de **qualquer meio** (filme, disco, loja, revista). Site como referência leva a copiar site.
2. A sequência que a pessoa imagina, nas palavras dela: o que vem primeiro, o que vem depois, o que fica por último.
3. Onde é calmo e onde é intenso; e **o único momento que a visita deve lembrar**.
4. Uma coisa que este site faz e nenhum que ela viu faz (semente do movimento-assinatura). "Ser marcante" não vale.
5. Quão longe do minimalista-premium: brutalista, maximalista, divertido, retrô (de uma década certa), denso, editorial ou minimalista.
6. O que já existe: fotos, vídeos, produto, kit de marca. Material real vence gerado.

Usuário delegou ("decide você"): escreva as respostas como **decisões autorais**, marque `Autoral por delegação` no topo do `IMERSIVO.md` e siga sem nova rodada. Nunca invente citação do cliente.

## 2. Jornada: 4 a 7 batidas

Cada batida é uma mudança no que a pessoa sabe ou sente (reconhecimento, tensão, virada, prova, escolha, compromisso). Seção que não serve a nenhuma batida sai, por mais bonita que seja a imagem.

## 3. Curva de sentimento, pico e frase

- Uma linha por batida: **o sentimento, depois o que na tela causa**. O nome do dispositivo só aparece na causa.
- Duas batidas vizinhas com o mesmo sentimento: uma é enchimento; corte ou mude.
- **Um pico só.** Ele leva o melhor material, o maior trecho de rolagem e um **silêncio antes** (batida calma ou tela quase vazia). Três picos = nenhum. Escreva o pico como a pessoa contaria a um amigo, com antes e depois.
- Frase obrigatória: "é o site onde ___", preenchida com algo que **aconteceu com quem visita**, não com nome de efeito ("tem vídeo" não serve; "você rola e a massa cresce enquanto o relógio conta as horas" serve). A assinatura costuma morar nela.
- O fim **resolve e fica**: a última tela para com conteúdo. Página que termina num rodapé que só começa, ou num palco vazio, apaga o pico.
- Silêncio planejado é anotado (vira `data-silencio` no ato, para a verificação não acusar rolagem morta).

## 4. Gramática da página (escolha uma; não misture)

O mundo (paleta, fotos) muda a cara; a gramática muda o que a página **é**. Duas páginas na mesma gramática parecem parentes mesmo com paletas opostas. O `filme` é o padrão para onde tudo escorrega: escolhê-lo exige dizer no plano por que as outras não serviram.

| gramática | serve para | proíbe | nav · rosto · fecho |
|---|---|---|---|
| `filme` | um argumento linear, produto ou lançamento | sequência visível, corte seco de chão, cara de ferramenta | barra mínima · scrub em tela cheia · ato fixo com o CTA |
| `capitulos` | método, manifesto, história, substância | scrub em mais de 1 capítulo, chão que interpola, CTA ímã | folio na margem · página de título (tipo + objeto) · colofão com o pedido em texto corrido |
| `superficie` | software: a demo é o argumento | barra de marketing, foto de fundo, título gigante, painel falso | a interface do produto é a nav · produto já em uso · um campo de verdade |
| `mundo` | viagem por um lugar real (cadeia, processo físico) | qualquer borda de seção, cortes, trilho | mapa clicável · posição dentro do mundo · chegada a um lugar |
| `poster` | marca cuja força é uma frase | foto de fundo, scrub, cartões, efeito decorativo | a marca dentro da composição · uma palavra na tela toda · o menor texto do site |
| `galeria` | catálogo, cardápio, portfólio, variações | argumento fixo, frase de efeito no rótulo | índice que pula · o objeto 1 já rotulado · último objeto ou pedido em forma de rótulo |
| `dividido` | comparação: antes e depois, manual e automático | tela cheia antes da virada, texto centralizado | o divisor é a nav · 50/50 já na 1ª tela · o divisor colapsa e um lado vence |
| `cortes` | energia: evento, esporte, moda, bebida | fixo, pausa, ato acima de 1,4 tela, entrada lenta | barra alta e barulhenta · corte antes de assentar · último corte é o CTA |

- `mundo` é o caro e o frágil (um voo contínuo sem emenda): só quando o pedido é literalmente "uma viagem contínua". Nas outras, variar o dispositivo esconde o corte de graça.
- `superficie` exige lógica real com dados de exemplo **rotulados como exemplo**; imagem ou div fingindo painel é proibido.
- `cortes` proíbe fixo, mas o pico pede tempo: segure o pico no **cromo fixo** (a barra) enquanto os atos curtos seguem passando.
- Gramática nova vale se tiver proibições, nav, sequência e fecho próprios (`nova:<nome>`); nome novo sozinho não conta.

## 5. Movimento-assinatura

Uma interação feita só para este site, em código da página (lendo `--p` ou o estado do motor), nunca mudança de parâmetro do motor. Conta: um relógio ou medidor preso ao quadro real do vídeo; um desenho técnico que se traça com a rolagem; um controle único que muda a luz da página inteira; um recibo que soma o argumento conforme a pessoa passa; letras da marca que o ponteiro separa e que voltam ao lugar. Não conta: holofote recolorido, inclinação 9 em vez de 6, mais um scrub, mais cartões no trilho, outra curva de easing. Teste: descreva a quem viu os sites anteriores; se soar como algo que o kit já faz, não é assinatura.

## 6. Portão de impressão digital (anti-repetição)

Antes de escrever marcação, preencha `docs/impressao.json` (`python3 <skills>/planejamento-projeto-web/scripts/impressao.py modelo`) e rode `impressao.py checar docs/impressao.json`. O script compara com os sites já entregues de **todos os clientes** do estúdio (`--so-cliente` limita) e confere a partitura:
- difere de **cada** site anterior em pelo menos 4 de 6: gramática, nav, rosto, forma (dispositivos na ordem + total de telas), fecho, assinatura;
- forma com pelo menos 4 famílias, nenhuma família duas vezes seguida, no máximo 2 `scrub`.
Reprovou: mude o plano, nunca o registro. Registro vazio: é o primeiro site, siga.

## 7. Partitura: um dispositivo por batida

| família | o que a mão faz | regra |
|---|---|---|
| `scrub` | gira o tempo de um vídeo | máx. 2 por página; 2,2 a 3 telas; um movimento de câmera só |
| `fixo` | o quadro para e o conteúdo avança | mín. 1,2 tela; deixas que se cruzam; pico costuma ser fixo |
| `trilho` | rolagem vertical vira viagem lateral | ~1 tela por item + 1; sobra ≥ meia tela de largura; título e fecho dentro do trilho |
| `revela` | recorte que come a imagem (`clip-path`) | mudança de estado, sempre grande; íris no máximo 1 vez |
| `cinetico` | título monta por linhas | 1 por ato; linhas quase sempre, letras quase nunca |
| `planos` | camadas em taxas diferentes | 10 a 30% de diferença entre vizinhas; texto corrido nunca em plano móvel |
| `contador` | número que chega | **só número real verificado**; marca fictícia ou nova não tem contador |
| `fluxo` | seção comum que entra uma vez | o descanso entre os fixos; burocracia (ficha, FAQ) sempre aqui |
| `ponteiro` | inclinação, ímã, luz seguindo o mouse | só ponteiro fino; tempero, 1 ou 2 por página; nunca carrega sentido sozinho |

Escreva a tabela **batida · sentimento · dispositivo · por quê** e confira: as proibições da gramática valem; o pico tem o maior trecho por margem visível e o ato antes dele é mais calmo; cada ato ganha o seu trecho (8 a 14 telas é referência para página longa, não cota; galeria e editorial ficam curtos). Ato com mais de um motivo de existir: diga em uma frase qual é o motivo; o resto é apoio.

## 8. O que gravar

`docs/IMERSIVO.md` (mostre ao usuário, ou registre se houve delegação): respostas da §1, jornada, curva, pico, silêncios, frase, gramática e por que as outras perderam, assinatura, partitura e o resultado do `impressao.py checar`. `docs/impressao.json` acompanha.
