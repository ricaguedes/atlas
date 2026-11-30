---
name: documentos
description: 'Cria documentos comerciais com a marca do cliente, em PDF: proposta, orçamento, contrato simples de prestação de serviço, recibo, apresentação/slides 16:9 e one-pager. Calcula totais, descontos, impostos e parcelas por script, numera e versiona (ORC-AAAA-NNN_vNN). DOCX/PPTX/XLSX só se pedir. Use em "proposta", "orçamento", "contrato", "recibo", "apresentação", "one-pager", "quote", "proposal", "receipt", "pitch deck".'
---

# Documentos comerciais

Negócio — pacote Atlas.

`<skills>` = pasta-mãe desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Como perguntar: `<skills>/estudio/references/metodo.md` §Perguntar. Requer Python 3.9+ (Windows: `python` ou `py`) e Chrome, Edge ou Chromium (CHROME_PATH aponta outro).

## Regras de ouro (nenhuma preferência desliga)

1. **Nunca invente dado legal ou comercial:** CNPJ/CPF, endereço, razão social, valor, prazo, foro, chave Pix. Falta? Pergunte uma vez. Emissor vai para a marca do cliente (passo 1); cliente final, no JSON. O `gerar.py` recusa contrato e recibo incompletos (não preencha para passar); `--rascunho` marca `[A PREENCHER]` e a marca d'água RASCUNHO.
2. **Contrato é modelo.** Sai com o aviso "Modelo; revise com um advogado" (topo e rodapé de toda página); diga isso ao entregar. Assinatura eletrônica fica com o usuário.
3. **Conta é do script** (`calculo.py`, Decimal). Nunca digite total no JSON.
4. **Nunca sobrescreva:** número `ORC-AAAA-NNN` novo a cada documento; revisão do mesmo número vira `_v02`.
5. **Marca só por token** do `tokens.css` da skill `design`. Sem tokens, o script avisa e usa paleta neutra: avise o usuário.
6. **Olhe o PDF** (páginas em PNG) antes de entregar.
7. **Nada de cara de IA:** sem emoji, "soluções de ponta", gradiente nem ícone decorativo; número e prazo concretos no lugar de promessa.

## Fluxo

### 1. Contexto e emissor
```bash
estudio.py mostrar          # se ainda não rodou nesta conversa
```
Emissor = cliente ativo do estúdio; o script lê da `marca.md` os campos do `emissor`. Falta algo? Pergunte e grave:
```bash
estudio.py cliente marca <slug> documento "<CNPJ ou CPF>"
```
Outro cliente: troque antes (skill `estudio`). Sem marca visual: skill `design`, ou paleta neutra se o usuário aceitar.

### 2. Tipo e perguntas mínimas
Pergunte só o que falta (estrutura: `references/tipos.md`):
- orçamento: cliente; itens (descrição, qtd, preço); desconto; imposto a mostrar; pagamento; validade; prazo.
- proposta: cliente e dor; solução e escopo (inclui e não inclui); etapas e prazos; preço; validade; prova real.
- contrato: tudo da proposta + o que `references/contrato.md` pede (ler antes).
- recibo: quem pagou (nome, documento); valor; referente a; forma e data.
- apresentação: convencer quem, para decidir o quê; dados reais.
- one-pager: público; 3 benefícios; 1 prova; chamada para ação e contato.

### 3. JSON → documento
Monte `<projeto>/documentos/entrada/<nome>.json` e confira a conta:
```bash
python3 <skills>/documentos/scripts/gerar.py entrada.json --so-calculo    # tabela de totais
python3 <skills>/documentos/scripts/gerar.py entrada.json --projeto .     # gera PDF, HTML fonte e JSON
```
Saída: `<projeto>/documentos/<tipo>/<numero>_vNN.{pdf,html,json}`. Tokens: `--tokens design/gerado/tokens.css` (ou `tokens.json`); sem a flag, `design/gerado/` do projeto e depois `marca/tokens.json` do cliente. Revisão: edite o JSON gerado (já leva o `numero`) e rode de novo: sai `_v02`.

### 4. Conferir (portão)
```bash
pdftoppm -r 80 -png <arquivo>.pdf <pasta>/pagina
```
Confira: logo e nome, valores à direita, linha de tabela cortada, assinatura sozinha numa página, rodapé com número e versão, total igual ao `--so-calculo`. Corrija na fonte (JSON ou modelo), nunca no HTML gerado, e gere de novo. Mostre o PDF ao usuário antes de dar como pronto.

### 5. Outros formatos (só se pedir)
Word, Excel ou PowerPoint: `references/formatos.md`.

### 6. Entregar
Diga: caminho do PDF, número e versão, total, validade, avisos do script e **o que o usuário precisa fazer** (advogado, assinar, enviar). Registre `estudio.py entregue "orçamento ORC-2026-001 <caminho>"`. Aprender (skill `estudio`) só o que o usuário disse (ex.: `documentos.validade 15 dias`).

## Modelos e personalização

`assets/*.html` (um por tipo, mais parciais `_*.html`) e `assets/base.css` leem só `var(--...)` do `tokens.css`. Visual geral: `base.css`; de um tipo: o modelo dele. Cláusula nova: `assets/contrato.html` e o campo em `references/dados.md`.

## Armadilhas

- Imposto "incluso" só informa; "somar" entra no total. Pergunte qual vale; não chute alíquota.
- Validade em dias corridos a partir da emissão (`validade_dias`); data fixa só se o usuário pedir.
- Logo SVG não aparece no DOCX; use PNG se o Word for obrigatório.
- Sem internet o PDF sai com fonte padrão: confira `pdffonts`.
- Recibo com nome diferente do cadastro fiscal: pergunte qual nome sai.
