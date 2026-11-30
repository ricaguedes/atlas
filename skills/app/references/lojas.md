# Google Play e App Store

Conferido em 2026-11-30; regras mudam: confira a página oficial antes de prometer prazo.

## Contas (só o usuário cria)

| | Google Play Console | Apple Developer Program |
|---|---|---|
| custo | US$ 25, uma vez | US$ 99 por ano |
| pessoa física | documento + verificação (pode levar dias) | Apple ID com 2FA |
| empresa | D-U-N-S + verificação da organização | D-U-N-S, nome jurídico igual, site da empresa |
| para vender | perfil de pagamentos | contrato de apps pagos, banco e impostos |

- D-U-N-S é grátis (desconfie de quem cobra), leva até ~2 semanas e serve para as duas.
- Conta **pessoal** da Play criada depois de 13/11/2023: **≥ 12 testadores inscritos por 14 dias seguidos** em teste fechado antes de produção (quem sai e volta zera). Empresa não tem essa regra.
- **Verificação de desenvolvedor Android:** desde 30/09/2026, no Brasil (e Indonésia, Singapura, Tailândia), APK instalado fora da Play também exige desenvolvedor verificado em aparelho certificado. APK `preview` da equipe: registre o app no console ou use a faixa interna.

## Exigências técnicas

- **Android:** AAB (o perfil `production` já gera). **Play App Signing** obrigatório: a Google guarda a chave de assinatura, o EAS a de upload (perdeu: peça redefinição no console).
- **API alvo:** desde 31/08/2026, API 36 (Android 16); app parado em SDK velho para de aceitar update.
- **iOS:** desde 28/04/2026, só Xcode 26 / SDK iOS 26 (a imagem do EAS já usa). `version` sempre maior que a última aprovada.
- **1º envio na Play:** a API recusa app sem versão: o 1º AAB sobe à mão (faixa interna); depois `eas submit`.

## Teste antes da loja

| | Android | iOS |
|---|---|---|
| equipe, sem revisão | faixa **interna** (até 100, minutos) | **TestFlight interno** (até 100) |
| de fora | teste **fechado** (e-mails ou grupo) | **TestFlight externo** (até 10.000; 1º build com revisão rápida) |

## Material da loja (agente prepara, usuário aprova)

- **Textos:** nome 30; descrição curta 80 (Play) ou subtítulo 30 (Apple); descrição 4000; palavras-chave 100 (Apple). Sem preço, superlativo nem concorrente.
- **Ícone:** 1024×1024 sem transparência (Apple); 512×512 (Play).
- **Screenshots** do development build, sem dado real de cliente. Play: 2 a 8 por tipo, lado entre 320 e 3840 px, **gráfico de destaque 1024×500** obrigatório. Apple: até 10 por tamanho, sem transparência, no tamanho de iPhone que o App Store Connect marcar como obrigatório (em 2026-11: 1179×2556); iPad 13" (2064×2752) só com `supportsTablet: true`.
- **URLs públicas:** política de privacidade (fase "Legal" da `planejamento-projeto-web`), suporte (Apple) e, na Play, página para **pedir exclusão de conta e dados**.
- **Questionários:** classificação etária, público-alvo e anúncios (Play), exportação (Apple; só HTTPS = `usesNonExemptEncryption: false`).
- **Data safety / App Privacy:** declare TUDO que app e bibliotecas coletam (analytics, crash, notificação, login), a partir do `docs/APP.md` e das SDKs instaladas; declaração diferente do real gera remoção.
- **Notas para a revisão:** conta demo que não expira, com dados, e o caminho até as telas; algo físico (QR, cartão): vídeo.

## Recusas comuns (Apple)

| diretriz | derruba | como passar |
|---|---|---|
| 2.1 | crash, tela vazia, login quebrado, conta demo inválida | testar o build exato no TestFlight; demo com dados |
| 2.3 | screenshot ou descrição que não batem com o app | capturar do build atual |
| 4.2 | app que só abre o site | utilidade além do site (nativo, offline, notificação, câmera) |
| 5.1.1(v) | cria conta mas não exclui **no app** | "Excluir conta" no perfil que apaga de verdade, sem ligar nem mandar e-mail |
| 5.1.1 | permissão vaga ou sem uso | o porquê concreto, pedida na hora do uso |
| 3.1.1 | vender **digital** (assinatura, crédito, curso) por pagamento próprio | IAP. Bem físico e serviço fora do app usam pagamento próprio; link externo varia por país |
| 4.8 | só login social de terceiros | "Entrar com Apple" ou login próprio por e-mail |
| 2.5.2 | OTA mudando o propósito | OTA só para ajuste |

Recusa: corrija na fonte e responda no Resolution Center com print ou vídeo do que mudou.

## Depois de publicado

Play: staged rollout e Android vitals. Apple: liberação em fases (7 dias), pausável. Build novo passa por revisão (horas a ~2 dias); OTA não.
