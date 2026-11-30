# Termos de Uso e Política de Privacidade (LGPD), fase 5

Pergunte os dados reais (razão social, CNPJ, endereço, e-mail do encarregado/DPO, dados coletados e para quê, com quem compartilha, tempo de guarda, se vende online, foro). Português simples; avise que é modelo e recomende revisão por advogado.

**`/privacidade`:** controlador e encarregado; dados por origem (informados, automáticos, de terceiros como login Google); finalidade e **base legal** de cada um (LGPD art. 7º: contrato, obrigação legal como NF-e, legítimo interesse, consentimento para marketing e pixels); operadores (hospedagem, pagamento, e-mail, analytics, frete, NF-e), só o necessário; transferência internacional; cookies (essenciais × analytics × marketing, como recusar e reabrir o banner); guarda (fiscais 5 anos, conta até a exclusão, logs 6 meses — Marco Civil art. 15); direitos do titular (art. 18: confirmação, acesso, correção, anonimização/eliminação, portabilidade, informação sobre compartilhamento, revogação do consentimento) e **como pedir** (e-mail + prazo); segurança e incidentes; crianças (se aplicável); versão + data no topo.

**`/termos`:** quem presta (razão social, CNPJ) e aceitação; serviço; cadastro (dados verdadeiros, senha, idade mínima, suspensão); condutas proibidas; compras (preços, meios, entrega, **arrependimento de 7 dias** em compra online — CDC art. 49, trocas, garantia, reembolso); assinaturas (renovação, cancelamento); propriedade intelectual; responsabilidades sem afastar direitos do consumidor; comunicações e como sair; alterações com novo aceite; lei e foro; contato.

## Implementação

- Rotas públicas pré-renderizadas com "Versão X — atualizada em DD/MM/AAAA"; texto versionado no repositório (ex.: `src/conteudo/legal/termos.md`). Links no rodapé, no cadastro e no checkout.
- Cadastro: checkbox **desmarcado** "Li e aceito os Termos de Uso e a Política de Privacidade" (links em nova aba); sem marcar, não envia. Marketing = checkbox separado e opcional.
- Registro do aceite (migration):
  ```sql
  create table if not exists public.aceites_termos (
    id uuid primary key default gen_random_uuid(),
    usuario_id uuid not null references auth.users(id) on delete cascade,
    documento text not null check (documento in ('termos','privacidade','marketing')),
    versao text not null,
    aceito_em timestamptz not null default now(),
    ip inet,
    user_agent text
  );
  alter table public.aceites_termos enable row level security;
  -- usuário lê e insere só os próprios; ninguém edita/apaga pelo cliente; admin lê tudo
  ```
  Gravar via Edge Function (IP confiável). Versão nova: novo aceite no próximo login.
- Banner: "Aceitar", "Recusar", "Personalizar"; GA4/Pixel **só após aceite** (Consent Mode v2, os quatro sinais em `denied` até lá); escolha reabrível pelo rodapé ("Preferências de cookies").
- Área do usuário: "Baixar meus dados" e "Excluir minha conta" (exclusão lógica + anonimização, mantendo o que a lei obriga).
- Formulário de lead sem login: frase com link para a Política abaixo do botão. Campanha com cupom ou sorteio: regras, prazo e quem participa na própria página.
