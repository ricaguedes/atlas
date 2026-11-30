# Arquétipos de estrutura

Escolha um. Percentuais do tempo total (os planos do beat somam a coluna), ajustados ao `duracao_alvo_s`, nunca ao contrário.

## 1. Venda curta (padrão para anúncio e reels de produto)

`caminho`: motion ou editar. 15 a 45 s.

| beat | tempo | planos | o que faz |
|---|---|---|---|
| gancho | 0 a 1,5 s (≈8%) | 1 | problema, resultado ou pergunta, já com movimento e texto |
| problema | 15% | 1 a 2 | a dor numa imagem concreta |
| solução | 25% | 2 a 3 | o produto resolvendo, mostrado em uso |
| prova | 30% | 2 a 3 | número, depoimento, antes/depois, material real (rota `material` se existir) |
| CTA | 2 a 3 s (≈12%) | 1 | uma ação, o `cta` do brief; último quadro parecido com o primeiro (loop) |

Sem prova real, não invente: encurte o vídeo e dê o tempo à solução.

## 2. História com personagem em 3 atos (3D)

`caminho`: 3d. 25 a 60 s. Máximo 2 personagens falantes, 1 cenário por ato.

| ato | tempo | planos | o que faz |
|---|---|---|---|
| 1. Situação e desejo | 25% | 2 a 3 | o personagem no seu dia e o que quer ou dá errado; a 1ª fala já é o gancho |
| 2. Conflito e virada | 50% | 3 a 5 | tentativa que falha, depois a descoberta; a virada tem câmera diferente (aproximação, órbita) |
| 3. Resolução e CTA | 25% | 2 a 3 | resultado visível (expressão, cenário arrumado, número), depois o CTA falado pelo personagem |

- Narrador conecta saltos de tempo e fala fato; o personagem fala emoção.
- Cada plano 3D: uma ação simples e um enquadramento (close emoção, médio ação, aberto situar).
- Plano de IA só para o que o rig não faz (mão de outra pessoa, objeto complexo, cena real).

## 3. Tutorial

`caminho`: motion ou editar. 30 a 60 s.

| beat | tempo | planos | o que faz |
|---|---|---|---|
| promessa | 10% | 1 | o resultado final aparece primeiro |
| passos | 70% | 3 a 5 | 1 passo = 1 plano = 1 verbo no imperativo, número na tela, mão ou tela fazendo |
| resultado | 10% | 1 | o antes/depois ou o produto pronto |
| CTA | 10% | 1 | salvar, seguir ou o `cta` do brief |

Mais de 5 passos: divida em dois vídeos e avise o usuário.

## 4. Lançamento

`caminho`: motion, editar ou 3d. 15 a 30 s.

| beat | tempo | planos | o que faz |
|---|---|---|---|
| teaser | 15% | 1 | enigma ou contagem, sem mostrar tudo |
| revelação | 20% | 1 | o produto inteiro, corte de impacto, nome na tela |
| destaques | 40% | 3 | três qualidades, um plano cada, 1 número ou adjetivo concreto |
| disponibilidade e CTA | 25% | 1 a 2 | onde e quando comprar (data/preço do brief), uma ação |

## 5. Material gravado (editar e vfx)

`caminho`: editar ou vfx. A estrutura sai do que foi gravado.

| beat | o que faz |
|---|---|
| gancho | a frase ou o gesto mais forte, mesmo do meio da gravação, no 1º plano |
| corpo | o corte da fala (`plano/edl.json`) como um plano só, com b-roll (`arquivo#ini-fim`) cobrindo trechos sem imagem boa |
| efeito (vfx) | o ponto alto: onde o interesse cai, não no gancho |
| CTA | cartela `motion` de 2 a 3 s com o `cta` do brief |

Duração = soma dos cortes aprovados, ±15% do `duracao_alvo_s`; material bom menor ou maior: diga ao usuário em vez de esticar ou cortar fala.

## Ritmo e retenção (vale para todos)

- Ficar ou sair se decide em 1,4 a 2,3 s: o gancho não espera apresentação.
- Plano mais lento só no beat de emoção ou de prova, nunca no gancho.
- Respiro de 0,3 a 0,5 s antes da virada e antes do CTA.
- Texto da tela pega a palavra-chave, não a fala inteira.
- Heurística: `objetivo` calmo (institucional) pede ritmo mais longo; diga ao usuário.
