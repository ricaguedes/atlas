# Sair do Supabase + Vercel: o que é específico

Leia quando for planejar ou executar a saída do Supabase, ou estimar prazo. O **método** (estrangulamento, chaves liga/desliga, paridade em níveis, ensaio, volta por replicação lógica, dia da troca com GO/NO-GO, critério de saída, estimativa da cauda) está em `<skills>/migrar/SKILL.md`: siga-o. Aqui fica só o que o Supabase muda. Grau de prova: [ensaiado] com volume de produção em container descartável; a virada completa não tinha acontecido no caso de origem.

## Números do caso real (ordem de grandeza, para calibrar)

| Item | 1º inventário | Realidade |
|---|---|---|
| Edge functions | ~120 | ~175 publicadas (outros apps usavam o mesmo projeto) |
| Front | milhares de queries REST; centenas de RPC, auth, realtime e storage | nenhuma mudou (caminhos do SDK mantidos) |
| Banco | ~250 tabelas, 600–800 policies, ~300 gatilhos, ~850 funções | ~1,7 GB; ~500 mil linhas na maior |
| Agendamentos | ~40 crons | ~70; 80+ `net.http_post` em ~30 funções |
| Arquivos | ~13 buckets | ~25 buckets, ~60 GB (+~55 GB esquecidos no espelho) |
| URLs absolutas do storage no banco | ~60 mil | ~200 mil (~60 colunas, corpos de função, automações, apps) |
| Clientes | "o sistema" | 6 fronts + app nativo (OTA) + desktop + ~1/4 das automações + 7 webhooks de terceiros |
| Segredos | 4 no Vault | ~45; vários só com **hash** no painel (SMTP, OAuth): gere novos |

- Prazo: plano de 26 semanas; porte das funções ~6 semanas (6 na semana 1, 77 na 4, 176 na 6). Revisão com 8 frentes achou ~70 problemas (~25 bloqueantes ou críticos) com o plano "pronto".
- Corte ensaiado: congelar 3 s, dump 12 s local (40–100 s pela rede), restaurar 122 s, converter 10 s, replicar 10 s, ligar 3–4 min. **Banco parado 5–7 min**, clientes 3–5 min. Abortar antes de ligar: 0,6 s. Volta depois de ligar: 2,7 s de banco + ~15 min de clientes. Volta ensaiada: **8,8 s com 0 diferença**.

## Inventário (F0): o que procurar num projeto Supabase

- Todo app, site, automação e terceiro com a URL `*.supabase.co` ou a anon key: env, hardcoded, allowlist de navegação no iOS, `next.config` images, auto-update do desktop, nós de workflow.
- Funções **publicadas** (CLI/API, não só o repo) com chamadas/24 h, chamador e `verify_jwt`.
- Banco: crons, chamadas `net.http_post`, segredos do Vault, buckets e policies de `storage.objects`, tabelas da publicação do realtime, extensões, config de auth (provedores, SMTP, templates, allow list).
- URLs absolutas do storage em colunas **e** em corpos de função.

## Cópia do banco (F2)

- Dump de `public`, `auth` e `storage`, sem os schemas internos. Recrie `anon`, `authenticated`, `service_role`, `authenticator` com grants e policies iguais.
- Banco do provedor só com IPv6: `pg_dump` no host (container sem IPv6) ou pelo **session pooler**, nunca o de transação.
- Paridade de config que o Postgres padrão não traz: `assets/postgresql-paridade.conf` (UTC, `jit=off`, timeouts por papel, `safeupdate` no `authenticator`, collation ICU `en-US`).
- O que só existe no Supabase:
  - `pg_net` → `net.http_post` **com a mesma assinatura** gravando em `pending_webhooks`, com a URL da edge trocada pela da API; worker Go consome. Nenhuma função reescrita. As funções que usam `pg_net` engolem erro: sem o shim, falha muda.
  - Vault → tabela de segredos com RLS só `service_role` (+ view compatível); as RPCs passam a ler dela.
  - Crons copiados **desligados**; chave `webhook_delivery = held | on` (nada sai da cópia).
  - `pg_cron` roda como o dono do job: checagem "é o superusuário do provedor?" dá 42501.
- `vacuumdb --analyze-only` depois de todo restore (2/3 das tabelas sem estatística).

## Edge functions → Go (F3)

- `/functions/v1/<nome>` com mapa de migrados + reverse proxy para a edge: a volta de cada função é tirar 1 linha.
- Paridade contra a **edge publicada**: baixe o código publicado, guarde o sha256 e confira `verify_jwt`. Antes disso, nenhuma de ~140 estava conferida e ~2/3 divergiam (hotfix sem commit em produção, código nunca publicado no repo).
- O CLI liga `verify_jwt` sozinho quando a função não tem bloco no `config.toml`; um deploy em lote mudou 149. Declare o bloco de **todas**.
- Ordem: utilitários → e-mail → mensagens → entrada → domínios → **dinheiro por último**, com dupla verificação. 0 chamadas e sem chamador: arquive.

## Storage (F4)

- `rclone copy` com `--bwlimit`, guiado pelo manifesto `storage.objects`; incremental + delta final. Nunca `sync` depois que o destino recebe uploads; **depois da virada o script recusa rodar**.
- API `/storage/v1` compatível: upload com `x-upsert` e limites do bucket, Range/ETag/304, URL assinada no mesmo formato, list/move/copy/delete pelo banco, policies de `storage.objects` valendo (roda como o papel do JWT), miniaturas `/render/image` (o S3 não faz).
- Reescreva o host das URLs absolutas com `replace` **antes de criar os índices** no restore (23 s × 107 s), e também em corpos de função, automações e constantes do código. Links antigos sem chave continuam servidos.

## Auth (F5)

- GoTrue (`supabase/auth`) na **mesma versão** do hospedado: o schema `auth` migra sozinho; o provedor atualiza sem avisar e a cópia diverge. Confira na véspera.
- **Mesmo JWT secret**: a anon key está em builds de loja; trocar obriga nova versão de todos os apps.
- Senhas (bcrypt) e refresh tokens vêm no dump. O nome do cookie/`storageKey` (`sb-<ref>-auth-token`) deriva do host: **fixe o antigo no cliente antes do corte** ou todos são deslogados.
- OAuth: o painel só mostra o hash do secret. Gere secret novo e cadastre o callback novo **sem remover o antigo** (a volta precisa dele).
- Configure o GoTrue para rodar atrás de proxy (limite por IP, CORS, caminhos do e-mail) antes do roteiro de saída.
- Roteiro de saída: cadastro, senha certa e errada, refresh, OTP entregue, recuperação, admin create/get/update/generate_link, token comum barrado no admin.

## Realtime (F6)

Liste o que os clientes usam (`postgres_changes`, broadcast, presença); app nativo exige WebSocket. Na migração, o Realtime open-source na mesma versão mantém o protocolo; troca de motor só depois da virada. Teste com as versões do SDK em produção e rode 2× (partida a frio).

## Clientes (F7)

- Vercel: troque a env de **Production e Preview** e as variáveis do CI **junto** com o promote; senão o próximo push volta ao backend velho. Na volta, grave a env antiga; nunca apague a variável.
- Site SSG/ISR é construído **depois** que o banco novo tem os dados.
- Abas abertas: marca de troca que recarrega a aba; 5xx na renovação de token durante a janela não pode deslogar.
- Apps nativos e desktop: endereço por config remota com reserva embutida; feeds de auto-update novo + antigo na transição.
- Webhooks de terceiros: estilo Svix só reenvia ao **mesmo endpoint** (troque a URL e use Replay); outros liberam fila com PUT.

## Ida e volta com o Supabase

- **Ida por dump, não por replicação Supabase → novo:** publicar tabela exige ser dono e o `postgres` do Supabase não é dono de `auth`/`storage`; exigiria DDL em produção dias antes e seguraria WAL no disco do plano pequeno, para ganhar 4–5 min.
- **Volta: o Supabase vira assinante do banco novo.** O `postgres` de lá não é superusuário: a assinatura precisa de **`run_as_owner = true`**, senão `auth`/`storage` falham em loop com `cannot SET ROLE`.
- Storage na volta: a linha replica, o arquivo não. Envie o que mudou desde o corte com `--no-check-dest` (o layout físico é `bucket/nome/versão`).
- Trava de escrita no Supabase: gatilho + REVOKE em todas as tabelas, liberando só o worker da replicação. Esses gatilhos e REVOKE **vêm no dump** (centenas de gatilhos sem a função): restaure por lista (`pg_restore -L`) sem eles e devolva os EXECUTE no banco novo.
- Ensaie também num projeto Supabase de teste: só ele prova TLS, latência e o worker gerenciado.

## Depois do corte

- Supabase só leitura como réplica por 10–14 dias. Audite nos logs quem ainda chama `*.supabase.co` (abas abertas ~80 mil REST/dia, app sem OTA, automações): leem dado fresco, não gravam.
- Opção para retardatários: em cada edge antiga, um encaminhador fino (~15 linhas) para a URL nova, só depois de zerar o proxy (senão laço) e com o mesmo `verify_jwt`.
- Base de PITR nova logo após o dump. Desligue o projeto só após 7 dias sem tráfego; dump final guardado 90 dias.

## O que o ensaio pegou (teria derrubado o dia)

Gatilhos de trava sem a função no dump; espelho de arquivos ainda rodando depois de ligar (apagaria uploads novos); env dos projetos não trocada; collation diferente; GoTrue do provedor atualizado sozinho; cron rodando com outro papel; sessões não copiadas (deslogaria todos); `DATABASE_URL` da API apontando para produção enquanto se testava na cópia; cópia com ACL antiga expondo segredos ao `anon`.
