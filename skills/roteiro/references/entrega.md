# Formatos de entrega e arquivos

Leia na etapa 5 (escolher o formato) e na 8 (entregar).

## Arquivos

Pasta `roteiro/<slug>/` no diretório de trabalho (ou dentro do projeto de vídeo, se houver). Versão sobe a cada mudança depois de aprovado; nunca sobrescreva versão aprovada.

| arquivo | conteúdo |
|---|---|
| `brief.md` | as 7 respostas do brief + formato, duração, canal, velocidade (150 ou 130) |
| `escaleta.md` | mensagem única, logline, estrutura escolhida e porquê, blocos numerados com tempo e valor que vira |
| `roteiro_vNN.md` | roteiro-mestre em 2 colunas (ou `roteiro_vNN.fountain` em ficção) |
| `roteiro_vNN-locutor.md` | só o áudio, com marcações de locutor (`ouvido.md`) |
| `roteiro_vNN-tts.txt` | só a fala, gerada do mestre para TTS ou teleprompter |
| `pauta_vNN.md` | entrevista, podcast, live, evento |
| `paper-edit_vNN.md` | depoimento e doc: falas reais com tempo de origem + costura |
| `revisao.md` | checklist marcado, tempos medidos e o que foi cortado |

## 2 colunas (padrão de vídeo que não é curto)

Uma linha por momento (≈ 1 frase ou 1 plano). Tempo acumulado a partir de 0:00. O `tempo.py` lê esta tabela: a coluna ÁUDIO é a única que conta palavras.

| # | bloco | tempo | VÍDEO (o que se vê · TEXTO: na tela) | ÁUDIO (LOC/nome: fala · TRILHA · SFX) |
|---|---|---|---|---|
| 1 | problema | 0:00–0:04 | Balcão vazio às 9h, cesto de pão sem nada. TEXTO: "9h02" | LOC: Nove da manhã. E o pão já acabou. |
| 2 | problema | 0:04–0:08 | Cliente olha o cesto e vai embora | LOC: Quem chega tarde / volta pra casa sem. // TRILHA: violão, baixo |

- VÍDEO descreve o que a câmera vê, não intenção ("cliente olha o cesto", não "transmite frustração").
- Número em algarismo no VÍDEO e por extenso no ÁUDIO.
- Se o ÁUDIO diz exatamente o que o VÍDEO mostra, corte um dos dois.
- Daqui sai o shotlist: roteiro aprovado → skill `video-roteiro` (cada linha vira 1 ou mais planos, com rota e custo).

## Roteiro por slide (pitch, webinar, aula com tela)

Mesma tabela trocando VÍDEO por SLIDE/TELA: título do slide = a conclusão, não o tema; uma ideia por slide; o slide não repete a fala.

## Script TTS e teleprompter

Gerado do mestre (nunca editado à mão; mudou o texto, mude o mestre e gere de novo):
- só a fala, 1 frase por linha, sem rótulo LOC, sem rubrica nem marcação de locutor;
- números, datas, preços e siglas por extenso; pronúncias trocadas pela grafia que soa certo;
- pausa: `,` curta, `.` média, linha em branco longa; motor com SSML: `//` do mestre vira `<break time="600ms"/>`;
- ênfase: reescreva para a palavra ficar no fim da frase (TTS ignora negrito);
- teleprompter: 6–8 palavras por linha, `/` e `//` visíveis, sem tabela.
Projeto de vídeo do pacote: a fala vai ao `roteiro.json` pela `video-roteiro` e as pronúncias ao `audio/pronuncias.json` (contrato em `<skills>/video/references/contratos.md`).

## Pauta (podcast, entrevista, live)

Tabela `tempo · bloco · objetivo · perguntas ou deixas · texto integral (só abertura, publi, oferta, fechamento) · quem`.

## Roteiro de deixas (evento e cerimônia)

Tabela `hora · duração · quem · ação ou fala · som · luz · deixa para o próximo`. Fala do mestre de cerimônias em texto integral; demais falas só com nome, cargo e tempo. Grafia de cada nome conferida.

## Fountain (ficção, esquete, personagens)

Texto puro que abre em apps de roteiro e vira PDF no padrão de cinema. Sintaxe conferida em fountain.io/syntax (30/11/2026):

```
Title: Pão das nove
Author: <cliente>
Draft date: 2026-11-30

# ATO 1
= A cliente chega tarde e o pão acabou.

INT. PADARIA - MANHÃ

Cesto vazio. A atendente vira a plaquinha: "ACABOU".

CLIENTE
(sem fôlego)
De novo?

>CORTA PARA:
```

- Cena começa com `INT`, `EXT`, `EST`, `INT./EXT` ou `I/E` (vale em pt-BR: `INT. PADARIA - MANHÃ`); outro começo: force com `.` (`.FLASHBACK`).
- Personagem em CAIXA ALTA com linha em branco antes (force com `@`); fala logo abaixo; `(parentético)` entre os dois. Fala simultânea: `^` depois do 2º nome.
- Transição automática só se terminar em `TO:` (inglês). Em pt-BR, **force com `>`**: `>CORTA PARA:`. Centralizado: `> FIM <`.
- `#` seção e `= sinopse` não saem no PDF: a escaleta mora dentro do arquivo. `[[nota]]` é comentário; `/* */` é texto guardado e ignorado; `===` quebra de página; `~` letra de música.
- Ênfase: `*itálico*`, `**negrito**`, `_sublinhado_`. Título: pares `Chave: valor` no topo.
