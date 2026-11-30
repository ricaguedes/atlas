# Entrevista do design system

Leia no passo 1. Pule o que o estúdio (`marca.md`, temporada), o `DESIGN.md` existente ou o pedido já respondem. Projeto só de vídeo: só as perguntas que a seção "Só vídeo" do `SKILL.md` lista.

## Rodada 1: direção

1. **Objetivo principal** do projeto: vender, captar contato, operar (sistema interno), informar, entreter (vídeo). Recomendada: a que o pedido sugere.
2. **Público e dispositivo**: quem usa, faixa de idade, familiaridade com tecnologia, celular ou computador. Recomendada: celular primeiro.
3. **Personalidade em 3 adjetivos**. Ofereça 4 trios coerentes com o segmento (ex.: "confiável, direto, técnico" / "sofisticado, calmo, exclusivo" / "alegre, próximo, leve" / "popular, enérgico, promocional").
4. **O que NÃO quer parecer**: ofereça "genérico de template", "frio/corporativo", "infantil", "barato", "igual ao concorrente X".

## Rodada 2: material e restrições

1. **Referências**: 2–3 sites, perfis ou marcas que gosta, e o que gosta em cada (cor, tipo, foto, clima). Pergunte também de uma que não gosta.
2. **O que já existe**: logo (SVG ou PNG transparente), cores em hex, fontes, manual de marca. Opções: "tenho tudo", "só o logo", "nada, escolha você" (recomendada se não houver nada).
3. **Modo claro/escuro**: só claro, só escuro, os dois. Recomendada: os dois em sistema e painel; só claro em landing e loja simples. O vídeo escolhe o seu à parte.
4. **Acessibilidade**: AA (piso, sempre) ou AAA no texto principal (público idoso, baixa visão, governo, saúde).

## Rodada 3 (só se aplica)

- **Temporada**: campanha com data (Natal, Black Friday, Dia das Mães, lançamento)? Datas de entrada e saída, o que muda (cor extra, elementos, mensagem). Grave pela skill `estudio` (`temporada criar`).
- **Uso** (se o pedido não diz): só site, só vídeo ou os dois. Vira `uso` (`site | video | ambos`) no `tokens.json` e muda o que o `tokens.py` confere e o que a amostra mostra.

## Das respostas às decisões

Quem decide o quê: **marca** (cores de marca, fontes, logo) vem do estúdio ou da skill `identidade`; **forma** (raio, sombra, borda, movimento, perfil de vídeo) vem do estilo escolhido (catálogo do passo 1 do `SKILL.md`). Esta tabela só leva a resposta até o estilo de partida e às decisões que não são do estilo.

| resposta | estilo de partida (o catálogo confirma pelo setor) | decisões fora do estilo |
|---|---|---|
| sério, confiável, técnico | `minimalista` | neutros frios; 1 cor de marca com saturação média |
| sofisticado, exclusivo, calmo | `luxo-editorial` | neutro profundo + 1 cor contida |
| alegre, próximo, jovem | `ilustrado` (marca jovem e cultura: `neo-brutalismo`) | 2 cores saturadas |
| popular, promocional, enérgico | `flat` | contraste alto; destaque quente só em preço e CTA |
| natural, artesanal | `organico` | tons da matéria-prima do negócio |
| público idoso ou pouca familiaridade | — | corpo 18 px; texto principal ≥ 7:1; alvos ≥ 48 px; ícone sempre com rótulo |
| uso no celular | — | escala mobile 1.2; botão principal ao alcance do polegar; nada só no hover |
| sistema/painel denso | — | escala 1.2; corpo 14–16 px; números tabulares; cores de status completas (success, warning, info, destructive) |
| landing ou loja | — | escala 1.25–1.333; 1 elemento memorável no topo (foto do produto, número, tipografia grande) |

Regras de conversão:
- **Cor do logo vira `marca.primaria`.** Se o texto branco sobre ela não passa 4,5:1 (`tokens.py --par "#fff" "<hex>"`), use um tom mais escuro da mesma matiz em `cor.claro.primary` e mantenha a original para áreas grandes e para o vídeo.
- **"Não quero parecer X"** vira item de `evitar` no estúdio e linha de "Não faça" no `DESIGN.md`. Confira a proposta contra ele antes de mostrar.
- **Referência** dá clima, não cópia: extraia 1–2 traços (ex.: "foto grande sangrando", "títulos em caixa baixa") e diga quais.
- **Adjetivos em conflito** (ex.: "luxo" e "promocional"): pergunte qual manda; o outro vira tempero em um lugar só.
- Segmento sem pista nenhuma: tire a cor e a textura do mundo do negócio (material, uniforme, embalagem, paisagem), nunca da moda do momento.

## Resumo da direção (mostre e confirme antes de criar)

```
Direção: <3 adjetivos> para <público>, <dispositivo>.
Cores: <marca hex> + <neutros tingidos de ...> + <destaque hex, onde>.
Tipo: <fontes da marca: título / texto>, escala <razão>.
Forma: <denso | arejado>; raio, sombra e movimento do estilo abaixo.
Elemento memorável: <um só>.  Evitar: <lista curta>.  Modos: <claro/escuro>.  Acessibilidade: <AA | AAA>.
Estilo: <base> (+ <acento>, onde) — recomendado porque <público/setor/objetivo>.
```

Com o OK, siga para o caminho A ou B do `SKILL.md`.
