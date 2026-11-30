# Paridade: provar que o novo faz o mesmo que o antigo

## Os 5 níveis (use todos os que se aplicam)

| nível | compara | como |
|---|---|---|
| 1. Fonte | código **rodando** do antigo × versão conferida (pega deriva e hotfix) | sha256 da fonte publicada + dependências no mapa de portados; teste falha quando muda |
| 2. Contrato | status, cabeçalhos (tipo, CORS), corpo | teste dourado ou `scripts/comparar.py` |
| 3. Efeito | estado final das tabelas + o que **seria** enviado | fornecedores falsos que gravam as chamadas |
| 4. Dados | contagem, `max(updated_at)`, checksum por faixa, amostra | consultas de validação, `comparar.py` em modo comando |
| 5. Produção | decisões com tráfego real | sombra, depois canário |

## Teste dourado

1. **Grave no antigo:** o modo que regrava (ex.: `DOURADO_ATUALIZAR=1`) só roda contra o antigo; contra o novo só compara.
2. **Grave o que o consumidor vê:** status, tipo, CORS, corpo; chamadas recebidas pelos fornecedores falsos; estado final das tabelas.
3. **Normalize:** uuid → `<uuid:N>` por ordem de aparição; data-hora → `<agora>`; idempotência, request id e assinatura mascarados. Ordem de lista só importa com ORDER BY na origem.
4. **Cada diferença aceita ganha comentário no teste** com o motivo; sem motivo é bug.
5. **Bug de produção achado no caminho** (cobrança em dobro em retry, "feito" antes de fazer): corrija também na origem; não leve dano "por paridade"; registre a decisão.

Casos obrigatórios: reais da cópia (mais chamados, depois maior valor); erros (400 antes de efeito, sem login, negado, inexistente); vazio, zero, nulo × ausente × string vazia; virada de dia UTC × local, fim de mês, bissexto; >1.000 linhas e paginação; acento, emoji, maiúscula (collation); arredondamento de dinheiro; mesma requisição 2×, retry após timeout; **papel real, nunca superusuário** (passa por todo filtro de linha), com matriz papel × recurso × ação.

## Sem verde falso

- Teste que **pula** = falha: conte SKIP e exija PASS de cada tipo; dependência ausente quebra o CI.
- Pasta de origem vazia, item publicado fora do mapa, alvo igual dos dois lados → FALHA, nunca "0 diferenças".
- Quebre algo de propósito (uma permissão a mais) e veja ficar vermelho.
- 0×0 é `SEM PROVA`: exija casos com dado dos dois lados.

## Anti-deriva na convivência

- Dois mapas: **portados** (item → hash da fonte conferida) e **ainda no antigo** (item → motivo); o teste exige todo item do inventário num deles.
- Antes de portar ou publicar, baixe o que está rodando e compare com o repositório.

## Modo sombra

O novo recebe as entradas reais, decide e **não age**; um relatório compara com o antigo.
- **Só leitura de verdade:** `default_transaction_read_only` (ou papel sem escrita) + teste provando que INSERT falha.
- Efeitos simulados pelo portão de efeitos.
- **Foto antes do horário:** em jobs, registre o que o novo enviaria **antes** de o antigo rodar.
- Erro ou lentidão do novo nunca afeta o antigo: segundo plano, timeout próprio, amostragem (1–10%), carga extra no banco medida.
- **Portão:** N dias verdes **com volume** (ex.: 7, com envios reais comparados); dia sem volume não conta.
- Diferença na sombra vira caso no dourado antes de corrigir.

## Canário

Por consumidor ou % de tráfego, pela chave. Compare com o controle erro, p95 e uma métrica de negócio, com limite que desliga definido antes. Degraus 1% → 10% → 50% → 100%, cobrindo um pico.

## `scripts/comparar.py`

Mesmos casos (JSONL) em dois alvos, URL ou comando; compara status + corpo normalizado. Python 3.9+ (Windows: `python`).

```bash
# API: antigo em produção (só leitura!) × novo sobre a cópia
python3 comparar.py --antigo https://antigo.exemplo --novo http://localhost:8081 --casos rotas.jsonl \
  --cabecalho-novo 'Authorization: Bearer $TOKEN_TESTE' --ignorar request_id --relatorio paridade.json
# cálculo: dois programas lendo a entrada no stdin
python3 comparar.py --antigo "node calc-antigo.js" --novo "./calc-novo" --casos casos.jsonl --casas 2
# dados: a mesma consulta nos dois bancos
python3 comparar.py --antigo 'psql "$BANCO_ANTIGO" -At' --novo 'psql "$BANCO_NOVO" -At' --casos consultas.jsonl
```

- Saída 0 = PARIDADE, 1 = DIVERGE (mostra o diff), 2 = SEM PROVA (só 0×0 ou só erro), 3 = uso errado.
- `--aceitas aceitas.json` (`{"id": "motivo"}`) recusa motivo vazio e avisa quando uma aceita deixou de divergir. `--ordem-livre` para listas sem ORDER BY; `--mascarar REGEX` para tokens e ids próprios; `--manter-datas` quando a data é o resultado. Formato dos casos: `--help`.
- Segredo em variável de ambiente (`$VAR` nos cabeçalhos), nunca no arquivo de casos. Contra produção, só leitura.
