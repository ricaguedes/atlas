# Campos do JSON (fonte única dos modelos)

Leia ao montar o JSON. Valores aceitam número (`2800`, `18.9`) ou texto pt-BR (`"4.500,00"`). Datas `AAAA-MM-DD`. Texto com linha em branco vira parágrafos. Campo desconhecido é ignorado.

## Comuns a todos

| campo | uso |
|---|---|
| `tipo` | `orcamento` `proposta` `contrato` `recibo` `apresentacao` `onepager` |
| `numero` | omita para número novo; repita (`ORC-2026-001`) para gerar a versão seguinte |
| `emissao` | data de emissão (padrão: hoje) |
| `emissor` | `nome`, `documento`, `endereco`, `email`, `telefone`, `site`, `pix`, `logo`, `responsavel`. Vem da marca do estúdio; o JSON só complementa ou corrige |
| `cliente` | `nome`, `documento`, `endereco`, `contato`, `responsavel`, `email`, `telefone` |
| `titulo` | título do documento (orçamento, proposta, one-pager) |

`logo`: caminho (relativo ao JSON ou à pasta do cliente no estúdio, ex.: `marca/logo.png`); entra embutido no HTML. Sem logo, o nome do emissor vira o título do cabeçalho.

## Valores (orçamento, proposta, contrato, recibo)

```json
"itens": [{"descricao": "Site (5 páginas)", "detalhe": "opcional", "qtd": 1, "unidade": "fotos", "preco": 4500, "desconto_pct": 10}],
"desconto": {"percentual": 5},                 // ou {"valor": 340}; incide sobre o subtotal
"impostos": [{"nome": "ISS", "percentual": 2, "modo": "incluso"}],   // incluso = só informa; somar = entra no total
"pagamento": {"forma": "Pix", "entrada_pct": 40, "parcelas": 3, "a_vista_desconto_pct": 3, "texto": "livre"},
"validade_dias": 15
```
Atalho para valor único (contrato, recibo): `"valor": "3134,33"` no lugar de `itens`. `parcelas` 1 a 60; a última absorve a diferença de centavos. Imposto incide sobre a base (subtotal menos desconto).

## Por tipo

- **orçamento:** `prazo_entrega`, `observacoes` (lista de condições), `aceite` (true = campo de aceite).
- **proposta:** `prazo_total`, `resumo`, `contexto`, `solucao` (textos), `escopo_inclui`, `escopo_exclui`, `diferenciais`, `condicoes`, `proximos_passos` (listas), `etapas` `[{nome, descricao, prazo}]`, `provas` `[{texto, autor}]`.
- **contrato:** obrigatórios `objeto`, `prazo` (texto), valor (`itens` ou `valor`), `rescisao_aviso_dias`, `foro` `{cidade, uf}`, documento e endereço das duas partes. Opcionais: `escopo`, `escopo_exclui` (listas), `inicio`, `multa_atraso_pct`, `juros_mes_pct`, `aprovacao_dias`, `rescisao_multa_pct`, `prazo_cura_dias` (padrão 10, avisado), `propriedade_intelectual` (`cessao` padrão | `licenca`), `confidencialidade` e `lgpd` (padrão true), `confidencialidade_anos`, `testemunhas`, `local_assinatura`.
- **recibo:** obrigatórios `valor`, `referente`; `forma_pagamento`, `data_pagamento`, `local`, `observacao`.
- **one-pager:** `subtitulo`, `numeros` `[{valor, rotulo}]`, `beneficios` `[{titulo, texto}]` (até 4), `provas`, `cta` `{titulo, texto, contato}`.
- **apresentação:** `slides`, cada um com `tipo`:
  - `capa`: `titulo`, `subtitulo`
  - `pontos`: `titulo`, `pontos` (até 4, até 14 palavras cada; o script avisa se passar)
  - `numero`: `titulo`, `valor`, `rotulo`
  - `duas-colunas`: `titulo`, `esquerda` e `direita` com `{titulo, pontos}`
  - `citacao`: `texto`, `autor`
  - `imagem`: `titulo`, `pontos`, `imagem` (caminho)
  - `encerramento`: `titulo`, `texto`, `contato`

## Mensagens do script

- `faltam dados`: lista o que falta; pergunte, grave a marca ou preencha o JSON.
- `aviso:` padrão assumido ou excesso de texto no slide: repasse ao usuário.
- Código de saída 1 = nada foi gerado.
