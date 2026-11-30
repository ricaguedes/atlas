// Kokoro pt-BR no Node: kokoro-js sozinho só fonemiza inglês; aqui o espeak-ng (nativo) fonemiza o português
// e os fonemas entram direto no modelo (generate_from_ids). Vozes pt-BR: pf_dora, pm_alex, pm_santa.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { pcmDeBuffer, concatenar, silencio, SR } from "./wav.mjs";

export const VOZES_KOKORO = ["pf_dora", "pm_alex", "pm_santa"];
let tts = null;

export function acharEspeak() {
  const cands = [process.env.ESPEAK_NG, "espeak-ng", "C:\\Program Files\\eSpeak NG\\espeak-ng.exe", "/opt/homebrew/bin/espeak-ng", "/usr/local/bin/espeak-ng"].filter(Boolean);
  for (const c of cands) {
    const r = spawnSync(c, ["--version"], { encoding: "utf8" });
    if (!r.error && r.status === 0) return c;
  }
  return null;
}

export function kokoroDisponivel(home) {
  return existsSync(join(home, "node_modules", "kokoro-js", "dist", "kokoro.js")) && !!acharEspeak();
}

/** Texto -> fonemas IPA, mantendo a pontuação (o Kokoro usa para pausa e entonação). */
export function fonemizar(texto, espeak) {
  const t = texto.replace(/…/g, "...").replace(/[—–]/g, ",").replace(/;/g, ",").replace(/[“”«»"]/g, "");
  return t.split(/([.,!?:]+)/).map((seg) => {
    if (!seg.trim()) return "";
    if (/^[.,!?:]+$/.test(seg)) return seg.length > 3 ? "..." : seg;
    const r = spawnSync(espeak, ["-v", "pt-br", "-q", "--ipa", "-b", "1", seg.trim()], { encoding: "utf8" });
    return r.stdout.replace(/\s*\n\s*/g, " ").replace(/_/g, "").trim();
  }).join(" ").replace(/\s+([.,!?:])/g, "$1").replace(/\s+/g, " ").trim();
}

function frases(texto) {
  const out = [];
  for (const s of texto.split(/(?<=[.!?…])\s+/)) {
    if (s.length <= 220) { out.push(s); continue; }
    let cur = "";
    for (const p of s.split(/(?<=,)\s+/)) { if ((cur + " " + p).length > 220 && cur) { out.push(cur); cur = p; } else cur = cur ? cur + " " + p : p; }
    if (cur) out.push(cur);
  }
  return out.filter((s) => /[\p{L}\p{N}]/u.test(s));
}

export async function sintetizarKokoro({ texto, voz, velocidade = 1, home }) {
  const espeak = acharEspeak();
  if (!espeak) throw new Error("espeak-ng não encontrado (mac: brew install espeak-ng | Windows: winget install eSpeak-NG.eSpeak-NG)");
  if (!tts) {
    const { KokoroTTS } = await import(pathToFileURL(join(home, "node_modules", "kokoro-js", "dist", "kokoro.js")).href);
    tts = await KokoroTTS.from_pretrained("onnx-community/Kokoro-82M-v1.0-ONNX", { dtype: process.env.KOKORO_DTYPE || "q8", device: "cpu" });
  }
  const partes = [];
  for (const f of frases(texto)) {
    const { input_ids } = tts.tokenizer(fonemizar(f, espeak), { truncation: true });
    const a = await tts.generate_from_ids(input_ids, { voice: voz, speed: velocidade });
    const i16 = Int16Array.from(a.audio, (x) => Math.max(-32768, Math.min(32767, Math.round(x * 32767))));
    partes.push(pcmDeBuffer(Buffer.from(i16.buffer), "pcm", a.sampling_rate), silencio(140));
  }
  return { pcm: concatenar(partes) };
}
