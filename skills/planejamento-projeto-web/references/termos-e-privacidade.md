# Termos de Uso e Política de Privacidade (LGPD), fase 5

Leia quando o projeto tiver cadastro, login, formulário, compra ou cookies de analytics/marketing. Sem isso, não publica.

Antes de escrever, pergunte os dados reais: razão social, CNPJ, endereço, e-mail do titular/encarregado (DPO), dados coletados e para quê, com quem compartilha, tempo de guarda, se vende online (CDC), foro. Escreva em português simples e avise: é um modelo, recomende revisão por advogado.

## Política de Privacidade (`/privacidade`) — seções
1. Quem somos (controlador: razão social, CNPJ, endereço, contato) e encarregado de dados (nome/e-mail)
2. Quais dados coletamos — por origem: informados (nome, e-mail, telefone, CPF, endereço), automáticos (IP, dispositivo, cookies, navegação), de terceiros (login Google)
3. Para que usamos cada dado e a **base legal** (LGPD art. 7º): execução de contrato, obrigação legal (ex.: NF-e), legítimo interesse, consentimento (marketing, pixels)
4. Com quem compartilhamos (operadores): hospedagem/banco (Supabase, Vercel), pagamento (Asaas), e-mail (Resend), analytics/anúncios (Google, Meta), frete (Melhor Envio/Correios), NF-e — só o necessário
5. Transferência internacional (servidores fora do Brasil) e salvaguardas
6. Cookies: essenciais × analytics × marketing, e como recusar/alterar (link para reabrir o banner)
7. Por quanto tempo guardamos (ex.: dados fiscais 5 anos; conta até a exclusão; logs 6 meses — Marco Civil art. 15)
8. Direitos do titular (art. 18): confirmação, acesso, correção, anonimização/eliminação, portabilidade, informação sobre compartilhamento, revogação do consentimento — e **como pedir** (e-mail + prazo de resposta)
9. Segurança (criptografia, controle de acesso, RLS) e incidentes
10. Crianças e adolescentes (se aplicável)
11. Alterações da política (versão + data no topo)

## Termos de Uso (`/termos`) — seções
1. Aceitação e quem presta o serviço (razão social, CNPJ)
2. Descrição do serviço
3. Cadastro: dados verdadeiros, guarda da senha, idade mínima, suspensão por uso indevido
4. Regras de uso e condutas proibidas
5. Compras/pagamentos (se houver): preços, meios, confirmação, entrega/frete, **direito de arrependimento de 7 dias** em compra online (CDC art. 49), trocas, garantia, reembolso
6. Assinaturas (se houver): renovação, cancelamento
7. Propriedade intelectual (marca, conteúdo, fotos)
8. Responsabilidades e limitações (sem afastar direitos do consumidor)
9. Comunicações (e-mail/WhatsApp) e como sair
10. Alterações dos termos (versão + data) e novo aceite
11. Lei aplicável e foro
12. Contato

## Implementação
- Rotas públicas `/termos` e `/privacidade`, pré-renderizadas, com "Versão X — atualizada em DD/MM/AAAA"; texto em arquivo versionado no repositório (ex.: `src/conteudo/legal/termos.md`).
- Links no rodapé de todas as páginas, no cadastro e no checkout.
- Cadastro: checkbox **desmarcado** "Li e aceito os Termos de Uso e a Política de Privacidade" (links abrem em nova aba); sem marcar, não envia. Marketing (e-mail/WhatsApp promocional) = checkbox separado e opcional.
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
  Gravar via Edge Function (IP confiável). Versão nova dos documentos: pedir novo aceite no próximo login.
- Banner de cookies: "Aceitar", "Recusar" e "Personalizar"; GA4/Pixel **só carregam após aceite** (Google Consent Mode v2, com os quatro sinais em `denied` até o aceite); escolha salva e reabrível pelo rodapé ("Preferências de cookies").
- Direitos do titular: e-mail de contato visível + na área do usuário "Baixar meus dados" e "Excluir minha conta" (exclusão lógica + anonimização, mantendo o que a lei obriga, ex.: fiscal).
- Formulários de lead sem login: frase curta com link para a Política abaixo do botão.
- Campanha com oferta, cupom ou sorteio: regras, prazo e quem participa escritos na própria página da campanha.
