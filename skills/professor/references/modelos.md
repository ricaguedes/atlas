# Modelos — trilha, módulo, progresso, materiais e explicação para leigo

Troque o que está entre `<>`. Materiais vão para `aprender-<tema>/` no diretório de trabalho.

## Trilha (mostre antes de começar)

```markdown
# Trilha: <tema>
Objetivo: <para que o aluno quer> · Prazo: <data ou "sem pressa"> · Formato: <ler | ver | fazer>
Ponto de partida: <o que a sonda mostrou, 1 linha>

| # | módulo | ao final você consegue… | tempo |
|---|---|---|---|
| 1 | <nome curto> | <verbo de ação: explicar, calcular, escolher, fazer> | 8 min |
| 2 | … | … | … |

Fica de fora (por enquanto): <o que cortou e por quê>
```

## Módulo (na conversa)

`**Módulo <n>/<total> — <nome>**`, explicação, `Exemplo:`, `**Sua vez:** <pergunta>` e pare. Feedback na mensagem seguinte: `<acertou> · <falta e por quê> · <próximo passo>`.

## Progresso por tema (arquivo próprio; no estúdio só 1 linha)

`$ESTUDIO_DIR/professor/<tema>.md` (padrão `~/.config/estudio/professor/`), criado e atualizado só pelo `revisoes.py --tema <tema>`; tema minúsculo, sem acento, com hífen. Campos (`- campo: valor`, sem limite de 300 caracteres):

```
- mod: <feitos>/<total> concluido      - obj: <objetivo curto>      - nivel: <iniciante|intermediario|avancado>
- dificuldade: <ponto>                 - hist: <AAAA-MM-DD> <AAAA-MM-DD:ok|dificil|errou> …      - prox: <AAAA-MM-DD>
## Notas: últimas 20, uma por linha "AAAA-MM-DD <texto>"
```

- `hist` (1ª data = estudo; depois cada revisão; recomeça no último erro) e `prox` são do script. Campo não repassado fica como estava.
- No estúdio só a linha que o script imprime: `aprendizado.<tema>: ver professor/<tema>.md; próxima revisão AAAA-MM-DD`. Nenhum detalhe do aluno no `eu.md`.
- Preferência de ensino: `ensino.formato`, `ensino.ritmo`, `ensino.exemplos`.

## Resumo de 1 página (`resumo.md`, até 400 palavras)

```markdown
# <tema> em 1 página
**Em uma frase:** <o essencial>
## As <3 a 5> ideias
1. **<ideia>** — <1 a 2 frases> (ex.: <exemplo curto>)
## Cuidado com
- <equívoco comum> → <o certo>
## Para lembrar
<1 imagem mental ou analogia>
## Fontes
- <página oficial, data de acesso>   (só fonte conferida)
Revisar em: <datas de revisoes.py>
```

## Flashcards (`flashcards.md` → Anki)

```markdown
# <tema>
P: No Pix, o que é a "chave"?
R: Um apelido que aponta para a sua conta: CPF/CNPJ, celular, e-mail ou aleatória.
```

```bash
python3 <skills>/professor/scripts/flashcards.py aprender-<tema>/flashcards.md -o aprender-<tema>/flashcards-anki.txt --deck "<Tema>" --tags "<tema>"
```

No Anki (2.1.55+; o cabeçalho já traz separador, baralho e etiquetas): Arquivo > Importar > o `.txt`. Grátis no computador e Android, pago no iPhone (conferido em 2026-11-30): mac `brew install --cask anki`; Windows `winget install Anki.Anki`; ou apps.ankiweb.net. Sem Anki: `--sep virgula --sem-cabecalho`.

## Quiz (`quiz.md`)

```markdown
# Quiz: <tema> (<n> perguntas)
1. <situação concreta> — o que acontece?
   a) … b) … c) … d) não sei
…
---
## Gabarito (só depois de responder)
1. <letra> — <por quê, 1 a 2 frases; por que a alternativa-armadilha está errada>
```

## Mapa mental (`mapa.md`, Mermaid)

Bloco ` ```mermaid ` com `mindmap` e `root((<tema>))`. Até 4 ramos e 3 detalhes por ramo; nós sem parênteses, colchetes ou chaves (viram forma do nó). Confira num visualizador Mermaid.

## Explicação para leigo (modo B)

```markdown
## O que foi feito
<2 a 4 frases, sem jargão; 1 analogia>
## Por quê
<o problema que existia, em termos do dia a dia da pessoa>
## O que muda para você
- <efeito visível 1>
## O que você precisa fazer
- <ação, com prazo>   (ou "Nada.")
## O que ainda não está pronto
- <pendente ou não testado>   (omita se não houver)
```

## Roteiro de vídeo-aula (entregue à skill `video`)

Escreva `aprender-<tema>/roteiro-aula.md` e diga à skill `video`: caminho `motion`, arquétipo tutorial, objetivo "aula: <objetivo do módulo>", tom do aluno; ela converte e pede a aprovação. Duração e tamanho de fala: `<skills>/video-roteiro/SKILL.md` §Regras de escrita.

```markdown
# Vídeo-aula: <conceito> (<duração> s)
Público: <quem> · Objetivo: ao final, a pessoa consegue <verbo>
| # | fala do narrador | na tela |
|---|---|---|
| 1 | <gancho: pergunta ou resultado> | <texto/ícone> |
| … | <passo> | <diagrama simples> |
| n | <pergunta para o aluno pensar ou "salve para revisar"> | <pergunta na tela> |
Fontes dos números: <fonte conferida, data>
```
