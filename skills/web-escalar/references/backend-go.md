# Backend Go no lugar das edge functions

Stack: Go stdlib `net/http` + `pgx/v5` + `golang-jwt`; sem framework, ORM nem sqlc. Imagem alpine de ~15 MB (`CGO_ENABLED=0`); 2 réplicas de 512 MB atenderam 176 funções + storage + proxy de WebSocket. Grau de prova: armadilhas vividas (produção ou tráfego real); port completo, fila, agenda e portão de efeitos [ensaiado].

## Estrutura

`cmd/api/` (mapa nome → handler, fonte única, listado no `/api/health`) · `db/` · `internal/web/` (kit de handler) · `internal/authz/` · `internal/plataforma/` (fila, agenda, entrada, efeitos) · `internal/dominio/<area>/` + `internal/handlers/<area>/` (HTTP fino) · `internal/storage/` · `pkg/` (terceiros, safefetch, ratelimit) · `deploy/<servico>/` (stack.yml + scripts idempotentes). Uma imagem, vários papéis (`PAPEIS=api,entrada,worker`).

## Compatibilidade com o SDK do Supabase

- `/functions/v1/<nome>`: em `migrados` → Go; senão **reverse proxy para a edge**. Mapa `emProxyDefasadas[nome] = motivo` para edge mudada depois do port; o teste exige **toda função publicada num dos dois mapas**.
- `/rest/v1` e `/auth/v1` por env (`PROXY_REST_URL`, `PROXY_AUTH_URL`): troca sem deploy.
- Armadilhas do proxy:
  - `ReverseProxy` soma os CORS da edge aos do middleware (`Allow-Origin: *, *`): apague `Access-Control-*` da resposta do upstream.
  - `http.DefaultTransport` guarda 2 conexões ociosas por host: `Transport` próprio com `MaxIdleConnsPerHost` ≥ 32.
  - Go chamando o GoTrue pela URL pública: todos com o IP do host, um balde (63 de 165 logins deram 429). Rede interna + `X-Forwarded-For` real.
  - Config obrigatória faltando **impede o servidor de subir** ("cai no Supabase se faltar" grava no banco velho depois da troca).

## Servidor endurecido

- `ReadHeaderTimeout`; **sem** `ReadTimeout/WriteTimeout` globais (upload e WebSocket duram minutos). **Prazo por progresso:** graça inicial + 1 s a cada 8 KiB; vale também no `Close` antes do EOF (o `net/http` descarta até 256 KiB depois do handler sem prazo).
- **Limite de corpo por rota:** padrão 2 MiB, maior só onde há arquivo (com 72 MiB em todas, 5 POSTs anônimos derrubavam uma réplica de 512 MB). Orçamento global para corpos (ex.: 64 MiB por réplica) com fatia separada para anônimos.
- **`GOMEMLIMIT` = 80% do limite do container** (lido do cgroup), senão OOM.
- **Desligamento:** no SIGTERM, `/api/health` vira 503 e o servidor **segue atendendo ~15 s** (Traefik tirar da rota), espera os jobs pegos, depois `Shutdown`. `stop_grace_period` > soma dos prazos.
- `/api/health` **não olha o banco** (banco fora derrubaria todas as réplicas). `/api/ready`: banco, worker vivo e **segredos da env iguais aos do banco** (cache 5 s).
- Banco fora na subida: pool sem ping e suba completo, senão a réplica fica "saudável" sem worker.
- 400 **antes** de qualquer efeito; 429 com `Retry-After`; segredo no log só como "igual/diferente/ausente".

## Auth e "agir como o usuário"

- JWT HS256 com o **mesmo segredo** do GoTrue/PostgREST; `WithValidMethods` só HMAC; **recuse segredo vazio**.
- Chamador interno (gatilho/cron): cabeçalho secreto comparado em **tempo constante** (vazio nunca casa). Anon key é pública: conta como anônimo.
- Papel do Go = membro de `anon`/`authenticated`/`service_role` **sem herança, só com SET**. Para valer RLS: `SET LOCAL ROLE authenticated` + `set_config('request.jwt.claims', ..., true)` na transação.
- `authz` roda a **mesma SQL** do banco (`is_staff()`), fechada na falha.
- Desativar = banir no GoTrue **e** encerrar sessões; `is_staff()` olha `is_active` (token válido de desativado continuava equipe).
- Gatilho `on_auth_user_created` que cria perfil para todo usuário transformou clientes em equipe: filtre o tipo.
- OTP próprio: só HMAC do contato e do código, uso único, validade curta, anula no 5º erro, limite por IP, IP+contato e dispositivo (nunca só pela conta da vítima).

## Banco com pgx

- `DB_POOL_MAX_CONNS` (padrão 15, mín. 2); o padrão `max(4, NumCPU)` deu 4 conexões em 1–2 vCPU, uma presa no LISTEN.
- Conta de conexões escrita (≤ ~75% de `max_connections`, +1 réplica no `start-first`); `application_name=api@<host>`.
- **LISTEN em conexão avulsa, fora do pool** (pooler em modo transação não suporta).
- `SET LOCAL TimeZone 'UTC'` na transação (fuso local mudava o dia de ~150 funções).
- Papel da API: `NOSUPERUSER`, `statement_timeout 120s`, `idle_in_transaction_session_timeout 60s`, `CONNECTION LIMIT`.

## Fila, agenda e webhooks (no lugar de pg_net, pg_cron e automações)

**Etapa 1, compatível:** `net.http_post` com a mesma assinatura gravando em `pending_webhooks` + `pg_notify`; worker Go envia.
- Vagas fixas (ex.: 8): uma goroutine por NOTIFY numa rajada esgotou o pool; a varredura pega o `pending` (e NOTIFY perdido em deploy). 1 tentativa; expira em 1 h; vigia devolve linha presa em `processing`.

**Etapa 2, plataforma própria** — 4 tipos: Entrada → inbox; Tarefa (fila); Agenda (cron → tarefa); Ação síncrona.
- Fila no Postgres, sem Redis: `UNIQUE(topico, chave)`, `grupo` (serializa por contato), lease com `FOR UPDATE SKIP LOCKED` em transação curta, handler **fora** da transação, renovação de lease, **geração** como cerca contra réplica que perdeu o lease, ceifador, `morto` (com alerta) e `incerto`.
- Desfecho tipado: `Repetir(depois)`, `Definitivo`, `Incerto`, `Pular`. Avisos 5× (1/5/15/60/240 min); dinheiro e nota 1× + alerta.
- Efeito `idempotente`, `consultável` ou `cego`; timeout depois de enviar efeito cego = `incerto`. Grave `chamado_em` **antes** do POST.
- Pista separada para tarefa lenta (imagem por IA prendeu vaga 12 min).
- Agenda sem líder: `pg_try_advisory_xact_lock` + `UNIQUE cron:<nome>:<horário>`; horário perdido há >1 h não dispara; liga/desliga pelo painel. `pg_cron` é UTC.
- Entrada: assinatura (segredo atual **e** anterior), corpo **exato** em inbox `UNIQUE(fonte, chave)` + enfileira na mesma transação, só então 200. Banco fora: spool em disco com fsync ou 503. Assinatura ruim: 401 sem gravar + contador. Fontes ligadas por env (padrão: nenhuma).
- Vigia de batimento **fora** da fila.

## Portão de efeitos externos

Todo efeito (mensagem, e-mail, push, pagamento, nota, frete, IA paga) passa por um portão no `http.Transport`. `EFEITOS_MODO=teste` é o padrão; `vivo` só se `EFEITOS_BANCO_VIVO` bater com host/porta/banco da `DATABASE_URL` (funções contra a cópia mandavam WhatsApp, cobrança e nota **reais**). Modo sombra: método na `migrar`.

## SSRF e rate limit

- Na VPS o `fetch` sai de dentro da rede interna. `safefetch`: só http/https, 80/443, sem credencial na URL, **IP conferido na conexão** (`Dialer.Control`, depois do DNS) contra loopback, privadas, link-local, CGNAT, metadata e IPv6 com IPv4 embutido; cada redirect revalidado (máx. 3); sem proxy de ambiente; teto de bytes.
- Rate limit no Postgres (`consume_rate_limit(chave, max, janela)`): sensível 20/min, auth 120, mensagens 60, webhook 300, interno 600.
- IP real: só o que o **seu** proxy sobrescreve (`X-Real-Ip` do Traefik); `CF-Connecting-IP` sem Cloudflare na frente é forjável.

## Segurança no banco (PostgREST e Go)

- RPC sensível = wrapper com guard (`RAISE ... ERRCODE '42501'`) + `<fn>_impl`. Edite sempre o `_impl` (`CREATE OR REPLACE` no wrapper apaga o guard); o wrapper repete os `DEFAULT` (senão 42883).
- Anon por lista branca: o Postgres dá `EXECUTE` a `PUBLIC` em toda função nova. Tabela de liberadas + função que revoga o resto + gabarito por grep das páginas públicas; teste falha se faltar ou sobrar.
- Página pública com dado privado: `SECURITY DEFINER` com só as colunas necessárias, nunca `anon USING (true)`.
- `(select auth.uid())` na policy: −20 a −50% de CPU em telas grandes.

## Port e paridade

Método e teste dourado: `<skills>/migrar/references/paridade.md`. Específico daqui:
- 3 tempos: proxy de transição → **port fiel** (até um mini-emulador de `!x`, `JSON.parse`, ordem de chaves, para resposta byte a byte; comportamento herdado estranho fica até o dono decidir) → reescrita tipada travada por teste dourado.
- Dourado com `httptest` como fornecedores falsos; `CONTRATO_ATUALIZAR=1` só roda no código antigo.
- Hash da fonte: cada função portada guarda o SHA-256 da edge (pasta + imports recursivos); mudou, o `go test` falha. Raiz vazia ou função fora dos mapas = FALHA.
- A tradução literal deu ~124 mil linhas (meta idiomática 60–70 mil): aceite, trocar sem bug vem antes.

## Testes que pagaram o custo

- PGlite (Postgres em WASM) por ponte Node: pgx real sem Docker. **Sem PGlite os testes pulam e saem "ok"**: conte `--- SKIP`, exija `--- PASS` de banco; no CI, ausência = falha.
- Migrations aplicadas 2× e na ordem do deploy.
- CI: `go test -race`, `govulncheck ./...`, `golangci-lint` com `gosec`. `ctx` do handler até banco e terceiro (`context.WithoutCancel` para o que sobrevive à requisição); `defer rows.Close()` logo após a consulta.
- RLS com `SET ROLE authenticated` + claims, esperando `42501` ou 0 linhas; matriz papel × recurso × ação; mutação (um GRANT ao anon de propósito tem de falhar).
