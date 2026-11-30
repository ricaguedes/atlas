# OTA com EAS Update

Leia ao configurar o OTA (antes do 1º build de loja), ao publicar um update e quando um update "não chegou" ou quebrou. Conferido em 2026-11-30 (eas-cli 27, expo-updates do SDK 58).

## Como funciona

- O build de loja leva um bundle JS **embutido** e escuta um **channel** (`eas.json`). `eas update --channel X` publica JS + imagens; o app baixa ao abrir e aplica **na próxima abertura** (`fallbackToCacheTimeout: 0`).
- Só chega em build com o mesmo **runtimeVersion**. Runtime diferente = o update é ignorado (o app segue no que tinha).
- Build feito antes de existir `expo-updates` nunca recebe OTA: só sai com app novo da loja. Por isso OTA vem antes do 1º build de loja.
- Expo Go e `npx expo start` não usam OTA (`Updates.isEnabled === false`): teste em build `preview` ou de loja.

## runtimeVersion: escolha uma

| política | quando muda | risco |
|---|---|---|
| `fingerprint` (padrão do modelo) | sozinha, quando algo nativo muda | publicar de máquina diferente do build gera outro fingerprint e o update não chega; publique do CI ou de clone limpo com `npm ci` |
| `appVersion` | quando você sobe `version` | mudou nativo e esqueceu de subir: o OTA cai num binário velho e o app quebra |
| texto fixo (`"1.0.0"`) | só à mão | o mesmo do `appVersion`, sem nem a `version` para lembrar. Evite |

Conferir antes de publicar: `eas fingerprint:compare` (build × agora) ou `npx @expo/fingerprint --help`.

## OTA × build novo

| mudança | caminho |
|---|---|
| tela, texto, regra, estilo, imagem, correção de JS/TS | OTA |
| `npx expo install` de pacote com código nativo, permissão, plugin, `scheme`, ícone, splash, nome, id, versão do SDK, entitlement, notificação nova | **build novo + loja** |
| JS que chama algo nativo que o build da loja ainda não tem | **build primeiro**; o OTA só depois de todos estarem no build novo (senão o app fecha ao abrir a tela) |

Na dúvida: `eas fingerprint:compare`. Fingerprint mudou = build novo.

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

- Publicar em `production` é efeito fora da máquina: só com OK do usuário (`metodo.md` §Decidir).
- Publicação automática por CI (push na branch principal): guarde o token Expo em secret do CI, use o mesmo Node do build e passe mensagem por variável de ambiente (nunca interpolada no comando). Quebrou o CI? Publique à mão de um clone limpo até consertar, não da pasta de trabalho.
- Mais de uma pessoa ou agente no repositório: antes de publicar, veja qual commit o último update levou (`eas update:list --branch production`, depois `eas update:view <grupo> --json`, campo `gitCommitHash`) para não levar junto o trabalho de outro.

## Deu errado

- **Voltar:** `eas update:rollback` (guia interativo): para um update anterior ou para o bundle embutido do build. Rollout em andamento: `eas update:revert-update-rollout`.
- **"Publicou com sucesso e o app voltou para a versão da loja":** o bundle novo falhou ao carregar e o expo-updates caiu no embutido. Rode o `expo export` e procure o erro; confira se as rotas estão no bundle.
- **Update não chega:** runtime diferente (compare fingerprint), canal errado no build, app não foi fechado e aberto 2 vezes, ou build antigo sem `expo-updates`.

## Armadilhas reais

- **Publicar de um git worktree com `node_modules` em link simbólico:** o expo-router calcula a pasta de rotas pelo caminho real do `node_modules` (o repositório original), o bundle sai **sem rotas** e todos os aparelhos voltam ao embutido. Pista no log: assets com caminho `../../../<home>/.../node_modules/...`. Use cópia de verdade (`cp -cR` no mac clona sem gastar disco) ou `npm ci`, e confira a contagem de pastas em `node_modules` antes.
- **`node_modules` que é link para fora (fuga do iCloud):** copiar o link copia nada e o `tsc` dá "0 erros" falso. Copie a pasta real.
- **CI parado em silêncio:** o eas-cli novo passou a exigir Node ≥ 22 e o CI com Node 20 falhou por semanas sem ninguém ver. Fixe o Node do CI igual ao do `eas.json` e ative aviso de falha.
- **Documentação e config discordando** (doc dizia `appVersion`, config tinha texto fixo): a fonte é `npx expo config --type public`; corrija a doc.
- **Experiência no app:** mostre a versão e o id do update numa tela de "Sobre" e ofereça "Atualizar" quando houver update baixado (`expo-updates`: `useUpdates`, `fetchUpdateAsync`, `reloadAsync`). Sem isso ninguém sabe dizer qual versão está rodando.

## Política das lojas

- **Apple 2.5.2/3.3.1(b):** pode baixar JS que roda no próprio motor JS do app, desde que não mude o propósito do app nem crie loja/recurso que contorne a revisão. Correção e ajuste: ok. Funcionalidade nova grande ou mudar o que o app é: mande pela loja.
- **Google Play (Device and Network Abuse):** proíbe baixar código executável nativo fora da Play; JS rodando em interpretador é exceção. Mesmo espírito: nada de enganar a revisão.
