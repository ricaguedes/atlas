# Campos do JSON (fonte única dos modelos)

Valores: número (`2800`, `18.9`) ou texto pt-BR (`"4.500,00"`). Datas `AAAA-MM-DD`. Linha em branco no texto vira parágrafo. Campo desconhecido é ignorado.

## Comuns a todos

- `tipo`: `orcamento` `proposta` `contrato` `recibo` `apresentacao` `onepager`.
- `numero`: omita para número novo; repita (`ORC-2026-001`) para a versão seguinte. `emissao`: padrão hoje. `titulo`: orçamento, proposta, one-pager.
- `emissor`: `nome`, `documento`, `endereco`, `email`, `telefone`, `site`, `pix`, `logo`, `responsavel`. Vem da marca do estúdio; o JSON só complementa ou corrige.
- `cliente`: `nome`, `documento`, `endereco`, `contato`, `responsavel`, `email`, `telefone`.

`logo`: caminho relativo ao JSON ou à pasta do cliente no estúdio (`marca/logo.png`). Sem logo, o nome do emissor vira o título.

## Valores (orçamento, proposta, contrato, recibo)

```json
"itens": [{"descricao": "Site", "detalhe": "opcional", "qtd": 1, "unidade": "un", "preco": 4500, "desconto_pct": 10}],
"desconto": {"percentual": 5},                 // ou {"valor": 340}; sobre o subtotal
"impostos": [{"nome": "ISS", "percentual": 2, "modo": "incluso"}],   // incluso = só informa; somar = entra no total
"pagamento": {"forma": "Pix", "entrada_pct": 40, "parcelas": 3, "a_vista_desconto_pct": 3, "texto": "livre"},
"validade_dias": 15
```
Valor único (contrato, recibo): `"valor": "3134,33"` no lugar de `itens`. `parcelas` 1 a 60; a última absorve os centavos. Imposto incide sobre subtotal menos desconto.

## Por tipo

- **orçamento:** `prazo_entrega`, `observacoes` (lista de condições), `aceite` (true = campo de aceite).
- **proposta:** `prazo_total`, `resumo`, `contexto`, `solucao` (textos), `escopo_inclui`, `escopo_exclui`, `diferenciais`, `condicoes`, `proximos_passos` (listas), `etapas` `[{nome, descricao, prazo}]`, `provas` `[{texto, autor}]`.
- **contrato:** obrigatórios `objeto`, `prazo` (texto), valor (`itens` ou `valor`), `rescisao_aviso_dias`, `foro` `{cidade, uf}`, documento e endereço das duas partes. Opcionais: `escopo`, `escopo_exclui` (listas), `inicio`, `multa_atraso_pct`, `juros_mes_pct`, `aprovacao_dias`, `rescisao_multa_pct`, `prazo_cura_dias` (padrão 10, avisado), `propriedade_intelectual` (`cessao` padrão | `licenca`), `confidencialidade` e `lgpd` (padrão true), `confidencialidade_anos`, `testemunhas`, `local_assinatura`.
- **recibo:** obrigatórios `valor`, `referente`; `forma_pagamento`, `data_pagamento`, `local`, `observacao`.
- **one-pager:** `subtitulo`, `numeros` `[{valor, rotulo}]`, `beneficios` `[{titulo, texto}]` (até 4), `provas`, `cta` `{titulo, texto, contato}`.
- **apresentação:** `slides`, cada um com `tipo`: `capa` (`titulo`, `subtitulo`); `pontos` (`titulo`, `pontos`: até 4, até 14 palavras cada, o script avisa se passar); `numero` (`titulo`, `valor`, `rotulo`); `duas-colunas` (`titulo`, `esquerda` e `direita` com `{titulo, pontos}`); `citacao` (`texto`, `autor`); `imagem` (`titulo`, `pontos`, `imagem` caminho); `encerramento` (`titulo`, `texto`, `contato`).

## Mensagens do script

`faltam dados`: pergunte, grave a marca ou preencha o JSON. `aviso:` (padrão assumido, excesso de texto no slide): repasse ao usuário. Saída 1 = nada gerado.
