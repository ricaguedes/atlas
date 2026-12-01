#!/usr/bin/env node
// whisper.mjs: whisper.cpp único do pacote (instalação e transcrição). Saída: Caption[] do @remotion/captions.
// Também importável (alinhar.mjs usa transcreverArquivo / whisperPronto); a CLI só roda quando é o ponto de entrada.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const AJUDA = `whisper.mjs: whisper.cpp único do pacote (fala gravada e alinhamento de TTS).

Uso:
  node whisper.mjs instalar [--modelo large-v3-turbo|small]
  node whisper.mjs transcrever <arquivo> --saida <json> [--modelo large-v3-turbo|small]
                               [--glossario <txt>] [--idioma pt] [--alinhar whisperx] [--forcar]

  instalar     npm + compilação do whisper.cpp + modelo (padrão large-v3-turbo, 1,6 GB). Idempotente.
  transcrever  qualquer áudio/vídeo -> Caption[] ({text, startMs, endMs, timestampMs, confidence}), palavra a palavra,
               tempos relativos ao início do arquivo. Instala sozinho o que faltar. Resultado em cache (use --forcar).
  --glossario  arquivo .txt (um termo por linha ou separados por vírgula) ou o próprio texto "Marca X, Termo Y";
               vira dica de vocabulário. Termos que a transcrição quase acertou são avisados, nunca trocados.
  --modelo     large-v3-turbo (padrão, preciso) | small (rápido, serve para alinhar TTS)
  --alinhar whisperx  refina o início e o fim de cada palavra por alinhamento forçado (WhisperX, wav2vec2 pt-BR; mesma saída).
               Opcional: exige vfx_doctor.py --instalar whisperx (video-vfx); sem ele, avisa e entrega o tempo do whisper.cpp.

Onde fica: ~/.cache/estudio/whisper/<versão>/ (Windows: %USERPROFILE%\\.cache\\estudio\\whisper\\<versão>); a variável
WHISPER_DIR troca a pasta-base. Versão 1.9.6 (Windows 1.6.0, binário pronto). Nada é instalado dentro do projeto.
Requisitos: Node 22+, ffmpeg e, no mac/Linux, git, make e cmake (mac: brew install cmake).`;

export const VERSAO = process.platform === "win32" ? "1.6.0" : "1.9.6";
export const BASE = process.env.WHISPER_DIR ? resolve(process.env.WHISPER_DIR) : join(homedir(), ".cache", "estudio", "whisper");
export const RAIZ = join(BASE, VERSAO);
export const PASTA_CPP = join(RAIZ, "whisper.cpp");
export const MODELO_PADRAO = "large-v3-turbo";
const WIN = process.platform === "win32";
const log = (m) => console.error(m);

function ferramenta(cmd, args = ["--version"]) {
  const r = spawnSync(cmd, args, { stdio: "ignore", shell: WIN });
  return !r.error && r.status === 0;
}

function pacote() {
  const req = createRequire(join(RAIZ, "package.json"));
  try { return { api: req("@remotion/install-whisper-cpp"), req }; } catch { return null; }
}

/** Caminho do executável: usa o helper do Remotion (o nome muda com a versão do whisper.cpp). */
export function binarioWhisper() {
  const p = pacote();
  if (!p) return null;
  let bin;
  try { bin = p.req("@remotion/install-whisper-cpp/dist/install-whisper-cpp.js").getWhisperExecutablePath(PASTA_CPP, VERSAO); }
  catch { bin = WIN ? join(PASTA_CPP, "main.exe") : join(PASTA_CPP, "build", "bin", "whisper-cli"); }
  return bin;
}

export const caminhoModelo = (modelo) => join(PASTA_CPP, `ggml-${modelo}.bin`);

export function whisperPronto(modelo) {
  const bin = binarioWhisper();
  return !!bin && existsSync(bin) && existsSync(caminhoModelo(modelo));
}

export async function instalar({ modelo = MODELO_PADRAO } = {}) {
  mkdirSync(RAIZ, { recursive: true });
  if (!existsSync(join(RAIZ, "package.json"))) writeFileSync(join(RAIZ, "package.json"), '{"name":"estudio-whisper","private":true}\n');
  if (!pacote()) {
    log("instalando @remotion/install-whisper-cpp...");
    const r = spawnSync("npm", ["install", "--no-fund", "--no-audit", "--loglevel=error", "@remotion/install-whisper-cpp@^4"], { cwd: RAIZ, stdio: "inherit", shell: WIN });
    if (r.status !== 0) throw new Error("npm install falhou");
  }
  const { api } = pacote();
  if (!WIN) {
    const falta = ["git", "make", "cmake"].filter((c) => !ferramenta(c));
    if (falta.length && !existsSync(binarioWhisper())) {
      throw new Error(`falta ${falta.join(", ")} para compilar o whisper.cpp (mac: brew install cmake; sem brew: python3 -m pip install --user cmake; Linux: apt install cmake build-essential git)`);
    }
  }
  const bin = binarioWhisper();
  if (existsSync(PASTA_CPP) && !existsSync(bin)) rmSync(PASTA_CPP, { recursive: true, force: true });  // build que falhou no meio: o helper não refaz
  if (!existsSync(bin)) {
    log(`whisper.cpp ${VERSAO}: ${WIN ? "baixando binário" : "clonando e compilando (alguns minutos, 1 vez)"}...`);
    await api.installWhisperCpp({ to: PASTA_CPP, version: VERSAO, printOutput: false });
    if (!existsSync(bin)) throw new Error(`o executável não apareceu em ${bin}; apague ${PASTA_CPP} e tente de novo`);
  }
  if (!existsSync(caminhoModelo(modelo))) {
    log(`modelo ${modelo}: baixando...`);
    let ult = -1;
    await api.downloadWhisperModel({ model: modelo, folder: PASTA_CPP, printOutput: false, onProgress: (b, t) => {
      const pct = Math.floor((100 * b) / t / 10) * 10;
      if (pct > ult) { ult = pct; log(`  ${pct}%`); }
    } });
  }
  return { pasta: RAIZ, versao: VERSAO, binario: bin, modelo: caminhoModelo(modelo) };
}

function termosDe(glossario) {
  if (!glossario) return [];
  const txt = existsSync(glossario) && statSync(glossario).isFile() ? readFileSync(glossario, "utf8") : glossario;
  return txt.split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
}

const norm = (s) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]/g, "");
function dist(a, b) {
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return d[a.length][b.length];
}

/** Palavras que quase casam com um termo do glossário sem ser iguais (provável erro de nome). */
export function parecidosComGlossario(captions, termos) {
  const out = [];
  for (const c of captions) {
    const w = norm(c.text);
    if (w.length < 3) continue;
    for (const t of termos) {
      const n = norm(t);
      if (n && w !== n && 1 - dist(w, n) / Math.max(w.length, n.length) >= 0.7) out.push(`${c.text.trim()} (${(c.startMs / 1000).toFixed(1)}s) lembra "${t}"`);
    }
  }
  return out;
}

const ehMarcador = (t) => /^\s*[\[(][^\])]*[\])]\s*$/.test(t);   // [_BEG_], [BLANK_AUDIO], (música)

/** Tokens do whisper.cpp -> palavras inteiras: token sem espaço antes (sílaba, pontuação) cola na palavra anterior;
 *  todo texto sai com um espaço antes (" palavra,"), como o @remotion/captions espera; timestampMs = DTW ou o meio da palavra. */
export function juntarPalavras(tokens) {
  const out = [];
  for (const c of tokens) {
    if (ehMarcador(c.text) || !c.text.trim()) continue;
    const colar = out.length && !/^\s/.test(c.text);
    if (colar) {
      const u = out[out.length - 1];
      u.text += c.text;
      u.endMs = Math.max(u.endMs, c.endMs);
      u.confidence = u.confidence === null || c.confidence === null ? u.confidence ?? c.confidence : Math.min(u.confidence, c.confidence);
    } else if (/[\p{L}\p{N}]/u.test(c.text)) out.push({ ...c });
  }
  return out.map((c) => ({ ...c, text: " " + c.text.trim(), timestampMs: c.timestampMs ?? Math.round((c.startMs + c.endMs) / 2) }));   // sem DTW: meio da palavra
}

function executar(cmd, args) {
  const r = spawnSync(cmd, args, { encoding: "utf8", shell: false });
  if (r.error) throw new Error(`${cmd} não encontrado no PATH (mac: brew install ffmpeg | Windows: winget install Gyan.FFmpeg)`);
  if (r.status !== 0) throw new Error(`${cmd} falhou: ${String(r.stderr).slice(-400)}`);
  return r.stdout;
}

/** Arquivo de áudio/vídeo -> Caption[] (palavras, ms relativos ao início). */
export async function transcreverArquivo(arquivo, { modelo = MODELO_PADRAO, idioma = "pt", glossario = "", forcar = false, usarCache = true } = {}) {
  const fonte = resolve(arquivo);
  if (!existsSync(fonte)) throw new Error(`arquivo não existe: ${arquivo}`);
  const termos = termosDe(glossario);
  const st = statSync(fonte);
  const chave = createHash("sha1").update(JSON.stringify([st.size, Math.round(st.mtimeMs), modelo, idioma, termos, VERSAO, "p2"])).digest("hex").slice(0, 20);
  const cache = join(BASE, "cache", `${chave}.json`);
  if (usarCache && !forcar && existsSync(cache)) return { captions: JSON.parse(readFileSync(cache, "utf8")), cache: true, termos };
  if (!whisperPronto(modelo)) await instalar({ modelo });
  const { api } = pacote();
  const tmp = mkdtempSync(join(tmpdir(), "whisper-"));
  const cwd = process.cwd();
  try {
    const wav = join(tmp, "entrada.wav");
    executar("ffmpeg", ["-y", "-v", "error", "-i", fonte, "-vn", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", wav]);
    process.chdir(tmp);                       // o helper grava tmp.json no diretório atual: nunca no projeto
    const bruto = await api.transcribe({
      inputPath: wav, whisperPath: PASTA_CPP, whisperCppVersion: VERSAO, model: modelo, modelFolder: PASTA_CPP, language: idioma,
      tokenLevelTimestamps: true, splitOnWord: true, printOutput: false,
      additionalArgs: termos.length ? ["--prompt", `Glossário: ${termos.join(", ")}.`] : [],
    });
    const captions = juntarPalavras(api.toCaptions({ whisperCppOutput: bruto }).captions);
    if (usarCache) { mkdirSync(dirname(cache), { recursive: true }); writeFileSync(cache, JSON.stringify(captions)); }
    return { captions, cache: false, termos };
  } finally {
    process.chdir(cwd);
    rmSync(tmp, { recursive: true, force: true });
  }
}

/** Refina os tempos de `captions` (de transcreverArquivo) com o WhisperX do ambiente Python do pacote. Nunca lança: sem ambiente,
 *  sem o pacote ou com qualquer falha devolve as mesmas captions com `usado: false` e o motivo. */
export function alinharComWhisperx(arquivo, captions, { idioma = "pt" } = {}) {
  const cache = process.env.ESTUDIO_CACHE ? resolve(process.env.ESTUDIO_CACHE) : join(homedir(), ".cache", "estudio");
  const py = join(cache, "vfx-venv", WIN ? "Scripts/python.exe" : "bin/python");
  if (!existsSync(py)) return { captions, usado: false, motivo: "ambiente Python do pacote não existe (vfx_doctor.py --instalar py, depois --instalar whisperx)" };
  const tmp = mkdtempSync(join(tmpdir(), "wx-"));
  try {
    writeFileSync(join(tmp, "in.json"), JSON.stringify(captions));
    const r = spawnSync(py, [join(dirname(fileURLToPath(import.meta.url)), "alinhar_whisperx.py"), resolve(arquivo), "--palavras", join(tmp, "in.json"), "--saida", join(tmp, "out.json"), "--idioma", idioma], { encoding: "utf8" });
    if (r.status !== 0 || !existsSync(join(tmp, "out.json"))) return { captions, usado: false, motivo: (String(r.stderr).trim().split("\n").pop() || "falhou").slice(0, 200) };
    const novas = JSON.parse(readFileSync(join(tmp, "out.json"), "utf8"));
    return novas.length === captions.length ? { captions: novas, usado: true, motivo: String(r.stdout).trim() } : { captions, usado: false, motivo: "número de palavras mudou" };
  } finally { rmSync(tmp, { recursive: true, force: true }); }
}

async function main(argv) {
  const [cmd, ...resto] = argv;
  if (!cmd || cmd === "--help" || cmd === "-h") { console.log(AJUDA); return cmd ? 0 : 2; }
  const o = { modelo: MODELO_PADRAO, idioma: "pt", glossario: "", saida: "", forcar: false, alinhar: "" };
  const pos = [];
  for (let i = 0; i < resto.length; i++) {
    const x = resto[i];
    if (x === "--modelo") o.modelo = resto[++i];
    else if (x === "--idioma") o.idioma = resto[++i];
    else if (x === "--glossario") o.glossario = resto[++i] ?? "";
    else if (x === "--saida") o.saida = resto[++i];
    else if (x === "--forcar") o.forcar = true;
    else if (x === "--alinhar") o.alinhar = resto[++i];
    else if (x === "--help" || x === "-h") { console.log(AJUDA); return 0; }
    else if (x.startsWith("--")) { log(`opção desconhecida: ${x}`); return 2; }
    else pos.push(x);
  }
  if (cmd === "instalar") {
    console.log(JSON.stringify(await instalar({ modelo: o.modelo })));
    return 0;
  }
  if (cmd === "transcrever") {
    if (pos.length !== 1 || !o.saida) { log("uso: whisper.mjs transcrever <arquivo> --saida <json> [opções]"); return 2; }
    const t0 = Date.now();
    if (o.alinhar && o.alinhar !== "whisperx") { log(`--alinhar: só "whisperx" (recebi "${o.alinhar}")`); return 2; }
    let { captions, cache, termos } = await transcreverArquivo(pos[0], o);
    if (o.alinhar) {
      const r = alinharComWhisperx(pos[0], captions, { idioma: o.idioma });
      captions = r.captions;
      log(r.usado ? `alinhamento WhisperX: ${r.motivo.replace(/ -> .*$/, "")}` : `AVISO: WhisperX indisponível (${r.motivo}); mantido o tempo do whisper.cpp`);
    }
    const txt = JSON.stringify(captions, null, 2) + "\n", alvo = resolve(o.saida);
    mkdirSync(dirname(alvo), { recursive: true });
    if (!(existsSync(alvo) && readFileSync(alvo, "utf8") === txt)) writeFileSync(alvo, txt);   // saída igual não é reescrita (mtime fica)
    console.log(`ok: ${captions.length} palavras${cache ? " (cache)" : ` em ${((Date.now() - t0) / 1000).toFixed(0)} s`} -> ${o.saida}`);
    const fracas = captions.filter((c) => c.confidence !== null && c.confidence < 0.5).map((c) => `${c.text.trim()} (${(c.startMs / 1000).toFixed(1)}s)`);
    if (fracas.length) console.log(`baixa confiança (confira): ${fracas.join(", ")}`);
    for (const p of parecidosComGlossario(captions, termos)) console.log(`possível erro de nome: ${p}`);
    return 0;
  }
  log(`comando desconhecido: ${cmd} (use instalar ou transcrever)`);
  return 2;
}

const principal = process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href;
if (principal) main(process.argv.slice(2)).then((c) => process.exit(c), (e) => { console.error("ERRO: " + e.message); process.exit(1); });
