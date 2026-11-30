---
name: fotos-produto
description: 'Foto parada de produto e catálogo: tira o fundo (grátis, local), padroniza enquadramento, margem, sombra e fundo por destino (Mercado Livre, Amazon, Shopee, Instagram Shopping, loja, catálogo PDF), faz cena por IA com o produto fiel e monta o catálogo em PDF. Use para "foto de produto", "tirar o fundo da foto", "fundo branco", "catálogo", "marketplace", "product photo", "remove photo background". Fundo de vídeo é da video-vfx; esta skill não mexe em vídeo.'
---

Negócio — pacote Atlas. Chamada direta: rode `python3 <skills>/estudio/scripts/estudio.py mostrar` antes (se ainda não rodou nesta conversa). `<skills>` = pasta-mãe da pasta desta skill.

`<skills>` = pasta-mãe da pasta desta skill. `S=<skills>/fotos-produto/scripts`; rode de dentro da pasta do projeto (ou `--projeto <pasta>`). Python 3.9+ com Pillow (`pip install pillow`; sem ele os scripts usam o ambiente da `video-vfx`); Windows: `python`. O recorte reusa os motores da `video-vfx` e a IA reusa a `video-ia` (nada é copiado): rode `<skills>/video-vfx/scripts/vfx_doctor.py` se faltar ambiente. Todo script tem `--help`.

## Regras críticas

1. **Original nunca é alterado.** `organizar.py` só copia (e deixa a cópia somente-leitura). Tudo o mais nasce em pastas novas.
2. **Produto real não é "melhorado" de forma enganosa.** Pode mudar: fundo, recorte, enquadramento, sombra, poeira, brilho/contraste geral. Não pode mudar: cor, forma, tamanho aparente, acabamento, estampa, texto impresso, logo, número de peças. Foto que engana o cliente é infração do Código de Defesa do Consumidor e motivo de devolução e de anúncio derrubado.
3. **IA: custo estimado antes** (`--simular` grava a estimativa em `plano/custo.json`, o usuário aprova, só então gera). Prefira `ia.py cena` (IA faz só o fundo; o produto continua sendo os pixels reais). `ia.py produto` redesenha o produto: avise o usuário **o que a IA mudou** (compare lado a lado) e nunca use em foto principal de marketplace.
4. **Licença comercial primeiro.** Recorte só com BiRefNet (MIT) ou Apple Vision; RMBG-2.0, IC-Light v2 e afins são bloqueados. Fundo ou textura de banco vem da skill `acervo`; imagem gerada por IA também. Tudo vai em `<projeto>/licencas.md` (os scripts escrevem a linha).
5. **Foto principal de marketplace: fundo branco puro (255), produto inteiro, sem texto, logo, selo, borda ou marca d'água.** `padronizar.py` trava o fundo desses destinos e confere a borda.
6. **Revisar olhando** (`contato.py`) antes de entregar. O relatório de números não enxerga halo, buraco preso na alça nem cor trocada.

## Fluxo

1. **Contexto.** `estudio.py mostrar`: cores e tom da marca (fundo da marca, estilo de cena), preferências de foto (`fotos.*`) e temporada. Pergunte só o que falta: destinos (padrão: o que o usuário vende hoje) e se quer fundo branco, da marca ou cena.
2. **Organizar:** `python3 $S/organizar.py <pasta ou fotos> --projeto .` → `fotos/originais/`. O nome do arquivo é o código do produto; segunda foto do mesmo produto: `codigo-2`. Avisa foto pequena, HEIC e duplicata.
3. **Recortar (grátis, local):** `python3 $S/recortar.py --projeto .` → `fotos/recortes/<codigo>.png` (RGBA). Padrão `birefnet`; no mac, `--motor apple` (sem instalar nada, ~1 s) só para produto maciço: preenche o vazio de objeto vazado (alça, grade). Fundo escuro ou colorido deixa halo: `--erodir 1`. Detalhes e problemas: `references/recorte-e-licencas.md`.
4. **Olhar os recortes:** `python3 $S/contato.py fotos/originais fotos/recortes --fundo "#ff00ff" --saida fotos/contato_recortes.jpg` e abra a imagem. Reprovado (pedaço faltando, furo preenchido, halo) → outro motor, `--erodir`, ou recorte manual pelo usuário; não siga com recorte ruim.
5. **Padronizar:** `python3 $S/padronizar.py --destino mercado-livre,instagram-feed --projeto .` (`--listar` mostra o mapa em `assets/destinos.json`). Enquadra pela caixa do produto, aplica margem %, sombra (`suave`, `contato`, `nenhuma`), fundo e exporta no tamanho, formato e peso do destino. Rede e loja: `--fundo "#hex da marca"` (ou imagem de cena) e `--sombra`. Marketplace ignora `--fundo`. Regras por destino: `references/marketplaces.md`.
6. **IA opcional** (cena, mockup, lifestyle): `references/ia-fidelidade.md`. Resumo: `ia.py cena "<superfície e luz>" --simular` → mostrar custo → aprovar → sem `--simular` → `padronizar.py --fundo fotos/ia/cena_*.png`.
7. **Revisão:** `contato.py fotos/originais fotos/recortes fotos/final/<destino> --saida fotos/contato.jpg` e olhe cada linha: produto igual ao original (cor, forma, estampa), centralizado, mesma escala entre produtos, sombra discreta, sem halo, borda branca nos marketplaces. Leia os `avisos` de `fotos/final/relatorio.json` (ampliação acima de 1,5x, ocupação, peso).
8. **Catálogo em PDF (se pedido; esta skill é a dona dele):** `padronizar.py --destino catalogo`, depois `python3 $S/catalogo.py --titulo "…" --dados produtos.csv --cor-destaque "#hex" --projeto .` (CSV `codigo,nome,preco,descricao`; HTML + Chrome headless → `fotos/final/catalogo.pdf`; `--help` lista colunas, logo e cores). Preço e texto saem como estão no CSV: confira o PDF página a página. Boas práticas: `references/marketplaces.md`.
9. **Entregar e aprender.** Liste: pastas geradas, destinos, avisos, custo real da IA (`total_real`), o que ficou pendente (preço do CSV conferido? foto principal validada na plataforma?). Preferência que o usuário disse ou corrigiu (`fotos.fundo`, `fotos.margem`, `fotos.sombra`, `fotos.destinos`) vai por `estudio.py aprender`.

## Saída

```
<projeto>/fotos/originais/            cópias somente-leitura
<projeto>/fotos/recortes/             PNG RGBA (+ .json: motor, hash, % de produto)
<projeto>/fotos/final/<destino>/      imagens prontas; final/relatorio.json (medidas e avisos); final/catalogo.pdf
<projeto>/fotos/ia/                   cenas e imagens geradas (+ .json com prompt, custo, simulado)
<projeto>/licencas.md                 recortes, fundos do acervo e imagens de IA
<projeto>/plano/custo.json            formato do contrato do pacote (etapa fotos-produto)
```

Arquivo `simulado: true` nunca entra na entrega; `padronizar.py` recusa placeholder.

## Destinos (resumo; fonte única `assets/destinos.json`)

| destino | tamanho | fundo | observação |
|---|---|---|---|
| `mercado-livre` | 1200² jpg | branco fixo | produto ≈ 84%; mín. 500, máx. 10 MB; valide na API de diagnóstico |
| `amazon` | 2000² jpg | branco fixo | produto ≥ 85%; ≥ 1000 px no maior lado |
| `shopee` | 1024² jpg | branco fixo | até 2 MB |
| `meta-catalogo` | 1080² jpg | livre | mín. 500²; < 8 MB; sem texto promocional |
| `instagram-feed` / `-story` | 1080×1350 / 1080×1920 | livre | story: margem alta (zona segura) |
| `loja-site` | 1600² webp | livre | ≤ 400 KB |
| `catalogo` | 1200² jpg | livre | miolo do PDF |

Destino novo ou regra que mudou: edite `assets/destinos.json` (ou `--destinos-arquivo`), com a fonte e a data. Regra de plataforma muda: reconfira antes de publicar em lote.

## Armadilhas

- Produto branco ou transparente (vidro, porcelana) em fundo claro: o modelo come o produto. Refaça a foto em fundo contrastante (cartolina cinza) ou recorte à mão.
- Foto pequena ampliada: `padronizar.py` avisa acima de 1,5x. Peça foto maior; só então `upscale.py` da `video-vfx` (inventa textura: confira).
- Sombra nas fotos de marketplace derruba a checagem de borda branca: use `nenhuma`; sombra fica para rede, loja e catálogo.
- `--fundo` colorido em destino de marketplace é ignorado de propósito; a foto principal sempre sai branca.
- IA que "arruma" o produto (logo, texto do rótulo, estampa, quantidade de peças) é o erro mais comum: por isso `cena` primeiro e conferência lado a lado.
- Texto, preço, selo ou moldura dentro da imagem de marketplace/catálogo Meta é rejeitado; vai na legenda ou no PDF, nunca na foto.
- Mesmo produto, vários destinos: gere todos do mesmo recorte; não recorte de novo por destino.
- HEIC do celular: converta antes (o `organizar.py` diz como).
- Cena de IA é imagem pronta: `padronizar.py` só corta para o quadro e não a manda a destino de fundo branco.
- Todo produto com o mesmo enquadramento, margem e luz dentro de uma coleção; mudar entre produtos parece amador.
