---
name: design
description: 'Cria ou reaproveita o design system de um projeto a partir da marca: tokens, componentes, estilo visual, DESIGN.md, CSS/Tailwind e o tema.ts dos vídeos, aprovado antes de produzir. Use em "design system", "tokens", "tema do site/vídeo", "tema de campanha" (Black Friday, Natal), "estilo visual", "glassmorphism", "bento grid", "brutalismo", "Claude Design", "style guide", "design tokens", "UI style". Logo, paleta e fontes da marca são da skill identidade.'
---

# Design system

Base comum do pacote (sites, apps, vídeo e conteúdo).

`<skills>` = pasta-mãe da pasta desta skill (onde ficam as irmãs `estudio`, `identidade`, `video*`); `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Como perguntar e provar: `<skills>/estudio/references/metodo.md` (§Perguntar, §Verificar). Precisa de Python 3.9+ (Windows: `python` ou `py` no lugar de `python3`).

## Regras de ouro (nenhuma preferência desliga)

1. **Nada de código de tela, CSS de produto ou vídeo antes do design system aprovado pelo usuário** (ou reaproveitado do cliente no estúdio, com confirmação). Repositório, banco, projeto Remotion e roteiro podem adiantar.
2. **Fonte única: `design/tokens.json`** (W3C DTCG). `tokens.css`, `tailwind.css` e `tema.ts` saem dele por `scripts/tokens.py`; nunca edite os gerados. Cor, fonte ou raio fora dos tokens é erro.
3. **Contraste reprovado não vai para aprovação:** `tokens.py` com 0 falhas (texto ≥ 4,5:1; foco e gráfico ≥ 3:1). Cada falha traz a cor da mesma matiz que passa; foco e gráfico que herdam a marca o script ajusta sozinho e avisa.
4. **Aprovar olhando:** o usuário vê a amostra renderizada (ou o canvas do Claude Design) antes do OK. Nunca aprove só por descrição.
5. **Temporada é camada removível** por cima do tema-base; nunca altera o `tokens.json` base.
6. Nunca edite pasta de skill. O design system do cliente fica no estúdio (`cliente marca` e `cliente anexar`).

## 0. Contexto e reaproveitamento

```bash
estudio.py mostrar          # se ainda não rodou nesta conversa
```

- Marca com campo `design_system` (aprovado antes): gere a amostra a partir do `tokens.json` do cliente, em `~/.config/estudio/clientes/<slug>/marca/` (Windows: `%USERPROFILE%\.config\estudio\...`) (passo 3), mostre e pergunte: **usar como está (recomendada)** / ajustar algo / criar outro. Usar = copie o `tokens.json` e o `DESIGN.md` do cliente para o projeto (`design/tokens.json`, `DESIGN.md`) e vá ao passo 6.
- Projeto já tem `DESIGN.md` e `design/tokens.json`: leia, confira (passo 3) e siga do passo que faltar.
- Código existente com visual próprio (site antigo): extraia cores e fontes dele como material da entrevista; no Claude Code, `/design` cria o design system como artifact (estado do produto: `references/prompt-claude-design.md`).
- Marca vazia e o pedido cita outro cliente: troque ou crie o cliente pela skill `estudio` antes.
- Sem identidade (nem logo nem cores) e a marca vai durar, ou o pedido é logo/paleta de marca: skill `identidade` antes. Ela grava cores, fontes, logo e tom no estúdio e deixa o rascunho `design/tokens.json`; aqui, da entrevista só falta o estilo (passo 1, fim).

## 1. Entrevista

Leia `references/entrevista.md`. Rodadas curtas, perguntas fixas, pulando o que o estúdio e o pedido já respondem. **Marca sem logo:** pergunte já na primeira rodada "criar identidade com a skill `identidade` (recomendada se a marca vai durar) ou nome em texto?"; nome em texto vai para o campo `logo` do estúdio (a cartela do vídeo mostra o `marca.nome` do `tokens.json`).

**Fontes:** as da marca (estúdio ou skill `identidade`); marca sem fontes e sem `identidade`: escolha pela personalidade em `<skills>/identidade/references/cor-tipo.md` §Tipografia de marca. **Estilo visual:** a entrevista termina recomendando-o pelo catálogo `references/estilos.md` (tabela por público, setor e objetivo; regra de 1 base + no máximo 1 acento). Ofereça 2–3 opções com a recomendada marcada e o porquê em 1 frase. Depois, o **resumo da direção** (com a linha Estilo) e espere o OK.

## 2. Criar: caminho A ou B

| situação | caminho |
|---|---|
| agente é Claude e o ambiente cria Artifact/Design System (ou `/design` no Claude Code) | **A**, usando a ferramenta você mesmo |
| agente é Claude, usuário tem conta Claude | **A**: prompt para ele criar no Claude Design |
| Codex, sem conta Claude, ou o usuário prefere aqui | **B**: feito pelo agente |

Os dois caminhos aplicam o efeito do estilo nos tokens (raio, sombra, borda, desfoque, movimento) como diz o catálogo, com as fontes da marca, e gravam `"estilo": {"base": "<chave>", "acento": "<chave>"}` em `$extensions.estudio.design` (o `tokens.py` recusa chave fora do catálogo ou mais de um acento). Não sabe se o usuário tem Claude Design: pergunte uma vez. Caminho A: `references/prompt-claude-design.md` (estado atual do produto, prompt, passos, hand off). Caminho B: `references/sistema-proprio.md` (cor em escala, tipo, espaço, movimento, estados). Os dois terminam no mesmo `design/tokens.json`, feito a partir de `assets/tokens.modelo.json`.

## 3. Gerar e conferir

```bash
python3 <skills>/design/scripts/tokens.py design/tokens.json --saida design/gerado
python3 <skills>/design/scripts/tokens.py --par "#767676" "#ffffff"    # testar um par solto
```

Gera `tokens.css` (`:root` claro, `.dark` escuro, tipo, raio, espaço, sombra, movimento), `fontes.css`, `tailwind.css` (`@theme inline`), `tema.ts`, `contraste.md` e `amostra.html`. Sai com 1 se algum par reprovar: ajuste o `tokens.json` e rode de novo. Leia os avisos.

Screenshot da amostra (claro e escuro lado a lado):

```bash
# mac; Windows: "C:\Program Files\Google\Chrome\Application\chrome.exe"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
  --virtual-time-budget=4000 --window-size=1440,3400 --screenshot="$PWD/design/amostra.png" \
  "file://$PWD/design/gerado/amostra.html?lado=1"
```

Sem Chrome: abra `amostra.html` no navegador (`?modo=escuro`, `?lado=1`, `?temporada=<nome>`). Celular: modo responsivo do navegador em 390 px (o headless não desce de ~500 px). **Olhe a imagem você mesmo** antes de mostrar.

## 4. Aprovação (portão)

Leia `references/qualidade.md` e passe o checklist. Mostre numa mensagem: amostra (ou canvas), resumo (estilo, paleta em hex, fontes, raio, tom, logo), contraste e o que decidiu sozinho. Opções: aprovar / ajustar / outra direção. Sem OK, nada de passo 5. Vídeo: ver "Só vídeo".

## 5. Gravar

No projeto:
```
DESIGN.md                         identidade, estilo, uso dos tokens, componentes, faça/não faça (assets/DESIGN.modelo.md)
design/tokens.json                valores (único arquivo editado à mão)
design/temporada-<nome>.tokens.json   só o que muda na campanha
design/gerado/                    saída do tokens.py (não editar)
design/README.md                  origem (Claude Design | agente), link, data, versão, aprovação, pendências
design/claude-design/             exportação recebida, sem editar (caminho A)
```

No estúdio (o que vale para os próximos trabalhos do cliente):
```bash
estudio.py cliente anexar <slug> design/tokens.json
estudio.py cliente anexar <slug> DESIGN.md
estudio.py cliente marca <slug> raio "<px>"
estudio.py cliente marca <slug> estilo "<base> + <acento>"
estudio.py cliente marca <slug> design_system "marca/tokens.json + marca/DESIGN.md (v1, aprovado AAAA-MM-DD, origem Claude Design|agente)"
```
Marca que não passou pela `identidade` (cores, fontes ou tom escolhidos aqui): grave também `cores` ("primária <hex>, destaque <hex>, fundo <hex>, texto <hex>"), `fontes` ("título <fonte>, texto <fonte>") e `tom_de_voz`; logo: `cliente anexar <slug> <logo>` e campo `logo`. Versão nova (v2) substitui os mesmos campos e arquivos.

## 6. Derivar

- **Site (Tailwind v4 + shadcn):** no CSS de entrada, nesta ordem: `@import "tailwindcss";`, `@import "../design/gerado/tokens.css";`, `@import "../design/gerado/tailwind.css";`, `@custom-variant dark (&:is(.dark *));`. Fontes: o `<link>` comentado em `fontes.css` vai no `<head>` (o `@import url()` não funciona depois de outras regras). Modo escuro: classe `dark` no `<html>`. Classes geradas: `bg-primary`, `text-muted-foreground`, `font-titulo`, `text-h1`, `rounded-lg`, `shadow-md`, `ease-saida`.
- **Sem Tailwind:** use só `tokens.css` + `fontes.css` e as variáveis (`var(--primary)`).
- **Vídeo:** um só tema, do mesmo `tokens.json` (o do projeto ou o `marca/tokens.json` do cliente no estúdio):
  `python3 <skills>/design/scripts/tokens.py <tokens.json> --tema-ts <projeto>/remotion/src/tema.ts`
  Troca cores, fontes, perfil, logo e `nome` (de `marca.nome` ou `--nome`; sem nenhum, fica o do `tema.ts`); se o `tema.ts` já existe, mantém o resto dele (tipo, legenda, look). Modo, perfil, destaque e logo do vídeo ficam em `$extensions.estudio.video` do `tokens.json`.

## 7. Temporada

Campanha com data (pela skill `estudio`): crie `design/temporada-<nome>.tokens.json` só com o que muda (ex.: `marca.destaque`, `cor.claro.primary`, `cor.escuro.primary`) e gere com `--temporada`:
- site: `temporada-<nome>.css`, ativado pela classe `temporada-<nome>` no `<html>`; fim da campanha = tirar a classe (o tema-base não foi tocado);
- vídeo: `--tema-ts ... --temporada <arquivo>` gera o tema da campanha; sem `--temporada`, volta ao base.
O contraste da temporada é conferido junto. Elementos extras (flocos, laço) são componentes ligados à mesma classe, não tokens. Anexe o arquivo ao cliente (`cliente anexar`) e anote em `aprender temporada visual.paleta "..."`.

## Só vídeo

Projeto sem site (o pedido diz, ou a skill `video` chamou sem site em vista): caminho enxuto, sem componentes de tela.
- Perguntas: personalidade e "não quer parecer" (rodada 1, itens 3–4), material e logo (rodada 2, itens 1–2). Marca do estúdio com cores e fontes já responde: não entreviste, só confirme.
- `tokens.json` do modelo com `"uso": "video"` em `$extensions.estudio.design`: o `tokens.py` confere só os pares do vídeo, e `cor.<modo>` precisa só de `background`, `foreground`, `primary` e `primary-foreground`. Modo, perfil, destaque e logo em `$extensions.estudio.video`.
- A amostra abre na seção vídeo: paleta do vídeo com contraste, fontes, perfil de movimento e 3 quadros 9:16 aproximados.
- `DESIGN.md`: só Visão geral, Cores, Tipografia, Movimento (perfil e modo), Voz e conteúdo, Faça/Não faça.
- Ordem com a skill `video`: brief → projeto Remotion → esta skill, em paralelo ao roteiro → `tokens.py --tema-ts`. O OK vem no still do `tema.ts` mostrado junto com o roteiro (skill `video`). Chamada direta, sem vídeo em produção: o OK é na amostra.
- Site depois: troque `uso` para `ambos`, complete os tokens de tela e passe de novo pelos passos 3 e 4.

## Armadilhas

- Editar `tokens.css` ou `tema.ts` à mão: a próxima geração apaga. Mude o `tokens.json`.
- Cor do logo usada direto como `primary` sem medir: muitas reprovam com texto branco. Escureça o tom no `primary` e mantenha a original em `marca.primaria`.
- Peso de fonte que não existe: o `tema.ts` quebra no Remotion (`loadFont` recusa). Confira `estudio.pesos` no Google Fonts.
- Fonte fora do Google Fonts: o `tema.ts` mantém o import do modelo; troque por `@remotion/fonts` com o arquivo em `marca/` (video-motion) e use `estudio.google: false`.
- `shadcn init` reescreve as variáveis do CSS: rode antes de importar os tokens, ou apague o bloco que ele criar.
- Handoff do Claude Design colado nas telas: é referência; só os tokens entram no código.
- Aprovar com amostra só no claro quando o projeto tem modo escuro (ou só no desktop quando o público usa celular).
