# Entrevista do design system

Pule o que o estúdio, o `DESIGN.md` existente ou o pedido já respondem. Só vídeo: só as perguntas da seção "Só vídeo" do `SKILL.md`.

## Rodada 1: direção

1. **Objetivo principal**: vender, captar contato, operar, informar, entreter. Recomendada: a que o pedido sugere.
2. **Público e dispositivo** (idade, familiaridade com tecnologia). Recomendada: celular primeiro.
3. **Personalidade em 3 adjetivos**: ofereça 4 trios coerentes com o segmento (trios da tabela abaixo).
4. **O que NÃO quer parecer** (ex.: "genérico de template", "barato", "igual ao concorrente X").

## Rodada 2: material e restrições

1. **Referências**: 2–3 que gosta e o quê em cada; e uma que não gosta.
2. **O que já existe** (logo SVG ou PNG transparente, cores, fontes, manual): "tenho tudo" / "só o logo" / "nada, escolha você".
3. **Claro/escuro**: recomendada os dois em sistema e painel; só claro em landing e loja simples. O vídeo escolhe à parte.
4. **Acessibilidade**: AA (piso, sempre) ou AAA no texto principal (idoso, baixa visão, governo, saúde).

## Rodada 3 (só se aplica)

- **Temporada**: campanha com data? Início, fim e o que muda; grave pela `estudio` (`temporada criar`).
- **Uso** (se o pedido não diz): vira `uso` (`site | video | ambos`) no `tokens.json`; muda o que o `tokens.py` confere e a amostra mostra.

## Das respostas às decisões

**Marca** (cores, fontes, logo) vem do estúdio ou da `identidade`; **forma** (raio, sombra, borda, movimento, perfil de vídeo) vem do estilo (`estilos.md`). A tabela leva a resposta ao estilo de partida e às decisões fora do estilo.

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
- **Cor do logo vira `marca.primaria`.** Texto branco sobre ela abaixo de 4,5:1 (`tokens.py --par "#fff" "<hex>"`): tom mais escuro da mesma matiz em `cor.claro.primary`; a original fica para áreas grandes e vídeo.
- **"Não quero parecer X"** vira `evitar` no estúdio e "Não faça" no `DESIGN.md`; confira a proposta contra ele.
- **Referência** dá clima, não cópia: extraia 1–2 traços e diga quais.
- **Adjetivos em conflito**: pergunte qual manda; o outro vira tempero num lugar só.
- Sem pista: cor e textura do mundo do negócio, nunca da moda do momento.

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
