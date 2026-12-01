# API Gemini (Google AI Studio): vídeo e imagem

Música (Lyria) usa a mesma chave, o mesmo endpoint `/interactions` e esta base (`_api.py`): script na `video-audio` (`musica.py`), preço em `assets/precos.json` (`musica`).

Conferido na documentação oficial (`ai.google.dev/gemini-api/docs`) em **2026-11-30**. Preços em `assets/precos.json`. Releia a página oficial antes de gastar muito: modelos e preços mudam a cada poucas semanas.

## O que mudou (por isso a skill não usa Veo)

- **Veo 3.1 foi desligado em 22/10/2026**; Veo 2 e 3.0 em 30/06/2026. Substituto oficial: **Gemini Omni Flash**.
- Imagem: **Imagen 4 desligado em 17/08/2026**; `gemini-2.5-flash-image` sai em 15/03/2027.
- Vídeo e imagem passam pela **Interactions API** (`POST /v1beta/interactions`); `predictLongRunning` e `generateContent` não existem para esses modelos.

## Modelos

| uso | id | observação |
|---|---|---|
| vídeo | `gemini-omni-1.2-flash` | 3 a 15 s, áudio nativo, 9:16 e 16:9, 360p a 4k. Só plano pago. `gemini-omni-1.1-flash` roteia para o 1.2 a partir de 03/12/2026 |
| imagem (padrão) | `gemini-nano-banana-2.1` | 1K/2K/4K, até 14 referências (10 objetos + 4 personagens) |
| imagem premium | `gemini-3-pro-image` | "Nano Banana Pro"; texto na imagem; até 14 referências (5 personagens + 3 de estilo) |
| imagem barata | `gemini-3.1-flash-lite-image` | pouco fiel com várias referências; não use para folha de personagem |

## Requisição

```
POST https://generativelanguage.googleapis.com/v1beta/interactions
x-goog-api-key: $GEMINI_API_KEY      (a chave só em variável de ambiente)
Content-Type: application/json
Api-Revision: 2026-05-20             (sobrescreva com GEMINI_API_REVISION)
```

Vídeo (imagens de referência vêm **antes** do texto; no máximo 6 no total, 3 por personagem, 2 personagens):

```json
{ "model": "gemini-omni-1.2-flash",
  "input": [ {"type":"image","data":"<base64>","mime_type":"image/png"}, {"type":"text","text":"..."} ],
  "response_format": {"type":"video","aspect_ratio":"9:16","resolution":"720p","duration":"5s","delivery":"uri"},
  "store": true, "background": true, "stream": false }
```

Imagem: `"response_format": {"type":"image","aspect_ratio":"16:9","image_size":"2K"}` e as referências no `input`.

- **Primeiro/último frame**: duas imagens + texto descrevendo a transição (3 a 10 s; acima de 10 s dá erro). Uma imagem = imagem para vídeo. Tags antigas (`<FIRST_FRAME>`, `<IMAGE_REF_0>`) descontinuadas: descreva o papel de cada imagem em linguagem natural. `generation_config.video_config.task` (`text_to_video`, `image_to_video`, `reference_to_video`, `edit`, `extend`) só como último recurso.
- **Áudio**: sempre gerado, **não desliga por parâmetro**. Peça "No dialogue. No music. No extra sound effects." e silencie na montagem (`muted`). Não aceita áudio de entrada.
- **Sem controle**: não há `seed`, `negative_prompt`, temperatura nem instruções de sistema. Só o inglês é plenamente suportado.

## Assíncrono e download

- `background:true` + `store:true` (padrão da skill): a resposta traz `id` e `status:"in_progress"`; o script grava o id em `gerado/ia/<plano>_vNN.pendente.json` e faz `GET /v1beta/interactions/<id>` até `completed`/`failed`/`cancelled`. Queda ou timeout depois do POST: só o GET se repete, nunca outro POST (o POST cobra). `POST /interactions/<id>/cancel` cancela. O Google guarda a interação 55 dias.
- `background:false` (`--sincrono`, só para depurar): aberta até 900 s; um timeout perde o vídeo já cobrado.
- Com `delivery:"uri"`: `steps[].content[]` traz `{"type":"video","uri":".../files/<id>:download?alt=media"}`; consulte `GET /v1beta/files/<id>` até `state:"ACTIVE"` (`FAILED` = erro) e baixe a `uri` com o cabeçalho da chave. O GET da interação pode devolver o vídeo em base64 inline.

## Limites e preço

- Clipe de 3 a 15 s (extensão: +3 a 10 s por vez, até 30 s). Referência em vídeo (até 3 s) existe, a skill não usa.
- Taxa, Tier 1: **8 pedidos/min e 40/dia** (Tier 2: 16 e 200; Tier 3: 40 e 2.000). Limite de gasto por 10 min: US$ 10 no Tier 1.
- Vídeo = tokens de saída × US$ 12/milhão: **5.792 tokens/s em 720p ≈ US$ 0,07/s**; 360p US$ 0,023/s; 1080p US$ 0,104/s; 4k US$ 0,209/s. Entrada: US$ 1,50/milhão.
- Imagem: Nano Banana 2.1 US$ 0,034 (1K), 0,050 (2K), 0,113 (4K), metade no Batch. Nano Banana Pro US$ 0,134 (1K/2K), 0,24 (4K).
- SynthID em todo vídeo e imagem. Pessoas reconhecíveis e menores em upload têm restrições (mais severas em UE/UK/Suíça).

## Instalar / chave

Python 3.9+ stdlib; `ffmpeg` só para folha de contato e JPEG → PNG. Chave: AI Studio > Get API key, projeto com faturamento. Mac/Linux: `export GEMINI_API_KEY=...`; Windows: `$env:GEMINI_API_KEY="..."`. Nunca em arquivo do projeto.
