# Dados: schema sem parar, ida, volta e validação

## Expand-contract

Regra: **as versões N e N+1 do código funcionam com o schema do momento.** Expandir (estrutura nova ao lado, nullable, sem default volátil) → migrar (escrita dupla na mesma transação ou gatilho, backfill, leitura comparada, troca da leitura pela chave) → contrair **depois da janela de volta**.

| mudança | como |
|---|---|
| renomear coluna / trocar tipo | coluna nova + escrita dupla + backfill + leitura nova + remover a antiga (nunca `RENAME`) |
| NOT NULL em tabela grande | `CHECK (col IS NOT NULL) NOT VALID` → `VALIDATE CONSTRAINT` → `SET NOT NULL` |
| chave estrangeira | `ADD CONSTRAINT ... NOT VALID` → `VALIDATE CONSTRAINT` em outro passo |
| índice | `CREATE INDEX CONCURRENTLY` (fora de transação; se falhar, apague o inválido e refaça) |
| separar tabela | tabela nova + escrita dupla + backfill + views para quem lê a antiga |
| renomear tabela com replicação ativa | o código fala com views 1:1; a troca física vem depois, lote por lote (renomear quebra a replicação por nome) |

- `SET lock_timeout = '3s'` antes de DDL em tabela movimentada, com retry (DDL esperando lock trava todos atrás).
- Backfill em lotes de 1 a 10 mil linhas, com pausa, retomável por faixa de chave.

## Migrations

- Numeradas (`NNNN_descricao.sql`), tabela de controle, **nunca** editar uma aplicada.
- Idempotentes sem DROP (`IF NOT EXISTS`, `CREATE OR REPLACE`, bloco `DO` que testa o catálogo). No teste, aplique todas **duas vezes**, na ordem real do deploy.
- Reescreveu objeto que existe na origem: cabeçalho `-- base: <objeto> <md5>` do corpo em produção; se a produção mudou, recusa.
- O que depende dos dados do dia da troca leva `-- troca: depois do restore`.
- Frentes em paralelo escrevem `novo_<nome>.sql`; o número sai no merge.

## Ida

| técnica | quando | custo |
|---|---|---|
| congelar → dump → restaurar | cabe no teto da janela (medido em ensaio) | minutos de escrita parada; o mais ensaiável |
| replicação lógica / CDC | dump passaria de ~10 min | DDL na origem dias antes, dono das tabelas, WAL retido, sequências e DDL à parte |
| escrita dupla | sem acesso ao log | não atômica: uma fonte é a verdade + job que reconcilia; prefira outbox |

Referência: 1,7 GB → dump 12 s local (40–100 s pela rede), restore 122 s, escrita parada 5–7 min. Ganhar 4–5 min com replicação não pagou a complexidade.

**Restore sem surpresa:**
- Em banco **novo** (abortar continua barato). Ordem: dados → reescritas em massa (ex.: host de URLs) → índices, FKs e gatilhos → `ANALYZE`. Reescrever antes dos índices: 23 s × 107 s. O restore não traz estatísticas (198 de 317 tabelas sem nenhuma).
- O dump leva a trava de escrita da origem (gatilhos e REVOKE): restaure por lista (`pg_restore -L`) sem eles e devolva as permissões no destino.
- Config que o padrão não traz (fuso, collation ICU × libc, `jit`, timeouts por papel, proteção contra DELETE sem filtro, extensões, pools), versionada num arquivo.
- Papéis, grants e políticas **lidos da origem** e comparados a cada atualização da cópia.
- Recurso que só existe na origem (HTTP de dentro do banco, cofre, agendador): substituto com **a mesma assinatura** gravando numa fila; fora da produção a entrega fica retida; agendamentos entram desligados.

**Arquivos:** `copy`, nunca `sync`, depois que o destino recebe uploads; incrementais + delta final. URLs absolutas gravadas (colunas, funções, automações, constantes, apps publicados): reescreva no restore e siga servindo os links antigos. Miniatura que o provedor fazia sozinho precisa de substituto.

## Volta: replicação lógica reversa (novo → antigo)

O antigo vira **assinante** do novo (passos da volta: `troca-e-volta.md`).

- Slot criado **na conversão, antes de religar os serviços**; assinatura com `copy_data = false`.
- Assinante sem superusuário (provedor gerenciado): `run_as_owner = true`, senão tabelas de outro dono falham em loop.
- O worker grava com `session_replication_role = replica` (gatilhos do antigo não disparam); não crie gatilho `ENABLE ALWAYS/REPLICA` no período.
- **Sequências não replicam:** `setval` no maior dos dois lados + margem.
- **DDL não replica:** toda migration nos dois lados no mesmo trabalho; ADD/CREATE primeiro no antigo, DROP primeiro no novo; RENAME e troca de tipo proibidos; dados só no novo (nos dois duplica chave e para a replicação).
- Coluna que só existe no novo quebra a replicação **da tabela inteira**; UNLOGGED não publica. Lista única de exclusões + comando `checar` de diferença de schema.
- Parar a escrita: `default_transaction_read_only = on` + `pg_terminate_backend`; a sessão que destrava nasce com `PGOPTIONS='-c default_transaction_read_only=off'`.
- Arquivos: a linha replica, o arquivo não; copie o que mudou desde a troca.
- Ensaio: dois bancos descartáveis em rede docker `--internal`, papéis de produção, escrita contínua com uma transação grande e uma migration no meio. Caso real: volta em 8,8 s, 0 diferença. Depois, um no provedor real (TLS, latência, worker).

## Validação

Mesma consulta nos dois lados (`comparar.py` em modo comando); na troca, contra a foto do congelamento.

```sql
-- 1. contagem exata + última alteração (pega UPDATE perdido)
SELECT count(*), max(updated_at) FROM tabela;
-- 2. checksum por faixa de chave inteira (uuid: agrupe por abs(hashtext(id::text)) % 100)
SELECT id / 10000 AS faixa, md5(string_agg(t::text, '|' ORDER BY id)) FROM tabela t GROUP BY 1 ORDER BY 1;
-- 3. amostra estável
SELECT * FROM tabela WHERE abs(hashtext(id::text)) % 1000 = 7 ORDER BY id;
-- 4. sequência à frente do maior id
SELECT last_value, (SELECT max(id) FROM tabela) FROM tabela_id_seq;
```

- `t::text` depende de fuso, `extra_float_digits` e collation iguais, senão o checksum diverge sem dado diferente.
- Compare também políticas, gatilhos, funções, índices, permissões por papel e objetos/bytes por pasta. Contagem sozinha não é paridade.
