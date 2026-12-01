---
name: design
description: 'Cria ou reaproveita o design system de um projeto a partir da marca: tokens, componentes, estilo visual, DESIGN.md, CSS/Tailwind e o tema.ts dos vídeos, aprovado antes de produzir. Use em "design system", "tokens", "tema do site/vídeo", "tema de campanha" (Black Friday, Natal), "estilo visual", "glassmorphism", "bento grid", "brutalismo", "Claude Design", "style guide", "design tokens", "UI style". Logo, paleta e fontes da marca são da skill identidade.'
---

# Design system

`<skills>` = pasta-mãe da pasta desta skill (irmãs `estudio`, `identidade`, `video*`); `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Como perguntar e provar: `<skills>/estudio/references/metodo.md` (§Perguntar, §Verificar). Python 3.9+ (Windows: `python` ou `py`).

## Regras de ouro (nenhuma preferência desliga)

1. **Nada de código de tela, CSS de produto ou vídeo antes do design system aprovado** (ou reaproveitado do cliente, com confirmação). Repositório, banco, projeto de vídeo e roteiro podem adiantar.
2. **Fonte única: `design/tokens.json`** (W3C DTCG). `tokens.css`, `tailwind.css` e `tema.ts` saem dele por `scripts/tokens.py`; nunca edite os gerados. Cor, fonte ou raio fora dos tokens é erro.
3. **Contraste reprovado não vai para aprovação:** `tokens.py` com 0 falhas (texto ≥ 4,5:1; foco e gráfico ≥ 3:1). Cada falha traz o tom da mesma matiz que passa; foco e gráfico herdados da marca o script ajusta e avisa.
4. **Aprovar olhando:** amostra renderizada (ou canvas do Claude Design), em claro e escuro se o projeto tem os dois, e no celular se o público usa; nunca só por descrição.
5. **Temporada é camada removível** por cima do tema-base; nunca altera o `tokens.json` base.
6. Nunca edite pasta de skill. O design system do cliente fica no estúdio (`cliente marca` e `cliente anexar`).

## 0. Contexto e reaproveitamento

`estudio.py mostrar` (se ainda não rodou nesta conversa).

- Marca com `design_system` aprovado: gere a amostra (passo 3) do `tokens.json` do cliente (`~/.config/estudio/clientes/<slug>/marca/`) e pergunte: **usar como está (recomendada)** / ajustar / criar outro. Usar = copie `tokens.json` e `DESIGN.md` do cliente para `design/tokens.json` e `DESIGN.md` do projeto e vá ao passo 6.
- Projeto já tem `DESIGN.md` e `design/tokens.json`: confira (passo 3) e siga do passo que faltar.
- Site antigo com visual próprio: extraia cores e fontes como material da entrevista; no Claude Code, `/design` cria o design system como artifact (`references/prompt-claude-design.md`).
- Pedido cita outro cliente: troque ou crie pela `estudio` antes.
- Sem identidade e a marca vai durar, ou pedido de logo/paleta: skill `identidade` antes (grava cores, fontes, logo e tom e deixa o rascunho `design/tokens.json`); aqui só falta o estilo (fim do passo 1).

## 1. Entrevista

Leia `references/entrevista.md` (pule o que o estúdio e o pedido respondem). **Marca sem logo:** já na 1ª rodada, "criar identidade com a skill `identidade` (recomendada se a marca vai durar) ou nome em texto?"; nome em texto vai para o campo `logo` do estúdio (a cartela do vídeo mostra o `marca.nome` do `tokens.json`).

**Fontes:** as da marca; sem fontes e sem `identidade`: pela personalidade em `<skills>/identidade/references/cor-tipo.md` §Tipografia de marca. **Estilo:** 2–3 opções do catálogo `references/estilos.md` (1 base + no máximo 1 acento), recomendada marcada com o porquê em 1 frase. Depois, o **resumo da direção** (com a linha Estilo) e espere o OK.

## 2. Criar: caminho A ou B

- **A (Claude Design):** agente Claude com Artifact/Design System ou `/design` no ambiente (use você mesmo), ou usuário com conta Claude (prompt para ele). `references/prompt-claude-design.md`.
- **B (feito pelo agente):** Codex, sem conta Claude, ou o usuário prefere. `references/sistema-proprio.md`.

Os dois aplicam o estilo nos tokens (raio, sombra, borda, desfoque, movimento) com as fontes da marca e gravam `"estilo": {"base": "<chave>", "acento": "<chave>"}` em `$extensions.estudio.design` (o `tokens.py` recusa chave fora do catálogo ou mais de um acento). Não sabe se o usuário tem Claude Design: pergunte uma vez. Ambos terminam em `design/tokens.json`, a partir de `assets/tokens.modelo.json`.

## 3. Gerar e conferir

```bash
python3 <skills>/design/scripts/tokens.py design/tokens.json --saida design/gerado
python3 <skills>/design/scripts/tokens.py --par "#767676" "#ffffff"    # testar um par solto
```

Gera `tokens.css` (`:root` claro, `.dark` escuro), `fontes.css`, `tailwind.css` (`@theme inline`), `tema.ts`, `contraste.md` e `amostra.html`. Sai com 1 se algum par reprovar: ajuste o `tokens.json` e rode de novo. Leia os avisos.

`scripts/render.py` é o motor comum de HTML → PNG/PDF (Chrome headless) e da medição no navegador (estouro, menor fonte, área segura, contraste, texto sobre foto); `conteudo`, `documentos` e `artes` importam dele. Mudou a regra de medir: mude só ali (`render.py --help`, testes em `test_render.py`).

Screenshot (claro e escuro lado a lado):

```bash
# mac; Windows: "C:\Program Files\Google\Chrome\Application\chrome.exe"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
  --virtual-time-budget=4000 --window-size=1440,3400 --screenshot="$PWD/design/amostra.png" \
  "file://$PWD/design/gerado/amostra.html?lado=1"
```

Sem Chrome: abra `amostra.html` (`?modo=escuro`, `?lado=1`, `?temporada=<nome>`). Celular: modo responsivo em 390 px (o headless não desce de ~500 px). **Olhe a imagem você mesmo** antes de mostrar.

## 4. Aprovação (portão)

Passe o checklist de `references/qualidade.md`. Mostre numa mensagem: amostra (ou canvas), resumo (estilo, paleta em hex, fontes, raio, tom, logo), contraste e o que decidiu sozinho. Opções: aprovar / ajustar / outra direção. Sem OK, nada de passo 5. Vídeo: "Só vídeo".

## 5. Gravar

No projeto: `DESIGN.md` (de `assets/DESIGN.modelo.md`), `design/tokens.json` (único editado à mão), `design/temporada-<nome>.tokens.json`, `design/gerado/` (não editar), `design/README.md` (origem, link, data, versão, aprovação, pendências), `design/claude-design/` (exportação do caminho A, sem editar).

No estúdio:
```bash
estudio.py cliente anexar <slug> design/tokens.json    # idem DESIGN.md
estudio.py cliente marca <slug> raio "<px>"
estudio.py cliente marca <slug> estilo "<base> + <acento>"
estudio.py cliente marca <slug> design_system "marca/tokens.json + marca/DESIGN.md (v1, aprovado AAAA-MM-DD, origem Claude Design|agente)"
```
Marca sem `identidade` (cores, fontes ou tom escolhidos aqui): grave também `cores` ("primária <hex>, destaque <hex>, fundo <hex>, texto <hex>"), `fontes` ("título <fonte>, texto <fonte>"), `tom_de_voz` e o logo (`cliente anexar` + campo `logo`). v2 substitui os mesmos campos e arquivos.

## 6. Derivar

- **Site (Tailwind v4 + shadcn):** no CSS de entrada, nesta ordem: `@import "tailwindcss";`, `@import "../design/gerado/tokens.css";`, `@import "../design/gerado/tailwind.css";`, `@custom-variant dark (&:is(.dark *));`. Fontes: o `<link>` comentado em `fontes.css` vai no `<head>` (`@import url()` não funciona depois de outras regras). Escuro: classe `dark` no `<html>`. Classes: `bg-primary`, `font-titulo`, `text-h1`, `ease-saida` etc.
- **Sem Tailwind:** use só `tokens.css` + `fontes.css` e as variáveis (`var(--primary)`).
- **Vídeo** (do mesmo `tokens.json`, do projeto ou `marca/tokens.json` do cliente): no HyperFrames (motor principal) o `montar_hf.py` da video-motion lê os tokens sozinho (gera o `video.css` com estas cores); no Remotion (secundário):
  `python3 <skills>/design/scripts/tokens.py <tokens.json> --tema-ts <projeto>/remotion/src/tema.ts`
  Troca cores, fontes, perfil, logo e `nome` (`marca.nome` ou `--nome`); de um `tema.ts` existente mantém o resto (tipo, legenda, look). Modo, perfil, destaque e logo do vídeo: `$extensions.estudio.video`.

## 7. Temporada

Campanha com data (skill `estudio`): `design/temporada-<nome>.tokens.json` só com o que muda (ex.: `marca.destaque`, `cor.claro.primary`), gerado com `--temporada` (contraste conferido junto):
- site: `temporada-<nome>.css`, ativado pela classe `temporada-<nome>` no `<html>`; fim = tirar a classe;
- vídeo: `--tema-ts ... --temporada <arquivo>`; sem `--temporada`, volta ao base.
Elementos extras (flocos, laço) são componentes ligados à classe, não tokens. `cliente anexar` o arquivo e `aprender temporada visual.paleta "..."`.

## Só vídeo

Projeto sem site: caminho enxuto, sem componentes de tela.
- Perguntas: personalidade e "não quer parecer" (rodada 1, itens 3–4), material e logo (rodada 2, itens 1–2). Marca do estúdio com cores e fontes: só confirme.
- `"uso": "video"` em `$extensions.estudio.design`: o `tokens.py` confere só os pares do vídeo; `cor.<modo>` precisa só de `background`, `foreground`, `primary` e `primary-foreground`. A amostra abre na seção vídeo (paleta com contraste, fontes, perfil, 3 quadros 9:16).
- `DESIGN.md`: só Visão geral, Cores, Tipografia, Movimento (perfil e modo), Voz e conteúdo, Faça/Não faça.
- Ordem com a `video`: brief → projeto de vídeo → esta skill, em paralelo ao roteiro → `tokens.py --tema-ts`. O OK vem no still do `tema.ts` junto com o roteiro; chamada direta, sem vídeo em produção: na amostra.
- Site depois: troque `uso` para `ambos`, complete os tokens de tela e passe de novo pelos passos 3 e 4.

## Armadilhas

- Peso de fonte que não existe: o `tema.ts` quebra no Remotion (`loadFont` recusa) e o HyperFrames cai na fonte padrão. Confira `estudio.pesos` no Google Fonts.
- Fonte fora do Google Fonts: o `tema.ts` mantém o import do modelo; troque por `@remotion/fonts` com o arquivo em `marca/` (video-motion) e use `estudio.google: false`.
- `shadcn init` reescreve as variáveis do CSS: rode antes de importar os tokens, ou apague o bloco que ele criar.
