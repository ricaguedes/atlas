# Tempo real: escolha, arquitetura e armadilhas

Leia quando for escolher o motor de tempo real, quando o tempo real pesar no banco ou atrasar, ou ao sair do Supabase Realtime. Grau de prova: Centrifugo + outbox [ensaiado, teste de carga]; Realtime open-source na VPS [ensaiado]; alavancas baratas e porta única [produção].

## Escolha

| Opção | Use quando | Evite quando |
|---|---|---|
| Supabase `postgres_changes` | MVP, poucas telas e usuários | muitos assinantes ou gravações: lê o WAL e roda a RLS **por assinante**, single-threaded |
| Supabase Broadcast from Database | quer escalar sem trocar de stack | precisa de recuperação após queda (sem histórico) ou self-host leve |
| **Centrifugo** (OSS, Go) + outbox no Postgres | backend próprio, entrega sob carga, recuperação, auth no seu servidor, muitos canais por usuário, 50–120 MB de RAM | não quer operar mais uma peça; HA exige Redis/NATS |
| Soketi (protocolo Pusher) | já usa clientes Pusher/Echo | projeto novo: manutenção esparsa, sem outbox nem recuperação |
| Pusher / Ably | time sem ops | volume alto (custo), dado não pode sair |
| ElectricSQL | local-first/offline, listas idênticas ao banco | eventos efêmeros, presença, "digitando", regra de acesso por linha complexa |
| SSE puro (Go + LISTEN) | 1 réplica, poucos tópicos, notificação simples | várias réplicas, presença, cliente publicando: vira reescrever o Centrifugo |

**Padrão:** MVP com Supabase Realtime **já atrás da porta única e com aviso só de IDs** (trocar de motor = 1 arquivo). Ao sair do Supabase ou passar de ~200 conexões por canal: Centrifugo + outbox.

## Antes de trocar: alavancas baratas (medidas)

- `realtime.list_changes` foi o **item nº 1 do banco (~31% do tempo)**; 42 telas abriam canais próprios (72–78 canais por atendente), havia canais sem filtro e "mortos" (tabela fora da publicação).
- Não regrave linha sem mudança: `UPDATE ... WHERE col IS DISTINCT FROM novo`. Um job regravando a mesma linha gerava 45% das mudanças publicadas.
- Aviso disparando RPC pesada: contagem de não lidas varrendo o histórico leu 8,4 bilhões de linhas em 22 dias.
- Realtime self-hosted: `poll_interval_ms` 100 → 500 cortou ~80% das chamadas de `list_changes` por +0,4 s de atraso.
- Publicação só com as tabelas que as telas usam; catálogo de tópicos com teste.

## Caminho que funcionou

1. MVP: `postgres_changes` direto nas telas.
2. Migração: **Realtime open-source do Supabase** na VPS, mesma versão e protocolo. Os apps funcionam sem mudar uma linha, só a URL. Hub próprio no meio da migração exigiria adaptar 42 arquivos + app nativo e reimplementar RLS, broadcast e presença: não faça.
3. **Porta única no front:** um hook `useTopico(topico, handler)`; nenhuma tela abre canal. Teste de lint falha se aparecer `.channel(` ou `postgres_changes` fora de `src/lib/realtime/`.
4. Centrifugo atrás da mesma porta, liberado por usuário (chave `realtime_modo`).

## Arquitetura com Centrifugo

```
transação ─► gatilho FOR EACH STATEMENT (só se coluna relevante mudou)
             └► acumula em tabela UNLOGGED; constraint trigger DEFERRED descarrega 1× no COMMIT
                 └► outbox (id, method, payload, partition) + pg_notify por partição
Centrifugo (consumidor de outbox PostgreSQL: LISTEN + varredura 250 ms) ─► publica e apaga na mesma transação
navegador: aba líder (Web Locks) ⇄ WebSocket ⇄ Centrifugo; outras abas por BroadcastChannel
Go: POST /api/rt/token + proxies internos subscribe/refresh/publish → função de permissão no banco
```

- **Aviso leva só IDs:** `{v, ts, e:[{t: tópico, op, ids[≤100], todos}]}`; >100 IDs ou >4 KB vira `todos:true`. Chave de idempotência = id da transação.
- **Handler só invalida cache** (`invalidateQueries` com `refetchType:'active'`) ou busca por ID e mescla. Nunca grava, envia ou chama função: cada aba aberta reenviava WhatsApp; "marcar como lido" (que manda recibo) disparava em qualquer aba.
- Agrupamento: 300 ms após o último aviso, teto 2 s; conversa aberta 0 ms; badges ≤1 busca/s; >20 avisos/s → janela 3 s; aba escondida marca "sujo" e não busca.
- Uma conexão por navegador (Web Locks + BroadcastChannel; SharedWorker não existe no Chrome Android). Mobile desconecta após 10 s em segundo plano.
- **Canais por classe** (namespace = prefixo antes de `:`): `banco:` só leitura, histórico 1000/15 min, recuperação forçada; `ao_vivo:` cliente publica via publish proxy, sem histórico; `presenca:`; `publico:` anônimo com regex fechada. Sem namespace = negado. A regra tópico → classe existe em SQL, Go e TS, testados contra **o mesmo arquivo de exemplos**.
- **Token** emitido pelo Go com chave **diferente** da do login, curto (10 min equipe, 30 min cliente), com canais de servidor já calculados (`banco:u:<uid>`) e `info` para presença. Descartados: validar o JWT do login no Centrifugo e o *connect proxy* (tempestade de chamadas em reconexão em massa).
- **Subscribe proxy:** Go → função `SECURITY DEFINER` (só o papel do Go executa) que injeta claims e chama **uma regra que espelha a RLS**, validada contra matriz de 1.104 casos. Proxy interno exige cabeçalho secreto e recusa pedido vindo do proxy público (`X-Forwarded-*` → 404). Erro de banco = 503 (fechado, o Centrifugo tenta de novo); sem permissão = 403.
- **Publish proxy:** lista branca de campos, ≤512 B, **regrava o autor com o uid da conexão** (impede forjar "digitando"), 2/s.
- **Revogação:** gatilhos em permissões e perfis gravam `disconnect` na outbox (vale após o COMMIT): 4100 reconecta e revalida; 4501 terminal.
- Evento sem linha no banco (stream de IA, progresso): Go publica direto na API com `skip_history`. Tem linha no banco → outbox na mesma transação.
- Reconexão: backoff 0,5–20 s, ping 25 s. `recovered:true` entrega os perdidos; `false` → a tela refaz a busca. Na 1ª entrada, aplique só o histórico posterior ao início da busca da tela.
- Fallback para o motor antigo: 401/403 para; 501 cai na hora; 404/405 só depois de **90 s seguidos** (deploy deixa o proxy sem o serviço por segundos; antes todos caíam por 30 min).
- Outbox **sempre gravada**, mesmo com todos no motor antigo. Chave de emergência numa **tabela de 1 linha** (`ALTER DATABASE SET` não afeta pools já conectados). Limpeza >1 h e teto de 100 mil; alerta se a mais velha passar de 60 s.
- Anônimo: no Traefik 100 conexões abertas e 60 novas/min por IP; `connection_limit` global do nó; anônimo fora de `publico:` negado sem tocar no banco.
- Engine em memória: deploy **`stop-first`** (dois nós dividiriam os clientes); custa 2–5 s sem tempo real + uma busca geral. HA = engine Redis/NATS.

## Medição lado a lado (mesmo banco clonado, 20 gravações/s num canal, Centrifugo com 1 CPU/256 MB)

| Cenário | Centrifugo | Supabase broadcast | `postgres_changes` |
|---|---|---|---|
| 50 conexões p50/p95 | 12/81 ms | 8/22 ms | p95 6,4 s |
| 200 conexões | 100%, p95 26–55 ms | p95 529 ms | 47% entregue, p95 48 s |
| 1000 conexões | p95 148–512 ms | p50 1,3–12 s | 3% entregue |
| Queda de rede 30 s (200) | 200/200 recuperados | 0/200 | 0/200 |
| Reinício do motor (1000) | volta p95 5,9 s | ~25 s | — |
| Memória | 36–118 MB | 200–350 MB | — |

Honestidade: rajada de 200 conexões entregou 89–91% (provável CPU do cliente de teste) e a **CPU do banco empatou** com o broadcast. A vantagem é entrega sob carga e recuperação após queda, não custo. ~50 KB por conexão: em 256 MB, `connection_limit` 3000, não 5000.

## Armadilhas vividas

1. **`NOTIFY` serializa os COMMITs do banco inteiro.** NOTIFY em todo COMMIT limitou a 262–402 gravações/s; com `pg_try_advisory_xact_lock` (só 1 transação notifica) + varredura de 250 ms subiu para 575–696/s.
2. `recovery_max_publication_limit` (padrão 300) corta a recuperação mesmo com histórico maior: suba junto.
3. `now()` é o início da transação: transação longa nascia "velha" e a limpeza apagava. Use `clock_timestamp()`.
4. Bloco `EXCEPTION` em gatilho abre subtransação por linha; >64 subxids num laço deixa o banco todo lento.
5. Descartar aviso pelo `ts` perde atualização (o `ts` é anterior ao COMMIT). Ao mesclar, vence o `updated_at` mais novo; `op=D` remove do cache.
6. Tópico "só do banco" e "cliente publica" no mesmo namespace permite forjar eventos.
7. Nome de variável diferente entre script de infra e Go → token 501 → front no motor antigo **em silêncio**. Segredo com menos de 32 caracteres = ausente.
8. Proxy de WebSocket por `Hijack` no Go não funciona em HTTP/2 (426): rota em HTTP/1.1.
9. `num_partitions` diferente entre Centrifugo e banco deixa linhas que ninguém lê (o alerta de idade pega).
10. Realtime self-hosted: **partida a frio** do slot após tempo parado (1º evento perdido; rode o teste 2×); preflight `OPTIONS` do broadcast REST dava 404 sem CORS (resolva no proxy); sem healthcheck a tarefa nova entra na rota antes de ouvir.
