---
name: video-roteiro
description: 'Etapa do pacote `video`. Transforma o brief em roteiro e shotlist de vídeo curto em pt-BR, com a rota de cada plano (código, IA, material, motion) e o custo estimado. Use após o brief e antes de produzir. Gatilhos: roteiro, script, storyboard, shotlist, "escreve o roteiro", "separa em cenas", write a video script.'
---

# Vídeo — roteiro e shotlist

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Entrada: `plano/brief.json` e, nos caminhos `editar` e `vfx`, o material já organizado pela `video-editar` (fase A: transcrito, cortes propostos). Saída: `plano/roteiro.json`, `plano/shotlist.json` e, se houver rota paga, `plano/custo.json`. Formatos exatos em `<skills>/video/references/contratos.md` (não copie campos de memória).

## Regras críticas

1. Nada vai ao usuário sem `validar_plano.py` com exit 0.
2. `orcamento_usd: 0` = nenhum plano com rota `ia`. Sem exceção.
3. Tempo em segundos. `inicio_frame` e `duracao_frames` ficam `null`: quem preenche é a `video-audio`.
4. Fala é escrita para ser ouvida, não lida. Use só fatos do brief e da marca (preço, prazo, promessa): nunca invente.
5. O usuário aprova o roteiro e o custo antes de qualquer produção.

## Fluxo

1. **Brief**: `python3 <skills>/video-roteiro/scripts/validar_plano.py --so brief`. Corrija o brief antes de seguir. Leia o contexto do estúdio (marca, tom, CTA) se ainda não leu.
2. **Estrutura**: escolha um arquétipo em `references/arquetipos.md` pelo `caminho` e pelo `objetivo`. Ele dá os beats e a proporção de tempo.
3. **Roteiro** (`roteiro.json`): `logline` de uma frase, `personagens` (vazio se só há narrador), uma `fala` por frase, cada uma com `emocao`. Regras de escrita abaixo. `falas: []` é válido sem narração (`voz.provedor` "nenhuma") e nos caminhos `editar` e `vfx`, onde a fala gravada vive no `edl.json` e `falas` traz só narração extra.
4. **Shotlist** (`shotlist.json`): um plano por ideia. Copie `fps`, `largura`, `altura` do brief. Em cada plano: `falas`, `duracao_s_estimada`, `cenario`, `camera`, `texto_tela`, `transicao_saida`, `sfx`. No `editar`, planos `material` usam `midia: "plano/edl.json"` (corte da fala gravada) ou um trecho `arquivo#ini-fim`.
5. **Rota por plano**: tabela e orçamento em `references/rotas.md` (leia agora). Menos IA é melhor: IA só onde código e material não resolvem.
6. **Custo**: se algum plano é `ia` (ou o brief prevê voz/efeito pago), grave `custo.json` conforme `rotas.md`.
7. **Validar**: `python3 <skills>/video-roteiro/scripts/validar_plano.py` (rode na pasta do projeto). Erro bloqueia: corrija e rode de novo. Aviso: corrija ou aceite sabendo o motivo.
8. **Apresentar** (próxima seção) e esperar o OK. Mudança pedida: ajuste, valide, mostre de novo.

## Regras de escrita (fala em pt-BR)

| regra | valor |
|---|---|
| velocidade da fala | 2,5 palavras por segundo (5 palavras = 2 s, 10 = 4 s, 15 = 6 s) |
| frase | 6 a 10 palavras; máximo 12 (o validador reprova acima). Voz ativa, um verbo forte |
| fala (uma entrada de `falas`) | máximo 25 palavras (o validador reprova acima); o que passa disso vira outra fala e outro plano |
| plano | uma ideia só. Duração = palavras ÷ 2,5 + 0,4 s de respiração |
| gancho | acontece em até 1,5 s: movimento ou texto na tela já no 1º segundo, 1ª frase com até 8 palavras. Abre pelo problema, resultado ou pergunta; nunca por "olá" nem logo |
| troca visual | a cada 1,5 a 3 s. Plano com mais de 4 s precisa de movimento interno; mais de 6 s, divida |
| texto na tela | até 7 palavras; sem fala, tempo de leitura = palavras ÷ 2,5 + 0,4 s (mínimo 25 quadros) |
| CTA | um só, nos 2 a 3 s finais, e igual ao `cta` do brief |
| números, preços, siglas | por extenso na fala ("cinquenta reais", "dez por cento"); sem algarismo, símbolo, emoji ou parênteses |
| pontuação | é respiração: vírgula = pausa curta, ponto = pausa. Evite reticências |
| tom | o do brief e da marca; fale como a pessoa fala ("pra", "a gente") só se o tom pedir |
| duração total | soma dos planos dentro de ±15% de `duracao_alvo_s` (planeje a soma por volta de 100%) |

## Apresentar ao usuário

Uma mensagem só, nesta ordem:

1. A `logline` e o arquétipo escolhido (1 linha cada).
2. Tabela, uma linha por plano (tempo acumulado a partir de 0:00); no `editar`, com os cortes propostos da `video-editar`:

| # | tempo | o que se vê | fala ou texto na tela | rota | custo |
|---|---|---|---|---|---|
| p01 | 0:00–0:03,6 | close da personagem na cozinha bagunçada | "Cansei de perder encomenda…" | código | 0 |

3. Resumo: duração total vs alvo, quantos planos por rota, custo total vs orçamento (ou "grátis"), e o que ficaria melhor com chave de API se algum plano caiu para a rota grátis.
4. Pergunta com opções: aprovar, ajustar (o quê), encurtar.

## Armadilhas

- Algarismo ou sigla na fala: a voz lê errado. Escreva por extenso e por sílabas se preciso.
- Plano com duas ideias vira texto apertado: divida.
- Rota `ia` em tudo sai caro e sem consistência de personagem; use para o que só ela faz.
- Personagem 3D com gesto, expressão ou cenário que a cena não faz: confira o que cada campo faz em `references/rotas.md` antes de escrever o plano.
- No máximo 2 personagens falantes em vídeo de até 45 s; mais que isso o público se perde.
- Roteiro alterado depois da aprovação: valide de novo e mostre o custo de novo.
- Frase de efeito vazia ("a melhor do mercado"): troque por fato do brief (prazo, preço, resultado).
