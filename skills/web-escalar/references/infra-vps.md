# Infra própria: VPS, Swarm + Traefik, Postgres, backups, alertas, borda, front

Leia quando for montar ou mexer na VPS, no proxy, no Postgres, em backups, alertas, Cloudflare ou ao levar o front para a VPS. Do zero: siga `assets/checklist-vps.md`. Grau de prova: tudo [produção], exceto onde marcado.

## VPS

- Caso real: KVM 4 vCPU / 16 GB / 200 GB NVMe / 16 TB de tráfego, Ubuntu LTS. 30 dias: CPU média 4% (p99 9%), RAM 4,5–5 GB, saída ~5,6 GB/dia. Tudo ligado (banco, Go, PostgREST, GoTrue, realtime, automações, WhatsApp): 8–9 GB, CPU 10–15%.
- **Risco nº 1 é o vizinho:** CPU *steal* de 5–19% medido (`vmstat`). Acima de 20% sustentado: peça troca de host ou suba de plano. Monitore desde o dia 1.
- Plano de desastre: VPS nova restaurada do bucket em < 1 h (ensaie). Maturidade seguinte: 2ª VPS pequena com o banco replicando [recomendado].
- Snapshot no painel do provedor antes de toda mudança estrutural. Console web do provedor testado (não depende de SSH).

## Hardening

- SSH em `/etc/ssh/sshd_config.d/00-hardening.conf` (o `00-` vence o `50-cloud-init.conf`, que religa senha): `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin prohibit-password`, `X11Forwarding no`, `MaxAuthTries 3`, `LoginGraceTime 30`. Mude com sessão aberta + console: `sshd -t`, `systemctl reload ssh`, teste em sessão **nova**.
- `ufw default deny incoming` + 22/80/443; fail2ban `sshd` + `recidive`; `unattended-upgrades` **sem** reboot automático; varredura de portas feita de fora.
- **Porta publicada no Swarm passa por cima do ufw.** Nunca `ports:` em serviço interno; alerta se algum serviço publicar porta ≠ 80/443.
- Achados reais: rota pública `/screenshot` de automação de navegador = SSRF para a rede interna; porta despublicada voltou no reboot porque o compose em disco ainda tinha `ports:`; Redis sem senha (use `requirepass` via docker secret, nunca em `--args`); túnel `socat` esquecido para o banco antigo; Traefik em `DEBUG` gravando query string com token.

## Swarm + Traefik

- Swarm de 1 nó: `stack deploy`, rolling update com rollback automático, healthcheck que segura a troca, `docker secret`, overlay. Kubernetes é desproporcional.
- Rede overlay **externa** compartilhada com o Traefik (`proxy`); redes internas para pares (painel ↔ filtro do docker.sock).
- **Serviço em 2+ redes:** o Traefik sorteia um IP que não alcança, espera 30 s e dá 504. `--providers.docker.network` **não vale** para o provedor swarm: use o rótulo `traefik.swarm.network=proxy`. Com `traefik.docker.network` junto, o Traefik 3.4+ descarta o serviço em silêncio (404). Diagnóstico: access log, erros indo todos para a mesma faixa de IP.
- Rótulos, healthcheck e update/rollback: `assets/stack-servico.yml`. Flags do Traefik (refresh 5 s, dial 5 s, `readTimeout` 1800 s, logs): `assets/stack-traefik.yml`.
- `priority` resolve caminhos no mesmo host (`/painel/api/health` 25 sem lista de IP; `/painel` 20 com `ipAllowList`).
- Compressão: o provedor comprimia na borda; a VPS responde cru (150 KB → 58 KB). `compress` só texto ≥1 KB; nunca em 206, SSE ou vídeo.
- Rate limit do Traefik: `sourcecriterion.ipstrategy.depth=0`; sem isso agrupa pelo **Host** e um robô derruba o domínio inteiro.
- Sem `forwardedHeaders.insecure` nem `trustedIPs` amplos: o Traefik sobrescreve `X-Forwarded-For`/`X-Real-Ip` e ninguém forja IP. Chamada vinda de servidor intermediário (SSR): cabeçalho próprio + segredo, removido antes de repassar.
- Access log JSON no host, rotação de hora em hora com filtro que tira query string, `USR1` reabre, 30 dias.
- Imagem do Traefik por **digest**. Mudar o serviço do Traefik reinicia o proxy (5–15 s sem HTTPS em todos os domínios): só em janela, conferindo webhooks críticos antes e depois. Mudar rótulos de outros serviços não reinicia nada.
- Certificado: HTTP-01 com DNS em nuvem cinza. Atrás do proxy da Cloudflare: DNS-01 (token `Zone:DNS:Edit` como secret) ou Origin CA + **Full (strict)** (Flexible dá loop). Alerta: vence em <14 dias ou servindo `TRAEFIK DEFAULT CERT`.

## Deploy, imagens, deriva

- Deploy **só de commit**: `git archive HEAD <pasta> | ssh vps 'tar -x -C <destino>'`. Um `rsync --delete` da pasta de trabalho levou 62 arquivos alheios e apagou o `.env` do servidor. `set -o pipefail` sempre (`build | tail` engoliu o erro).
- Build na VPS com **tag datada** (`api:AAAAMMDD`), `service update --image ... --no-resolve-image`; rollback = tag anterior. Nunca `latest`.
- Imagem multi-stage, usuário não-root, `.dockerignore`, `HEALTHCHECK`. Antes de `prune`, `rm` ou `volume rm`: liste o que vai sumir e confirme (`docker image prune` apagou a imagem de um serviço parado; proteja as em uso e confira antes do reboot). Se a skill `docker-destructive-guardrails` estiver instalada, siga-a.
- CI: `npm ci` com lockfile, action de terceiros fixada por SHA, `permissions: contents: read` no workflow; no resto, as regras de dependência do MVP.
- `env_file` não é relido no Swarm: `service update --env-add/--env-rm` **e** stack.yml versionado.
- Segredo: `docker secret create nome_AAAAMMDD -` (cola + Ctrl-D). Rotação = secret novo + update + apagar o antigo.
- **Deriva:** o que foi aplicado com `service update` some no próximo `stack deploy`. Scripts que comparam md5 repo × servidor e `docker service inspect` × stack.yml. Meta: **remontar a VPS só com repo + backups em < 1 h**, ensaiado em máquina descartável.
- Imagens de terceiros (cliente de WhatsApp) envelhecem e o servidor recusa: rebuild periódico.
- Reboot controlado: foto "antes" (serviços, réplicas, crontab, rotas, PITR em dia) → reboot com console aberto → "depois" compara. Janela: simula por padrão, `--valer` exige arquivo de OK e relógio 00h–06h, confere webhooks após cada passo. Comece em `hh:05` (fora do backup horário).
- Robô E2E diário num servidor de CI separado, contra o ambiente de teste; trava no script contra produção.

## Postgres próprio

- Imagem em camadas (`postgres:<versão>-alpine` + extensões). **Nunca reconstrua do zero em produção:** ICU/musl diferente invalida índices de texto. Camada nova sobre a imagem em uso; imagem gravada no disco e fora do prune.
- **Collation:** o provedor usa ICU `en-US`; musl ordena por byte. `CREATE DATABASE ... TEMPLATE template0 LOCALE_PROVIDER icu ICU_LOCALE 'en-US'` e compare a ordem de amostras.
- Paridade de config e tuning de 16 GB: `assets/postgresql-paridade.conf`. Ganho real: `jit=off` levou o catálogo de 2,5 s para 0,2–0,3 s; UTC salvou 147 funções com `current_date`.
- Por papel: anon 3 s, authenticated 8 s, API 120 s; `pg-safeupdate` no `authenticator` (`.delete()` sem filtro apagaria a tabela).
- Orçamento de conexões escrito no próprio arquivo: Σ pools ≤ ~75% de `max_connections`, contando a réplica extra do `start-first`.
- `tcp_keepalives_idle = 60`: o VIP do Swarm (IPVS) esquece conexão parada >900 s; o `LISTEN` do PostgREST morria e o cache de schema congelava (404/PGRST204) por até 2 h.
- Matar conexões do `authenticator` derruba o LISTEN do PostgREST sem aviso: `service update --force` e confira 2 conexões LISTEN no `pg_stat_activity`.
- Depois de todo restore: `vacuumdb --analyze-in-stages` (198 de 317 tabelas sem estatística).
- `pg_cron` roda como o dono do job: função que confere "é o superusuário do provedor?" dá 42501.
- `max_slot_wal_keep_size = 20GB`; alerta de slot atrasado ou sem consumidor. Banco só na overlay; porta pública só para replicação, com TLS e `hostssl` só para o papel replicador e os IPs do assinante.
- Logs: `log_min_duration_statement 1000` **com** `log_parameter_max_length 0` (senão grava CPF, telefone e claims); `log_connections off` (pg_cron abre ~20 mil/dia).

## Backups (3 camadas, cifrados, fora da VPS)

| Camada | Como | Frequência |
|---|---|---|
| Lógico | `pg_dump -Fc` por tabela → bucket via `rclone` | horário (24 h) + diário |
| PITR | `archive_command` zstd → bucket; `archive_timeout 60` (RPO ~1 min); `wal_recycle off` | contínuo, 7–14 dias |
| Base | `pg_basebackup` diário, ou WAL-G (semanal + delta, OpenPGP, `wal-verify`) [recomendado] | diária |
| Arquivos | bucket de storage → **outro** bucket, origem só leitura | diária |
| Config | stack.yml, crontab, `/opt`, env cifrada | diária |

- **Cron do host**, não `pg_cron`. `flock` entre horário e diário (o horário chegou a 35–55 min apagando arquivo a arquivo; apague pastas vencidas pelo nome).
- `archive_command ... || true` = perda silenciosa. Deixe falhar: o Postgres guarda o WAL até o destino voltar (+ alerta de disco).
- **Restore automático semanal** num Postgres descartável (mesma imagem, sem rede, apagado no fim): último dump inteiro + PITR para 15 min atrás + contagem de tabelas-chave. Medido: 25 s–3 min. Nunca dentro do cluster de produção. Confira espaço antes (descomprimir tudo pedia 80 GB com 77 livres).
- Cifra (`rclone crypt` ou OpenPGP): **a chave é o backup**; cópia fora da VPS.
- **Um token por uso:** backend grava no storage; backup grava só no bucket de backup; a cópia lê o storage só leitura. Object Lock no bucket de backup + lifecycle.
- Trocar o sistema de backup = novo ao lado com chave `antigo | ambos | novo`; ≥7 dias em paridade.

## GoTrue, e-mail, arquivos, serviços auxiliares

- GoTrue [ensaiado]: `GOTRUE_RATE_LIMIT_HEADER=X-Forwarded-For` (sem ele, **nenhum** limite por IP); CORS com `apikey,x-client-info,x-supabase-api-version`; `GOTRUE_MAILER_URLPATHS_*` com o prefixo do caminho; `URI_ALLOW_LIST`/`SITE_URL` só seus domínios; mesma versão do provedor; teste com JWT secret próprio e SMTP desligado.
- E-mail: SMTP de provedor transacional com domínio verificado; SPF começando com `v=spf1`, DKIM, **DMARC** `p=none` → `quarantine` após 2–4 semanas (sem DMARC a Microsoft rejeita).
- Arquivos: S3 sem egress (R2 ~US$ 0,015/GB-mês; 131 GB ≈ US$ 2). API `/storage/v1` compatível com upsert, Range/ETag/304, assinada no mesmo formato, policies de `storage.objects` valendo, miniaturas `/render/image` (160/480/960) geradas no upload, **streaming** (5 GB no provedor × 50 MB lidos na memória de 512 MB). `nosniff` sempre; html/svg/xml/js com `CSP default-src 'none'; sandbox` + `attachment` (senão XSS na origem do painel).
- **CDN de fotos por Worker**, não bucket público: só uma lista de buckets públicos, 404 sem ler o bucket para o resto, bloqueia `..`, `%2f`, `\`. Mesmo caminho no CDN e na API (a API responde 302 com cache 5 min): nenhum link muda; desligar = 1 env. **Workers Paid (US$ 5/mês) é pré-requisito**: o grátis (100 mil/dia) estoura e responde erro 1027 até virar o dia UTC. Sem CDN, ~160 mil req e 22 GB/dia cairiam na VPS.
- Auxiliares (PDF, ffmpeg, navegador headless) só na overlay, por nome interno, com segredo. Erros: GlitchTip self-hosted (~230 MB); o navegador manda ao backend, que limpa dado pessoal e repassa.
- WhatsApp não oficial perde a sessão em reboot: nunca como único canal de alerta.

## Painel admin da VPS

Go + `html/template`. Login com usuário do sistema conferido no GoTrue + lista de quem entra com papel `ver | operar` (vazia = ninguém). **TOTP obrigatório** (janela ±1, código não reutilizável). Rate limit no app (5 erros/IP/15 min, 10/usuário/h, 20 global/h → pausa + alerta) e no Traefik (`/login` 10/min/IP). Sessão em memória, 30 min ociosa / 8 h teto, cookie `__Host-` Secure HttpOnly SameSite=Strict. Escrita exige `operar` + 2FA dos últimos 10 min + CSRF + `Origin`/`Sec-Fetch-Site`; SQL do `ver` em READ ONLY, 15 s, 1000 linhas. **`docker.sock` só por proxy-filtro** com lista de GETs que remove `Env`/`Args`. CSP sem inline, libs locais com sha256. Auditoria por evento sem valores. Portainer atrás do mesmo login via `forwardAuth`.

## Alertas (cron do host a cada 5 min)

Backup horário/diário falhou ou sem ciclo há >2 h/>26 h · WAL sem subir há >15 min · restore sem rodar há >8 dias · réplicas x<y em 2 rodadas · porta publicada ≠ 80/443 · disco ≥80%, MemAvailable <10%, swap ≥50%, load15 ≥2×vCPU · certificado · slot de replicação · fila parada >10 min · papel do painel virou superusuário.
- Anti-spam: N rodadas seguidas, repete no máx. a cada 6 h, avisa RESOLVIDO, agrupa, teto por hora.
- **Canal provado:** só conta depois de um `--teste` chegar. Caso real: semanas sem alerta porque a sessão do WhatsApp caiu num reboot. E-mail como canal principal.
- **Monitor externo grátis** com HTTP em `/rest/v1/...` (cobre proxy + API + banco), `/auth/v1/health`, certificados e **heartbeats** do alerta e do backup.

## Cloudflare e robôs

Comece em **nuvem cinza** (A da VPS + CNAMEs; trocar de servidor = 1 registro). Proxy laranja [recomendado], só no host da API na semana 1, testado antes num subdomínio de teste:

| Ponto | Antes de ligar o proxy |
|---|---|
| Certificado | DNS-01 ou Origin CA; Full (strict) |
| IP real | `trustedIPs` = faixas da Cloudflare; `CF-Connecting-IP` só se a conexão vem dela |
| Upload | corpo máx. 100 MB (Free/Pro): upload resumível ou host de upload sem proxy |
| Requisição longa | corte em 100 s (524): nada síncrono longo |
| WebSocket | heartbeat ≤30 s e reconexão |
| Webhooks | regra de *skip* do WAF por caminho; mTLS em host sem proxy |
| Origem | `ipAllowList` das faixas ou Authenticated Origin Pulls |
| Cache | só `/storage/v1/object/public/*`; `private` no resto |

Robô de datacenter a ~5 req/s (~6 GB/h) estourou o *fair use* da Vercel grátis: **todos** os projetos do time em 402. Saída: plano pago + firewall (bloqueio, rate limit por IP+JA4 com *challenge*, regras contra bots de IA, **bypass para prévia de link**). `PUT` da config sobrescreve tudo: `GET` antes. `curl` é sempre desafiado: teste no navegador. Na VPS o robô come sua banda: borda com WAF também.

## Front na VPS [recomendado]

O caso manteve o front na Vercel (preview por branch, rollback de 1 clique). Para levar: imagem `nginx:alpine` com o build e tag por commit, 2 réplicas `start-first`, rótulos no host do site (config: `assets/nginx-spa.conf`). Alternativa: Cloudflare Pages com a VPS só de API.
- **Mantenha os assets da versão anterior** alguns dias (copie `/assets` do build anterior para a imagem nova): a Vercel faz sozinha, o nginx não. Sem isso, aba aberta pede chunk que sumiu.
- No front: `vite:preloadError` + ErrorBoundary que **recarrega uma vez** (trava de 10 s em `sessionStorage`, não se offline).
- Cloudflare: sem "Cache Everything" no HTML, Browser Cache TTL "Respect Existing Headers", **Rocket Loader OFF**.
- Ganha: sem *fair use*, sem custo por membro, mesma origem da API (sem CORS). Perde: preview por branch, deploy por git, edge global, DDoS embutido; banda e robôs viram seus.
- Apps nativos e desktop: endereço do backend num **arquivo de config remoto** com reserva embutida, para trocar e voltar sem nova build de loja.

## Custo (ordem de grandeza, 2026)

Supabase Small ~US$ 25/mês + add-ons × VPS 4 vCPU/16 GB ~US$ 10–30. Vercel Pro ~US$ 20/membro × estático grátis. R2 centavos por GB, sem egress; Workers US$ 5. O custo escondido é **operação**: hardening, restore testado, alertas, atualizações, incidentes.
