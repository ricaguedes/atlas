// app.config.ts — modelo do pacote Atlas (Expo SDK 58, conferido em 2026-11-30).
// Copie para a raiz do projeto como app.config.ts e troque todo TROCAR_*.
// Fonte única da configuração nativa: NÃO mantenha android/ e ios/ no repositório
// (o EAS gera no build). Mudou algo daqui que é nativo? Build novo, nunca OTA.
import type { ConfigContext, ExpoConfig } from "expo/config";
// Cores nativas (splash, ícone Android) vêm dos tokens da skill `design`: nada de hex aqui.
import tokens from "./design/tokens.json";

const COR_MARCA = tokens.marca.primaria.$value;
const COR_FUNDO = tokens.cor.claro.background.$value;

// Perfil do eas.json que está buildando (development | preview | production).
const PERFIL = process.env.EAS_BUILD_PROFILE ?? "development";
const DEV = PERFIL === "development";

// Id da loja: definitivo depois do 1º envio (trocar = app novo na loja).
// Em dev usa sufixo para instalar lado a lado com o da loja.
const ID_BASE = "TROCAR_com.empresa.app"; // ex.: com.suaempresa.nomeapp (minúsculas)
const ID = DEV ? `${ID_BASE}.dev` : ID_BASE;

export default ({ config }: ConfigContext): ExpoConfig => ({
  ...config,
  name: DEV ? "TROCAR_Nome (dev)" : "TROCAR_Nome", // nome embaixo do ícone (≤ 12 letras aparece inteiro)
  slug: "TROCAR_slug", // nome do projeto no EAS; não mude depois do eas init
  owner: "TROCAR_conta-expo", // conta ou organização do EAS
  version: "1.0.0", // versão que o usuário vê; suba a cada envio à loja (iOS recusa repetida)
  scheme: "TROCAR_esquema", // links app://… (reserva quando o link universal não abre)
  orientation: "portrait",
  userInterfaceStyle: "automatic", // claro e escuro pelo sistema (tema sai dos tokens)
  icon: "./assets/images/icon.png", // 1024×1024, sem transparência

  // ── OTA (EAS Update) ─ configure ANTES do 1º build de loja ───────────────
  // fingerprint: o runtime muda sozinho quando algo nativo muda; OTA nunca cai
  // num binário incompatível (só deixa de chegar). Publique do mesmo ambiente
  // do build (CI ou clone limpo) para o fingerprint bater.
  // Alternativa: { policy: "appVersion" } = você sobe `version` a cada mudança
  // nativa; esquecer = OTA quebrando app instalado. String fixa ("1.0.0"): evite.
  runtimeVersion: { policy: "fingerprint" },
  updates: {
    url: "https://u.expo.dev/TROCAR_project-id", // eas update:configure preenche
    checkAutomatically: "ON_LOAD", // checa ao abrir; aplica na próxima abertura
    fallbackToCacheTimeout: 0, // não segura a abertura esperando download
  },

  ios: {
    bundleIdentifier: ID,
    supportsTablet: false, // true exige screenshots de iPad e layout de iPad
    config: { usesNonExemptEncryption: false }, // só HTTPS: pula a pergunta de exportação
    infoPlist: {
      // Texto de cada permissão: diga o PORQUÊ concreto (texto vago = recusa 5.1.1).
      // NSCameraUsageDescription: "Para fotografar o produto e enviar no pedido.",
    },
  },
  android: {
    package: ID,
    adaptiveIcon: {
      foregroundImage: "./assets/images/android-icon-foreground.png",
      backgroundColor: COR_MARCA,
    },
    // Peça só o que usa; o resto bloqueie (dependências trazem permissões junto).
    permissions: [],
    blockedPermissions: [
      "android.permission.ACCESS_FINE_LOCATION",
      "android.permission.READ_CONTACTS",
    ],
  },
  plugins: [
    "expo-router",
    "expo-updates",
    ["expo-splash-screen", { image: "./assets/images/splash-icon.png", imageWidth: 120, backgroundColor: COR_FUNDO }],
    // Plugin com permissão: o texto vai aqui, não no código. Ex.:
    // ["expo-image-picker", { photosPermission: "Para escolher a foto do perfil." }],
  ],
  experiments: { typedRoutes: true },
  extra: {
    eas: { projectId: "TROCAR_project-id" }, // eas init preenche
    // Só valores PÚBLICOS. Segredo aqui vai para dentro do app.
  },
});
