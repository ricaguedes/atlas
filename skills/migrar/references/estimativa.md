# Estimativa: por que o inventário mente e como calibrar

Leia na fase 1, antes de prometer data, e de novo a cada recontagem.

## Por que se subestima

- **Conta-se o repositório, não o que roda.** O que está publicado, agendado e chamado inclui código só no servidor, itens de outros projetos no mesmo backend e versões que nunca foram commitadas.
- **Fica de fora o que não é código:** segredos (o provedor às vezes só mostra o hash, e é preciso gerar de novo), agendamentos, gatilhos que chamam HTTP, webhooks de terceiros, URLs gravadas em dados, automações, apps de loja com endereço embutido, configuração do provedor (e-mail, login social, limites).
- **A origem continua mudando** durante o porte: cada mudança vira deriva a portar de novo.
- **A cauda operacional** (segredos, terceiros, apps, volta, infra, revisões) não aparece no plano porque não tem "funções" para contar.
- **Escopo cresce:** "já que vamos trocar, vamos refazer" é a maior fonte de atraso.

## Números de calibragem (um caso real, ordem de grandeza)

Migração de um sistema em produção de backend gerenciado para infra própria.

| item | inventário inicial | realidade |
|---|---|---|
| funções do backend | 119 | 146 → 175 publicadas (outros apps no mesmo projeto) |
| agendamentos | 40 | 47 → 69; mais 80+ chamadas HTTP de dentro do banco |
| pastas de arquivos | 13 | 25 (~61 GB) + uma de 57 GB criada durante e esquecida no espelho |
| URLs absolutas gravadas | 58 mil | 81 mil → 209 mil, em 62 colunas, funções, automações e apps |
| clientes do backend | "o sistema" | 6 frontends + app nativo + desktop + 49 de 173 automações + 7 provedores de webhook |
| segredos | 4 | ~46 variáveis, ~43 faltando |
| itens conferidos contra o publicado | — | 0 de 137 antes do teste de hash; ~90 divergiam |

Tempo: plano de 26 semanas. Porte das funções em ~6 semanas (6 na semana 1, 77 na semana 4, 176 na semana 6): começa devagar, acelera quando o kit e os padrões existem. A cauda arrastou o resto; uma revisão com 8 frentes achou 74 problemas (18 bloqueantes, 7 críticos) quando o plano parecia pronto; o corte foi adiado para depois de uma janela proibida.

Fatores que daí saem (use como multiplicador inicial e corrija com medição própria):
- Inventário de itens publicados: **+50%** sobre a primeira contagem.
- Referências gravadas em dados (URLs, ids externos): **×3 a ×4**.
- Cauda operacional: **2 a 3×** o tempo do porte.
- Revisão independente: reserve **1 a 2 rodadas** com correção, não "uma olhada".

## Método

1. **Inventário pelo que roda**, com `assets/inventario.md`: conte por consumidor e por tipo, com o uso de 24 h e 7 dias de cada item.
2. **Classifique cada item:** arquivar (0 uso em 30 dias e sem chamador), porte fiel, reescrever (só com decisão do dono), fica no antigo (fora do escopo, com motivo).
3. **Lote piloto:** porte 5 a 10 itens representativos, incluindo o mais difícil e um de dinheiro. Meça itens por semana e o tempo de verificação de cada um.
4. **Porte = itens restantes ÷ ritmo do piloto**, com aceleração moderada depois do kit pronto. Ordem por dependência: utilitários sem estado → e-mail e mensagens → entrada de dados → domínios → dinheiro por último, com verificação independente.
5. **Some a cauda (2–3× o porte)**, os ensaios (dois gerais + correções), o período de volta (≥ 7 dias) e as janelas proibidas do calendário.
6. **Dê faixa, não data:** provável (P50) e conservador (P90). Marcos com critério de saída verificável, não "porcentagem pronta".
7. **Recontagem em 1–2 semanas:** se o inventário cresceu mais de 20%, refaça a estimativa e avise.

## Gargalos que a estimativa precisa ver

- **Integração é serial:** com muitas frentes em paralelo (pessoas ou agentes), o limite é integrar e verificar (no caso real, 2–3 merges com suíte completa por dia numa máquina). Use um trem de integração: branch da migração mexida só pelo integrador, lotes que falham divididos ao meio até achar o culpado, suíte rápida por merge e completa de madrugada.
- **Verificação de cada entrega** (diff, build, testes que não pularam) custa tanto quanto escrever, e não pode ser cortada.
- **Dependências externas** com prazo próprio: aprovação de app em loja, liberação de domínio/certificado, suporte de provedor, troca de URL por terceiro.
- **Pessoas:** quem decide precisa estar disponível nos marcos (escopo fechado, GO/NO-GO, fim do período de volta).

## Sinais de que a estimativa estourou

- O inventário cresce a cada recontagem.
- A lista "ainda no antigo, por defasagem" cresce em vez de encolher (a origem muda mais rápido que o porte).
- Achados bloqueantes aparecem em toda revisão.
- O escopo ganhou "já que estamos aqui".

Resposta: congele a origem (só bug, segurança e lei), corte escopo (trocar primeiro, melhorar depois) e reestime com o ritmo medido.
