---
name: planejamento-projeto-web
description: 'Planeja e constrói projetos web: site, landing page (inclusive de campanha), loja/e-commerce, SaaS, sistema, painel admin, app web. Use ao iniciar projeto web ou em "novo projeto", "quero criar um site/loja/sistema", "landing page", "create a website / web app / online store". Usa a marca do cliente do estúdio e a temporada ativa; exige Design System antes de codar e termos/privacidade antes de publicar. Não use para vídeo nem para app de loja (skill app).'
---

# Projeto web

Fluxo: `0 estúdio e computador → 1 ideia → 2 Design System (portão) → 3 plano → 4 construir → 5 legal e lançamento (portão) → 6 aprender`. Não pule fase. Nunca comece codando.

## Regras de ouro (nenhuma preferência desliga)

1. Nenhuma tela, componente ou CSS de produto antes de existir `DESIGN.md` aprovado pela skill `design`. Repositório, banco e backend podem adiantar.
2. Com usuário externo (cadastro, login, formulário, compra, cookies de analytics/pixel), não vai ao ar sem `/termos`, `/privacidade`, aceite registrado e banner de cookies. Deploy de produção só com OK explícito do usuário.
3. Segredo só em variável de ambiente ou secrets do provedor. Nunca no repositório, no chat nem em arquivo de exemplo.
4. UI só com tokens do `DESIGN.md`; cor crua é erro.
5. Não diga "pronto" sem build e sem `scripts/olhar.mjs` verde (fase 4), e sem olhar as imagens. Se não deu para validar, diga isso.
6. Nenhuma skill edita a própria pasta. O que é do usuário e do cliente fica no estúdio.
7. Stack padrão (`references/stack-e-regras.md`) muda só com motivo claro e aviso.

`<skills>` = pasta-mãe da pasta desta skill (onde ficam as irmãs `estudio`, `design`, `app`); `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Perguntar, decidir, delegar em frentes e provar: `<skills>/estudio/references/metodo.md`. Precisa de Node 22+ e Python 3.9+; no Windows use `python` (ou `py`) no lugar de `python3`.

## 0. Estúdio e computador

```bash
estudio.py mostrar          # se ainda não rodou nesta conversa
```

Traz cliente ativo, marca (cores, fontes, tom, público, CTA), temporada em vigor e preferências. Pedido cita outro cliente: `estudio.py cliente usar <slug>`; cliente novo: siga a skill `estudio`. Precedência de fontes: seção "Ler o contexto" da skill `estudio`. Sem a skill `estudio`, siga sem ela e pergunte a marca na fase 1. Projeto que já tem `docs/IDEIA.md`, `DESIGN.md` ou `docs/PLANO.md`: leia e retome da fase seguinte.

Computador: rode `bash <skills>/planejamento-projeto-web/scripts/verificar.sh` (Windows: `preparar-windows.ps1`). Faltou algo: rode você mesmo `preparar-mac.sh` (ou o `.ps1`); são idempotentes e têm `--help`. Só o usuário faz: senha de administrador (Homebrew, Xcode CLT), logins (`gh auth login`, `supabase login`, `vercel login`; no Claude Code com `!` na frente) e nome/e-mail do Git (pergunte, nunca invente). Rode o verificador de novo e só avance com tudo ok, ou com o usuário ciente do que falta.

## 1. Ideia (entrevista)

Perguntas pelo `metodo.md` §Perguntar; pule o que o estúdio ou o pedido já respondem. Você é sócio, não digitador: aponte riscos, esquecimentos e ideias melhores.

- Negócio: o que é, objetivo (vender, captar lead, operar), público, referências que gosta.
- Escopo: páginas e funcionalidades, MVP × fase 2; papéis de usuário e o que o admin gerencia. "Vai precisar de app nas lojas ou desktop no futuro?" Se sim, planeje já (fase 3).
- Operação: pagamento, assinatura, frete, estoque, cupom, NF; marketing e SEO (pixels, WhatsApp, blog).
- Marca: só o que o estúdio não trouxe (logo, cores, fontes, personalidade).
- Site ou landing de campanha: datas de entrada e saída do ar, oferta, mensagens. Use a temporada ativa; se não existir, `estudio.py temporada criar "<nome sem o ano>" --inicio AAAA-MM-DD --fim AAAA-MM-DD`.
- Prazo e orçamento de ferramentas.

Grave `docs/IDEIA.md` (negócio, público, MVP, fase 2, decisões) e peça OK.

## 2. Design System (portão)

Siga a skill `design` (`<skills>/design/SKILL.md`): reaproveita o design system do cliente no estúdio ou cria um novo (Claude Design ou próprio), com a temporada como camada removível. Volte com o `DESIGN.md` aprovado e os tokens gerados por ela em `src/index.css`. Registre no `AGENTS.md` e no `CLAUDE.md` do projeto (este pode conter só `@AGENTS.md`): UI só com tokens; mudança visual grande volta para a skill `design`.

## 3. Plano técnico

Siga `references/stack-e-regras.md`. Entregue em `docs/PLANO.md` e aprove antes de construir: escopo e mapa de páginas; banco com RLS por papel; telas do admin; integrações e webhooks; pastas e `.env.example`; roadmap com checklist; checklist de lançamento (`references/checklist-lancamento.md`); custos mensais. O `DESIGN.md` é referenciado, não repetido. Campanha sazonal: inclua data de entrada e saída do ar e como reverter.

**Plataformas e linguagens** (bloco do `docs/PLANO.md`):
- TypeScript em tudo. Web: React + Vite.
- App de celular: Expo (React Native) com OTA (EAS Update) desde o início; detalhes na skill `app` (`<skills>/app/SKILL.md`).
- Desktop: Electron só se o caso exigir (offline, periféricos, impressão local).
- Backend: gerenciado no MVP; Go quando escalar (skill `web-escalar`).
- Com app ou desktop no plano: monorepo simples (ex.: pnpm workspaces) com pacote comum de tipos, validação e cliente de API para todos usarem o mesmo.

## 4. Construir

- `git init`, repositório privado no GitHub, `.gitignore` com `.env*` (exceto `.env.example`) desde o primeiro commit. `AGENTS.md` e `CLAUDE.md` do projeto com stack, comandos (dev, build, test) e regras do design system.
- **Skills oficiais no projeto.** API, sintaxe e versão: a oficial vence; portões, nomes e fluxo: esta skill. Instale e commite o `skills-lock.json` (comandos conferidos em 2026-11-30; outros agentes e flags: `npx skills add --help`):
  ```bash
  npx skills add supabase/agent-skills --skill supabase supabase-postgres-best-practices -y
  npx skills add shadcn-ui/ui --skill shadcn -y
  npx skills add vercel-labs/agent-skills --skill web-design-guidelines vercel-react-best-practices -y
  npx skills add addyosmani/web-quality-skills --skill web-quality-audit -y
  ```
- Mobile-first, acessível (contraste AA, foco visível, teclado), migrations versionadas e idempotentes, tipos gerados do banco.
- Prova de tela: `npm run build`, suba `npx vite preview --port 4173` e rode `node <skills>/planejamento-projeto-web/scripts/olhar.mjs --url http://localhost:4173 --rotas / <rotas do PLANO.md>` (`--help`). Reprova erro de console, rota quebrada e violação séria de a11y; salva 390 e 1440 px, claro e escuro, em `docs/telas/`: olhe as imagens.
- Tarefa grande: frentes por `metodo.md` §Frentes (banco e RLS, integrações, telas públicas, admin, páginas legais e SEO), cada uma com o `DESIGN.md` no prompt.

## 5. Legal e lançamento (portão)

Rode a revisão `web-design-guidelines` nas telas públicas e no admin (achados `arquivo:linha`: corrija ou justifique). Com usuário externo, siga `references/termos-e-privacidade.md` (pede os dados reais do negócio; avise que é modelo e recomende revisão por advogado). Depois rode `references/checklist-lancamento.md` inteiro. Domínio, DNS e deploy de produção só com OK do usuário.

## 6. Aprender e registrar (sempre, na entrega)

Regra e comandos na seção "Aprender" da `estudio` (chaves `web.*`, ex.: `web.admin`, `web.pagamento`). Pediu ("sempre", "nunca", "lembra") ou corrigiu: `estudio.py aprender` na hora. Escolheu uma vez: `aprender ... --candidata` **antes** do `entregue`. Registre: `python3 <skills>/estudio/scripts/estudio.py entregue "web loja <url ou caminho>"`. Só preferência firme entra na linha final `Aprendi: … (diga "esquece <chave>" para desfazer).`; candidata não se anuncia.

## Depois do MVP: escalar

Sistema já no ar com limite de plano ou robô derrubando produção, banco sem controle de config, tempo real pesando ou perdendo eventos, ou necessidade de controle de dados e segredos, e com alguém para operar servidor: passe para a skill `web-escalar` (backend Go, Postgres próprio, VPS, sem parar o sistema). Economia sozinha não justifica.

## Mensagem final

`metodo.md` §Resumo final: o que foi feito e onde (repositório, URL), como foi validado, o que ficou pendente (deploy, domínio, revisão jurídica, logins) e `Aprendi:`.

## Armadilhas

- Pixel e GA4 carregando antes do consentimento reprovam o portão 2, mesmo com banner.
- RLS só passa depois de testar com anônimo, usuário e admin; "tem política" não basta.
- Remotion e vídeo de marketing: use a skill `video`, não esta.
