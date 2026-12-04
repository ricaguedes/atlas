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

## 13. Explicador em colagem (formato do roteiro "explicador em colagem")

Fundo de papel claro; tudo é objeto impresso: foto vira cartão (raio ~18 px, sombra suave, margem branca, giro ±1,5–3°), história vira recorte de jornal, dado vira amostra. Um **círculo de destaque** (cor de destaque da marca) é o fio do vídeo: aparece no gancho, guarda a tese e volta no fim. Cores e fontes são da marca; nunca imite a identidade de um canal conhecido.
- **Receitas de quadro** (declare uma por bloco no mapa, nunca a mesma em dois blocos seguidos): pilha de provas (cartões do mesmo tamanho quase sobrepostos, um por frase); zoom de isolamento (empurra para dentro da foto, o fundo some e fica o recorte com uma seta legendada); dois painéis (prova à esquerda, palavra à direita); grade de amostras (a célula que importa acende, as outras caem a 45%); faixa de nome; recorte de jornal por baixo do texto; círculo que se abre por trás do assunto.
- **Piso contra cara de slide:** ≥ 1 zoom de isolamento, ≥ 1 chegada por zoom invertido num bloco de conclusão, ≥ 2 passagens que saem pelo quadro cheio, ≥ 1 recorte sem fundo fazendo o que um cartão chato não faz, o círculo da tese. Cartão parado ou lado a lado: no máximo 1/3 dos blocos.
- **Contrato do zoom na foto:** entrar numa foto promete que o que importa está dentro dela. Só duas saídas valem: o assunto se solta do fundo e vira o recorte que segue, ou a foto fica cheia e recebe anotações (setas, rótulos, círculo desenhado). Entrar e cortar para outra coisa é proibido.
- **Movimento:** elementos andam a 12 quadros/s sobre curva suave (`Receitas.degraus`), câmera sempre lisa; o elemento reage ~0,1 s antes da causa terminar; 0,3–0,75 s de pausa antes de uma revelação; nenhum trecho de 3 s sem um evento novo (pop, troca, destaque, zoom).
- **Texto na tela:** cada palavra faz um de três trabalhos ou sai: guiar o olho (≤ 3 palavras + seta desenhada que toca o assunto), uma frase promovida por ato (em escada), ou dar nome (crédito, rótulo). Destaque sempre **entra animado** (marca-texto, círculo que se desenha, sublinhado da esquerda para a direita), nunca já pronto.
- **Imagem só real** (`acervo`, com licença): foto nunca é inventada; documento recriado leva o aviso "recriado a partir de…" no quadro.

## 14. Plano contínuo (o vídeo que não corta)

Para lançamento de produto, demonstração e teaser curtos. Em vez de cenas que **substituem** a anterior, cada passagem é desenhada: **algo na tela sobrevive e vira a próxima batida**.
- Exemplos de costura: a barra de busca se abre na janela do app; a janela se reorganiza no celular; um ponto vira o cursor e o cursor escreve o nome; o botão encolhe num ponto que atravessa a tela e vira a primeira linha da cena seguinte; a câmera entra num cartão até ele ser a próxima cena; no fim, tudo se dobra no logo.
- **Uma câmera só**, que segue o assunto um pouco à frente e nunca perde ele; não reenquadre a cada batida (vira metrônomo).
- **Conceito antes da sequência:** proponha 3 ideias centrais diferentes (um elemento que se transforma em tudo; um movimento de câmera atravessando escalas; uma reação em cadeia em que cada batida é a colisão que inicia a próxima; a mesma imagem ganhando resolução) e deixe o usuário escolher.
- Ritmo: batidas de tamanhos diferentes (tamanho igual = slide), pausas curtas que dão força às explosões, quadro com muito respiro (elementos pequenos, fundo grande), movimento acima de ~80 px por quadro só com desfoque de movimento.
- No mapa: o item que costura leva `saida: "vira"` e o próximo item cita no `conceito` o que ele herdou; construa com `Receitas.vira` (o elemento de saída voa para o lugar e o tamanho do de entrada e troca por ele no meio do caminho).

## 15. Perfil documental e vlog longo (acompanhar alguém, entrevista andando)

Medido num perfil de ~44 min de um canal grande de vlog-documentário. Os gráficos são poucos e concentrados; quem segura o resto é a gravação.
- **Abertura fria (0–20 s):** 4–6 falas fortes do personagem e de quem fala dele, cada uma num plano curto, com a frase escrita grande palavra a palavra e a palavra-chave em acento (`tipografia-e-legenda.md`). Uma pergunta e a resposta seca fecham a abertura; a trilha para no corte da resposta.
- **Apresentação (20–60 s), a parte mais densa:** a narração conta quem é e cada fato vira prova na tela: foto do passado em cartões sobre `fundo: "chao"`, o logo citado como herói com fundo desfocado, print de notícia com `marcador` na frase e `contorno` no número, frase central sobre o vídeo escurecido e desfocado. Cortes a cada 2–5 s.
- **Corpo (vlog):** legenda pequena embaixo ou ao lado do rosto, presa à cena (`tipografia-e-legenda.md`), cortes a cada 7–10 s, gráfico só para: `nome` de cada pessoa nova (na 1ª aparição), `rotulo` para dizer quem é quem num plano aberto, cartão do perfil social ao lado da pessoa citada, uma frase-chave em acento por cena. A **pauta do dia** volta a cada bloco e dá o mapa do vídeo: componente `Pauta` (HyperFrames) com `na_cena: true` (cartão em perspectiva no canto, como objeto do lugar; item atual nítido, os próximos desfocados para não entregar o que vem, os feitos com check e riscados; cada gatilho conclui o próximo). `dados`: `titulo`, `itens`, `feitos` (já concluídos quando ela entra), `lado`, `angulo`, `topo`, `largura`. Na cena, o punch e o zoom da câmera levam o cartão junto (e podem tirá-lo do quadro: confira nos stills).
- **Preso ao rosto** (medido: o crédito anda com a cabeça com desvio de ~1% da tela e no máximo 1 quadro de atraso): `"ancora": "rosto"` no item faz a camada andar o quanto o rosto andou desde a entrada (desenhe para o 1º quadro; o `rosto` vem do `camera.json`). Crédito de quem fala: componente `Credito` (`dados`: `nome`, `cargo`, `lado`, `fio`), já preso ao rosto: nome em caixa-alta grossa e cargo em serifa itálica na cor de destaque, ao lado da cabeça na altura dos olhos, ~1,9 largura de rosto do centro, do lado livre, com fio curvo até o ombro; entra no corte (nome por máscara em 10 f). Foto ou cartão do que a pessoa cita ao lado da cabeça: o item com `ancora: "rosto"`.
- **Notícia em colagem** (medido): a página inteira entra no corte e a câmera mergulha no trecho (2,5–3× em ~0,6 s, com borrão e giro de 1–2°), o marca-texto (lilás ou amarelo, por trás do texto) varre o trecho da esquerda para a direita em ~1 s começando ~0,3 s depois do corte, um círculo à mão vermelho-escuro fecha no número em ~0,7 s e a câmera segue derivando (+5%) e girando até ~−4° até o corte (~2,5–3,5 s no total). Variação: a manchete vira cartão com sombra ao lado de quem fala (`modo: "cartao"` + `ancora: "rosto"`). Componente `Print` (§16); as caixas do trecho saem do `achar_trecho.py`.
- **A coisa citada aparece no lugar:** quando a fala cita um objeto, app, número ou pessoa, ele entra **na cena** (`na_cena: true`), em perspectiva e ao lado de quem fala, em vez de um card chapado por cima; sai quando o assunto muda.
- **Onda do som** (conversa longa, podcast): componente `Onda`, linha branca na base que corre com o nível da fala (o `montar_hf.py` mede o áudio). Só em trechos de conversa, nunca junto da legenda de baixo.
- **Ritmo medido:** 13 cortes/min nos primeiros 10 min, 6–9/min depois; picos de troca de imagem nas montagens de transição (b-roll sem fala, cortes no tempo da trilha).
- **Montagem de transição entre blocos:** 8–15 s de detalhes (mãos, objetos, ambiente) com desfoque de movimento, uma frase curta em acento, e a trilha sobe enquanto não há fala.

## 16. Peças de vídeo longo (YouTube, gameplay, notícia)

Componentes do motor (`assets/hf/youtube.js`, só HyperFrames), usados como `componente` de um item; parâmetros em `dados`; números e quando usar: `<skills>/video-gameplay/references/youtube-longo.md`.
- `Contador`: selo/placar sob a câmera do rosto; cada gatilho soma 1 (ou `valores[i]`) com piscada e pulo de escala. `dados`: `rotulo`, `inicio`, `icone`, `cor`, `x`, `y`, `w` (frações), `curto`.
- `Capitulo` (formato `tela-cheia`): "PARTE N" + título em fundo escuro com grão, acende do cinza ao branco. `dados`: `parte`, `titulo`.
- `Conceito`: uma palavra em serifa itálica sobre preto (ou `fundo: "escurecer"`). `dados`: `texto`.
- `Destaque` (formato `enfase`, a legenda some): caixa-alta com contorno na linha da legenda. `dados`: `texto`, `y`.
- `Comentario`: a voz do editor em minúsculas no canto de cima. `dados`: `texto`.
- `Flash`: clarão branco curto no início do item; ponha uma `storyboard.batidas` forte no mesmo ms (impacto). `dados`: `pico`, `quadros`.
- `Encolhe`: o vídeo encolhe, inclina e fica em P&B sobre preto durante o item. `dados`: `escala`, `giro`, `pb`; `seco` + `ate` = corte direto na `escala` e queda linear até `ate` (morte, fracasso).
- `Efeito`: cor ou câmera no plano gravado, com significado fixo. `dados.tipo`: `pb`, `alarme` (vermelho que apaga em ~0,6 s), `lavada` (branco leitoso com desfoque), `negativo` (estrobo; `estrobo: false` fixo), `frito`, `tremida` (`forca`), `bordas` (moldura branca desfocada do lance). Um por momento.
- `Tensao`: brilho nas bordas pulsando e trocando de cor. `dados`: `cores`.
- `Tarjas`: barras de cinema em cima e embaixo. `dados`: `altura`.
- `Print` (formato `tela-cheia` no modo tela): notícia, site ou post estilo documentário (§15). `dados`: `imagem`, `modo` (`tela` | `cartao`), `destaques` e `circulo` em frações da imagem (`python3 <skills>/video-motion/scripts/achar_trecho.py <imagem> "<trecho>" --json`, OCR do macOS; trecho em várias linhas sai com uma caixa por linha), `cor`, `cor_circulo`, `zoom`, `giro`, `fundo`; no cartão, `x`, `y`, `w`. Um gatilho por destaque (começa a varrer na palavra dita) e um para o círculo.
- Zoom num ponto (HUD, contador, personagem, item): `camera[]` com `tipo: "foco"`, `alvo: [x, y]`, `escala` (1,35–3,7) e `entrada` (0 = seco em 2 quadros; 0,3–1 s = zoom rápido que desacelera), de `ms` a `fim_ms`; segura parado e sai seco; vira som (punch).
