# Stack padrão e regras (fase 3 e 4)

Padrão com saída: a preferência do usuário, do cliente ou do pedido (estúdio) vence; mudar só com motivo claro e aviso. Confira a versão atual de cada pacote (`npm view <pacote> version`) antes de fixar. Vite 8 pede Node 20.19+ ou 22.12+; use o Node LTS atual.

## Stack

- Front: TypeScript estrito, React + Vite (sem Next.js), Tailwind v4 (sem `tailwind.config.js`; plugin `@tailwindcss/vite`) + shadcn/ui (`npx shadcn@latest init`) com os tokens do `DESIGN.md`; lucide-react; sonner.
- Dados: Supabase (banco, Auth, Storage). Lógica sensível e chave secreta só em Edge Functions. Login por e-mail + Google (OAuth no Supabase Auth).
- Pagamento: Asaas; pago só quando o webhook validado confirma.
- Hospedagem: Vercel via GitHub (push na `main` = deploy); DNS na Cloudflare (opcional).
- Serviços: Resend (e-mail), Sentry (erros), Turnstile (anti-bot), GA4, Meta Pixel, Search Console.
- Loja: Melhor Envio (frete); Bling ou eNotas (NF-e).
- Site estático sem login nem banco (landing page): pode dispensar Supabase; Termos e cookies continuam valendo se houver formulário ou pixel.

## Regras obrigatórias

- Tem banco → tem painel admin.
- Nomes em português, snake_case, sem acento nem ç: tabelas (plural), colunas, funções, enums, políticas, buckets, rotas, pastas. Ex.: `itens_pedido`, `criado_em`, `/admin/pedidos`. Exceções: nomes do Supabase (`auth.uid()`), `id`, palavras reservadas.
- RLS em todas as tabelas; tabela sem política = sem acesso; campo sensível (papel, valor, situação) nunca editável pelo cliente. Política por operação e papel, `TO authenticated`, com `(select auth.uid())` e predicado de dono. Armadilhas silenciosas: UPDATE precisa de política SELECT **e** `WITH CHECK` (sem a 1ª devolve 0 linhas sem erro; sem a 2ª deixa trocar o dono); nunca autorizar por `user_metadata` (o usuário edita): use `app_metadata` ou tabela de papéis; view com `security_invoker = true`; `SECURITY DEFINER` (ex.: função de admin) com `SET search_path = ''` e `REVOKE EXECUTE … FROM PUBLIC, anon`. Buckets privados por padrão; `service_role` só no servidor.
- Testar com anônimo, usuário e admin tentando ler dado alheio; zerar os Security Advisors do Supabase.
- Validação com Zod no front e nas Edge Functions. Webhook: validar assinatura e ser idempotente.
- `.env` local, secrets no Supabase e na Vercel, `.env.example` só com nomes.
- Migrations versionadas e idempotentes; nunca alterar o banco de produção à mão. Índice em toda FK e coluna usada em política; em produção `CREATE INDEX CONCURRENTLY` e `SET lock_timeout = '5s'`; paginação por chave, não `OFFSET` alto (resto: skill oficial `supabase-postgres-best-practices`).
- Dependências e CI: lockfile commitado e `npm ci`; versões fixadas; Dependabot ligado. Action de terceiros fixada por **SHA**, não por tag; `permissions: contents: read` como padrão do workflow; segredo nunca em `pull_request_target`.
- Desempenho (Core Web Vitals, p75 de campo): LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1, TTFB < 800 ms. Site novo sem dado de campo: Lighthouse mobile ≥ 90 como sentinela, e nunca diga que reprovou sem medir. Imagem com `width`/`height`; imagem do LCP com `fetchpriority="high"`, o resto `loading="lazy"`. Terceiros (GA4, Pixel) adiados e só após consentimento; páginas públicas pré-renderizadas.

## Painel admin (usado por leigos)

Menu curto, linguagem simples, resumo na entrada, upload com prévia, confirmação antes de excluir (exclusão lógica), estados de carregando, sucesso, erro e vazio, funciona no celular, acesso só admin via RLS. Listas com busca, filtro e página na URL; mais de 50 itens paginados ou virtualizados; dinheiro e data com `Intl` pt-BR. Formulários: `type`, `inputmode` e `autocomplete` certos, colar liberado, erro inline com foco no 1º erro, botão com spinner até enviar, aviso ao sair com alteração não salva.
