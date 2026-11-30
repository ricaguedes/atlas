# Alternativas ao Gemini: fal.ai e Replicate

Conferido em **2026-11-30** nas páginas dos modelos da fal (`fal.ai/models/<id>/llms.txt`). Use quando o Gemini estiver sem cota, bloqueando o prompt ou quando o plano precisar de clipes mais longos/baratos. Os scripts da skill só falam com o Gemini: para estas rotas, chame a API direto (curl ou Python `urllib`) e grave o resultado em `gerado/ia/<plano>_vNN.mp4`, registre o gasto em `plano/custo.json` (item `etapa: "video-ia"`, `real: true`) e uma linha em `licencas.md` (`gerado por <serviço>, termos <url>`); depois `clipe.py --escolher` define a `midia`.

| modelo (fal) | id do endpoint | preço | duração | referências / frames | áudio |
|---|---|---|---|---|---|
| Kling 3.0 Pro | `fal-ai/kling-video/v3/pro/image-to-video` | US$ 0,112/s sem áudio, 0,168/s com | 3 a 15 s | `start_image_url`, `end_image_url`, elementos (imagem frontal + extras) | `generate_audio` liga/desliga |
| Seedance 2.0 | `bytedance/seedance-2.0/image-to-video` | US$ 0,30/s em 720p; 0,68/s em 1080p | 4 a 15 s ou `auto` | `image_url`, `end_image_url` | `generate_audio` liga/desliga |
| Wan 2.2 A14B | `fal-ai/wan/v2.2-a14b/image-to-video` | US$ 0,08/s em 720p (0,04 em 480p) | ~5 s | `image_url`, `end_image_url`, `seed` | sem áudio |

- Kling e Seedance aceitam desligar o áudio por parâmetro (vantagem sobre o Gemini quando a trilha vai ser mixada depois).
- Wan 2.2 também roda local (pesos Apache-2.0), mas o modelo de 14 B não cabe em um Mac de 16 GB; o de 5 B pede 24 GB ou mais. Considere só a API.
- Todos são **imagem para vídeo**: gere antes o keyframe com `scripts/keyframe.py` (consistência vem da folha do personagem) e use-o como `image_url`/`start_image_url`.
- Preços de terceiros mudam: releia `llms.txt` do modelo antes de gastar.

## fal.ai (chave `FAL_KEY`)

```bash
curl -X POST "https://queue.fal.run/<id do endpoint>" \
  -H "Authorization: Key $FAL_KEY" -H "Content-Type: application/json" \
  -d '{"image_url":"<url pública ou data URI>","prompt":"...","duration":"5","aspect_ratio":"9:16","generate_audio":false}'
# resposta: request_id, status_url, response_url
curl -H "Authorization: Key $FAL_KEY" "<status_url>"      # IN_QUEUE | IN_PROGRESS | COMPLETED
curl -H "Authorization: Key $FAL_KEY" "<response_url>"    # JSON com video.url (baixe o mp4)
```

Os campos variam por modelo (ex.: Kling usa `start_image_url`); confira a página do modelo.

## Replicate (chave `REPLICATE_API_TOKEN`)

```bash
curl -X POST "https://api.replicate.com/v1/models/<dono>/<modelo>/predictions" \
  -H "Authorization: Bearer $REPLICATE_API_TOKEN" -H "Content-Type: application/json" \
  -H "Prefer: wait" -d '{"input":{"prompt":"...","image":"<url ou data URI>"}}'
# sem "Prefer: wait": faça GET na URL urls.get até status "succeeded"; a saída vem em "output"
```

Há Seedance 1, Kling 1.6 a 2.1 e Wan 2.2 no Replicate. Os slugs de Seedance 2.0 e Kling 3.0 lá **não foram confirmados**: procure na busca do site antes de usar.
