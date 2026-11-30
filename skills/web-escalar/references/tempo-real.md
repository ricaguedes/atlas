# Tempo real: escolha, arquitetura e armadilhas

Prova: Centrifugo + outbox [ensaiado, carga]; Realtime open-source [ensaiado]; alavancas e porta única [produção].

## Escolha

| Opção | Use quando | Evite quando |
|---|---|---|
| Supabase `postgres_changes` | MVP, poucas telas | muitos assinantes: lê o WAL e roda a RLS **por assinante**, single-threaded |
| Supabase Broadcast from Database | escalar sem trocar de stack | precisa recuperar após queda |
| **Centrifugo** + outbox no Postgres | backend próprio, entrega sob carga, recuperação, 50–120 MB de RAM | HA exige Redis/NATS |
| Pusher/Ably | time sem ops | volume ou dado sensível |
| ElectricSQL | offline-first | presença |
| SSE puro | 1 réplica simples | várias réplicas |

**Padrão:** MVP com Supabase Realtime **já atrás da porta única e com aviso só de IDs** (trocar de motor = 1 arquivo). Ao sair do Supabase ou passar de ~200 conexões por canal: Centrifugo + outbox.

## Antes de trocar: alavancas baratas

- `realtime.list_changes` era **~31% do tempo do banco**: 42 telas com canais próprios (72–78 por atendente), canais sem filtro e "mortos".
- `UPDATE ... WHERE col IS DISTINCT FROM novo`: um job regravando a mesma linha gerava 45% das mudanças.
- Aviso disparando RPC pesada: contagem de não lidas leu 8,4 bilhões de linhas em 22 dias.
- Self-hosted: `poll_interval_ms` 100 → 500 cortou ~80% das chamadas por +0,4 s de atraso.

## Caminho

1. Na migração, **Realtime open-source** na mesma versão (apps só trocam a URL); hub próprio no meio exigiria adaptar 42 arquivos + app nativo.
2. **Porta única no front:** hook `useTopico(topico, handler)`; lint falha se aparecer `.channel(` ou `postgres_changes` fora de `src/lib/realtime/`.
3. Centrifugo atrás da mesma porta, liberado por usuário (chave `realtime_modo`).

## Arquitetura com Centrifugo

```
transação ─► gatilho FOR EACH STATEMENT (só se coluna relevante mudou)
             └► acumula em tabela UNLOGGED; constraint trigger DEFERRED descarrega 1× no COMMIT
                 └► outbox (id, method, payload, partition) + pg_notify por partição
Centrifugo (consumidor de outbox PostgreSQL: LISTEN + varredura 250 ms) ─► publica e apaga na mesma transação
navegador: aba líder (Web Locks) ⇄ WebSocket ⇄ Centrifugo; outras abas por BroadcastChannel
Go: POST /api/rt/token + proxies internos subscribe/refresh/publish → função de permissão no banco
```

- **Aviso só com IDs:** `{v, ts, e:[{t, op, ids[≤100], todos}]}`; >100 IDs ou >4 KB vira `todos:true`; idempotência = id da transação.
- **Handler só invalida cache** (`invalidateQueries`, `refetchType:'active'`) ou busca por ID: cada aba aberta reenviava WhatsApp; "marcar como lido" disparava em qualquer aba.
- Agrupamento: 300 ms após o último aviso, teto 2 s; conversa aberta 0 ms; badges ≤1 busca/s; >20 avisos/s → 3 s; aba escondida marca "sujo".
- Mobile desconecta após 10 s em segundo plano (SharedWorker não existe no Chrome Android: use Web Locks).
- **Canais por namespace:** `banco:` só leitura, histórico 1000/15 min, recuperação forçada; `ao_vivo:` cliente publica via proxy, sem histórico; `presenca:`; `publico:` anônimo com regex fechada; sem namespace = negado. Regra tópico → classe em SQL, Go e TS, testados contra **o mesmo arquivo de exemplos**.
- **Token** do Go com chave **diferente** da do login, curto (10 min equipe, 30 min cliente), canais de servidor já calculados (`banco:u:<uid>`). Descartados: JWT do login no Centrifugo e *connect proxy* (tempestade em reconexão em massa).
- **Subscribe proxy:** função `SECURITY DEFINER` (só o papel do Go) que chama **uma regra que espelha a RLS**, validada em matriz de 1.104 casos. Proxy interno exige segredo e recusa `X-Forwarded-*` (404). Erro de banco = 503; sem permissão = 403.
- **Publish proxy:** lista branca de campos, ≤512 B, **regrava o autor com o uid da conexão**, 2/s.
- **Revogação:** gatilhos em permissões e perfis gravam `disconnect` na outbox: 4100 reconecta e revalida; 4501 terminal.
- Evento sem linha no banco (stream de IA): Go publica direto com `skip_history`. Reconexão: backoff 0,5–20 s, ping 25 s; `recovered:false` → a tela refaz a busca. Na 1ª entrada, aplique só o histórico posterior ao início da busca da tela.
- Fallback ao motor antigo: 401/403 para; 501 cai na hora; 404/405 só após **90 s seguidos** (antes, deploy fazia todos caírem por 30 min).
- Outbox **sempre gravada**. Chave de emergência numa **tabela de 1 linha** (`ALTER DATABASE SET` não afeta pools conectados). Limpeza >1 h, teto 100 mil, alerta se a mais velha passar de 60 s.
- Anônimo: Traefik 100 conexões e 60 novas/min por IP; fora de `publico:` negado sem tocar no banco.
- Engine em memória: deploy **`stop-first`** (2–5 s sem tempo real + uma busca geral). HA = Redis/NATS.

## Medição (banco clonado, 20 gravações/s num canal, Centrifugo 1 CPU/256 MB)

| Cenário | Centrifugo | Supabase broadcast | `postgres_changes` |
|---|---|---|---|
| 50 conexões p50/p95 | 12/81 ms | 8/22 ms | p95 6,4 s |
| 200 conexões | 100%, p95 26–55 ms | p95 529 ms | 47% entregue, p95 48 s |
| 1000 conexões | p95 148–512 ms | p50 1,3–12 s | 3% entregue |
| Queda de rede 30 s (200) | 200/200 recuperados | 0/200 | 0/200 |
| Reinício do motor (1000) | volta p95 5,9 s | ~25 s | — |
| Memória | 36–118 MB | 200–350 MB | — |

A CPU do banco **empatou** com o broadcast: a vantagem é entrega sob carga e recuperação, não custo. ~50 KB por conexão: em 256 MB, `connection_limit` 3000.

## Armadilhas vividas

1. **`NOTIFY` serializa os COMMITs do banco inteiro:** 262–402 gravações/s; com `pg_try_advisory_xact_lock` (1 transação notifica) + varredura de 250 ms, 575–696/s.
2. `recovery_max_publication_limit` (padrão 300) corta a recuperação: suba junto com o histórico.
3. `now()` é o início da transação: a limpeza apagava aviso de transação longa. Use `clock_timestamp()`.
4. `EXCEPTION` em gatilho abre subtransação por linha; >64 subxids deixa o banco todo lento.
5. Descartar aviso pelo `ts` perde atualização; ao mesclar, vence o `updated_at` mais novo; `op=D` remove.
6. "Só do banco" e "cliente publica" no mesmo namespace permite forjar eventos.
7. Nome de variável diferente entre infra e Go → token 501 → front no motor antigo **em silêncio**. Segredo <32 caracteres = ausente.
8. Proxy de WebSocket por `Hijack` no Go não funciona em HTTP/2 (426): rota em HTTP/1.1.
9. `num_partitions` diferente entre Centrifugo e banco deixa linhas sem leitor.
10. Realtime self-hosted: **partida a frio** do slot (1º evento perdido); `OPTIONS` do broadcast REST dava 404 sem CORS; sem healthcheck a tarefa entra na rota antes de ouvir.
