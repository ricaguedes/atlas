# Cor e tipografia da marca

Leia no passo 2, ao montar a paleta e escolher fontes de cada direção.

## Por que OKLCH

Em OKLCH, L é a luminosidade que o olho percebe: girar a matiz (H) mantendo L e C dá cores de mesmo "peso", o que HSL não garante (amarelo e azul com o mesmo L do HSL parecem de claridades muito diferentes). O `paleta.py` gira a matiz em OKLCH e reduz o croma até a cor caber no sRGB da tela.

## Harmonias: qual usar

| harmonia | giro | clima | use quando |
|---|---|---|---|
| monocromática | 0° (só L e C) | calmo, sóbrio, premium | marca de uma cor; luxo; serviço sério |
| análoga | ±30° | coeso, natural, acolhedor | comida, natureza, bem-estar, artesanal |
| complementar | 180° | contraste, energia, destaque forte | varejo, promoção, esporte; destaque pequeno (10%) |
| complementar dividida | 150° e 210° | contraste com menos tensão | quando a complementar fica agressiva |
| tríade | 120° e 240° | vivo, lúdico | infantil, educação, entretenimento; uma domina, as outras são pontuais |

Com duas cores dadas, o `paleta.py` diz que harmonia elas formam. "Fora de harmonia clássica" não é erro: confira na folha se o par conversa.

## 60-30-10

- **60%** fundo e neutros (tingidos com a matiz da marca, croma ~0,012): o que o olho vê mais.
- **30%** cor da marca: títulos, blocos, cabeçalho, embalagem.
- **10%** destaque: CTA, preço, palavra-chave, ícone ativo. Nunca fundo de bloco grande.

A folha (`--html`) mostra a faixa 60-30-10 e um bloco de exemplo em claro e escuro: julgue a proporção olhando.

## Acessibilidade

- Texto ≥ 4,5:1; texto grande, ícone, borda e gráfico ≥ 3:1. O `paleta.py` mede os pares de papéis e sugere o tom da mesma matiz que passa.
- O logo é isento da regra de contraste do WCAG, mas a versão usada pequena (favicon, avatar) precisa de ≥ 3:1 com o fundo para ser vista.
- Cor nunca é o único sinal. Evite par vermelho × verde como única diferença (≈ 8% dos homens têm alguma deficiência de cor); diferencie também por claridade.
- Cor da marca média (L ~0,55–0,70) raramente segura texto branco nem preto: o botão usa um tom mais escuro da mesma matiz (`botao` na saída) e a cor original fica para áreas grandes e vídeo.

## Psicologia das cores (com cautela)

Associações culturais, não leis; mudam com o país, a época e o que os concorrentes usam. Use para **não** comunicar o oposto do que quer, e decida pela diferença em relação aos concorrentes.

| família | associações comuns | setores onde aparece muito |
|---|---|---|
| vermelho | urgência, apetite, paixão | comida rápida, promoção, varejo |
| laranja | energia acessível, alegria | varejo popular, infantil, entrega |
| amarelo | otimismo, atenção, preço | promoção, sinalização; difícil como texto |
| verde | natureza, saúde, dinheiro | alimentação natural, finanças, agro |
| azul | confiança, técnica, calma | banco, saúde, tecnologia, seguro (saturado de concorrentes) |
| roxo | criatividade, luxo, místico | beleza, educação, tecnologia |
| rosa | cuidado, afeto, jovem | beleza, confeitaria, moda |
| marrom | terra, ofício, conforto | café, chocolate, madeira, couro |
| preto | sofisticação, força | moda, luxo, tecnologia |
| branco e neutros | limpeza, espaço | saúde, minimalismo; precisam de um acento |

Setor saturado de uma cor (azul em clínica, verde em orgânico): ou fuja dela, ou use-a num tom e numa proporção que nenhum concorrente usa.

## Impressão

Hex é cor de tela. Para gráfica: peça o CMYK (ou Pantone) equivalente à gráfica e aprove em prova impressa; cor muito saturada (verde-limão, rosa choque, azul elétrico) sai mais apagada no papel. Registre os valores aprovados no manual.

## Tipografia de marca

- **Papéis:** fonte do nome (pode ser só no logo, já em curvas), fonte de título e fonte de texto. Na maioria, 2 famílias bastam; a do logo pode ser a de título.
- **Par que funciona:** contraste claro de caráter (serifa + sans; grotesca pesada + humanista leve) ou uma família só com pesos bem distintos. Duas sans parecidas = erro aparente.
- **Pela personalidade:** serifa de alto contraste (luxo, editorial), serifa suave ou "soft" (acolhedor, artesanal), grotesca (direto, urbano), geométrica (técnico, moderno; a mais comum, logo a mais genérica), humanista (próximo, legível), slab (robusto, popular), manuscrita (só no logo ou numa palavra; nunca em texto corrido).
- **Teste com o nome real** e com acentos (ç, ã, é): letra estranha no nome (g, R, Q, a) muda tudo. Compare 3 fontes com o nome escrito antes de escolher.
- **Pesos:** confira quais existem (Google Fonts mostra); registre os usados no rascunho de tokens (`--fonte-titulo "Família:600,700"`).
- **Licença:** Google Fonts é SIL OFL 1.1 ou Apache 2.0 (uso comercial, logo, site, app e impressão liberados; não vender a fonte isolada; manter o `OFL.txt` se redistribuir o arquivo). Baixe pelo `acervo`, que grava a linha em `licencas.md`. Fonte comercial: confira se a licença cobre desktop (logo e impressos), web e app; muitas cobram separado. Fonte "grátis para uso pessoal" não serve para marca.
- O nome no logo é desenhado uma vez e vira curva: depois disso a fonte não precisa estar instalada em lugar nenhum. Título e texto do site e dos vídeos dependem da fonte instalada ou servida (skill `design`).
