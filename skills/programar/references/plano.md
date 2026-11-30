# Plano e etapas (trabalho que não cabe numa sessão)

Leia quando a tarefa for grande: várias telas, banco + backend + app, ou mais de uma sessão.

## Plano: `docs/PLANO_<NOME>.md`

Escreva a partir do que já foi conversado (sem entrevistar de novo); explore o código se precisar.

```
# Plano: <nome>
## Problema      o que está ruim, do ponto de vista de quem usa
## Solução       como vai funcionar, do ponto de vista de quem usa
## Decisões      banco, funções, telas, integrações (sem código, salvo quando define a decisão)
## Fora do escopo
## Etapas
```

## Etapas

- Cada etapa entrega algo **completo e testável de ponta a ponta** (banco + backend + tela), não "só o banco".
- Cabe numa sessão; preparações e refatorações vêm primeiro; cada uma diz de quais **depende**.
- Mostre a lista e peça OK (granularidade, dependências) antes de gravar.

```
### 1. <título>
**Depende de:** nenhuma
**Entrega:** o que passa a funcionar.
- [ ] critério de aceite
```

Executar depois: "faz a etapa N do docs/PLANO_X.md" segue esta skill do passo 1, marcando os critérios ao terminar.
