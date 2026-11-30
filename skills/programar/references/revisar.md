# Revisar o diff antes de entregar

Leia no passo 5, ou quando o usuário pedir revisão.

1. Diff: `git diff` (não commitado) ou `git diff <ponto>...HEAD`.
2. Duas colunas, do mais grave ao menos grave, com `arquivo:linha`:
   - **Padrões:** regras do `AGENTS.md`/`CLAUDE.md` e do design system (tokens, componentes), migrations idempotentes, segredo no código, código duplicado ou morto, nome confuso, o que destoa do código em volta.
   - **Pedido:** compare com o pedido ou o plano: o que faltou, o que foi feito a mais, o que parece errado.
3. Rode o build e os testes.
4. Revisão pedida pelo usuário: entregue a lista e **não corrija** até ele pedir. Revisão do próprio trabalho: corrija e diga o que mudou.
