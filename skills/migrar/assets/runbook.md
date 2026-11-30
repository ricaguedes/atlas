# Runbook da troca: <de> → <para>

Data e hora: AAAA-MM-DD hh:05 · Teto de escrita parada: <min> · Quem decide: <papel> · Quem opera: <papel>
Sessão: `tmux new -s troca` · Log: <pasta>/<fase>.log · Marcador de ligar: <onde fica>

## 0. Pré-requisitos (todos ✅ ou não há troca)

- [ ] Escopo fechado; congelamento de automações (D−7) e de código (D−3) avisado
- [ ] Dois ensaios gerais verdes com volume real (datas: , ) + confirmação com dump ≤ 72 h
- [ ] Volta ensaiada com 0 diferença (tempo: )
- [ ] Builds dos clientes prontos e não publicados; config de cada ambiente preparada
- [ ] Aviso de manutenção enviado; terceiros avisados
- [ ] Revisão independente feita e bloqueantes fechados

## 1. GO/NO-GO

Comando só leitura: `<script> antes` → saída anexada aqui.

| checagem | resultado | observação |
|---|---|---|
| 0 itens ainda roteados para o antigo (ou com motivo aceito) | | |
| paridade e sombra verdes com volume | | |
| segredos completos, conferidos por hash | | |
| backup do destino + restore de teste verde | | |
| alerta com canal provado | | |
| artefato/imagem do destino fixo e protegido | | |
| timeouts, CORS, health checks | | |
| volta pronta (slot, script, config antiga gravada) | | |

Decisão: GO / NO-GO · por: <papel> · às hh:mm

## 2. Critérios de abortar (escritos antes)

- Conferência diverge em qualquer fase.
- Fase passa de 2× o tempo ensaiado.
- Erro 5xx / latência / fila acima de: <limite>.
- Passo fora deste runbook seria necessário.

## 3. Fases

| # | fase | comando | ensaio (tempo) | hoje (tempo) | prova de saída | desfazer | ok |
|---|---|---|---|---|---|---|---|
| 1 | congelar | | | | escrita falha; foto de contagem | destravar origem | |
| 2 | copiar | | | | foto pós-cópia = foto do congelamento | nada a desfazer | |
| 3 | restaurar (banco novo) | | | | contagens batem | apagar banco novo | |
| 4 | converter | | | | conferência por tabela verde; slot da volta criado | apagar banco novo | |
| 5 | replicar volta | | | | atraso 0 com escrita de teste | apagar assinatura | |
| 6 | ligar (gravar marcador antes) | | | | serviços básicos verdes | **volta completa (seção 5)** | |
| 7 | clientes | | | | tabela da seção 4 confirmada | config e builds anteriores | |
| 8 | terceiros | | | | reenvios processados | URL antiga + reenvio | |
| 9 | conferir | | | | dados + fluxos críticos pela tela + logs | — | |

Depois de cada passo: health e rotas críticas com o mesmo código de antes.

## 4. Clientes

| cliente | como aponta | como troca | como desfaz | quem confirma | ok |
|---|---|---|---|---|---|
| | | | | | |

## 5. Volta depois de ligar

1. Novo em somente leitura + encerrar sessões → prova: escrita falha.
2. Atraso de replicação 0 → contagens iguais nos dois lados.
3. Sequências à frente do maior id; arquivos novos copiados de volta.
4. Destravar origem; religar agendamentos com o estado guardado.
5. Clientes: **gravar** a config antiga, promover builds anteriores.
6. Terceiros: URL antiga e reenvio.

Tempo ensaiado: <banco> + <clientes>.

## 6. Período de volta

Início: AAAA-MM-DD · Fim previsto: AAAA-MM-DD (≥ 7 dias / 1 ciclo de negócio)
Vigia diário: atraso, diferença de schema, contagens → <onde alerta>.
Migrations só pelo script dois lados. Nenhuma melhoria no período.

| dia | atraso | schema | contagens | incidentes |
|---|---|---|---|---|
| | | | | |

## 7. Desligar o antigo

Data marcada: AAAA-MM-DD (comentário no código antigo e no mapa).

- [ ] N dias de zero tráfego nos logs do antigo (de __ a __)
- [ ] Dump final guardado até AAAA-MM-DD (90 dias)
- [ ] Segredos, callbacks e webhooks antigos revogados
- [ ] Chaves e código antigo removidos; teste de tempo-bomba sem pendência
- [ ] Mapa e documentação atualizados
