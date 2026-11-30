# OTA com EAS Update

Conferido em 2026-11-30 (eas-cli 27, SDK 58).

## Como funciona

O build leva um bundle **embutido** e escuta um **channel**; o update baixa ao abrir e aplica **na próxima abertura** (`fallbackToCacheTimeout: 0`), só em build com o mesmo **runtimeVersion**. Expo Go e `expo start` não usam OTA: teste em build `preview` ou de loja.

## runtimeVersion

| política | muda | risco |
|---|---|---|
| `fingerprint` (padrão do modelo) | sozinha, quando algo nativo muda | publicar de máquina diferente do build gera outro fingerprint e o update não chega: publique do CI ou de clone limpo com `npm ci` |
| `appVersion` | ao subir `version` | mudou nativo e esqueceu de subir: OTA num binário velho, app quebra |
| texto fixo (`"1.0.0"`) | só à mão | igual ao `appVersion` sem nem a `version` para lembrar. Evite |

**OTA × build:** JS/TS, texto, estilo, imagem = OTA. Pacote nativo, permissão, plugin, `scheme`, ícone, splash, nome, id, SDK, entitlement, notificação nova = **build + loja**. JS que chama nativo que a loja ainda não tem: **build primeiro**, OTA só depois que todos estiverem nele (senão o app fecha na tela). Na dúvida: `eas fingerprint:compare` (mudou = build).

## Rotina de publicar

```bash
git status                                     # limpo; publique só o que foi commitado
npm ci && npx tsc --noEmit
npx expo export -p android --output-dir /tmp/ota-teste   # o bundle monta?
strings /tmp/ota-teste/_expo/static/js/android/*.hbc | grep -c "app/index"   # rotas no bundle (> 0)
eas update --channel preview --environment preview --message "o que mudou"
# conferir no aparelho com build preview (id do update na tela de versão do app)
eas update:republish --destination-channel production   # promove o MESMO update testado
# ou, com OK do usuário, rollout gradual:
eas update --channel production --environment production --rollout-percentage 10 --message "..."
eas update:edit                                # sobe o percentual ou termina
```

- CI publicando no push: token Expo em secret, mesmo Node do build, mensagem por variável de ambiente (nunca interpolada). CI quebrado: publique de um clone limpo, não da pasta de trabalho.
- Várias pessoas ou agentes: veja o commit do último update (`eas update:list --branch production`, `eas update:view <grupo> --json`, campo `gitCommitHash`) para não levar trabalho alheio.

## Deu errado

- **Voltar:** `eas update:rollback` (update anterior ou bundle embutido); rollout em andamento: `eas update:revert-update-rollout`.
- **App voltou para a versão da loja:** o bundle novo falhou ao carregar; rode o `expo export` e confira as rotas.
- **Não chega:** runtime diferente, canal errado, app não fechado e aberto 2 vezes, build sem `expo-updates`.

## Armadilhas reais

- **Git worktree com `node_modules` em link simbólico:** o expo-router acha as rotas pelo caminho real do `node_modules`, o bundle sai **sem rotas** e todos voltam ao embutido. Pista: assets com `../../../<home>/.../node_modules/...` no log. Use cópia real (`cp -cR` no mac) ou `npm ci` e confira a contagem de pastas.
- **`node_modules` que é link para fora (fuga do iCloud):** copiar o link copia nada e o `tsc` dá "0 erros" falso.
- **Doc e config discordando** sobre o runtime: a fonte é `npx expo config --type public`; corrija a doc.
- **CI parado em silêncio:** eas-cli passou a exigir Node ≥ 22 e o CI em Node 20 falhou por semanas. Node do CI igual ao do `eas.json` + aviso de falha.
- Tela "Sobre" com versão e id do update + "Atualizar" quando houver update baixado (`useUpdates`, `fetchUpdateAsync`, `reloadAsync`); sem isso ninguém sabe qual versão roda.

## Política das lojas

Apple 2.5.2/3.3.1(b) e Google Play (Device and Network Abuse) aceitam JS rodando no motor do app, sem mudar o propósito nem contornar a revisão: correção e ajuste por OTA; funcionalidade grande pela loja.
