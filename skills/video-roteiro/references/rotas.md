# Rota por plano, campos e custo

Leia nos passos 5 e 6.

## Escolha da rota

Plano a plano, de cima para baixo: a primeira que serve.

| rota | produz | use quando | custo |
|---|---|---|---|
| `material` | `video-editar` | há filmagem ou foto real que cobre o plano | 0 |
| `motion` | `video-motion` | texto, número, lista, foto do produto animada, gráfico, cartela, CTA, fundo liso | 0 |
| `codigo` | `video-3d` | personagem ou cena 3D em código (ação simples, câmera livre) | 0 |
| `ia` | `video-ia` | só o que as outras não fazem: cena real complexa, movimento orgânico, objeto ou lugar fora do material e do elenco | pago |

- `caminho: editar` quase não usa `codigo`; `caminho: 3d` usa `codigo` na maioria e `motion` para títulos e CTA; `caminho: vfx` é `material` com o campo `vfx` e `motion` para o resto.
- Plano `ia` com `orcamento_usd: 0` não existe (nem sem chave no ambiente): use `motion` (foto + câmera + texto) ou `codigo` e diga ao apresentar o que a chave melhoraria.
- `vfx` (qualquer rota): a `video-vfx` prepara antes; nomes no contrato (o validador reprova o que não existe em `src/vfx/`). Efeito com serviço pago entra no custo; local não.

## Campos que cada rota exige

| rota | obrigatório além de `id`, `falas`, `duracao_s_estimada` |
|---|---|
| `codigo` | `cenario`, `camera`, `personagens` com `acao`, `expressao`, `posicao` (ids do roteiro e do `elenco.json`, sem `rota` lá; valores abaixo) |
| `ia` | `cenario` como prompt (sujeito, ação, luz, enquadramento), `camera`; personagem do roteiro que aparece em `personagens` |
| `material` | `midia`: `brutos/video/arquivo.mp4#inicio-fim` (segundos, inicio < fim), `arquivo.mp4` inteiro, ou `plano/edl.json` (timeline de corte inteira, só no 1º plano) |
| `motion` | `texto_tela` e/ou `falas`; `cenario` descreve fundo e elementos |

Todos: `transicao_saida` (`corte` por padrão; `whip` e `zoom` só em virada de ato; `fade` só no fim ou em salto de tempo), `sfx` com os nomes e a sintaxe do contrato, `vfx` só quando preciso.

## Rota `codigo`: o que cada campo faz de verdade

O validador reprova valor fora destas listas.
- `acao`: garantidas `parado falar concordar negar acenar` (`acenar` num GLB só com clipe mapeado); outras só se o `elenco.json` as mapear em `animacoes`. Gesto que o rig não tem vira texto na tela ou outro plano.
- `expressao`: `feliz triste bravo surpreso neutro`, leve (peso até 0,6), só no rosto.
- `posicao`: `esquerda centro direita`; só ordena 2+ personagens (1 fica no centro).
- `cenario`: texto livre lido por palavra: segmentos com objetos prontos (`padaria`, `escritório`, `loja de roupas`, `consultório`) ou cenário base (externo, aconchegante, estúdio), nas cores da marca. Objeto fora do segmento não aparece.
- Aparência: a do modelo do elenco, não a `descricao_visual`; se diferem, diga ao apresentar ou peça um modelo próprio.

## Caminho editar e vfx

O roteiro vem **depois** da fase A da `video-editar` (sem ela não há `midia` para citar). Fala gravada: contrato.
- Corte da fala: `midia: "plano/edl.json"`, no 1º plano, `duracao_s_estimada` = soma dos trechos propostos (o `cronometrar.py` trava a real pelo `edl.json`). B-roll ou foto: `arquivo#inicio-fim`.

## Custo (`custo.json`)

- Formato: `contratos.md`. Grave sempre que houver plano `ia`, voz paga (`elevenlabs`, `gemini` com cobrança) ou efeito pago.
- **Preço sai do script, nunca de memória nem de texto**:
  - IA: `python3 <skills>/video-ia/scripts/custo.py` (mostra a estimativa e grava os itens `video-ia`);
  - voz: `node <skills>/video-audio/scripts/narrar.mjs --simular` (grava sozinho o item `video-audio` com `real: false`);
  - vfx pago: `--simular` do script do efeito na `video-vfx`.
  Registre a data em `conferido_em`; mais de 30 dias: rode de novo.
- `total = quantidade × preco_unit`; `total_estimado` = soma dos `real: false`; `total_real` = soma dos `real: true` (zero até a produção). Quantidade de IA vem do script (segundos × tentativas); não recalcule.
- `total_estimado` cabe em `orcamento_usd`. Estourou: converta os planos `ia` de menor valor para `motion` ou `codigo`, encurte os clipes, depois peça mais orçamento. Nunca esconda um item para caber.
- Tudo grátis: sem `custo.json` (o validador só o exige com plano `ia`); apresente "custo: grátis".
- O custo vai junto com o roteiro, nunca depois.
