---
name: identidade
description: 'Cria ou reformula a identidade visual de uma marca: logo em SVG com versões e ícones, paleta, fontes de marca e mini manual. Use em "criar logo", "identidade visual", "marca nova", "rebranding", "paleta da marca", "cores e fontes da marca", "combinação de cores", "manual de marca", "brand identity", "logo design", "color palette", "brand guidelines". Vem antes da skill design, que transforma a marca em tokens.'
---

# Identidade visual: marca, logo e paleta

Base do pacote Atlas.

`<skills>` = pasta-mãe da pasta desta skill (irmãs `estudio`, `design`, `acervo`, `video-ia`, `documentos`). Como perguntar e provar: `<skills>/estudio/references/metodo.md` (§Perguntar, §Verificar). Python 3.9+ (Windows: `python` ou `py`); render por `rsvg-convert`, `cairosvg` ou Chrome; texto em curvas pede `pip install fonttools`, vetorizar pede `pip install vtracer` (instalação no `--help` de cada script). `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`; `S` = `<skills>/identidade/scripts`.

## Regras de ouro (nenhuma preferência desliga)

1. **Original.** Nunca copie, redesenhe ou imite de perto logo, símbolo, mascote ou nome existente. Referência dá clima (material, luz, ritmo), nunca forma. Pedido de "igual ao logo X": recuse a cópia e ofereça direção própria.
2. **Funciona em preto e branco.** O símbolo é julgado primeiro na versão `mono`; a cor vem depois. Mestre sem degradê, sombra, máscara, filtro ou foto.
3. **Texto em curvas.** O SVG final não tem `<text>`: `logo_export.py --fonte` converte. A IA de imagem nunca desenha letras.
4. **Fonte com licença registrada.** Baixe pelo `acervo` (`acervo.py baixar fontes googlefonts:<Família>`), que grava a licença em `licencas.md`. Fonte comercial só com a licença de uso (desktop, web, app) que o usuário tem.
5. **Marca registrada é do usuário.** Na entrega, diga: antes de registrar ou usar comercialmente, consulte o INPI (busca de marcas, mesma classe de Nice). A skill não garante que nome ou logo estão livres.
6. **IA paga: custo antes.** `logo_ia.py gerar --simular`, mostre o total, gere só depois do OK (regras da `video-ia`).
7. **Aprovar olhando.** Direções, logo e ícones são mostrados renderizados (PNG da prévia), em fundo claro e escuro e a 16 px. Nada vai para o estúdio sem o OK.

## 0. Contexto

```bash
estudio.py mostrar          # se ainda não rodou nesta conversa
```

- Cliente já tem logo e cores e o pedido é tela, site ou vídeo: não é esta skill; vá à `design`.
- Rebranding: peça o que existe (logo, cores, fontes) e pergunte o que fica (nome, cor, símbolo reconhecidos pelos clientes). Mude o mínimo que resolve o problema dito.
- Pasta do trabalho: `<projeto>/identidade/` com `brief.md`, `direcoes/`, `logo/mestre/` (SVG à mão), `logo/` (exportação) e `manual/`.

## 1. Estratégia curta (1 rodada)

Leia `references/estrategia.md`. Use a rodada 1 de `<skills>/design/references/entrevista.md` (objetivo, público, 3 adjetivos, o que não quer parecer) e acrescente **só** o que a identidade precisa: nome e o que significa, a diferença em 1 frase, 2 a 3 concorrentes para não parecer, onde a marca aparece (fachada, embalagem, Instagram, app, uniforme, bordado). Pule o que o estúdio já responde. Grave o brief (6 linhas) em `identidade/brief.md`; a skill `design` usa as mesmas respostas e não pergunta de novo.

## 2. Direções (2 ou 3, recomendada marcada)

Cada direção leva: nome de 2–3 palavras, conceito em 1 frase, moodboard em texto (5 itens do mundo do negócio: material, objeto, luz, textura, gesto; nunca marcas), personalidade (arquétipo), paleta, fontes (título e texto, com licença), ideia de logo (tipo + forma) e estilo visual provável (catálogo em `<skills>/design/references/estilos.md`). As direções têm de ser **diferentes entre si** (cor, tipo e forma), não três tons da mesma.

```bash
python3 $S/paleta.py "<cor base>" ["<destaque>"] --nome "A · <nome>" --html identidade/direcoes/A.html --json identidade/direcoes/A.json
```

Harmonias, escalas clara e escura, proposta 60-30-10 e contraste (sai com 1 se um par reprova; cada falha traz a cor da mesma matiz que passa). Como escolher a harmonia e as fontes: `references/cor-tipo.md`. Tire screenshot de cada `.html` (comando do Chrome headless da skill `design`, passo 3), olhe e mostre lado a lado com o texto da direção. Mistura ("tipo da B com cor da A") só se ficar coerente; diga o que muda.

## 3. Logo

Leia `references/logo.md` (tipos, construção, versões, respiro, tamanho mínimo, ícones). Dentro da direção escolhida, mostre 2–3 esboços de símbolo (só `mono`, lado a lado) antes de refinar um.

- **Código (padrão):** escreva à mão em `identidade/logo/mestre/` o `simbolo.svg` (quadrado), `logo-h.svg` e `logo-v.svg`: formas geométricas e tipográficas, `fill="currentColor"`, partes de destaque com `class="destaque"`, furos com `fill-rule="evenodd"`, `viewBox` justo.
- **IA (forma orgânica, ilustração, mascote):**
  ```bash
  python3 $S/logo_ia.py gerar "<conceito em inglês>" --variacoes 3 --simular   # custo; mostre e espere o OK
  python3 $S/logo_ia.py gerar "<conceito em inglês>" --variacoes 3             # GEMINI_API_KEY no ambiente
  python3 $S/logo_ia.py vetorizar identidade/ia/<escolhido>.png --saida identidade/logo/mestre/simbolo.svg
  ```
  Limpe o SVG vetorizado (nós a mais, simetria, curvas tortas, `viewBox`) antes de exportar.
- **Exportar** (um comando por mestre; a cor sai da paleta aprovada):
  ```bash
  python3 $S/logo_export.py identidade/logo/mestre/simbolo.svg --saida identidade/logo --nome simbolo \
    --cor "<marca>" --destaque "<destaque>" --fundo "<fundo claro>" --escuro "<fundo escuro>"
  python3 $S/logo_export.py identidade/logo/mestre/logo-h.svg --saida identidade/logo --nome logo-h \
    --cor "<marca>" --destaque "<destaque>" --escuro "<fundo escuro>" --fonte "<Família>=acervo/fontes/<Família>/<arquivo>.ttf"
  ```
  Gera versões `cor`, `mono`, `negativo` (SVG e PNG), favicon, ícones de app e avatar, `head.html` e `previa-<nome>.png`. Leia os avisos (máscara, cor fixa, canal alfa).
- **Olhe as prévias você mesmo:** o símbolo se reconhece a 16 px? O `mono` funciona sozinho? O `negativo` aguenta o fundo escuro? Sobrou detalhe que some pequeno? Corrija o mestre e exporte de novo.

## 4. Aprovação (portão)

Mostre numa mensagem: `logo-h` em claro e escuro, símbolo a 16 e 32 px, `app-1024` e `avatar-1024`, a faixa 60-30-10 e as fontes. Diga o que decidiu sozinho. Opções: aprovar (recomendada, se o checklist de `references/logo.md` passou) / ajustar <o quê> / outra direção.

## 5. Mini manual de marca

Leia `references/manual.md`: monta o JSON de apresentação para a skill `documentos` (`gerar.py`, tipo `apresentacao`) com conceito, logo e versões, área de respiro, tamanho mínimo, cores com hex, fontes com licença, usos proibidos e tom de voz. Olhe as páginas do PDF antes de entregar.

## 6. Gravar e entregar à `design`

```bash
estudio.py cliente anexar <slug> identidade/logo/simbolo.svg      # idem logo-h.svg, logo-v.svg, PNG 1024 e o PDF do manual
estudio.py cliente marca <slug> logo "marca/logo-h.svg (horizontal), marca/simbolo.svg (ícone)"
estudio.py cliente marca <slug> cores "primária <hex>, destaque <hex>, fundo <hex>, texto <hex>"
estudio.py cliente marca <slug> fontes "título <Família> (<licença>), texto <Família> (<licença>)"
estudio.py cliente marca <slug> tom_de_voz "<o aprovado>"
estudio.py cliente marca <slug> identidade "marca/<numero>_vNN.pdf (manual v1, aprovada AAAA-MM-DD)"
python3 $S/paleta.py "<marca>" "<destaque>" --tokens design/tokens.json --marca "<Nome>" \
  --fonte-titulo "<Família>:<pesos>[:serif]" --fonte-corpo "<Família>:<pesos>"
```

O `--tokens` escreve um rascunho de `design/tokens.json` (modelo da `design`) com as cores e fontes daqui. Siga a skill `design` a partir do passo 2 (estilo visual, contraste, amostra, aprovação); ela não refaz a entrevista. Registre `estudio.py entregue "identidade <pasta>"` e diga o que falta: consulta ao INPI, impressão (pedir CMYK/Pantone à gráfica a partir do hex), registro.

## Armadilhas

- Símbolo detalhado vira mancha a 16 px: faça um `simbolo-favicon.svg` só com a forma principal e exporte os ícones dele.
- Objeto óbvio do setor (xícara no café, dente no dentista) sem nenhum desvio: o logo fica igual ao de cem concorrentes. Gire, recorte, combine com a inicial ou com o nome.
- Fonte geométrica da moda no nome, sem ajuste: cara de modelo pronto. Ajuste o espaçamento entre letras à mão (o export não aplica o kerning da fonte) ou desenhe uma letra própria.
- Cor da marca usada como texto sem medir: o `paleta.py` mostra o par que reprova e o tom que passa.
- Psicologia das cores como lei: é tendência cultural. Decida por contexto e por diferença dos concorrentes.
- Ícone de app com transparência, texto ou margem errada: use os arquivos de `icones/` como saem (o script tira o canal alfa do `app-1024`).
