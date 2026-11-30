# Inventário da migração: <de> → <para>

Contado em: AAAA-MM-DD · Recontar em: AAAA-MM-DD · Responsável: <papel>
Fonte de cada número: o que **roda** (publicado, agendado, logs), não o repositório.
Situação: ✅ pronto e verificado · 🟡 em andamento · ❌ não começou · ⛔ fora do escopo (com motivo)

## 1. Consumidores (quem chama, lê ou grava)

| consumidor | tipo (tela, app, desktop, automação, cron, terceiro) | como aponta (variável, embutido, config remota) | uso 24 h | como troca | como desfaz | situação |
|---|---|---|---|---|---|---|
| | | | | | | |

## 2. Itens a migrar

| item | tipo (rota, função, job, tabela, tela, cálculo) | uso 24 h / 7 d | chamador | classe (arquivar, fiel, reescrever, fica) | hash da fonte conferida | paridade | situação |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

Totais: <n> itens · <n> arquivar · <n> fiel · <n> reescrever · <n> fica.
Contagem anterior: <n> em AAAA-MM-DD (variação <x>%; acima de 20% → reestimar).

## 3. Fora do código

| o quê | onde está hoje | quantos | como verificar | situação |
|---|---|---|---|---|
| segredos e chaves (nome → quem usa; comparar por hash) | | | | |
| agendamentos | | | | |
| chamadas HTTP de dentro do banco / gatilhos com efeito | | | | |
| webhooks de terceiros (regra de reenvio de cada um) | | | | |
| URLs e ids externos gravados em dados, funções, automações | | | | |
| arquivos (pastas, objetos, bytes) | | | | |
| configuração do provedor (login, e-mail, limites, CORS) | | | | |
| configuração do banco (fuso, collation, timeouts, extensões) | | | | |
| permissões (papéis, grants, políticas) | | | | |

## 4. Efeitos externos

| efeito (mensagem, e-mail, cobrança, nota, push, IA paga) | quem dispara | como fica desligado fora da produção | prova de que não sai | situação |
|---|---|---|---|---|
| | | | | |

## 5. Estimativa

| parte | base | tempo |
|---|---|---|
| porte | <itens> ÷ <ritmo do piloto/semana> | |
| cauda operacional | 2–3× o porte | |
| ensaios | 2 gerais + correções | |
| período de volta | ≥ 7 dias / 1 ciclo de negócio | |
| janelas proibidas | <datas> | |
| **total** | P50 / P90 | |
