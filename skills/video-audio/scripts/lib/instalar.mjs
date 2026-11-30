// Instala o Kokoro (TTS local) em KOKORO_DIR (padrão ~/.cache/estudio/kokoro). O whisper.cpp é do whisper.mjs. Idempotente.
import { spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { acharEspeak } from "./kokoro.mjs";

export async function instalarKokoro(home) {
  mkdirSync(home, { recursive: true });
  if (!existsSync(join(home, "package.json"))) writeFileSync(join(home, "package.json"), '{"name":"estudio-kokoro","private":true,"type":"module"}\n');
  const r = spawnSync("npm", ["install", "--no-fund", "--no-audit", "--loglevel=error", "kokoro-js@1.2.1"], { cwd: home, stdio: "inherit", shell: process.platform === "win32" });
  if (r.status !== 0) throw new Error("npm install falhou");
  console.log(`kokoro-js ok em ${home} (o modelo, ~90 MB, baixa na 1ª síntese)`);
  if (!acharEspeak()) console.log("FALTA espeak-ng (fonemas do Kokoro): mac `brew install espeak-ng` | Windows `winget install eSpeak-NG.eSpeak-NG` | Linux `apt install espeak-ng`");
  else console.log("espeak-ng ok");
}
