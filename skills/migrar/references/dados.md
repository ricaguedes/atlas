# Dados: schema sem parar, ida, volta e validação

Leia quando a migração mexe em banco (schema, troca de banco ou de provedor) ou em arquivos. Exemplos em Postgres; o princípio vale para qualquer banco.

## Expand-contract (parallel change)

Toda mudança de schema que quebraria a versão anterior do código vira três entregas, cada uma publicável e reversível sozinha. A regra: **as versões N e N+1 do código funcionam com o schema do momento.**

1. **Expandir:** cria a estrutura nova ao lado (coluna, tabela, índice). Nullable, sem default volátil, sem tirar nada.
2. **Migrar:** o código grava nos dois (na mesma transação, ou gatilho de sincronia), backfill em lotes, leitura comparada (paridade nível 4) e depois troca a leitura para o novo pela chave.
3. **Contrair:** para de gravar no antigo e, **depois da janela de volta**, remove a estrutura velha.

| mudança | como |
|---|---|
| renomear coluna | nova coluna + escrita dupla + backfill + leitura nova + remover a antiga (nunca `RENAME` direto) |
| trocar tipo | coluna nova com o tipo certo, mesmo caminho do renomear |
| NOT NULL em tabela grande | `CHECK (col IS NOT NULL) NOT VALID` → `VALIDATE CONSTRAINT` → `SET NOT NULL` (usa o check, sem varrer de novo) |
| chave estrangeira | `ADD CONSTRAINT ... NOT VALID` → `VALIDATE CONSTRAINT` em outro passo |
| índice | `CREATE INDEX CONCURRENTLY` (fora de transação; se falhar, sobra índice inválido: apague e refaça) |
| separar tabela | tabela nova + gatilho/escrita dupla + backfill + views para quem lê a antiga |

- `SET lock_timeout = '3s'` antes de DDL em tabela movimentada, com retry. DDL esperando lock trava todo mundo atrás dele.
- Backfill em lotes (1 a 10 mil linhas por transação, pausa entre lotes, retomável por faixa de chave). Nunca um UPDATE gigante.
- Renomear tabelas na versão nova quebra a replicação por nome: o código passa a falar com uma camada de views 1:1 e a troca física vem depois, lote por lote.

## Migrations versionadas e idempotentes

- Arquivo numerado (`NNNN_descricao.sql`), tabela de controle das aplicadas, **nunca** editar uma aplicada.
- Idempotente sem DROP: `CREATE ... IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`, `CREATE OR REPLACE`, bloco `DO` que testa o catálogo antes de criar política ou constraint. No teste, aplique todas **duas vezes** e na ordem real do deploy.
- Reescreveu um objeto que existe na origem: cabeçalho com o hash do corpo atual em produção (`-- base: <objeto> <md5>`). Se a produção mudou, a migration recusa em vez de sobrescrever.
- O que depende dos dados do dia da troca leva marca própria (`-- troca: depois do restore`) e roda na fase de conversão.
- Muitas frentes em paralelo: cada uma escreve `novo_<nome>.sql`; o número é dado na hora do merge (acaba a disputa de faixas).

## Ida: como os dados chegam ao destino

| técnica | quando | custo |
|---|---|---|
| congelar → dump → restaurar | o dump + restore cabe no teto da janela (medido em ensaio) | minutos de escrita parada; o mais simples e ensaiável |
| replicação lógica / CDC (lê o log) | dump passaria de ~10 min, ou janela quase zero | DDL na origem dias antes, permissões de dono das tabelas, WAL retido no disco, sequências e DDL à parte |
| escrita dupla na aplicação | troca de banco por tabela/serviço, sem acesso ao log | não é atômica: uma escrita falha e a outra não. Uma fonte é a verdade e um job reconcilia; prefira outbox (grava a intenção na mesma transação e um worker entrega) |

Número de referência: 1,7 GB de dados → dump 12 s local (40–100 s pela rede), restore 122 s, escrita parada 5–7 min. Ganhar 4–5 min com replicação não pagou a complexidade.

### Restore sem surpresa

- Restaure num banco **novo**; o atual não é tocado (abortar continua barato).
- Ordem: dados → reescritas em massa (ex.: host de URLs) → índices, FKs e gatilhos → `ANALYZE`. Reescrever antes dos índices: 23 s contra 107 s. O restore não traz estatísticas (198 de 317 tabelas sem nenhuma); sem `ANALYZE` os planos saem ruins.
- O dump leva o que você colocou na origem para a janela (gatilhos e REVOKE da trava de escrita): restaure por lista, sem eles, e devolva as permissões no destino.
- Iguale a configuração que o banco padrão não traz: fuso UTC, collation (ICU × libc ordenam texto diferente), `jit`, `statement_timeout` por papel, `idle_in_transaction_session_timeout`, proteção contra DELETE/UPDATE sem filtro, extensões, pools dentro de `max_connections`. Versione num arquivo de config.
- Papéis, grants e políticas **lidos da origem**, comparados depois de cada atualização da cópia.
- Recurso que só existe na origem (HTTP de dentro do banco, cofre de segredos, agendador): substituto com **a mesma assinatura**, que grava numa fila; um worker entrega com retry; fora da produção a entrega fica retida. Agendamentos entram desligados e ligam na troca.

### Arquivos

- `copy`, nunca `sync`, depois que o destino passou a receber uploads (o sync apaga o novo). Cópias incrementais periódicas + delta final na janela.
- URLs absolutas gravadas: em colunas, em corpos de função, em automações, em constantes do código e em apps publicados. Reescreva no restore e continue servindo os links antigos.
- Miniatura e transformação de imagem que o provedor fazia sozinho precisam de substituto.

## Volta: replicação lógica reversa (novo → antigo)

Depois da troca, o antigo vira **assinante** do novo. Voltar = parar a escrita no novo, esperar atraso 0, conferir, acertar sequências, copiar arquivos novos, religar agendamentos e trocar os clientes. Sem dump e sem perda.

- Slot de replicação criado **na conversão, antes de religar os serviços**; assinatura com `copy_data = false`.
- Assinante sem superusuário (provedor gerenciado): `run_as_owner = true`, senão tabelas de outro dono falham em loop.
- O worker grava com `session_replication_role = replica`: gatilhos do antigo **não** disparam (bom). Não crie gatilho `ENABLE ALWAYS/REPLICA` no antigo durante o período.
- **Sequências não replicam:** na volta, `setval` para o maior entre os dois lados + margem, e confira que o próximo id é maior que o maior existente.
- **DDL não replica:** toda migration roda nos dois lados no mesmo trabalho. ADD/CREATE primeiro no antigo (assinante), DROP primeiro no novo (origem). RENAME e troca de tipo proibidos no período. INSERT/UPDATE de dados só no novo (nos dois duplica chave e para a replicação).
- Coluna que só existe no novo quebra a replicação **da tabela inteira**. Tabela UNLOGGED não publica. Mantenha uma lista única de exclusões e um comando `checar` que acusa diferença de schema.
- Parar os clientes não para o banco: `default_transaction_read_only = on` + `pg_terminate_backend` nas sessões. A sessão que desfaz a trava nasce com `PGOPTIONS='-c default_transaction_read_only=off'`.
- Arquivos: a linha replica, o arquivo não. Copie a lista do que mudou desde a troca.
- Plano para "o novo morreu no período": voltar do antigo aceitando o atraso não replicado, com o tamanho desse atraso medido pelo vigia.
- Ensaio sem custo: dois bancos descartáveis numa rede isolada (ex.: rede docker `--internal`), papéis iguais aos de produção, mesmo dump, escrita contínua durante o ensaio (incluindo uma transação grande e uma migration no meio). Caso real: volta em 8,8 s com 0 diferença. Depois, um ensaio no provedor real (prova TLS, latência e worker gerenciado).

## Validação de dados

Rode a mesma consulta nos dois lados e compare (ex.: com `comparar.py` em modo comando). Na troca, compare com a foto tirada logo depois do congelamento.

```sql
-- 1. contagem exata + última alteração (pega UPDATE perdido que a contagem não vê)
SELECT count(*), max(updated_at) FROM tabela;
-- 2. checksum por faixa de chave inteira (chave uuid: agrupe por abs(hashtext(id::text)) % 100)
SELECT id / 10000 AS faixa, md5(string_agg(t::text, '|' ORDER BY id)) FROM tabela t GROUP BY 1 ORDER BY 1;
-- 3. amostra aleatória estável para comparar linha a linha
SELECT * FROM tabela WHERE abs(hashtext(id::text)) % 1000 = 7 ORDER BY id;
-- 4. sequência à frente do maior id
SELECT last_value, (SELECT max(id) FROM tabela) FROM tabela_id_seq;
```

- `t::text` depende de tipos e formatação iguais (fuso, `extra_float_digits`, collation): confira a config antes, senão o checksum diverge sem dado diferente.
- Também compare: quantidade de políticas, gatilhos, funções e índices; permissões por papel; objetos e bytes por pasta de arquivos (com as exceções conhecidas anotadas).
- Contagem igual não é paridade de dados: contagem + última alteração + checksum por faixa + amostra.
