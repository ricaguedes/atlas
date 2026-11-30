# Paridade: provar que o novo faz o mesmo que o antigo

Leia na fase 4 do fluxo, antes de ligar qualquer chave. Paridade é o que transforma "acho que está igual" em prova.

## Os 5 níveis

Use todos os que se aplicam; cada um pega um erro que os outros deixam passar.

| nível | compara | pega | como |
|---|---|---|---|
| 1. Fonte | o código **rodando** do antigo × a versão contra a qual o novo foi conferido | deriva: alguém mudou o antigo depois do porte; hotfix só em produção | hash (sha256) da fonte publicada + dependências, gravado no mapa de portados; teste falha quando muda |
| 2. Contrato | mesma requisição → status, cabeçalhos relevantes (tipo, CORS), corpo | tradução errada, borda esquecida, erro com status diferente | teste dourado (abaixo) ou `scripts/comparar.py` contra os dois alvos |
| 3. Efeito | estado final das tabelas + o que **seria** enviado para fora | gravação faltando, efeito em dobro, ordem de gatilhos | fornecedores falsos que gravam as chamadas recebidas; foto das tabelas antes/depois |
| 4. Dados | contagem, `max(updated_at)`, checksum por faixa, amostra | linha perdida, UPDATE perdido, conversão de tipo, collation | consultas da seção "Validação" de dados (mesma consulta nos dois lados, `comparar.py` em modo comando) |
| 5. Produção | decisões do novo × do antigo com tráfego real | o que nenhum caso de teste previu | modo sombra (abaixo), depois canário com métrica comparada ao controle |

Configuração (fuso, collation, timeouts, permissões, limites) não é nível à parte: entra nos níveis 2 a 4 como caso de borda e no GO/NO-GO.

## Teste dourado (contrato travado)

1. **Grave no antigo.** O modo que regrava o dourado (ex.: `DOURADO_ATUALIZAR=1`) só pode rodar contra o antigo; contra o novo ele apenas compara.
2. **Grave tudo que o consumidor vê:** status, tipo de conteúdo, CORS, corpo; as chamadas que os fornecedores falsos receberam (URL, método, corpo); o estado final das tabelas tocadas.
3. **Normalize o que muda a cada execução:** uuid vira `<uuid:N>` pela ordem de aparição; data-hora vira `<agora>`; chaves de idempotência, ids de requisição e assinaturas viram máscara. Ordem de chaves de objeto não importa; ordem de lista só importa quando a origem tem ORDER BY.
4. **Cada diferença aceita ganha comentário no próprio teste**, com o motivo ("payload nulo agora é ignorado; o antigo dava 500"). Diferença sem motivo é bug.
5. **Bug de produção achado no caminho** (cobrança em dobro em retry, marcação "feito" antes de fazer, job quebrado há meses): corrija também na origem, fora da migração. Não leve o bug para o novo "por paridade" se ele causa dano; registre a decisão.

### Casos que precisam existir

- Reais, tirados da cópia dos dados: os mais chamados primeiro, depois os de maior valor.
- Caminhos de erro (seguros e baratos de comparar): entrada malformada → 400 antes de qualquer efeito; sem login; permissão negada; recurso inexistente.
- Vazio e zero: lista vazia, valor 0, campo nulo × ausente × string vazia (linguagens tratam diferente).
- Tempo: virada de dia em UTC × fuso local, horário de verão, fim de mês, ano bissexto.
- Volume: mais de 1.000 linhas (limite padrão de várias APIs), paginação, corpo grande, upload lento.
- Texto: acento, emoji, maiúscula × minúscula (collation muda a ordem e o `=`).
- Número: arredondamento de dinheiro, float × decimal, divisão por zero.
- Concorrência: mesma requisição duas vezes (idempotência), retry depois de timeout, duas sessões do mesmo usuário.
- Permissão: rode como o papel real (usuário comum, anônimo), nunca como superusuário: superusuário passa por todo filtro de linha e não prova nada. Monte a matriz papel × recurso × ação.

## Sem verde falso

- Teste que **pula** conta como falha: conte SKIP e exija ao menos um PASS de cada tipo (banco, contrato). Dependência ausente que faz o teste pular deve quebrar o CI.
- Pasta de origem vazia ou inexistente, item publicado sem lugar no mapa, alvo igual dos dois lados → FALHA, nunca "0 diferenças".
- Mutação do próprio teste: quebre algo de propósito (uma permissão a mais, um campo trocado) e veja o teste ficar vermelho.
- 0×0 (os dois lados vazios ou os dois com erro) não é paridade: é `SEM PROVA`. Exija casos com dado dos dois lados.

## Anti-deriva durante a convivência

- Dois mapas: **portados** (item → hash da fonte conferida) e **ainda no antigo** (item → motivo, ex.: "antigo mudou em AAAA-MM-DD, falta portar"). O teste exige que todo item do inventário esteja em um dos dois.
- Regra escrita no README/instruções do projeto: quem muda um item já portado muda o novo no mesmo trabalho, com teste, ou move o item para "ainda no antigo".
- Antes de portar ou publicar, baixe o que está rodando e compare com o repositório.

## Modo sombra (dark launch)

O novo recebe as mesmas entradas reais, decide, e **não age**; um relatório compara com o que o antigo fez.

- **Só leitura de verdade:** conexão com `default_transaction_read_only` (ou papel sem escrita) e um teste que prova que INSERT falha. Escrita em dobro é outra técnica (dual write), não sombra.
- **Efeitos simulados:** o portão de efeitos devolve "simulado" para todo host externo; compare o que seria enviado.
- **Foto antes do horário:** para jobs e automações, registre o que o novo enviaria **antes** de o antigo rodar; depois, o antigo já mudou o estado e a comparação mente.
- **Erro ou lentidão do novo nunca afeta a resposta do antigo:** rode em segundo plano, com timeout próprio e amostragem (comece com 1–10% do tráfego), e meça a carga extra no banco.
- **Portão para seguir:** N dias seguidos verdes **com volume** (ex.: 7 dias, todos com envios reais comparados). Dia sem volume não conta.
- **Diferença na sombra** vira caso no teste dourado antes de corrigir; assim ela nunca volta.

## Canário (depois da sombra)

- Libere por consumidor (uma tela, um cliente interno, um app) ou por % de tráfego, com a chave.
- Compare com o controle: taxa de erro, latência p95, e uma métrica de negócio (pedidos, envios, valores). Defina antes o limite que desliga a chave sozinho ou por alerta.
- Suba por degraus (1% → 10% → 50% → 100%) com tempo mínimo em cada um, cobrindo um pico de uso.

## `scripts/comparar.py`

Roda o mesmo arquivo de casos (JSONL) em dois alvos, URL ou comando, e compara status + corpo normalizado. Python 3.9+ da biblioteca padrão; no Windows use `python`.

```bash
# API: antigo em produção (só leitura!) × novo sobre a cópia
python3 comparar.py --antigo https://antigo.exemplo --novo http://localhost:8081 --casos rotas.jsonl \
  --cabecalho-novo 'Authorization: Bearer $TOKEN_TESTE' --ignorar request_id --relatorio paridade.json
# cálculo: dois programas lendo a entrada no stdin
python3 comparar.py --antigo "node calc-antigo.js" --novo "./calc-novo" --casos casos.jsonl --casas 2
# dados: a mesma consulta nos dois bancos
python3 comparar.py --antigo 'psql "$BANCO_ANTIGO" -At' --novo 'psql "$BANCO_NOVO" -At' --casos consultas.jsonl
```

- Sai 0 = PARIDADE, 1 = DIVERGE (mostra o diff), 2 = SEM PROVA (só 0×0 ou só erro), 3 = uso errado.
- `--aceitas aceitas.json` (`{"id": "motivo"}`) recusa motivo vazio e avisa quando uma aceita deixou de divergir.
- `--ordem-livre` para listas sem ORDER BY; `--mascarar REGEX` para tokens e ids próprios; `--manter-datas` quando a data é o resultado.
- Segredo vai em variável de ambiente (`$VAR` nos cabeçalhos é expandido), nunca no arquivo de casos.
- Contra produção, só casos de leitura. Casos com efeito rodam contra a cópia com efeitos desligados.
