---
name: video-roteiro
description: 'Etapa do pacote `video`. Transforma o brief em roteiro e shotlist de vídeo curto em pt-BR, com a rota de cada plano (código, IA, material, motion) e o custo estimado. Use após o brief e antes de produzir. Gatilhos: roteiro, script, storyboard, shotlist, "escreve o roteiro", "separa em cenas", write a video script.'
disable-model-invocation: true
---

# Vídeo — roteiro e shotlist

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Entrada: `plano/brief.json` e, em `editar` e `vfx`, a fase A da `video-editar` (transcrito, 1º corte com prévia e marcados). Saída: `plano/roteiro.json`, `plano/shotlist.json` e, com rota paga, `plano/custo.json`. Formatos: `<skills>/video/references/contratos.md` (nunca de memória).

## Regras críticas

1. Nada vai ao usuário sem `validar_plano.py` com exit 0.
2. `orcamento_usd: 0` = nenhum plano com rota `ia`. Sem exceção.
3. Tempo em segundos; `inicio_frame` e `duracao_frames` ficam `null` (a `video-audio` preenche).
4. Fala é para ser ouvida. Só fatos do brief e da marca (preço, prazo, promessa, resultado); nunca invente nem use frase de efeito vazia ("a melhor do mercado").
5. O usuário aprova roteiro e custo antes de qualquer produção; roteiro alterado depois: valide e mostre o custo de novo.

## Fluxo

1. **Brief**: `python3 <skills>/video-roteiro/scripts/validar_plano.py --so brief`; corrija antes de seguir. Leia o estúdio (marca, tom, CTA) se ainda não leu.
2. **Ponto de partida**: o texto vem da skill certa quando o usuário não trouxe roteiro: vídeo curto de rede → `roteiro-viral`; longo, institucional, VSL, aula, depoimento → `roteiro`; anúncio → ângulo e oferta da `copy`; ideia ou conceito em aberto → `criatividade`. Aqui você converte em roteiro.json/shotlist sem perder gancho, re-ganchos e payoff. Roteiro do usuário (arquivo na pasta ou colado) → parta dele e ajuste ao formato; sem roteiro → construa **junto** com ele (proponha a estrutura, pergunte, refine). Leia `_organizacao/inventario.md`: o material e o **uso no vídeo** de cada arquivo guiam os planos.
3. **Estrutura**: arquétipo de `references/arquetipos.md` pelo `caminho` e pelo `objetivo` (beats e proporção de tempo).
4. **Roteiro** (`roteiro.json`): `logline` de uma frase, `personagens` (vazio se só narrador), uma `fala` por frase, cada uma com `emocao`. `falas: []`: regra no contrato.
5. **Shotlist** (`shotlist.json`): um plano por ideia; `fps`, `largura`, `altura` do brief. Em cada plano: `falas`, `duracao_s_estimada`, `cenario`, `camera`, `texto_tela`, `transicao_saida`, `sfx`.
6. **Rota por plano**: `references/rotas.md` (leia agora). IA só onde código e material não resolvem (cara e sem consistência de personagem).
7. **Custo**: plano `ia` ou voz/efeito pago → `custo.json` conforme `rotas.md`.
8. **Validar**: `python3 <skills>/video-roteiro/scripts/validar_plano.py` (na pasta do projeto). Erro bloqueia: corrija e rode de novo. Aviso: corrija ou aceite sabendo o motivo.
9. **Apresentar** e esperar o OK. Mudança pedida: ajuste, valide, mostre de novo.

## Regras de escrita (fala em pt-BR)

| regra | valor |
|---|---|
| velocidade da fala | 2,5 palavras por segundo |
| frase | 6 a 10 palavras; máximo 12 (o validador reprova acima). Voz ativa, um verbo forte |
| fala (uma entrada de `falas`) | máximo 25 palavras (o validador reprova acima); o que passa disso vira outra fala e outro plano |
| plano | uma ideia só (duas = texto apertado: divida). Duração = palavras ÷ 2,5 + 0,4 s de respiração |
| gancho | acontece em até 1,5 s: movimento ou texto na tela já no 1º segundo, 1ª frase com até 8 palavras. Abre pelo problema, resultado ou pergunta; nunca por "olá" nem logo |
| troca visual | a cada 1,5 a 3 s. Plano com mais de 4 s precisa de movimento interno; mais de 6 s, divida |
| texto na tela | até 7 palavras; sem fala, tempo de leitura = palavras ÷ 2,5 + 0,4 s (mínimo 25 quadros) |
| CTA | um só, nos 2 a 3 s finais, e igual ao `cta` do brief |
| números, preços, siglas | por extenso na fala ("cinquenta reais"; sigla por sílabas se preciso): a voz lê algarismo errado. Sem símbolo, emoji ou parênteses |
| pontuação | vírgula = pausa curta, ponto = pausa; evite reticências |
| tom | o do brief e da marca; "pra", "a gente" só se o tom pedir |
| duração total | soma dos planos em ±15% de `duracao_alvo_s` (planeje ~100%) |

## Apresentar ao usuário

Uma mensagem só, nesta ordem:

1. `logline` e arquétipo (1 linha cada).
2. Tabela por plano `# | tempo (acumulado de 0:00) | o que se vê | fala ou texto na tela | rota | custo`; no `editar`, com o 1º corte (prévia, o que saiu, o que ficou marcado para decidir).
3. Resumo: duração total vs alvo, planos por rota, custo vs orçamento (ou "grátis") e o que a chave de API melhoraria se algum plano caiu para a rota grátis.
4. Opções: aprovar, ajustar (o quê), encurtar.

## Armadilhas

- Personagem 3D com gesto, expressão ou cenário que a cena não faz: confira cada campo em `references/rotas.md` antes de escrever o plano.
- No máximo 2 personagens falantes em vídeo de até 45 s.
