# Checklist de lançamento (fase 5: tudo ok antes do deploy de produção)

## Legal (portão)
- [ ] `/termos` e `/privacidade` publicadas com dados reais, versão e data
- [ ] Aceite registrado no cadastro (`aceites_termos`), checkbox desmarcado
- [ ] Banner de cookies; GA4/Pixel só após consentimento
- [ ] Links no rodapé, cadastro e checkout; e-mail do titular visível; exclusão de conta funcionando

## Design
- [ ] `DESIGN.md` aprovado e `design/README.md` com link/origem
- [ ] Nenhuma cor crua no código (buscar `#`, `rgb(`, `bg-gray-`, `text-red-` etc.)
- [ ] `olhar.mjs` verde nas rotas do plano (390 e 1440 px, claro e escuro) e as imagens olhadas
- [ ] Campanha sazonal: data de entrada e saída do ar definidas; tema da temporada numa camada removível

## Segurança
- [ ] RLS em todas as tabelas, testado com anônimo, usuário e admin
- [ ] Security Advisors do Supabase zerados
- [ ] Nenhum segredo no repositório (`git log -p | grep -i -E "key|secret|token"` limpo); secrets na Vercel/Supabase
- [ ] Webhook de pagamento testado com o mesmo evento 2× e fora de ordem; pago só após evento confirmado na API do provedor; Turnstile nos formulários públicos
- [ ] Cabeçalhos: HSTS 1 ano com subdomínios, `nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `frame-ancestors 'none'`, `Permissions-Policy` mínima, CSP primeiro em modo report (`vercel.json`; no Traefik, `web-escalar/assets/stack-servico.yml`)

## Qualidade
- [ ] Build sem erro; fluxos principais testados de ponta a ponta (cadastro, login, compra/lead, admin)
- [ ] Core Web Vitals (p75: LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1); sem dado de campo, Lighthouse mobile ≥ 90
- [ ] Acessibilidade: `olhar.mjs` sem violação séria; teclado, foco visível e `alt` conferidos à mão
- [ ] Página 404, estados vazios, erros amigáveis; Sentry recebendo erros

## SEO e marketing
- [ ] `<html lang="pt-BR">`, 1 `h1` por página, title/description e canonical por página, Open Graph com imagem, favicon; dados estruturados (Organization; Product na loja) validados no Rich Results Test
- [ ] `sitemap.xml`, `robots.txt`, Search Console verificado
- [ ] GA4 e Meta Pixel (com consentimento) disparando os eventos-chave

## Operação
- [ ] Domínio + HTTPS; e-mails transacionais (Resend) com SPF/DKIM/DMARC
- [ ] Backup do banco ativo; admin criado; usuário sabe usar o painel
- [ ] Custos mensais revisados com o usuário
- [ ] `DESIGN.md`, `docs/PLANO.md` e `AGENTS.md` atualizados com o que foi construído
- [ ] OK explícito do usuário para o deploy de produção
