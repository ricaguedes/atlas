# Mapa de animação

Leia na etapa Mapa (antes de animar qualquer item) e ao construir cada item. É a etapa que mais decide a qualidade: aqui mudar é barato; depois do render, um conceito fraco custa uma rodada. Formato do `plano/mapa.json`: `<skills>/video/references/contratos.md`.

## Princípio

- **A fala decide a animação.** Para cada ideia, a forma visual que explica *aquela* ideia; nunca encaixar a fala num modelo. O estilo (marca, `TEMA.perfil`, preferências do cliente) é o que fica constante.
- **Repertório não é obrigação:** os genéricos (`Enfase`, `Card`, `TelaCheia`) e as peças do cliente são ponto de partida. No gancho, um conceito próprio do assunto vale mais, para os vídeos do cliente não saírem iguais.
- **Mostrar a coisa de verdade** quando dá (a tela do app abrindo, a imagem se formando, o produto girando) explica mais que um card com o nome dela. Sem exagero.
- **Um protagonista por vez:** dois itens ao mesmo tempo só se um for claramente secundário.

## 1. Ler a fala

`python3 <skills>/video-motion/scripts/mapa.py falas <projeto>`: uma frase por linha no tempo do vídeo final e cada corte (troca de plano, emenda do `edl`) com o tempo exato. Os ms das palavras de um trecho: `--palavras 12.0-18.5`. Leia o vídeo inteiro antes de propor. Notas do usuário sobre animação (no pedido, em `plano/ajustes.md`) vêm primeiro: faça como pedido e complete só o que faltou.

## 2. Trechos e densidade

- Com corte gravado, grave em `edl_duracao_ms` a `duracao_ms` do `plano/edl.json` lido (o mapa fica preso àquele corte). Defina `gancho_fim_ms` (onde a promessa foi entregue e o conteúdo começa) e `fechamento_ms` (começo do CTA/conclusão). O que o brief não disse, confirme numa linha já com a proposta: "Gancho até 0:04,2, explicativo, fechamento a partir de 0:52. Confere?".
- **Densidade:** gancho denso, quase frase a frase, e com a energia mais alta; corpo só nos pontos de explicação; fechamento limpo para o CTA. Preferência de densidade do cliente (estúdio) vale mais.
- Planeje o gancho primeiro e com mais detalhe: é o que segura a retenção.

## 3. Onde entra, onde não

- **Entra** onde explica melhor que a câmera ou dá ênfase real: processo, passo a passo, comparação, antes e depois, número, lista, conceito abstrato, ferramenta ou marca citada, a frase-chave.
- **Não entra** para enfeitar fala que se sustenta sozinha, nem onde a imagem já mostra o assunto (tela gravada, produto na mão), salvo um destaque pontual. Ênfase demais perde força.

## 4. Formato

| formato | quando | genérico |
|---|---|---|
| `tela-cheia` | conceito, processo, número grande; a fala continua por baixo | `TelaCheia`: câmera virtual em 2 camadas, gatilhos chegam e recentram, último = herói |
| `sobreposicao` | coisa curta sobre o apresentador (etiqueta, número, ícone), fundo transparente | `Card` |
| `lateral-esq` / `lateral-dir` | lista ou card grande ao lado; a câmera leva o rosto ao terço oposto | `Card` no lado |
| `enfase` | a frase-chave escrita na hora em que é dita, com degradê embaixo; a legenda some | `Enfase`: palavra a palavra, linhas recentrando; vai até o último gatilho |

Todo item chega já em movimento e tem saída própria (`saida`); com `corte`, o corte leva.

## 5. Tempo

- **Duração** = o trecho da fala que o item ilustra: mínimo ~2 s, típico 3–8 s; acima de ~12 s, divida em cenas com trocas.
- **Leitura:** com texto, segure ~1–1,5 s depois da última palavra, salvo corte ou outro item logo depois.
- **Gatilho:** cada entrada importante tem palavra e ms exatos (`--palavras`). O elemento que representa a palavra entra NA palavra, nunca em intervalo fixo. `palavra` pode ser o rótulo ("3 tipos") desde que uma palavra dele seja a falada.
- **Início:** no 1º gatilho ou no corte; item que começa vazio esperando a fala parece erro.
- **Borda no corte:** item que começa ou termina junto de um corte usa o **tempo do corte**, não o da palavra. A folga das bordas põe o corte ~0,1–0,3 s antes da 1ª palavra: marcado pela palavra, o item vaza frames no trecho vizinho (numa tela-cheia, um flash do rosto).

## 6. Câmera em volta (intenção em palavras)

- Por item, quando houver o que dizer, no campo `camera`: antes ("acelera para dentro do rosto até o corte"), durante ("rosto no terço esquerdo"), depois ("chega de baixo, na direção da saída, e freia"). Curvas e valores são da câmera do material (`<skills>/video-editar/references/camera.md`), não daqui.
- **Batidas de câmera fora dos itens** em `camera[]`: punch seco na palavra de ápice, trava, zoom. Poucas: cada uma é um evento.
- A saída de um item pede a câmera chegando na mesma direção; a entrada num corte pede a câmera acelerando antes. Sob tela-cheia a câmera não aparece: nada ali.

## 7. Storyboard (obrigatório no gancho)

Campo `storyboard` do item: `camadas` (fundo, meio e frente: o que há e como se move), `camera` (a câmera virtual dentro da animação), `batidas` (`[{ms, evento, forca}]`, com evento em palavras livres: `vidro_trinca`, `ponteiro_trava`; viram som), `heroi` (o ápice), `vida` (o que se move depois de tudo entrar, com propósito) e `saida`. No corpo, opcional. Na construção, o storyboard aprovado é a especificação: o que não der para fazer como descrito, diga no resumo.

## 8. Antes de mostrar

Releia (sobretudo o gancho):
1. O conceito nasce desta fala ou serviria para qualquer vídeo?
2. A energia combina com aquele ponto?
3. Estou repetindo a fórmula (toda animação com zoom e impacto, mesma entrada, mesmo componente)?

Depois: `mapa.py validar <projeto>` (tempos, gatilhos, cortes, leitura, protagonistas, repetição, storyboard, conceito parecido com vídeo anterior do cliente). Erro corrige; aviso, decida e diga.

## 9. Revisão

- Mostre numerado, uma linha por item: `mo03 0:11,6–0:15,5 tela-cheia — as categorias chegam e a última vira herói · câmera: —`. Vídeo longo: aprove por trecho, começando pelo gancho.
- O usuário aprova, ajusta ou risca por número. Aprovado = `status: aprovado`; riscado sai do arquivo e o id não volta; item novo continua a numeração. Antes de regravar, copie o mapa atual e valide com `--antes <cópia>` (status e ids preservados).
- "mo04 mais lento" mexe só no mo04. Feedback geral ("básico", "amador", "sem vida") = **refazer**: diga em 1 frase a nova direção de cada item e reconstrua, não retoque.

## 10. Assets

- Liste a pasta do projeto antes (`_organizacao/inventario.md`): o arquivo pode estar lá com outro nome. Logo, print, gravação de tela, foto de produto: peça ao usuário ou busque com a skill `acervo`; nunca improvise genérico. Forma, diagrama, boneco e cena montada não são asset: o código desenha.
- Asset que ainda não chegou: construa com `<Faltando o="logo X" w h />` no tamanho e no tempo dele (aparece no still e na revisão). Chegou: troque e renderize de novo só esse item.

## 11. Construir

- Item com conceito próprio = componente com o nome do `componente`. HyperFrames: `hf/mapa/<Componente>.js` com `window.<Componente> = (tl, item) => {…}`; `item` traz `ini`, `fim`, `gatilhos[].t` e `palavras[].t` em segundos do vídeo; desenhe dentro de `#mapa` e anime só em `tl` (copie os blocos de `assets/hf/mapa.js`: `chegada`, `cresce`, `saida`). Remotion: `src/motion/mapa.tsx`, registrado em `MAPA`, `PropsItem` em frames locais; blocos `CameraVirtual`, `grupoCentrado`, `chegada`, `saidaEstilo`, `Faltando`, `largura`. Meça texto só depois que as fontes carregam.
- **Som:** o item chega em `inicio_ms`, bate em cada gatilho (e nas `storyboard.batidas`) e sai em `fim_ms` na direção `saida`. A `video-audio` lê isso do mapa; movimento forte fora desses tempos fica mudo: não faça. Deriva, partícula e reflexo não são evento.
- **Tela-cheia:** cena completa (fundo + câmera virtual), aproximação e deriva em paralelo. **Sobreposição:** só os elementos, fundo transparente; flash, se houver, no próprio elemento (flash de quadro inteiro sobre o apresentador parece defeito). **Lateral:** elementos do lado oposto ao rosto.
- **Diagramação:** cada elemento alinhado ao que acompanha (etiqueta ao ícone, linhas de um bloco à mesma margem), espaços em `g()`, lista alinhada à esquerda com um tamanho só, texto ≥ 28 px em 1080 e dentro da zona segura. Desalinhamento é o que mais denuncia amador.
- **Conferir:** `montar_hf.py <projeto>` sem erro (Remotion: `npx tsc --noEmit`); stills de cada item na entrada, no ápice (gatilho) e na saída; olhe e corrija. Depois `status: feito` e `mapa.py validar <projeto>` de novo (`--final` antes do render final).

## 12. Repertório do cliente

- Antes de propor: peças do cliente (`estudio.py mostrar`) e o aviso de conceito repetido do `validar`.
- Na entrega: `estudio.py entregue "video <formato> <caminho> | $(python3 <skills>/video-motion/scripts/mapa.py conceitos <projeto>)"` registra os conceitos usados (o próximo `validar` avisa repetição).
- Componente que ficou bom vira peça-base: copie-o para um arquivo próprio (`<Nome>.tsx`) e guarde com `estudio.py cliente peca <cliente> <arquivo> "<uso>"`. No próximo vídeo ele entra em `src/motion/` e no `MAPA`, e a qualidade não depende de acertar tudo de novo.
