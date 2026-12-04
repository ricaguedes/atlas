---
name: roteiro
description: 'Escreve roteiros longos em pt-BR: YouTube, VSL ética, institucional/manifesto, explainer, depoimento/case, aula gravada, podcast, anúncio 15/30/60 s, brief para criador, pitch, webinar/live, sequência de WhatsApp, cerimônia. Use em "roteiro", "script", "VSL", "texto do institucional", "roteiro de podcast", "pauta de entrevista", "roteiro do evento", "video script", "podcast outline". Vídeo curto viral é da roteiro-viral.'
---

# Roteiro

Criação — pacote Atlas. Chamada direta: rode `python3 <skills>/estudio/scripts/estudio.py mostrar` antes. `<skills>` = pasta-mãe desta skill.

Método geral (perguntar, decidir, verificar, revisor): `<skills>/estudio/references/metodo.md`.

## Regras críticas

1. **Mensagem e escaleta aprovadas pelo usuário ANTES do texto.** Aprovar 7 linhas custa 1 minuto; reescrever 3 páginas custa a tarde.
2. **Só fatos do brief, da marca e de fonte informada.** Sem prova real, reduza a promessa até caber na prova. Número, nome, resultado ou depoimento inventado = reprova.
3. **Depoimento não se escreve, se entrevista.** Fala de pessoa real nunca é reescrita (seção Depoimento).
4. **Texto falado segue `references/ouvido.md`** (fonte única do pacote): frase curta, um número por frase, números por extenso no áudio, leitura em voz alta cronometrada.
5. **Tempo medido manda.** Passou do alvo em mais de 15%: corte texto, nunca acelere a fala.
6. Nada vai ao usuário como final sem `scripts/tempo.py` sem erro e sem o revisor cético (etapa 7).

## Quem faz o quê

| pedido | skill |
|---|---|
| vídeo curto de rede (≤60–90 s), gancho, viral | `roteiro-viral` |
| ideia ou conceito em aberto | `criatividade` (entrada opcional) |
| o que ensinar numa aula (objetivo, sequência, exercícios) | `professor`; aqui se escreve a aula gravada longa |
| ângulo de oferta, lista de "cara de IA", lei de publicidade | `copy` (`<skills>/copy/references/revisao-e-anti-ia.md`, `<skills>/copy/references/legal-br.md`) |
| roteiro aprovado → shotlist, rotas e custo de produção | `video-roteiro` |
| narração TTS, voz, trilha | `video-audio` |

## Processo em 8 etapas

Conceito já escolhido na `criatividade` (`ideias/…/ideias.json`, campo `escolhido`): é a entrada da etapa 2 (mensagem).

1. **Brief (7 perguntas)**, até 4 por rodada, com opções e a recomendada marcada:
   1. Para quem? (uma pessoa concreta)
   2. Objetivo único: o que ela faz, pensa ou sente depois?
   3. Mensagem-chave: a frase que ela contaria para uma amiga.
   4. Prova: o que torna crível (número, cliente, demonstração, garantia real)?
   5. Tom (e se é "a gente" ou "nós").
   6. Formato, duração, canal e **quem fala** (locutor/TTS = 150 palavras/min; a própria pessoa = 130).
   7. CTA e restrições (o que não pode dizer, nomes, prazos).
   Marca, tom e temporada que já estão no estúdio não se perguntam. Grave `brief.md`.
2. **Mensagem única**: 1 frase + logline ("quando X, Y precisa Z, senão W"). Duas mensagens = dois roteiros. **Aprovação do usuário.**
3. **Estrutura**: escolha por formato (tabela abaixo) e diga o porquê em 1 linha; tempo e palavras por bloco de `references/formatos.md`.
4. **Escaleta/beats**: blocos numerados, 1 linha cada (o que acontece · valor que vira · tempo). Rode os testes de `references/estruturas.md` (mas/portanto, vira valor). Leigo travado: Story Spine. Formato longo: escaleta por capítulo. Grave `escaleta.md`. **Aprovação do usuário.**
5. **1º tratamento**: texto completo no formato de entrega (`references/entrega.md`), rápido, só com fatos do brief, com **~25% a mais que as palavras-alvo** (o corte de 20% da etapa 7 traz de volta ao alvo; nascer no alvo e cortar 20% deixa curto). Escreva o final (CTA, última imagem) antes do meio.
6. **Leitura em voz alta cronometrada** (`references/ouvido.md`): rode `tempo.py`, leia alto (ou ouça prévia TTS), marque tropeços, reescreva-os. Anote tempo medido × estimado.
7. **Revisão com corte de 20%**: corte ≥20% das palavras do 1º tratamento e rode o checklist de `references/revisao.md` com revisor cético de contexto limpo. Registre os cortes em `revisao.md`.
8. **Versão final**: `roteiro_vNN.md` + derivados gerados do mestre (locutor, TTS, pauta, deixas) conforme o formato. Apresente (seção Entrega). Mudança depois de aprovado = nova versão.

Formato longo (YouTube, doc, webinar): etapas 5–7 por capítulo e uma leitura do conjunto no fim. Pitch, live e evento: o tratamento é roteiro de deixas com texto integral só na abertura, oferta e fechamento.

## Estrutura por formato

| formato | estrutura |
|---|---|
| institucional, VSL, pitch, anúncio 30–60 s, webinar | StoryBrand: cliente herói, marca guia, plano em 3 passos |
| case, "minha história", doc curto | Story Circle (falas reais) |
| manifesto, marca leve, humor | Kishōtenketsu: a força está na virada |
| explainer, aula gravada | problema → solução → passos → prova → CTA |
| "por que X está em todo lugar?", explicador em colagem (60–90 s) | reconhecer → cavar → história → objeto real → mecanismo → virada → tese → fecho que espelha a abertura |
| YouTube longo | gancho em 30 s + capítulos com re-gancho a cada 1–3 min + pagamento no fim |

Detalhe de cada uma e os testes: `references/estruturas.md`. VSL só ética: sem contador falso, sem "só hoje" falso, prova real ou nenhuma.

## Depoimento, case e documentário (paper edit)

Entre as etapas 3 e 4 entram entrevista, transcrição e montagem:
1. **Pauta** (`pauta_v01.md`): perguntas abertas, uma por vez, na ordem aquecimento → antes → momento da decisão → dúvida → experiência → resultado com número → recomendação para quem está em dúvida.
2. **Na gravação**: peça que a pessoa repita a pergunta na resposta ("Antes de conhecer a padaria, eu…"), para o corte funcionar sem a voz de quem pergunta. Depois da resposta, 3 s de silêncio: a melhor frase costuma vir depois.
3. **Autorização** de uso de imagem e voz por escrito, antes de gravar (Código Civil art. 20); menor de idade, dos responsáveis. Informe ao público o vínculo do depoente com a marca (cliente, funcionário, parceiro pago).
4. **Transcrição** com tempo (skill `video-audio`, transcrever).
5. **Paper edit** (`paper-edit_v01.md`): marque as melhores falas com tempo de origem e monte a escaleta **só com falas reais**, na ordem da estrutura. Corte não pode mudar o sentido do que a pessoa disse.
6. **Narração de costura**: só depois, e só o que as falas não dizem. Lacuna sem fala que a cubra: grave de novo, não invente.

## Entrega

- Arquivos em `roteiro/<slug>/` com os nomes de `references/entrega.md`. Vídeo que não é curto: **2 colunas** (VÍDEO × ÁUDIO); ficção com personagens: Fountain; pitch e webinar: slide × fala; podcast, live, entrevista: pauta; evento: roteiro de deixas.
- Script TTS e texto do locutor são **gerados** do mestre, nunca editados à parte.
- Apresente numa mensagem: mensagem única e estrutura (1 linha cada) · o roteiro · tempo estimado e medido × alvo · palavras cortadas (de → para) · pendências (autorização, prova, nome a conferir) · opções: aprovar, ajustar (o quê), encurtar.
- Vai virar vídeo? Roteiro aprovado em 2 colunas segue para a `video-roteiro`, que faz o shotlist com rota e custo (cada linha vira 1 ou mais planos).

## Armadilhas

- Institucional que lista serviços vira catálogo: 1 ideia central + 3 provas.
- A empresa como heroína ("somos os melhores há 20 anos"): o herói é o cliente.
- Anúncio pensado só com som: no feed a maioria assiste mudo; o texto na tela conta o essencial.
- Live e podcast escritos palavra a palavra soam lidos: pauta com blocos, texto integral só onde precisa.
- Sequência de WhatsApp: fora da janela de 24 h só modelo aprovado pela plataforma, e só para quem aceitou receber.
- Brief para criador com fala decorada: entregue ganchos, mensagens obrigatórias e proibidos; ele fala do jeito dele.
- Nome de pessoa em cerimônia ou agradecimento deduzido: confira grafia e cargo com o usuário.
