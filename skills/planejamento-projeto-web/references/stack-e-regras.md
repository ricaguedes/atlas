# Stack padrão e regras (fase 3 e 4)

A preferência do usuário ou do cliente vence. Confira versões (`npm view <pacote> version`); Vite 8 pede Node 20.19+ ou 22.12+.

## Stack

- Front: TypeScript estrito, React + Vite (sem Next.js), Tailwind v4 (plugin `@tailwindcss/vite`, sem `tailwind.config.js`) + shadcn/ui (`npx shadcn@latest init`) com os tokens do `DESIGN.md`; lucide-react; sonner.
- Dados: Supabase (banco, Auth, Storage); lógica sensível e chave secreta só em Edge Functions; login e-mail + Google.
- Pagamento: Asaas; pago só quando o webhook validado confirma.
- Hospedagem: Vercel via GitHub (push na `main` = deploy); DNS na Cloudflare (opcional).
- Serviços: Resend, Sentry, Turnstile, GA4, Meta Pixel, Search Console. Loja: Melhor Envio; Bling ou eNotas (NF-e).
- Landing sem login nem banco pode dispensar Supabase; termos e cookies valem se houver formulário ou pixel.

## Regras obrigatórias

- Tem banco → tem painel admin.
- Nomes em português, snake_case, sem acento nem ç (tabelas no plural, colunas, funções, enums, políticas, buckets, rotas): `itens_pedido`, `criado_em`, `/admin/pedidos`. Exceções: nomes do Supabase, `id`, palavras reservadas.
- RLS em todas as tabelas, testada com anônimo, usuário e admin lendo dado alheio; Security Advisors zerados; campo sensível (papel, valor, situação) nunca editável pelo cliente. Política por operação e papel, `TO authenticated`, `(select auth.uid())` e predicado de dono. Armadilhas silenciosas: UPDATE precisa de política SELECT **e** `WITH CHECK` (sem a 1ª devolve 0 linhas sem erro; sem a 2ª deixa trocar o dono); nunca autorizar por `user_metadata` (o usuário edita): `app_metadata` ou tabela de papéis; view com `security_invoker = true`; `SECURITY DEFINER` com `SET search_path = ''` e `REVOKE EXECUTE … FROM PUBLIC, anon`. Buckets privados por padrão; `service_role` só no servidor.
- Zod no front e nas Edge Functions. Webhook: assinatura validada e idempotente.
- Migrations versionadas e idempotentes, nunca banco de produção à mão. Índice em toda FK e coluna de política; em produção `CREATE INDEX CONCURRENTLY` e `SET lock_timeout = '5s'`; paginação por chave, não `OFFSET` alto.
- CI: lockfile + `npm ci`, versões fixadas, Dependabot; action de terceiros por **SHA**; `permissions: contents: read`; segredo nunca em `pull_request_target`.
- Core Web Vitals (p75 de campo): LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1, TTFB < 800 ms; sem dado de campo, Lighthouse mobile ≥ 90 como sentinela (nunca diga que reprovou sem medir). Imagem com `width`/`height`; a do LCP com `fetchpriority="high"`, o resto `loading="lazy"`; terceiros adiados e após consentimento; páginas públicas pré-renderizadas.

## Painel admin (usado por leigos)

Linguagem simples, resumo na entrada, upload com prévia, exclusão lógica com confirmação, estados vazio/erro/carregando, funciona no celular, só admin via RLS. Listas com busca, filtro e página na URL; >50 itens paginados; `Intl` pt-BR. Formulários: `type`/`inputmode`/`autocomplete` certos, erro inline com foco no 1º, aviso ao sair com alteração não salva.
