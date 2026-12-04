# Contratos do projeto de vídeo

Fonte única da pasta do projeto e dos arquivos entre skills: todas leem e escrevem só nestes caminhos. Campo novo entra aqui primeiro.

## Pasta do projeto

```
<projeto>/
  projeto.md        estado (caminho, etapa, decisões, versão). Lido ao retomar.
  DESIGN.md, design/  identidade e `tokens.json` do projeto (skill `design`), quando houver
  licencas.md       toda fonte externa usada (trilha, sfx, modelos, imagens, clipes de IA)
  _organizacao/     inventário + transcricoes/ silencios/ folhas/ cenas/ (video-editar)
  brutos/           video/ audio/ imagem/ — original, nunca apagado nem sobrescrito
  acervo/           mídia de banco da skill `acervo` (imagem/ video/ musica/ sfx/ icones/ fontes/ 3d/ texturas/ luts/ lottie/, _fontes.json)
  marca/            logo, fontes
  plano/            brief.json, roteiro.json, shotlist.json, custo.json, edl.json, mapa.json, camera.json, timeline.json, sequencia.json, sequencia_tempos.json, cortes-proposta-<nome>.json,
                    faltas.md, ajustes.md (`- [ ] 0:12 — pedido (v01)` → `- [x] … resolvido em v02`), referencia.md
  audio/            narracao.wav | voz_editada.wav (tts/ = narração original quando composta), palavras.json, visemas.json, batidas.json,
                    pronuncias.json, trilha.* (+ trilha.json se gerada por IA), trilhas/ (anteriores vNN, com licença), sfx/ (+ indice.json da biblioteca), mix.wav, .cache/
  elenco/           elenco.json, modelos/, referencias/
  gerado/           ia/ (video-ia), vfx/ (video-vfx), audio/ (separar.py: voz, sem voz, faixas), blender/
  proxies/          cópias H.264 leves
  hf/               projeto HyperFrames (motor principal: index.html gerado + assets; único lugar onde se monta)
  remotion/         projeto Remotion (motor secundário: 3D com personagens, vfx, `--motor remotion`)
  saidas/           revisao/, styleframes/sf_vNN_*.png, preview_vNN.mp4, AAAA-MM-DD_<slug>_<formato>_vNN.mp4 (+ _sem-legenda; slug = nome da pasta em minúsculas e hífens), capa_vNN.png, entrega.md, publicacao_vNN.md, <final>.srt
```

- A pasta do projeto é **a pasta do vídeo** (nome do vídeo, todo o material dentro), indicada e confirmada pelo usuário; sem ela, `~/Videos/<nome-do-video>` (Windows: `%USERPROFILE%\Videos\<nome-do-video>`). `_organizacao/inventario.md` tem, por arquivo, **o que tem** e **uso no vídeo**.
- Versões nunca sobrescrevem (`v01`, `v02`…). Etapa idempotente: saída existe e entrada não mudou → não refaz (nem paga API de novo). Quem grava um arquivo de `plano/`, `audio/` ou `elenco/` valida o formato antes.

## Projeto de render

- Criado só por `python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo editar|motion|3d|vfx [--motor hyperframes|remotion]`, logo depois do `brief.json` (antes do roteiro); grava `motor: hyperframes@X` ou `remotion@X` no `projeto.md` (versão fixa no vídeo). **HyperFrames** (padrão): `hf/` com o GSAP de versão fixa; o `hf/index.html` é gerado pelo `video-motion/scripts/montar_hf.py` a partir do `timeline.json` e dos JSON abaixo (nunca à mão, exceto `hf/mapa/<Componente>.js`); as pastas do projeto são vistas por links `hf/<pasta>`. **Remotion** (padrão de `3d` e `vfx`): instala os pacotes, copia os assets das skills sem sobrescrever, grava `remotion.config.ts` (renderer `angle`, concurrency: não passe `--gl` nos comandos) e liga `remotion/public/<pasta>` → `<projeto>/<pasta>` para todas as pastas acima, menos `remotion/` e `saidas/`.
- Remotion: todo arquivo entra por `staticFile("<caminho do contrato>")` (ex.: `staticFile("audio/mix.wav")`); nunca copie mídia para `public/`.
- Remotion, composição final: id **`Video`** (`src/Video.tsx`, prop `legenda: boolean`), montada pela video-motion; lê os JSON com `calculateMetadata` e escolhe o componente pela `rota`:
  | rota | componente | pasta (copiada da skill) |
  |---|---|---|
  | `material` | `<PlanoMaterial plano edl />` | `src/editar/` |
  | `codigo` | `<Plano3D plano elenco visemas />` | `src/video3d/` |
  | `ia` | vídeo de `plano.midia`, mudo | — |
  | `motion` | componentes de `src/motion/` | `src/motion/` |
  | `vfx` (lista do plano) | nome válido = export de `src/vfx/index.ts[x]` em PascalCase (`texto-atras` → `TextoAtras`; `track:<alvo>` → `Track`, que lê o alvo do nome), props `{ plano, children }`, envolvendo o plano; o `validar_plano.py` reprova nome desconhecido | `src/vfx/` |
- Transcrição (fala gravada e alinhamento de TTS): só `node <skills>/video-audio/scripts/whisper.mjs transcrever <arquivo> --saida <json> [--modelo large-v3-turbo|small] [--glossario <txt>]`, saída `Caption[]` do `@remotion/captions`. Instalação única em `~/.cache/estudio/whisper/`.
- Comandos do Remotion rodam dentro de `remotion/` e gravam em `../saidas/`. Tema da marca: HyperFrames lê os tokens sozinho (`montar_hf.py`); Remotion, um só `src/tema.ts` (modelo em `video-motion/assets`), gerado por `python3 <skills>/design/scripts/tokens.py <tokens.json> --tema-ts remotion/src/tema.ts` (tokens do projeto ou `marca/tokens.json` do cliente no estúdio). À mão, só `tipo`, `legenda` e `look`. `nome` (da marca) é o que a cartela final mostra sem logo. Legenda: um só componente, em `src/motion/`.
- Zona segura 1080×1920: texto e elementos importantes em x 60–940, y 220–1500; legenda e CTA com a base em y ≤ 1400. O grid do perfil mostra só o recorte 4:5 (y 285–1635): texto da capa em y ≥ 285, ou a entrega escolhe um frame com ele dentro do recorte. Outros formatos: mesma proporção.

## projeto.md

Linhas `caminho: editar | motion | 3d | vfx`, `etapa: brief | material | roteiro | aprovado | audio | elenco | cenas | producao | montagem | revisao | entregue`, `versao_atual: v01` e `decisoes:` (uma por linha: `- 2026-11-30 roteiro aprovado pelo usuário`; com `plano/roteiro.json`, sem ela o render final recusa).

## plano/brief.json

```json
{
  "caminho": "3d",
  "objetivo": "explicar o produto", "plataforma": "reels",
  "largura": 1080, "altura": 1920, "fps": 30, "duracao_alvo_s": 45,
  "publico": "…", "cta": "chame no WhatsApp", "tom": "leve",
  "estilo_visual": "cartoon 3D suave", "idioma": "pt-BR",
  "voz": { "provedor": "gemini | elevenlabs | kokoro | nenhuma", "voz": "<id da voz no provedor>" },
  "musica": "trilha livre animada | sem música | brutos/audio/…",
  "legenda": true, "legenda_posicao": "base | rosto (ao lado do rosto, presa à cena; precisa do rosto no camera.json)", "legenda_angulo": 14, "legenda_lado": "auto | esq | dir",
  "orcamento_usd": 0,
  "referencia": ["brutos/video/ref.mp4"]
}
```

`legenda`: `true` = legenda automática de `palavras.json` (e versão `_sem-legenda`); `false` = nenhuma; `"propria"` = um item do mapa com `componente` próprio faz a legenda e a automática não é gerada (o componente lê a variável `legenda` para a versão sem legenda). `orcamento_usd: 0` = só rota grátis. `referencia` (opcional): vídeos de referência; o `referencia.py` da video-editar grava os números em `plano/referencia.md`, que valem acima dos padrões das skills (abaixo do pedido).

## plano/roteiro.json

```json
{
  "titulo": "…", "logline": "uma frase com a ideia do vídeo",
  "personagens": [ { "id": "ana", "nome": "Ana", "descricao_visual": "…", "voz": "" } ],
  "falas": [ { "id": "f01", "personagem": "ana", "texto": "…", "emocao": "animada" } ]
}
```

- `personagem: "narrador"` = voz em off. `falas: []` só vale sem narração (`voz.provedor: "nenhuma"`) ou nos caminhos `editar` e `vfx`.
- Em `editar` e `vfx`, `falas` traz só narração **extra** por TTS (normalmente vazia); a fala gravada vive no `edl.json`.
- `voz` (de `personagens[]` e do brief): id da voz no provedor (ex.: `pm_alex` no kokoro, `Kore` no gemini), nunca descrição. Vazio no personagem = `brief.voz.voz`.

## plano/shotlist.json

```json
{
  "fps": 30, "largura": 1080, "altura": 1920,
  "planos": [
    {
      "id": "p01",
      "rota": "codigo | ia | material | motion",
      "falas": ["f01"],
      "duracao_s_estimada": 3.5,
      "inicio_frame": null, "duracao_frames": null,
      "personagens": [ { "id": "ana", "acao": "acenar", "expressao": "feliz", "posicao": "esquerda" } ],
      "cenario": "…", "luz": "opcional: fonte + direção (planos do mesmo cenário herdam)",
      "camera": { "enquadramento": "close | medio | aberto", "movimento": "parada | dolly-in | orbita | pan" },
      "texto_tela": "…",
      "midia": "brutos/video/x.mp4#4.0-6.5 | plano/edl.json | gerado/ia/p01_v02.mp4",
      "vfx": ["recorte-pessoa", "texto-atras"],
      "sfx": ["hit@fim"],
      "transicao_saida": "corte | whip | fade | zoom", "fundo": "opcional (motion): xadrez | grade | pontos | listras | gradiente | chao, ou {tipo, tam, direcao, respirar, girar}", "pronto": "opcional: {nome, variaveis} de bloco do catálogo do HyperFrames", "trilha": "opcional: para (parada seca: a trilha some neste plano)",
      "prompt_ia": "opcional", "prompt_ia_frame_ini": "opcional", "prompt_ia_frame_fim": "opcional"
    }
  ]
}
```

- `rota` → quem produz: `codigo` video-3d, `ia` video-ia, `material` video-editar, `motion` video-motion. `vfx` (opcional): efeitos que a video-vfx prepara antes.
- `midia` é **o** arquivo que entra no vídeo: quem gera variações grava aqui a escolhida; o resto fica em `gerado/`.
- Arquivo gerado em modo simulado tem ao lado `<arquivo>.json` com `"simulado": true`; a video-revisao reprova entrega que use algum.
- **O áudio é o relógio.** `inicio_frame`/`duracao_frames` ficam `null` até o `cronometrar.py` (video-audio) preencher:
  - com fala: começa 6 frames antes da 1ª palavra da 1ª fala do plano (o 1º plano começa no 0) e termina onde o próximo começa;
  - sem fala: `round(duracao_s_estimada × fps)`, encaixado na batida mais próxima se houver `batidas.json`;
  - `midia: "plano/edl.json"`: é o 1º plano (a voz editada começa no frame 0) e dura `round(duracao_ms do edl × fps / 1000)`, travado (não escala nem vai para a batida); os planos seguintes começam depois dele.
- **Transição de saída de T frames:** o plano dura na tela `duracao_frames + T` e o seguinte começa exatamente no seu `inicio_frame`, sem adiantar a timeline (whip/zoom T=10, fade T=12; corte T=0).
- `sfx`: nomes canônicos `whoosh whip hit riser pop ding click sub-drop`. `nome` = início do plano, `nome@2.5` = 2,5 s depois do início, `nome@fim` = fim do plano. Ali cai o transiente (impacto) ou o pico (whoosh, whip); pop, clique e ding começam ali; o riser termina ali. 3 tomadas por nome, em revezamento. Whoosh em `whip`/`zoom` é automático (não liste). Densidade por **momento** (sons a ≤ 4 frames = 1 momento, ≤ 3 camadas): 1 a cada 2,5 s no corpo, 1 a cada 1,2 s no gancho (`mapa.gancho_fim_ms`, padrão 4 s); o `mixar.py` confere e avisa. Proposta pelos eventos da tela: `video-audio/scripts/eventos_sfx.py`.
- **Som:** `audio/mix.wav` é a única fonte de som do vídeo final; vídeos entram mudos e nenhum componente toca sfx ou trilha.

## audio/palavras.json

```json
{
  "fonte": "audio/narracao.wav", "fps": 30,
  "falas": [ { "id": "f01", "inicio_ms": 120, "fim_ms": 2380,
      "palavras": [ { "texto": "Olá", "inicio_ms": 120, "fim_ms": 410 } ] } ]
}
```

- Tempos em ms relativos à `fonte`. No `editar`, `fonte` é `audio/voz_editada.wav` (render da composição de corte), cada fala tem o id do trecho do EDL (`t01`…) e as legendas saem daqui.
- Narração + trechos gravados (depoimento): `video-audio/scripts/compor_voz.py` lê `plano/sequencia.json` (`{"partes":[{"fala":"f01","folga_ms":30},{"trecho":"<arquivo>","de_ms":0,"ate_ms":0,"texto":"…"}]}`) e grava a voz única em `audio/narracao.wav`, este arquivo com `"composta": true` (falas `f01`…, trechos `t01`…) e `plano/sequencia_tempos.json` (`inicio_ms`/`fim_ms` de cada parte e, no trecho, `arquivo` e `corte_de_ms`: o plano do trecho entra em `inicio_ms` com o vídeo em `corte_de_ms` e vai até o `inicio_ms` da parte seguinte). Bordas pelo som, nunca pelo tempo do alinhamento.
- `audio/pronuncias.json`: `{ "Marca X": "márca xis" }`, aplicado sempre antes do TTS. Números e siglas por extenso no roteiro.
- `audio/batidas.json`: `{ "bpm": 120, "batidas_ms": [..], "fortes_ms": [..] }`.

## audio/visemas.json

`{ "fps": 30, "conjunto": "oculus15", "falas": [ { "id": "f01", "personagem": "ana", "quadros": [ { "frame": 4, "visema": "aa", "peso": 1.0 } ] } ] }`. Oculus 15: `sil PP FF TH DD kk CH SS nn RR aa E I O U`. Só grava mudança; `frame` absoluto; quem renderiza converte para o que o modelo tem.

## elenco/elenco.json

```json
{ "personagens": [ { "id": "ana", "formato": "glb | vrm", "modelo": "elenco/modelos/ana.glb", "referencia": "elenco/referencias/ana.png",
  "animacoes": { "parado": "Idle", "falar": "Talk", "acenar": "Wave" }, "boca": "morph | mandibula | nenhuma", "boca_alvo": "opcional: morph/osso" } ] }
```

A rota é do plano, não do personagem. Personagem só de planos `ia` pode ter só `id` e `referencia`. Licença de cada arquivo em `licencas.md`.

## gerado/vfx/manifesto.json

`{ "<plano>": { "<tipo>": { "arquivo": "gerado/vfx/<plano>_<tipo>_vNN.<ext>", … } } }` — versão mais nova de cada tipo, sem simulados. Tipos: `recorte`, `profundidade`, `camera`, `reenquadro`, `track-<alvo>`, `objeto`. Gravado pela video-vfx, lido por `src/vfx/`.

## licencas.md

Uma linha por arquivo externo, gravada por quem o trouxe: `- <caminho>: <licença> — <url ou "gerado por <serviço>"> (<autor>)`, com `[atribuição obrigatória]` quando a licença exigir crédito. A entrega copia para o `entrega.md`.

## plano/edl.json

Timeline de corte do material gravado (`trechos[]` com `focos` opcional para reenquadrar; `layout` opcional da `video-gameplay`, montado só pelo HyperFrames). Formato (com o `layout`) e regras de corte: `<skills>/video-editar/references/corte-transcricao.md`. Plano com `midia: "plano/edl.json"` usa a timeline inteira.

## plano/mapa.json

Plano das animações (video-motion), aprovado **antes** de animar; ids estáveis para revisão por número ("mo04 mais lento"). Tempos em ms na linha do tempo do vídeo final.

```json
{ "versao": 1, "edl_duracao_ms": 61230, "gancho_fim_ms": 4200, "fechamento_ms": 52000,
  "itens": [ { "id": "mo01", "inicio_ms": 800, "fim_ms": 4100, "formato": "tela-cheia | sobreposicao | lateral-esq | lateral-dir | enfase",
               "conceito": "ideia visual em 1 frase, nascida desta fala", "componente": "Mo01 | componente do motor (mapa.md §15–16) | hf:<bloco do catálogo> (+ variaveis)", "dados": "opcional: parâmetros do componente", "na_cena": "opcional: true = dentro da câmera do material (anda com punch e zoom)", "ancora": "opcional: rosto = anda com o rosto (camera.json)", "gatilhos": [ { "palavra": "triplicou", "ms": 2350 } ],
               "saida": "corte | cima | baixo | esq | dir | vira", "camera": "intenção (antes/durante/depois)", "status": "proposto | aprovado | feito",
               "storyboard": { "camadas": "…", "camera": "…", "batidas": [ { "ms": 2350, "evento": "trava", "forca": "forte" } ], "heroi": "…", "vida": "…", "saida": "…" } } ],
  "camera": [ { "id": "cam01", "tipo": "punch | trava | zoom | foco (alvo [x, y] em frações, escala, entrada em s: zoom no HUD ou no personagem)", "ms": 6100, "fim_ms": 7000, "palavra": "nunca" } ] }
```

`lateral-esq`: animação à esquerda, rosto no terço direito enquanto ela está na tela. `tela-cheia` esconde a câmera (nada de movimento embaixo). Item que começa ou termina num corte usa o tempo **do corte** (EDL), não o da palavra. `edl_duracao_ms` (com EDL) = `duracao_ms` do edl de onde o mapa saiu: `mapa.py`, `camera.py` e `eventos_sfx.py` recusam se o corte mudou. `storyboard` obrigatório nos itens do gancho (`inicio_ms` < `gancho_fim_ms`). `componente` vazio = genérico do formato (`Enfase`, `Card`, `TelaCheia`); `status: feito` exige componente registrado. Som: o item chega em `inicio_ms`, bate em cada gatilho e batida, sai em `fim_ms`; a legenda some durante `enfase`. Lido por `camera.py` (video-editar) e `eventos_sfx.py` (video-audio); a `Video` desenha cada item pelo `componente` (`src/motion/mapa.tsx`).

## plano/camera.json

Câmera do material gravado, gerada por `<skills>/video-editar/scripts/camera.py` (base automática + `mapa.json` + rosto); formato das chaves: `<skills>/video-editar/references/camera.md`. `eventos[]` = movimentos visíveis para o som: `{ "id": "cam03", "ms": 6100, "tipo": "punch | chegada | rampa | alternancia | trava", "forca": "leve | media | forte" }`.

## plano/timeline.json

Linha do tempo calculada **uma vez** por `python3 <skills>/video/scripts/tempo.py <projeto>` (fonte única: todo script Python conta frames por ele; os motores de render só leem este arquivo): `fps`, `duracao_frames`, `planos[]` (`inicio`, `dur`, `saida`, `T`, `entradaT`), `trechos[]` do EDL (`inicio`/`fim` no vídeo, `fonte_inicio`, `fade`), `emendas[]` e `mapa[]` em frames. Arredondamento = Math.round. Refaça depois de cronometrar, corte ou mapa novo.

## plano/custo.json

```json
{ "moeda": "USD", "conferido_em": "AAAA-MM-DD",
  "itens": [ { "etapa": "video-ia", "servico": "<modelo>", "quantidade": 24, "unidade": "s",
               "preco_unit": 0.07, "total": 1.68, "real": false } ],
  "total_estimado": 1.68, "total_real": 0 }
```

Estimativa (`real: false`) vai com o roteiro e é aprovada junto. Cada gasto efetivo entra como item `real: true` e soma em `total_real`. `total_real` > 1,5× `total_estimado`: pare e pergunte.

## saidas/

- `revisao/relatorio.md`: cabeçalho `Correções usadas: N de 3` e uma seção `## Passe N — Veredito: aprovado | corrigir` por passe (a mais nova primeiro), com o tipo (1º passe, correção, render final), problemas por frame, medidas e correções. Arquivos do passe: `pNN_folha.jpg`, `pNN_still_*.jpg`, `pNN_tira_*.jpg`, `pNN_dados.json`, `pNN_critico_prompt.md`, `critico_pNN.md`; recorte da capa: `capa_vNN_recorte.png`.
- `entrega.md`: uma seção `## vNN` por versão.
