# Changelog

Uma linha por mudança. A versão sobe em `VERSION` a cada release.

## 2.9.0 - 2026-12-04
- Efeitos de câmera e de cor do gameplay longo, medidos em 31 momentos conferidos nos 3 vídeos, com significado fixo (P&B = deu errado, vermelho = alarme, branco = transição, negativo e frito = piada absurda, uma vez por vídeo; um efeito forte por momento): componente `Efeito` (`pb`, `alarme`, `lavada`, `negativo` em estrobo, `frito`, `tremida`, `bordas` do lance), `Encolhe` com corte seco e queda linear (`seco`, `ate`) e câmera `foco` com `entrada` (zoom rápido até o personagem, 1,8–3,7× desacelerando, que segura parado). Tabela em `video-gameplay/references/youtube-longo.md`.
- Notícia em colagem estilo documentário (medida no vlog-documentário): componente `Print` — a página entra, a câmera mergulha no trecho com borrão e giro, o marca-texto varre cada linha na palavra dita, um círculo à mão fecha no número e a câmera deriva até o corte; modo cartão para a manchete ao lado de quem fala. `achar_trecho.py` acha as caixas exatas do trecho no print (OCR do Apple Vision por intervalo de caracteres, inclusive trecho em várias linhas).
- Revisão: `Encolhe` e `Efeito` ganharam camadas próprias e um compositor único em função do tempo (o mesmo quadro sai igual em qualquer ordem de render, com teste no navegador); o `Print` enquadra a união dos destaques e do círculo (trecho longo não sai da tela); `mapa.py` valida os dados de `Print`, `Efeito` e `Encolhe`; o `achar_trecho.py` respeita palavra inteira, junta palavra quebrada com hífen, avisa trecho repetido (`--n`) e não desloca com espaço no fim da linha.

## 2.8.0 - 2026-12-04
- Vídeo longo do YouTube na `video-gameplay` (`references/youtube-longo.md`), medido em 3 vídeos inteiros (13, 17 e 26 min) de um canal grande de Fortnite: três tipos (notícia/opinião, desafio longo, história com várias telas) com ritmo medido, estrutura, quadro-base com placar sob a câmera, camadas de texto, provas, encurtar o repetitivo, tensão, piada, morte/vitória, transições, áudio (trilha 12–25 LU abaixo da voz, troca de faixa por bloco) e a peça do motor para cada técnica.
- Peças de vídeo longo no HyperFrames (`assets/hf/youtube.js`, componentes do mapa): `Contador` (placar que pula no evento), `Capitulo` ("PARTE N" em fundo com grão), `Conceito` (palavra em serifa itálica), `Destaque`, `Comentario` (voz do editor), `Flash`, `Encolhe` (moldura de piada em P&B inclinada), `Tensao` (borda pulsando), `Tarjas`. Câmera nova `foco`: zoom seco de 2–3× num ponto (HUD, contador) que vira som.
- Preso ao rosto (medido no crédito de um vlog-documentário: desvio de ~1% da tela e atraso ≤ 1 quadro): `"ancora": "rosto"` em qualquer item do mapa e o componente `Credito` (nome e cargo ao lado da cabeça na altura dos olhos, fio curvo até o ombro), conferidos numa gravação real.

## 2.7.0 - 2026-12-04
- Skill nova `video-gameplay` (etapa interna da `video`, 32 skills): gravação de jogo vira Short/Reels/TikTok ou vídeo longo. `momentos.py` acha os melhores momentos (pico de áudio, troca de cena, eliminação/vitória/contador por OCR do HUD com Apple Vision, falas da transcrição), com nota e folha de 4 quadros por momento; `cortar.py` transforma os aprovados em `plano/edl.json` (gancho com o pico no início, punches de câmera nos eventos de jogo no mapa); `layout.py` acha a câmera do rosto e grava o layout vertical (rosto em cima e jogo embaixo, ou jogo sobre fundo desfocado) com prévia. Perfis de jogo (`generico`, `fortnite`, calibráveis); referências com estilos de ritmo e 14 tipos de edição medidos em vídeos de criadores grandes, detecção e direitos (política de fã do jogo, música, regras das plataformas).
- Técnicas de vlog-documentário (pedido do usuário, a partir de quadros do vídeo): **objeto na cena** (`na_cena: true` no item do mapa: o gráfico mora dentro da câmera do material, anda com punch e zoom, em perspectiva); componente **`Pauta`** (checklist do dia em 3D no canto: item atual nítido, próximos desfocados sem spoiler, feitos com check e riscados, cada gatilho conclui o próximo); **legenda ao lado do rosto** (`brief.legenda_posicao: "rosto"`: presa ao rosto de quem fala, girada para ele, no lado com mais espaço); componente **`Onda`** (linha do som na base, medida do áudio). O `camera.py` grava o rosto por quadro no `camera.json` (`rosto`).
- Correções da revisão: fps do EDL diferente do shotlist agora é recusado (`tempo.py`); `montar_edl.py --validar` aceita fonte sem transcrição; a skill de gameplay ganhou o passo da voz editada e do shotlist, bordas que não cortam palavra, layout só mantido no mesmo formato, mapa do usuário preservado quando o corte muda, momentos longos partidos na maior lacuna, câmera do rosto mais robusta.
- HyperFrames: `layout` no `edl.json` (`cheio | dividido | desfocado`); no dividido o rosto fica contínuo em cima, o punch da câmera mexe só no painel do jogo e a legenda fica sobre a emenda.

## 2.6.0 - 2026-12-04
- Perfil documental e vlog longo (`video-motion/references/mapa.md` §15), medido quadro a quadro num vlog-documentário de ~44 min de um canal grande: abertura fria com falas fortes, apresentação densa com provas na tela, corpo de vlog com legenda simples e gráficos só para nome, rótulo, perfil social e pauta do dia; ritmo de cortes por trecho.
- Receitas novas no HyperFrames: `contorno` (círculo à mão em volta do número ou frase num print), `rotulo` (fio fino até uma etiqueta curta), `nome` (crédito com cargo em serifa itálica), `riscar` (item da pauta cumprido) e `fundo: "chao"` (grade em perspectiva até o horizonte, palco para cartões).
- Palavra de acento: frase em sans caixa-alta com só a palavra-chave em serifa itálica na cor de destaque (`tipografia-e-legenda.md`; papel `fonte.acento`).
- Som: padrões medidos (trilha muda de nível por trecho, SFX só em troca de bloco e revelação, riser que termina no corte + impacto + troca de música, grave de tensão, whoosh agudo ao entrar em gráfico) e **parada seca**: `"trilha": "para"` num plano do shotlist cala a trilha ali (`mixar.py`, com teste).

## 2.5.0 - 2026-12-04
- Animações prontas: o vídeo usa blocos e componentes do catálogo do HyperFrames (~450, código aberto: transições, títulos, texto cinético, legendas, gráficos, câmera, 3D). Busca por `catalog`, instala com `add` (vira código editável), entra no mapa com `componente: "hf:<nome>"` + `variaveis` ou num plano com `pronto`; o `montar_hf.py` monta no tempo certo e recusa bloco não instalado.
- Bibliotecas de prompts e vídeos de motion (ex.: prompt-motion.com) entram só como referência: o item que o usuário escolher é lido, reescrito com a marca e creditado; nada de baixar em lote nem usar o vídeo de outra pessoa.

## 2.4.0 - 2026-12-04
- Catálogo em níveis: as 8 etapas de vídeo (`video-editar`, `video-roteiro`, `video-audio`, `video-motion`, `video-3d`, `video-ia`, `video-vfx`, `video-revisao`) saem da lista que o assistente vê (`disable-model-invocation: true` no Claude Code); a skill `video` é a porta de todo pedido de vídeo, inclusive de uma etapa só (cortar silêncios, legendar, narrar, trilha, efeito, revisão), e abre a etapa certa. Menos descrições no contexto de toda conversa e nenhuma etapa disputando o pedido com a porta. O usuário ainda chama cada etapa com `/nome`; o Codex ignora o campo.
- `checar_pacote.py` exige o campo nas etapas internas (lista `INTERNAS`) e recusa nas portas; ESPEC documenta os níveis.

## 2.3.0 - 2026-12-04
- Explicador em colagem (60–90 s): estrutura no `roteiro` (reconhecer → cavar → história → objeto real → mecanismo → virada → tese → fecho que espelha a abertura) e montagem na `video-motion` (receitas de quadro, piso contra cara de slide, contrato do zoom na foto, movimento em degraus de 12 fps, destaques que entram animados). Ideias estudadas do vox-explainer (comunidade HyperFrames, Apache-2.0), reescritas; as cores e fontes são sempre da marca.
- Plano contínuo (o vídeo que não corta): cada passagem é desenhada para algo sobreviver e virar a próxima batida, uma câmera só, 3 conceitos antes da sequência; `saida: "vira"` no mapa e `Receitas.vira`. Princípio inspirado no onetake (licença não comercial: nada do código entra no Atlas).
- Receitas novas no HyperFrames: `degraus` (12 fps sobre curva suave), `circulo` de destaque, `seta` desenhada com rótulo e `vira`.
- Estilo `papercraft` no catálogo, feito pela skill externa papercraft (MIT), instalável pela `criar-skill`.
- `criar-skill`: skill de fora maior que o padrão do Atlas instala com aviso (só estrutura, segredo e risco bloqueiam); citação com curinga (`assets/x/*.jpg`) não vira falso "arquivo não existe".

## 2.2.0 - 2026-12-03
- Render final na qualidade máxima por padrão (CRF 10, quadros das fontes em PNG) e sem `best-effort`: o HyperFrames recusa gravar com vídeo, imagem ou fonte ainda carregando e a mensagem diz qual mídia falhou. Sem espaço em disco para extrair em PNG, cai para JPG com aviso de quanto liberar.
- Trava do roteiro: com `plano/roteiro.json`, o render final recusa sem "roteiro aprovado" registrado no `projeto.md` (`--sem-aprovacao` explícito registra a exceção). Pedidos diretos sem roteiro (cortar silêncios, legendar) seguem sem trava.
- Nome do arquivo final sempre em slug minúsculo, no `montar_hf.py` e no `entrega.py --proximo-nome` (pasta com maiúscula ou espaço não quebra mais a entrega).
- Legenda própria: `legenda: "propria"` no brief desliga a legenda automática, que reaparecia entre os itens do componente próprio mostrando pedaços soltos de frase; `false` também desliga.
- Novo `video-audio/scripts/compor_voz.py`: junta falas da narração e trechos gravados (depoimentos) numa voz única, com bordas pelo som (o tempo do alinhamento marca o fim da palavra cedo e cortava sílabas), nível igualado com limitador de pico, prova de início e fim de cada parte e `plano/sequencia_tempos.json` para a montagem.
- QA: acusa fala cortada no fim (calibrado em narração real; sem voz isolada diz "não medido", nunca aprova) e, na entrega, versão sem legenda com fundo diferente da com legenda (elemento visual preso à legenda).
- A entrega aprovada registra-se sozinha no estúdio (só a 1ª de cada projeto).
- Método: o prompt de cada agente lista todas as skills da etapa e as regras do cliente do estúdio (a skill que fica fora do prompt não é seguida).

## 2.1.0 - 2026-12-02
- Motion com nome: glossário na `video-motion` liga o que as pessoas pedem (fundo xadrez rolando, loop sem emenda, fundo que respira, pop-in, overshoot, squash & stretch, sticker e colagem, parallax, cursor clicando, máquina de escrever, marca-texto, contador, tremido de desenho, texto cinético, máscara, whip, speed ramp, easing e curvas Bézier) aos números e à receita de cada motor.
- Receitas prontas no HyperFrames (`assets/hf/receitas.js`): fundo infinito (xadrez, grade, pontos, listras, gradiente) com loop perfeito, pop-in com overshoot, squash, sticker, cursor em arco com clique, parallax, máquina de escrever, marca-texto, contador e tremido. Campo `fundo` no plano, entrada do texto pelo perfil da marca e cena própria por plano (`hf/planos/<plano>.js`).
- Catálogo de estilos ganha `sticker-colagem` e `doodle`, com o jeito de mover de cada um.

## 2.0.0 - 2026-12-01
- Motor de vídeo principal agora é o HyperFrames (Apache-2.0, sem limite de pessoas): `video-motion/scripts/montar_hf.py` gera o vídeo em HTML + GSAP a partir dos arquivos do plano (corte, câmera, mapa de animação, legenda com e sem, textos na tela, cartela final, clipes de IA, transições, tema da marca) e renderiza prévia, final e quadros de conferência. Antes de renderizar, recusa montagem incompleta (erro de JS faria o vídeo sair sem as animações e sem aviso) e confere o arquivo final.
- Remotion vira o motor secundário: personagens 3D com fala, efeitos visuais e projetos criados com `--motor remotion`. A versão do motor fica fixa em cada vídeo (`motor:` no `projeto.md`).
- Linha do tempo única (`video/scripts/tempo.py` → `plano/timeline.json`): toda conta de quadros sai dela; um teste de paridade garante que todos os scripts dão o mesmo quadro.
- Voz editada sem motor de render (`video-editar/scripts/voz_editada.py`, ffmpeg, mesma conta de quadros da imagem).
- `preparar.py` confere também o espaço livre em disco (o HyperFrames recusa render com menos de 1 GB).

## 1.5.0 - 2026-12-01
- 31 skills. Nova `sabatina`: testa um plano antes de fazer respondendo sozinho quase tudo (fatos descobertos, decisões óbvias mostradas com o motivo para veto por número) e perguntando só a dúvida real do usuário.
- Vídeo, cortes: o 1º corte sai sozinho com o que é seguro (pausa, silêncio, vício isolado, "nota de edição … fim da nota" falada na gravação) e marca o resto para o usuário decidir; acha fala que a transcrição engoliu e retranscreve só o trecho.
- Vídeo, mapa de animação (`plano/mapa.json`): cada animação numerada com um conceito nascido da fala, palavra-gatilho e intenção de câmera, storyboard obrigatório no gancho, checagem de fórmula repetida e de repetição entre vídeos do cliente; aprovado antes de animar, revisado por número.
- Vídeo, câmera do material gravado (`plano/camera.json`): troca de enquadramento a cada corte, aproximação lenta, punch, câmera que segue o rosto e casada com a entrada e saída das animações; nunca mostra a borda nem salta no meio da fala.
- Vídeo, som por evento: efeitos propostos a partir do que acontece na tela, em até 3 camadas, com escalada até o ápice, pico do whoosh no evento e aviso de som repetido em menos de 20 s; densidade por momento (gancho 1,2 s, corpo 2,5 s).
- Ferramentas grátis: Demucs (separa voz e música), CLAP (busca efeito sonoro pela descrição), WhisperX opcional (alinhamento fino), receitas de mão (elemento na palma, números nos dedos, traço no ar) e `video/scripts/preparar.py`, que confere e instala o que falta no computador, um item por vez com o OK do usuário.
- Epidemic Sound (para assinantes) pelo conector oficial: música e efeitos com recorte no tamanho exato do vídeo; ordem da trilha: arquivo do usuário, Epidemic, Lyria, banco grátis. VoiceStudio como opção local para narrar com a própria voz ou dublar.
- Sites: modo site imersivo na `planejamento-projeto-web` (jornada com um pico, 8 estilos de página, movimento-assinatura, portão contra repetição, motor de rolagem próprio e verificação rolando no computador e no celular).
- `copy`: lista de "cara de IA" ampliada (encenação, ritmo por regra, inflação, sobras de chat) e conferência de que nenhum fato sumiu na reescrita.
- Corrigido: a proposta de efeitos sonoros arredondava as emendas do corte diferente do vídeo (erro de 1 quadro em meio quadro).
- Créditos de ideias estudadas (MIT): fluxo-de-edicao e o vídeo das ferramentas de edição de Lucas Leite, humanizer (blader), grill-me (Matt Pocock), scroll-craft (Nate Herk). Nada copiado literalmente.

## 1.4.1 - 2026-12-01
- Música original por IA na `video-audio`: `musica.py` gera a trilha instrumental com o Lyria do Google AI Studio (mesma chave da `video-ia`; clipe de 30 s ou faixa com fim de até 3 min), mostra o preço antes, respeita o orçamento do brief e registra custo e licença. Faixa do Suno ou de outro lugar entra pelo mesmo comando (`--arquivo`, com a licença).
- Trocar a trilha nunca perde a anterior: ela vai para `audio/trilhas/vNN` com a licença, o prompt e sem crédito de autor sobrando na entrega; vale para Lyria, arquivo do usuário e banco do `acervo`.
- Corrigido: a trava de orçamento da `video-ia` sai com código 3 como documentado e soma o gasto de todas as etapas do vídeo.

## 1.4.0 - 2026-12-01
- 30 skills. Nova `artes`: designer gráfico profissional para folder, flyer, cartão de visita, banner, cardápio, convite e anúncio estático. Três rascunhos em estruturas diferentes, escolha, PDF pronto para gráfica (sangria, TrimBox, vincos do folder, CMYK aproximado) e prova automática que reprova texto fora da área segura, letra pequena, contraste fraco, foto sem dpi e mais de 3 níveis de texto; avisa painel de folder vazio.
- Nova `thumbnail`: capa de vídeo para YouTube, Shorts, Reels e TikTok, pensada junto com o título (3 conceitos com título casado), conferida no tamanho pequeno e testada no A/B do YouTube (Test & Compare).
- Motor de render comum (`design/scripts/render.py`, Chrome headless): carrossel, documentos, artes e thumbnail usam o mesmo; corrigida a faixa branca no fim de PNG alto.

## 1.3.0 - 2026-11-30
- 28 skills. Nova família **Criação**, construída sobre estudos profundos com fontes: `criatividade` (ideias e 3 conceitos — seguro, meio, ousado — com técnicas que tiram a IA do óbvio e avaliação com originalidade obrigatória), `copy` (textos que vendem com pesquisa da voz do cliente, Schwartz e prova para cada promessa; dona da lista de "cara de IA" e das regras legais de publicidade no Brasil, conferidas na fonte), `roteiro-viral` (ganchos em 3 camadas, 12 formatos de rede com tempos, métricas e iteração) e `roteiro` (YouTube, VSL, institucional, aula, podcast, depoimento; escrever para o ouvido em pt-BR, 2 colunas e Fountain). A `video-roteiro` passa a pedir o texto a elas.

## 1.2.0 - 2026-11-30
- 24 skills. Todo vídeo começa organizando e planejando: pasta com o nome do vídeo e todo o material (confirmada com o usuário), cada arquivo organizado e identificado no inventário com **o que tem** e **uso no vídeo**, roteiro do usuário aproveitado ou feito junto com ele, aprovação — só então a produção.
- Organização de produtora: lista do que falta (`plano/faltas.md`) e guia de gravação; ★ na melhor tomada; peças aprovadas do cliente reaproveitadas (`estudio.py cliente peca`); registro de ajustes por minutagem (`plano/ajustes.md`, a entrega recusa ajuste em aberto e lista o que mudou); pacote de publicação e `.srt` automático; `arquivar.py` libera espaço só com o que dá para refazer.

## 1.1.0 - 2026-11-30
- 24 skills. Nova skill `programar`: o método para qualquer tarefa de código (mapear quem usa, fonte única sem remendo, menor diff, prova, revisor; plano em etapas para trabalho grande). Sites, app e web-escalar apontam para ela.
- Nova skill `criar-skill`: cria uma skill nova ou adiciona uma existente (GitHub, zip, pasta) com revisão de segurança e validação, instala fora do pacote (atualizar o Atlas não toca) e registra no catálogo do usuário, que o `estudio.py mostrar` lista e o portal `atlas` usa; ensina skill concisa (≤80 linhas) e avisa remendo.
- Skills ~22% mais curtas (543 KB → 423 KB): saíram exemplos óbvios, simulações, explicações que o modelo já sabe e repetições entre arquivos; regras, números, comandos, contratos, armadilhas e avisos mantidos (revisão antes × depois).
- Corrigido comando da `video-editar` que dependia de variável de shell (quebrava na fase B e no PowerShell).
- Conta do GitHub renomeada: `ricaguedes/atlas`.

## 1.0.0 - 2026-11-30
- Primeira versão pública, com o nome Atlas: 22 skills em 4 famílias. Base (7): `atlas` (portal que encaminha para a skill certa), `estudio` (clientes, marcas, temporadas, aprendizado), `identidade` (logo, paleta e manual de marca), `design` (design system e tokens a partir da marca), `acervo` (mídia de banco com licença registrada), `migrar` (migrar sem parar) e `professor` (aprender um assunto). Vídeo (9): `video` (porta de entrada) e 8 sub-skills (`video-editar`, `video-roteiro`, `video-audio`, `video-motion`, `video-3d`, `video-ia`, `video-vfx`, `video-revisao`). Sites e apps (3): `planejamento-projeto-web`, `web-escalar` e `app`. Negócio (3): `conteudo`, `documentos` e `fotos-produto`.
- Três jeitos de instalar: plugin do Claude Code (`/plugin marketplace add ricaguedes/atlas`), `npx skills add ricaguedes/atlas` e o zip de Releases com `instalar.sh` / `instalar.ps1`. Manifesto de plugin do Codex incluído.
- Licença MIT. README em inglês e em pt-BR.
- Instaladores: `instalar.sh`/`.ps1` perguntam (`--sim`/`--nao`) se podem adicionar ao `~/.claude/CLAUDE.md` e `~/.codex/AGENTS.md` um bloco de 3 linhas que aponta para a skill `atlas`; `desinstalar.sh`/`.ps1` removem as skills do Atlas e o bloco sem tocar `~/.config/estudio`. A antiga skill `video-remotion` e qualquer skill de mesmo nome que não seja do Atlas vão para `~/.config/estudio/backup-skills/` (nunca apagadas sem backup).
- `scripts/exportar_repo.sh` monta a cópia limpa para o GitHub e o `checar_pacote.py --repo` varre tudo (caminhos pessoais, e-mails, IPs, segredos, termos proibidos lidos de fora do repositório).
- `evals/disparo.json` com os casos de disputa entre skills (Black Friday, sair do Supabase, "reescreve esse texto", acervo, vídeo × vídeo por IA) e `evals/pressao.json` com cenários de pressão.
- `checar_pacote.py` confere que o número de skills citado nos textos públicos e manifestos bate com `skills/` e que o README cita todas.
