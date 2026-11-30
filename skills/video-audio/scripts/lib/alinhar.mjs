// Tempo por palavra: texto conhecido x palavras ouvidas (whisper / ElevenLabs) ou proporcional.
import { rmSync } from "node:fs";
import { wav16k } from "./wav.mjs";
import { transcreverArquivo, whisperPronto } from "../whisper.mjs";

const RE_PAL = /[\p{L}\p{N}][\p{L}\p{N}'’\-]*/gu;
export const norm = (w) => w.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]/g, "");

/** Palavras do texto (contrato: sem pontuação nas pontas) com a forma falada (pronúncia aplicada). */
export function palavrasDoTexto(texto, pron = {}) {
  const mapa = Object.fromEntries(Object.entries(pron).map(([k, v]) => [k.toLowerCase(), v]));
  const out = [];
  for (const m of texto.matchAll(RE_PAL)) {
    const orig = m[0].replace(/^[-'’]+|[-'’]+$/g, "");
    const falado = mapa[orig.toLowerCase()] ?? orig;
    const depois = texto.slice(m.index + m[0].length, m.index + m[0].length + 2);
    const pausa = /^[.!?…]/.test(depois) ? 1.2 : /^[,;:—–]/.test(depois) ? 0.6 : 0;
    out.push({ orig, falado, pausa });
  }
  return out;
}

export function textoFalado(texto, pron = {}) {
  const mapa = Object.fromEntries(Object.entries(pron).map(([k, v]) => [k.toLowerCase(), v]));
  return texto.replace(RE_PAL, (w) => mapa[w.replace(/^[-'’]+|[-'’]+$/g, "").toLowerCase()] ?? w);
}

function razao(a, b) {
  if (!a.length || !b.length) return 0;
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++)
    for (let j = 1; j <= b.length; j++)
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return 1 - d[a.length][b.length] / Math.max(a.length, b.length);
}

/** Needleman-Wunsch: casa cada palavra conhecida com uma ouvida (ou nenhuma). */
function casar(conh, ouv) {
  const n = conh.length, m = ouv.length, GAP = -1;
  const pont = (i, j) => { const a = norm(conh[i].falado), b = norm(ouv[j].texto); if (a === b) return 3; return razao(a, b) >= 0.6 ? 1 : -2; };
  const S = Array.from({ length: n + 1 }, () => Array(m + 1).fill(0));
  for (let i = 1; i <= n; i++) S[i][0] = i * GAP;
  for (let j = 1; j <= m; j++) S[0][j] = j * GAP;
  for (let i = 1; i <= n; i++)
    for (let j = 1; j <= m; j++)
      S[i][j] = Math.max(S[i - 1][j - 1] + pont(i - 1, j - 1), S[i - 1][j] + GAP, S[i][j - 1] + GAP);
  const par = Array(n).fill(-1);
  let i = n, j = m;
  while (i > 0 && j > 0) {
    if (S[i][j] === S[i - 1][j - 1] + pont(i - 1, j - 1)) { if (pont(i - 1, j - 1) > 0) par[i - 1] = j - 1; i--; j--; }
    else if (S[i][j] === S[i - 1][j] + GAP) i--;
    else j--;
  }
  return par;
}

/** Devolve [{texto, inicio_ms, fim_ms}] para as palavras conhecidas, dentro de [0, durMs]. */
export function alinharConhecidas(conh, ouv, durMs) {
  const par = ouv.length ? casar(conh, ouv) : conh.map(() => -1);
  const t = conh.map((_, k) => (par[k] >= 0 ? { a: ouv[par[k]].inicio_ms, b: ouv[par[k]].fim_ms } : null));
  for (let k = 0; k < conh.length; k++) {
    if (t[k]) continue;
    let e = k; while (e < conh.length && !t[e]) e++;
    const L = k > 0 ? t[k - 1].b : 0, R = e < conh.length ? t[e].a : durMs;
    const pesos = conh.slice(k, e).map((c) => c.falado.length + 2 + c.pausa * 3);
    const soma = pesos.reduce((x, y) => x + y, 0);
    let c = L;
    for (let q = k; q < e; q++) { const d = ((R - L) * pesos[q - k]) / soma; t[q] = { a: c, b: c + d, interp: true }; c += d; }
    k = e - 1;
  }
  return fechar(conh, t, durMs);
}

export function proporcional(conh, durMs) {
  const pesos = conh.map((c) => c.falado.length + 2 + c.pausa * 3);
  const soma = pesos.reduce((x, y) => x + y, 0);
  let c = 0;
  const t = pesos.map((p) => { const d = (durMs * p) / soma; const r = { a: c, b: c + d }; c += d; return r; });
  return fechar(conh, t, durMs);
}

function fechar(conh, t, durMs) {
  const out = [];
  for (let k = 0; k < conh.length; k++) {
    let a = Math.max(t[k].a, out.length ? out[k - 1].inicio_ms : 0);
    let b = Math.max(t[k].b, a + 40);
    const prox = k + 1 < conh.length ? t[k + 1].a : durMs;
    if (prox - b < 120) b = Math.max(prox, a + 40);  // fala contínua: fim = início da próxima
    out.push({ texto: conh[k].orig, inicio_ms: Math.round(a), fim_ms: Math.round(Math.min(b, durMs)), _p: conh[k].pausa });
  }
  for (let k = 0; k < out.length - 1; k++) out[k].fim_ms = Math.min(out[k].fim_ms, out[k + 1].inicio_ms);
  return out;
}

// ---------------------------------------------------------------- fontes de tempo

export const whisperDisponivel = (modelo) => whisperPronto(modelo);

/** Palavras ouvidas pelo whisper.mjs (Caption[] já em palavras inteiras). */
export async function ouvidasWhisper(pcm48, modelo, tmpWav) {
  wav16k(pcm48, tmpWav);
  try {
    const { captions } = await transcreverArquivo(tmpWav, { modelo, idioma: "pt", usarCache: false });
    return captions.map((c) => ({ texto: c.text.trim(), inicio_ms: c.startMs, fim_ms: c.endMs }));
  } finally { rmSync(tmpWav, { force: true }); }
}

/** alignment do ElevenLabs (caracteres + tempos em s) -> palavras ouvidas. */
export function ouvidasElevenLabs(al, offsetMs = 0) {
  const ch = al.characters, ini = al.character_start_times_seconds, fim = al.character_end_times_seconds;
  const out = []; let cur = null, dentroTag = false;
  for (let i = 0; i < ch.length; i++) {
    const c = ch[i];
    if (c === "[") dentroTag = true;
    if (dentroTag) { if (c === "]") dentroTag = false; continue; }
    if (/\s/.test(c)) { cur = null; continue; }
    if (!/[\p{L}\p{N}'’\-]/u.test(c)) continue;
    if (!cur) { cur = { texto: "", inicio_ms: ini[i] * 1000 - offsetMs, fim_ms: 0 }; out.push(cur); }
    cur.texto += c; cur.fim_ms = fim[i] * 1000 - offsetMs;
  }
  return out;
}

/** Ajusta bordas pelo sinal. Pausa real (>= 120 ms, ou >= 50 ms onde há vírgula/ponto) encurta o fim da palavra e
 *  a próxima nasce quando a voz volta; silêncio curto antes de oclusiva (p, t, k...) é o fecho da próxima palavra. */
export function refinarComEnergia(palavras, pcm, sr = 48000, { rmsMin = 260 } = {}) {
  const passo = Math.round(sr * 0.01), n = Math.floor(pcm.length / passo), mudo = [];
  for (let i = 0; i < n; i++) {
    let s = 0; for (let j = i * passo; j < (i + 1) * passo; j++) s += pcm[j] * pcm[j];
    mudo.push(Math.sqrt(s / passo) < rmsMin);
  }
  const pausas = [];
  for (let i = 0; i < n; i++) if (mudo[i]) { let e = i; while (e < n && mudo[e]) e++; if ((e - i) * 10 >= 50) pausas.push([i * 10, e * 10]); i = e; }
  const out = palavras.map((p) => ({ ...p }));
  for (const [s, e] of pausas) {
    const len = e - s;
    const k = out.findIndex((p) => p.inicio_ms >= s - 40);                  // 1ª palavra depois da pausa
    const ant = out.findLastIndex((p) => p.inicio_ms + 40 < s);              // palavra que contém/precede a pausa
    const pontua = ant >= 0 && out[ant]._p > 0;
    if (len >= 120 || pontua) {
      if (ant >= 0 && out[ant].fim_ms > s) out[ant].fim_ms = s;
      if (k >= 0 && out[k].inicio_ms - e <= 300 && e < out[k].fim_ms - 40) out[k].inicio_ms = e;
    } else if (k >= 0 && /^[pbtdkcqg]/i.test(norm(out[k].texto)) && out[k].inicio_ms <= e + 150) {
      out[k].inicio_ms = s;
      if (ant >= 0 && ant !== k) out[ant].fim_ms = Math.min(out[ant].fim_ms, s);
    }
  }
  for (let k = 0; k < out.length - 1; k++) if (out[k].fim_ms > out[k + 1].inicio_ms) out[k].fim_ms = out[k + 1].inicio_ms;
  return out;
}
