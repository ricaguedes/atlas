# Cardápio de técnicas

Leia ao montar os lotes do passo 4 (uma técnica por lote) e ao desdobrar o conceito escolhido. Cada técnica vira um prompt de lote: técnica + brief + fatos + insight + estímulo sorteado, **sem** os outros lotes.

| técnica | como usar na LLM | quando |
|---|---|---|
| Clichês de propósito | "Liste as 10 ideias que qualquer marca de <segmento> faria em <data>." Saída vira `cliches` (proibidos) | sempre o lote 1 |
| Ideias ruins primeiro | "10 ideias péssimas para o brief"; depois "conserte cada uma mantendo o que ela tem de estranho" | usuário travado ou perfeccionista |
| SCAMPER | 1 ideia por verbo (substituir, combinar, adaptar, ampliar/reduzir, outro uso, eliminar, inverter) aplicado a produto, embalagem, atendimento, horário | produto que já existe, promoção, lançamento |
| Provocação (PO) | Escreva 3 frases absurdas ("a padaria fecha para vender mais"); de cada uma tire o princípio útil e 2 ideias viáveis | segmento saturado, tudo soa igual |
| Entrada aleatória | `sortear.py --tipo palavra` dá 1–3 palavras; force 2 conexões de cada uma com o insight | todo bloqueio; quebra o tom de IA |
| Inversão ("como piorar") | 10 jeitos de fazer a pior campanha ou atendimento → inverta cada um | destravar; revela o que irrita o cliente (insight) |
| Restrição dura | `sortear.py --tipo restricao` (R$ 0, só celular, 1 objeto, sem rosto, só clientes…); toda ideia do lote obedece | pequeno orçamento (quase sempre) |
| Analogia | `sortear.py --tipo analogia` dá um mundo (futebol, novela, oficina…): "como esse mundo resolve <problema>?" e transfira | serviço difícil de mostrar, benefício abstrato |
| Mash-up de formato | cruze o produto com um formato cultural (receita, previsão do tempo, narração de futebol, quiz, unboxing, ASMR) | reels e conteúdo recorrente |
| Personas (6-3-5 simulado) | 5–6 vozes geram sozinhas (avó do bairro, criança de 8 anos, publicitário premiado, concorrente rival, cliente fã, funcionário da madrugada); depois uma rodada constrói sobre a ideia do vizinho | volume com variedade; simula equipe |
| Análise morfológica | tabela de dimensões (formato, personagem, cenário, oferta, tom, canal) × opções; `sortear.py --tipo combinacao` monta 5–10 combinações | campanha com muitas variáveis |
| Mapa mental | centro = produto ou insight; ramos = público, uso, emoção, lugar, tempo, inimigo | passo 2 (fatos) e passo 5 (temas) |
| Caixa do cliente | garimpe frases de clientes, fotos e achados já guardados na pasta do trabalho antes de criar | início de toda sessão de cliente recorrente |
| Como poderíamos…? | 3–5 perguntas abertas em escalas diferentes | passo 1 (enquadrar) |
| Contradição (TRIZ) | escreva a contradição ("quero barato **e** especial") e resolva por segmentar, fazer antes, autoatendimento ou mudar no tempo | oferta ou serviço com conflito claro; fraco para conceito de comunicação |
| Ativo que já existe | use o que o negócio já tem como mídia: fachada, sacola, embalagem, balcão, uniforme, o dono, o bairro | baixo orçamento; conceito "de marca" |
| Baralho de provocações | `sortear.py --tipo provocacao`: cartas próprias da skill (ex.: "exagere o defeito", "tire o produto da cena", "conte do fim para o começo") | sessão empacou; variar lotes |
| Seis chapéus | revise cada conceito por 6 lentes em 6 linhas: fatos, emoção, riscos, benefícios, alternativas, processo | passo 7 (avaliar) |
| 8 variações | 8 ganchos, 8 visuais ou 8 títulos de **um** conceito | passo 8 (desdobrar) |

## Combinação padrão de lotes (padaria, loja, serviço local)

1. clichês de propósito → 2. SCAMPER no produto → 3. provocação ou entrada aleatória (sorteada) → 4. analogia sorteada → 5. restrição sorteada → 6. personas. Sem tempo (modo rápido): 1, 3 e 5.

## Regras do lote

- 6–10 ideias, 1 linha cada, começa com verbo, cita o fato usado (índice).
- Nenhuma ideia repete um item de `cliches`.
- Peça junto a `prob` de cada ideia (chance de outra marca do segmento ter a mesma ideia); prefira manter as de `prob` ≤ 0,3, mas não corte uma boa só pelo número.
- Baralho próprio: nunca copie cartas de baralhos publicados (direitos reservados).
