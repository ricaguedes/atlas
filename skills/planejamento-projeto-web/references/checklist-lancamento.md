# Checklist de lançamento (fase 5: tudo ok antes do deploy de produção)

## Legal (portão)
- [ ] `/termos` e `/privacidade` com dados reais, versão e data; links no rodapé, cadastro e checkout
- [ ] Aceite registrado (`aceites_termos`), checkbox desmarcado; e-mail do titular visível; exclusão de conta funcionando
- [ ] Banner de cookies; GA4/Pixel só após consentimento

## Design
- [ ] `DESIGN.md` aprovado e `design/README.md` com origem
- [ ] Nenhuma cor crua (buscar `#`, `rgb(`, `bg-gray-`, `text-red-`)
- [ ] `olhar.mjs` verde nas rotas do plano (390 e 1440 px, claro e escuro) e imagens olhadas
- [ ] Campanha: datas no ar; tema da temporada em camada removível

## Segurança
- [ ] RLS testado com anônimo, usuário e admin; Security Advisors zerados
- [ ] Nenhum segredo no repositório (`git log -p | grep -i -E "key|secret|token"` limpo)
- [ ] Webhook de pagamento testado com o mesmo evento 2× e fora de ordem; pago só após confirmação na API do provedor; Turnstile nos formulários públicos
- [ ] Cabeçalhos: HSTS 1 ano com subdomínios, `nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `frame-ancestors 'none'`, `Permissions-Policy` mínima, CSP primeiro em modo report (`vercel.json`; no Traefik, `web-escalar/assets/stack-servico.yml`)

## Qualidade
- [ ] Build sem erro; cadastro, login, compra/lead e admin testados de ponta a ponta
- [ ] Core Web Vitals nas metas do `stack-e-regras.md`
- [ ] `olhar.mjs` sem violação séria de a11y; teclado, foco e `alt` conferidos à mão
- [ ] Página 404, estados vazios, erros amigáveis; Sentry recebendo

## SEO e marketing
- [ ] `<html lang="pt-BR">`, 1 `h1`, title/description/canonical por página, Open Graph com imagem, favicon; dados estruturados (Organization; Product na loja) no Rich Results Test
- [ ] `sitemap.xml`, `robots.txt`, Search Console verificado; GA4 e Pixel (com consentimento) disparando os eventos-chave

## Operação
- [ ] Domínio + HTTPS; e-mails transacionais com SPF/DKIM/DMARC
- [ ] Backup do banco ativo; admin criado; usuário sabe usar o painel; custos mensais revisados
- [ ] `DESIGN.md`, `docs/PLANO.md` e `AGENTS.md` atualizados
- [ ] OK explícito do usuário para o deploy de produção
