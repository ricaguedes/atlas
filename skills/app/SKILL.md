---
name: app
description: 'Cria e publica apps: celular (Android e iOS) com Expo + TypeScript, atualização OTA (EAS Update), Google Play e App Store; desktop com Electron e atualização automática. Use em "app de celular", "publicar na Play Store/App Store", "TestFlight", "atualização OTA", "EAS", "app desktop", "mobile app", "publish to App Store", "OTA update", "Electron app". Não use para site ou PWA sem loja (use planejamento-projeto-web).'
---

# App — celular (Expo) e desktop (Electron)

Pacote Atlas.

`<skills>` = pasta-mãe da pasta desta skill. `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`; contexto: `estudio.py mostrar`, se ainda não rodou nesta conversa. Método: `<skills>/estudio/references/metodo.md` (assinatura, credenciais e pagamentos = trabalho crítico). Versões em 2026-11-30: Expo SDK 58 (React Native 0.88, Node ≥ 22.13), eas-cli 27, Electron 45, electron-builder 26, electron-updater 6.8.

## Regras de ouro (nenhuma preferência desliga)

1. **Celular = Expo + TypeScript + expo-router**, sem `android/` e `ios/` no repositório (gerados do `app.config.ts`). Outra stack só com motivo e aviso.
2. **OTA configurado antes do 1º build de loja** (`expo-updates`, `runtimeVersion` com política, `channel` em cada perfil do `eas.json`): build sem isso só se atualiza pela loja.
3. **Nunca mude nativo por OTA:** OTA leva só JS, TS e imagens; o resto é build novo + loja (`references/ota.md`).
4. **Segredo nunca entra no app** (o bundle é público, `EXPO_PUBLIC_*` inclusive). `.p8`/`.jks` e contas de serviço fora do repositório e do upload (`.easignore`).
5. **Publicar na loja, enviar para revisão e OTA em produção só com OK do usuário.** Teste interno e `preview` seguem sem pedir.
6. **Design system antes de tela** (skill `design`): tema dos tokens, claro e escuro.
7. Não diga "pronto" sem a prova da etapa (§Provas); sem aparelho ou login, diga o que não foi provado.

## 1. Decidir a plataforma

| precisa de | caminho |
|---|---|
| loja, notificação no iPhone, câmera/arquivos, biometria, uso diário | **app Expo** |
| ser achado no Google, uso eventual, sem orçamento de loja, ou só "ícone na tela" (app que embrulha o site é recusado, 4.2) | **PWA/site** → `planejamento-projeto-web` |
| computador da equipe: impressora/etiqueta, periférico, offline, várias abas | **Electron** → `references/electron.md` |

Site + app: monorepo com pacote comum de tipos e cliente de API.

## 2. Fluxo com portões

Cada tarefa de código segue a skill `programar`.

`plano → design (portão) → projeto → development build → teste interno (portão) → material da loja → envio (portão) → OTA → build novo quando precisar`. Estado em `docs/APP.md` (`Decisão: o quê — por quê — custo se errado`).

1. **Plano** (`metodo.md` §Perguntar): login, pagamento (digital ou físico?), notificação, câmera/arquivos, offline, lojas, conta pessoal ou empresa. Em `docs/APP.md`: telas, permissões com o texto de cada uma, dados coletados (Data safety, App Privacy), riscos de recusa (`references/lojas.md` §Recusas comuns). OK do usuário.
2. **Design (portão):** `tokens.json` aprovado; `src/theme.ts` importa `design/tokens.json`; ícone e splash saem do design.
3. **Projeto:**
   ```bash
   npx create-expo-app@latest <nome> --template default    # TS + expo-router
   npx skills@latest add expo/skills --skill '*'           # skills oficiais da Expo (API e sintaxe: a oficial vence)
   ```
   `npm run reset-project` (rotas em `src/app/`). Copie `assets/app.config.modelo.ts` → `app.config.ts` e `assets/eas.modelo.json` → `eas.json`, troque os `TROCAR_*`, apague o `app.json`. `npx expo install expo-updates expo-dev-client`; o usuário faz `eas login`; você roda `eas init` (com `app.config.ts` ele só mostra o `projectId`: ponha nos dois `TROCAR_project-id`). Confira `npx expo config --type public`, `npx tsc --noEmit` (o `expo-env.d.ts` nasce no 1º `npx expo start`), `npx expo-doctor`. Dependência sempre com `npx expo install`. OTA: `references/ota.md`.
4. **Development build** (Expo Go só no 1º dia): `eas build --profile development` ou `npx expo run:android|ios` (local) + `npx expo start`.
5. **Teste interno (portão):** `eas build --profile preview` (APK interno) e `--profile production` + `eas submit` para a faixa interna (o 1º AAB sobe à mão) e o TestFlight; OTA de teste no canal `preview` chegando no aparelho. Conta pessoal nova da Play exige 14 dias de teste fechado: comece cedo. Portão: o usuário usou e aprovou.
6. **Material da loja:** `references/lojas.md`.
7. **Envio (portão):** só com OK, promova a versão já testada (interna → produção; TestFlight → revisão).
8. **OTA no dia a dia:** `references/ota.md`.
9. **Build novo** quando a mudança é nativa ou o SDK sobe (≥1 por ano: as lojas exigem SDK/API recentes): suba `version` e repita 5–7.

## 3. Só o usuário faz (avise cedo, alguns levam dias)

Conta Expo e `eas login` (no Claude Code, `!` na frente); contas de loja (`references/lojas.md` §Contas); acordos e contratos; 2FA da Apple, chave da API do App Store Connect, conta de serviço da Play; convidar testadores e atender a revisão; certificado de assinatura do desktop. O resto é do agente. Credencial: o usuário sobe no EAS (`eas credentials`) ou em secret do CI, nunca no chat.

## Provas

| afirmação | prova exigida |
|---|---|
| projeto ok | `expo config --type public` com `runtimeVersion` e `updates.url`; `channel` em todo perfil; `tsc --noEmit` e `expo-doctor` limpos |
| tela pronta | development build, claro e escuro, Android e iOS |
| OTA ok | `npx expo export` com rotas no bundle; o aparelho com build de loja mostra o id do update novo |
| enviado à loja | build da faixa interna / TestFlight instalado num aparelho |
| desktop ok | instalador assinado abre sem alerta; auto-update baixa a seguinte |

## Aprender e entregar

Seção "Aprender" da `estudio` (chaves `app.*`); `estudio.py entregue "app <nome> <loja ou caminho>"`. Resumo pelo `metodo.md` §Resumo final, com o pendente de conta, pagamento e revisão.

## Armadilhas

- `android/`/`ios/` no repositório: o EAS pula a geração e ignora mudanças nativas do `app.config.ts` (permissão nova "some").
- iOS recusa build com a `version` de uma já aprovada (erro 90062); build number e versionCode o EAS incrementa (`autoIncrement`).
- Link universal não abre em navegador embutido de apps de mensagem: tenha `scheme` próprio de reserva.
- `submit` direto na produção da Play sem passar pela interna: erro de assinatura ou crash vai para todos.
- Projeto em pasta do iCloud/OneDrive: `node_modules` vira "só na nuvem" e o Metro trava. Trabalhe fora (ex.: `~/dev`).
