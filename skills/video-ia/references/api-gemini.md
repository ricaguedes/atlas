# API Gemini (Google AI Studio): vídeo e imagem

Conferido na documentação oficial em **2026-11-30** (`ai.google.dev/gemini-api/docs`: omni, image-generation, pricing, rate-limits, deprecations). Preços em `assets/precos.json`. Releia a página oficial antes de gastar muito: modelos e preços mudam a cada poucas semanas.

## O que mudou (por isso a skill não usa Veo)

- **Veo 3.1 (`veo-3.1-generate-preview`, `-fast-`, `-lite-`) foi desligado em 22/10/2026**; Veo 2 e 3.0 em 30/06/2026. Substituto oficial: **Gemini Omni Flash**. Sora 2 também está morto.
- Imagem: **Imagen 4 desligado em 17/08/2026**; `gemini-2.5-flash-image` (Nano Banana original) sai em 15/03/2027.
- Tudo (vídeo e imagem) passa pela **Interactions API**: `POST /v1beta/interactions`. Não existe mais `predictLongRunning` nem `generateContent` para esses modelos.

## Modelos

| uso | id | observação |
|---|---|---|
| vídeo | `gemini-omni-1.2-flash` | 3 a 15 s, áudio nativo, 9:16 e 16:9, 360p a 4k. Só plano pago (sem camada grátis). `gemini-omni-1.1-flash` roteia para o 1.2 a partir de 03/12/2026 |
| imagem (padrão) | `gemini-nano-banana-2.1` | 1K/2K/4K, até 14 imagens de referência (10 objetos + 4 personagens) |
| imagem premium | `gemini-3-pro-image` | "Nano Banana Pro"; raciocínio, texto na imagem; até 14 referências (5 personagens + 3 de estilo) |
| imagem barata | `gemini-3.1-flash-lite-image` | pouco fiel com várias referências; não use para folha de personagem |

## Requisição

```
POST https://generativelanguage.googleapis.com/v1beta/interactions
x-goog-api-key: $GEMINI_API_KEY      (a chave só em variável de ambiente)
Content-Type: application/json
Api-Revision: 2026-05-20             (os exemplos de imagem e background da doc enviam; sobrescreva com GEMINI_API_REVISION)
```

Vídeo (imagens de referência vêm **antes** do texto; no máximo 6 no total, 3 por personagem, 2 personagens):

```json
{ "model": "gemini-omni-1.2-flash",
  "input": [ {"type":"image","data":"<base64>","mime_type":"image/png"}, {"type":"text","text":"..."} ],
  "response_format": {"type":"video","aspect_ratio":"9:16","resolution":"720p","duration":"5s","delivery":"uri"},
  "store": true, "background": true, "stream": false }
```

Imagem: `"response_format": {"type":"image","aspect_ratio":"16:9","image_size":"2K"}` e as referências no `input`.

- **Primeiro/último frame**: duas imagens + texto descrevendo a transição (3 a 10 s; acima de 10 s dá erro). Uma imagem só = imagem para vídeo. Não use as tags antigas (`<FIRST_FRAME>`, `<IMAGE_REF_0>`): descontinuadas; descreva o papel de cada imagem em linguagem natural. `generation_config.video_config.task` (`text_to_video`, `image_to_video`, `reference_to_video`, `edit`, `extend`) só como último recurso.
- **Áudio**: sempre gerado e **não dá para desligar por parâmetro**. Peça "No dialogue. No music. No extra sound effects." no prompt e silencie na montagem (`muted` no Remotion). Não aceita áudio de entrada.
- **Sem controle**: não há `seed`, `negative_prompt`, temperatura nem instruções de sistema. Negativas vão no texto ("No ...").
- **Idioma**: inglês é o plenamente suportado; os outros "não avaliados". Escreva o prompt em inglês.
- **Vários planos em um clipe**: por padrão o modelo faz vários cortes; peça "single continuous shot, no scene cuts".

## Assíncrono e download

- `background:true` + `store:true` (padrão da skill): a resposta traz `id` e `status:"in_progress"`; o script grava o id em `gerado/ia/<plano>_vNN.pendente.json` e faz `GET /v1beta/interactions/<id>` até `completed`/`failed`/`cancelled`. Queda ou timeout depois do POST: só o GET se repete, nunca outro POST (o POST é o que cobra). `POST /interactions/<id>/cancel` cancela. O Google guarda a interação 55 dias.
- `background:false` (`--sincrono`, só para depurar): a chamada fica aberta até 900 s e um timeout perde o vídeo já cobrado.
- Com `delivery:"uri"` a resposta traz `steps[].content[]` com `{"type":"video","uri":".../files/<id>:download?alt=media"}`; consulte `GET /v1beta/files/<id>` até `state:"ACTIVE"` (`FAILED` = erro) e baixe a `uri` com o cabeçalho da chave. O GET da interação pode devolver o vídeo em base64 inline.

## Limites e preço

- Clipe de 3 a 15 s (extensão: +3 a 10 s por vez, até 30 s). Referência em vídeo (até 3 s, áudio ignorado) existe, mas a skill não usa.
- Taxa, Tier 1: **8 pedidos/min e 40/dia** (Tier 2: 16 e 200; Tier 3: 40 e 2.000). Limite de gasto por 10 min: US$ 10 no Tier 1.
- Preço do vídeo = tokens de saída × US$ 12 por milhão: **5.792 tokens/s em 720p ≈ US$ 0,07/s**; 360p US$ 0,023/s; 1080p US$ 0,104/s; 4k US$ 0,209/s. Entrada: US$ 1,50 por milhão (uma imagem custa centésimos de centavo).
- Imagem: Nano Banana 2.1 US$ 0,034 (1K), 0,050 (2K), 0,113 (4K), metade no Batch. Nano Banana Pro US$ 0,134 (1K/2K), 0,24 (4K).
- Marca d'água invisível SynthID em todo vídeo e imagem. Pessoas reconhecíveis e menores em upload têm restrições (mais severas em UE/UK/Suíça).

## Instalar / chave

Sem dependências (Python 3.9+, stdlib). `ffmpeg` só para a folha de contato e para converter JPEG em PNG.
Chave: AI Studio > Get API key, projeto com faturamento. Mac/Linux: `export GEMINI_API_KEY=...`. Windows (PowerShell): `$env:GEMINI_API_KEY="..."`. Nunca em arquivo do projeto.
