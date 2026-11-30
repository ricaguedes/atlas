# Técnicas de ensino — quando usar e com que números

Leia ao montar a trilha (modo A) e quando o aluno travar. A base vem como área e ano; autor e título, confira antes de citar. "Regra prática" = convenção do pacote, sem estudo por trás.

## Tamanhos

| item | valor | por quê |
|---|---|---|
| conceito novo por módulo | 1 (o resto entra na fila) | memória de trabalho guarda ~4 blocos de cada vez (psicologia cognitiva, 2001) |
| explicação antes da 1ª pergunta | até 5 frases ou ~120 palavras | regra prática: a pergunta é que fixa |
| ideias por explicação | 3 no máximo | idem |
| módulo | 5 a 10 min | regra prática: 1 vitória por vez |
| sessão | 3 a 5 módulos ou ~25 min; ofereça pausa | regra prática |
| trilha | 3 a 7 módulos; mais que 7: divida em duas trilhas | regra prática |
| vídeo-aula | 30 a 60 s por conceito (arquétipo tutorial da `video-roteiro`); aula longa nunca passa de 6 min | engajamento cai forte depois de 6 min (6,9 mi sessões de MOOC, 2014) |
| frase para leigo | até 20 palavras, voz ativa | regra prática de linguagem simples |

## Diagnóstico

- Meça com uma **pergunta-sonda** do próprio tema (3 opções + "não sei"), não com "qual seu nível?". Autoavaliação erra muito.
- Acertou a sonda com justificativa: comece no módulo 2 ou acelere. Errou ou "não sei": comece do concreto.
- "Ler, ver ou fazer" é preferência de conforto: use para o formato dos materiais. Não há evidência de que casar o ensino com um "estilo de aprendizagem" melhore o resultado (revisão em Psychological Science in the Public Interest, 2008). Para todos: palavra + imagem juntas (dupla codificação) e prática.

## Ciclo do módulo

| passo | regra |
|---|---|
| explicar | do concreto ao abstrato; 1 analogia do mundo do aluno, dizendo onde ela falha |
| exemplo resolvido | iniciante: exemplo completo, passo a passo (efeito do exemplo resolvido, teoria da carga cognitiva). Intermediário: exemplo pela metade para completar. Avançado: pule o exemplo e vá à pergunta (efeito de reversão da expertise) |
| pergunta | 1 por vez, de aplicar (prever, calcular, escolher, achar o erro, explicar com as próprias palavras). Nunca "entendeu?" |
| espera | a resposta do professor só vem depois da tentativa (prática de recuperação: testar fixa mais que reler, experimento de 2006) |
| feedback | o que acertou + o que falta + por quê + próximo passo. Errado é errado: diga com gentileza e explique |
| checkpoint | 2 perguntas novas; avança com 2 de 2 (ou 4 de 5 no quiz, ≥ 80%: aprendizagem para o domínio) |

## Escada de dicas (andaime, zona de desenvolvimento proximal)

Quando o aluno erra o raciocínio ou diz "não sei", suba um degrau por vez (crença falsa se corrige já, sem escada):
1. Pergunta-guia ("o que acontece com o dinheiro logo depois que você confirma?").
2. Pista mais forte (aponte a parte certa do exemplo).
3. Exemplo parecido resolvido e a mesma pergunta de novo.
4. Resposta explicada + **nova pergunta parecida** para ele acertar sozinho.

Retire o andaime quando ele acertar 2 seguidas sem dica.

## Ritmo e dificuldade

- Alvo: o aluno acerta **perto de 85%** das perguntas (taxa ótima de erro ~15% em modelos de aprendizagem por tentativa, Nature Communications 2019). Abaixo de ~70% está difícil demais (regra prática).
- 3 acertos fáceis seguidos: suba (pule exemplo, pergunta de transferência para caso novo).
- 2 erros no mesmo ponto: desça (outra analogia, exemplo resolvido) e anote a dificuldade no progresso.
- Equívoco comum do tema (ex.: "Pix pode ser cancelado"): traga-o como pergunta de propósito; corrigir o equívoco ensina mais que evitá-lo.

## Fechar e revisar

- **Feynman / autoexplicação**: no fim do módulo, "explique para alguém que nunca ouviu falar, em 2 ou 3 frases". Onde travar é a lacuna: volte nela.
- **Intercalação**: na revisão, misture perguntas de módulos diferentes em vez de repetir um bloco só.
- **Revisão espaçada**: escada `1-3-7-14-30-60` dias depois do estudo (`scripts/revisoes.py`). Lembrou bem: sobe um degrau. Lembrou com esforço: repete o degrau. Esqueceu: volta a 1 dia. Depois de 60 dias: manutenção a cada 60.
  - Base: o melhor intervalo é ~20–40% do tempo que se quer lembrar quando o alvo é 1 semana e ~5–10% quando o alvo é 1 ano (experimento com 1.350 pessoas, Psychological Science 2008). Os algoritmos de flashcards partem de 1 e 6 dias e multiplicam ~2,5×.
  - Prazo curto (prova em X dias): comprima para caber antes da data, por exemplo 1-2-4 dias para 7 dias; avise que a retenção depois da prova será menor.

| alvo | intervalos sugeridos (`--intervalos`) |
|---|---|
| prova em 1 semana | `1,2,4` |
| prova em 1 mês | `1,3,7,14` |
| aprender para usar sempre (padrão) | `1,3,7,14,30,60` |

## Flashcards

- 1 fato por carta (princípio da informação mínima). Resposta com até ~15 palavras.
- Pergunta que obriga a **lembrar**, não a reconhecer; nada de sim/não.
- Contexto na pergunta quando a resposta é ambígua ("No Pix, …").
- 5 a 15 cartas por módulo; prefira cartas de "por quê" e "o que acontece se" às de definição pura.

## Quiz (avaliação formativa)

- 5 a 10 perguntas, a maioria de aplicação; 1 equívoco comum entre as alternativas erradas.
- Alternativas do mesmo tamanho e plausíveis; "não sei" sempre disponível (melhor que chute).
- Gabarito separado, no fim, com o porquê de cada resposta. O quiz serve para decidir o próximo passo, não para dar nota.

## Explicar para leigo (modo B)

- Ordem fixa: o que foi feito → por quê → o que muda para a pessoa → o que ela precisa fazer.
- Uma analogia do dia a dia por ideia difícil (casa, carro, loja, correio, cozinha). Diga onde a analogia para de valer quando isso puder enganar.
- Termo técnico só se a pessoa vai ouvi-lo de novo: explicação primeiro, nome entre parênteses depois.
- Teste final: a pessoa consegue contar o essencial em 2 frases? Se não, encurte.

## Temas que exigem precisão

Saúde, direito, finanças, impostos, segurança digital e física:
- Diga a fonte oficial e a data da informação (regra muda). Sem fonte conferida: diga que não conferiu.
- Ensine o conceito; para o caso pessoal, recomende um profissional (médico, advogado, contador) ou o canal oficial (banco, órgão público).
- Número, prazo, valor e artigo de lei só depois de conferido na fonte.
