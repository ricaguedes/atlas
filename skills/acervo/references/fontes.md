# Fontes: tipo, licença, chave, limite

Conferido em 2026-11-30: fontes abertas com chamada real; fontes com chave só pela documentação e `--simular` (chamada real com chave não executada). Termo mudou: atualize a linha e a data.

## Com chave grátis (variável de ambiente)

| fonte | tipos | licença | chave | limites e regras de uso |
|---|---|---|---|---|
| pexels | foto, vídeo | Pexels License (comercial, sem crédito) | `PEXELS_API_KEY` (pexels.com/api/) | 200 req/h, 20 000/mês; crédito "quando possível"; proibido contornar limite |
| pixabay | foto, vídeo | Pixabay Content License (comercial, sem crédito) | `PIXABAY_API_KEY` (pixabay.com/api/docs/) | 100 req/60 s; **cache de 24 h obrigatório**; sem download em massa; sem hotlink permanente |
| unsplash | foto | Unsplash License; a API exige crédito ao fotógrafo e à Unsplash | `UNSPLASH_ACCESS_KEY` (unsplash.com/oauth/applications) | 50 req/h (demo), 1000/h (produção); GET em `download_location` a cada download (o script faz) |
| freesound | sfx, música | por arquivo; NC e Sampling+ bloqueados | `FREESOUND_API_KEY` (freesound.org/apiv2/apply) | 60 req/min, 2000/dia; baixar 30/min e 500/dia; token = prévia mp3 128 kbps, original só com OAuth2 |
| sketchfab (baixar) | 3D | por modelo (CC0, CC BY) | `SKETCHFAB_API_TOKEN` (sketchfab.com/settings#password) | busca sem chave; download exige token; modelo precisa ter download liberado |

## Sem chave (funcionam sozinhas)

| fonte | tipos | licença | limites e regras de uso |
|---|---|---|---|
| openverse | foto, música, sfx | agregador CC; o script pede `commercial,modification` e renormaliza | anônimo 100 req/min e 1000/dia, `page_size` ≤ 20; áudio = prévia mp3 |
| wikimedia | foto, vídeo, música, sfx | por arquivo (extmetadata) | UA identificado; `Restrictions` e `NonFree` viram bloqueio; webm/ogv vira mp4 |
| ccmixter | música | CC BY e CC0 por faixa (NC e Sampling+ filtrados) | API pública; o mp3 exige `Referer` do site (o script envia) |
| incompetech | música | CC BY 4.0, crédito obrigatório | `pieces.json` público, ~1400 faixas instrumentais, busca local; **sem prévia de áudio** |
| polyhaven | HDRI, textura, 3D | CC0 | API pública com UA; "Powered by Poly Haven" só para app que usa a API ao vivo; 1k a 24k; 3D em glTF |
| ambientcg | textura, HDRI | CC0 | API v2; baixa e extrai o zip da resolução pedida |
| iconify | ícones | por conjunto (GPL bloqueado) | uso razoável; logotipos de marca saem com aviso |
| googlefonts | fontes | OFL, Apache 2.0 ou UFL (comerciais) | baixa ttf, `fonte.css` e o texto da licença |
| lottiefiles | Lottie | Lottie Simple License (comercial, sem crédito) | GraphQL público **sem documentação nem SLA**: experimental |

## Não servem

- Pixabay música/sfx: a API pública só tem foto e vídeo. Free Music Archive: API encerrada. Mixamo: sem API (só à mão, pela conta).
- YouTube Audio Library, Mixkit, Freepik, Envato, Epidemic: sem API aberta, termos por conta. Unsplash+, Shutterstock, Adobe Stock, Getty: pagos.
- Jamendo direto: comercial exige acordo à parte (maioria CC NC); pelo Openverse vem filtrado.
- Kenney, Quaternius, OpenGameArt: CC0 bom, mas só zip manual: baixe e use `registrar`.
- Wallpaper e "free PNG" sem licença clara.

## LUTs (sem API)

Ex.: Q-DDL 800+ LUTs (CC BY 4.0). Confira a licença na página no dia, baixe o `.cube` e `acervo.py registrar arquivo.cube --projeto <pasta> --tipo luts --licenca "<licença>" --url <página> --autor "<autor>"` (vai para `acervo/luts/`).

## Se a fonte mudar

Resposta inesperada vira `aviso: erro <fonte>: ...` e a busca segue com as outras. Fonte quebrada de vez: corrija o parser no módulo `_fontes*.py` da pasta `scripts/` e rode `python3 scripts/test_acervo.py`.
