# Checklist: VPS do zero até receber o primeiro usuário real

Marque cada item com o comando de conferência e o resultado. Item sem prova não conta.

## Máquina
- [ ] Plano com ≥ 2× a RAM medida, NVMe, região perto dos usuários, snapshot habilitado.
- [ ] Ubuntu LTS atualizado; `unattended-upgrades` sem reboot automático; NTP ok.
- [ ] Console web do provedor testado (entra sem SSH).
- [ ] SSH só por chave em `sshd_config.d/00-hardening.conf`; `sshd -t`; teste em sessão nova.
- [ ] `ufw` deny + 22/80/443; fail2ban `sshd` + `recidive`; varredura de portas feita de fora mostra só 22/80/443.
- [ ] CPU steal medido (`vmstat 5`) e no alerta.

## Orquestração e borda
- [ ] Docker + `docker swarm init`; overlay externa `proxy`.
- [ ] Traefik por digest com as flags de `stack-traefik.yml` (redirect 80→443, `readTimeout` ≥ 30 min, `dialTimeout 5s`, `refreshSeconds 5`, log INFO, access log JSON no host).
- [ ] logrotate do access log de hora em hora tirando query string; retenção 30 dias.
- [ ] DNS: A da VPS + CNAMEs, nuvem cinza. Com e-mail: SPF, DKIM, DMARC `p=none`.
- [ ] Todo serviço segue `stack-servico.yml`: `traefik.swarm.network`, healthcheck, `start-first`, rollback, limite de memória, sem `ports:`.
- [ ] Alerta se algum serviço publicar porta ≠ 80/443.

## Dados
- [ ] Postgres com imagem própria em camadas, gravada no disco e protegida do prune.
- [ ] `postgresql-paridade.conf` versionado e conferido contra o `pg_settings` do provedor; collation ICU igual.
- [ ] Papéis por serviço (sem superusuário compartilhado), timeouts por papel, `safeupdate` no `authenticator`.
- [ ] Bucket de storage e **outro** de backup (Object Lock + lifecycle), um token por uso.
- [ ] Dump horário/diário com `flock`, PITR contínuo, base diária, cifrados; chave de cifra guardada fora da VPS.
- [ ] Restore automático semanal em container descartável: verde.
- [ ] Segredos em docker secrets ou arquivos `600`; nada no repositório.

## Operação
- [ ] Alertas no cron do host (backup, PITR, réplicas, portas, disco/memória/carga, certificado, slots, fila) com `--teste` recebido por uma pessoa.
- [ ] Monitor externo + heartbeats do alerta e do backup.
- [ ] Painel com login por pessoa, TOTP, rate limit, auditoria; `docker.sock` só via filtro.
- [ ] Captura de erros (GlitchTip ou similar) passando pelo backend, sem dado pessoal; tempo por rota no log.
- [ ] Scripts: deploy por `git archive`, comparação repo × servidor (deriva), reboot controlado, janela com OK.
- [ ] Ambiente de teste isolado: JWT secret, bucket, banco e efeitos externos próprios.
- [ ] Ensaio "remontar a VPS só com repo + backups" numa máquina descartável: < 1 h.
- [ ] Documento de GO/NO-GO e de volta escrito antes do primeiro usuário real.
