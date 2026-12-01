#!/usr/bin/env node
// Testes do whisper.mjs: junção de tokens em palavras (offline) e, se o whisper.cpp estiver instalado e houver `say`
// (mac), uma transcrição real pela CLI com glossário e saída idempotente. Uso: node test_whisper.mjs
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { juntarPalavras, whisperPronto, parecidosComGlossario, alinharComWhisperx } from "./whisper.mjs";

let falhas = 0;
const confere = (ok, msg) => { console.log((ok ? "ok   " : "FALHOU ") + msg); if (!ok) falhas++; };
const tk = (text, startMs, endMs, confidence = 0.9, timestampMs = null) => ({ text, startMs, endMs, timestampMs, confidence });

const j = juntarPalavras([tk("[_BEG_]", 0, 0), tk("Olá", 100, 300), tk(" mundo", 300, 600, 0.8, 450), tk(",", 600, 620, 0.2), tk(" bo", 700, 800, 0.9), tk("nito", 800, 950, 0.5), tk(" ", 950, 960), tk(" [BLANK_AUDIO]", 960, 1500)]);
confere(j.map((c) => c.text).join("|") === " Olá| mundo,| bonito", `palavras inteiras com espaço antes (${j.map((c) => c.text).join("|")})`);
confere(j[1].endMs === 620 && j[2].startMs === 700 && j[2].endMs === 950, "início da 1ª parte e fim da última");
confere(j[1].confidence === 0.2 && j[2].confidence === 0.5, "confiança da palavra = menor entre as partes");
confere(j[0].timestampMs === 200 && j[1].timestampMs === 450, "timestampMs: DTW ou meio da palavra, nunca null");
confere(parecidosComGlossario([tk(" Whatsapp", 0, 1), tk(" casa", 1, 2)], ["WhatsApp"]).length === 0 && parecidosComGlossario([tk(" Watsap", 0, 1)], ["WhatsApp"]).length === 1, "glossário: só avisa o que quase casa");

process.env.ESTUDIO_CACHE = join(tmpdir(), "atlas-sem-ambiente");
const fb = alinharComWhisperx("qualquer.wav", [tk(" a", 0, 10)]);
confere(fb.usado === false && fb.captions.length === 1 && /ambiente Python/.test(fb.motivo), "--alinhar whisperx sem ambiente: devolve as mesmas palavras e o motivo");
delete process.env.ESTUDIO_CACHE;

const aqui = dirname(fileURLToPath(import.meta.url));
if (whisperPronto("small") && spawnSync("say", ["-v", "?"]).status === 0) {
  const d = mkdtempSync(join(tmpdir(), "wh-teste-"));
  writeFileSync(join(d, "g.txt"), "Remotion\nWhatsApp\n");
  spawnSync("say", ["-v", "Luciana", "-o", join(d, "fala.aiff"), "Olá, tudo bem? Chegou a coleção nova."]);
  const roda = () => spawnSync("node", [join(aqui, "whisper.mjs"), "transcrever", join(d, "fala.aiff"), "--saida", join(d, "sub", "c.json"), "--modelo", "small", "--glossario", join(d, "g.txt"), "--forcar"], { encoding: "utf8" });
  const r = roda();
  confere(r.status === 0, `CLI transcreveu (${r.status}) ${r.status ? r.stderr.slice(0, 200) : ""}`);
  const caps = JSON.parse(readFileSync(join(d, "sub", "c.json"), "utf8"));
  const txt = caps.map((c) => c.text).join("");
  confere(/^ /.test(caps[0].text) && /coleção/i.test(txt), `Caption[] com palavras inteiras (${txt.trim()})`);
  confere(caps.every((c, i) => c.endMs >= c.startMs && (i === 0 || c.startMs >= caps[i - 1].startMs) && c.timestampMs !== null), "tempos crescentes e completos");
  const m1 = statSync(join(d, "sub", "c.json")).mtimeMs;
  spawnSync("node", [join(aqui, "whisper.mjs"), "transcrever", join(d, "fala.aiff"), "--saida", join(d, "sub", "c.json"), "--modelo", "small", "--glossario", join(d, "g.txt")]);
  confere(statSync(join(d, "sub", "c.json")).mtimeMs === m1, "2ª chamada (cache) não reescreve a saída: mtime igual");
  confere(!existsSync(join(process.cwd(), "tmp.json")) && !existsSync(join(process.cwd(), "tmp")), "nada gravado no diretório atual");
  rmSync(d, { recursive: true, force: true });
} else console.log("pulado: whisper.cpp 'small' não instalado ou sem `say` (a transcrição real é testada no mac)");
console.log(falhas ? `${falhas} falha(s)` : "todos os testes passaram");
process.exit(falhas ? 1 : 0);
