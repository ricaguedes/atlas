# Formatos de saída: decisão e como usar

## Decisão (testada)

**PDF por HTML + CSS + Chrome headless** (`--print-to-pdf`), sem Word nem LibreOffice. O `gerar.py` procura Chrome, Edge ou Chromium nos caminhos padrão e em `CHROME_PATH`. Equivalente (depuração): `<chrome> --headless=new --no-pdf-header-footer --virtual-time-budget=8000 --print-to-pdf=<saida.pdf> file://<documento.html>`. `--virtual-time-budget` espera a fonte da marca (Google Fonts, precisa de internet). Rodapé e número de página usam `@page` com caixas de margem (Chrome 131+). Apresentação: `@page size: 1280px 720px`.

## DOCX, PPTX, XLSX: só quando o usuário pedir o formato

1. **Skill oficial no ambiente** (`anthropics/skills`, Apache 2.0). Se existirem (`<skills>/docx`, `<skills>/pptx`, `<skills>/xlsx` ou equivalente), leia o `SKILL.md` dela e gere a partir dos dados já calculados (`<numero>_vNN.json`, `calc` do `gerar.py --so-calculo`); mantenha número, versão e marca. Planilha com fórmulas, uma mensagem por slide, conferir renderizando.
2. **`scripts/office.py`** (sem as skills oficiais):
```bash
python3 <skills>/documentos/scripts/office.py <projeto>/documentos/orcamento/ORC-2026-001_v01.json --formato docx   # ou pptx, xlsx
```
Na 1ª vez cria o venv `~/.cache/estudio/docs-venv` (Windows `%USERPROFILE%\.cache\estudio\docs-venv`) com `python-docx`, `python-pptx` e `openpyxl` (internet uma vez). Manual: `<venv>/bin/pip install python-docx python-pptx openpyxl` (Windows `Scripts\pip.exe`).
- **docx** (todos menos apresentação): converte o HTML gerado (mesmo texto do PDF), com cor e fonte da marca e logo PNG/JPG; visual mais simples.
- **xlsx** (orçamento): subtotal, desconto, impostos e total com **fórmulas** (`ROUND` por linha, como o script); parcelas como valores. Confira o total contra o PDF.
- **pptx** (apresentação): 16:9 com marca; sem imagens.
- Nunca sobrescreve: se o arquivo existe, recusa. A fonte da marca precisa estar instalada no PC de quem abrir.
- Edição pesada de arquivo existente do usuário (macros, controle de alterações, modelo corporativo): skill oficial, não o `office.py`.

## O que foi consultado (ideias, não texto)

Skills oficiais docx/pptx/xlsx e guias de orçamento do Brasil.
