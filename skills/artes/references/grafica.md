# Arquivo para gráfica

Leia antes de mandar qualquer arquivo para imprimir. Sempre: use o **gabarito do produto** na gráfica escolhida e peça **prova** (digital ou impressa) antes da tiragem.

## O que o `arte.py` entrega

- PDF 1 página por face, no tamanho final + sangria; `--marcas` acrescenta 10 mm em volta com marcas de corte (só se a gráfica pedir: muitas gráficas online querem só a sangria).
- TrimBox (corte) e BleedBox (sangria) gravadas quando o `pypdf` está instalado; sem ele a gráfica mede pelo tamanho da página.
- PNG por face no dpi da peça, com sangria e o dpi gravado no arquivo (para gráfica que aceita imagem).
- O Chrome arredonda o tamanho da página do PDF em até ~0,2 mm; o `arte.py` regrava a MediaBox exata (pypdf).

## Cor: RGB, CMYK e o que avisar

- O PDF do Chrome é **RGB**. Gráfica digital e a maioria das online convertem sozinhas no RIP; a cor muda um pouco (azul e verde vivos, laranja e roxo de tela perdem força). Avise o cliente sempre.
- `--cmyk` gera `_cmyk.pdf` pelo Ghostscript com o perfil padrão dele: **conversão aproximada**, não PDF/X. Texto preto RGB pode virar preto de 4 cores (risco de registro em letra pequena).
- PDF/X pelo Ghostscript (`-dPDFX=1|3|4`) pede um `PDFX_def.ps` editado (perfil ICC e `OutputConditionIdentifier`, ex. FOGRA39). X-1a e X-4 só a partir do **Ghostscript 10.05** (antes: X-1 e X-3); confira `gs --version`. Perfis ICC livres: ECI (ISO Coated v2, PSO Coated v3).
- Gráfica que exige **PDF/X com texto 100% K garantido**: o texto RGB convertido pode virar preto de 4 cores; passe pelo preflight da própria gráfica ou monte no Scribus (exporta X-1a/X-3/X-4 com marcas). Não prometa PDF/X a partir do `--cmyk`.
- Preto: texto e linha fina em **100% K**; área grande de preto em **preto reforçado C30 K100** (C60 M40 Y40 K100 só se a gráfica pedir). Carga total de tinta até ~300% em couché, 260–280% em papel offset.

## Fontes

- O PDF do Chrome embute as fontes. Fonte variável (a maioria das do Google Fonts) sai como **Type 3**, que alguns preflights recusam. Se recusar: converta o texto em curvas com Ghostscript:
  `gs -o curvas.pdf -sDEVICE=pdfwrite -dNoOutputFonts arquivo.pdf` (o texto deixa de ser selecionável; guarde o original).
- Alternativa: a marca usar a versão estática da fonte (arquivos por peso) nos tokens.

## Specs que a gráfica confere

- Sangria 3 mm na maioria dos produtos (lona e adesivo variam); segurança 3–5 mm do corte; a guilhotina varia até 3 mm.
- Imagem no dpi da peça (ideal e mínimo na tabela de formatos), medido no tamanho final. O `prova.py` mostra o dpi de cada foto.
- Linha fina ≥ 0,25 pt (0,1 mm). Texto branco vazado em fundo de 4 cores: ≥ 8 pt, de preferência negrito.
- QR ≥ 2 cm (cartão: 1,5 cm), margem branca de 4 módulos, preto sobre branco, testado no celular.
- Folder: painéis conforme o gabarito; nada atravessa o vinco; marque o vinco só se pedirem.
- Adesivo/etiqueta de faca especial: a faca vai como linha vetorial em cor especial separada: este fluxo não faz faca; peça o gabarito e monte no editor da gráfica ou num programa vetorial.

## Conferir um PDF de fora

`prova.py arquivo.pdf --peca <id>` mede tamanho, sangria (TrimBox e fundo até a borda), dpi das imagens (`pdfimages`), fontes (`pdffonts`) e peso. Com Ghostscript, a cobertura **média** de cada tinta por página: `gs -o - -sDEVICE=inkcov arquivo.pdf`. A carga máxima num ponto (limite de ~300%) só o preflight da gráfica mede.

## Mandar para a gráfica

1. Escolha o produto (papel, gramatura, acabamento, quantidade) e baixe o gabarito.
2. Confira tamanho final, sangria e segurança do gabarito contra a tabela de formatos; se diferente, `"grafica": {"sangria_mm": N, "seguranca_mm": N}` no `arte.json` e gere de novo.
3. Imprima em casa uma página em 100% (sem "ajustar à página"), recorte no corte e confira letra mínima, vinco e QR.
4. Envie o PDF; aprove a prova da gráfica; anote gráfica e papel no estúdio (`aprender`).
