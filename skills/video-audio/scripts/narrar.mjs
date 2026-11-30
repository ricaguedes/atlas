#!/usr/bin/env node
// narrar.mjs: plano/roteiro.json + brief.voz -> audio/narracao.wav + audio/palavras.json (idempotente, cache por hash).
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { createHash } from "node:crypto";
import { homedir, platform } from "node:os";
import { fileURLToPath } from "node:url";
import { SR, escreverWav, lerPcm, aparar, concatenar, silencio, duracaoMs } from "./lib/wav.mjs";
import { PAGOS, resolverVoz, estimarCusto, requisicao, sintetizar } from "./lib/provedores.mjs";
import { kokoroDisponivel } from "./lib/kokoro.mjs";
import { palavrasDoTexto, textoFalado, alinharConhecidas, proporcional, whisperDisponivel, ouvidasWhisper, ouvidasElevenLabs, refinarComEnergia } from "./lib/alinhar.mjs";
import { instalarKokoro } from "./lib/instalar.mjs";
import { instalar as instalarWhisper } from "./whisper.mjs";
import { registrarCusto, registrarEstimativa, registrarLicenca } from "./lib/registro.mjs";

const AJUDA = `narrar.mjs: narração TTS pt-BR com tempo por palavra.

Uso: node narrar.mjs [--projeto DIR] [opções]
  --provedor gemini|elevenlabs|kokoro|say   (padrão: brief.voz.provedor; sem chave/orçamento cai para kokoro, depois say)
  --voz NOME            voz única para todas as falas (padrão: roteiro.personagens[].voz, depois brief.voz.voz)
  --pausa-ms 450        silêncio depois de cada fala     --pausas f01=900,f03=200   exceções por fala
  --inicio-ms 200       silêncio antes da 1ª fala        --cauda-ms 800             silêncio depois da última
  --velocidade 1.0      (kokoro e say)                   --fps N   (padrão: brief.fps, senão 30)
  --alinhar auto|whisper|proporcional   fonte do tempo por palavra (auto: ElevenLabs > whisper.cpp > proporcional)
  --whisper-modelo small|large-v3-turbo  modelo do alinhamento (padrão small)
  --pronuncias ARQ.json   {"Marca":"escrita fonética"} (padrão: audio/pronuncias.json, aplicado sempre se existir)
  --simular             não chama nada: mostra a requisição e o custo estimado
  --forcar              ignora o cache         --sem-fallback   erro em vez de trocar de provedor
  --instalar            instala o Kokoro (KOKORO_DIR, padrão ~/.cache/estudio/kokoro) e o whisper.cpp (whisper.mjs instalar)
Chaves só por variável de ambiente: GEMINI_API_KEY, ELEVENLABS_API_KEY.
Modelos: GEMINI_TTS_MODEL (gemini-3.8-flash-tts), ELEVENLABS_MODEL (eleven_multilingual_v2), KOKORO_DTYPE (q8).`;

const a = { pausaMs: 450, inicioMs: 200, caudaMs: 800, velocidade: 1, alinhar: "auto", whisperModelo: "small", projeto: "." };
const argv = process.argv.slice(2);
const CHAVES = { "--projeto": "projeto", "--provedor": "provedor", "--voz": "voz", "--pausa-ms": "pausaMs", "--pausas": "pausas", "--inicio-ms": "inicioMs", "--cauda-ms": "caudaMs", "--velocidade": "velocidade", "--fps": "fps", "--alinhar": "alinhar", "--whisper-modelo": "whisperModelo", "--pronuncias": "pronuncias" };
const NUM = new Set(["pausaMs", "inicioMs", "caudaMs", "velocidade", "fps"]);
const BOOL = { "--simular": "simular", "--forcar": "forcar", "--sem-fallback": "semFallback", "--instalar": "instalarDeps", "--help": "ajuda", "-h": "ajuda" };
for (let i = 0; i < argv.length; i++) {
  if (BOOL[argv[i]]) a[BOOL[argv[i]]] = true;
  else if (CHAVES[argv[i]]) { const v = argv[++i]; const k = CHAVES[argv[i - 1]]; a[k] = NUM.has(k) ? Number(v) : v; }
  else { console.error("opção desconhecida: " + argv[i]); process.exit(2); }
}
if (a.ajuda) { console.log(AJUDA); process.exit(0); }
const HOME = process.env.KOKORO_DIR || join(homedir(), ".cache", "estudio", "kokoro");
if (a.instalarDeps) { await instalarKokoro(HOME); await instalarWhisper({ modelo: a.whisperModelo }); process.exit(0); }

const P = (...x) => join(resolve(a.projeto), ...x);
const ler = (f, obrig = true) => { if (!existsSync(f)) { if (obrig) { console.error("erro: falta " + f); process.exit(1); } return null; } return JSON.parse(readFileSync(f, "utf8")); };
const roteiro = ler(P("plano", "roteiro.json"));
const brief = ler(P("plano", "brief.json"), false) || {};
const pron = a.pronuncias ? ler(resolve(a.pronuncias)) : ler(P("audio", "pronuncias.json"), false) || {};
if (Object.keys(pron).length) console.log(`pronúncias aplicadas: ${Object.keys(pron).length} termo(s)`);
const fps = a.fps || brief.fps || 30;
const aviso = (m) => console.error("aviso: " + m);

// ------------------------------------------------------------ provedor
if (!roteiro.falas?.length) { console.log("roteiro sem falas: nada a narrar."); process.exit(0); }
const querido = a.provedor || brief.voz?.provedor || "auto";
if (querido === "nenhuma") { console.log("brief.voz.provedor = nenhuma: nada a narrar."); process.exit(0); }
const orcZero = brief.orcamento_usd === 0;
const disponivel = (p) => p === "kokoro" ? kokoroDisponivel(HOME) : p === "say" ? platform() === "darwin"
  : (a.simular || (!!process.env[PAGOS[p]] && !orcZero));
const motivoIndisp = (p) => PAGOS[p] ? (orcZero ? "orcamento_usd = 0" : `falta ${PAGOS[p]}`) : p === "kokoro" ? "Kokoro/espeak-ng não instalados (rode --instalar)" : "indisponível nesta máquina";
const ordem = ["gemini", "elevenlabs", "kokoro", "say"];
let prov = querido === "auto" ? ordem.find(disponivel) : querido;
if (!ordem.includes(prov) && querido !== "auto") { console.error("provedor desconhecido: " + querido); process.exit(2); }
if (prov && !disponivel(prov)) {
  if (a.semFallback) { console.error(`erro: ${prov} indisponível (${motivoIndisp(prov)})`); process.exit(1); }
  const novo = ordem.slice(ordem.indexOf(prov) + 1).find(disponivel);
  aviso(`${prov} indisponível (${motivoIndisp(prov)}); usando ${novo}. Com a chave a voz ficaria melhor.`);
  prov = novo;
}
if (!prov) { console.error("erro: nenhum provedor disponível. Rode: node narrar.mjs --instalar"); process.exit(1); }
const modelo = prov === "gemini" ? process.env.GEMINI_TTS_MODEL || "gemini-3.8-flash-tts" : prov === "elevenlabs" ? process.env.ELEVENLABS_MODEL || "eleven_multilingual_v2" : prov;

// ------------------------------------------------------------ falas
const persona = Object.fromEntries((roteiro.personagens || []).map((p) => [p.id, p]));
const falas = roteiro.falas.map((f) => {
  const pedida = a.voz || persona[f.personagem]?.voz || brief.voz?.voz;
  const { voz, motivo } = resolverVoz(prov, pedida);
  const falado = textoFalado(f.texto, pron);
  if (/\d/.test(falado)) aviso(`${f.id}: tem dígito; escreva números por extenso para a voz não errar`);
  const hash = createHash("sha1").update(JSON.stringify(["v5", prov, modelo, voz, falado, f.emocao || "", brief.tom || "", a.velocidade, a.alinhar === "proporcional" ? "p" : "a"])).digest("hex").slice(0, 16);
  return { ...f, voz, motivo, falado, hash, palavras: palavrasDoTexto(f.texto, pron) };
});
const chars = falas.reduce((s, f) => s + f.falado.length, 0);
const custo = estimarCusto(prov, chars, modelo);
const pausas = Object.fromEntries(String(a.pausas || "").split(",").filter(Boolean).map((x) => x.split("=")).map(([k, v]) => [k, Number(v)]));

const servico = prov === modelo ? prov : `${prov} ${modelo}`;
const estima = () => registrarEstimativa(a.projeto, { etapa: "video-audio", servico, quantidade: chars, unidade: "caracteres", total: custo.usd });

if (a.simular) {
  estima();
  console.log(`SIMULAÇÃO (nada foi chamado). provedor=${prov} modelo=${modelo} falas=${falas.length} caracteres=${chars}`);
  falas.forEach((f, k) => {
  console.log(`\n# ${f.id} (${f.personagem}) voz=${f.voz} [${f.motivo}]`);
  if (!PAGOS[prov]) console.log(`local: ${f.falado}`);
  else if (k === 0) console.log(JSON.stringify(requisicao(prov, { texto: f.falado, voz: f.voz, emocao: f.emocao, tom: brief.tom, modelo })));
  else console.log(`mesma requisição, com texto="${f.falado}" voz=${f.voz} emocao=${f.emocao || "-"}`);
});
  console.log(`\ncusto estimado: US$ ${custo.usd.toFixed(4)} (${custo.base}); gravado em plano/custo.json (real: false)`);
  process.exit(0);
}
estima();
if (!orcZero && brief.orcamento_usd && custo.usd > brief.orcamento_usd) aviso(`custo estimado US$ ${custo.usd.toFixed(3)} passa do orçamento US$ ${brief.orcamento_usd}`);

// ------------------------------------------------------------ gerar (com cache)
const cacheDir = P("audio", ".cache");
mkdirSync(cacheDir, { recursive: true });
const saidaWav = P("audio", "narracao.wav"), saidaJson = P("audio", "palavras.json"), manifestoF = join(cacheDir, "manifesto.json");
const config = JSON.stringify([falas.map((f) => f.hash + f.id), a.pausaMs, a.inicioMs, a.caudaMs, pausas, fps]);
const configHash = createHash("sha1").update(config).digest("hex");
if (!a.forcar && existsSync(saidaWav) && existsSync(saidaJson) && existsSync(manifestoF) && ler(manifestoF).config === configHash) {
  console.log("narração já atualizada (entrada igual); nada a fazer. Use --forcar para refazer.");
  process.exit(0);
}

let gastoChars = 0;   // caracteres realmente enviados a provedor pago nesta execução
async function trilha(f) {
  const base = join(cacheDir, f.hash), wavF = base + ".wav", jsF = base + ".json";
  if (!a.forcar && existsSync(wavF) && existsSync(jsF)) return { pcm: lerPcm(wavF), ...ler(jsF), cache: true };
  const bruto = await sintetizar(prov, { texto: f.falado, voz: f.voz, emocao: f.emocao, tom: brief.tom, modelo, velocidade: a.velocidade, home: HOME });
  if (PAGOS[prov]) gastoChars += f.falado.length;
  const { pcm, cortouIniMs } = aparar(bruto.pcm);
  const dur = duracaoMs(pcm);
  let palavras, via;
  if (bruto.alinhamento && a.alinhar !== "proporcional") {
    const ouv = ouvidasElevenLabs(bruto.alinhamento, cortouIniMs);
    palavras = alinharConhecidas(f.palavras, ouv, dur); via = "elevenlabs";
  } else if (a.alinhar !== "proporcional" && whisperDisponivel(a.whisperModelo)) {
    const ouv = await ouvidasWhisper(pcm, a.whisperModelo, base + ".16k.wav");
    palavras = refinarComEnergia(alinharConhecidas(f.palavras, ouv, dur), pcm); via = "whisper";
  } else {
    if (a.alinhar === "whisper") throw new Error("whisper.cpp não instalado (rode --instalar)");
    if (a.alinhar !== "proporcional") aviso("whisper.cpp ausente: tempos por palavra PROPORCIONAIS (aproximados). Rode --instalar.");
    palavras = refinarComEnergia(proporcional(f.palavras, dur), pcm); via = "proporcional";
  }
  escreverWav(wavF, pcm);
  writeFileSync(jsF, JSON.stringify({ duracao_ms: dur, via, palavras }));
  return { pcm, duracao_ms: dur, via, palavras, cache: false };
}

const partes = [silencio(a.inicioMs)];
let cursor = a.inicioMs;
const saida = { fonte: "audio/narracao.wav", fps, falas: [] };
try {
  for (let k = 0; k < falas.length; k++) {
    const f = falas[k], t = await trilha(f);
    const pw = t.palavras.map((p) => ({ texto: p.texto, inicio_ms: Math.round(p.inicio_ms + cursor), fim_ms: Math.round(p.fim_ms + cursor) }));
    if (pw.length) saida.falas.push({ id: f.id, inicio_ms: pw[0].inicio_ms, fim_ms: pw.at(-1).fim_ms, palavras: pw });
    else saida.falas.push({ id: f.id, inicio_ms: Math.round(cursor), fim_ms: Math.round(cursor + t.duracao_ms), palavras: [] });
    const pausa = k === falas.length - 1 ? a.caudaMs : pausas[f.id] ?? a.pausaMs;
    partes.push(t.pcm, silencio(pausa));
    cursor += t.duracao_ms + pausa;
    console.log(`${f.id} ${f.personagem} voz=${f.voz} [${f.motivo}] ${(t.duracao_ms / 1000).toFixed(2)}s tempo=${t.via}${t.cache ? " (cache)" : ""}`);
  }
} finally {
  if (gastoChars) {   // gasto efetivo (vai para plano/custo.json mesmo se uma fala falhar depois)
    const usd = estimarCusto(prov, gastoChars, modelo).usd;
    registrarCusto(a.projeto, { etapa: "video-audio", servico, quantidade: gastoChars, unidade: "caracteres", total: usd });
    console.log(`custo real registrado: US$ ${usd.toFixed(4)} (${gastoChars} caracteres) em plano/custo.json`);
  }
}
escreverWav(saidaWav, concatenar(partes));
writeFileSync(saidaJson, JSON.stringify(saida, null, 2) + "\n");
writeFileSync(manifestoF, JSON.stringify({ config: configHash, provedor: prov, modelo }));
const LICENCA = {
  kokoro: ["Apache-2.0 (modelo Kokoro-82M)", "https://huggingface.co/hexgrad/Kokoro-82M"],
  gemini: ["saída gerada pelo usuário, termos da Gemini API", `gerado por Gemini TTS ${modelo}`],
  elevenlabs: ["uso comercial conforme o plano ElevenLabs (só em plano pago)", `gerado por ElevenLabs ${modelo}`],
  say: ["voz do macOS, só rascunho", "gerado por say"],
}[prov];
registrarLicenca(a.projeto, "audio/narracao.wav", LICENCA[0], `${LICENCA[1]} (voz ${[...new Set(falas.map((f) => f.voz))].join(", ")})`);
console.log(JSON.stringify({ provedor: prov, modelo, falas: falas.length, caracteres: chars, duracao_s: +(cursor / 1000).toFixed(2), custo_estimado_usd: +custo.usd.toFixed(4), custo_real_usd: PAGOS[prov] ? +estimarCusto(prov, gastoChars, modelo).usd.toFixed(4) : 0, arquivos: ["audio/narracao.wav", "audio/palavras.json"] }));
