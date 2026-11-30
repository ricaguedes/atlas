// Recorte via @remotion/video-matting (modnet = pessoa, ben2-base = geral), em Node, sem navegador.
// Rode DENTRO de <projeto>/remotion (precisa dos pacotes de versão exata; matte.py confere e diz o comando).
// uso: node matte_remotion.mjs <entrada.mp4> <saida_fg.webm> [modnet|ben2-base]
import fs from 'node:fs';

const [src, out, model = 'modnet'] = process.argv.slice(2);
const USO = 'uso: node matte_remotion.mjs <entrada.mp4> <saida_fg.webm> [modnet|ben2-base]';
if (src === '--help' || src === '-h') { console.log(USO); process.exit(0); }
if (!src || !out) { console.error(USO); process.exit(1); }
// import dinâmico: --help e erro de uso funcionam sem os pacotes instalados
const {registerMediabunnyServer} = await import('@mediabunny/server');
const {canUseVideoMatting, downloadVideoMattingModel, loadVideoMattingModel, separateVideoLayers, disposeVideoMattingModel} = await import('@remotion/video-matting');
registerMediabunnyServer();
const s = await canUseVideoMatting({model});
if (!s.supported) { console.error('sem suporte neste computador:', JSON.stringify(s)); process.exit(2); }
await downloadVideoMattingModel({model});
const m = await loadVideoMattingModel({model});
const t = Date.now();
const r = await separateVideoLayers({src, model, audio: 'none'});
fs.writeFileSync(out, Buffer.from(await (await r.foreground.getBlob()).arrayBuffer()));
await r.foreground.dispose(); await r.base.dispose(); await disposeVideoMattingModel?.(m);
console.log(`ok ${out} em ${((Date.now() - t) / 1000).toFixed(1)}s (${model})`);
