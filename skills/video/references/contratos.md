# Contratos do projeto de vídeo

Fonte única da pasta do projeto e dos arquivos que passam de uma skill para outra. Todas as skills do pacote leem e escrevem só nestes caminhos. Campo novo entra aqui primeiro.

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
  plano/            brief.json, roteiro.json, shotlist.json, custo.json, edl.json, cortes-proposta-<nome>.json, referencia.md
  audio/            narracao.wav | voz_editada.wav, palavras.json, visemas.json, batidas.json,
                    pronuncias.json, trilha.*, sfx/, mix.wav, .cache/
  elenco/           elenco.json, modelos/, referencias/
  gerado/           ia/ (video-ia), vfx/ (video-vfx), blender/
  proxies/          cópias H.264 leves
  remotion/         projeto Remotion (único lugar onde se edita)
  saidas/           revisao/, styleframes/sf_vNN_*.png, preview_vNN.mp4, AAAA-MM-DD_<projeto>_<formato>_vNN.mp4 (+ _sem-legenda), capa_vNN.png, entrega.md
```

- Crie a pasta do projeto onde o usuário indicar; sem indicação, ao lado do material bruto ou em `~/Videos/<projeto>` (Windows: `%USERPROFILE%\Videos\<projeto>`).
- Versões nunca sobrescrevem: `v01`, `v02`… Etapa idempotente: saída existe e entrada não mudou → não refaz (não paga API de novo).
- Quem grava um arquivo de `plano/`, `audio/` ou `elenco/` valida o formato antes.

## Projeto Remotion

- Criado só por `python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo editar|motion|3d|vfx`, logo depois do `brief.json` (antes do roteiro). Ele instala os pacotes, copia os assets das skills sem sobrescrever o que já existe, grava `remotion.config.ts` (renderer `angle`, concurrency: não passe `--gl` nos comandos) e liga `remotion/public/<pasta>` → `<projeto>/<pasta>` para todas as pastas acima, menos `remotion/` e `saidas/`.
- No código, todo arquivo entra por `staticFile("<caminho do contrato>")` (ex.: `staticFile("audio/mix.wav")`). Nunca copie mídia para `public/`.
- Composição final: id **`Video`** (`src/Video.tsx`, prop `legenda: boolean`), montada pela video-motion. Lê os JSON do contrato com `calculateMetadata` e escolhe o componente pela `rota`:
  | rota | componente | pasta (copiada da skill) |
  |---|---|---|
  | `material` | `<PlanoMaterial plano edl />` | `src/editar/` |
  | `codigo` | `<Plano3D plano elenco visemas />` | `src/video3d/` |
  | `ia` | vídeo de `plano.midia`, mudo | — |
  | `motion` | componentes de `src/motion/` | `src/motion/` |
  | `vfx` (lista do plano) | nome válido = export de `src/vfx/index.ts[x]` em PascalCase (`texto-atras` → `TextoAtras`; `track:<alvo>` → `Track`, que lê o alvo do nome), props `{ plano, children }`, envolvendo o plano. O `validar_plano.py` reprova nome desconhecido | `src/vfx/` |
- Transcrição (fala gravada e alinhamento de TTS): só `node <skills>/video-audio/scripts/whisper.mjs transcrever <arquivo> --saida <json> [--modelo large-v3-turbo|small] [--glossario <txt>]`, saída `Caption[]` do `@remotion/captions`. Instalação única em `~/.cache/estudio/whisper/`.
- Comandos rodam dentro de `remotion/` e gravam em `../saidas/`.
- Tema da marca: um só `src/tema.ts` (modelo em `video-motion/assets`), gerado por `python3 <skills>/design/scripts/tokens.py <tokens.json> --tema-ts remotion/src/tema.ts` (tokens do projeto ou `marca/tokens.json` do cliente no estúdio). À mão, só `tipo`, `legenda` e `look`. `nome` (nome da marca) é o que a cartela final mostra quando não há logo. Legenda: um só componente, em `src/motion/`.
- Zona segura 1080×1920: texto e elementos importantes em x 60–940, y 220–1500; legenda e CTA com a base em y ≤ 1400. O grid do perfil mostra só o recorte 4:5 (y 285–1635): texto que deve aparecer na capa fica em y ≥ 285, ou a entrega escolhe um frame em que ele esteja dentro do recorte. Outros formatos: mesma proporção.

## projeto.md

```
caminho: editar | motion | 3d | vfx
etapa: brief | material | roteiro | aprovado | audio | elenco | cenas | producao | montagem | revisao | entregue
versao_atual: v01
decisoes:
- 2026-11-30 roteiro aprovado pelo usuário
```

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
  "legenda": true,
  "orcamento_usd": 0,
  "referencia": ["brutos/video/ref.mp4"]
}
```

`orcamento_usd: 0` = só rota grátis. `referencia` (opcional): vídeos de referência do usuário; o `referencia.py` da video-editar grava os números deles em `plano/referencia.md`, que valem acima dos padrões das skills (abaixo do pedido).

## plano/roteiro.json

```json
{
  "titulo": "…", "logline": "uma frase com a ideia do vídeo",
  "personagens": [ { "id": "ana", "nome": "Ana", "descricao_visual": "…", "voz": "" } ],
  "falas": [ { "id": "f01", "personagem": "ana", "texto": "…", "emocao": "animada" } ]
}
```

- `personagem: "narrador"` = voz em off. `falas: []` só vale sem narração (`voz.provedor: "nenhuma"`) ou nos caminhos `editar` e `vfx`.
- Nos caminhos `editar` e `vfx`, `falas` traz só narração **extra** gerada por TTS (normalmente vazia). A fala gravada vive no `edl.json`.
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
      "transicao_saida": "corte | whip | fade | zoom",
      "prompt_ia": "opcional", "prompt_ia_frame_ini": "opcional", "prompt_ia_frame_fim": "opcional"
    }
  ]
}
```

- `rota` → quem produz: `codigo` video-3d, `ia` video-ia, `material` video-editar, `motion` video-motion. `vfx` (opcional): efeitos que a video-vfx prepara antes.
- `midia` é **o** arquivo que entra no vídeo. Quem gera variações grava aqui a escolhida; o resto fica em `gerado/` como histórico.
- Arquivo gerado em modo simulado tem ao lado `<arquivo>.json` com `"simulado": true`. A video-revisao reprova a entrega que use algum.
- **O áudio é o relógio.** `inicio_frame`/`duracao_frames` ficam `null` até o `cronometrar.py` (video-audio) preencher:
  - com fala: começa 6 frames antes da 1ª palavra da 1ª fala do plano (o 1º plano começa no 0) e termina onde o próximo começa;
  - sem fala: `round(duracao_s_estimada × fps)`, encaixado na batida mais próxima se houver `batidas.json`;
  - `midia: "plano/edl.json"`: é o 1º plano (a voz editada começa no frame 0) e dura `round(duracao_ms do edl × fps / 1000)`, travado (não escala nem vai para a batida); os planos seguintes começam depois dele.
- **Transição de saída de T frames:** o plano dura na tela `duracao_frames + T` e o seguinte começa exatamente no seu `inicio_frame`. Assim a transição não adianta a timeline (whip/zoom T=10, fade T=12; corte T=0).
- `sfx`: nomes canônicos `whoosh whip hit riser pop ding click sub-drop`. `nome` = início do plano, `nome@2.5` = 2,5 s depois do início, `nome@fim` = fim do plano. Nesse ponto cai o transiente medido (ataque) do som; whoosh/whip/riser terminam ali. Cada nome tem 3 tomadas que se revezam. Whoosh em `whip`/`zoom` é automático (não liste). Mais de 1 sfx a cada 2,5 s soa desenhado (o validador avisa).
- **Som:** `audio/mix.wav` é a única fonte de som do vídeo final. Vídeos entram mudos; nenhum componente toca sfx ou trilha por conta própria.

## audio/palavras.json

```json
{
  "fonte": "audio/narracao.wav", "fps": 30,
  "falas": [ { "id": "f01", "inicio_ms": 120, "fim_ms": 2380,
      "palavras": [ { "texto": "Olá", "inicio_ms": 120, "fim_ms": 410 } ] } ]
}
```

- Tempos em ms relativos à `fonte`. No caminho `editar`, `fonte` é `audio/voz_editada.wav` (áudio da composição de corte, renderizado), cada fala tem o id do trecho do EDL (`t01`…) e as legendas saem daqui.
- `audio/pronuncias.json`: `{ "Marca X": "márca xis" }`, aplicado sempre antes do TTS. Números e siglas por extenso no roteiro.
- `audio/batidas.json`: `{ "bpm": 120, "batidas_ms": [..], "fortes_ms": [..] }`.

## audio/visemas.json

```json
{ "fps": 30, "conjunto": "oculus15",
  "falas": [ { "id": "f01", "personagem": "ana", "quadros": [ { "frame": 4, "visema": "aa", "peso": 1.0 } ] } ] }
```

Oculus 15: `sil PP FF TH DD kk CH SS nn RR aa E I O U`. Só grava mudança; `frame` absoluto. Quem renderiza converte para o que o modelo tem.

## elenco/elenco.json

```json
{ "personagens": [ {
  "id": "ana", "formato": "glb | vrm",
  "modelo": "elenco/modelos/ana.glb", "referencia": "elenco/referencias/ana.png",
  "animacoes": { "parado": "Idle", "falar": "Talk", "acenar": "Wave" },
  "boca": "morph | mandibula | nenhuma", "boca_alvo": "opcional: nome do morph/osso"
} ] }
```

A rota é do plano, não do personagem. Personagem que só aparece em planos `ia` pode ter só `id` e `referencia`. Licença de cada arquivo vai em `licencas.md`.

## gerado/vfx/manifesto.json

`{ "<plano>": { "<tipo>": { "arquivo": "gerado/vfx/<plano>_<tipo>_vNN.<ext>", … } } }` — versão mais nova de cada tipo, sem simulados. Tipos: `recorte`, `profundidade`, `camera`, `reenquadro`, `track-<alvo>`, `objeto`. Gravado pelos scripts da video-vfx, lido pelos componentes de `src/vfx/`.

## licencas.md

Uma linha por arquivo externo, gravada por quem o trouxe: `- <caminho>: <licença> — <url ou "gerado por <serviço>"> (<autor>)`, com `[atribuição obrigatória]` quando a licença exigir crédito. A entrega copia para o `entrega.md`.

## plano/edl.json

Timeline de corte do material gravado (`trechos[]` com `focos` opcional para reenquadrar). Formato e regras de corte: `<skills>/video-editar/references/corte-transcricao.md`. Plano com `midia: "plano/edl.json"` usa a timeline inteira.

## plano/custo.json

```json
{ "moeda": "USD", "conferido_em": "AAAA-MM-DD",
  "itens": [ { "etapa": "video-ia", "servico": "<modelo>", "quantidade": 24, "unidade": "s",
               "preco_unit": 0.07, "total": 1.68, "real": false } ],
  "total_estimado": 1.68, "total_real": 0 }
```

Estimativa (`real: false`) é mostrada com o roteiro e aprovada junto. Cada gasto efetivo entra como item `real: true` e soma em `total_real`. `total_real` > 1,5× `total_estimado`: pare e pergunte.

## saidas/

- `revisao/relatorio.md`: cabeçalho `Correções usadas: N de 3` e uma seção `## Passe N — Veredito: aprovado | corrigir` por passe (a mais nova primeiro), com o tipo (1º passe, correção, render final), problemas por frame, medidas e correções. Arquivos do passe: `pNN_folha.jpg`, `pNN_still_*.jpg`, `pNN_tira_*.jpg`, `pNN_dados.json`, `pNN_critico_prompt.md`, `critico_pNN.md`; recorte da capa: `capa_vNN_recorte.png`.
- `entrega.md`: uma seção `## vNN` por versão.
