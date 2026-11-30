---
name: migrar
description: 'Método para migrar o que já funciona sem parar e com volta atrás: banco, provedor, infra, framework, linguagem, serviço, API, tela ou cálculo. Use para "migrar X para Y", "migração", "trocar X por Y sem parar", "estrangulamento", "teste de paridade", "migration sem downtime", "migrate", "strangler fig", "replatform", "zero-downtime", "cutover", "rollback plan". Saída de Supabase/Vercel para servidor próprio: skill web-escalar. Não serve para feature nova, bug pontual nem reescrever texto.'
---

# Migrar sem parar (estrangulamento, paridade, volta)

Base comum do pacote.

`<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py` (Windows: `python`). Contexto: `estudio.py mostrar`, se ainda não rodou nesta conversa. Esta skill é a **dona do método**; a de cada destino guarda só o específico (backend gerenciado → infra própria: `<skills>/web-escalar/SKILL.md`). Pergunte só decisões (escopo, porte fiel × reescrever, GO, data de remoção); fato se descobre no código e nos logs. Método de trabalho: `<skills>/estudio/references/metodo.md` (migração = trabalho crítico).

## Regras de ouro

1. **Nada desliga antes de o substituto estar provado.** O novo nasce ao lado; o antigo só ganha medição.
2. **Mantenha o protocolo** (caminhos, formato, segredo de assinatura): o cliente troca uma variável, não código.
3. **Volta em toda fase, numa chave** lida num ponto só, padrão **desligada**, **ensaiada antes da ida**. Dado fresco é o último passo.
4. **Paridade contra o que está rodando, não contra o repositório:** mesma entrada → mesma saída → mesmo efeito; diferença aceita só com motivo escrito; 0×0 não é prova.
5. **Porte fiel primeiro, melhoria depois** (infra e regra trocadas juntas multiplicam os bugs do dia).
6. **Inventário por consumidor**, recontado em 1–2 semanas; cauda = 2–3× o porte.
7. **Copie a configuração, não só os dados:** fuso, collation, JIT, timeouts, permissões, limites, extensões, segredos.
8. **Fora da produção, efeito externo desligado por padrão;** modo vivo só se a config bater com o destino vivo (caso real: a cópia apontou para produção por semanas e disparou mensagens e cobranças reais).
9. **Na convivência, mudou o antigo, muda o novo no mesmo trabalho**, ou o item volta para o antigo com motivo.
10. **Schema só cresce até a janela de volta fechar** (expand-contract).
11. **GO/NO-GO automatizado**, fases com confirmação, log e desfazer por passo. Produção só com OK explícito do usuário; agente nunca aplica em produção sozinho.
12. **Prove os canais:** restore testado, alerta recebido por uma pessoa, teste que não pulou (SKIP = falha).
13. **O antigo sai com data** (fase 8).

## Quando NÃO migrar (ainda)

Ninguém vai operar o novo (backup, alerta, segurança às 3 h); economia sem dor medida de controle ou desempenho; pico sazonal ou lançamento à frente (marque as janelas proibidas antes de estimar); sistema mudando de forma todo dia; sem como comparar saídas (construa a medição antes). **Saída intermediária:** tire só o que dói (rotas pesadas atrás de um proxy) e pare antes do corte.

## Tamanho

**Pequena** (função, rota, tela ou cálculo com consumidores conhecidos): fases 0, 2, 3, 4, 6 e 8 curtas; a chave substitui o ensaio; o período de volta é a chave ligada por um ciclo de uso. **Grande** (banco, provedor, linguagem, framework): todas, com as references.

## Fluxo (cada fase só termina com a saída cumprida)

0. **Mapear consumidores** (telas, outros apps, automações, cron, gatilhos, webhooks, apps com URL embutida, URLs gravadas em dados) → mapa "quem usa o quê" com onde está cada chamada; nada marcado "o sistema".
1. **Inventário pelo que roda** (publicado, agendado, chamado em 24 h e 7 dias; 0 uso em 30 dias = arquivar) → `assets/inventario.md` com "como verificar" e estimativa com faixa (`references/estimativa.md`).
2. **Construir ao lado:** fundação antes (restore testado, alerta provado); o novo sobre **cópia** dos dados, efeitos em teste, permissões iguais; dinheiro por último, com verificação independente → o novo responde no teste; nada antigo mudou.
3. **Chave por unidade** (rota, função, tela), lida num ponto (mapa "migrados" + proxy, duas implementações ou URL em variável), com dona e data de remoção → teste provando que desligar devolve o antigo.
4. **Paridade:** meça o antigo antes (tempo, chamadas, consultas); casos reais e bordas nos níveis que se aplicam (`references/paridade.md`, `scripts/comparar.py`); veja cada teste ficar vermelho uma vez; depois sombra → verde **com volume**, aceitas com motivo, "portados" × "ainda no antigo" cobrindo 100% do inventário.
5. **Ensaio de ida e volta** descartável e isolado, com volume, permissões de produção e escrita contínua (`references/dados.md`) → `assets/runbook.md` preenchido, tempos medidos, volta com 0 diferença, dois ensaios gerais verdes.
6. **Troca com GO/NO-GO** (`references/troca-e-volta.md`); serviço sem estado: canário → conferência pós-troca verde, critérios de abortar não disparados.
7. **Período de volta:** antigo atualizado pelo novo, vigia diário, sem melhoria nem schema destrutivo; ≥7 dias para infra e banco, um ciclo de negócio para cálculo → N dias sem incidente nem divergência.
8. **Remover o antigo** na data marcada ao ligar: zero tráfego, cópia final 90 dias, segredos revogados, chave e código removidos → nada aponta para o antigo.

## Armadilhas (as mais caras)

- **Inventário que mente para menos:** outros apps no mesmo backend; funções +50%, arquivos ×2, URLs gravadas ×3,5.
- **Cópia exposta = produção exposta:** ACL antiga deixou o anônimo ler segredos; iguale permissões a cada atualização da cópia.
- **Novo atrás do antigo:** outras frentes mudaram dezenas de itens durante o porte; sem hash da fonte, a troca desfaria correções.
- **Falha silenciosa:** peça sem substituto que engolia erro (HTTP de dentro do banco, job): substituto com a mesma assinatura gravando numa fila.
- **Identidade presa ao host** (cookie, callback OAuth, CORS) e **build trocado sem a config**: ver `references/troca-e-volta.md`.

## Entregar

Revisor forte de contexto limpo antes (`metodo.md` §Revisor). Estado por fase, paridade (casos, aceitas, dias de sombra), tempos do ensaio, chaves com data de remoção, o que falta. Pela `estudio`: `aprender` as decisões do usuário e `entregue "migrar <alvo> <caminho do runbook>"`.
