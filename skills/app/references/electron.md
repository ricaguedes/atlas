# Desktop com Electron

Conferido em 2026-11-30: Electron 45, electron-builder 26, electron-updater 6.8 (padrão aqui: electron-builder + electron-updater, que fazem build, assinatura, notarização e update; Forge 8 é a alternativa oficial). Sem impressora/periférico, arquivos locais, offline ou várias abas: PWA instalável resolve.

## Desenho

- **Casca fina:** a janela carrega o sistema web publicado e o Electron só acrescenta imprimir direto, abas, download. Build novo só quando muda `main`, `preload` ou a casca (cada versão é download para todos).
- `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`; o site fala com a máquina só por funções do `preload` (`contextBridge`), uma por ação, validadas. Link externo no navegador do sistema.
- Versão do Electron fixa (sem `^`) e conferida (`npx electron --version`): o `^` instalou uma maior que a testada.

## electron-builder (`package.json` → `build`)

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

`publish` também aceita `s3`, `spaces` e `github` (privado exige token no app: evite).

## Assinatura

| | mac | Windows |
|---|---|---|
| sem assinar | Gatekeeper bloqueia ("app danificado"), sem auto-update | SmartScreen alerta "editor desconhecido" |
| precisa | Apple Developer (US$ 99/ano), **Developer ID Application** | Azure Artifact Signing (o mais barato) ou OV/EV em token |
| credenciais | `APPLE_API_KEY` + `APPLE_API_KEY_ID` + `APPLE_API_ISSUER_ID` (recomendado), ou `APPLE_ID` + `APPLE_APP_SPECIFIC_PASSWORD` + `APPLE_TEAM_ID`, ou `APPLE_KEYCHAIN_PROFILE` | `win.sign.type`: `signtool`, `hsm`, `azure` (`publisherName`, `endpoint`, `certificateProfileName`, `codeSigningAccountName` + `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`) |

- Credenciais só em variável de ambiente ou secret do CI; `.p12`, `.p8` e senhas nunca no repositório.
- Certificado EV **não** pula mais o SmartScreen: a reputação vem com downloads; avise que as primeiras instalações podem alertar. Antivírus corporativo pode bloquear instalador sem assinatura.
- Build do mac só num Mac; o do Windows sai do mac também (Azure assina de qualquer sistema) ou de runner Windows.

## Auto-update (electron-updater)

- `autoUpdater.checkForUpdatesAndNotify()` ao abrir e a cada ~30 min, só com `app.isPackaged`; botão "Reiniciar para atualizar" → `quitAndInstall()`.
- Publicar: suba a `version` e envie **todos** os arquivos: `latest-mac.yml` + `.zip` + `.dmg` + `.blockmap` (mac); `latest.yml` + `.exe` + `.blockmap` (Windows). Sem o `.yml` ou o zip, ninguém atualiza.
- Teste: instale a N, publique a N+1, veja baixar e reiniciar. Chave de escrita no storage só com quem publica; o app só lê.

## Armadilhas reais

- **Pasta do iCloud** (Desktop/Documentos): atributos estendidos quebram o `codesign`. `directories.output` fora da nuvem + `afterPack` que limpa os atributos do `.app`. Nunca limpe `node_modules` inteiro: corrompe o binário do Electron.
- **macOS recente recusa Electron sem assinatura válida** (`electron .` pode fechar): teste com `electron-builder --mac --dir` e abra o `.app` gerado.
