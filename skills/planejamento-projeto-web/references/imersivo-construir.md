# Site imersivo: mídia, construção e prova rolando (fase 4)

Leia depois de `docs/IMERSIVO.md` pronto e `impressao.py checar` aprovado. Tokens e fontes vêm do `DESIGN.md` (skill `design`): nenhuma cor crua, nem em sombra (derive do token: `oklch(from var(--background) calc(l * 0.45) c h / 0.7)`).

## 1. Motor de rolagem (mínimo e robusto no iPhone)

Copie `<skills>/planejamento-projeto-web/assets/rolagem.js` e `rolagem.css` para o projeto (React: `src/lib/`, `iniciarRolagem()` no `useEffect` da página e `destruir()` no retorno). Não edite o motor por projeto: o específico vai no código da página, lendo `--p` ou o evento `rolagem`.

- Ato: `<section data-ato="fixo|trilho|fluxo" data-vh="2.4">` com `<div data-palco>` grudado (fixo e trilho). O motor publica `--p` (0 a 1 no trecho grudado; em `fluxo`, da entrada à saída) e `--pv` (vida visível do palco).
- Efeito contínuo = CSS lendo `--p`: `transform: translate3d(0, calc(var(--p) * -24svh), 0) scale(calc(1 + var(--p) * .12))`; íris: `clip-path: circle(calc(clamp(0, (var(--p) - .05) / .38, 1) * 72%))`. Só `transform`, `opacity` e `clip-path`; nunca `top/left/width`, nunca `transition: all`, nem `transition` de transform em elemento movido pela rolagem (atrasa o dedo).
- Deixa (texto que entra e sai pelo progresso): `data-deixa="de ate rampaEntra rampaSai"`. `"0.2"` entra e fica; `"0.1 0.6"` entra, platô, sai (rampas de 30%); `"0 0.7 0"` já aceso na chegada (obrigatório no rosto); `"0.66 1 0.05 0"` fica até o fim. O platô é o ponto: sem ele a linha só toca 100% num pixel. Deixas que dividem o mesmo lugar: rampas curtas (0,05) para não sobrepor texto meio apagado. Elemento com movimento próprio: `data-sobe="0"`.
- Entrada única de seção comum: `data-entra` (filhos sobem 14 px e aparecem uma vez, escalonados 70 ms).
- Trilho: `[data-trilho]` dentro do palco anda exatamente a sobra de largura; com sobra menor que meia tela o motor avisa no console (ponha título e fecho dentro do trilho). Itens assentam um a um (`--k` e `--p` no CSS da página): a foto vai de 0,55 a 1, a etiqueta fica sempre legível e o 1º item já chega assentado.
- Foco por teclado num controle apagado: o motor rola até onde a deixa dele acende.
- Efeito só decorativo pode usar `animation-timeline: view()` dentro de `@supports`; nunca para conteúdo (iPhone antigo não tem).

## 2. Rosto em planos (o padrão premium do hero)

Planeje as camadas antes de buscar imagem; um fundo bonito com texto que desbota não basta.

| plano | material | movimento | regra |
|---|---|---|---|
| longe | fundo limpo (sem o sujeito) ou objeto pequeno e desfocado | o menor | sem sujeito duplicado nem buraco |
| título | HTML de verdade (`h1`) | lento, encolhe um pouco | completo e legível na abertura |
| sujeito | produto ou pessoa com alfa real | sobe e aproxima | passa NA FRENTE do título com a rolagem (oclusão); apoio no chão continua apoiado |
| perto | detalhe grande desfocado | o maior | enquadra; nunca sob o texto |

- Recorte com alfa: skill `fotos-produto` (`recortar.py --motor apple` no mac, `birefnet` no resto; grátis, local). Confira a borda sobre fundo contrastante; tabuleiro xadrez ou fundo branco não é transparência.
- Vizinhos diferem 10 a 30% na taxa; diferença maior parece coisa escorregando. Texto corrido nunca em plano móvel.
- Duas a quatro camadas. Várias divs que andam juntas são um plano só. Ponteiro (inclinação, ímã) é tempero, só com `(hover: hover) and (pointer: fine)`, nunca o único jeito de ver a cena, nunca trava o cursor.
- Escreva abertura, meio e saída: rolar revela uma relação espacial (o sujeito cobre o título, o perto passa por você) e o rosto resolve na próxima seção.

## 3. Mídia: de onde vem

1. Fotos e vídeos do usuário (melhores). Material de celular plano: corrija níveis antes de codificar (ffmpeg `colorlevels` + leve saturação), nunca com filtro CSS na página.
2. Skill `fotos-produto`: recorte, padronização e cena por IA com o produto fiel (`ia.py cena`, o recorte real entra por cima).
3. Skill `acervo`: banco aberto com licença registrada (Wikimedia e Openverse sem chave; time-lapse e macro funcionam muito bem como scrub). Crédito obrigatório vai no rodapé do site.
4. Skill `video-ia` (Google AI Studio: Nano Banana para still, Gemini Omni para clipe): **custo antes** e OK do usuário; um preâmbulo de estilo idêntico em todos os prompts; prompt de clipe para scrub = um movimento contínuo de câmera, devagar, nada entra nem sai do quadro, sem corte.

Nunca texto dentro da imagem gerada (sempre HTML). Olhe cada imagem antes de usar. Fuja da paleta creme e latão de "artesanal" e do gradiente roxo de IA, a menos que a marca peça.

## 4. Vídeo para scrub

```bash
node <skills>/planejamento-projeto-web/scripts/codificar-scrub.mjs bruto.mp4 public/midia/hero.mp4 --ate 10 --qps 24
node <skills>/planejamento-projeto-web/scripts/codificar-scrub.mjs bruto.mp4 public/midia/hero-celular.mp4 --celular --retrato --ate 10 --qps 24
```
- Keyframe a cada 4 a 8 quadros, sem áudio, faststart; o script também tira o pôster do 1º quadro do arquivo codificado (pôster diferente pula quando o vídeo pinta). Alvo: até 6 MB no computador e 3 MB no celular, 5 a 12 s.
- Marcação: `<img data-poster src="hero.webp">` + `<video data-scrub data-src="hero.mp4" data-src-celular="hero-celular.mp4" data-pausa="0.3" muted playsinline>` no mesmo pai. `data-src` (não `src`): o motor baixa como Blob (busca sem depender do servidor), não baixa com menos movimento e prepara o vídeo para o iPhone (que não pinta vídeo mudo nunca tocado).
- Mapa: padrão `vida` (anda da entrada à saída do palco, nunca uma foto parada deslizando); `data-mapa="chega"` termina quando o palco solta (relógio ou medidor que precisa bater o fim junto com a última deixa). `data-pausa` 0,3 a 0,6: rápido nas bordas, assenta no meio, onde está o texto.
- Celular: clipe próprio em retrato (16:9 cobrindo 9:16 perde as laterais e decodifica 4× mais pixels).

## 5. Gosto (vale em qualquer estilo)

- Duas famílias de fonte no máximo; espaçamento entre letras aperta quando o tamanho cresce; título até 2 linhas, subtítulo até 20 palavras, CTA visível sem rolar, no máximo 4 textos no rosto. Abaixo de ~700 px o título desce um degrau.
- Um acento por chão. Página que corta entre chão claro e escuro: o acento tem duas luminosidades (mesmo matiz), e cada seção que troca o tema reescreve `color` junto com o token (cor herdada não se atualiza sozinha). O `.dark` do `tokens.css` por seção resolve.
- Texto sobre imagem: tire a imagem de baixo do texto (máscara, coluna) antes de pensar em scrim; scrim só onde o texto está (canto, faixa ou coluna), irmão do bloco de texto, nunca a tela inteira escurecida.
- Movimento de interface até 300 ms com `ease-out` forte; nada nasce de `scale(0)`; profundidade = sombra com deslocamento, sobreposição, desfoque e escala na distância.
- Imagem com `width` e `height` no HTML; no CSS, sobrescreva os dois ou nenhum.

## 6. Celular e menos movimento

- Direção de arte própria: recompor sujeito, título, corte do perto, trajetos e duração; nunca o computador encolhido. Palco em `100svh`. Confira 390×844 e 360×640.
- Menos movimento (`prefers-reduced-motion`): sem vídeo (pôster), sem deslocamento, opacidade que carrega sentido continua; trilho vira rolagem lateral nativa (o motor faz). Pin que só existia pelo movimento vira composição parada: `data-vh-reduzido="1"` e deixas do rosto acesas (`.rolagem-reduzida .rosto [data-deixa] { opacity: 1 !important }`).

## 7. Regras duras

| nunca | em vez |
|---|---|
| ícone, seta ou texto de "role para baixo" | nada: quem está no topo sabe rolar |
| contador de seção `01 / 06`; sobretítulo em toda seção | sequência não é informação; 1 sobretítulo a cada 3 seções |
| travessão visível | ponto, vírgula, dois-pontos ou parênteses |
| estatística inventada, depoimento ou logo de cliente falso | só número real verificado; sem número, sem contador |
| texto dentro da imagem gerada | HTML selecionável |
| película escura na tela inteira para dar contraste | scrim só onde há texto, medido |
| grade de 3 cartões iguais (ícone + título + texto) | trilho, assimetria, zigue-zague de no máx. 2, tipo no espaço |
| áudio no clipe de scrub ou autoplay com som | sem áudio (o script tira) |
| animar `top/left/width/height`, `transition: all` | `transform`, `opacity`, `clip-path` |
| editar o motor para um efeito do site | código da página lendo `--p` |

## 8. Prova rolando (antes de dizer pronto)

```bash
npm run build && npx vite preview --port 4173        # ou site estático: --pasta dist
node <skills>/planejamento-projeto-web/scripts/rolar.mjs --url http://localhost:4173 --saida docs/rolagem
```
- Roda computador 1440×900, celular 390×844 com toque e menos movimento, com o Chrome instalado (o Chromium do Playwright não decodifica H.264). Amostra cada ato na entrada, ao longo do trecho grudado e na saída, espera o vídeo assentar, e reprova: erro de console, arquivo 404, rolagem lateral, rolagem morta, clipe congelado ou que nunca pinta, deixa que nunca chega a 100%, contraste no **pior quadro** abaixo de 4,5:1 (3:1 texto grande; mede o fundo embaixo de cada letra visível, com o que estiver na frente), travessão.
- Depois, **olhe `folha-*.png`** (uma linha por ato): o pico é a maior mudança e o maior trecho? há silêncio antes? o fim para com conteúdo? algum texto fantasma sobre foto? composição boa no celular?
- Checagem do sentir: role a página uma vez, de cabeça fria, e escreva uma palavra por ato; só então compare com a curva do `IMERSIVO.md`. Onde discordam, a página está errada, não a curva.
- Tab pela página: foco visível em todo chão, ordem igual à visual.
- **Diga sempre o que não foi coberto:** celular de verdade (decodificador do iPhone, Modo Pouco Consumo, toque). Abra no aparelho pela rede local (`npx vite --host`, desligue depois) antes de afirmar que funciona no celular.
- Ao entregar: `impressao.py registrar docs/impressao.json` e guarde o arquivo gerado no estúdio com `estudio.py cliente peca <slug> impressoes-sites.json "registro de impressão digital dos sites imersivos"`.
