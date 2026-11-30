#!/usr/bin/env node
// Styleframes: 3 stills (gancho, meio, CTA) da composição `Video`, num render só, para conferir a marca antes de animar tudo.
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const AJUDA = `Uso: node styleframes.mjs [--projeto <pasta>] [--scale <0-1>] [--dry]

Renderiza 3 stills da composição Video, num render só, em <projeto>/saidas/styleframes/sf_vNN_gancho.png, sf_vNN_meio.png, sf_vNN_cta.png.
Nunca sobrescreve: cada execução grava a próxima versão (vNN).
  gancho  plano 1, frame 12 (o texto de abertura já entrou)
  meio    plano do meio, 24 frames depois do início
  cta     último plano, 40 frames depois do início (cartela já montada)
Os frames vêm de plano/shotlist.json (inicio_frame/duracao_frames; sem eles, de duracao_s_estimada × fps).
Roda a partir de <projeto>/remotion (padrão: pasta atual é remotion/). Requer o projeto criado por video/scripts/criar_projeto.py.
  --projeto  raiz do projeto (a que contém plano/ e remotion/). Padrão: pasta acima da atual.
  --scale    escala do still (padrão 0.5; use 1 para conferir detalhe)
  --dry      só mostra os frames e o comando`;

const arg = (n, d) => { const i = process.argv.indexOf(n); return i >= 0 ? process.argv[i + 1] : d; };
if (process.argv.includes('--help') || process.argv.includes('-h')) { console.log(AJUDA); process.exit(0); }
const raiz = path.resolve(arg('--projeto', '..'));
const scale = arg('--scale', '0.5');
const dry = process.argv.includes('--dry');
const arq = path.join(raiz, 'plano', 'shotlist.json');
if (!fs.existsSync(arq)) { console.error(`Falta ${arq}. Rode o video-roteiro e o cronometrar.py antes.`); process.exit(1); }
const s = JSON.parse(fs.readFileSync(arq, 'utf8'));
let acc = 0;
const planos = s.planos.map((p) => {
  const inicio = p.inicio_frame ?? acc;
  const dur = p.duracao_frames ?? Math.round((p.duracao_s_estimada ?? 3) * s.fps);
  acc = inicio + dur;
  return {inicio, dur};
});
if (!planos.length) { console.error('shotlist sem planos'); process.exit(1); }
const ult = planos.length - 1;
const meio = planos[Math.floor(ult / 2)];
const frames = {
  gancho: planos[0].inicio + Math.min(12, planos[0].dur - 1),
  meio: meio.inicio + Math.min(24, meio.dur - 1),
  cta: planos[ult].inicio + Math.min(40, planos[ult].dur - 1),
};
const saida = path.join(raiz, 'saidas', 'styleframes');
fs.mkdirSync(saida, {recursive: true});
const versoes = fs.readdirSync(saida).map((f) => /^sf_v(\d+)_/.exec(f)?.[1]).filter(Boolean).map(Number);
const v = `v${String(Math.max(0, ...versoes) + 1).padStart(2, '0')}`;
const tmp = path.join(saida, '_frames');
const lista = [...new Set(Object.values(frames))].sort((a, b) => a - b);
const cmd = ['remotion', 'render', 'src/index.ts', 'Video', tmp, `--frames=${lista.join(',')}`, '--image-format=png', `--scale=${scale}`];
console.log(Object.entries(frames).map(([n, f]) => `${n}: frame ${f}`).join('\n') + `\n  npx ${cmd.join(' ')}`);
if (dry) process.exit(0);
fs.rmSync(tmp, {recursive: true, force: true});
const r = spawnSync('npx', cmd, {cwd: path.join(raiz, 'remotion'), stdio: 'inherit', shell: process.platform === 'win32'});
if (r.status !== 0) process.exit(r.status ?? 1);
const porFrame = Object.fromEntries(fs.readdirSync(tmp).map((f) => [parseInt(/(\d+)\.png$/.exec(f)[1], 10), f])); // element-NNN.png
for (const [nome, f] of Object.entries(frames)) fs.copyFileSync(path.join(tmp, porFrame[f]), path.join(saida, `sf_${v}_${nome}.png`));
fs.rmSync(tmp, {recursive: true, force: true});
console.log(`\nStills sf_${v}_* em ${saida}. Confira cores, fonte, logo e zona segura contra a marca (estudio.py mostrar) antes de animar o resto.`);
