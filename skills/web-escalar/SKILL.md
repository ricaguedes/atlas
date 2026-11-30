---
name: web-escalar
description: 'Leva um sistema web do MVP (Supabase + Vercel) para infraestrutura própria sem parar: backend Go, Postgres próprio com PITR, tempo real (Centrifugo), VPS com Docker Swarm + Traefik, borda Cloudflare e front na VPS opcional. Use em "sair do Supabase", "migrar para VPS", "backend próprio", "self-host", "tempo real lento", "estourou o limite do plano", "migrate off Supabase", "self-host Postgres", "move to a VPS". Não use para começar projeto novo.'
---

# web-escalar — fase 2: infraestrutura própria sem parar o sistema

Fase 2 do `planejamento-projeto-web`.
`<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Contexto: `estudio.py mostrar`, se ainda não rodou nesta conversa. Perguntar, decidir, delegar em frentes e provar: `<skills>/estudio/references/metodo.md` (infra, banco e dinheiro são trabalho crítico: papel forte no plano e na revisão).

**Grau de prova** (diga sempre ao recomendar): **[produção]** rodou num sistema real · **[ensaiado]** ensaiado com volume real ou teste de carga, sem virada completa · **[recomendado]** boa prática, não vivida no caso de origem.

## Regras de ouro (nenhuma preferência desliga)

1. **Meça antes de trocar.** `pg_stat_statements`, CPU *steal*, p95 por rota, conexões. O desperdício costuma ser polling e consulta, não servidor pequeno (o tempo real era 31% do banco num banco a 7% de 1 núcleo).
2. **O método é da skill `migrar`** (`<skills>/migrar/SKILL.md`): estrangulamento, chave por fase, paridade contra o publicado, config copiada, efeito externo desligado fora da produção, ensaio de ida e volta, GO/NO-GO e OK do usuário. Aqui só o que é de Supabase/VPS.
3. **Mantenha o protocolo, não os clientes:** caminhos do SDK (`/rest/v1`, `/auth/v1`, `/storage/v1`, `/functions/v1`, `/realtime/v1`) num host só e mesmo JWT secret; PostgREST e GoTrue open-source na mesma versão do provedor. Não reescreva login nem API de dados.
4. **Regra de dinheiro mora no banco** (função SQL, fonte única). O Go orquestra e fala com terceiros.
5. **Outbox sempre:** aviso e tarefa nascem na mesma transação do fato. Gatilho de banco nunca faz HTTP; domínio não chama domínio por HTTP; nada responde 200 com erro.
6. **Efeito cego (mensagem, cobrança, nota) tem 1 tentativa;** ambíguo vira `incerto` para humano. Portão de efeitos em `teste` por padrão, `vivo` só amarrado ao banco de produção (`references/backend-go.md`).
7. **Toda rota com limite de corpo e prazo de leitura; segurança falha fechada.** Liveness não olha o banco; readiness olha banco, worker e segredos.
8. **Tempo real por porta única; o aviso leva só IDs; o handler só invalida cache.**
9. **Só 22/80/443 abertos.** Nenhum serviço interno publica porta: o ingress do Swarm passa por cima do ufw.
10. **Backup só existe com restore automático testado nesta semana e chave de cifra fora da VPS. Alerta só existe se um teste chegou a uma pessoa**, e alguém fora da VPS vigia a VPS.
11. **Tudo nasce de commit** (`git archive`, checkout limpo, `set -o pipefail`). Script de produção simula por padrão, guarda o "antes", aplica com `--valer` e imprime o desfazer.

## Quando escalar (e quando não)

Escale quando houver motivo de **controle, limite ou desempenho**, raramente economia (no caso de origem a conta era ~US$ 25/mês; a migração levou meses):
- limite de plano ou robô já derrubou produção (plano grátis da Vercel: um robô deixou **todos** os projetos da conta em 402);
- desempenho que não dá para ajustar (config do Postgres, extensões, pooler, runtime de edge);
- tempo real sem recuperação após queda ou pesando no banco;
- lógica espalhada entre edge, `pg_net` e cron, sem lugar único; dados, segredos e logs sob controle próprio;
- já existe VPS operada e **alguém (pessoa ou agente) para operar com disciplina**.

Não escale (ainda): vale `<skills>/migrar/SKILL.md` §Quando NÃO migrar (ninguém opera, pico sazonal, produto instável, sem como comparar); aqui, sobretudo se não há ambiente de teste.
**Meio-termo:** fique no Supabase e tire só o que dói (API Go ao lado, falando com o mesmo banco). É a F3 parando antes do corte.
**Hardware:** 4 vCPU / 16 GB / 200 GB NVMe atende PME de ~3–4 req/s com folga. Separe o banco só com >50% de CPU constante, >150 conexões ou >6 GB de RAM.

## Arquitetura alvo

| Peça do Supabase/Vercel | Substituto próprio | Prova |
|---|---|---|
| Postgres gerenciado | Postgres próprio (mesma versão maior), imagem com extensões, config igual ao provedor | [produção] nos serviços da VPS; banco principal [ensaiado] |
| PostgREST, Auth | PostgREST e GoTrue open-source, mesma versão, mesmo JWT secret | [ensaiado] |
| Edge functions | API Go em `/functions/v1/<nome>`; não portada → proxy para a edge | [ensaiado] |
| Storage | Go com API `/storage/v1` compatível + S3 sem egress (R2); fotos públicas por Worker de CDN | [ensaiado]; CDN [produção] |
| Realtime | 1º Realtime open-source (compatível), depois Centrifugo + outbox no Postgres | [ensaiado], teste de carga |
| `pg_net`, `pg_cron`, automações | fila no Postgres (`SKIP LOCKED`), agenda com advisory lock, inbox de webhooks, em Go | [ensaiado] |
| Vault | tabela de segredos com RLS só `service_role` + docker secrets | [ensaiado] |
| Backups, PITR | dump horário + WAL contínuo + base diária, cifrados fora da VPS, restore semanal | [produção] |
| Painel e alertas do provedor | painel próprio com 2FA, alertas no cron, monitor externo com heartbeat | [produção] |
| Hospedagem | VPS + Docker Swarm (1 nó) + Traefik v3 | [produção] |
| Borda | Cloudflare DNS em nuvem cinza; proxy laranja depois | cinza [produção]; laranja [recomendado] |
| Front na Vercel | fica na Vercel, ou nginx na VPS, ou Cloudflare Pages | [recomendado] |

Versões em 2026-11-30 (confira antes de fixar): Traefik 3.8, Centrifugo 6.10, PostgREST 16, GoTrue (`supabase/auth`) 2.199, Postgres 19 (o caso rodou 17; na migração use a versão maior do provedor), WAL-G 3.0.

## Fluxo

1. **Contexto.** Leia `docs/PLANO.md`, `AGENTS.md`/`CLAUDE.md` e o que já existe de infra. Pergunte só o que faltar: quem opera, janela proibida, orçamento de horas.
2. **Diagnóstico.** Meça (top 20 do `pg_stat_statements`, conexões, egress, limites do plano, quantas funções e chamadores). Apresente "ficar / meio-termo / migrar" com a recomendada e o porquê. Sem motivo de controle, limite ou desempenho, recomende ficar.
3. **Plano.** Grave `docs/ESCALAR.md`: inventário (F0), arquitetura alvo (tabela acima), fases com critério de saída e volta, ambientes, custo mensal e de horas, janela proibida. Peça OK.
4. **Executar fase a fase.** Cada fase só fecha com o critério de saída provado (comando + resultado no `docs/ESCALAR.md`, lista viva ✅/🟡/❌ com "como verificar").
5. **Corte e período de volta** pelo roteiro da `migrar`, só com OK explícito do usuário.
6. **Aprender** (ver abaixo).

Fases da saída do Supabase (o método de cada uma está na `migrar`):

| Fase | O que | Sai quando |
|---|---|---|
| F0 | inventário por projeto e mapa de consumidores | lista viva; recontada após 1–2 semanas |
| F1 | VPS, Swarm, Traefik, Postgres, backups, painel, alertas | restore de teste verde, PITR testado, alerta recebido |
| F2 | cópia do banco + conversão do que só existe no Supabase | contagens, políticas e ACL iguais à produção |
| F3 | API Go ao lado com proxy, função por função | 0 funções caindo no proxy; paridade verde contra a publicada |
| F4 | storage espelhado + API compatível | objetos e bytes iguais por bucket; assinada e privado testados |
| F5 | GoTrue próprio | roteiro de fluxos de login 100% verde |
| F6 | tempo real próprio | N clientes, reconexão e permissão por usuário provados |
| F7 | clientes, segredos, webhooks de terceiros | tabela por app com "como troca e como desfaz" |
| F8 | volta por replicação lógica reversa | ensaio com 0 diferença e tempo medido |
| F9 | corte, ≥7 dias de volta possível, desligar | 7 dias sem tráfego no host velho + dump final guardado |

F3–F6 correm em paralelo. Porte fiel com teste dourado primeiro; reescrita idiomática só depois da virada.

## Onde está o detalhe

- `references/backend-go.md`: leia ao criar ou portar a API Go (estrutura, proxy, JWT, pgx, fila, efeitos, paridade, testes).
- `references/tempo-real.md`: leia ao escolher ou trocar o motor de tempo real.
- `references/infra-vps.md`: leia ao montar ou mexer na VPS, Traefik, Postgres, backups, alertas, Cloudflare ou front na VPS.
- `references/migracao.md`: leia ao planejar a saída do Supabase (inventário, cópia, storage, auth, clientes, ida e volta) ou estimar prazo.
- Postgres (schema, índice, RLS): skill oficial `supabase-postgres-best-practices` (ver `planejamento-projeto-web` fase 4); a config de servidor e as regras daqui vencem.
- `assets/`: `stack-servico.yml` (serviço atrás do Traefik), `stack-traefik.yml` (flags que evitam 502/504), `postgresql-paridade.conf`, `nginx-spa.conf`, `checklist-vps.md`. Copie e ajuste os `<marcadores>`.

## Armadilhas

As de método (inventário que mente para menos, ambiente de teste gravando de verdade, ACL antiga na cópia, teste de banco que pula, host que desloga todo mundo, build promovido sem a env nova) estão em `<skills>/migrar/SKILL.md`; os números do caso estão em `references/migracao.md`. As específicas:

1. **Serviço em 2 redes overlay sem `traefik.swarm.network`:** 504 de exatos 30 s (~1.200 numa semana).
2. **`pg_net` ausente e `archive_command ... || true` falham em silêncio:** webhook que nunca sai, PITR que não guarda nada.
3. **`docker image prune` apagou a imagem do banco** em uso: só falhou no reinício seguinte. Tag fixa referenciada e conferência antes de reboot.
4. **Correção feita com `docker service update` e não versionada** some no próximo `stack deploy` (porta reabriu, bind do PITR sumiu). Corrija serviço **e** arquivo.
5. **GoTrue sem `GOTRUE_RATE_LIMIT_HEADER` não limita nada por IP** atrás do proxy.

## Aprender e mensagem final

Chaves `web.infra.*` (ex.: `web.infra.hospedagem`, `web.infra.front`). Pediu ("sempre", "nunca") ou corrigiu: `estudio.py aprender` na hora; escolheu uma vez: `--candidata` **antes** do `entregue "web escalar <projeto>"` (regra na seção "Aprender" da `estudio`). Resumo final pelo `metodo.md` (com o grau de prova e o que ficou pendente: corte, DNS, segredos, ensaio real); `Aprendi:` só para preferência firme.
