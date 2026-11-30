# Troca e volta: o dia do corte, abortar, rollback e convivência

Fases 5 a 8. O que se executa no dia é o `assets/runbook.md` preenchido.

## Antes do dia

- **Congelamento:** produção só recebe bug, segurança e regra legal. Automações congelam 7 dias antes; código, 3 dias antes; nenhum push até T+24 h.
- **Janela:** menor tráfego medido, fora de janelas proibidas, longe de jobs pesados (hh:05 evita o backup horário).
- **Teto de escrita parada definido antes;** ensaie até as fases caberem com folga. Dois ensaios gerais verdes + uma confirmação com dump de no máximo 72 h.
- **Clientes prontos sem publicar:** builds, config de cada ambiente (produção **e** pré-visualização, CI, config remota dos apps), webhooks de terceiros com a regra de reenvio de cada um.
- Aviso aos usuários e integradores; revisão independente do plano (segurança, corretude, operação, clientes, volta).

## GO/NO-GO automatizado

Script **só leitura** (`antes`) que lista FALHAS; bloqueante = NO-GO; decisão humana registrada com hora. Checa:
- 0 itens roteados para o antigo (ou cada um com motivo aceito); paridade e sombra verdes com volume.
- Segredos completos no destino, conferidos **por hash**; nenhuma config com valor de exemplo.
- Restore de teste verde; alerta com canal provado; imagem do destino fixa e fora da limpeza automática.
- Timeouts do proxy ≥ upload mais lento; CORS, compressão e health respondendo.
- Volta pronta (slot/assinatura testados, script presente, config antiga gravada); espelhamentos com `sync` desligados no plano.

## Execução

Fases nomeadas, simulação por padrão, **confirmação digitada** por fase, log por fase, em `tmux`/`screen`. Depois de **cada** passo, health e rotas críticas respondem o mesmo código de antes; diferente = para e imprime o desfazer. Marcador `LIGAR_INICIADO` decide qual volta usar.

| fase | faz | prova de saída | tempo (caso real) |
|---|---|---|---|
| congelar | trava de escrita reversível, agendamentos desligados com o estado guardado | escrita **falha**; foto de contagem por tabela | 3 s |
| copiar | dump / delta final | foto pós-cópia = foto do congelamento | 12 s local, 40–100 s rede |
| restaurar | banco novo: dados → reescritas → índices → ANALYZE | log limpo; contagens batem | 122 s |
| converter | ajustes pós-restore, slot da volta **antes** de religar | conferência por tabela verde | 10 s |
| replicar volta | assinatura novo → antigo | atraso 0 com escrita de teste | 10 s |
| ligar | config, rotas, entrega de efeitos, agendamentos | serviços básicos verdes; se não, **para** | 3–4 min |
| clientes | builds + config juntos, apps, automações | cada cliente confirmado | 3–5 min |
| terceiros | URLs de webhook, reenviar o que falhou | reenvios processados | conforme o provedor |
| conferir | paridade de dados, fluxos críticos, logs | lista verde assinada | — |

Escrita parada: 5–7 min de banco (5–12 nas variações ensaiadas) + 3–5 min de clientes.

## Abortar e voltar

Critérios escritos **antes**: uma conferência diverge; fase passa de 2× o tempo ensaiado; 5xx, latência ou fila acima do combinado; passo fora do runbook seria necessário.
- **Antes de ligar:** destravar a origem (0,6 s; nada mudou).
- **Depois de ligar** (2,7 s de banco + ~15 min de clientes; ensaie como a ida):
  1. Banco novo em somente leitura + encerrar sessões (parar clientes não para transações em voo).
  2. Atraso de replicação 0; contagens dos dois lados.
  3. Sequências à frente do maior id; arquivos novos copiados de volta.
  4. Destravar a origem, religar agendamentos com o estado guardado.
  5. Clientes: **gravar** a config antiga (nunca apagar a variável: o padrão do código pode ser o novo) e promover os builds anteriores.
  6. Terceiros: URL antiga e reenvio do que caiu.

## Clientes: uma linha por cliente

| cliente | como aponta | como troca | como desfaz | quem confirma |
|---|---|---|---|---|

- **Front web:** build **e** config do ambiente juntos (só o build = o próximo deploy volta ao antigo). Site estático é construído **depois** que o destino tem os dados.
- **Abas abertas:** marca de troca que recarrega a aba; 5xx na renovação de sessão durante a janela não pode deslogar.
- **Sessão:** nome de cookie/chave fixado antes do corte (costuma derivar do host); mesmo segredo de token (trocar exige nova versão de todo app de loja).
- **OAuth:** callback novo **sem remover o antigo**; provedor que só mostra hash do segredo: gere um novo antes.
- **Apps nativos e desktop:** endereço por config remota com reserva embutida; versão sem atualização segue chamando o host velho.
- **Automações:** troca de URL em massa com backup; reprocesse o que falhou.
- **Webhooks:** alguns só reenviam ao mesmo endpoint (troque a URL do existente e use o reenvio); outros liberam fila por chamada.

## Retardatários

Meça na véspera quem chama o host velho. Com o antigo como réplica travada, eles **leem dado fresco e não gravam**. Encaminhador fino antigo → novo só depois de zerar o roteamento novo → antigo (senão laço), com a mesma autenticação.

## Período de volta

- Mínimo 7 dias para infra e banco (10–14 dá mais calma); para cálculo, um ciclo de negócio.
- Antigo como réplica travada; **vigia diário** de atraso, schema e contagens, com alerta.
- "O novo morreu no período": volte do antigo aceitando o atraso não replicado, com o tamanho medido pelo vigia.
- Migrations pelo script "dois lados"; nada de melhoria (regra nova fica compatível e liga depois).

## Desligar o antigo

- Só após N dias (ex.: 7) de **zero tráfego** nos logs; sem log, sem desligamento.
- Dump final guardado 90 dias; base de backup nova no destino logo após a troca.
- Revogar segredos, callbacks e webhooks antigos.
- Chave com data de remoção no código e teste que falha depois da data (tempo-bomba); limite de chaves abertas por área.
- Itens "sem chamador": desligue por chave, apague após 30 dias sem uso.
- Mapa e documentação: o destino vira "o sistema".
