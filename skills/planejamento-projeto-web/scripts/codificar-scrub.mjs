#!/usr/bin/env node
// Codifica um clipe para SCRUB (a rolagem controla o tempo), não para tocar, e tira o pôster do 1º quadro.
const AJUDA = `codificar-scrub.mjs: vídeo para site imersivo (scrub pela rolagem).

Uso: node codificar-scrub.mjs <entrada> <saida.mp4> [opções]
  --celular        versão do celular: GOP 4, CRF 24, lado maior até 1280 (padrão: computador, GOP 8, CRF 20, até 1920)
  --de S --ate S   trecho em segundos (corte antes de alguém entrar no quadro; um movimento só)
  --recorte L:A:X:Y  recorte em pixels da fonte (ex.: tirar texto ou objeto da borda)
  --retrato        recorte central 9:16 (celular sem clipe próprio em retrato)
  --crf N          qualidade (maior = menor arquivo; 22-23 para material com grão)
  --lado N         lado maior máximo em pixels (padrão: 1920 deitado e 1350 em pé no computador; 1280 no celular)
  --qps N          quadros por segundo máximos (padrão 30; 24 economiza sem perder nada sob a mão)
  --sem-poster     não gera o pôster
Saída: <saida.mp4> sem áudio, H.264 yuv420p, faststart, keyframe a cada 4 ou 8 quadros, até 30 qps,
       e <saida>.webp (ou .jpg) = 1º quadro do arquivo codificado, para o <img data-poster>.
Por quê: vídeo comum tem keyframe a cada 2-5 s; para buscar um tempo qualquer o decodificador anda desde o
anterior, e o scrub "patina". Keyframe denso custa tamanho e compra resposta.
Precisa de ffmpeg completo (mac: brew install ffmpeg; Windows: winget install Gyan.FFmpeg).`;
import { execFileSync, spawnSync } from 'node:child_process';
import { statSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const a = process.argv.slice(2);
if (!a.length || a.includes('-h') || a.includes('--help')) { console.log(AJUDA); process.exit(a.length ? 0 : 2); }
const val = (n) => { const i = a.indexOf(n); return i >= 0 ? a[i + 1] : undefined; };
const pos = a.filter((x, i) => !x.startsWith('--') && !['--de', '--ate', '--recorte', '--crf', '--lado', '--qps'].includes(a[i - 1]));
const [entrada, saida] = pos;
if (!entrada || !saida) { console.error('Faltam <entrada> e <saida.mp4>. Veja --help.'); process.exit(2); }
const celular = a.includes('--celular');
const FF = process.env.FFMPEG || 'ffmpeg';
const FP = process.env.FFPROBE || 'ffprobe';

const filtros = spawnSync(FF, ['-hide_banner', '-filters'], { encoding: 'utf8' });
if (filtros.error) { console.error('ffmpeg não encontrado. mac: brew install ffmpeg; Windows: winget install Gyan.FFmpeg'); process.exit(1); }
if (!/\bscale\b/.test(filtros.stdout) || !/\bcrop\b/.test(filtros.stdout)) { console.error('Este ffmpeg não tem os filtros scale/crop (build reduzido). Aponte FFMPEG para um completo.'); process.exit(1); }

const sonda = JSON.parse(execFileSync(FP, ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'json', entrada], { encoding: 'utf8' })).streams[0];
const [n, d] = sonda.r_frame_rate.split('/').map(Number);
const qps = n / (d || 1);
const gop = celular ? 4 : 8;
const crf = val('--crf') || (celular ? '24' : '20');
const qpsMax = Number(val('--qps') || 30);

const vf = [];
if (val('--recorte')) vf.push('crop=' + val('--recorte'));
if (a.includes('--retrato')) vf.push('crop=ih*9/16:ih');
// lado maior depois do recorte decide se o clipe está deitado ou em pé
const [rl, ra] = val('--recorte') ? val('--recorte').split(':').map(Number) : a.includes('--retrato') ? [sonda.height * 9 / 16, sonda.height] : [sonda.width, sonda.height];
const lado = Number(val('--lado') || (celular ? 1280 : rl >= ra ? 1920 : 1350));
vf.push(rl >= ra ? `scale='min(${lado},iw)':-2:flags=lanczos` : `scale=-2:'min(${lado},ih)':flags=lanczos`);
if (qps > qpsMax + 0.5) vf.push('fps=' + qpsMax);
vf.push('format=yuv420p');

const args = ['-y', '-hide_banner', '-loglevel', 'error'];
if (val('--de')) args.push('-ss', val('--de'));
if (val('--ate')) args.push('-to', val('--ate'));
args.push('-i', entrada, '-an', '-vf', vf.join(','), '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', crf,
  '-g', String(gop), '-keyint_min', String(gop), '-sc_threshold', '0', '-movflags', '+faststart', saida);
mkdirSync(dirname(saida) || '.', { recursive: true });
execFileSync(FF, args, { stdio: 'inherit' });

const info = JSON.parse(execFileSync(FP, ['-v', 'error', '-show_entries', 'format=duration:stream=width,height', '-of', 'json', saida], { encoding: 'utf8' }));
const mb = statSync(saida).size / 1e6;
const dur = Number(info.format.duration);
const { width, height } = info.streams[0];
console.log(`${saida}  ${width}x${height}  ${dur.toFixed(1)} s  ${mb.toFixed(1)} MB  gop=${gop} crf=${crf}`);
if (mb > (celular ? 3 : 6)) console.log(`aviso: ${mb.toFixed(1)} MB é pesado para ${celular ? 'celular' : 'computador'}; suba o --crf ou encurte o trecho.`);
if (dur > 12) console.log('aviso: mais de 12 s num scrub fica lento sob a mão; corte o trecho que importa.');

if (!a.includes('--sem-poster')) {
  const base = saida.replace(/\.[^.]+$/, '');
  const temWebp = /libwebp/.test(spawnSync(FF, ['-hide_banner', '-encoders'], { encoding: 'utf8' }).stdout);
  const poster = base + (temWebp ? '.webp' : '.jpg');
  execFileSync(FF, ['-y', '-hide_banner', '-loglevel', 'error', '-i', saida, '-frames:v', '1',
    ...(temWebp ? ['-c:v', 'libwebp', '-quality', '82'] : ['-q:v', '3']), poster]);
  console.log(`pôster: ${poster} (1º quadro do arquivo codificado: não troca de imagem quando o vídeo pinta)`);
}
