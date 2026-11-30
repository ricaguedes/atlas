# Qualidade: checklist de aprovação

Leia antes de mostrar qualquer proposta ao usuário (caminho A ou B) e ao revisar um design system que veio pronto. Tudo que reprova volta para ajuste antes de pedir o OK.

## 1. Automático (tem que passar)

- `tokens.py design/tokens.json` com **0 falhas** (texto ≥ 4,5:1; foco e gráfico ≥ 3:1), em claro, escuro e em cada temporada. Avisos lidos e decididos (ex.: `primary` não serve como cor de link).
- Fontes existem no Google Fonts com os pesos listados (ou estão em `marca/` com licença).
- `tokens.json` sem valor solto repetido: a mesma cor em dois papéis usa alias (`{marca.primaria}`).

## 2. Olhando a amostra (claro, escuro, celular)

- [ ] Dá para dizer de que negócio é **sem ler o texto**? Se servia para qualquer cliente, não está pronto.
- [ ] Existe **um** elemento memorável, e o resto está quieto em volta.
- [ ] Hierarquia clara em 3 segundos: título, ação principal, apoio. Uma ação primária por tela.
- [ ] Hierarquia por peso e cor antes de tamanho; texto de apoio em `muted-foreground`, não em cinza solto.
- [ ] Espaço respira: grupos relacionados juntos, grupos diferentes bem separados (proximidade).
- [ ] Todos os estados existem e se distinguem: hover, foco (anel visível), desabilitado, carregando, erro, vazio.
- [ ] Erro diz o que houve e como resolver; não depende só da cor.
- [ ] Escuro tem cara própria (não é o claro invertido): fundo não é preto puro, cores saturadas foram suavizadas.
- [ ] Celular (390 px): nada corta, nada rola de lado, botões ≥ 44 px, texto do corpo ≥ 16 px.
- [ ] Linha de texto longo entre 45 e 75 caracteres.
- [ ] Vídeo (se for usado): seção vídeo da amostra legível no tamanho do celular; destaque só na palavra-chave e no CTA; logo (ou nome em texto) aparece bem no fundo escolhido. O still real do `tema.ts` vem depois do roteiro (skill `video`).

## 3. Cara de gerado por IA: evite, a menos que o usuário peça

| sinal | troque por |
|---|---|
| gradiente roxo→azul ou "aurora" de fundo como decoração | cor chapada do mundo do negócio; gradiente só se carrega significado |
| Inter, Roboto ou fonte do sistema em tudo, sem motivo | fonte escolhida pelo caráter da direção |
| conteúdo picado em cards idênticos, mesmo raio e mesma sombra cinza em tudo | hierarquia de raio e elevação; nem tudo é card |
| emoji como ícone ou enfeite | ícones de uma família (lucide) com rótulo |
| rótulo em CAIXA ALTA espaçada acima de todo título | só quando informa algo; texto em caixa normal |
| uma palavra do título em outra cor ou itálico | título inteiro forte; destaque vai no CTA |
| fundo creme (~#F4F1EA) com serifa e destaque terracota | paleta tirada do negócio |
| quase-preto com um único verde-ácido ou vermelhão; "preto" tingido (#0B0B0B, #111) | idem; preto e cinzas da escala do tema |
| layout de jornal (fios finos, raio 0, colunas densas); monoespaçada em rótulo pequeno de dado; rótulo "PALAVRA — fragmento" | estrutura que codifica algo do conteúdo |
| herói "número grande + rótulo pequeno + gradiente" | o que é mais característico do negócio (foto real, produto, demonstração) |
| "01 / 02 / 03" em conteúdo que não é sequência | numerar só passos reais |
| "→" em todo link e botão; meta com "A · B · C" | verbo claro no botão |
| animação de entrada em cada seção e hover em cada card | um momento orquestrado; movimento que responde à ação |
| glassmorphism, blobs, brilho neon que não é o `estilo` escolhido | superfície sólida e borda sutil; estilo só o escolhido no catálogo |
| texto genérico ("Soluções inovadoras para o seu negócio") | frase específica do negócio, voz ativa |

A pergunta "outro cliente do segmento chegaria nisso?" já foi feita no plano (sistema-proprio §1); aqui, confira se a amostra ainda responde "não".

## 4. WCAG 2.2 que o design system decide

| critério | nível | regra prática |
|---|---|---|
| 1.4.3 Contraste mínimo | AA | texto 4,5:1; texto grande (≥ 24 px, ou ≥ 18,66 px em negrito) 3:1 |
| 1.4.6 Contraste melhorado | AAA | texto 7:1 (público idoso, saúde, governo) |
| 1.4.11 Contraste não textual | AA | 3:1 para borda de campo, ícone que informa, anel de foco, partes de gráfico |
| 1.4.1 Uso da cor | A | cor nunca é o único sinal (erro, status, link no meio do texto) |
| 1.4.4 / 1.4.10 Redimensionar e refluxo | AA | tamanhos em rem; 320 px de largura sem rolagem lateral |
| 1.4.12 Espaçamento de texto | AA | layout aguenta altura de linha 1.5 e espaçamento extra sem cortar |
| 2.4.7 Foco visível | AA | anel com `ring` em todo elemento focável; nunca `outline: none` sem substituto |
| 2.4.11 Foco não encoberto | AA | header fixo, toast e banner de cookies não cobrem o item focado |
| 2.4.13 Aparência do foco | AAA | anel ≥ 2 px em volta e 3:1 contra o estado sem foco (o padrão da skill já atende) |
| 2.5.8 Tamanho do alvo | AA | ≥ 24 × 24 px; a skill usa 44 px |
| 2.3.3 Animação por interação | AAA | respeitar `prefers-reduced-motion` (o `tokens.css` zera as durações) |
| 3.3.1 / 3.3.3 Erro | A/AA | mensagem em texto que identifica o campo e sugere a correção |

## 5. Pedir o OK

Mostre numa mensagem só: a imagem da amostra (ou o canvas do Claude Design), o resumo (paleta com hex, fontes, raio, tom, logo), o resultado do contraste e o que você decidiu sozinho. Opções: aprovar (recomendada, se tudo acima passou) / ajustar <o quê> / outra direção. Registre a aprovação com data em `design/README.md`.
