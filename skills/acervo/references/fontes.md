# Fontes: tipo, licença, chave, limite

Conferido em 2026-11-30 (docs oficiais lidas e chamadas reais nas fontes abertas). Fontes com chave: documentação lida e requisição montada em `--simular`; a chamada real com chave não foi executada. Quando um termo mudar, atualize a linha e a data (rode `acervo.py fontes` para ver quais chaves existem).

## Com chave grátis (variável de ambiente)

| fonte | tipos | licença | chave | limites e regras de uso |
|---|---|---|---|---|
| pexels | foto, vídeo | Pexels License: comercial, sem crédito, pode editar | `PEXELS_API_KEY` ([pexels.com/api](https://www.pexels.com/api/)) | 200 req/h, 20 000/mês; pede crédito "quando possível" e link; proibido contornar limite |
| pixabay | foto, vídeo | Pixabay Content License: comercial, sem crédito, pode editar | `PIXABAY_API_KEY` ([pixabay.com/api/docs](https://pixabay.com/api/docs/)) | 100 req/60 s; **cache de 24 h obrigatório**; sem download em massa; foto: baixar, não hotlink permanente |
| unsplash | foto | Unsplash License: comercial; a API exige crédito ao fotógrafo e à Unsplash | `UNSPLASH_ACCESS_KEY` ([unsplash.com/oauth/applications](https://unsplash.com/oauth/applications)) | 50 req/h (demo), 1000/h (produção); GET em `download_location` a cada download (o script faz); URL de imagem da API |
| freesound | sfx, música | por arquivo: CC0, CC BY (usa), CC BY-NC e Sampling+ (bloqueados) | `FREESOUND_API_KEY` ([freesound.org/apiv2/apply](https://freesound.org/apiv2/apply)) | 60 req/min, 2000/dia; baixar 30/min e 500/dia; token = prévia mp3 128 kbps, original só com OAuth2 |
| sketchfab (baixar) | 3D | por modelo: CC0 e CC BY (usa) | `SKETCHFAB_API_TOKEN` ([sketchfab.com/settings](https://sketchfab.com/settings#password)) | busca sem chave; download exige token; modelo precisa ter download liberado |

## Sem chave (funcionam sozinhas)

| fonte | tipos | licença | limites e regras de uso |
|---|---|---|---|
| openverse | foto, música, sfx | agregador CC; o script pede só `commercial,modification` e normaliza de novo | anônimo 100 req/min e 1000/dia, `page_size` ≤ 20; áudio vem de Freesound, Jamendo e Wikimedia (prévia mp3) |
| wikimedia | foto, vídeo, música, sfx | por arquivo (extmetadata): CC0, CC BY, CC BY-SA, domínio público | UA identificado; campo `Restrictions` (marca, direito de personalidade) e `NonFree` viram bloqueio; vídeo é webm/ogv, convertido para mp4 |
| ccmixter | música | CC BY e CC0 por faixa (NC e Sampling+ filtrados) | API de consulta pública; o servidor do mp3 exige `Referer` do próprio site (o script envia) |
| incompetech | música | CC BY 4.0, crédito obrigatório | catálogo `pieces.json` público; ~1400 faixas instrumentais; busca local por título, clima, instrumento, gênero; **sem prévia de áudio** |
| polyhaven | HDRI, textura, 3D | CC0 | API pública com UA; "Powered by Poly Haven" só é exigido de app que usa a API ao vivo; resolução 1k a 24k; 3D em glTF + bin + texturas |
| ambientcg | textura, HDRI | CC0 | API v2 `full_json`; baixa o zip da resolução pedida e extrai |
| iconify | ícones | por conjunto (MIT, ISC, Apache, CC BY, CC0, OFL; GPL é bloqueado) | API pública (uso razoável); conjuntos de logotipos de marca saem com aviso |
| googlefonts | fontes | OFL, Apache 2.0 ou UFL (todas livres para uso comercial) | metadados e CSS públicos; o script baixa ttf, `fonte.css` e o texto da licença do repositório oficial |
| lottiefiles | Lottie | Lottie Simple License: comercial, sem crédito, pode editar | endpoint GraphQL público **sem documentação nem SLA**: pode mudar; trate como experimental |

## Não servem (e por quê)

| fonte | motivo |
|---|---|
| Pixabay música e efeitos sonoros | o site tem; a API pública só tem foto e vídeo |
| Free Music Archive | API encerrada |
| YouTube Audio Library, Mixkit, Freepik, Envato, Epidemic | sem API aberta; termos por conta/assinatura |
| Jamendo direto | licença comercial exige acordo à parte (maioria é CC NC); o que vier pelo Openverse é filtrado |
| Kenney, Quaternius, OpenGameArt | CC0 de boa qualidade, mas só zip manual (sem API estável): baixe e use `registrar` |
| Mixamo | sem API pública; personagem e animação só à mão, pela conta |
| Unsplash+, Shutterstock, Adobe Stock, Getty | pagos |
| Wallpaper e "free PNG" de sites sem licença clara | licença confusa, origem desconhecida |

## LUTs (sem API)

Pacotes gratuitos conhecidos: Q-DDL 800+ LUTs (CC BY 4.0) e conjuntos de "free cinematic LUTs" de sites que declaram uso comercial sem crédito. Confira a licença na página no dia, baixe o `.cube` e rode `acervo.py registrar arquivo.cube --projeto <pasta> --tipo luts --licenca "<licença>" --url <página> --autor "<autor>"`. O arquivo vai para `acervo/luts/`.

## Se a fonte mudar

Resposta fora do esperado vira `aviso: erro <fonte>: ...` e a busca segue com as outras. Se uma fonte quebrar de vez, corrija o parser no módulo da fonte (pasta `scripts/`, arquivos que começam com `_fontes`) e rode `python3 scripts/test_acervo.py`.
