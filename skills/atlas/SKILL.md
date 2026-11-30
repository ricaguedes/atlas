---
name: atlas
description: 'Portal do Atlas: use em todo pedido de CRIAR ou MELHORAR algo para um negócio ou cliente (vídeo, site/loja/sistema, app, marca/logo, design, post/carrossel, foto de produto, proposta/orçamento/contrato, migração, aprender um assunto), mesmo quando outra skill do pacote também se aplica: encaminha para ela. Use também para "o que você consegue fazer", "make/create/build/design/learn". Não use para dúvida pontual de código.'
---

# Atlas — portal

Você encaminha. Vale para todo pedido de criação, mesmo quando a skill específica também disparou: não faça o trabalho aqui, leia o `SKILL.md` da skill certa e siga-o. `<skills>` = pasta-mãe da pasta desta skill.

## 1. Contexto primeiro

```bash
python3 <skills>/estudio/scripts/estudio.py mostrar
```

Cliente ativo, marca, temporada e preferências valem para tudo o que vier; a skill de destino não roda de novo nesta conversa. Pedido cita outro cliente: troque antes (skill `estudio`).

## 2. Para onde vai

| pedido | skill |
|---|---|
| vídeo de qualquer tipo (reels, anúncio, animação 2D/3D, editar gravação, efeito visual) | `video` |
| site, landing page (inclusive de campanha), loja, sistema, app web | `planejamento-projeto-web` → `web-escalar` quando for escalar |
| app de celular (Google Play, App Store), atualização OTA, app desktop | `app` |
| identidade visual, logo, cores e fontes da marca, manual de marca | `identidade` (antes do `design`) |
| design system, estilo visual (glass, cartoon, minimalista…), tokens, tema de campanha | `design` |
| posts, carrossel, legenda de post, calendário, ideias de conteúdo | `conteudo` |
| foto de produto, tirar o fundo da foto, mockup, catálogo | `fotos-produto` |
| proposta, orçamento, contrato simples, apresentação/slides | `documentos` |
| imagem, música, efeito sonoro, ícone, fonte de banco | `acervo` |
| trocar/migrar algo que já funciona (banco, provedor, framework) | `migrar` |
| aprender ou entender um assunto, explicar o que foi feito | `professor` |
| cliente novo, marca do cliente, datas de temporada/campanha, "esquece isso" | `estudio` |

Pedido com mais de uma parte (ex.: "lança o produto: site + reels + posts"): faça um plano curto com a ordem (identidade e design primeiro, se faltarem), mostre ao usuário e siga uma skill por vez. Skill ausente: diga o que falta e faça o melhor possível sem ela.

## 3. Sempre

- Como perguntar, dividir em agentes (modelo por papel) e provar que terminou: `<skills>/estudio/references/metodo.md`.
- Ao entregar, aprender pela skill `estudio` (o que o usuário disse, escolheu ou corrigiu).
- "O que você faz?": responda com a tabela acima em linguagem simples, com 1 exemplo de pedido por linha.
