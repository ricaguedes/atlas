---
name: web-escalar
description: 'Leva um sistema web do MVP (Supabase + Vercel) para infraestrutura própria sem parar: backend Go, Postgres próprio com PITR, tempo real (Centrifugo), VPS com Docker Swarm + Traefik, borda Cloudflare e front na VPS opcional. Use em "sair do Supabase", "migrar para VPS", "backend próprio", "self-host", "tempo real lento", "estourou o limite do plano", "migrate off Supabase", "self-host Postgres", "move to a VPS". Não use para começar projeto novo.'
---

# web-escalar — fase 2: infraestrutura própria sem parar o sistema

Fase 2 do `planejamento-projeto-web`.
`<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Contexto: `estudio.py mostrar`, se ainda não rodou nesta conversa. Perguntar, decidir, delegar e provar: `<skills>/estudio/references/metodo.md` (infra, banco e dinheiro = trabalho crítico).

**Grau de prova** (diga sempre ao recomendar): **[produção]** rodou num sistema real · **[ensaiado]** com volume real ou teste de carga, sem virada completa · **[recomendado]** boa prática não vivida.

## Regras de ouro (nenhuma preferência desliga)

1. **Meça antes de trocar:** `pg_stat_statements`, CPU *steal*, p95 por rota, conexões. O desperdício costuma ser polling e consulta (tempo real = 31% de um banco a 7% de 1 núcleo).
2. **O método é da `migrar`** (`<skills>/migrar/SKILL.md`); aqui só o que é de Supabase/VPS.
3. **Mantenha o protocolo:** caminhos do SDK (`/rest/v1`, `/auth/v1`, `/storage/v1`, `/functions/v1`, `/realtime/v1`) num host só, mesmo JWT secret, PostgREST e GoTrue na versão do provedor. Não reescreva login nem API de dados.
4. **Regra de dinheiro mora no banco** (função SQL); o Go orquestra e fala com terceiros.
5. **Outbox sempre:** aviso e tarefa nascem na transação do fato. Gatilho nunca faz HTTP; domínio não chama domínio por HTTP; nada responde 200 com erro.
6. **Efeito cego (mensagem, cobrança, nota) tem 1 tentativa;** ambíguo vira `incerto` para humano. Portão de efeitos em `teste` por padrão (`references/backend-go.md`).
7. **Toda rota com limite de corpo e prazo de leitura; segurança falha fechada.** Liveness não olha o banco; readiness olha banco, worker e segredos.
8. **Tempo real por porta única; o aviso leva só IDs; o handler só invalida cache.**
9. **Só 22/80/443 abertos:** porta publicada no Swarm passa por cima do ufw.
10. **Backup só existe com restore automático testado nesta semana e chave fora da VPS. Alerta só existe se um teste chegou a uma pessoa**; algo fora da VPS vigia a VPS.
11. **Tudo nasce de commit** (`git archive`, `set -o pipefail`). Script de produção simula por padrão, guarda o "antes", aplica com `--valer` e imprime o desfazer.

## Quando escalar

Por **controle, limite ou desempenho**, raramente economia (conta de ~US$ 25/mês; a migração levou meses): limite de plano ou robô já derrubou produção (Vercel grátis: **todos** os projetos da conta em 402); Postgres, pooler ou edge que não dá para ajustar; tempo real pesando no banco ou sem recuperação; lógica espalhada entre edge, `pg_net` e cron; e **alguém para operar com disciplina**.
Não escale: `<skills>/migrar/SKILL.md` §Quando NÃO migrar, sobretudo sem ambiente de teste. **Meio-termo:** API Go ao lado do Supabase, no mesmo banco (F3 sem corte).
**Hardware:** 4 vCPU / 16 GB / 200 GB NVMe atende ~3–4 req/s com folga. Separe o banco só com >50% de CPU constante, >150 conexões ou >6 GB de RAM.

## Arquitetura alvo e fases

| Fase | Supabase/Vercel → substituto | Sai quando | Prova |
|---|---|---|---|
| F0 | inventário e consumidores | recontado após 1–2 semanas | — |
| F1 | VPS + Swarm (1 nó) + Traefik v3; backups (dump horário + WAL + base diária, cifrados fora, restore semanal); painel com 2FA; alertas + monitor externo | restore e PITR testados, alerta recebido | [produção] |
| F2 | Postgres e PostgREST próprios, mesma versão maior, extensões e config iguais; `pg_net`/`pg_cron` → fila `SKIP LOCKED` e agenda em Go; Vault → tabela RLS só `service_role` | contagens, políticas e ACL iguais | [ensaiado] |
| F3 | edge → Go em `/functions/v1/<nome>`, não portada → proxy | 0 no proxy; paridade contra a publicada | [ensaiado] |
| F4 | Storage → Go `/storage/v1` + R2; fotos públicas por Worker | objetos e bytes iguais; assinada e privado testados | [ensaiado]; CDN [produção] |
| F5 | Auth → GoTrue open-source, mesma versão e JWT secret | roteiro de login 100% verde | [ensaiado] |
| F6 | Realtime open-source, depois Centrifugo + outbox | N clientes, reconexão e permissão provados | [ensaiado] + carga |
| F7 | clientes, segredos, webhooks | tabela "como troca e como desfaz" por app | — |
| F8 | volta por replicação reversa | 0 diferença, tempo medido | [ensaiado] |
| F9 | corte, ≥7 dias de volta, desligar | 7 dias sem tráfego no velho + dump final | — |

Borda: Cloudflare em nuvem cinza [produção], laranja depois [recomendado]. Front: fica na Vercel, nginx na VPS ou Cloudflare Pages [recomendado]. F3–F6 em paralelo; porte fiel antes, reescrita idiomática depois da virada.
Versões em 2026-11-30 (confira): Traefik 3.8, Centrifugo 6.10, PostgREST 16, GoTrue (`supabase/auth`) 2.199, Postgres 19 (na migração, a do provedor), WAL-G 3.0.

## Fluxo

Cada tarefa de código segue a skill `programar`; trocar o que já funciona segue a `migrar`.

1. **Contexto:** `docs/PLANO.md`, `AGENTS.md`, infra existente. Pergunte só quem opera, janela proibida e orçamento de horas.
2. **Diagnóstico:** top 20 do `pg_stat_statements`, conexões, egress, limites, funções e chamadores. "Ficar / meio-termo / migrar" com a recomendada; sem motivo forte, ficar.
3. **Plano** em `docs/ESCALAR.md`: inventário, alvo, fases com saída e volta, custo mensal e de horas, janela proibida. OK do usuário.
4. **Fase a fase:** fecha só com a saída provada (comando + resultado, lista ✅/🟡/❌ com "como verificar").
5. **Corte e período de volta** pelo roteiro da `migrar`, com OK explícito.

## Onde está o detalhe

`references/backend-go.md` (API Go) · `references/tempo-real.md` · `references/infra-vps.md` (VPS, Traefik, Postgres, backups, alertas, arquivos, Cloudflare, front) · `references/migracao.md` (saída do Supabase fase a fase) · `assets/` (`stack-servico.yml`, `stack-traefik.yml`, `postgresql-paridade.conf`, `nginx-spa.conf`, `checklist-vps.md`; ajuste os `<marcadores>`). Schema, índice, RLS: skill oficial `supabase-postgres-best-practices`; config de servidor e regras daqui vencem.

## Armadilhas

Método: `<skills>/migrar/SKILL.md`. Específicas (detalhe em `references/infra-vps.md`):

1. **Serviço em 2 redes overlay sem `traefik.swarm.network`:** 504 de exatos 30 s (~1.200 numa semana).
2. **`pg_net` ausente e `archive_command ... || true` falham em silêncio.**
3. **`docker image prune` apagou a imagem do banco** em uso; só falhou no reinício seguinte.
4. **`docker service update` não versionado** some no próximo `stack deploy`: corrija serviço **e** arquivo.
5. **GoTrue sem `GOTRUE_RATE_LIMIT_HEADER`** não limita nada por IP atrás do proxy.

## Aprender e mensagem final

Chaves `web.infra.*`, pela seção "Aprender" da `estudio`; registre `entregue "web escalar <projeto>"`. Resumo pelo `metodo.md`, com grau de prova e pendências (corte, DNS, segredos, ensaio real).
