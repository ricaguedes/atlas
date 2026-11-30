---
name: identidade
description: 'Cria ou reformula a identidade visual de uma marca: logo em SVG com versões e ícones, paleta, fontes de marca e mini manual. Use em "criar logo", "identidade visual", "marca nova", "rebranding", "paleta da marca", "cores e fontes da marca", "combinação de cores", "manual de marca", "brand identity", "logo design", "color palette", "brand guidelines". Vem antes da skill design, que transforma a marca em tokens.'
---

# Identidade visual: marca, logo e paleta

`<skills>` = pasta-mãe da pasta desta skill. Como perguntar e provar: `<skills>/estudio/references/metodo.md` (§Perguntar, §Verificar). Python 3.9+ (Windows: `python` ou `py`); render por `rsvg-convert`, `cairosvg` ou Chrome; texto em curvas pede `pip install fonttools`, vetorizar pede `pip install vtracer` (instalação no `--help` de cada script). `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`; `S` = `<skills>/identidade/scripts`.

## Regras de ouro (nenhuma preferência desliga)

1. **Original.** Nunca copie, redesenhe ou imite de perto logo, símbolo, mascote ou nome existente; referência dá clima, nunca forma. "Igual ao logo X": recuse a cópia e ofereça direção própria.
2. **Funciona em preto e branco:** o símbolo é julgado primeiro no `mono`. Mestre sem degradê, sombra, máscara, filtro ou foto.
3. **Texto em curvas.** O SVG final não tem `<text>`: `logo_export.py --fonte` converte. A IA de imagem nunca desenha letras.
4. **Fonte com licença registrada:** baixe pelo `acervo` (`acervo.py baixar fontes googlefonts:<Família>`, grava em `licencas.md`). Fonte comercial só com a licença de uso (desktop, web, app) que o usuário tem.
5. **Marca registrada é do usuário.** Na entrega, diga: antes de registrar ou usar comercialmente, consulte o INPI (busca de marcas, mesma classe de Nice); a skill não garante que nome ou logo estão livres.
6. **IA paga: custo antes.** `logo_ia.py gerar --simular`, mostre o total, gere só depois do OK (regras da `video-ia`).
7. **Aprovar olhando:** direções, logo e ícones renderizados (PNG), em fundo claro e escuro e a 16 px. Nada vai para o estúdio sem o OK.

## 0. Contexto

`estudio.py mostrar` (se ainda não rodou nesta conversa).

- Cliente já tem logo e cores e o pedido é tela, site ou vídeo: vá à `design`.
- Rebranding: peça o que existe e pergunte o que fica (o que os clientes reconhecem); mude o mínimo que resolve o problema dito (`references/estrategia.md` §Rebranding).
- Pasta: `<projeto>/identidade/` com `brief.md`, `direcoes/`, `logo/mestre/` (SVG à mão), `logo/` (exportação) e `manual/`.

## 1. Estratégia curta (1 rodada)

Leia `references/estrategia.md`. Rodada 1 de `<skills>/design/references/entrevista.md` + **só** as perguntas que a identidade acrescenta (nome, diferença, concorrentes, onde a marca vive). Pule o que o estúdio já responde. Grave o brief em `identidade/brief.md`; a `design` usa as mesmas respostas e não pergunta de novo.

## 2. Direções (2 ou 3, recomendada marcada)

Formato de cada direção: `references/estrategia.md` (estilo provável pelo catálogo `<skills>/design/references/estilos.md`). As direções têm de ser **diferentes entre si** (cor, tipo e forma), não três tons da mesma.

```bash
python3 $S/paleta.py "<cor base>" ["<destaque>"] --nome "A · <nome>" --html identidade/direcoes/A.html --json identidade/direcoes/A.json
```

Sai harmonias, escalas clara e escura, 60-30-10 e contraste (código 1 se um par reprova; cada falha traz o tom da mesma matiz que passa). Harmonia e fontes: `references/cor-tipo.md`. Screenshot de cada `.html` (Chrome headless, skill `design` passo 3), olhe e mostre lado a lado com o texto da direção. Mistura ("tipo da B com cor da A") só se ficar coerente; diga o que muda.

## 3. Logo

Leia `references/logo.md`. Mostre 2–3 esboços de símbolo (só `mono`, lado a lado) antes de refinar um.

- **Código (padrão):** à mão em `identidade/logo/mestre/`: `simbolo.svg` (quadrado), `logo-h.svg`, `logo-v.svg` (regras de construção em `logo.md`).
- **IA (forma orgânica, ilustração, mascote):**
  ```bash
  python3 $S/logo_ia.py gerar "<conceito em inglês>" --variacoes 3 --simular   # custo; após o OK, sem --simular (GEMINI_API_KEY)
  python3 $S/logo_ia.py vetorizar identidade/ia/<escolhido>.png --saida identidade/logo/mestre/simbolo.svg
  ```
  Limpe o SVG vetorizado (`logo.md` §IA de imagem) antes de exportar.
- **Exportar** (um comando por mestre: `simbolo`, `logo-h`, `logo-v`; cores da paleta aprovada; `--fonte` quando o mestre tem `<text>`):
  ```bash
  python3 $S/logo_export.py identidade/logo/mestre/logo-h.svg --saida identidade/logo --nome logo-h \
    --cor "<marca>" --destaque "<destaque>" --fundo "<fundo claro>" --escuro "<fundo escuro>" \
    --fonte "<Família>=acervo/fontes/<Família>/<arquivo>.ttf"
  ```
  Gera `cor`, `mono`, `negativo` (SVG e PNG), favicon, ícones de app e avatar, `head.html` e `previa-<nome>.png`. Leia os avisos (máscara, cor fixa, canal alfa).
- **Olhe as prévias** (checklist em `logo.md`); corrija o mestre e exporte de novo.

## 4. Aprovação (portão)

Mostre numa mensagem: `logo-h` em claro e escuro, símbolo a 16 e 32 px, `app-1024` e `avatar-1024`, a faixa 60-30-10 e as fontes. Diga o que decidiu sozinho. Opções: aprovar (recomendada, se o checklist de `references/logo.md` passou) / ajustar <o quê> / outra direção.

## 5. Mini manual de marca

`references/manual.md`: JSON de apresentação para a `documentos` (`gerar.py`, tipo `apresentacao`). Olhe as páginas do PDF antes de entregar.

## 6. Gravar e entregar à `design`

```bash
estudio.py cliente anexar <slug> identidade/logo/simbolo.svg      # idem logo-h.svg, logo-v.svg, PNG 1024 e o PDF do manual
estudio.py cliente marca <slug> cores "primária <hex>, destaque <hex>, fundo <hex>, texto <hex>"
python3 $S/paleta.py "<marca>" "<destaque>" --tokens design/tokens.json --marca "<Nome>" \
  --fonte-titulo "<Família>:<pesos>[:serif]" --fonte-corpo "<Família>:<pesos>"
```

Demais campos com `cliente marca <slug>`: `logo` ("marca/logo-h.svg (horizontal), marca/simbolo.svg (ícone)"), `fontes` ("título <Família> (<licença>), texto <Família> (<licença>)"), `tom_de_voz`, `identidade` ("marca/<numero>_vNN.pdf (manual v1, aprovada AAAA-MM-DD)"). O `--tokens` escreve o rascunho de `design/tokens.json`. Siga a `design` a partir do passo 2 (sem refazer a entrevista). Registre `estudio.py entregue "identidade <pasta>"` e diga o que falta: consulta ao INPI, impressão (CMYK/Pantone pela gráfica), registro.

## Armadilhas

- Símbolo detalhado vira mancha a 16 px: `simbolo-favicon.svg` só com a forma principal, e exporte os ícones dele.
- Objeto óbvio do setor (xícara no café) sem desvio: igual a cem concorrentes. Gire, recorte, combine com a inicial.
- Fonte geométrica da moda sem ajuste: cara de modelo pronto. Ajuste o espaçamento à mão (o export não aplica kerning) ou desenhe uma letra própria.
- Ícone de app: use os de `icones/` como saem (o script tira o canal alfa do `app-1024`).
