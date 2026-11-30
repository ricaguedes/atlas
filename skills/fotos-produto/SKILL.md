---
name: fotos-produto
description: 'Foto parada de produto e catálogo: tira o fundo (grátis, local), padroniza enquadramento, margem, sombra e fundo por destino (Mercado Livre, Amazon, Shopee, Instagram Shopping, loja, catálogo PDF), faz cena por IA com o produto fiel e monta o catálogo em PDF. Use para "foto de produto", "tirar o fundo da foto", "fundo branco", "catálogo", "marketplace", "product photo", "remove photo background". Fundo de vídeo é da video-vfx; esta skill não mexe em vídeo.'
---

Negócio — pacote Atlas. Chamada direta: rode `python3 <skills>/estudio/scripts/estudio.py mostrar` antes (se ainda não rodou nesta conversa). `<skills>` = pasta-mãe da pasta desta skill.

`S=<skills>/fotos-produto/scripts`; rode de dentro da pasta do projeto (ou `--projeto <pasta>`). Python 3.9+ com Pillow (`pip install pillow`; sem ele usa-se o ambiente da `video-vfx`); Windows: `python`. O recorte reusa os motores da `video-vfx` e a IA a `video-ia`: `<skills>/video-vfx/scripts/vfx_doctor.py` se faltar ambiente. Todo script tem `--help`.

## Regras críticas

1. **Original nunca é alterado.** `organizar.py` só copia (cópia somente-leitura); tudo o mais nasce em pastas novas.
2. **Produto real não é "melhorado" de forma enganosa.** Pode mudar: fundo, recorte, enquadramento, sombra, poeira, brilho/contraste geral. Não pode: cor, forma, tamanho aparente, acabamento, estampa, texto, logo, número de peças (infração do Código de Defesa do Consumidor).
3. **IA: custo estimado antes** (`--simular` grava em `plano/custo.json`, o usuário aprova, só então gera). Prefira `ia.py cena` (IA só no fundo; produto = pixels reais). `ia.py produto` redesenha o produto: avise **o que a IA mudou** e nunca use em foto principal de marketplace.
4. **Licença comercial primeiro.** Recorte só com BiRefNet (MIT) ou Apple Vision; RMBG-2.0, IC-Light v2 e afins são bloqueados. Fundo de banco e imagem de IA: skill `acervo`. Tudo em `<projeto>/licencas.md` (os scripts escrevem a linha).
5. **Foto principal de marketplace: fundo branco puro (255), produto inteiro, sem texto, logo, selo, borda ou marca d'água.** `padronizar.py` trava o fundo e confere a borda.
6. **Revisar olhando** (`contato.py`): o relatório não enxerga halo, buraco preso nem cor trocada.

## Fluxo

1. **Contexto.** `estudio.py mostrar` (marca, `fotos.*`, temporada). Pergunte só o que falta: destinos (padrão: o que o usuário vende hoje) e fundo branco, da marca ou cena.
2. **Organizar:** `python3 $S/organizar.py <pasta ou fotos> --projeto .` → `fotos/originais/`. Nome do arquivo = código do produto; segunda foto: `codigo-2`.
3. **Recortar (grátis, local):** `python3 $S/recortar.py --projeto .` → `fotos/recortes/<codigo>.png` (RGBA). Padrão `birefnet`; no mac, `--motor apple` (~1 s) só para produto maciço. Halo em fundo escuro ou colorido: `--erodir 1`. Problemas: `references/recorte-e-licencas.md`.
4. **Olhar os recortes:** `python3 $S/contato.py fotos/originais fotos/recortes --fundo "#ff00ff" --saida fotos/contato_recortes.jpg` e abra. Reprovado (pedaço faltando, furo preenchido, halo) → outro motor, `--erodir` ou recorte manual; não siga com recorte ruim.
5. **Padronizar:** `python3 $S/padronizar.py --destino mercado-livre,instagram-feed --projeto .` (`--listar` mostra os destinos). Enquadra pela caixa do produto, aplica margem %, sombra (`suave`, `contato`, `nenhuma`) e fundo, e exporta no tamanho, formato e peso do destino. Rede e loja: `--fundo "#hex da marca"` (ou imagem de cena) e `--sombra`; marketplace ignora `--fundo`.
6. **IA opcional:** `references/ia-fidelidade.md`. Resumo: `ia.py cena "<superfície e luz>" --simular` → custo → aprovar → sem `--simular` → `padronizar.py --fundo fotos/ia/cena_*.png`.
7. **Revisão:** `contato.py fotos/originais fotos/recortes fotos/final/<destino> --saida fotos/contato.jpg`: produto igual ao original, centralizado, mesma escala, sem halo, borda branca nos marketplaces. Leia os `avisos` de `fotos/final/relatorio.json`.
8. **Catálogo em PDF (se pedido; esta skill é a dona):** `padronizar.py --destino catalogo`, depois `python3 $S/catalogo.py --titulo "…" --dados produtos.csv --cor-destaque "#hex" --projeto .` (CSV `codigo,nome,preco,descricao`; HTML + Chrome headless → `fotos/final/catalogo.pdf`; `--help` lista colunas, logo e cores). Preço e texto saem como no CSV: confira o PDF página a página. Boas práticas: `references/marketplaces.md`.
9. **Entregar e aprender.** Liste pastas, destinos, avisos, custo real da IA (`total_real`) e pendências (preço do CSV conferido? foto principal validada na plataforma?). Preferência dita ou corrigida (`fotos.fundo`, `fotos.margem`, `fotos.sombra`, `fotos.destinos`): `estudio.py aprender`.

## Saída

Em `<projeto>/`: `fotos/originais/` (cópias somente-leitura), `fotos/recortes/` (PNG RGBA + .json com motor, hash, % de produto), `fotos/final/<destino>/` (imagens prontas), `fotos/final/relatorio.json` (medidas e avisos), `fotos/final/catalogo.pdf`, `fotos/ia/` (+ .json com prompt, custo, simulado), `licencas.md`, `plano/custo.json` (contrato do pacote, etapa fotos-produto).

Arquivo `simulado: true` nunca entra na entrega; `padronizar.py` recusa placeholder.

## Destinos (resumo; fonte única `assets/destinos.json`)

Fundo branco fixo: `mercado-livre` 1200² jpg, `amazon` 2000² jpg, `shopee` 1024² jpg. Fundo livre: `meta-catalogo` 1080² jpg, `instagram-feed` 1080×1350, `instagram-story` 1080×1920 (zona segura), `loja-site` 1600² webp, `catalogo` 1200² jpg. Regras por plataforma: `references/marketplaces.md`. Destino novo ou regra mudada: edite o JSON (ou `--destinos-arquivo`), com fonte e data.

## Armadilhas

- Produto branco ou transparente em fundo claro: o modelo come o produto; refaça a foto contrastando o fundo (`references/recorte-e-licencas.md`).
- Foto ampliada acima de 1,5x: peça foto maior antes de `upscale.py` (inventa textura).
- Sombra em marketplace derruba a checagem de borda branca: `nenhuma`. Texto, preço, selo ou moldura dentro da imagem é rejeitado: vai na legenda ou no PDF.
- Mesmo produto, vários destinos: todos do mesmo recorte. Cena de IA é imagem pronta: `padronizar.py` só corta para o quadro e não a manda a destino de fundo branco.
