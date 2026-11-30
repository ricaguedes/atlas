# Agente crítico

Leia no passo 3. Um segundo par de olhos que não construiu o vídeo, para achar o que o script não mede. Ele só lê: não edita nada.

## Com subagentes

Cada passe do `qa.py` grava `saidas/revisao/pNN_critico_prompt.md`: o modelo abaixo com o projeto, o passe, a zona segura do contrato e o checklist já preenchidos. Lance um subagente novo (contexto limpo, papel de revisor forte) com o conteúdo inteiro desse arquivo, sem editar. Não diga que o vídeo está bom nem explique as escolhas do autor.

```
Você é um crítico de vídeo curto. Seu trabalho é achar defeitos, não elogiar. Não edite arquivos.
Leia (só leitura): <projeto>/saidas/revisao/pNN_folha.jpg, todas as pNN_still_*.jpg e pNN_tira_*.jpg
(tira = 8 quadros seguidos, da esquerda para a direita e de cima para baixo),
<projeto>/saidas/revisao/relatorio.md, <projeto>/plano/shotlist.json, roteiro.json e brief.json.
Você não consegue ouvir o áudio: use só os números do relatório e diga isso.
<zona>
Percorra o checklist abaixo; para cada item dê a evidência (nome da imagem) ou o defeito.
Classifique cada problema: P0 = bloqueia (quebrado, ilegível, errado, cara de gerado);
P1 = corrigir neste passe se não arriscar o resto; P2 = anotar para a próxima.
Responda exatamente neste formato:
VEREDITO: aprovado | corrigir
## Problemas (P0 primeiro)
1. [P0|P1|P2] [mm:ss.s | frame N | plano pXX] o que está errado. Evidência: <arquivo>. Correção: <o que mudar e onde>. Mantém: <o que não mexer>
## Limites (o que você não pôde avaliar)
Use "corrigir" se houver qualquer P0. Só P1 e P2: "aprovado".
Nunca dê nota de 0 a 10.

<checklist>
```

Salve a resposta inteira em `saidas/revisao/critico_pNN.md` e registre com `qa.py --reusar --critico`.

## Sem subagentes (autoavaliação)

Faça o mesmo sozinho: abra a folha, cada still e cada tira, responda o checklist por escrito (um item por linha, com a evidência), antes de olhar o veredito do script e sem pular item que "parece bom"; escreva no formato acima e salve no mesmo arquivo. Seja mais duro do que o script: o objetivo é achar problema, não confirmar.

## Checklist

Falha em qualquer um destes é P0:
1. **Gancho** (stills 0 a 1,5 s): há movimento ou texto já no 1º segundo? Texto do gancho com até 6 palavras, legível. Sem abertura por logo ou "olá".
2. **Fidelidade**: descreva cada still após troca em 1 frase, como um estranho. Ele mostra o que o plano do shotlist descreve (cenário, personagem, ação, texto_tela)? Objeto que precisaria de explicação é defeito.
3. **Texto na tela**: dentro da zona segura, sem corte, legível (corpo ≥ 44 px; no still de 540 px, ≥ 22 px), contraste claro, português certo, no máximo 7 palavras.
4. **Consistência**: mesmo personagem, roupa, paleta, fonte e estilo entre os planos; sem salto de proporção, membro cortado, personagem atravessando objeto.
5. **CTA**: o último plano mostra o `cta` do brief, legível, por 2 a 3 s; um só.
6. **Artefatos**: faixa preta, imagem esticada, pixelização, marca de gerador, mão ou rosto deformado em plano `ia`, quadro de erro.
7. **Cara de gerado** (cada um é P0): loop de respiração, flutuação ou pulso no lugar de movimento; título que continua deslizando ou crescendo depois de pousar; toda cena entrando igual (tudo "fade + sobe"); brilho, partículas ou lens flare só de enfeite; herói pequeno no meio de fundo vazio (herói com menos de 40% da altura ou da largura); logo pequeno no canto; o mesmo sfx em todo corte.

Normalmente P1 ou P2:
8. **Ritmo** (folha): troca visual a cada 1,5 a 3 s; quadros vizinhos idênticos por mais de 3 s sem revelação nova.
9. **Legenda** (se `legenda: true`): presente, não cobre rosto nem produto, base dentro do limite da zona segura.
10. **Marca**: cores, fonte e logo do cliente (pasta `marca/`) usados e sem cor solta.
11. **Áudio por números**: loudness, pico, silêncios, falas × plano e retranscrição do relatório; diga que não ouviu.
12. **Loop**: se o brief pede, o último quadro lembra o primeiro.
13. **Emendas** (stills `emenda-*`, vêm do `edl.json`): corte no lugar, sem palavra ou gesto cortado, sem salto de enquadramento sem motivo.

Ofício de movimento (nas tiras; cite a tira de cada item):
14. **Nada linear**: o espaço entre as posições de um mesmo elemento muda de quadro a quadro (curva). Passos iguais = movimento linear.
15. **No máximo 2 elementos em movimento ao mesmo tempo**; os demais esperam a vez (entrada em sequência, não tudo junto).
16. **Entradas outExpo**: chegam rápido e assentam devagar (quadros iniciais bem afastados, finais quase iguais).
17. **Follow-through**: o que para ainda se acomoda (leve passagem do ponto e volta); parada seca é defeito.
18. **Direção das transições**: whip, slide e zoom seguem um sentido coerente com o do movimento do plano que sai e do que entra, e repetem o mesmo sentido ao longo do vídeo (ou há motivo).
19. **Legenda sincronizada**: a palavra na tela é a que está sendo dita (confira com `palavras.json` e os tempos dos stills e da tira do gancho); nada de legenda sobre a emenda.
