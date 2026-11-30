# Contrato simples de prestação de serviço (Brasil)

**Modelo; revise com um advogado.** Cobre serviço comum entre duas partes (autônomo, MEI, empresa). Não serve para vínculo de emprego, locação, compra e venda, risco ou valor alto, setor regulado (saúde, financeiro) nem relação com consumidor pessoa física que exija cláusulas do CDC sem análise. Nesses casos, diga desde o início que precisa de advogado.

## Perguntas mínimas (uma rodada)

1. Partes: nome, CPF/CNPJ e endereço de cada uma; quem assina por empresa.
2. Objeto em 1 ou 2 frases, o que entra e o que não entra.
3. Preço, pagamento (entrada, parcelas) e prazo de execução.
4. Foro (cidade/UF), aviso prévio de rescisão (dias), multa de atraso e de rescisão.
5. Criações: cessão ao contratante após pagamento (padrão) ou licença de uso.
6. Testemunhas (opcional).

Sugestões se o usuário não souber (marque como sugestão e confirme): multa de atraso 2% e juros 1% ao mês; aviso prévio de 15 a 30 dias; prazo para corrigir descumprimento 10 dias.

## Cláusulas do modelo (`assets/contrato.html`)

12 cláusulas: objeto e escopo, prazo, preço e pagamento, obrigações das duas partes, alterações por escrito, propriedade intelectual, confidencialidade, LGPD (Lei 13.709/2018, cláusula 9), rescisão, disposições gerais (cláusula 11: sem vínculo de emprego, assinatura eletrônica), foro.

## Regras ao gerar

- Campos obrigatórios: `dados.md` § Por tipo. Faltou: pergunte; não preencha.
- `--rascunho`: o PDF sai com RASCUNHO e `[A PREENCHER]`, para levar ao advogado.
- Não adicione por conta própria cláusula de penalidade, exclusividade, não concorrência ou limite de responsabilidade. Se o usuário pedir, escreva no modelo e avise que é ponto para o advogado.
- Prazo máximo e renovação (se houver) vão em texto no campo `prazo`.
- Assinatura eletrônica e testemunhas ficam com o usuário (cláusula 11 aceita meio eletrônico). Ao entregar, repita: "Modelo; revise com um advogado antes de assinar."
