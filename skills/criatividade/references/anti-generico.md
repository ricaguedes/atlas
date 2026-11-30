# Anti-genérico: por que a LLM repete e como evitar

Leia antes do passo 4 (divergir) e ao revisar os conceitos. Texto com "cara de IA" é da skill `copy` (`<skills>/copy/references/revisao-e-anti-ia.md`); aqui é a **ideia** genérica.

## O que a pesquisa mostra (só o que muda o método)

| achado | consequência na sessão | fonte |
|---|---|---|
| Ideias com ajuda de IA ficam melhores uma a uma e mais parecidas entre si | o risco é o "mesmo de sempre", não a ideia ruim: force distância e variedade | Doshi & Hauser, *Science Advances*, 2024 |
| Modelos diferentes respondem mais parecido entre si do que pessoas entre si | trocar de modelo não resolve sozinho | Wenger & Kenett, arXiv 2501.19361 |
| O prompt muda a variedade; pedir "passo a passo, cada ideia diferente das anteriores" chegou perto da variedade de grupos humanos | antes de cada ideia, nomeie o ângulo ainda não usado | Meincke, Mollick & Terwiesch, arXiv 2402.01727 |
| Pedir N respostas **com a probabilidade de cada uma** (verbalized sampling) recupera a diversidade perdida no alinhamento: 1,6–2,1× mais diversidade em escrita criativa | todo lote traz `prob`; prefira as de `prob` baixa e ainda relevantes | Zhang et al., arXiv 2510.01171 |
| Ao gerar muitas ideias, a LLM mostra pouca diversidade (repete-se) | volume sem dedupe é ilusão: rode `dedupe.py` | Si, Yang & Hashimoto, arXiv 2409.04109 |
| Temperatura tem correlação fraca com novidade e moderada com incoerência | estrutura de prompt, não o botão de temperatura | Peeperkorn et al., arXiv 2405.00492 |
| As primeiras ideias são as mais comuns; as originais vêm depois | a 1ª leva é descartada (vira `cliches`) | efeito de ordem serial na literatura de criatividade |
| Na hora de escolher, pessoas descartam as ideias mais originais | sempre um conceito ousado e `original` ≥ 3 na matriz | literatura de seleção de ideias |

## As 9 regras da skill

1. **Proibidos primeiro.** Lote 1 = clichês do segmento e da data; viram `cliches` e nenhuma ideia posterior os repete.
2. **Descarte a 1ª leva.** As primeiras ideias de cada pedido costumam ser as de todo mundo.
3. **Lotes independentes.** Cada lote com uma técnica e sem ver os outros (subagente ou contexto limpo); junte só no fim.
4. **Aleatoriedade de fora.** Palavra, restrição, analogia e combinação vêm de `scripts/sortear.py` (listas da skill + semente gravada). A LLM sorteando "uma palavra aleatória" escolhe sempre as mesmas.
5. **Probabilidade verbalizada.** "Gere 8 ideias e, para cada uma, a probabilidade de outra marca do segmento ter a mesma."
6. **Fato do cliente.** Toda ideia cita ≥ 1 fato da matéria-prima (`fato`). Serve para qualquer negócio = reprovada.
7. **Dedupe e cobertura.** `dedupe.py` nas 30–50; meta ≥ 5 temas.
8. **Juiz separado.** Avaliação em outro passo ou agente, que não viu a geração; pergunta "já foi feito por grandes marcas?", "o concorrente assinaria?", "é a 1ª coisa que outra IA diria?" e manda reescrever se sim.
9. **Um ousado só; humano escolhe.** No conceito ousado, a ousadia mora em **um** elemento e o resto é familiar. A escolha final é do usuário; a LLM recomenda.

## Clichês de ideia por segmento (ponto de partida do lote 1; complete com o do cliente)

| segmento | clichês de ideia |
|---|---|
| padaria, confeitaria, café | "sabor de casa de vó", foto do pão saindo do forno com fumaça, "feito com amor", cesta de café da manhã com laço |
| restaurante, delivery | prato girando em câmera lenta, "o melhor X da cidade", combo da data, cupom de primeira compra |
| moda e acessórios | "brilhe", modelo na praia ao pôr do sol, "look do dia", "peça que é a sua cara" |
| beleza, salão, estética | "realce sua beleza", antes e depois sem contexto, "você merece", dia de princesa |
| academia, saúde | "supere seus limites", "projeto verão", transformação em 30 dias, frase motivacional |
| serviços (contador, advogado, técnico) | aperto de mão, "confiança e tradição", "solução completa", foto de escritório vazio |
| loja de bairro, varejo | "preço baixo todo dia", "imperdível", "corra que acaba", sorteio de seguidores |
| data comemorativa | Dia das Mães: "mãe é tudo", flor e coração, "presente perfeito para quem te deu a vida"; Natal: "magia do Natal", Papai Noel na vitrine; Black Friday: "imperdível", relógio de contagem; Namorados: "amor em cada detalhe", casal de banco de imagem |
| qualquer um | trocadilho com o nome da marca ou da data, "em um mundo onde…", ideia que depende de viralizar, de celebridade ou de mídia cara, oportunismo em tragédia |
