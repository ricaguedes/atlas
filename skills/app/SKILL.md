---
name: app
description: 'Cria e publica apps: celular (Android e iOS) com Expo + TypeScript, atualização OTA (EAS Update), Google Play e App Store; desktop com Electron e atualização automática. Use em "app de celular", "publicar na Play Store/App Store", "TestFlight", "atualização OTA", "EAS", "app desktop", "mobile app", "publish to App Store", "OTA update", "Electron app". Não use para site ou PWA sem loja (use planejamento-projeto-web).'
---

# App — celular (Expo) e desktop (Electron)

Pacote Atlas.

`<skills>` = pasta-mãe da pasta desta skill. `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`; contexto: `estudio.py mostrar`, se ainda não rodou nesta conversa. Perguntar, decidir, frentes e provar: `<skills>/estudio/references/metodo.md` (assinatura, credenciais de loja e pagamentos = trabalho crítico). Versões conferidas em 2026-11-30: Expo SDK 58 (React Native 0.88, Node ≥ 22.13), eas-cli 27, Electron 45, electron-builder 26, electron-updater 6.8.

## Regras de ouro (nenhuma preferência desliga)

1. **Celular = Expo + TypeScript + expo-router**, sem pastas `android/` e `ios/` no repositório (geradas no build a partir do `app.config.ts`). Outra stack só com motivo claro e aviso.
2. **OTA configurado antes do 1º build de loja:** `expo-updates`, `runtimeVersion` com política, `channel` em cada perfil do `eas.json`. Build sem isso nunca recebe OTA: só sai trocando o app na loja.
3. **Nunca mude nativo por OTA.** Dependência com código nativo, permissão, plugin, ícone, splash, `scheme`, versão do SDK = build novo + loja. OTA só leva JS, TS e imagens.
4. **Segredo nunca entra no app.** Tudo no bundle é público (`EXPO_PUBLIC_*` inclusive). Chave de servidor, conta de serviço e `.p8`/`.jks` ficam fora do repositório e fora do upload (`.easignore`), guardadas no EAS ou no cofre.
5. **Publicar na loja, enviar para revisão e publicar OTA em produção só com OK do usuário.** Teste interno e `preview` podem seguir sem pedir.
6. **Design system antes de tela** (skill `design`): tema do app sai dos tokens, nunca cor solta no componente; claro e escuro.
7. Não diga "pronto" sem a prova da etapa (tabela §Provas). Sem aparelho ou sem login, diga o que não foi provado.

## 1. Decidir a plataforma

| precisa de | caminho |
|---|---|
| estar na Play/App Store, notificação confiável no iPhone, câmera/galeria/arquivos fortes, biometria, uso diário por clientes | **app Expo** (este fluxo) |
| só ser achado no Google, uso eventual, sem orçamento para lojas (US$ 25 + US$ 99/ano) | **PWA/site** → skill `planejamento-projeto-web` |
| computador da equipe: impressora/etiqueta local, periférico, offline, várias abas do sistema | **Electron** → `references/electron.md` |
| só "ícone na tela" de um site que já existe | PWA. App que só embrulha o site é recusado na Apple (4.2) |

Na dúvida entre app e PWA: pergunte com a recomendada marcada. Com site + app no mesmo projeto: monorepo e pacote comum de tipos e cliente de API (bloco "Plataformas e linguagens" da `planejamento-projeto-web`).

## 2. Fluxo com portões

`plano → design (portão) → projeto → development build → teste interno (portão) → material da loja → envio e revisão (portão) → OTA no dia a dia → build novo quando precisar`. Estado de cada etapa em `docs/APP.md` do projeto (`Decisão: o quê — por quê — custo se errado`).

1. **Plano.** Entrevista curta (`metodo.md` §Perguntar): quem usa, login (como?), pagamento (digital ou físico?), notificação, câmera/arquivos, offline, lojas (Android, iOS ou as duas), conta pessoal ou empresa. Grave em `docs/APP.md`: telas, permissões e o texto de cada uma, dados coletados (alimenta Data safety e App Privacy), riscos de recusa (`references/lojas.md` §Recusas comuns). Peça OK.
2. **Design (portão).** Skill `design`: `tokens.json` aprovado. No app, `src/theme.ts` importa `design/tokens.json` (claro e escuro) e as telas usam só ele. Ícone 1024×1024 sem transparência e splash saem do design.
3. **Projeto.**
   ```bash
   npx create-expo-app@latest <nome> --template default    # TS + expo-router
   npx skills@latest add expo/skills --skill '*'           # skills oficiais da Expo (API e sintaxe: a oficial vence)
   ```
   `npm run reset-project` tira o exemplo (rotas em `src/app/`). Copie `assets/app.config.modelo.ts` → `app.config.ts` (lê as cores de `design/tokens.json`) e `assets/eas.modelo.json` → `eas.json`, troque os `TROCAR_*` e apague o `app.json`. `npx expo install expo-updates expo-dev-client`; o usuário faz `eas login`; você roda `eas init` (com `app.config.ts` ele só mostra o `projectId`: ponha nos dois `TROCAR_project-id`). Confira: `npx expo config --type public`, `npx tsc --noEmit` (o `expo-env.d.ts` nasce no 1º `npx expo start`), `npx expo-doctor`. Dependência sempre com `npx expo install` (versão casada com o SDK). OTA, runtime e canais: `references/ota.md`.
4. **Development build.** Expo Go só serve para o primeiro dia (roda só o SDK mais novo e nenhum nativo próprio). Daí em diante: `eas build --profile development` (nuvem) ou `npx expo run:android|ios` (local, sem conta) e `npx expo start`.
5. **Teste interno (portão).** `eas build --profile preview` (APK interno no Android) e `eas build --profile production` + `eas submit` para a faixa interna da Play (o 1º AAB sobe à mão no console) e o TestFlight. Mande um OTA de teste no canal `preview` e veja chegar no aparelho. Conta pessoal nova da Play: teste fechado com 12 testadores por 14 dias seguidos antes de pedir produção: comece cedo. Portão: usuário usou nos dois sistemas e aprovou.
6. **Material da loja.** `references/lojas.md`: textos, screenshots, política de privacidade em URL pública, Data safety, App Privacy, classificação, conta demo, exclusão de conta.
7. **Envio e revisão (portão).** Só com OK: promova no console a versão já testada (faixa interna → produção na Play; build do TestFlight → envio para revisão na Apple). Recusa: leia o motivo, corrija na fonte, responda no próprio painel.
8. **OTA no dia a dia.** `references/ota.md`: `preview` antes, produção com rollout, rollback pronto.
9. **Build novo** quando a mudança é nativa (regra 3) ou o SDK sobe (1 por ano, no mínimo: as lojas exigem SDK/API recentes). Suba `version`, build, teste interno, loja.

## 3. Quem faz o quê

| só o usuário (avise cedo, alguns levam dias) | o agente |
|---|---|
| conta Expo e `eas login` (no Claude Code, `!` na frente) | projeto, telas, `app.config.ts`, `eas.json`, OTA |
| Google Play Console: US$ 25 uma vez, documento e verificação de identidade | builds, `eas submit`, faixas de teste |
| Apple Developer: US$ 99/ano; empresa precisa de D-U-N-S (grátis, até ~2 semanas) | screenshots, textos da loja, rascunho de Data safety e App Privacy |
| aceitar acordos e contratos (Apple: contrato de apps pagos/banco/impostos se vender) | conta demo para a revisão (dados fictícios) |
| 2FA da Apple, chave da API do App Store Connect, conta de serviço da Play | rascunho da política de privacidade (o usuário revisa) |
| convidar testadores, responder a revisão quando pedirem ligação ou documento | checar recusas e corrigir |
| certificado de assinatura Windows/mac (Electron) | build, assinatura e publicação do desktop com as credenciais dele |

Credencial que o usuário criar: ele mesmo sobe no EAS (`eas credentials`) ou em secret do CI. Nunca peça para colar no chat.

## Provas

| afirmação | prova exigida |
|---|---|
| projeto ok | `npx expo config --type public` mostra `runtimeVersion` e `updates.url`; cada perfil do `eas.json` tem `channel`; `tsc --noEmit` e `expo-doctor` limpos |
| tela pronta | aberta no development build, claro e escuro, Android e iOS (ou o que houver, e dizer o que faltou) |
| OTA ok | `npx expo export` com rotas no bundle antes; depois, o aparelho com build de loja mostra o id do update novo (tela "Sobre") |
| enviado à loja | build aparece na faixa interna / TestFlight e instala num aparelho |
| desktop ok | instalador assinado abre sem alerta e o auto-update baixa a versão seguinte |

## Aprender e entregar

Regra e comandos na seção "Aprender" da `estudio` (chaves `app.*`, ex.: `app.lojas`, `app.conta`, `app.ota_canal`). Registre a entrega: `estudio.py entregue "app <nome> <loja ou caminho>"`. Resumo final pelo `metodo.md` §Resumo final, com o pendente de conta, pagamento e revisão do usuário.

## Armadilhas

- Pastas `android/`/`ios/` no repositório: o EAS pula a geração e ignora mudanças nativas do `app.config.ts` (permissão nova "some"). Apague-as e regere, ou mantenha à mão de propósito.
- iOS recusa build com a mesma `version` de uma já aprovada (erro 90062). Suba a `version`; build number e versionCode o EAS incrementa (`autoIncrement`).
- Conta demo vencida ou sem dados: recusa 2.1 na hora. Crie uma que não expira e com conteúdo.
- Link universal não abre de dentro de alguns apps de mensagem (navegador embutido): tenha `scheme` próprio como reserva.
- `submit` direto na faixa de produção da Play sem passar pela interna: erro de assinatura ou de crash vai para todo mundo.
- Projeto em pasta sincronizada com iCloud/OneDrive: `node_modules` vira "só na nuvem" e o Metro trava. Trabalhe fora dela (ex.: `~/dev`).
