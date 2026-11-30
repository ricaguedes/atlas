# Qualidade: checklist de aprovação

Antes de mostrar qualquer proposta (A ou B) e ao revisar um design system pronto. O que reprova volta para ajuste antes do OK.

## 1. Automático (tem que passar)

- `tokens.py design/tokens.json` com **0 falhas** em claro, escuro e cada temporada; avisos lidos e decididos (ex.: `primary` não serve como cor de link).
- Fontes existem no Google Fonts com os pesos listados (ou estão em `marca/` com licença).
- `tokens.json` sem valor solto repetido: a mesma cor em dois papéis usa alias (`{marca.primaria}`).

## 2. Olhando a amostra (claro, escuro, celular)

- [ ] Dá para dizer de que negócio é **sem ler o texto**? Se servia para qualquer cliente, não está pronto.
- [ ] Existe **um** elemento memorável, e o resto está quieto em volta.
- [ ] Hierarquia em 3 segundos (título, ação principal, apoio); uma ação primária por tela; apoio em `muted-foreground`.
- [ ] Estados: hover, foco (anel visível), desabilitado, carregando, erro, vazio. Erro diz o que houve e como resolver.
- [ ] Escuro com cara própria: fundo não é preto puro, saturadas suavizadas.
- [ ] Celular (390 px): nada corta nem rola de lado, botões ≥ 44 px, corpo ≥ 16 px. Linha longa entre 45 e 75 caracteres.
- [ ] Vídeo (se usado): seção vídeo legível no tamanho do celular; destaque só na palavra-chave e no CTA; logo aparece bem no fundo. O still real do `tema.ts` vem depois do roteiro.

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
| quase-preto com um único verde-ácido ou vermelhão | idem; preto e cinzas da escala do tema |
| layout de jornal (fios finos, raio 0, colunas densas); monoespaçada em rótulo pequeno de dado; rótulo "PALAVRA — fragmento" | estrutura que codifica algo do conteúdo |
| herói "número grande + rótulo pequeno + gradiente" | o que é mais característico do negócio (foto real, produto, demonstração) |
| "01 / 02 / 03" em conteúdo que não é sequência | numerar só passos reais |
| "→" em todo link e botão; meta com "A · B · C" | verbo claro no botão |
| animação de entrada em cada seção e hover em cada card | um momento orquestrado; movimento que responde à ação |
| glassmorphism, blobs, brilho neon que não é o `estilo` escolhido | superfície sólida e borda sutil; estilo só o escolhido no catálogo |
| texto genérico ("Soluções inovadoras para o seu negócio") | frase específica do negócio, voz ativa |

A pergunta "outro cliente do segmento chegaria nisso?" já foi feita no plano (sistema-proprio §1); aqui, confira se a amostra ainda responde "não".

## 4. WCAG 2.2 que o design system decide

- 1.4.3 (AA): texto 4,5:1; grande (≥ 24 px, ou ≥ 18,66 px negrito) 3:1. 1.4.6 (AAA): 7:1 (idoso, saúde, governo).
- 1.4.11 (AA): 3:1 em borda de campo, ícone que informa, anel de foco, partes de gráfico. 1.4.1 (A): cor nunca é o único sinal.
- 1.4.4/1.4.10 (AA): rem; 320 px sem rolagem lateral. 1.4.12 (AA): aguenta altura de linha 1.5 sem cortar.
- 2.4.7 (AA): `ring` em todo focável, nunca `outline: none` sem substituto. 2.4.11 (AA): header fixo, toast e cookies não cobrem o foco. 2.4.13 (AAA): anel ≥ 2 px e 3:1 (o padrão já atende).
- 2.5.8 (AA): alvo ≥ 24 px; a skill usa 44 px. 2.3.3 (AAA): `prefers-reduced-motion` (o `tokens.css` zera as durações). 3.3.1/3.3.3: erro em texto que identifica o campo e sugere a correção.

## 5. Pedir o OK

Formato no passo 4 do `SKILL.md`; aprovar é a recomendada só se tudo acima passou. Registre a aprovação com data em `design/README.md`.
