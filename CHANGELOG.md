# Changelog

Uma linha por mudança. A versão sobe em `VERSION` a cada release.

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
