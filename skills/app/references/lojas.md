# Google Play e App Store

Leia na etapa 1 (riscos de recusa), na 5 (teste interno) e na 6–7 (material e envio). Conferido em 2026-11-30; regras de loja mudam: na dúvida, confira a página oficial antes de prometer prazo.

## Contas (só o usuário cria; avise no plano)

| | Google Play Console | Apple Developer Program |
|---|---|---|
| custo | US$ 25, uma vez | US$ 99 por ano |
| pessoa física | documento + verificação de identidade (pode levar dias) | Apple ID com 2FA |
| empresa | D-U-N-S obrigatório + verificação da organização | D-U-N-S obrigatório, nome jurídico igual ao do D-U-N-S, site da empresa |
| D-U-N-S | grátis pela Dun & Bradstreet (desconfie de quem cobra); leva até ~2 semanas | o mesmo número serve |
| para vender | perfil de pagamentos | contrato de apps pagos, banco e impostos no App Store Connect |

- Conta **pessoal** da Play criada depois de 13/11/2023: antes de pedir produção, **teste fechado com ≥ 12 testadores inscritos por 14 dias seguidos** (quem sai e volta zera a contagem). Comece o teste fechado assim que o app abrir; conta de empresa não tem essa regra.
- **Verificação de desenvolvedor Android:** desde 30/09/2026, no Brasil (e Indonésia, Singapura, Tailândia), app instalado fora da Play (APK direto) também precisa ser de desenvolvedor verificado para instalar em aparelho certificado. APK interno do `preview` para a equipe: registre o app no console ou use a faixa interna da Play.

## Exigências técnicas

- **Android:** novo app e update na Play em **AAB** (o perfil `production` do EAS já gera). **Play App Signing** é obrigatório: a Google guarda a chave de assinatura; o EAS guarda a chave de upload (`eas credentials`). Perdeu a chave de upload: peça redefinição no console (não é o fim do app).
- **Android API alvo:** desde 31/08/2026, novo app e update precisam mirar a API 36 (Android 16). SDK Expo atual já mira; app parado em SDK velho para de aceitar update. Suba o SDK pelo menos 1 vez por ano.
- **iOS:** desde 28/04/2026, envio só com Xcode 26 / SDK iOS 26 (a imagem padrão do EAS já usa). `version` sempre maior que a última aprovada.
- **1º envio na Play:** a API recusa app que nunca teve versão: suba o 1º AAB à mão no console (faixa interna); depois o `eas submit` funciona.

## Teste antes da loja

| | Android | iOS |
|---|---|---|
| equipe, sem revisão | faixa **interna** (até 100 pessoas, chega em minutos) | **TestFlight interno** (até 100 da equipe do App Store Connect) |
| pessoas de fora | teste **fechado** (lista de e-mails ou grupo) | **TestFlight externo** (até 10.000; 1º build passa por revisão rápida) |
| aberto | teste aberto | link público do TestFlight |

## Material da loja (agente prepara, usuário aprova)

- **Textos:** nome (Play 30 caracteres; Apple 30), descrição curta (Play 80) ou subtítulo (Apple 30), descrição completa (Play 4000; Apple 4000), palavras-chave (Apple 100). Sem preço, sem "melhor do Brasil", sem nome de concorrente.
- **Ícone:** 1024×1024 sem transparência (Apple); 512×512 (Play). Do design system.
- **Screenshots** (capture no development build, conteúdo de exemplo, sem dado real de cliente):
  - Play: 2 a 8 por tipo, telefone com lado entre 320 e 3840 px; **gráfico de destaque 1024×500** obrigatório.
  - Apple: até 10 por tamanho, JPG/PNG sem transparência; o tamanho de iPhone que o App Store Connect marcar como obrigatório (em 2026-11: 1179×2556 retrato; o maior tamanho é reduzido para os menores). iPad 13" (2064×2752) só se `supportsTablet: true`.
- **URLs públicas:** política de privacidade (feita pela fase "Legal" da skill `planejamento-projeto-web`), suporte (Apple exige), e na Play uma página web para **pedir exclusão de conta e dados**.
- **Questionários:** classificação etária (as duas), público-alvo e anúncios (Play), conformidade de exportação (Apple; só HTTPS = `usesNonExemptEncryption: false`).
- **Data safety (Play) e App Privacy (Apple):** declarem TUDO que o app e as bibliotecas coletam (analytics, crash, notificação, login). Monte a partir do `docs/APP.md` e confira as SDKs instaladas; declaração diferente do comportamento real gera remoção, não só recusa.
- **Notas para a revisão:** conta demo que não expira, com dados de exemplo, passo a passo para chegar nas telas principais; se precisar de algo físico (QR, cartão), explique ou mande vídeo.

## Recusas comuns (Apple) e como evitar

| diretriz | o que derruba | como passar |
|---|---|---|
| 2.1 | crash, tela vazia, login que não funciona, conta demo inválida | testar o build exato no TestFlight; conta demo com dados |
| 4.2 | app que só abre o site (WebView do site) | telas nativas, uso offline, notificação, câmera: utilidade além do site |
| 5.1.1(v) | cria conta mas não exclui **dentro do app** | botão "Excluir conta" no perfil que apaga de verdade (ou inicia e conclui o processo), sem obrigar a ligar ou mandar e-mail |
| 5.1.1 | texto de permissão vago, pedir permissão sem uso | texto com o porquê concreto; pedir na hora do uso |
| 3.1.1 | vender conteúdo/recurso **digital** (assinatura, crédito, curso) por pagamento próprio | compra dentro do app (IAP). Bem físico e serviço fora do app (produto, entrega, consulta) usam pagamento próprio. Regras de link externo variam por país: confira antes |
| 4.8 | só login social de terceiros sem opção privada equivalente | oferecer "Entrar com Apple" ou login próprio por e-mail |
| 2.3 | screenshot ou descrição que não batem com o app | capturar do build atual |
| 2.5.2 | OTA mudando o propósito do app | OTA para correção e ajuste; mudança grande pela loja |

Recusa: leia o motivo inteiro, corrija na fonte, responda no Resolution Center com o que mudou (print ou vídeo). Discordância razoável: responda explicando antes de mudar o app.

## Depois de publicado

- Play: lançamento em produção com percentual (staged rollout) e acompanhe falhas no Android vitals.
- Apple: "liberação em fases" (7 dias) para updates; dá para pausar.
- Cada build novo passa por revisão (horas a ~2 dias). OTA não passa: mais um motivo para OTA só em ajuste.
