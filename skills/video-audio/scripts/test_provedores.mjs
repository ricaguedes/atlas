#!/usr/bin/env node
// Teste offline dos caminhos pagos: servidor falso imita Gemini (WAV em base64, achado por busca em steps[].content[])
// e ElevenLabs (mp3 + alignment por caractere). Não gasta nada. Uso: node test_provedores.mjs
import http from "node:http";
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, existsSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { spawn } from "node:child_process";
import { escreverWav, ffmpeg } from "./lib/wav.mjs";

const aqui = dirname(fileURLToPath(import.meta.url));
const tom = new Int16Array(48000 * 3); // 3 s de seno 220 Hz
for (let i = 0; i < tom.length; i++) tom[i] = Math.round(8000 * Math.sin((2 * Math.PI * 220 * i) / 48000));
const d = mkdtempSync(join(tmpdir(), "va-teste-"));
escreverWav(join(d, "t.wav"), tom);
ffmpeg(["-i", join(d, "t.wav"), "-c:a", "libmp3lame", "-b:a", "96k", join(d, "t.mp3")]);
const wavB64 = readFileSync(join(d, "t.wav")).toString("base64"), mp3B64 = readFileSync(join(d, "t.mp3")).toString("base64");

const vistos = [];
const srv = http.createServer((req, res) => {
  let b = ""; req.on("data", (c) => (b += c)); req.on("end", () => {
    const corpo = JSON.parse(b); vistos.push({ url: req.url, chave: req.headers["x-goog-api-key"] || req.headers["xi-api-key"], corpo });
    res.setHeader("content-type", "application/json");
    if (req.url.startsWith("/v1beta/interactions")) return res.end(JSON.stringify({ steps: [{ type: "model_output", content: [{ type: "text", text: "ok" }, { type: "audio", data: wavB64 }] }] }));
    const txt = corpo.text, n = txt.length, ini = [], fim = [];
    for (let i = 0; i < n; i++) { ini.push(0.1 + (i * 2.6) / n); fim.push(0.1 + ((i + 1) * 2.6) / n); }
    res.end(JSON.stringify({ audio_base64: mp3B64, alignment: { characters: [...txt], character_start_times_seconds: ini, character_end_times_seconds: fim } }));
  });
}).listen(0);
await new Promise((r) => srv.on("listening", r));
const porta = srv.address().port;

// spawn assíncrono: spawnSync travaria o servidor falso, que vive neste mesmo processo
const rodar = (cmd, args, opts) => new Promise((ok) => { const c = spawn(cmd, args, opts); let err = ""; c.stderr.on("data", (x) => (err += x)); c.stdout.resume(); c.on("close", (status) => ok({ status, stderr: err })); });
let falhas = 0;
const confere = (ok, msg) => { console.log((ok ? "ok   " : "FALHOU ") + msg); if (!ok) falhas++; };
for (const prov of ["gemini", "elevenlabs"]) {
  const p = join(d, prov); mkdirSync(join(p, "plano"), { recursive: true });
  mkdirSync(join(p, "audio"), { recursive: true });
  writeFileSync(join(p, "audio", "pronuncias.json"), JSON.stringify({ mundo: "múndu" }));
  writeFileSync(join(p, "plano", "roteiro.json"), JSON.stringify({ titulo: "t", personagens: [], falas: [{ id: "f01", personagem: "narrador", texto: "Olá, mundo bonito!", emocao: "animada" }, { id: "f02", personagem: "narrador", texto: "Até logo." }] }));
  const r = await rodar("node", [join(aqui, "narrar.mjs"), "--projeto", p, "--provedor", prov, "--alinhar", "auto"], { env: { ...process.env, GEMINI_API_KEY: "chave-falsa-g", ELEVENLABS_API_KEY: "chave-falsa-e", GEMINI_BASE_URL: `http://127.0.0.1:${porta}`, ELEVENLABS_BASE_URL: `http://127.0.0.1:${porta}`, KOKORO_DIR: join(d, "sem-deps"), WHISPER_DIR: join(d, "sem-whisper") } });
  confere(r.status === 0, `${prov}: narrar terminou (${r.status}) ${r.status ? r.stderr.slice(0, 200) : ""}`);
  const pal = JSON.parse(readFileSync(join(p, "audio", "palavras.json"), "utf8"));
  confere(pal.falas.length === 2 && pal.falas[0].palavras.map((x) => x.texto).join(" ") === "Olá mundo bonito", `${prov}: 2 falas e palavras sem pontuação`);
  const ult = vistos.at(-2);
  confere(prov === "gemini" ? ult.chave === "chave-falsa-g" && ult.corpo.input[0].content[0].annotations[0].type === "speech_metadata" : ult.chave === "chave-falsa-e" && ult.corpo.language_code === "pt", `${prov}: chave no cabeçalho e corpo da requisição`);
  const enviado = prov === "gemini" ? ult.corpo.input[0].content[0].text : ult.corpo.text;
  confere(enviado.includes("múndu") && pal.falas[0].palavras[1].texto === "mundo", `${prov}: audio/pronuncias.json aplicado sem --pronuncias (legenda mantém a grafia)`);
  const custo = JSON.parse(readFileSync(join(p, "plano", "custo.json"), "utf8"));
  const item = custo.itens.find((i) => i.real === true);
  const est = custo.itens.find((i) => i.real === false);
  confere(item && item.etapa === "video-audio" && custo.total_real > 0 && Math.abs(custo.total_real - item.total) < 1e-9 && est && est.etapa === "video-audio" && custo.total_estimado === est.total, `${prov}: custo.json com estimativa (real:false) e item real (total_real=${custo.total_real}, total_estimado=${custo.total_estimado})`);
  confere(readFileSync(join(p, "licencas.md"), "utf8").startsWith("- audio/narracao.wav: "), `${prov}: licencas.md com a linha da voz`);
  const ms = pal.falas[0].palavras.map((x) => x.inicio_ms);
  confere(ms.every((v, i) => i === 0 || v >= ms[i - 1]), `${prov}: tempos crescentes (${ms.join(",")})`);
  confere(existsSync(join(p, "audio", "narracao.wav")), `${prov}: narracao.wav gravado`);
  if (prov === "elevenlabs") confere(JSON.parse(readFileSync(join(p, "audio", ".cache", readdirCache(p)), "utf8")).via === "elevenlabs", "elevenlabs: tempo veio do alignment da API");
}
function readdirCache(p) { return readdirSync(join(p, "audio", ".cache")).find((f) => f.endsWith(".json") && f !== "manifesto.json"); }
// tudo grátis: --simular não cria plano/custo.json; estimativa antiga da etapa sai, o resto do arquivo fica
{
  const { registrarEstimativa } = await import("./lib/registro.mjs");
  const g = join(d, "gratis"); mkdirSync(join(g, "plano"), { recursive: true });
  registrarEstimativa(g, { etapa: "video-audio", servico: "kokoro", quantidade: 400, unidade: "caracteres", total: 0 });
  confere(!existsSync(join(g, "plano", "custo.json")), "grátis: registrarEstimativa não cria custo.json");
  registrarEstimativa(g, { etapa: "video-ia", servico: "x", quantidade: 5, unidade: "s", total: 0.35 });
  registrarEstimativa(g, { etapa: "video-audio", servico: "gemini", quantidade: 400, unidade: "caracteres", total: 0.01 });
  registrarEstimativa(g, { etapa: "video-audio", servico: "kokoro", quantidade: 400, unidade: "caracteres", total: 0 });
  const it = JSON.parse(readFileSync(join(g, "plano", "custo.json"), "utf8")).itens.map((i) => i.etapa);
  confere(it.length === 1 && it[0] === "video-ia", "grátis: tira só a estimativa antiga da etapa e mantém as outras");
  if (process.platform === "darwin") {   // CLI de ponta a ponta com a voz do macOS (grátis)
    const p = join(d, "cli-gratis"); mkdirSync(join(p, "plano"), { recursive: true });
    writeFileSync(join(p, "plano", "roteiro.json"), JSON.stringify({ titulo: "t", personagens: [], falas: [{ id: "f01", personagem: "narrador", texto: "Olá." }] }));
    const r = await rodar("node", [join(aqui, "narrar.mjs"), "--projeto", p, "--provedor", "say", "--simular"], { env: process.env });
    confere(r.status === 0 && !existsSync(join(p, "plano", "custo.json")), "narrar --simular grátis (say): não grava custo.json");
  }
}
srv.close();
rmSync(d, { recursive: true, force: true });
console.log(falhas ? `${falhas} falha(s)` : "todos os testes passaram");
process.exit(falhas ? 1 : 0);
