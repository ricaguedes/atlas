// Utilitários de áudio PCM (s16le mono 48 kHz) via ffmpeg. Sem dependências.
import { spawnSync } from "node:child_process";
import { writeFileSync, unlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

export const SR = 48000;

export function ffmpeg(args, opts = {}) {
  const r = spawnSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", ...args], { maxBuffer: 1 << 30, ...opts });
  if (r.error) throw new Error("ffmpeg não encontrado no PATH (instale: brew install ffmpeg | winget install Gyan.FFmpeg)");
  if (r.status !== 0) throw new Error("ffmpeg falhou: " + String(r.stderr).slice(0, 400));
  return r.stdout;
}

/** Qualquer arquivo de áudio -> Int16Array mono 48 kHz. */
export function lerPcm(arquivo) {
  const buf = ffmpeg(["-i", arquivo, "-f", "s16le", "-ac", "1", "-ar", String(SR), "pipe:1"]);
  return new Int16Array(buf.buffer, buf.byteOffset, Math.floor(buf.byteLength / 2)).slice();
}

export function pcmDeBuffer(bytes, ext, taxa = 24000) {
  // bytes de wav/mp3/aiff ou PCM bruto s16le (taxa informada)
  const tmp = join(tmpdir(), `va_${process.pid}_${Math.random().toString(36).slice(2)}.${ext}`);
  writeFileSync(tmp, bytes);
  try {
    if (ext === "pcm") {
      const b = ffmpeg(["-f", "s16le", "-ar", String(taxa), "-ac", "1", "-i", tmp, "-f", "s16le", "-ac", "1", "-ar", String(SR), "pipe:1"]);
      return new Int16Array(b.buffer, b.byteOffset, Math.floor(b.byteLength / 2)).slice();
    }
    return lerPcm(tmp);
  } finally {
    try { unlinkSync(tmp); } catch {}
  }
}

export function escreverWav(arquivo, pcm, sr = SR) {
  const dados = Buffer.from(pcm.buffer, pcm.byteOffset, pcm.byteLength);
  const h = Buffer.alloc(44);
  h.write("RIFF", 0); h.writeUInt32LE(36 + dados.length, 4); h.write("WAVEfmt ", 8);
  h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22);
  h.writeUInt32LE(sr, 24); h.writeUInt32LE(sr * 2, 28); h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34);
  h.write("data", 36); h.writeUInt32LE(dados.length, 40);
  writeFileSync(arquivo, Buffer.concat([h, dados]));
}

export function duracaoMs(pcm) { return (pcm.length / SR) * 1000; }

export function silencio(ms) { return new Int16Array(Math.round((ms / 1000) * SR)); }

/** Corta silêncio das pontas (limiar ~ -46 dBFS), deixando folga. Devolve o pcm e o quanto saiu do início. */
export function aparar(pcm, { limiar = 650, folgaIniMs = 30, folgaFimMs = 80 } = {}) {
  let a = 0, b = pcm.length - 1;
  while (a < b && Math.abs(pcm[a]) < limiar) a++;
  while (b > a && Math.abs(pcm[b]) < limiar) b--;
  a = Math.max(0, a - Math.round((folgaIniMs / 1000) * SR));
  b = Math.min(pcm.length, b + Math.round((folgaFimMs / 1000) * SR));
  return { pcm: pcm.slice(a, b), cortouIniMs: (a / SR) * 1000 };
}

export function concatenar(partes) {
  const n = partes.reduce((s, p) => s + p.length, 0);
  const out = new Int16Array(n);
  let o = 0;
  for (const p of partes) { out.set(p, o); o += p.length; }
  return out;
}

/** Wav 16 kHz mono para o whisper. */
export function wav16k(pcm48, destino) {
  const tmp = destino + ".48k.wav";
  escreverWav(tmp, pcm48);
  ffmpeg(["-i", tmp, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", destino]);
  unlinkSync(tmp);
}
