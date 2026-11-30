# Sair do Supabase + Vercel: o que é específico

Leia ao planejar ou executar a saída do Supabase. O **método** (estrangulamento, chaves, paridade, ensaio, volta por replicação lógica, GO/NO-GO, tempos do corte, estimativa e números do caso) está na `<skills>/migrar/SKILL.md` e nas references dela. Grau de prova: [ensaiado] com volume de produção em container descartável; a virada completa não tinha acontecido.

Calibre: o 1º inventário errou para menos em tudo (edge ~120 → ~175 publicadas, porque outros apps usavam o mesmo projeto; crons ~40 → ~70; URLs do storage no banco ~60 mil → ~200 mil). O front não mudou nada (caminhos do SDK mantidos).

## Inventário (F0)

- Todo app, site, automação e terceiro com `*.supabase.co` ou a anon key: env, hardcoded, allowlist de navegação no iOS, `next.config` images, auto-update do desktop, nós de workflow.
- Funções **publicadas** (CLI/API, não só o repo) com chamadas/24 h, chamador e `verify_jwt`.
- Banco: crons, `net.http_post`, Vault, buckets e policies de `storage.objects`, publicação do realtime, extensões, config de auth (provedores, SMTP, templates, allow list). Segredos de SMTP e OAuth o painel só mostra em **hash**: gere novos.
- URLs absolutas do storage em colunas **e** em corpos de função.

## Cópia do banco (F2)

- Dump de `public`, `auth` e `storage`, sem os schemas internos. Recrie `anon`, `authenticated`, `service_role`, `authenticator` com grants e policies iguais.
- Banco do provedor só com IPv6: `pg_dump` no host (container sem IPv6) ou pelo **session pooler**, nunca o de transação.
- Config que o Postgres padrão não traz: `assets/postgresql-paridade.conf`.
- Só existe no Supabase:
  - `pg_net` → `net.http_post` **com a mesma assinatura** gravando em `pending_webhooks`, URL da edge trocada pela da API, worker Go consome. As funções que o usam engolem erro: sem o shim, falha muda.
  - Vault → tabela de segredos com RLS só `service_role` (+ view compatível).
  - Crons copiados **desligados**; chave `webhook_delivery = held | on`.

## Edge functions → Go (F3)

- `/functions/v1/<nome>` com mapa de migrados + reverse proxy para a edge: voltar uma função = tirar 1 linha.
- Paridade contra a **edge publicada** (baixe, guarde o sha256, confira `verify_jwt`): de ~140, nenhuma estava conferida e ~2/3 divergiam do repo.
- O CLI liga `verify_jwt` sozinho em função sem bloco no `config.toml` (um deploy em lote mudou 149): declare o bloco de **todas** e compare antes/depois.
- Ordem: utilitários → e-mail → mensagens → entrada → domínios → **dinheiro por último**. 0 chamadas e sem chamador: arquive.

## Storage (F4)

- `rclone copy` com `--bwlimit`, guiado pelo manifesto `storage.objects`; incremental + delta final. **Depois da virada o script recusa rodar.**
- Reescreva o host das URLs com `replace` **antes de criar os índices** (23 s × 107 s), também em corpos de função, automações e constantes do código; links antigos continuam servidos.
- API `/storage/v1` compatível e CDN de fotos: na reference de infra (seção Arquivos).

## Auth (F5)

- GoTrue (`supabase/auth`) na **mesma versão** do hospedado: o provedor atualiza sem avisar e o schema `auth` diverge. Confira na véspera.
- **Mesmo JWT secret**: a anon key está em builds de loja.
- Senhas (bcrypt) e refresh tokens vêm no dump. `storageKey` (`sb-<ref>-auth-token`) deriva do host: **fixe o antigo no cliente antes do corte**.
- Atrás de proxy: `GOTRUE_RATE_LIMIT_HEADER=X-Forwarded-For` (sem ele, **nenhum** limite por IP); CORS com `apikey,x-client-info,x-supabase-api-version`; `GOTRUE_MAILER_URLPATHS_*` com o prefixo; `URI_ALLOW_LIST`/`SITE_URL` só seus domínios; teste com JWT secret próprio e SMTP desligado.
- Roteiro: cadastro, senha certa e errada, refresh, OTP entregue, recuperação, admin create/get/update/generate_link, token comum barrado no admin.

## Realtime (F6) e clientes (F7)

- Liste o uso (`postgres_changes`, broadcast, presença). Na migração, Realtime open-source na mesma versão; troca de motor só depois. Teste com as versões do SDK em produção, 2× (partida a frio).
- Vercel: troque a env de **Production e Preview** e do CI **junto** com o promote.
- Webhooks estilo Svix só reenviam ao **mesmo endpoint**: troque a URL e use Replay.

## Ida e volta

- **Ida por dump:** publicar tabela exige ser dono e o `postgres` do Supabase não é dono de `auth`/`storage` (DDL em produção dias antes e WAL no disco pequeno, para ganhar 4–5 min).
- **Volta:** o Supabase assina o banco novo com **`run_as_owner = true`**, senão `auth`/`storage` falham em loop com `cannot SET ROLE`.
- Arquivos na volta: `--no-check-dest` (layout físico `bucket/nome/versão`).
- Ensaie também num projeto Supabase de teste: só ele prova TLS, latência e worker gerenciado.
- Depois do corte: Supabase só leitura por 10–14 dias; abas abertas ainda fazem ~80 mil REST/dia nele. Encaminhador fino (~15 linhas) em cada edge antiga, só depois de zerar o proxy e com o mesmo `verify_jwt`.

## O que o ensaio pegou

Gatilhos de trava sem a função no dump; espelho de arquivos rodando depois de ligar; env não trocada; collation diferente; GoTrue do provedor atualizado sozinho; cron com outro papel; sessões não copiadas; `DATABASE_URL` da API em produção durante o teste; ACL antiga expondo segredos ao `anon`.
