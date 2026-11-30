# Caminho A: Claude Design

Leia quando o agente é Claude e o usuário tem conta Claude. Estado conferido em 2026-11-30 (support.claude.com, "Get started with Claude Design" e "Set up your design system in Claude Design"):

- O site separado `claude.ai/design` **fecha em 14/12/2026**. O Claude Design passa a morar no próprio Claude: na conversa, na aba **Artifacts**, nos apps de celular e no Claude Code pelo comando `/design`. Projetos antigos migram aos poucos.
- Design system nasce de três jeitos: **no chat** (anexando logo, fontes, manual, prints, arquivos de design), **do código** (extraia cores, fontes e componentes do código existente e anexe como material; o `/design-sync` aponta para o site que fecha — não use em trabalho novo) ou pelo onboarding da organização. Publicado ("Published"), vira padrão dos projetos novos.
- Iteração: chat (mudança ampla), comentário no canvas (ajuste pontual), edição direta (arrastar, alinhar), "salve o que temos e tente uma abordagem totalmente diferente" (variação).
- Exportar: **Export** → .zip, PDF, PPTX, HTML standalone, integrações, e **Send to local coding agent** / **Send to Claude Code Web** (hand off).
- Consome o mesmo limite de uso do Claude. Confira o plano do usuário; sem acesso, vá para o caminho B.

## Se o próprio agente tem a ferramenta

Se o ambiente oferece criar um Artifact do tipo Design System (ou `/design` no Claude Code), use-a direto: o conteúdo é o prompt abaixo preenchido, com os anexos que o usuário deu. O usuário vê e comenta lá; você lê o resultado pela mesma ferramenta. Não peça para ele copiar e colar.

## Senão: passos para o usuário

1. Abra o Claude (aba Artifacts; o site separado só enquanto não fechar, ver acima) e peça um **Design System** novo.
2. Anexe logo (SVG ou PNG transparente), fontes, fotos reais do produto, prints das referências e o manual, se houver. Código já existe: anexe os tokens/CSS extraídos dele.
3. Cole o prompt. Itere por comentários até gostar. Peça "outra direção" ao menos uma vez se a primeira parecer genérica.
4. Devolva UM destes: **Send to local coding agent** (ou o comando de hand off), o **.zip**/**HTML standalone** exportado (diga o caminho) ou o link do artifact.

## Prompt (modelo)

Preencha todo `{{...}}` com o resumo da direção e a marca do estúdio. Onde o usuário disse "não sei", escreva a sua decisão. Apague linhas que não se aplicam; nenhum placeholder pode sobrar. Salve em `design/prompt-claude-design.md` e entregue num bloco de código.

```
Crie o DESIGN SYSTEM de {{nome}} e as telas-chave que o provam. Ele vai servir para
{{site/loja/sistema em React + Vite + TypeScript, Tailwind CSS v4 e shadcn/ui, ícones lucide-react}}
{{e para vídeos curtos (Reels 1080×1920) feitos em Remotion}}.
Interface em português do Brasil, com conteúdo real do negócio (nada de lorem ipsum).

## Contexto
- O que é: {{2–3 frases}}. Objetivo: {{vender / captar / operar}}.
- Público e dispositivo: {{quem, idade, familiaridade, celular/computador}}.
- Personalidade: {{3 adjetivos}}. NÃO pode parecer: {{lista}}.
- Marca existente: cores {{hex}}, fontes {{nomes}}, logo {{anexado}}, tom de voz {{...}}.
- Referências: {{URL: o que gosto}}; não gosto de {{URL: por quê}}.
- Acessibilidade: WCAG 2.2 {{AA | AAA no texto principal}}. Modos: {{claro e escuro}}.
- Temporada (camada removível por cima do tema-base, sem alterá-lo): {{nome, datas, cores extras,
  elementos, mensagens}}.

## Direção (evite cara de gerado por IA)
- Tire cor, textura e tipografia do mundo de {{segmento}}. Gaste ousadia em UM elemento memorável.
- Não use: gradiente roxo/azul decorativo, Inter/Roboto como escolha padrão, cards idênticos com a
  mesma sombra cinza, emoji como ícone, rótulo em CAIXA ALTA espaçada acima de todo título,
  fundo creme com destaque terracota, preto com verde-ácido, "→" em todo botão.
- Mostre 2 direções diferentes antes de detalhar uma.

## 1. Fundamentos (tokens)
- Cores semânticas com os nomes do shadcn, em claro E escuro: background, foreground, card,
  popover, primary, secondary, muted, accent, destructive, success, warning, info (cada um com
  -foreground), border, input, ring, chart-1..5, sidebar-*. Hex. Neutros levemente tingidos pela
  cor da marca. Contraste: texto ≥ 4,5:1, foco/ícone/borda de campo/gráfico ≥ 3:1; mostre as razões.
- Cor da marca (primária) e cor de destaque (preço, CTA, palavra-chave no vídeo), separadas.
- Tipografia: até 2 famílias do Google Fonts com os pesos usados; escala modular {{1.25}} no
  desktop e {{1.2}} no celular: legenda, pequeno, corpo, h4, h3, h2, h1, display; corpo ≥ 16 px.
- Espaçamento base 4 px, raio base, 2 sombras, movimento (rápido, médio, curva de entrada) com
  prefers-reduced-motion.
- Vídeo: fundo do vídeo (claro ou escuro), personalidade de movimento (impacto, luxo ou divertido).

## 2. Componentes (padrão, hover, foco visível, ativo, desabilitado, carregando, erro)
Botões (primário, secundário, contorno, fantasma, perigo), campos com validação, select, checkbox,
card, selo, tabela com busca e paginação, abas, modal, drawer, menu, toast, tooltip, header com
menu no celular, rodapé com Termos de Uso e Política de Privacidade, estado vazio, skeleton, banner
de cookies. Alvo de toque ≥ 44 px. {{componentes específicos: card de produto, carrinho, agenda}}

## 3. Telas-chave (390 px e 1440 px)
{{home/landing, listagem e detalhe, checkout ou formulário, login, painel admin, 404}}
{{Vídeo: 3 quadros 1080×1920 (gancho, meio, CTA) com o tema}}

## 4. Entrega
- Página do design system com tokens, componentes e o que fazer / não fazer.
- Tokens em CSS (:root e .dark, nomes acima) e em JSON.
```

## Ao receber

1. Copie o recebido para `design/claude-design/` sem editar (é referência, não código de tela).
2. Passe os valores para `design/tokens.json`, partindo de `assets/tokens.modelo.json` (cada grupo explica a si mesmo em `$description`): variáveis de `:root` → `cor.claro`, de `.dark` → `cor.escuro`, fontes, escala, raio, sombras, movimento, destaque e modo do vídeo. Cor em `oklch()` pode ser colada como está; o script converte.
3. Rode `tokens.py` e abra a amostra ao lado do canvas: as cores e fontes têm de bater. Par reprovado no contraste: corrija o tom, avise o usuário de qual par mudou e por quê.
4. Escreva o `DESIGN.md` a partir de `assets/DESIGN.modelo.md`, com o "porquê" de cada escolha tirado do canvas.
5. `design/README.md`: origem Claude Design, link, data, versão (v1), o que ficou para iterar.
6. Mudança visual grande depois: volte ao Claude Design, novo hand off, suba a versão (v2) e gere de novo; as telas não mudam porque só usam tokens.
