# Limites e checklists por canal

Leia no passo 4 (rascunho) e 6 (métrica). Limites mudam: a data de cada conferência está ao lado (✔ conferido na fonte oficial · ⚠ não confirmado). O `scripts/checar_copy.py` aplica a tabela da seção 1; mudou o limite, mude lá e aqui no mesmo commit.

## 1. Tabela de limites (campo `## canal.campo` do `copy.md`)

| campo | limite | tipo | fonte |
|---|---|---|---|
| `meta.texto_principal` | 125 recomendados (visíveis antes do "ver mais") | aviso | ✔ guia de anúncios Meta 30/11/2026 |
| `meta.titulo` | 40 recomendados | aviso | ✔ 30/11/2026 |
| `meta.descricao` | 30 visíveis (muitas vezes some) | aviso | ⚠ |
| `google.titulo` | 30 cada linha (até 15 linhas) | reprova | ✔ 30/11/2026 |
| `google.descricao` | 90 cada linha (até 4) | reprova | ✔ 30/11/2026 |
| `google.caminho` | 15 cada linha (2) | reprova | ✔ 30/11/2026 |
| `tiktok.texto` | 100 (anúncio não-Spark; sem link, @ nem hashtag) | aviso | ⚠ limite não achado na ajuda oficial em 30/11/2026 |
| `email.assunto` | 60 (núcleo nos 35 primeiros) | aviso | prática |
| `email.preheader` | 40–140 | aviso | prática |
| `sms.texto` | 160 sem acento; **70** com acento ou emoji (por parte) | reprova | padrão GSM |
| `whatsapp.corpo` | 1.024 (modelo oficial) | reprova | ✔ 30/11/2026 |
| `whatsapp.cabecalho` / `whatsapp.rodape` | 60 | reprova | ✔ 30/11/2026 |
| `whatsapp.botao` | 25 | reprova | ✔ 30/11/2026 |
| `instagram.legenda` | 2.200; gancho nos 125 primeiros | reprova | ⚠ |
| `instagram.hashtags` | 5 por post | reprova | ✔ anúncio do chefe do Instagram, 19/12/2025 (antes 30) |
| `instagram.bio` | 150 | reprova | ⚠ |
| `ml.titulo` (Mercado Livre) | 60 | reprova | ⚠ |
| `seo.title` / `seo.description` | 60 / 160 | aviso | prática |
| `linkedin.texto` | 210 visíveis antes do "ver mais" | aviso | ⚠ |

"Visível" = cabe antes do corte; passar não quebra, só esconde: o gancho e o benefício vão antes.

## 2. Checklists curtos

- **Meta:** 1 ideia, 1 público, 1 CTA (botão nativo). Entregue 3–5 textos principais e 3–5 títulos (a Meta combina). Sem atributo pessoal, antes e depois de corpo, promessa de renda. O criativo pesa mais que o texto.
- **Google Pesquisa:** títulos independentes (combinam em qualquer ordem): 3–5 com a palavra-chave, 3 de benefício, 2 de prova, 2 de CTA, 1–2 com a marca. Sem emoji, "!!!", caixa alta, telefone no texto.
- **TikTok:** o que vende é o falado e escrito nos 1–3 s iniciais: gancho é roteiro (skill `video`), não legenda.
- **E-mail:** remetente = pessoa + marca; 1 objetivo, 1 CTA (repetido no máx. 2x); parágrafos de 1–3 linhas; descadastro em 1 clique; nunca lista comprada. Sequências: boas-vindas (3–5 em 7–10 dias), carrinho abandonado (1 h, 24 h, 72 h), pós-compra, reativação.
- **SMS:** identifique a empresa e como sair ("SAIR"). Em pt-BR, escreva sem acento ou conte 70.
- **WhatsApp:** 1ª mensagem fria com até 3 linhas, nome, de onde veio e uma pergunta fácil; sem link nem "textão". Modelo oficial: categoria marketing × utilidade (marketing disfarçado é reprovado). Preço e condição por texto (fica registrado). Follow-up 2–3 toques, cada um com algo novo; pare no "não".
- **Página de vendas:** acima da dobra no celular: headline (até ~12 palavras), subtítulo, CTA, prova curta. Ordem: promessa → situação → mecanismo → benefícios → prova → oferta → garantia → perguntas (5–8) → CTA final; CTA a cada 1–2 telas. Comprimento cresce com preço e desconfiança. Rodapé: CNPJ, endereço, trocas e privacidade.
- **Página de produto / marketplace:** título = o que é + atributo de busca + diferencial; sem "promoção", "frete grátis" ou emoji no título. 3–5 bullets FAB; medidas, material, garantia e prazo explícitos (CDC art. 31: informação clara, em português). Responda no texto as 5 perguntas mais feitas.
- **Legenda e bio:** alt text e calendário são da skill `conteudo`; aqui só o texto pedido isolado.

## 3. A métrica certa (entregue junto)

| canal | meça | não meça |
|---|---|---|
| anúncio | CTR do link e custo por resultado (venda, lead, conversa) | curtida, alcance |
| e-mail | taxa de clique e venda por envio | abertura (inflada pela proteção de privacidade do Apple Mail) |
| página | conversão da página | tempo na página sozinho |
| WhatsApp / SMS | taxa de resposta e de venda | entregue |
| post | salvamentos e compartilhamentos | curtida |

Teste A/B: mude 1 elemento por vez (gancho ou headline primeiro: maior efeito); espere volume (ordem de 100 conversões por variação ou 1–2 semanas em anúncio). Vencedor confirmado pelo usuário vira `copy.vencedor_<canal>` no estúdio.
