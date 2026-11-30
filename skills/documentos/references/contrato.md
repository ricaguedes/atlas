# Contrato simples de prestação de serviço (Brasil)

**Modelo; revise com um advogado.** Este contrato cobre serviço comum entre duas partes (autônomo, MEI, empresa e cliente). Não serve para trabalho com vínculo de emprego, locação, compra e venda de produto, contrato de risco alto ou valor alto, setor regulado (saúde, financeiro) nem relação com consumidor pessoa física que exija cláusulas do CDC sem análise. Nesses casos, diga ao usuário que precisa de advogado desde o início.

## Perguntas mínimas (uma rodada)

1. Quem são as partes: nome, CPF/CNPJ e endereço de cada uma; quem assina por empresa.
2. Objeto: o serviço em 1 ou 2 frases, o que entra e o que não entra.
3. Preço, forma de pagamento (entrada, parcelas) e prazo de execução.
4. Foro (cidade/UF), aviso prévio de rescisão (dias) e se há multa de atraso e de rescisão.
5. Quem fica com o que foi criado: cessão ao contratante após pagamento (padrão) ou licença de uso.
6. Testemunhas? (reforça a execução do contrato; opcional.)

Valores sugeridos para propor quando o usuário não souber (marque como sugestão e confirme): multa de atraso 2% e juros 1% ao mês; aviso prévio de 15 a 30 dias; prazo para corrigir descumprimento 10 dias. São decisões das partes, não regra da skill.

## Cláusulas do modelo (`assets/contrato.html`)

1. Objeto e escopo (o que está e o que não está). 2. Prazo. 3. Preço e pagamento, multa e juros se informados. 4. Obrigações da contratada. 5. Obrigações do contratante (pagar, informar, aprovar em prazo). 6. Alterações só por escrito. 7. Propriedade intelectual. 8. Confidencialidade. 9. Proteção de dados (LGPD, Lei 13.709/2018). 10. Rescisão (aviso prévio, descumprimento não corrigido, pagamento do já executado). 11. Disposições gerais (sem vínculo de emprego, acordo completo, tolerância não é renúncia, assinatura eletrônica). 12. Foro.

Por que cada uma importa: sem objeto claro e sem "o que não inclui", o cliente pede mais; sem prazo e aprovação, o projeto não termina; sem rescisão e pagamento do executado, quem sai perde; sem foro, a disputa começa pela competência.

## Regras ao gerar

- O script exige: nome, documento e endereço das duas partes, objeto, prazo, valor, aviso de rescisão, foro. Faltou: pergunte; não preencha.
- `--rascunho` serve para o usuário ver o formato e levar ao advogado; o PDF sai com RASCUNHO e `[A PREENCHER]`.
- Não adicione cláusula de penalidade, exclusividade, não concorrência ou limite de responsabilidade por conta própria. Se o usuário pedir, escreva no modelo, avise que é ponto para o advogado revisar.
- O prazo máximo razoável e a renovação (se houver) vão no campo `prazo`, em texto.
- Assinatura: o PDF tem os campos. Assinatura eletrônica (provedor próprio, Gov.br) e a escolha de testemunhas ficam com o usuário; o contrato aceita assinatura por meio eletrônico (cláusula 11).
- Ao entregar, repita: "Modelo; revise com um advogado antes de assinar."
