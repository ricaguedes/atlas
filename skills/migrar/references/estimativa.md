# Estimativa: por que o inventário mente e como calibrar

Subestima-se porque se conta o repositório (não o que roda), esquece-se o que não é código (segredos que o provedor só mostra em hash, agendamentos, gatilhos HTTP, webhooks, URLs em dados, apps com endereço embutido, config do provedor), a origem segue mudando e o escopo ganha "já que vamos trocar, vamos refazer".

## Calibragem (um caso real: backend gerenciado → infra própria)

| item | inventário inicial | realidade |
|---|---|---|
| funções do backend | 119 | 146 → 175 publicadas (outros apps no mesmo projeto) |
| agendamentos | 40 | 47 → 69; mais 80+ chamadas HTTP de dentro do banco |
| pastas de arquivos | 13 | 25 (~61 GB) + uma de 57 GB criada durante e esquecida no espelho |
| URLs absolutas gravadas | 58 mil | 81 mil → 209 mil, em 62 colunas, funções, automações e apps |
| clientes do backend | "o sistema" | 6 frontends + app nativo + desktop + 49 de 173 automações + 7 provedores de webhook |
| segredos | 4 | ~46 variáveis, ~43 faltando |
| conferidos contra o publicado | — | 0 de 137 antes do teste de hash; ~90 divergiam |

Plano de 26 semanas. Porte das funções em ~6 semanas (6 na semana 1, 77 na 4, 176 na 6: acelera quando o kit existe). Uma revisão com 8 frentes achou 74 problemas (18 bloqueantes, 7 críticos) com o plano "pronto"; o corte foi adiado para depois de uma janela proibida.

Multiplicadores iniciais (corrija com medição própria): itens publicados **+50%**; referências gravadas em dados **×3 a ×4**; cauda operacional **2 a 3×** o porte; revisão independente **1 a 2 rodadas** com correção.

## Método

1. **Inventário pelo que roda** (`assets/inventario.md`), por consumidor e tipo, com uso de 24 h e 7 dias.
2. **Classifique:** arquivar (0 uso em 30 dias, sem chamador), porte fiel, reescrever (só com decisão do dono), fica no antigo (com motivo).
3. **Piloto:** 5 a 10 itens, incluindo o mais difícil e um de dinheiro. Meça itens por semana e tempo de verificação.
4. **Porte = restantes ÷ ritmo do piloto**, com aceleração moderada. Ordem: utilitários → e-mail e mensagens → entrada de dados → domínios → dinheiro.
5. **Some** a cauda (2–3× o porte), dois ensaios gerais + correções, o período de volta (≥ 7 dias) e as janelas proibidas.
6. **Faixa, não data:** P50 e P90. Marcos com critério de saída verificável, não "% pronto".
7. **Recontagem em 1–2 semanas:** cresceu mais de 20%, reestime e avise.

## Gargalos

- **Integração é serial:** com muitas frentes (pessoas ou agentes), o limite é integrar e verificar (2–3 merges com suíte completa por dia numa máquina). Trem de integração: branch mexida só pelo integrador, lote que falha dividido ao meio, suíte rápida por merge e completa de madrugada.
- Verificar cada entrega custa tanto quanto escrever. Dependências externas (revisão de loja, certificado, suporte, terceiros) e quem decide têm prazo próprio.

**Estourou** (inventário cresce a cada recontagem, "ainda no antigo por defasagem" cresce, bloqueantes em toda revisão, escopo ganhou "já que estamos aqui"): congele a origem (só bug, segurança e lei), corte escopo e reestime com o ritmo medido.
