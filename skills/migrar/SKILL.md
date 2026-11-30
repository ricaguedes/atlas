---
name: migrar
description: 'Método para migrar o que já funciona sem parar e com volta atrás: banco, provedor, infra, framework, linguagem, serviço, API, tela ou cálculo. Use para "migrar X para Y", "migração", "trocar X por Y sem parar", "estrangulamento", "teste de paridade", "migration sem downtime", "migrate", "strangler fig", "replatform", "zero-downtime", "cutover", "rollback plan". Saída de Supabase/Vercel para servidor próprio: skill web-escalar. Não serve para feature nova, bug pontual nem reescrever texto.'
---

# Migrar sem parar (estrangulamento, paridade, volta)

Base comum do pacote.

`<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py` (Windows: `python`). Contexto: `estudio.py mostrar`, se ainda não rodou nesta conversa. Esta skill é a **dona do método** de migração; a skill de cada destino aponta para cá e guarda só o específico dela (sair de backend gerenciado para infra própria: `<skills>/web-escalar/SKILL.md`). Pergunte só a decisão do usuário (escopo, porte fiel × reescrever, GO, data de remoção); fato se descobre no código e nos logs. Como perguntar, decidir, delegar e provar: `<skills>/estudio/references/metodo.md` (migração é trabalho crítico: papel forte no plano e na revisão).

## Regras de ouro

1. **Nada desliga antes de o substituto estar provado.** O novo nasce ao lado, com nome próprio; o antigo não é editado (no máximo ganha medição).
2. **Mantenha o protocolo, não os clientes:** mesmos caminhos, formato e segredo de assinatura. O cliente troca uma variável, não código.
3. **Volta em toda fase, numa chave** lida num ponto só (config, tabela, mapa de rotas), padrão **desligada**. Desligar = voltar ao antigo sem deploy.
4. **A volta fica pronta e ensaiada antes da ida.** Dado fresco (dump, delta final) é o último passo.
5. **Paridade contra o que está rodando, não contra o repositório.** Produção tem hotfix sem commit; o repositório tem código nunca publicado.
6. **Mesma entrada → mesma saída → mesmo efeito.** Diferença aceita só com motivo escrito (o antigo estava errado). 0×0 não é prova.
7. **Porte fiel primeiro, melhoria depois**, com decisão registrada. Trocar a infra e reescrever a regra ao mesmo tempo multiplica os bugs do dia.
8. **Inventário por consumidor, não por repositório**, recontado em 1–2 semanas. Estime a cauda em 2–3× o porte.
9. **Copie a configuração, não só os dados:** fuso, collation, timeouts, permissões, limites, extensões, segredos.
10. **Fora da produção, efeito externo desligado por padrão** (mensagem, e-mail, cobrança, nota fiscal). O modo vivo só liga se a config bater com o destino vivo.
11. **Na convivência, mudou o antigo, muda o novo no mesmo trabalho**, ou o item volta para o antigo com o motivo anotado.
12. **Schema só cresce até a janela de volta fechar** (expand-contract): sem RENAME, troca de tipo ou DROP no período.
13. **GO/NO-GO automatizado**, troca em fases com confirmação, log e "desfazer" de cada passo. Ensaie com volume real até a janela caber no teto. Produção só com OK explícito do usuário; agente nunca publica nem aplica em produção sozinho.
14. **Prove os canais:** restore testado, alerta recebido por uma pessoa, teste que não pulou (SKIP conta como falha).
15. **O antigo sai com data:** zero uso medido por N dias, cópia final guardada, chave e código morto removidos.

## Quando NÃO migrar (ainda)

- Ninguém vai operar o novo (backup, alerta, atualização de segurança às 3 h). Gerenciado barato costuma vencer.
- A economia não paga o trabalho e não há dor de controle ou desempenho medida. Moda não é motivo.
- Pico sazonal ou lançamento à frente: marque as janelas proibidas no calendário antes de estimar.
- O sistema muda de forma todo dia: cada mudança vira deriva a portar de novo. Estabilize primeiro.
- Não há como comparar saídas: construa a medição antes (sem paridade não há prova).
- **Saída intermediária:** tire só o que dói (as rotas pesadas atrás de um proxy) e pare antes do corte.

## Tamanho

- **Pequena** (uma função, rota, tela ou cálculo, consumidores conhecidos): fases 0, 2, 3, 4, 6 e 8 em versão curta. A chave substitui o ensaio; o período de volta é a chave ligada por um ciclo de uso.
- **Grande** (banco, provedor, linguagem, framework): todas as fases, com as references.

## Fluxo (cada fase só termina com a saída cumprida)

**0. Mapear consumidores.** Quem chama, lê e grava: telas, outros apps, automações, cron, gatilhos, terceiros (webhooks), apps de loja e desktop com URL embutida, URLs gravadas em dados. Regra duplicada vira consolidação.
→ *Saída:* mapa "quem usa o quê" com onde está cada chamada; nada marcado "o sistema".

**1. Inventário real com margem.** Conte no que está rodando (publicado, agendado, chamado nas últimas 24 h e 7 dias), não no repositório. Item com 0 uso em 30 dias é arquivado, não portado.
→ *Saída:* `assets/inventario.md` preenchido com "como verificar" por item, recontagem marcada e estimativa com faixa (leia `references/estimativa.md`).

**2. Construir ao lado.** Fundação antes (backup com restore testado, alerta com canal provado). O novo roda sobre uma **cópia** dos dados, com efeitos em modo teste e permissões iguais às da origem. Porte em blocos de dependência; dinheiro por último, com verificação independente.
→ *Saída:* o novo responde no ambiente de teste; nenhuma peça antiga mudou.

**3. Chave liga/desliga.** Uma por unidade (rota, função, tela, área), lida num ponto: roteador com mapa "migrados" (o resto passa pelo proxy para o antigo), abstração com duas implementações, ou URL base em variável. Cada chave tem dona e data de remoção.
→ *Saída:* teste provando que desligar devolve o comportamento antigo.

**4. Paridade.** Antes, meça o antigo (tempo, nº de chamadas e consultas): sem número de antes não há "igual ou melhor". Teste automatizado com casos reais e bordas, nos níveis que se aplicam (leia `references/paridade.md`); `scripts/comparar.py` compara dois alvos com a mesma entrada. Veja cada teste ficar vermelho uma vez (troque a saída esperada): teste que nunca falhou não prova nada. Depois, modo sombra com tráfego real.
→ *Saída:* verde **com volume**; diferenças aceitas listadas com motivo; mapa "portados" × "ainda no antigo, motivo" cobrindo 100% do inventário.

**5. Ensaio de ida e volta.** Em ambiente descartável e isolado, com volume e permissões de produção e escrita contínua durante o ensaio. Dados: `references/dados.md`.
→ *Saída:* `assets/runbook.md` preenchido, tempo de cada fase medido, volta com 0 diferença, dois ensaios gerais verdes.

**6. Troca com GO/NO-GO.** Leia `references/troca-e-volta.md`. Checagem automática só leitura → fases com confirmação → clientes → terceiros → conferência. Serviço sem estado: canário (% ou consumidor por consumidor) comparado ao controle.
→ *Saída:* conferência pós-troca verde; critérios de abortar definidos antes e não disparados.

**7. Período de volta.** Antigo atualizado pelo novo (réplica travada ou chave), vigia diário, nada de melhoria nem schema destrutivo. Mínimo: 7 dias para infra e banco; um ciclo de negócio completo para cálculo (fechamento, cobrança).
→ *Saída:* N dias sem incidente aberto e sem divergência no vigia.

**8. Remover o antigo com data.** Marque a data ao ligar (comentário no código antigo e no mapa). Na data: zero tráfego nos logs, cópia final guardada (90 dias), segredos antigos revogados, chave e código removidos, documentação atualizada.
→ *Saída:* nada aponta para o antigo; nenhuma chave vencida no código.

## Armadilhas (as mais caras)

- **Inventário que mente para menos:** outros apps usavam o mesmo backend; funções +50%, arquivos ×2, URLs gravadas ×3,5.
- **Ambiente de teste gravando ou enviando de verdade:** a variável do banco apontava para produção por semanas; a cópia disparava mensagem e cobrança reais.
- **Cópia exposta = produção exposta:** permissões antigas na cópia deixaram o papel anônimo ler segredos. Iguale permissões a cada atualização da cópia.
- **Padrões diferentes no destino** (fuso, collation, JIT, timeout por papel, proteção contra DELETE sem filtro) mudam resultado sem erro.
- **Verde falso:** testes de banco que pulam em silêncio (centenas de SKIP com saída "ok"); sombra 0×0; comparar o novo consigo mesmo.
- **Novo atrás do antigo:** outras frentes mudaram o antigo durante o porte (dezenas de itens defasados em dias). Sem teste por hash da fonte, a troca desfaria correções.
- **Falha silenciosa:** peça da origem sem substituto que engolia erro (chamada HTTP de dentro do banco, job). Use substituto com a mesma assinatura gravando numa fila.
- **Build trocado sem a config do ambiente:** o próximo deploy voltou para o antigo. Na volta, grave a config antiga; apagar a variável faz o padrão do código cair no novo.
- **Identidade presa ao host:** nome de cookie/sessão, callback de OAuth e CORS mudam com o domínio; todo mundo deslogado. Fixe antes do corte e mantenha o callback antigo.
- **"Parar os clientes" não para o banco:** transações em voo seguem gravando; sequências e DDL não replicam; o dump leva a trava junto.

## Entregar

Antes, revisor forte de contexto limpo (`metodo.md` §Revisor). Estado por fase (feito, saída comprovada, pendente), resultado da paridade (casos, aceitas com motivo, dias de sombra), tempos do ensaio, chaves com data de remoção, e o que falta (corte, período de volta, remoção). No fim, pela `estudio`: `aprender` o que o usuário decidiu sobre migrações e `entregue "migrar <alvo> <caminho do runbook>"`.
