---
name: documentos
description: 'Cria documentos comerciais com a marca do cliente, em PDF: proposta, orçamento, contrato simples de prestação de serviço, recibo, apresentação/slides 16:9 e one-pager. Calcula totais, descontos, impostos e parcelas por script, numera e versiona (ORC-AAAA-NNN_vNN). DOCX/PPTX/XLSX só se pedir. Use em "proposta", "orçamento", "contrato", "recibo", "apresentação", "one-pager", "quote", "proposal", "receipt", "pitch deck".'
---

# Documentos comerciais

Negócio — pacote Atlas.

`<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Como perguntar: `<skills>/estudio/references/metodo.md` §Perguntar. Python 3.9+ (Windows: `python` ou `py`) e Chrome, Edge ou Chromium instalado (CHROME_PATH aponta outro).

## Regras de ouro (nenhuma preferência desliga)

1. **Nunca invente dado legal ou comercial:** CNPJ/CPF, endereço, razão social, valor, prazo, foro, chave Pix. Falta? Pergunte uma vez. Dado do emissor vira marca do cliente (passo 1); dado do cliente final vai no JSON. O `gerar.py` recusa contrato e recibo incompletos; `--rascunho` marca `[A PREENCHER]` e põe a marca d'água RASCUNHO.
2. **Contrato é modelo.** Sai sempre com o aviso "Modelo; revise com um advogado" (topo e rodapé de toda página). Diga isso ao entregar. Assinatura eletrônica (provedor de assinatura eletrônica ou Gov.br) fica com o usuário: o PDF só tem os campos.
3. **Conta é do script, não sua.** Somas, descontos, impostos e parcelas saem de `calculo.py` (Decimal, centavo exato, soma conferida). Nunca digite total à mão no JSON.
4. **Nunca sobrescreva:** número `ORC-AAAA-NNN` novo a cada documento; revisão do mesmo número vira `_v02`. Arquivos antigos ficam.
5. **Marca só por token:** cor, fonte e raio vêm do `tokens.css` da skill `design`. Sem tokens, o script avisa e usa paleta neutra; avise o usuário.
6. **Olhe o PDF** (páginas em PNG) antes de entregar: alinhamento, quebra de página, marca, valores.
7. **Nada de cara de IA:** texto direto e específico do cliente; sem emoji, sem "soluções inovadoras/de ponta", sem adjetivo vazio, sem gradiente nem ícones decorativos. Número e prazo concretos no lugar de promessa.

## Fluxo

### 1. Contexto e emissor
```bash
estudio.py mostrar          # se ainda não rodou nesta conversa
```
Emissor = cliente ativo do estúdio. O script lê da `marca.md` os campos do `emissor` (`references/dados.md`). Falta algo que o tipo exige (tabela abaixo)? Pergunte numa rodada e grave:
```bash
estudio.py cliente marca <slug> documento "<CNPJ ou CPF>"
```
Pedido para outro cliente: troque antes (skill `estudio`). Sem marca visual aprovada: rode a skill `design` primeiro, ou siga com paleta neutra se o usuário aceitar.

### 2. Tipo e perguntas mínimas
Pergunte só o que falta; o resto você deduz do pedido. Boas práticas e estrutura de cada tipo: `references/tipos.md`. Campos do JSON: `references/dados.md`.

| tipo | perguntas mínimas |
|---|---|
| orçamento | cliente; itens (descrição, qtd, preço); desconto?; imposto a mostrar?; pagamento; validade; prazo |
| proposta | cliente e dor/objetivo; solução e escopo (inclui e não inclui); etapas e prazos; preço; validade; prova (caso real) se houver |
| contrato | tudo da proposta + CNPJ/CPF e endereço das duas partes; foro; aviso de rescisão; multa/juros; propriedade intelectual; ler `references/contrato.md` |
| recibo | quem pagou (nome, documento); valor; referente a; forma e data |
| apresentação | objetivo (convencer quem, para decidir o quê); 1 mensagem por slide; dados e prova reais |
| one-pager | público; 3 benefícios; 1 prova; chamada para ação e contato |

### 3. JSON → documento
Monte `<projeto>/documentos/entrada/<nome>.json` (campos em `references/dados.md`) e confira a conta:
```bash
python3 <skills>/documentos/scripts/gerar.py entrada.json --so-calculo    # tabela de totais para conferir à mão
python3 <skills>/documentos/scripts/gerar.py entrada.json --projeto .     # gera PDF, HTML fonte e JSON
```
Saída: `<projeto>/documentos/<tipo>/<numero>_vNN.{pdf,html,json}`. Tokens: `--tokens design/gerado/tokens.css` (ou `tokens.json`); sem a flag o script usa `design/gerado/` do projeto e, depois, `marca/tokens.json` do cliente no estúdio. Revisão do mesmo documento: reutilize o JSON gerado (`<numero>_vNN.json`, que já leva o `numero`) com as mudanças e rode de novo: sai `_v02`.

Escolha o tipo pelo campo `tipo` do JSON (`orcamento`, `proposta`, `contrato`, `recibo`, `apresentacao`, `onepager`).

### 4. Conferir (portão)
```bash
pdftoppm -r 80 -png <arquivo>.pdf <pasta>/pagina     # ou: Chrome/Preview; veja cada página
```
Olhe você mesmo: logo e nome, colunas de valores alinhadas à direita, nenhuma linha de tabela cortada, assinatura não sozinha numa página, rodapé com número e versão, total igual ao `--so-calculo`. Corrija na fonte (JSON ou modelo) e gere de novo; nunca edite o HTML gerado. Mostre ao usuário o PDF (e os PNGs) antes de dar como pronto.

### 5. Outros formatos (só se pedir)
Word, Excel ou PowerPoint: `references/formatos.md` (decisão, skills oficiais, `office.py`). Sem pedido, entregue só o PDF.

### 6. Entregar
Diga: caminho do PDF, número e versão, total e validade, avisos do script (ex.: padrões assumidos no contrato) e **o que o usuário precisa fazer** (revisar com advogado, assinar, enviar). Registre `estudio.py entregue "orçamento ORC-2026-001 <caminho>"`. Aprender (skill `estudio`): só o que o usuário disse (ex.: `documentos.validade 15 dias`, `documentos.pagamento 40% entrada`, `documentos.tom direto`).

## Modelos e personalização

`assets/*.html` (um por tipo, mais parciais `_*.html`) e `assets/base.css` leem só `var(--...)` do `tokens.css`. Para mudar o visual de todos: ajuste o `base.css`. Para um tipo: o modelo dele. Cláusula nova de contrato: edite `assets/contrato.html` e registre o campo em `references/dados.md`. Nunca edite o HTML gerado.

## Armadilhas

- Total digitado à mão ou copiado de outro documento: some com `--so-calculo` e use o do script.
- Imposto "incluso" não soma ao total (só informa quanto do preço é imposto); "somar" entra no total. Pergunte qual vale; não chute alíquota.
- Contrato sem foro, aviso de rescisão ou documento das partes: o script recusa de propósito. Não preencha para passar.
- Proposta com 6 páginas de texto: corte. Quem decide lê o resumo, o investimento e os próximos passos.
- Validade em dias corridos a partir da emissão (`validade_dias`); data fixa só se o usuário pedir.
- Logo SVG não aparece no DOCX (aparece no PDF); use PNG se o Word for obrigatório.
- Sem internet o Chrome não baixa a fonte da marca e o PDF sai com fonte padrão: confira `pdffonts`.
- Cliente com nome diferente do cadastro fiscal em recibo: pergunte qual nome sai.
