// Provedores de voz: gemini | elevenlabs (pagos, por variável de ambiente) | kokoro | say (grátis).
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { unlinkSync } from "node:fs";
import { pcmDeBuffer, lerPcm } from "./wav.mjs";
import { sintetizarKokoro, VOZES_KOKORO } from "./kokoro.mjs";

export const PAGOS = { gemini: "GEMINI_API_KEY", elevenlabs: "ELEVENLABS_API_KEY" };
const GEMINI_VOZES = "Zephyr Puck Charon Kore Fenrir Leda Orus Aoede Callirrhoe Autonoe Enceladus Iapetus Umbriel Algieba Despina Erinome Algenib Rasalgethi Laomedeia Achernar Alnilam Schedar Gacrux Pulcherrima Achird Zubenelgenubi Vindemiatrix Sadachbia Sadaltager Sulafat".split(" ");
const PADRAO = {
  gemini: { f: "Kore", m: "Puck" }, elevenlabs: { f: "21m00Tcm4TlvDq8ikWAM", m: "pNInz6obpgDQGcFmaJgB" },
  kokoro: { f: "pf_dora", m: "pm_alex" }, say: { f: "Luciana", m: "Reed (Português (Brasil))" },
};
const EMO_EN = { animada: "excited", alegre: "happy", calma: "calm", serena: "calm", seria: "serious", séria: "serious", triste: "sad", sussurrando: "whispers", empolgada: "excited", curiosa: "curious" };

export function vozesDoSay() {
  const r = spawnSync("say", ["-v", "?"], { encoding: "utf8" });
  return r.error ? [] : r.stdout.split("\n").filter((l) => /pt_BR/.test(l)).map((l) => l.split(/\s{2,}/)[0].trim());
}

/** Voz pedida (pode ser texto livre do roteiro) -> voz válida do provedor; senão padrão por gênero. */
export function resolverVoz(prov, pedida) {
  const p = (pedida || "").trim();
  const ok = prov === "gemini" ? GEMINI_VOZES.includes(p) : prov === "kokoro" ? VOZES_KOKORO.includes(p)
    : prov === "elevenlabs" ? /^[A-Za-z0-9]{20}$/.test(p) : vozesDoSay().some((v) => v.startsWith(p)) && p.length > 0;
  if (ok) return { voz: p, motivo: "pedida" };
  const masc = /mascul|homem|grave|\bm\b|male|\bman\b/i.test(p);
  return { voz: PADRAO[prov][masc ? "m" : "f"], motivo: p ? `"${p}" não é voz de ${prov}; usei o padrão ${masc ? "masculino" : "feminino"}` : "padrão" };
}

const hoje = () => new Date().toISOString().slice(0, 10);
export function estimarCusto(prov, chars, modelo) {
  const seg = chars / 14;                       // ~14 caracteres de pt-BR por segundo de fala
  if (prov === "gemini") {
    const novo = hoje() >= "2027-01-01", lite = /lite/.test(modelo);
    const out = lite ? (novo ? 12 : 6) : (novo ? 18 : 9), inp = novo ? 1 : 0.5;  // US$/1M tokens; áudio = 25 tokens/s
    return { usd: (seg * 25 * out + (chars / 4 + 30) * inp) / 1e6, base: `~${seg.toFixed(0)} s x 25 tokens/s x US$${out}/1M + texto` };
  }
  if (prov === "elevenlabs") {
    const barato = /flash|turbo/.test(modelo);
    return { usd: (chars / 1000) * (barato ? 0.04 : 0.08), base: `${chars} caracteres x US$${barato ? 0.04 : 0.08}/1000 (preço de agregadores; confira no painel)` };
  }
  return { usd: 0, base: "local, grátis" };
}

export function requisicao(prov, { texto, voz, emocao, tom, modelo }) {
  if (prov === "gemini") {
    const style = [emocao && `emoção ${emocao}`, tom && `tom ${tom}`, "português do Brasil, natural"].filter(Boolean).join(", ");
    return { metodo: "POST", url: (process.env.GEMINI_BASE_URL || "https://generativelanguage.googleapis.com") + "/v1beta/interactions",
      headers: { "x-goog-api-key": "$GEMINI_API_KEY", "Content-Type": "application/json" },
      corpo: { model: modelo, input: [{ type: "user_input", content: [{ type: "text", text: texto, annotations: [{ type: "speech_metadata", style }] }] }],
        response_format: { type: "audio" }, generation_config: { speech_config: [{ voice: voz }] } } };
  }
  const v3 = /v3/.test(modelo), tag = v3 && emocao && EMO_EN[emocao.toLowerCase()];
  return { metodo: "POST", url: `${process.env.ELEVENLABS_BASE_URL || "https://api.elevenlabs.io"}/v1/text-to-speech/${voz}/with-timestamps?output_format=mp3_44100_128`,
    headers: { "xi-api-key": "$ELEVENLABS_API_KEY", "Content-Type": "application/json" },
    corpo: { text: tag ? `[${tag}] ${texto}` : texto, model_id: modelo, language_code: "pt" } };
}

function acharAudio(no) {   // procura recursivamente {type:"audio", data}
  if (!no || typeof no !== "object") return null;
  if (no.type === "audio" && typeof no.data === "string") return no;
  for (const v of Object.values(no)) { const r = acharAudio(v); if (r) return r; }
  return null;
}

async function http(req, chave) {
  const headers = Object.fromEntries(Object.entries(req.headers).map(([k, v]) => [k, v.startsWith("$") ? chave : v]));
  const r = await fetch(req.url, { method: req.metodo, headers, body: JSON.stringify(req.corpo) });
  if (!r.ok) throw new Error(`HTTP ${r.status}: ${(await r.text()).slice(0, 300)}`);
  return r.json();
}

export async function sintetizar(prov, args) {
  const { texto, voz, home } = args;
  if (prov === "kokoro") return sintetizarKokoro({ texto, voz, velocidade: args.velocidade, home });
  if (prov === "say") {
    const tmp = join(tmpdir(), `va_say_${process.pid}.aiff`);
    const r = spawnSync("say", ["-v", voz, "-r", String(Math.round(175 * (args.velocidade || 1))), "-o", tmp, texto]);
    if (r.status !== 0) throw new Error("say falhou: " + r.stderr);
    try { return { pcm: lerPcm(tmp) }; } finally { unlinkSync(tmp); }
  }
  const chave = process.env[PAGOS[prov]];
  const req = requisicao(prov, args);
  const j = await http(req, chave);
  if (prov === "gemini") {
    const a = acharAudio(j) || (() => { throw new Error("resposta sem áudio: " + JSON.stringify(j).slice(0, 300)); })();
    const bytes = Buffer.from(a.data, "base64");
    return { pcm: pcmDeBuffer(bytes, bytes.subarray(0, 4).toString() === "RIFF" ? "wav" : "pcm", 24000) };
  }
  return { pcm: pcmDeBuffer(Buffer.from(j.audio_base64, "base64"), "mp3"), alinhamento: j.alignment || j.normalized_alignment };
}
