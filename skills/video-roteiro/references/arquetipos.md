# Arquétipos de estrutura

Escolha um. Os percentuais são do tempo total; os planos de cada beat somam o que está na coluna. Para 30 s, 100% = 30 s. Ajuste ao `duracao_alvo_s`, nunca ao contrário.

## 1. Venda curta (padrão para anúncio e reels de produto)

`caminho`: motion ou editar. 15 a 45 s.

| beat | tempo | planos | o que faz |
|---|---|---|---|
| gancho | 0 a 1,5 s (≈8%) | 1 | mostra o problema, o resultado ou uma pergunta, já com movimento e texto na tela |
| problema | 15% | 1 a 2 | a dor em uma imagem concreta, sem explicar demais |
| solução | 25% | 2 a 3 | o produto resolvendo, mostrado em uso |
| prova | 30% | 2 a 3 | número, depoimento, antes/depois, material real (rota `material` se existir) |
| CTA | 2 a 3 s (≈12%) | 1 | uma ação só, igual ao `cta` do brief; último quadro parecido com o primeiro para fechar o loop |

Sem prova real, não invente: encurte o vídeo e dê o tempo à solução.

## 2. História com personagem em 3 atos (3D)

`caminho`: 3d. 25 a 60 s. Máximo 2 personagens falantes, 1 cenário por ato.

| ato | tempo | planos | o que faz |
|---|---|---|---|
| 1. Situação e desejo | 25% | 2 a 3 | apresenta o personagem no seu dia e o que ele quer ou o que dá errado. A 1ª fala já é o gancho (queixa, pergunta, surpresa) |
| 2. Conflito e virada | 50% | 3 a 5 | tentativa que falha, depois a descoberta do produto ou jeito novo. A virada é um plano de câmera diferente dos outros (aproximação, órbita) |
| 3. Resolução e CTA | 25% | 2 a 3 | resultado visível (expressão, cenário arrumado, número), depois o CTA falado pelo personagem |

- Narrador conecta saltos de tempo ("Até que…", "Em uma semana…"); o personagem fala emoção, o narrador fala fato.
- Cada plano 3D usa uma ação simples do personagem e um enquadramento: close para emoção, médio para ação, aberto para situar.
- Plano de IA só para o que o rig não faz (mão de outra pessoa, objeto complexo, cena real).

## 3. Tutorial

`caminho`: motion ou editar. 30 a 60 s.

| beat | tempo | planos | o que faz |
|---|---|---|---|
| promessa | 10% | 1 | "Em 30 segundos você aprende a X": o resultado final aparece primeiro |
| passos | 70% | 3 a 5 | 1 passo = 1 plano = 1 verbo no imperativo. Número do passo na tela. Mostre a tela ou a mão fazendo |
| resultado | 10% | 1 | o antes/depois ou o produto pronto |
| CTA | 10% | 1 | salvar, seguir ou o `cta` do brief |

Mais de 5 passos: divida em dois vídeos e avise o usuário.

## 4. Lançamento

`caminho`: motion, editar ou 3d. 15 a 30 s.

| beat | tempo | planos | o que faz |
|---|---|---|---|
| teaser | 15% | 1 | enigma ou contagem: algo vai chegar, sem mostrar tudo |
| revelação | 20% | 1 | o produto inteiro, corte de impacto ou movimento forte, nome na tela |
| destaques | 40% | 3 | três qualidades, um plano cada, 1 número ou 1 adjetivo concreto por plano |
| disponibilidade e CTA | 25% | 1 a 2 | onde e quando comprar (data/preço do brief), uma ação |

## 5. Material gravado (editar e vfx)

`caminho`: editar ou vfx. A estrutura sai do que foi gravado, não de uma proporção fixa.

| beat | o que faz |
|---|---|
| gancho | a frase ou o gesto mais forte do material, mesmo que venha do meio da gravação; vai para o 1º plano |
| corpo | o corte da fala (`plano/edl.json`) como um plano só, com b-roll (`arquivo#ini-fim`) cobrindo os trechos sem imagem boa |
| efeito (vfx) | o plano com o campo `vfx` é o ponto alto: coloque-o onde o interesse cai, não no gancho |
| CTA | cartela `motion` de 2 a 3 s com o `cta` do brief |

Duração total = soma dos cortes aprovados, ajustada ao `duracao_alvo_s` (±15%); se o material bom é menor ou maior, diga ao usuário em vez de esticar ou cortar fala.

## Ritmo e retenção (vale para todos)

- Decisão de ficar ou sair acontece em 1,4 a 2,3 s: o gancho não espera apresentação.
- Mudança visual (corte, zoom, texto novo) a cada 1,5 a 3 s; um único foco por plano.
- Plano mais lento só no beat de emoção ou de prova, nunca no gancho.
- Dê respiro de 0,3 a 0,5 s antes da virada e antes do CTA.
- Texto da tela não repete a fala inteira: pega a palavra-chave.
- Heurística, não lei: se o `objetivo` pedir outra coisa (institucional calmo, por exemplo), alongue o ritmo e diga ao usuário.
