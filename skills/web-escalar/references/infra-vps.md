# Infra própria: VPS, Swarm + Traefik, Postgres, backups, alertas, borda, front

Do zero: `assets/checklist-vps.md`. Grau de prova: [produção], exceto onde marcado.

## VPS e hardening

- Caso real (4 vCPU / 16 GB / 200 GB NVMe): CPU média 4% (p99 9%), saída ~5,6 GB/dia; tudo ligado, 8–9 GB de RAM e CPU 10–15%.
- **Risco nº 1 é o vizinho:** *steal* de 5–19% medido (`vmstat`). Acima de 20% sustentado: troca de host ou plano. Monitore desde o dia 1.
- Desastre: VPS nova restaurada do bucket em < 1 h (ensaie); 2ª VPS replicando [recomendado]. Snapshot antes de mudança estrutural.
- SSH, ufw, fail2ban, `unattended-upgrades` sem reboot: `assets/checklist-vps.md`. Em `sshd_config.d/00-hardening.conf` (o `00-` vence o `50-cloud-init.conf`, que religa senha): `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin prohibit-password`, `MaxAuthTries 3`, `LoginGraceTime 30`.
- Achados reais: `/screenshot` público de headless = SSRF para a rede interna; porta despublicada voltou no reboot (compose em disco com `ports:`); Redis sem senha (`requirepass` por secret); túnel `socat` esquecido; Traefik em `DEBUG` gravando token.

## Swarm + Traefik

- Swarm de 1 nó; overlay **externa** `proxy` compartilhada com o Traefik; redes internas para pares.
- **Serviço em 2+ redes:** o Traefik sorteia IP inalcançável, espera 30 s, 504. `--providers.docker.network` **não vale** no provedor swarm: rótulo `traefik.swarm.network=proxy`; com `traefik.docker.network` junto, o 3.4+ descarta o serviço (404 mudo). Pista: erros na mesma faixa de IP.
- Rótulos, compressão (só texto ≥1 KB; nunca 206, SSE, vídeo), rate limit por IP (`ipstrategy.depth=0`, senão agrupa pelo **Host** e um robô derruba o domínio): `assets/stack-servico.yml`. Flags e access log: `assets/stack-traefik.yml`. A VPS responde cru (150 KB → 58 KB com `compress`).
- SSR intermediário: cabeçalho próprio + segredo, removido antes de repassar (nunca `forwardedHeaders.insecure`).
- Mexer no serviço do Traefik derruba HTTPS 5–15 s em todos os domínios: só em janela, conferindo webhooks antes e depois.
- Certificado: HTTP-01 em nuvem cinza. Atrás da Cloudflare: DNS-01 (token `Zone:DNS:Edit` como secret) ou Origin CA + **Full (strict)** (Flexible dá loop). Alerta: <14 dias ou servindo `TRAEFIK DEFAULT CERT`.

## Deploy, imagens, deriva

- Imagem multi-stage, usuário não-root, `.dockerignore`, `HEALTHCHECK`. Robô E2E diário num CI separado, contra o ambiente de teste, com trava no script contra produção.

- **Só de commit:** `git archive HEAD <pasta> | ssh vps 'tar -x -C <destino>'`. Um `rsync --delete` da pasta de trabalho levou 62 arquivos alheios e apagou o `.env` do servidor. `set -o pipefail` (`build | tail` engoliu o erro).
- Tag datada (`api:AAAAMMDD`), `service update --image ... --no-resolve-image`; rollback = tag anterior. Nunca `latest`.
- Antes de `prune`/`rm`/`volume rm`: liste o que some e confirme (skill `docker-destructive-guardrails`, se instalada). CI: action fixada por SHA, `permissions: contents: read`.
- `env_file` não é relido no Swarm: `service update --env-add/--env-rm` **e** stack.yml. Segredo `nome_AAAAMMDD`; rotação = novo + update + apagar o antigo.
- **Deriva:** compare md5 repo × servidor e `docker service inspect` × stack.yml. Meta: **remontar a VPS com repo + backups em < 1 h**, ensaiado.
- Imagem de terceiro (cliente de WhatsApp) envelhece e o servidor recusa: rebuild periódico.
- Reboot: foto "antes" (serviços, réplicas, crontab, rotas, PITR) e "depois" comparadas, console aberto; `--valer` exige arquivo de OK e 00h–06h, começando em `hh:05` (fora do backup horário).

## Postgres próprio

- Config, tuning de 16 GB, timeouts por papel, conexões, keepalive, slot, logs e collation: `assets/postgresql-paridade.conf`. Ganhos: `jit=off` levou o catálogo de 2,5 s para 0,2–0,3 s; UTC salvou 147 funções com `current_date`.
- Imagem em camadas (`postgres:<versão>-alpine` + extensões). **Nunca reconstrua do zero em produção:** ICU/musl diferente invalida índices de texto. Camada nova sobre a em uso, fora do prune. Compare a ordem de amostras de texto com o provedor (ICU `en-US`).
- Sem `tcp_keepalives_idle`, o `LISTEN` do PostgREST morria e o cache de schema congelava (404/PGRST204) por até 2 h. Matar conexões do `authenticator` tem o mesmo efeito: `service update --force` e confira 2 LISTEN no `pg_stat_activity`.
- Depois de todo restore: `vacuumdb --analyze-in-stages` (198 de 317 tabelas sem estatística).
- `pg_cron` roda como o dono do job: checar "é o superusuário do provedor?" dá 42501.
- Porta pública só para replicação: TLS, `hostssl` só para o replicador e os IPs do assinante.

## Backups (cifrados, fora da VPS)

| Camada | Como | Frequência |
|---|---|---|
| Lógico | `pg_dump -Fc` por tabela → bucket (`rclone`) | horário (24 h) + diário |
| PITR | `archive_command` zstd (config no asset), RPO ~1 min | contínuo, 7–14 dias |
| Base | `pg_basebackup`, ou WAL-G (semanal + delta, `wal-verify`) [recomendado] | diária |
| Arquivos | storage → **outro** bucket, origem só leitura | diária |
| Config | stack.yml, crontab, `/opt`, env cifrada | diária |

- **Cron do host**, não `pg_cron`; `flock` entre horário e diário; apague pastas vencidas pelo nome (arquivo a arquivo levava 35–55 min).
- `archive_command ... || true` = perda silenciosa: deixe falhar (o Postgres guarda o WAL) + alerta de disco.
- **Restore automático semanal** em Postgres descartável (mesma imagem, sem rede): último dump + PITR para 15 min atrás + contagem de tabelas-chave; 25 s–3 min. Confira espaço antes (pedia 80 GB com 77 livres).
- Cifra `rclone crypt` ou OpenPGP; **a chave é o backup:** cópia fora da VPS. Um token por uso (backend, backup, cópia só leitura); Object Lock + lifecycle no bucket de backup.
- Trocar o sistema de backup: novo ao lado, chave `antigo | ambos | novo`, ≥7 dias em paridade.

## Arquivos, e-mail, auxiliares

- E-mail: SPF, DKIM e **DMARC** `p=none` → `quarantine` em 2–4 semanas (sem DMARC a Microsoft rejeita).
- Arquivos: R2 (~US$ 0,015/GB-mês, sem egress). `/storage/v1` compatível: `x-upsert` e limites do bucket, Range/ETag/304, assinada no mesmo formato, list/move/copy/delete pelo banco, policies de `storage.objects` no papel do JWT, `/render/image` (160/480/960) gerado no upload, **streaming** (arquivo de 5 GB × réplica de 512 MB). html/svg/xml/js com `CSP default-src 'none'; sandbox` + `attachment` (senão XSS na origem do painel); `nosniff` sempre.
- **CDN de fotos por Worker**, não bucket público: lista de buckets públicos, bloqueia `..`, `%2f`, `\`; mesmo caminho no CDN e na API (302, cache 5 min), desligar = 1 env. **Workers Paid (US$ 5/mês) é pré-requisito:** o grátis (100 mil/dia) dá erro 1027 até virar o dia UTC. Poupa ~160 mil req e 22 GB/dia na VPS.
- Auxiliares (PDF, ffmpeg, headless) só na overlay, com segredo. Erros: GlitchTip (~230 MB), via backend que limpa dado pessoal.
- WhatsApp não oficial perde a sessão em reboot: nunca único canal de alerta.

## Painel admin da VPS

Go + `html/template`; login do sistema (GoTrue) + lista `ver | operar` (vazia = ninguém) + **TOTP obrigatório** (janela ±1, código não reutilizável). Rate limit no app (5 erros/IP/15 min, 10/usuário/h, 20 global/h → pausa + alerta) e no Traefik (`/login` 10/min/IP). Sessão 30 min ociosa / 8 h, cookie `__Host-` Secure HttpOnly SameSite=Strict. Escrita: `operar` + 2FA dos últimos 10 min + CSRF + `Origin`/`Sec-Fetch-Site`; SQL do `ver` READ ONLY, 15 s, 1000 linhas. **`docker.sock` só por proxy-filtro** de GETs sem `Env`/`Args`. Portainer atrás do mesmo login (`forwardAuth`). CSP sem inline, libs locais com sha256; auditoria de cada evento.

## Alertas (cron do host, 5 min)

Backup falhou ou sem ciclo >2 h/>26 h · WAL parado >15 min · restore sem rodar >8 dias · réplicas x<y em 2 rodadas · porta ≠ 80/443 · disco ≥80%, MemAvailable <10%, swap ≥50%, load15 ≥2×vCPU · certificado · slot · fila parada >10 min · papel do painel virou superusuário.
- Anti-spam: N rodadas seguidas, repete a cada ≥6 h, avisa RESOLVIDO.
- **Canal provado** só depois de um `--teste` chegar (semanas sem alerta porque a sessão do WhatsApp caiu num reboot). E-mail como principal.
- **Monitor externo grátis:** `/rest/v1/...` (proxy + API + banco), `/auth/v1/health`, certificados e **heartbeats** do alerta e do backup.

## Cloudflare e robôs

Comece em **nuvem cinza**. Proxy laranja [recomendado], testado antes num subdomínio:

| Ponto | Antes de ligar o proxy |
|---|---|
| Certificado | DNS-01 ou Origin CA; Full (strict) |
| IP real | `trustedIPs` = faixas da Cloudflare; `CF-Connecting-IP` só se vem dela |
| Upload | máx. 100 MB (Free/Pro): resumível ou host sem proxy |
| Longa / WebSocket | corte em 100 s (524) / heartbeat ≤30 s e reconexão |
| Webhooks | *skip* do WAF por caminho; mTLS em host sem proxy |
| Origem | `ipAllowList` das faixas ou Authenticated Origin Pulls |
| Cache | só `/storage/v1/object/public/*`; `private` no resto |

Vercel: robô a ~5 req/s (~6 GB/h) estourou o *fair use* grátis (402 em **todos** os projetos). Plano pago + firewall (rate limit IP+JA4 com *challenge*, bots de IA, **bypass para prévia de link**); `PUT` da config sobrescreve tudo (`GET` antes); `curl` é sempre desafiado.

## Front na VPS [recomendado]

`nginx:alpine` com o build, tag por commit, 2 réplicas `start-first` (`assets/nginx-spa.conf`); ou Cloudflare Pages com a VPS só de API.
- **Assets da versão anterior** mantidos alguns dias (a Vercel faz sozinha, o nginx não) + `vite:preloadError`/ErrorBoundary que **recarrega uma vez** (trava de 10 s em `sessionStorage`).
- Cloudflare: sem "Cache Everything" no HTML, Browser Cache TTL "Respect Existing Headers", **Rocket Loader OFF**.
- Perde preview por branch, rollback de 1 clique e DDoS embutido; ganha sem *fair use*, sem custo por membro, mesma origem da API.

## Custo (2026)

Supabase Small ~US$ 25/mês + add-ons × VPS 4 vCPU/16 GB ~US$ 10–30; Vercel Pro ~US$ 20/membro; Workers US$ 5. O custo escondido é **operação**.
