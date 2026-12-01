# Plataformas: medidas e regras da capa

Leia ao escolher formato, tamanho e onde a capa aparece. Conferido em 01/12/2026. Marcas: **[OF]** documentação oficial · **[DM]** dado medido · **[CR]** relato de criador/imprensa. Política muda: na dúvida, confira o link na data.

## Tabela

| rede | capa | limites | onde aparece | fonte |
|---|---|---|---|---|
| YouTube vídeo longo | 16:9; recomendado **3840×2160**, largura mínima 640 px; 1280×720 segue aceito | JPG ou PNG, até **50 MB**; capa personalizada exige **conta verificada** | home, busca, sugeridos (~168×94), TV, celular; **duração no canto inferior direito**; barra vermelha embaixo em vídeo já visto | [OF] support.google.com/youtube/answer/72431 |
| YouTube Shorts | 9:16, **2160×3840**, altura mínima 640 px | JPG/PNG, 50 MB; no app: escolher um frame; upload de imagem no Studio onde liberado | aba Shorts do canal (grade 9:16), busca, home | [OF] answer/72431 · [CR] liberação gradual 2025–2026 |
| YouTube podcast | 1:1 | 10 MB no celular | lista do podcast | [OF] answer/72431 |
| Instagram Reels | 9:16, 1080×1920 | frame do vídeo ou imagem do rolo da câmera, na tela de compartilhar; a central de ajuda diz que a capa **não se edita depois de publicar** (alguns perfis já veem "Editar > Capa"); recorte da prévia na grade ajustável | grade do perfil **retangular desde 2025**: foto 4:5 (1080×1350), Reels **3:4 (1080×1440)** | [OF] help.instagram.com · [CR] buffer.com/resources/instagram-grid |
| TikTok | 9:16, 1080×1920 | "Selecionar capa" antes de publicar: arrastar até o frame, texto e estilos do app; **upload de imagem** pelo TikTok Studio e, no app, em "Editar capa > Enviar"; trocar depois de publicar: relatos de janela curta, não conte com isso | perfil em grade (~3:4), busca, "Para você" em grade | [OF] support.tiktok.com (Making a post) · [CR] upload no app e edição posterior |

## Tamanhos da miniatura (para checar)

- API do YouTube [OF]: 120×90, **320×180**, 480×360, 1280×720. Sugeridos no computador ≈ **168×94**. A checagem usa 168×94 e 320×180.
- Fundo do YouTube [OF]: claro `#FFFFFF`, escuro `#0F0F0F`. A folha mostra os dois.

## Zonas

- **16:9**: canto inferior direito (~18% da largura × 15% da altura) é coberto pela duração; a faixa de baixo ganha a barra de progresso em vídeo já visto. Nada essencial ali.
- **9:16**: o essencial no centro **1080×1350** (y 285–1635). É mais baixo que o 3:4 da grade do Reels, então cobre os dois; é o mesmo contrato do vídeo (`<skills>/video/references/contratos.md`, zona segura).
- No feed vertical o vídeo abre direto: lá quem faz parar é o 1º segundo (gancho, skill `roteiro-viral`). A capa vertical trabalha na grade do perfil, na busca e na aba Shorts.

## Política de conteúdo da capa (YouTube)

- Proibido na capa: nudez ou pose sexualmente provocante, discurso de ódio, violência, conteúdo perigoso. Violação = aviso (strike) e pode tirar o direito à capa personalizada. [OF] answer/72431
- "Clickbait malicioso": título, capa ou descrição que levam a clicar num vídeo que não entrega o prometido (ex. oficial: promete a partida inteira e mostra só um trecho). [OF] support.google.com/youtube/answer/2801973
- Por isso o `pacote.md` sempre registra o segundo do momento-prova.

## Formato do arquivo

- JPG qualidade 85–92 ou PNG, sRGB, sem transparência. Alvo interno ≤ 2 MB (sobe rápido, serve em qualquer rede); o `checar_thumb.py` avisa acima disso e reprova acima do limite oficial.
- Os modelos saem em 1920×1080 e 1080×1920: atendem ao mínimo prático que o `checar_thumb.py` exige sem aviso (1280 de largura no 16:9, 1920 de altura no 9:16). 3840×2160 é o recomendado oficial; o ganho aparece em TV grande. Foto de origem pequena: ampliar não cria detalhe.
