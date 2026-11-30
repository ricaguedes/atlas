# Rota por plano, campos e custo

Leia ao montar o shotlist (passo 5) e ao gravar o `custo.json` (passo 6).

## Escolha da rota

Decida plano a plano, de cima para baixo; fique na primeira que serve.

| rota | produz | use quando | custo |
|---|---|---|---|
| `material` | `video-editar` | o usuário tem filmagem ou foto real que cobre o plano (produto, loja, pessoa) | 0 |
| `motion` | `video-motion` | texto, número, lista, foto do produto animada, gráfico, cartela, CTA, fundo liso | 0 |
| `codigo` | `video-3d` | personagem ou cena 3D feita em código (história 3D, ação simples, câmera livre) | 0 |
| `ia` | `video-ia` | só o que as outras não fazem: cena real complexa, movimento orgânico, objeto ou lugar que não existe no material nem no elenco | pago |

- `caminho: editar` quase não usa `codigo`; `caminho: 3d` usa `codigo` na maioria e `motion` para títulos e CTA; `caminho: vfx` é `material` com o campo `vfx` e `motion` para o resto.
- Plano `ia` com `orcamento_usd: 0` não existe: use `motion` (foto + movimento de câmera + texto) ou `codigo`, e avise ao apresentar o que a chave melhoraria.
- `vfx` (lista de nomes de efeito, qualquer rota): a `video-vfx` prepara antes. Nomes e sintaxe: contrato (o validador reprova efeito que não existe em `src/vfx/`). Efeito com serviço externo pago entra no custo; efeito local não.

## Campos que cada rota exige

| rota | obrigatório além de `id`, `falas`, `duracao_s_estimada` |
|---|---|
| `codigo` | `cenario`, `camera`, `personagens` com `acao`, `expressao`, `posicao` (ids existentes no roteiro e no `elenco.json`, sem `rota` lá; valores na seção abaixo) |
| `ia` | `cenario` (descreva a cena como prompt: sujeito, ação, luz, enquadramento), `camera`; personagem do roteiro que aparece vai em `personagens` |
| `material` | `midia`: `brutos/video/arquivo.mp4#inicio-fim` (segundos, inicio < fim), `arquivo.mp4` inteiro, ou `plano/edl.json` (a timeline de corte inteira, só no 1º plano) |
| `motion` | `texto_tela` e/ou `falas`; `cenario` descreve fundo e elementos |

Todos: `transicao_saida` (`corte` por padrão; `whip` e `zoom` só em virada de ato; `fade` só no fim ou em salto de tempo), `sfx` com os nomes e a sintaxe do contrato, `vfx` só quando preciso.

## Rota `codigo`: o que cada campo faz de verdade

O validador reprova valor fora destas listas.
- `acao`: garantidas `parado falar concordar negar acenar` (`acenar` num GLB só com clipe mapeado). Outras (`andar`, `correr`, `dancar`…) só se o `elenco.json` as mapear em `animacoes`. Gesto que o rig não tem ("apontar", "pensar") vira texto na tela ou outro plano.
- `expressao`: `feliz triste bravo surpreso neutro`, leve (peso até 0,6), só no rosto.
- `posicao`: `esquerda centro direita`; só ordena 2 ou mais personagens. Com 1, ele fica no centro.
- `cenario`: texto livre lido por palavra: segmentos com objetos prontos (`padaria`, `escritório`, `loja de roupas`, `consultório`) ou um dos cenários base (externo, aconchegante, estúdio), sempre nas cores da marca. Objeto citado que não é do segmento não aparece.
- Aparência: a do modelo do elenco (ex.: VRM CC0 do catálogo), não a `descricao_visual`. Se a descrição pede outra coisa, diga ao apresentar ou peça um modelo próprio.
- `personagens[].voz` do roteiro: id da voz no provedor ou vazio (contrato).

## Caminho editar e vfx

O roteiro vem **depois** da fase A da `video-editar` (material organizado, transcrito, cortes propostos): sem isso não há `midia` para citar.
- Fala gravada vive no `plano/edl.json`; `roteiro.falas` traz só narração extra por TTS (normalmente `[]`, e `[]` é válido).
- Plano que usa o corte da fala: `midia: "plano/edl.json"`. B-roll ou foto: `arquivo#inicio-fim`. `duracao_s_estimada` = soma dos trechos dos cortes propostos (ou o trecho). O plano do EDL é o 1º; a duração real o `cronometrar.py` (video-audio) trava pelo `edl.json`.
- Apresente os cortes propostos junto com a tabela do roteiro.

## Custo (`custo.json`)

- Formato: `contratos.md` (`itens[]` com `real`, `total_estimado`, `total_real`). Grave sempre que existir plano `ia`, voz paga (`elevenlabs`, `gemini` com cobrança) ou efeito pago.
- **Preço sai do script, nunca de memória nem de texto**:
  - IA: `python3 <skills>/video-ia/scripts/custo.py` (mostra a estimativa e grava os itens `video-ia`);
  - voz: `node <skills>/video-audio/scripts/narrar.mjs --simular` (grava sozinho o item `video-audio` com `real: false`);
  - vfx pago: `--simular` do script do efeito na `video-vfx`.
  Registre a data em `conferido_em`; mais de 30 dias: rode de novo.
- `total = quantidade × preco_unit`; `total_estimado` = soma dos itens `real: false`; `total_real` = soma dos `real: true` (zero até a produção).
- Quantidade de IA já vem do script (segundos × tentativas). Não recalcule à mão.
- `total_estimado` precisa caber em `orcamento_usd`. Estourou: converta primeiro os planos `ia` de menor valor para `motion` ou `codigo`, encurte os clipes, depois peça mais orçamento ao usuário. Nunca esconda um item para caber.
- Tudo grátis: não crie `custo.json` (o validador só o exige com plano `ia`); na apresentação escreva "custo: grátis".

## Orçamento e honestidade

- Mostre o custo junto com o roteiro, nunca depois. O usuário aprova os dois.
- Sem chave de API no ambiente, a rota `ia` não roda: apresente o plano com a rota grátis equivalente já escolhida e diga qual seria o ganho com a chave.
