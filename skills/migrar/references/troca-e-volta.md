# Troca e volta: o dia do corte, abortar, rollback e convivência

Leia nas fases 5 a 8. Preencha `assets/runbook.md` com o que está aqui; o runbook é o que se executa no dia, não esta página.

## Antes do dia

- **Congelamento:** com o escopo fechado, produção recebe só bug, segurança e regra legal. Automações congelam 7 dias antes; código de produção, 3 dias antes; nenhum push até T+24 h.
- **Janela:** horário de menor tráfego medido, fora de janelas proibidas (fechamento, campanha, feriado prolongado), longe de jobs pesados (começar em hh:05 evita o backup horário), com quem decide e quem opera acordados.
- **Teto definido antes:** quanto tempo de escrita parada é aceitável. Ensaie até a soma das fases caber nele com folga.
- **Dois ensaios gerais verdes** com volume real + uma confirmação com dump de no máximo 72 h.
- **Clientes prontos sem publicar:** builds feitos, config de cada ambiente preparada (produção **e** pré-visualização, CI, config remota dos apps), lista de webhooks de terceiros com a regra de reenvio de cada um.
- **Aviso** aos usuários e a quem integra (horário, duração esperada, o que muda).
- **Revisão independente** do plano com olhares novos (segurança, corretude, operação, clientes, volta). No caso real, um plano "pronto" ainda tinha 74 achados, 18 bloqueantes.

## GO/NO-GO automatizado

Um script **só leitura** (`antes`) que lista FALHAS; qualquer bloqueante = NO-GO. A decisão humana final é registrada com hora. Exemplos de checagem:

- 0 itens do inventário ainda roteados para o antigo (ou cada um com motivo aceito).
- Paridade e sombra verdes, com volume, na data.
- Segredos completos no destino, conferidos **por hash** (nunca exibir valor); nenhuma config com valor de exemplo.
- Backup do destino instalado e restore de teste verde; alerta com canal provado (a mensagem de teste chegou a uma pessoa).
- Imagem/artefato do destino fixo e protegido de limpeza automática.
- Timeouts do proxy ≥ upload mais lento; CORS, compressão e health checks respondendo.
- Volta pronta: slot/assinatura testados no ensaio, script de volta presente, config antiga gravada.
- Espelhamentos que não podem continuar depois de ligar (cópia de arquivos com `sync`) desligados no plano.

## Execução

- Script com **fases nomeadas**, simulação por padrão, **confirmação digitada** em cada fase, log por fase, rodando numa sessão que sobrevive à queda da conexão (`tmux`/`screen`).
- Depois de **cada** passo: health e rotas críticas respondem o mesmo código de antes; diferente = para e imprime o desfazer daquele passo.
- Marcador gravado ao começar a ligar (ex.: `LIGAR_INICIADO`): ele decide sozinho qual volta usar.

| fase | faz | prova de saída | tempo de referência |
|---|---|---|---|
| congelar | trava de escrita reversível na origem, agendamentos desligados com o estado guardado | escrita **falha** de verdade; foto de contagem por tabela | 3 s |
| copiar | dump / delta final | foto pós-cópia idêntica à do congelamento | 12 s local, 40–100 s rede |
| restaurar | em banco novo: dados → reescritas → índices → ANALYZE | sem erro no log; contagens batem | 122 s |
| converter | ajustes pós-restore, slot da volta **antes** de religar | conferência por tabela verde | 10 s |
| replicar volta | assinatura novo → antigo | atraso 0 com escrita de teste | 10 s |
| ligar | config dos serviços, rotas, entrega de efeitos ligada, agendamentos | serviços básicos verdes; se não, **para** aqui | 3–4 min |
| clientes | promover builds + config juntos, apps, automações | cada cliente confirmado na tabela | 3–5 min |
| terceiros | trocar URLs de webhook, reenviar o que falhou | reenvios processados | conforme o provedor |
| conferir | paridade de dados, fluxos críticos pela tela, logs | lista verde assinada | — |

Escrita parada no caso real: 5–7 min de banco (5–12 min nas variações ensaiadas), mais 3–5 min de clientes.

## Abortar

Critérios escritos **antes**, não decididos no calor:

- Uma conferência diverge, ou uma fase passa de 2× o tempo ensaiado.
- Erro 5xx, latência ou fila acima do limite combinado com o controle.
- Qualquer passo fora do runbook seria necessário.

Custo: abortar **antes de ligar** é destravar a origem (0,6 s no caso real; nada mudou). **Depois de ligar** é a volta completa (abaixo).

## Rollback depois de ligar

1. Parar a escrita no novo de verdade: banco em somente leitura + encerrar sessões (parar os clientes não para transações em voo).
2. Esperar atraso de replicação 0; conferir contagens dos dois lados.
3. Sequências à frente do maior id; arquivos criados desde a troca copiados de volta.
4. Destravar a origem, religar agendamentos com o estado guardado.
5. Clientes de volta: **gravar** a config antiga (nunca apagar a variável: o padrão do código pode já ser o novo), promover os builds anteriores.
6. Terceiros: URL antiga de volta e reenvio do que caiu.

Caso real: 2,7 s de banco + ~15 min de clientes. Ensaie a volta com o mesmo rigor da ida.

## Clientes: uma linha por cliente

| cliente | como aponta | como troca | como desfaz | quem confirma |
|---|---|---|---|---|

- **Front web:** promover o build **e** a config do ambiente juntos; só o build = o próximo deploy volta para o antigo. Site gerado estaticamente é construído **depois** que o destino tem os dados.
- **Abas abertas:** uma marca de troca faz a aba antiga recarregar sozinha; erro 5xx na renovação de sessão durante a janela não pode deslogar.
- **Sessão:** nome de cookie/chave de sessão fixado antes do corte (costuma derivar do host); mesmo segredo de assinatura de token. Trocar o segredo exige nova versão de todo app de loja que o embute.
- **OAuth:** callback novo cadastrado **sem remover o antigo** (a volta precisa dele). Provedor que só mostra hash do segredo: gere um novo antes.
- **Apps nativos e desktop:** URL embutida no build, atualização remota ou de loja; versão antiga sem atualização continua chamando o host velho.
- **Automações:** troca de URL em massa com backup antes; reprocessar as execuções que falharam na janela.
- **Webhooks de terceiros:** cada provedor tem sua regra. Alguns só reenviam para o mesmo endpoint (troque a URL do existente e use o reenvio, não crie outro); outros seguram uma fila que se libera por chamada.

## Retardatários

- Meça no dia anterior quem ainda chama o host velho (abas, apps sem atualização, automações, terceiros).
- Com o antigo como réplica travada, eles **leem dado fresco e não gravam**.
- Encaminhador fino no antigo para o novo só depois de zerar o roteamento novo → antigo (senão vira laço), com a mesma checagem de autenticação do original.

## Blue-green e canário

- Serviço sem estado: blue-green (dois ambientes, o roteador troca, o anterior fica quente para a volta) ou canário por degraus (ver paridade). A volta é o roteador.
- O banco é o ponto difícil: as duas versões precisam funcionar com o mesmo schema (expand-contract) durante toda a troca.

## Período de volta (convivência)

- Mínimo 7 dias para infra e banco (10–14 dá mais calma); para regra de cálculo, um ciclo de negócio completo.
- Antigo como réplica viva travada; **vigia diário** de atraso, diferença de schema e contagens, com alerta.
- Toda migration pelo script "dois lados" (regras em dados: DDL nos dois lados, sem RENAME).
- Nada de melhoria no período: regras novas ficam em modo compatível e ligam por área depois que a janela fecha.
- Plano B opcional: cópia contínua novo → antigo e ensaio automático diário da volta, pagando o antigo por mais um mês.

## Desligar o antigo

- Só depois de N dias (ex.: 7) de **zero tráfego** nos logs do antigo; sem log, sem desligamento.
- Dump final guardado 90 dias; base de backup nova no destino logo depois da troca.
- Revogar segredos e chaves antigos; tirar callbacks e webhooks antigos.
- Remover chaves vencidas e código morto. Para a chave não ficar para sempre: data de remoção no código e um teste que falha depois da data (tempo-bomba); limite de chaves abertas por área.
- Itens "sem chamador" não se apagam no dia: desligue por chave e apague depois de 30 dias sem uso.
- Atualize mapa e documentação: o destino vira "o sistema".
