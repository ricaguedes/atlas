---
name: planejamento-projeto-web
description: 'Planeja e constrói projetos web: site, landing page (de campanha ou imersiva, com rolagem cinematográfica), loja/e-commerce, SaaS, sistema, painel admin, app web. Use ao iniciar projeto web ou em "novo projeto", "quero criar um site/loja/sistema", "landing page", "site imersivo", "vídeo que anda com a rolagem", "parallax", "create a website / online store", "scrollytelling", "scroll animation site". Usa a marca do cliente do estúdio. Não use para vídeo nem para app de loja (skill app).'
---

# Projeto web

Fluxo: `0 estúdio e computador → 1 ideia → 2 Design System (portão) → 3 plano → 4 construir → 5 legal e lançamento (portão) → 6 aprender`. Não pule fase; nunca comece codando.

## Regras de ouro (nenhuma preferência desliga)

1. Nenhuma tela, componente ou CSS de produto antes do `DESIGN.md` aprovado pela skill `design` (repositório, banco e backend podem adiantar).
2. Com usuário externo (cadastro, login, formulário, compra, cookies de analytics/pixel), não vai ao ar sem `/termos`, `/privacidade`, aceite registrado e banner de cookies. Deploy de produção só com OK explícito do usuário.
3. Segredo só em variável de ambiente ou secrets do provedor; nunca no repositório, no chat nem em arquivo de exemplo.
4. UI só com tokens do `DESIGN.md`; cor crua é erro.
5. Não diga "pronto" sem build e `scripts/olhar.mjs` verde, com as imagens olhadas (site imersivo: também `scripts/rolar.mjs` verde e as folhas de contato olhadas).
6. Nenhuma skill edita a própria pasta; o que é do usuário e do cliente fica no estúdio.
7. Stack padrão (`references/stack-e-regras.md`) muda só com motivo claro e aviso.

`<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Método: `<skills>/estudio/references/metodo.md`. Node 22+ e Python 3.9+; no Windows, `python` (ou `py`).

## 0. Estúdio e computador

`estudio.py mostrar` (se ainda não rodou nesta conversa): cliente, marca, temporada, preferências. Outro cliente: `estudio.py cliente usar <slug>`; novo: skill `estudio`. Já existe `docs/IDEIA.md`, `DESIGN.md` ou `docs/PLANO.md`: retome da fase seguinte.

Computador: `bash <skills>/planejamento-projeto-web/scripts/verificar.sh` (Windows: `preparar-windows.ps1`); faltou algo, rode `preparar-mac.sh` (idempotente, `--help`). Só o usuário faz: senha de administrador, logins (`gh auth login`, `supabase login`, `vercel login`; no Claude Code com `!`) e nome/e-mail do Git (nunca invente). Rode o verificador de novo e só avance com tudo ok (ou com o usuário ciente do que falta).

## 1. Ideia (entrevista)

`metodo.md` §Perguntar, pulando o que o estúdio ou o pedido já respondem; seja sócio (riscos, esquecimentos, ideias melhores). Cubra: negócio, objetivo e público; páginas, funcionalidades, MVP × fase 2, papéis e o que o admin gerencia; "vai precisar de app nas lojas ou desktop?"; pagamento, frete, estoque, cupom, NF; marketing e SEO (pixels, WhatsApp, blog); marca que o estúdio não trouxe; prazo e orçamento. Campanha: datas no ar e oferta; sem temporada ativa, `estudio.py temporada criar "<nome sem o ano>" --inicio AAAA-MM-DD --fim AAAA-MM-DD`.

Grave `docs/IDEIA.md` (negócio, público, MVP, fase 2, decisões) e peça OK. Rolagem que conta a história (site imersivo): siga também o **Modo site imersivo**, abaixo.

## 2. Design System (portão)

Skill `design` (`<skills>/design/SKILL.md`): reaproveita o do cliente ou cria um novo, com a temporada como camada removível. Volte com `DESIGN.md` aprovado e tokens em `src/index.css`. No `AGENTS.md` e no `CLAUDE.md` do projeto (este pode ser só `@AGENTS.md`): UI só com tokens; mudança visual grande volta para a `design`.

## 3. Plano técnico

`docs/PLANO.md` pelo `references/stack-e-regras.md`, aprovado antes de construir: mapa de páginas, banco com RLS por papel, telas do admin, integrações e webhooks, `.env.example`, roadmap, checklist de lançamento, custos mensais (o `DESIGN.md` é referenciado, não repetido). Campanha: datas no ar e como reverter.

**Plataformas e linguagens:** celular e desktop pela skill `app` (`<skills>/app/SKILL.md`); com eles, monorepo (ex.: pnpm workspaces) com pacote comum de tipos, validação e cliente de API. Backend gerenciado no MVP, Go ao escalar.

## 4. Construir

Cada tarefa de código segue a skill `programar` (mapear, fonte única sem remendo, menor código, prova, revisor).
- Repositório privado, `.gitignore` com `.env*` (exceto `.env.example`) desde o 1º commit; `AGENTS.md` com stack, comandos e regras do design system.
- Mobile-first, acessível (contraste AA, foco visível, teclado), migrations versionadas e idempotentes, tipos gerados do banco.
- **Skills oficiais no projeto** (API, sintaxe e versão: a oficial vence; portões e fluxo: esta). Commite o `skills-lock.json` (conferido em 2026-11-30; `npx skills add --help`):
  ```bash
  npx skills add supabase/agent-skills --skill supabase supabase-postgres-best-practices -y
  npx skills add shadcn-ui/ui --skill shadcn -y
  npx skills add vercel-labs/agent-skills --skill web-design-guidelines vercel-react-best-practices -y
  npx skills add addyosmani/web-quality-skills --skill web-quality-audit -y
  ```
- Prova de tela: `npm run build`, `npx vite preview --port 4173` e `node <skills>/planejamento-projeto-web/scripts/olhar.mjs --url http://localhost:4173 --rotas / <rotas do PLANO.md>`. Reprova erro de console, rota quebrada e violação séria de a11y; salva 390 e 1440 px, claro e escuro, em `docs/telas/`: olhe as imagens.
- Tarefa grande: frentes por `metodo.md` §Frentes (banco e RLS, integrações, telas públicas, admin, legal e SEO), cada uma com o `DESIGN.md` no prompt.

## 5. Legal e lançamento (portão)

Revisão `web-design-guidelines` nas telas públicas e no admin (achados `arquivo:linha`: corrija ou justifique). Com usuário externo: `references/termos-e-privacidade.md`. Depois, `references/checklist-lancamento.md` inteiro. Domínio, DNS e deploy de produção só com OK do usuário.

## 6. Aprender e registrar

Seção "Aprender" da `estudio` (chaves `web.*`, ex.: `web.admin`, `web.pagamento`): pediu ou corrigiu, `aprender` na hora; escolheu uma vez, `--candidata` **antes** do `entregue`. `estudio.py entregue "web loja <url ou caminho>"`. Só preferência firme entra em `Aprendi: … (diga "esquece <chave>" para desfazer).`

**Escalar depois do MVP** (limite de plano, robô derrubando produção, tempo real pesando, controle de dados, e alguém para operar servidor): skill `web-escalar`; economia sozinha não justifica.

Mensagem final: `metodo.md` §Resumo final (pendências: deploy, domínio, revisão jurídica, logins).

## Modo site imersivo

Landing ou site de marca em que a rolagem conta a história (hero em camadas, vídeo que anda com a rolagem, trechos que grudam, trilho lateral). Mesmo fluxo e mesmos portões, com quatro acréscimos:
- **Fase 1:** `references/imersivo-roteiro.md`: perguntas próprias, jornada, curva de sentimento com um pico, gramática, assinatura e partitura em `docs/IMERSIVO.md`, mostrados ao usuário. Nada de mídia gerada, baixada ou paga antes.
- **Portão de impressão digital:** `python3 <skills>/planejamento-projeto-web/scripts/impressao.py checar docs/impressao.json` aprovado antes de escrever marcação (o site difere dos anteriores do estúdio em 4 de 6 dimensões).
- **Fase 4:** `references/imersivo-construir.md`: motor `assets/rolagem.js` + `assets/rolagem.css`, rosto em planos, mídia pelas skills `fotos-produto`, `acervo` e `video-ia` (custo antes), vídeo por `scripts/codificar-scrub.mjs`, direção de arte própria no celular, prova com `scripts/rolar.mjs` e folhas olhadas; diga que celular de verdade não foi coberto.
- **Fase 6:** `impressao.py registrar` e o registro guardado no estúdio (`estudio.py cliente peca`).

## Armadilhas

- Pixel e GA4 antes do consentimento reprovam o portão, mesmo com banner. RLS sem teste com anônimo, usuário e admin não passa.
- Vídeo de marketing (HyperFrames, Remotion): skill `video`, não esta.
