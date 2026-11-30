# Backend Go no lugar das edge functions

Leia quando for criar a API própria ou portar edge functions. Stack: Go stdlib `net/http` + `pgx/v5` + `golang-jwt`; sem framework, sem ORM, sem sqlc. Grau de prova: as armadilhas citadas foram vividas (produção ou teste com tráfego real); port completo, fila própria, agenda e portão de efeitos [ensaiado].

## Por que Go (motivos que pesaram)

- Binário único, imagem alpine de ~15 MB (`CGO_ENABLED=0`), sobe em milissegundos: rolling update rápido.
- 2 réplicas de 512 MB atenderam 176 funções + storage + proxy de WebSocket.
- O backend real é esperar terceiros, filas e `LISTEN/NOTIFY`: goroutine barata.
- Poucas dependências (pgx, golang-jwt, SDK S3, `x/crypto`, `x/text`): pouca superfície de supply chain.
- Mesmo ecossistema de Traefik, Centrifugo e GoTrue.

## Estrutura

```
cmd/api/            main.go (mapa nome → handler), server.go (timeouts, limites, desligamento), pronto.go
db/pool.go          pgxpool por env + conexão AVULSA para LISTEN
internal/web/       kit de handler: LerJSON, JSON/Falha500, Corpo, IgualSeguro, CORS, Usuario, TxUTC, Cliente
internal/authz/     "é da equipe ativa?", "tem permissão X?" = mesma SQL do banco
internal/plataforma/ fila, agenda, entrada (webhooks), saude, efeitos
internal/dominio/<area>/  regra por assunto      internal/handlers/<area>/  HTTP fino
internal/storage/   /storage/v1 sobre S3       internal/testpg/  Postgres de teste
pkg/                clientes de terceiros, safefetch, ratelimit
deploy/<servico>/   stack.yml + README + scripts idempotentes com modo só leitura
```

- **Uma imagem, vários papéis** (`PAPEIS=api,entrada,worker`): tudo num processo em dev; réplicas separadas em produção.
- O mapa `nome → handler` é a fonte única e aparece no `/api/health` (lista do que está migrado).

## Compatibilidade com o SDK do Supabase (o que permite migrar sem parar)

- `/functions/v1/<nome>`: está em `migrados` → Go; senão **reverse proxy para a edge antiga**. Volta de uma função = tirar 1 linha.
- Segundo mapa `emProxyDefasadas[nome] = motivo` para função cuja edge mudou depois do port. O teste exige que **toda função publicada esteja num dos dois mapas**.
- `/rest/v1` e `/auth/v1` por env (`PROXY_REST_URL`, `PROXY_AUTH_URL`): troca sem deploy.
- Armadilhas do proxy:
  - `ReverseProxy` soma os CORS da edge aos do middleware (`Allow-Origin: *, *`, navegador recusa): apague `Access-Control-*` da resposta do upstream.
  - `http.DefaultTransport` guarda 2 conexões ociosas por host: use `Transport` próprio com `MaxIdleConnsPerHost` ≥ 32.
  - Go chamando o GoTrue pela URL pública: todos com o IP do host, um balde só (63 de 165 logins deram 429). Rede interna + `X-Forwarded-For` real.
  - Função desconhecida = 404; config obrigatória faltando **impede o servidor de subir** ("cai no Supabase se faltar" grava no banco velho depois da troca).

## Servidor endurecido

- `ReadHeaderTimeout` contra slowloris; **sem** `ReadTimeout/WriteTimeout` globais (upload, download e WebSocket duram minutos). Use **prazo por progresso**: graça inicial + 1 s a cada 8 KiB (celular fraco passa, 1 byte/s cai). O prazo tem de valer também no `Close` antes do EOF: o `net/http` descarta até 256 KiB depois do handler sem prazo.
- **Limite de corpo por rota:** padrão 2 MiB, maior só onde há arquivo. Com 72 MiB para todas, 5 POSTs anônimos derrubavam uma réplica de 512 MB.
- **Orçamento global de memória para corpos** (ex.: 64 MiB por réplica) com fatia separada para anônimos.
- **`GOMEMLIMIT` = 80% do limite do container** (lido do cgroup); sem isso o kernel mata por OOM.
- **Desligamento gracioso:** no SIGTERM, `/api/health` vira 503 e o servidor **continua atendendo ~15 s** (Traefik tirar da rota), espera os jobs pegos e só então `Shutdown`. `stop_grace_period` > soma dos prazos. WebSocket não entra na espera.
- `/api/health` **não olha o banco** (banco fora derrubaria todas as réplicas pelo healthcheck). `/api/ready` confere banco, worker vivo e **segredos da env iguais aos do banco** (cache 5 s).
- Banco fora na subida: crie o pool sem ping (pgx reconecta) e suba completo; senão a réplica fica "saudável" sem worker para sempre.
- Erros: `{error}` com status certo; 400 de formato **antes** de qualquer efeito; 429 com `Retry-After`; 503 se dependência fora; nunca 200 com erro dentro. Log por rota com status e duração; segredo só como "igual/diferente/ausente".

## Auth e "agir como o usuário"

- JWT HS256 com o **mesmo segredo** do GoTrue/PostgREST. `WithValidMethods` só HMAC; **recuse segredo vazio** (token assinado com chave vazia passaria).
- Três chamadores: usuário (`authenticated` + `sub`), sistema (`service_role`) e interno (gatilho/cron) com cabeçalho secreto comparado em **tempo constante** (string vazia nunca casa).
- A anon key é pública (está no bundle): com ela, a chamada é anônima para limites e orçamento.
- Papel do Go no banco = membro de `anon`/`authenticated`/`service_role` **sem herança, só com SET** (como o `authenticator`). Para valer RLS: `SET LOCAL ROLE authenticated` + `set_config('request.jwt.claims', ..., true)` na transação.
- `authz` executa a **mesma SQL** das funções do banco (`is_staff()`), **fechada na falha** (erro = "não").
- Revogação: desativar = banir no GoTrue **e** encerrar sessões; `is_staff()` olha `is_active` (token válido de desativado continuava equipe).
- Gatilho `on_auth_user_created` que cria perfil para todo usuário transformou clientes em equipe: filtre o tipo.
- OTP próprio: guarde só HMAC do contato e do código, uso único, validade curta, anula no 5º erro, limite por IP, IP+contato e dispositivo (nunca só pela conta da vítima), fechado na falha.

## Banco com pgx

- Pool por env (`DB_POOL_MAX_CONNS`, padrão 15, mín. 2). O padrão `max(4, NumCPU)` deu 4 conexões em 1–2 vCPU, uma presa no LISTEN.
- **Conta escrita:** réplicas × pool (+1 réplica no rolling `start-first`) + PostgREST + GoTrue + tempo real + cron + painel + backups ≤ ~75% de `max_connections`. `application_name=api@<host>` para medir no `pg_stat_activity`.
- **LISTEN numa conexão avulsa, fora do pool.** Pooler em modo transação não suporta LISTEN.
- `SET LOCAL TimeZone 'UTC'` na transação (fuso local mudava o dia de ~150 funções com `current_date`).
- Papel próprio da API: `NOSUPERUSER`, `statement_timeout 120s`, `idle_in_transaction_session_timeout 60s`, `CONNECTION LIMIT`.
- Útil na migração: `Linhas[T]` com `SELECT to_jsonb(t.*)` decodificado em `[]T` (tolera coluna que só existe numa base).

## Fila, agenda, entrada de webhooks (no lugar de pg_net, pg_cron e automações)

**Etapa 1, compatível:** crie no banco novo `net.http_post` **com a mesma assinatura** gravando em `pending_webhooks` + `pg_notify`; um worker Go envia. Nenhuma função muda.
- Vagas fixas (ex.: 8). Uma goroutine por NOTIFY numa rajada esgotou o pool. Fila cheia fica `pending` e a varredura pega (NOTIFY perdido em deploy também).
- 1 tentativa por padrão (como o `pg_net`); aviso velho expira em 1 h; vigia devolve linha presa em `processing`; `recover` por envio.
- Worker sobe depois do listener HTTP; no SIGTERM para de pegar e termina o que pegou.

**Etapa 2, plataforma própria** — 4 tipos de trabalho, sem exceção: Entrada → inbox; Tarefa (fila); Agenda (cron → tarefa); Ação síncrona (handler fino).
- Fila no Postgres, sem Redis: `UNIQUE(topico, chave)` (idempotência), `grupo` (serializa por contato), lease com `FOR UPDATE SKIP LOCKED` em transação curta, handler **fora** da transação, renovação de lease, **geração** como cerca contra réplica que perdeu o lease, ceifador, `morto` (com alerta) e `incerto`.
- Enfileirar **na mesma transação do fato** (outbox).
- Desfecho tipado: `Repetir(depois)`, `Definitivo`, `Incerto`, `Pular`. Política por tópico: avisos 5× (1/5/15/60/240 min); dinheiro e nota 1× + alerta.
- Classe do efeito: `idempotente`, `consultável`, `cego`. Timeout depois de enviar efeito cego = `incerto` para humano. Grave `chamado_em` **antes** do POST.
- Pistas separadas para tarefa lenta (imagem por IA ocupou vaga 12 min e o atendimento esperou).
- Agenda sem líder: cada réplica tenta com `pg_try_advisory_xact_lock`; `UNIQUE cron:<nome>:<horário>` é a 2ª garantia; horário perdido há >1 h não dispara; ligar/desligar e horário vêm do painel. Expressões do `pg_cron` são UTC.
- Entrada: confere assinatura (segredo atual **e** anterior), grava o corpo **exato** em inbox `UNIQUE(fonte, chave)` e enfileira na mesma transação; só então 200. Banco fora: spool em disco com fsync ou 503. Assinatura ruim: 401 sem gravar + contador. Fontes ligadas por env (padrão: nenhuma).
- Vigia de batimento **fora** da fila: fila parada não alerta a si mesma.

## Portão de efeitos externos

- Todo efeito (mensagem, e-mail, push, pagamento, nota, frete, IA paga, anúncios) passa por um portão no `http.Transport`. `EFEITOS_MODO=teste` é o padrão; `vivo` só se `EFEITOS_BANCO_VIVO` bater com host/porta/banco da `DATABASE_URL`. Cópia do banco com `vivo` esquecido continua em teste.
- Por quê: funções Go contra a cópia mandavam WhatsApp, e-mail, cobrança e nota **reais**.
- Modo sombra para portar automação: roda ao lado sem enviar, lê produção com `default_transaction_read_only` (teste provando que INSERT falha), tira a foto do que enviaria **antes** do horário e compara com o que o antigo enviou. Portão: 7 dias verdes **com envio**; "0 × 0" é `SEM PROVA`.

## URL vinda do usuário (SSRF) e rate limit

- Na VPS o `fetch` sai de dentro da rede interna (banco, painel, Redis, gateway do Docker). `safefetch`: só http/https, portas 80/443, sem credencial na URL, **IP conferido na conexão** (`Dialer.Control`, depois do DNS) contra loopback, privadas, link-local, CGNAT, metadata e IPv6 que embute IPv4; cada redirect revalidado (máx. 3); sem proxy de ambiente; teto de bytes.
- Rate limit no Postgres (`consume_rate_limit(chave, max, janela)` por função+IP): sensível 20/min, auth 120, mensagens 60, webhook 300, interno 600. Compartilhado entre réplicas, sem Redis.
- Conforto falha aberta; **segurança falha fechada** (OTP, login, saque).
- IP real: só o cabeçalho que o **seu** proxy sobrescreve (`X-Real-Ip` do Traefik). `CF-Connecting-IP` sem a Cloudflare na frente é forjável.

## Segurança no banco (vale para PostgREST e Go)

- RPC sensível = wrapper com guard (`RAISE ... ERRCODE '42501'`) + `<fn>_impl`. Edite sempre o `_impl` (`CREATE OR REPLACE` no wrapper apaga o guard); o wrapper repete os `DEFAULT` (senão 42883).
- Anon por lista branca: Postgres dá `EXECUTE` a `PUBLIC` em toda função nova. Tabela de liberadas + função que revoga o resto + gabarito gerado por grep das páginas públicas; teste falha se faltar ou sobrar.
- Página pública com dado privado: função `SECURITY DEFINER` que devolve só as colunas necessárias, nunca policy `anon USING (true)`.
- `(select auth.uid())` na policy, não `auth.uid()`: −20 a −50% de CPU em telas grandes.
- Deploy de edge em lote mudou `verify_jwt` de 40 funções: declare a flag de **todas** e compare antes/depois.
- Migration em produção: `CREATE INDEX CONCURRENTLY`, `SET lock_timeout = '5s'`, índice em toda FK e coluna de policy; `EXPLAIN (ANALYZE, BUFFERS)` antes de criar índice; paginação por chave.

## Port e paridade (3 tempos)

1. **Proxy de transição:** tudo passa pelo Go.
2. **Port fiel:** tradução linha a linha (até um mini-emulador de `!x`, `JSON.parse`, ordem de chaves) para resposta byte a byte igual. Comportamento herdado estranho (login derrubando o outro aparelho) fica; corrige depois, com decisão do dono.
3. **Reescrita tipada:** struct na entrada, SQL direto, contrato travado por **teste dourado**.

- **Teste dourado:** grava status, content-type, CORS e corpo; as chamadas que os fornecedores falsos (`httptest`) receberam; o estado final das tabelas. Normaliza uuid (`<uuid:N>`), horário e chaves de idempotência. `CONTRATO_ATUALIZAR=1` só roda no código antigo; cada diferença aceita ganha comentário.
- **Hash da fonte antiga:** cada função portada guarda o SHA-256 da edge (pasta + imports recursivos) conferida; mudou, o `go test` falha. Modo que baixa o **publicado** e confere `verify_jwt`. Raiz vazia ou função publicada fora dos mapas = FALHA, nunca verde.
- 1ª onda "tradução literal" deu ~124 mil linhas; a meta idiomática era 60–70 mil. Prioridade continua: trocar sem bug.

## Testes que pagaram o custo

- PGlite (Postgres em WASM) servido por ponte Node: handlers com pgx real sem Docker. **Sem PGlite os testes pulam e saem "ok"**: conte `--- SKIP` e exija `--- PASS` de banco; no CI, ausência = falha.
- Migrations aplicadas 2× (idempotência) e na ordem do deploy.
- CI: `go test -race`, `govulncheck ./...` e `golangci-lint` com `gosec`. `ctx` do handler até o banco e o terceiro (`context.WithoutCancel` para trabalho que sobrevive à requisição); `defer rows.Close()` logo após a consulta.
- RLS com `SET ROLE authenticated` + claims, esperando `42501` ou 0 linhas. Teste como superusuário não prova nada.
- Matriz papel × recurso × ação gerada; teste por mutação (um GRANT ao anon de propósito tem de falhar).
