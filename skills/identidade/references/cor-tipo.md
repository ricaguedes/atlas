# Cor e tipografia da marca

O `paleta.py` gira a matiz em OKLCH (mesmo L = mesma claridade percebida, o que HSL não garante) e reduz o croma até caber no sRGB.

## Harmonias: qual usar

| harmonia | giro | clima | use quando |
|---|---|---|---|
| monocromática | 0° (só L e C) | calmo, sóbrio, premium | marca de uma cor; luxo; serviço sério |
| análoga | ±30° | coeso, natural, acolhedor | comida, natureza, bem-estar, artesanal |
| complementar | 180° | contraste, energia, destaque forte | varejo, promoção, esporte; destaque pequeno (10%) |
| complementar dividida | 150° e 210° | contraste com menos tensão | quando a complementar fica agressiva |
| tríade | 120° e 240° | vivo, lúdico | infantil, educação, entretenimento; uma domina, as outras são pontuais |

Com duas cores dadas, o `paleta.py` diz a harmonia; "fora de harmonia clássica" não é erro: julgue na folha.

## 60-30-10

- **60%** fundo e neutros (tingidos com a matiz da marca, croma ~0,012).
- **30%** cor da marca: títulos, blocos, cabeçalho, embalagem.
- **10%** destaque: CTA, preço, palavra-chave. Nunca fundo de bloco grande.

Julgue a proporção olhando a folha (`--html`), em claro e escuro.

## Acessibilidade

- Texto ≥ 4,5:1; texto grande, ícone, borda e gráfico ≥ 3:1 (o `paleta.py` mede e sugere o tom que passa). Logo é isento do WCAG, mas a versão pequena (favicon, avatar) precisa de ≥ 3:1 com o fundo.
- Vermelho × verde nunca como única diferença: diferencie também por claridade.
- Cor da marca média (L ~0,55–0,70) raramente segura texto branco ou preto: o botão usa o tom mais escuro da mesma matiz (`botao` na saída); a original fica para áreas grandes e vídeo.

## Psicologia das cores (com cautela)

Associações culturais, não leis. Use para **não** comunicar o oposto, e decida pela diferença em relação aos concorrentes.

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

## Impressão

Hex é cor de tela: peça à gráfica o CMYK (ou Pantone) e aprove em prova impressa; cor muito saturada sai apagada no papel. Registre os valores aprovados no manual.

## Tipografia de marca

- **Papéis:** nome (pode ser só no logo, em curvas), título e texto; 2 famílias bastam, a do logo pode ser a de título.
- **Par:** contraste claro de caráter (serifa + sans; grotesca pesada + humanista leve) ou uma família com pesos bem distintos. Duas sans parecidas = erro aparente.
- **Pela personalidade:** serifa de alto contraste (luxo, editorial), serifa suave ou "soft" (acolhedor, artesanal), grotesca (direto, urbano), geométrica (técnico, moderno; a mais comum, logo a mais genérica), humanista (próximo, legível), slab (robusto, popular), manuscrita (só no logo ou numa palavra; nunca em texto corrido).
- **Teste com o nome real** e acentos (ç, ã): compare 3 fontes com o nome escrito antes de escolher.
- **Pesos:** confira quais existem; registre os usados no rascunho de tokens (`--fonte-titulo "Família:600,700"`).
- **Licença:** Google Fonts (OFL/Apache) libera uso comercial, logo, site, app e impressão; não vender isolada; manter o `OFL.txt` se redistribuir. Fonte comercial: confira se cobre desktop, web e app (muitas cobram separado). "Grátis para uso pessoal" não serve para marca.
- O nome no logo vira curva: a fonte não precisa estar instalada depois. Título e texto do site e vídeos dependem da fonte servida (skill `design`).
