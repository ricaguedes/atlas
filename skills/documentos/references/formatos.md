# Formatos de saída: decisão e como usar

Leia ao gerar algo que não seja PDF, ou ao instalar/atualizar a skill em outro sistema.

## Decisão (testada)

**PDF por HTML + CSS + Chrome headless.** Os modelos em `assets/` leem o `tokens.css` da skill `design`; o Chrome imprime com `--print-to-pdf`. Motivos: a marca é a mesma do site e do vídeo (uma fonte só, os tokens), a tipografia e as quebras de página são as de um navegador, roda em Mac, Windows e Linux sem Word nem LibreOffice, e o HTML gerado fica como fonte legível. Chrome, Edge e Chromium usam as mesmas flags; o `gerar.py` procura nos caminhos padrão dos três sistemas e em `CHROME_PATH`.

Comando equivalente (para depurar):
```bash
# mac; Windows: "C:\Program Files\Google\Chrome\Application\chrome.exe"; Linux: google-chrome ou chromium
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer \
  --virtual-time-budget=8000 --print-to-pdf="$PWD/saida.pdf" "file://$PWD/documento.html"
```
`--virtual-time-budget` espera a fonte da marca carregar (Google Fonts, precisa de internet; sem rede o PDF usa fonte genérica). Número de página e rodapé usam `@page` com caixas de margem (Chrome 131 ou mais novo). Apresentação usa `@page size: 1280px 720px` (1 slide por página).

Alternativas descartadas: reportlab/WeasyPrint (dependência pesada e outra linguagem de estilo, sem os tokens), DOCX como formato base (layout depende de quem abre; a marca fica em fonte instalada), LibreOffice para converter (nem todo PC tem).

## DOCX, PPTX, XLSX: só quando o usuário pedir o formato

Ordem de escolha:
1. **Skill oficial no ambiente.** Existem `docx`, `pptx`, `xlsx` e `pdf` no repositório público `anthropics/skills` (licença Apache 2.0; usam `docx` e `pptxgenjs` em Node, LibreOffice e poppler para conferir). Se o agente já as tem (`<skills>/docx`, `<skills>/pptx`, `<skills>/xlsx` ou skill equivalente instalada), leia o `SKILL.md` dela e gere o arquivo com ela a partir dos dados já calculados (`<numero>_vNN.json` e o `calc` do `gerar.py --so-calculo`); mantenha número, versão e marca. Regras dela que valem: planilha com fórmulas (nunca total digitado), uma mensagem por slide, conferir renderizando.
2. **`scripts/office.py`** (caminho mínimo, sem as skills oficiais):
```bash
python3 <skills>/documentos/scripts/office.py <projeto>/documentos/orcamento/ORC-2026-001_v01.json --formato docx
python3 <skills>/documentos/scripts/office.py <...>/APR-2026-001_v01.json --formato pptx
python3 <skills>/documentos/scripts/office.py <...>/ORC-2026-001_v01.json --formato xlsx
```
Na 1ª vez cria o venv `~/.cache/estudio/docs-venv` (Windows `%USERPROFILE%\.cache\estudio\docs-venv`) com `python-docx`, `python-pptx` e `openpyxl` (internet uma vez). Instalação manual: `python3 -m venv <venv>` e `<venv>/bin/pip install python-docx python-pptx openpyxl` (Windows `Scripts\pip.exe`).
- **docx** (proposta, orçamento, contrato, recibo, one-pager): converte o HTML gerado, então o texto é o mesmo do PDF. Tabelas, listas, cláusulas numeradas e rodapé com número e versão; cor e fonte da marca; logo PNG/JPG. O visual é mais simples que o do PDF.
- **xlsx** (orçamento): itens, subtotal, desconto, impostos e total com **fórmulas** (`ROUND` por linha, como o script); parcelas como valores. Abra no Excel ou Sheets e confira o total contra o PDF.
- **pptx** (apresentação): 16:9 com marca, um tipo de layout por slide; sem imagens.
- Nunca sobrescreve: se o arquivo existe, recusa. A fonte da marca precisa estar instalada no PC de quem abrir.
- Pedido de edição pesada de um arquivo existente do usuário (macros, controle de alterações, modelo corporativo): use a skill oficial, não o `office.py`.

## O que foi consultado (ideias, não texto)

- Repositório `anthropics/skills` (docx, pdf, pptx, xlsx): fluxo criar → renderizar → conferir; fórmulas em vez de valores; um recado por slide; limites de bibliotecas (listas e tabelas com larguras explícitas).
- Skills públicas de proposta e contrato (registros como skills.sh): estrutura resumo, problema, solução, escopo, investimento, prazo, próximos passos; modelo de documento com parâmetros; aviso de que não é aconselhamento jurídico.
- Guias de proposta e orçamento no Brasil (Sebrae, Serasa, bancos digitais, contabilidades): itens com preço unitário, validade de 15 a 30 dias, condições de pagamento, impostos discriminados, identificação das partes, foro e rescisão no contrato simples.
