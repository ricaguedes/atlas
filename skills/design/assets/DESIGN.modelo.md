---
name: {{nome do design system}}
description: {{uma frase: para quem e com que clima}}
version: {{v1}}
---

# {{Nome}}: design system

Valores em `@design/tokens.json` (única fonte; não repita números aqui além dos exemplos). Contraste medido em `@design/gerado/contraste.md`. Origem e versões em `@design/README.md`. Seções na ordem do formato DESIGN.md (Google Labs, alpha).

## Visão geral

{{3 adjetivos, público, dispositivo, a emoção que a interface deve passar. O elemento memorável (um só).
O que NÃO queremos parecer.}}

Estilo: {{base}}{{ + acento, onde aparece}} (`estilo` no tokens.json; catálogo na skill design, references/estilos.md). {{Por que este estilo serve ao público.}}

## Cores

| papel | token | claro | escuro | uso |
|---|---|---|---|---|
| fundo | `background` | {{hex}} | {{hex}} | página |
| texto | `foreground` | {{hex}} | {{hex}} | texto principal |
| marca | `primary` | {{hex}} | {{hex}} | ação principal, 1 por tela |
| destaque | `marca.destaque` | {{hex}} | — | preço, CTA do vídeo; nunca em blocos grandes |
| apoio | `muted-foreground` | {{hex}} | {{hex}} | legenda, ajuda |
| {{...}} | | | | |

{{Por que estas cores (de onde vieram: logo, matéria-prima, referência). Proporção aproximada (ex.: 70 neutro / 20 marca / 10 destaque).}}

## Tipografia

{{Fonte de título e por quê; fonte de texto e por quê. Escala (razão desktop/celular), corpo em px,
comprimento de linha (45–75 caracteres), quando usar cada nível, números tabulares onde há valores.}}

## Layout

{{Grade, largura máxima, espaçamento base 4 px e passos usados, densidade, alinhamento (esquerda/centro),
breakpoints, padrão das seções.}}

## Elevação

{{Quando usar sombra (só camadas: menu, modal, toast) e quando usar borda. Tokens sombra-sm e sombra-md.}}

## Formas

{{Raio base e hierarquia (raio interno = externo − espaçamento), ícones (lucide, traço), estilo de foto/ilustração.}}

## Movimento

{{Durações (rápida, média), curva de entrada, o único momento orquestrado, prefers-reduced-motion.
Vídeo: perfil (impacto | luxo | divertido) e modo (claro | escuro).}}

## Voz e conteúdo

{{Tom de voz (do estúdio), como chamar o cliente, verbos dos botões ("Salvar alterações", não "Enviar"; a ação mantém o nome no fluxo: "Publicar" → "Publicado"),
mensagens de erro (o que houve e como resolver, sem pedir desculpa), estados vazios com ação.}}

## Componentes

| componente | variantes | estados obrigatórios | notas |
|---|---|---|---|
| Botão | primário, secundário, contorno, fantasma, perigo | hover, foco, desabilitado, carregando | alvo ≥ 44 px |
| Campo | texto, select, checkbox | foco, erro (borda + mensagem), desabilitado | rótulo sempre visível |
| {{...}} | | | |

## Temporadas

{{Uma linha por temporada: nome, datas, arquivo `design/temporada-<nome>.tokens.json`, o que muda.
Ativa com a classe `temporada-<nome>` no <html>; sai tirando a classe.}}

## Faça / Não faça

- Faça: {{3–5 regras específicas desta marca}}
- Não faça: cor, fonte, raio ou sombra fora dos tokens; {{o que o usuário disse que não quer}}; {{anti-padrões que esta direção tenta}}.
