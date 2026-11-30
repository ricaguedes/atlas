# Desktop com Electron

Leia quando o plano pedir app de computador. Conferido em 2026-11-30: Electron 45, electron-builder 26, electron-updater 6.8 (Electron Forge 8 é a alternativa oficial; aqui o padrão é electron-builder + electron-updater, que fazem build, assinatura, notarização e update num lugar só).

## Quando vale

Impressora/etiqueta local, leitor ou balança, arquivos da máquina, offline, várias abas do sistema numa janela própria. Sem nada disso: PWA instalável resolve, sem assinatura nem instalador.

## Desenho recomendado

- **Casca fina:** a janela carrega o sistema web já publicado (URL de produção) e o Electron só acrescenta o que o navegador não faz (imprimir direto, abas, download). Mudança de tela chega sem build novo; build novo só quando muda `main`, `preload` ou o HTML da casca.
- Segurança da janela: `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`; o site fala com a máquina só por funções expostas no `preload` (`contextBridge`), uma por ação, com validação. Abra links externos no navegador do sistema, nunca numa janela com acesso ao preload.
- Fixe a versão do Electron no `package.json` (sem `^`) e confira a instalada (`npx electron --version`): o `^` instalou uma versão maior que a testada.

## Configuração do electron-builder (`package.json` → `build`)

```jsonc
{
  "appId": "com.empresa.sistema",          // fixo para sempre (troca = app novo)
  "productName": "Nome do App",
  "directories": { "output": "<pasta fora de nuvem>" },
  "mac": {
    "target": ["dmg", "zip"],              // o zip é o que o auto-update usa no mac
    "hardenedRuntime": true,
    "entitlements": "entitlements.mac.plist",
    "entitlementsInherit": "entitlements.mac.plist",
    "notarize": true
  },
  "win": { "target": ["nsis"], "sign": { "type": "azure" } },
  "publish": { "provider": "generic", "url": "https://<seu-storage>/updates" }
}
```

`publish` também aceita `github` (releases, repositório privado exige token no app: evite), `s3`, `spaces`.

## Assinatura

| | mac | Windows |
|---|---|---|
| sem assinar | Gatekeeper bloqueia ("app danificado"), auto-update não funciona | SmartScreen alerta "editor desconhecido"; funciona, mas assusta |
| o que precisa | Apple Developer (US$ 99/ano), certificado **Developer ID Application** | Azure Artifact Signing (ex-Trusted Signing; o mais barato) ou certificado OV/EV em token |
| notarização | automática no build quando há credenciais: `APPLE_API_KEY` + `APPLE_API_KEY_ID` + `APPLE_API_ISSUER_ID` (recomendado), ou `APPLE_ID` + `APPLE_APP_SPECIFIC_PASSWORD` + `APPLE_TEAM_ID`, ou `APPLE_KEYCHAIN_PROFILE` | `win.sign.type`: `signtool` (arquivo/loja de certificados), `hsm`, `azure` (`publisherName`, `endpoint`, `certificateProfileName`, `codeSigningAccountName` + `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`) |

- Desde 2024, certificado EV **não** pula mais o SmartScreen: a reputação vem com downloads. Avise o usuário que as primeiras instalações podem alertar.
- Credenciais só em variável de ambiente ou secret do CI. Certificado `.p12`, `.p8` e senhas nunca no repositório.
- Build do mac só num Mac; o do Windows sai do mac também (assinatura Azure funciona de qualquer sistema) ou num runner Windows do CI.

## Auto-update (electron-updater)

- No `main`: `autoUpdater.checkForUpdatesAndNotify()` ao abrir e a cada intervalo (ex.: 30 min), só no app empacotado (`app.isPackaged`). Baixa em segundo plano; mostre um botão "Reiniciar para atualizar" e chame `quitAndInstall()` quando o usuário tocar.
- Publicar: suba a `version` do `package.json`, rode o build e envie para a URL do `publish` **todos** os arquivos gerados: `latest-mac.yml` + `.zip` + `.dmg` + `.blockmap` (mac) e `latest.yml` + `.exe` + `.blockmap` (Windows). Faltou o `.yml` ou o zip: ninguém atualiza.
- Teste de verdade: instale a versão N, publique a N+1, veja baixar e reiniciar.
- Envio para o storage: com chave de serviço só no computador de quem publica ou no CI; o app só lê (URL pública, sem chave).

## Armadilhas reais

- **Pasta sincronizada com iCloud** (Desktop/Documentos): o macOS põe atributos estendidos que quebram o `codesign`. Saída do build (`directories.output`) fora da nuvem e um `afterPack` que limpa os atributos do `.app` gerado. Nunca limpe atributos de `node_modules` inteiro: corrompe o binário do Electron.
- **macOS recente recusa rodar Electron sem assinatura válida** (`electron .` pode fechar ao abrir): teste com `electron-builder --mac --dir` (empacota sem instalador, assinado) e abra o `.app` gerado.
- Mudança só no site não precisa de build: não gere versão do desktop à toa (cada versão é download para todos).
- Windows sem assinatura em empresa com antivírus corporativo: o instalador pode ser bloqueado. Assine antes de distribuir para a equipe.
