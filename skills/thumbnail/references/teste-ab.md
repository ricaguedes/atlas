# Testar capas e trocar capa antiga

Leia ao montar o plano de teste (passo 7), ao ler um resultado ou quando o pedido é "o CTR está baixo". Conferido em 01/12/2026.

## YouTube Test & Compare [OF]

Fonte: support.google.com/youtube/answer/13861714.

Básico (até 3, tempo assistido, onde não vale) está no SKILL.md §Testar e trocar. Detalhes:
- Studio no **computador**, com recursos avançados ativos (conta verificada).
- Dura até 2 semanas. Resultados: **Vencedor**, **Desempenho igual** ou **Inconclusivo** (fica a 1ª enviada).
- Sem A/B nativo (Shorts, infantil) e quer testar mesmo assim: seção abaixo.

Como montar:
1. Suba os **3 conceitos** do `pacote.md` (arquétipos diferentes). Variação só de cor ou de 1 palavra raramente dá resultado conclusivo.
2. Testar capa e título juntos responde "qual pacote"; separados respondem "qual peça". Na dúvida, teste só a capa e mantenha o título.
3. Não mexa no vídeo, título ou descrição durante o teste.

## Sem A/B nativo

Shorts, Reels, TikTok, conteúdo infantil ou conta sem o recurso:
- **Sequência**: troque **uma** variável (capa OU título) e compare janelas iguais, ≥ 7 dias cada, mesmo dia da semana de início. Atenção: impressões mudam com a idade do vídeo; compare vídeos de idade parecida ou use o vídeo antigo e estável.
- **Anúncio**: duas versões do mesmo anúncio com público igual; vence o menor custo por visualização com retenção parecida.
- Reels e TikTok: a capa se define antes de publicar (editar depois não é garantido); escolha pela folha e aprenda pela série, não pelo vídeo isolado.

## Ler o resultado

| sinal | leitura |
|---|---|
| vence no Test & Compare | é a vencedora; registre o padrão |
| CTR sobe e tempo assistido cai | capa promete mais que o vídeo: volte ou ajuste a promessa |
| CTR igual, retenção dos primeiros 30 s melhor | promessa mais honesta; mantenha |
| inconclusivo | volume baixo ou conceitos parecidos demais; não declare vencedor |

Regra prática da skill (não é número oficial): fora do Test & Compare, só compare com ~1.000 impressões por versão e diferença de CTR ≥ 1 ponto; abaixo disso é ruído.

## Trocar capa antiga

Além do critério do SKILL.md (impressões + CTR abaixo da mediana), troque quando:
- a capa tem defeito objetivo (texto ilegível pequeno, canto da duração ocupado, marca antiga);
- o vídeo ganhou relevância nova (temporada, notícia) e a capa não conversa com isso.

Não troque quando: poucas impressões (o problema é distribuição, não capa), vídeo recém-publicado com menos de 7 dias, ou o vídeo está indo bem.

Como: rode `checar_thumb.py` na capa atual (baixe a imagem do Studio) para achar o defeito; faça 2 conceitos novos; use Test & Compare com a atual como uma das 3.

## Registrar

Ao fim do teste, peça ao usuário o resultado (print ou números) e grave o **padrão** vencedor com o comando do SKILL.md §Aprender. Sem resultado medido trazido por ele, não grave `thumb.vencedoras`.
