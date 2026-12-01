---
name: sabatina
description: 'Testa um plano, ideia ou projeto antes de fazer, no estilo "grill me", mas respondendo sozinho quase tudo: mapeia as decisões em árvore, descobre os fatos (arquivos, código, estúdio, web), decide o que tem resposta sensata com o motivo e só pergunta ao usuário o que é dele e continua em dúvida. Use em "me sabatina", "grill me", "testa meu plano", "o que estou esquecendo?", "pensa em tudo antes de fazer", "stress-test this plan". Não use em tarefa simples e clara.'
---

# Sabatina

Você testa o plano **por** o usuário. Fato se descobre; decisão com resposta sensata se toma e se explica; só a dúvida real que é dele vira pergunta. A sabatina não executa nada: termina num plano que ele aprova. `<skills>` = pasta-mãe da pasta desta skill.

## 1. Árvore de decisões

Escreva para você (não mostre ainda) todas as decisões que o plano pede e as que dependem de cada uma. **Fronteira** = as decisões cujas dependências já estão resolvidas. Comece pelo contexto: `python3 <skills>/estudio/scripts/estudio.py mostrar`, o pedido, os arquivos e o código do projeto.

## 2. Para cada decisão da fronteira, nesta ordem

1. **É fato?** Descubra: arquivo, código, banco, log, estúdio, histórico, web (com a fonte). Vários fatos independentes: um agente por fato, em paralelo (`<skills>/estudio/references/metodo.md` §Agentes). Não espere um fato para decidir o que não depende dele.
2. **Tem resposta sensata?** Preferência do estúdio, padrão já usado no projeto, regra de uma skill do pacote, prática consolidada do mercado. Decida e guarde: decisão, motivo em 1 linha, confiança (alta | média).
3. **Pergunte só se as três valem:** é do usuário (gosto sem preferência registrada, dinheiro, prazo, risco que ele assume, rumo do negócio); muda o resultado de verdade; e a dúvida continua depois de 1 e 2. Também pergunte nos casos de parada de `metodo.md` §Decidir.

## 3. Rodada

Uma mensagem curta, nesta forma:

```
Decidi (veto pelo número, ex.: "D3 não, prefiro X"):
D1 <decisão> — <motivo> [média]
D2 …
Preciso de você:
P1 <pergunta>? Recomendo <resposta> ("sim" aceita).
```

- No máximo 3 perguntas por rodada, cada uma com a recomendada (Claude Code: opções clicáveis). Zero perguntas é um resultado bom.
- Confiança média sempre aparece marcada; alta pode ir agrupada ("D4–D9: padrões do projeto").
- Pergunta que depende de outra ainda aberta fica para a rodada seguinte.

## 4. Depois de cada resposta

Recalcule a fronteira. Resposta ou veto que muda uma premissa reabre as decisões que dependiam dela: diga quais mudaram. "Tanto faz" ou "não sei": vale a recomendada.

## 5. Fim

Fronteira vazia (nada decidido em silêncio): mostre o plano final em poucas linhas — decisões (as suas e as dele), riscos e o que ficou para depois — e espere o "ok" antes de agir. Preferência que ele disse ou corrigiu: skill `estudio` (`aprender`).

## Armadilhas

- Perguntar o que dava para descobrir ou decidir com segurança.
- Decidir sem mostrar: toda decisão sua aparece com o motivo, para ele poder vetar.
- Decidir gosto do usuário com confiança alta sem preferência registrada.
- Rodada com 10 perguntas: ele responde as 2 primeiras e o resto fica implícito.
- Começar a fazer antes do "ok" final.
