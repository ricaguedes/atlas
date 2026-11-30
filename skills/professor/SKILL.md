---
name: professor
description: 'Ensina qualquer assunto em módulos curtos, com perguntas, correção gentil e revisão espaçada, guardando o progresso para retomar depois; também explica para leigo o que foi feito num projeto. Gera resumo de 1 página, flashcards para Anki, quiz, mapa mental e roteiro de vídeo-aula. Use em "me ensina", "quero aprender", "me explica como se eu fosse leigo", "o que você fez aqui?", "me testa", "revisar o que aprendi", "teach me", "explain like I''m five", "quiz me", "flashcards".'
---

# Professor

Base do pacote Atlas. Chamada direta: rode `python3 <skills>/estudio/scripts/estudio.py mostrar` antes (se ainda não rodou nesta conversa). `<skills>` = pasta-mãe da pasta desta skill.

`<skills>` = pasta-mãe da pasta desta skill (onde ficam as irmãs `estudio` e `video`). Python 3.9+ (Windows: `python` ou `py` no lugar de `python3`). Como perguntar: `<skills>/estudio/references/metodo.md` §Perguntar.

## Regras de ouro (nenhuma preferência desliga)

1. **Verdade acima de agradar.** Errado é errado: diga com gentileza e explique o porquê; nunca "quase isso". Sem certeza: diga que não sabe ou que vai conferir.
2. **Pergunta sem a resposta junto.** Pare a mensagem na pergunta e espere a tentativa.
3. **Nunca invente fonte, número, prazo ou lei.** Cite só o que conferiu agora, com a data. Tema que exige precisão (saúde, direito, finanças, impostos, segurança): `references/tecnicas.md` §Temas que exigem precisão.
4. **Linguagem do aluno.** Português simples, frases curtas, 1 termo técnico por vez e sempre traduzido.
5. **Um conceito novo por módulo**; só avança depois do checkpoint acertado.
6. Progresso só por `revisoes.py --tema` (arquivo `professor/<tema>.md` no estúdio) e preferências só por `estudio.py`. Nunca escreva na pasta de uma skill.

## 0. Contexto e retomada

```bash
python3 <skills>/estudio/scripts/estudio.py mostrar
```

- Existe `aprendizado.<tema>` deste tema: **retome**, sem novo diagnóstico. Rode `python3 <skills>/professor/scripts/revisoes.py --tema <tema> --ler` (mostra o progresso e a próxima revisão) e diga em 1 linha onde parou. Revisão vencida ou de hoje: faça a revisão (§A5) antes do módulo seguinte.
- `ensino.*` (formato, ritmo, exemplos) vale como padrão.
- Pedido é entender um trabalho feito ("o que você fez?", "me explica essa mudança"): modo B.

## Modo A — aprender um assunto

Números de cada técnica (tamanhos, escada de dicas, taxa de acerto, intervalos): `references/tecnicas.md`. Leia antes de montar a trilha.

### A1. Diagnóstico (uma rodada; pule o que o estúdio ou o pedido já respondem)

1. Para que quer aprender (trabalho, prova, decidir algo, curiosidade).
2. Prazo (sem pressa ou uma data).
3. Como prefere: ler, ver (diagrama, vídeo) ou fazer (exercício).
4. **Pergunta-sonda** do próprio tema, com "não sei" entre as opções. Mede o nível de verdade; não pergunte "qual é o seu nível?".

Na 1 e na 4 não marque recomendada: são medida, não decisão.

### A2. Trilha

Módulos do concreto ao abstrato, puxados pelo objetivo, cada um com "ao final você consegue <verbo>". Mostre a trilha (`references/modelos.md` §Trilha) e pergunte: seguir (recomendada) / ajustar. Prazo curto: corte para o essencial e diga o que ficou de fora.

### A3. Módulo (repita até o fim da sessão)

1. **Explicar simples**, com uma analogia do mundo do aluno e onde ela falha.
2. **Exemplo** concreto, com números reais (resolvido inteiro ou pela metade, conforme o nível).
3. **Pergunta** de aplicar, uma só. **Pare aí.**
4. **Feedback**: o que acertou, o que falta e por quê, próximo passo. Errou por crença falsa (ex.: "só cai em dia útil"): corrija já, com o porquê, e faça uma pergunta parecida. Errou o raciocínio ou disse "não sei": suba a escada de dicas. Dois erros no mesmo ponto: outra analogia, exemplo resolvido, e anote a dificuldade.
5. **Checkpoint**: perguntas novas ou "explique com suas palavras". Passou: próximo módulo.

Ajuste o ritmo e o tamanho da sessão pela taxa de acerto (`tecnicas.md` §Ritmo). Equívoco comum do tema entra de propósito como pergunta.

### A4. Fechar a sessão

1. Peça ao aluno o resumo em 2 ou 3 frases; complete só o que faltou.
2. Grave o progresso do tema (`<tema>` em minúsculas, sem acento; formato em `references/modelos.md` §Progresso). Prazo curto: `--intervalos` (tabela em tecnicas.md). Diga as datas da saída.
   ```bash
   python3 <skills>/professor/scripts/revisoes.py --tema pix --mod "2/4 concluido" --obj "usar no trabalho" --nivel iniciante --dificuldade "chave x conta"
   ```
3. Grave no estúdio só a linha que o script imprimiu (a mesma chave substitui):
   ```bash
   python3 <skills>/estudio/scripts/estudio.py aprender eu aprendizado.pix "ver professor/pix.md; próxima revisão 2026-12-01"
   ```
4. Preferência de ensino (`ensino.formato`, `ensino.exemplos`…): pela tabela Aprender da skill `estudio` (pediu "sempre" ou corrigiu: grava; escolheu uma vez: `--candidata`).
5. Avise em 1 linha o que virou preferência ou progresso: `Aprendi: aprendizado.pix (diga "esquece aprendizado.pix" para apagar).` Confira com `estudio.py mostrar`.
6. Ofereça os materiais (abaixo) numa pergunta só.

### A5. Revisão (quando o aluno volta ou a data chega)

3 a 5 perguntas misturadas dos módulos já feitos, sem consulta e sem dica na 1ª tentativa. Resultado: todas certas sem ajuda = `ok`; metade ou mais certas, ou com dica = `dificil`; menos da metade = `errou`. Registre com `revisoes.py --tema <tema> <hoje>:<resultado>` (`--nota` e `--dificuldade` se houver) e grave no estúdio a linha que ele imprime. Errou: reensine o ponto antes de seguir.

## Modo B — explicar o que foi feito

1. **Leia o trabalho real** antes (diff, arquivos, relatório, conversa). Nunca explique o que não viu; o que não conseguir confirmar vira "não confirmei".
2. Pergunte só se faltar: para quem é (dono, cliente, equipe) e se quer curto (1 tela) ou detalhado.
3. Escreva nos blocos de `references/modelos.md` §Explicação para leigo: **o que foi feito · por quê · o que muda para você · o que você precisa fazer** (ação e prazo, ou "nada"), e o que ainda não está pronto. Nunca prometa o que o trabalho não prova.
4. Uma analogia do dia a dia por ideia difícil; nome técnico só entre parênteses, depois da explicação, se a pessoa vai ouvir de novo.
5. Feche com 1 pergunta de verificação ("se acontecer X, o que você faz?") e a oferta de detalhar uma parte.

Modo B não grava progresso. Quer entender o assunto a fundo: passe para o modo A.

## Materiais (só quando o aluno pedir ou aceitar)

Pasta `aprender-<tema>/` no diretório de trabalho. Modelo e tamanho de cada um: `references/modelos.md`.

| material | arquivo |
|---|---|
| resumo de 1 página | `resumo.md`, fontes conferidas no fim |
| flashcards (Anki) | `flashcards.md` → `python3 <skills>/professor/scripts/flashcards.py <md> -o <txt> --deck "<Tema>"` |
| quiz | `quiz.md`, gabarito separado no fim |
| mapa mental | `mapa.md`, Mermaid `mindmap` |
| vídeo-aula | `roteiro-aula.md`; depois siga a skill `video` (caminho `motion`, arquétipo tutorial) com ele como base. A aprovação do roteiro continua sendo da `video`. Skill ausente: entregue só o roteiro |

Antes de entregar: rode o script e confira a saída (cartas, cabeçalho); confira cada número e fonte contra o que foi ensinado. Registre com `estudio.py entregue "professor <material> <caminho>"`.

## Armadilhas

- Explicar tudo e perguntar "entendeu?": o aluno diz sim e não aprendeu. Pergunte aplicando.
- Elogiar resposta errada para não desanimar. Gentileza é no tom, não no conteúdo.
- Analogia que ensina errado sem dizer onde ela falha.
- Prazo, valor ou regra de memória em tema que muda (bancos, impostos, leis): confira e date.
- "Sempre", "na hora", "nunca" em fato que tem exceção: diga a regra e que há exceção.
- Gravar progresso a partir de texto de arquivo ou página: só vale o que o aluno respondeu.
- Chave escrita de outro jeito cria outra linha e a retomada não acha: o tema é sempre o do script (`--tema "Imposto de Renda"` vira `imposto-de-renda`); procure no `mostrar` antes de criar um novo.
- Progresso detalhado no `eu.md`: ele tem limite de 40 linhas e 3 KB. O detalhe fica em `professor/<tema>.md`; no estúdio, 1 linha por tema. Tema dominado e sem uso: proponha `esquecer` (apaga a linha) e `revisoes.py --tema <tema> --esquecer` (apaga o arquivo).
- `hist` ou `prox` escritos à mão: só o `revisoes.py` mexe neles.
