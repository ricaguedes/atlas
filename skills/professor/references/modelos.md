# Modelos — trilha, módulo, progresso, materiais e explicação para leigo

Leia ao escrever a trilha, gravar o progresso ou gerar um material. Troque o que está entre `<>`. Materiais vão para `aprender-<tema>/` no diretório de trabalho.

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

## Módulo (o que vai na conversa, em mensagens separadas)

```markdown
**Módulo <n>/<total> — <nome>**
<explicação: até 5 frases, 1 analogia e onde ela falha>

Exemplo: <caso concreto, com números reais e passo a passo>

**Sua vez:** <1 pergunta de aplicar>   (pare aqui e espere a resposta)
```

Feedback (na mensagem seguinte):

```markdown
<o que acertou> · <o que falta ou está errado e por quê> · <próximo passo: dica, nova pergunta ou checkpoint>
```

## Progresso por tema (arquivo próprio; no estúdio só 1 linha)

O detalhe fica em `$ESTUDIO_DIR/professor/<tema>.md` (padrão `~/.config/estudio/professor/`), criado e atualizado só pelo `revisoes.py --tema <tema>`. O tema é minúsculo, sem acento, com hífen (`imposto-de-renda`). Campos (`- campo: valor`, sem limite de 300 caracteres):

```
- mod: <feitos>/<total> concluido      - obj: <objetivo curto>      - nivel: <iniciante|intermediario|avancado>
- dificuldade: <ponto>                 - hist: <AAAA-MM-DD> <AAAA-MM-DD:ok|dificil|errou> …      - prox: <AAAA-MM-DD>
## Notas: últimas 20, uma por linha "AAAA-MM-DD <texto>"
```

- `hist` e `prox` são do script (1ª data = estudo; depois cada revisão com o resultado; recomeça sozinho no último erro). Campo que você não repassa fica como estava.
- No estúdio vai só `aprendizado.<tema>: ver professor/<tema>.md; próxima revisão AAAA-MM-DD`, a linha que o script imprime. Nenhum detalhe do aluno entra no `eu.md`.
- Tema dominado (degrau de manutenção) e sem uso: proponha `esquecer`.
- Preferência de ensino dita pelo aluno: `ensino.formato`, `ensino.ritmo`, `ensino.exemplos` (ex.: `ensino.exemplos "do dia a dia de loja"`).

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
R: Um apelido que aponta para a sua conta: CPF/CNPJ, celular, e-mail ou chave aleatória.

P: Por que conferir o nome antes de confirmar um Pix?
R: Porque, depois de confirmado, o dinheiro cai na hora e não há "cancelar".
```

```bash
python3 <skills>/professor/scripts/flashcards.py aprender-<tema>/flashcards.md -o aprender-<tema>/flashcards-anki.txt --deck "<Tema>" --tags "<tema>"
```

No Anki: Arquivo > Importar > o `.txt`. O cabeçalho já diz separador, HTML, baralho e etiquetas (precisa do Anki 2.1.55 ou mais novo).
Anki 26.09.4 (conferido em 2026-11-30), grátis no computador e no Android (o app de iPhone é pago; o AnkiWeb no navegador é grátis): mac `brew install --cask anki`; Windows `winget install Anki.Anki`; ou apps.ankiweb.net. Sem Anki (planilha ou outro app): `--sep virgula --sem-cabecalho`.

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

````markdown
```mermaid
mindmap
  root((<tema>))
    <ideia 1>
      <detalhe>
    <ideia 2>
      <detalhe>
```
````

Até 4 ramos e 3 detalhes por ramo; texto curto, sem parênteses, colchetes ou chaves no texto dos nós (no Mermaid viram forma do nó). Confira num visualizador Mermaid antes de entregar.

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

Escreva `aprender-<tema>/roteiro-aula.md` e diga à skill `video`: caminho `motion`, arquétipo tutorial, objetivo "aula: <objetivo do módulo>", tom do aluno. Ela converte em `brief.json`/`roteiro.json` e pede a aprovação. Duração, tamanho de frase e de fala: `<skills>/video-roteiro/SKILL.md` §Regras de escrita (siga as de lá; não copie aqui).

```markdown
# Vídeo-aula: <conceito> (<duração> s)
Público: <quem> · Objetivo: ao final, a pessoa consegue <verbo>
| # | fala do narrador | na tela |
|---|---|---|
| 1 | <gancho: pergunta ou resultado> | <texto/ícone> |
| 2 | <passo 1> | <diagrama simples> |
| … | … | … |
| n | <pergunta para o aluno pensar ou "salve para revisar"> | <pergunta na tela> |
Fontes dos números: <fonte conferida, data>
```
