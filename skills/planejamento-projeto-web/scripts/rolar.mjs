#!/usr/bin/env node
// Verificação de site imersivo ROLANDO: amostra cada ato em várias posições, espera o vídeo assentar,
// mede contraste no quadro composto, acha rolagem morta e clipe congelado, e monta a folha de contato.
const AJUDA = `rolar.mjs: prova de site imersivo rolando de verdade (Playwright + Chrome do sistema).

Uso: node rolar.mjs (--pasta <site> | --url <base>) [--saida docs/rolagem] [--so computador,celular,reduzido] [--por-ato 6]
  --pasta    serve a pasta num servidor local próprio (file:// bloqueia o vídeo; não use)
  --url      site já no ar (ex.: npx vite preview --port 4173)
  --saida    pasta dos quadros, folha-<modo>.png e relatorio.json (padrão docs/rolagem)
  --so       modos: computador (1440x900), celular (390x844, toque), reduzido (1440x900, menos movimento);
             compacto (360x640) só se pedir
  --por-ato  posições por ato (padrão 6), da entrada à saída do palco
Lê os atos do motor (window.__rolagem, assets/rolagem.js); sem motor, amostra a página inteira.
Reprova (sai com 1): erro de console/página, arquivo do site com 4xx/5xx, rolagem lateral, rolagem morta (sem
data-silencio), clipe congelado ou que nunca pinta, deixa que nunca chega a 100%, contraste abaixo de 4,5:1
(3:1 em texto grande) no PIOR quadro sob a linha, travessão visível.
Avisa: contador "01 / 06", pista de "role", vídeo baixado em menos movimento, trilho que mal anda.
Não cobre: celular de verdade (decodificador do iPhone, Modo Pouco Consumo, toque). Teste num aparelho.
Olhe as folhas: o script prova que funciona, não que está bonito.`;
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { mkdirSync, existsSync, writeFileSync, readFileSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { homedir } from 'node:os';
import { join, extname, resolve } from 'node:path';

const a = process.argv.slice(2);
if (a.includes('-h') || a.includes('--help')) { console.log(AJUDA); process.exit(0); }
const val = (n, d) => { const i = a.indexOf(n); return i >= 0 && a[i + 1] ? a[i + 1] : d; };
const pasta = val('--pasta');
let base = (val('--url') || '').replace(/\/$/, '');
if (!pasta && !base) { console.error('Falta --pasta ou --url. Veja --help.'); process.exit(2); }
const saida = val('--saida', 'docs/rolagem');
const modos = val('--so', 'computador,celular,reduzido').split(',');
const POR_ATO = Math.max(3, Number(val('--por-ato', 6)));
const MODOS = {
  computador: { viewport: { width: 1440, height: 900 } },
  celular: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true },
  reduzido: { viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' },
  compacto: { viewport: { width: 360, height: 640 }, isMobile: true, hasTouch: true },
};

// Playwright no cache do estúdio (o mesmo do olhar.mjs), fora do projeto
const CACHE = join(homedir(), '.cache', 'estudio', 'olhar');
const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
if (!existsSync(join(CACHE, 'node_modules', 'playwright'))) {
  console.log('Instalando Playwright em ' + CACHE + ' (só na 1ª vez)...');
  mkdirSync(CACHE, { recursive: true });
  execFileSync(npm, ['init', '-y', '--silent'], { cwd: CACHE, stdio: 'ignore', shell: process.platform === 'win32' });
  execFileSync(npm, ['install', '--silent', 'playwright', '@axe-core/playwright'], { cwd: CACHE, stdio: 'inherit', shell: process.platform === 'win32' });
}
const { chromium } = createRequire(join(CACHE, 'x.js'))('playwright');

// servidor estático mínimo (sem dependência)
const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.avif': 'image/avif',
  '.mp4': 'video/mp4', '.webm': 'video/webm', '.woff2': 'font/woff2', '.ico': 'image/x-icon', '.glb': 'model/gltf-binary' };
let servidor;
if (pasta) {
  const raiz = resolve(pasta);
  servidor = createServer((req, res) => {
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    let f = resolve(join(raiz, p));
    if (!f.startsWith(raiz)) { res.writeHead(403).end(); return; }
    if (existsSync(f) && statSync(f).isDirectory()) f = join(f, 'index.html');
    if (!existsSync(f)) { res.writeHead(404).end('404'); return; }
    res.writeHead(200, { 'content-type': TIPOS[extname(f).toLowerCase()] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(readFileSync(f));
  });
  await new Promise((ok) => servidor.listen(0, '127.0.0.1', ok));
  base = 'http://127.0.0.1:' + servidor.address().port;
}

async function abrir() {
  try { return { nav: await chromium.launch({ channel: 'chrome' }), h264: true }; } catch { /* sem Chrome instalado */ }
  console.log('AVISO: sem Google Chrome; o Chromium do Playwright não decodifica H.264 e os vídeos não vão pintar.');
  return { nav: await chromium.launch(), h264: false };
}

// ---- rodam DENTRO da página ----
function lerAtos() {
  const r = window.__rolagem;
  const vh = innerHeight, maxY = Math.max(0, document.documentElement.scrollHeight - vh);
  const nome = (el, i) => el.dataset.capitulo || el.id || (el.className && String(el.className).split(' ')[0]) || 'ato' + (i + 1);
  if (!r) return { vh, maxY, atos: [{ nome: 'pagina', tipo: 'fluxo', topo: 0, altura: maxY + vh, silencio: false }] };
  r.ler();
  return { vh, maxY, atos: r.atos.map((a, i) => ({ nome: nome(a.el, i), tipo: a.tipo, topo: a.topo, altura: a.altura,
    silencio: a.el.hasAttribute('data-silencio'), trilhoSobra: a.trilho ? a.sobra : null })) };
}
function estado() {
  const r = window.__rolagem, vh = innerHeight;
  const visivel = (el) => { const b = el.getBoundingClientRect(); return b.bottom > 0 && b.top < vh && b.width > 0; };
  const clipes = r ? r.clipes.map((c, i) => ({ i, visivel: visivel(c.el), pronto: c.pronto, pintado: c.pintado, t: c.el.currentTime, alvo: c.alvo,
    assentou: !c.pronto || (Math.abs(c.alvo - c.atual) < 0.003 && !c.el.seeking), temSrc: !!c.el.getAttribute('src') })) : [];
  const deixas = [...document.querySelectorAll('[data-deixa]')].map((el, i) => ({ i, o: Number(getComputedStyle(el).opacity), txt: el.textContent.trim().slice(0, 50) }));
  return { clipes, deixas, lateral: document.documentElement.scrollWidth > innerWidth + 1 };
}
function marcarTexto(grupo) { // grupo: 'conteudo' ou 'fixo' (folio, barra): medidos em capturas separadas
  const vh = innerHeight, vw = innerWidth, itens = [];
  const opac = (el) => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || cs.display === 'none') return 0; o *= Number(cs.opacity); } return o; };
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const vistos = new Set();
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (!el || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName)) continue;
    let fixo = false; for (let e = el; e; e = e.parentElement) if (getComputedStyle(e).position === 'fixed') { fixo = true; break; }
    if (fixo !== (grupo === 'fixo')) continue;
    const eb = el.getBoundingClientRect();
    if (eb.width < 3 || eb.height < 3) continue; // texto só para leitor de tela
    const rg = document.createRange(); rg.selectNodeContents(n);
    const b = rg.getBoundingClientRect();
    const x0 = Math.max(0, b.left), y0 = Math.max(0, b.top), x1 = Math.min(vw, b.right), y1 = Math.min(vh, b.bottom);
    if (x1 - x0 < 4 || y1 - y0 < 4) continue;
    const o = opac(el);
    const cs = getComputedStyle(el);
    const px = parseFloat(cs.fontSize), peso = Number(cs.fontWeight) || 400;
    const chave = (el.closest('[data-deixa]') ? 'deixa:' : '') + n.textContent.trim().replace(/\s+/g, ' ').slice(0, 48);
    if (vistos.has(chave)) continue; vistos.add(chave);
    el.setAttribute('data-rolar-txt', '');
    let fundoCss = null; // cor de fundo opaca mais próxima: pega texto da mesma cor do fundo mesmo quando a letra não aparece na captura
    for (let e = el; e && !fundoCss; e = e.parentElement) { const bg = getComputedStyle(e).backgroundColor.match(/[\d.]+/g); if (bg && (bg.length < 4 || Number(bg[3]) > 0.9)) fundoCss = bg.slice(0, 3).map(Number); }
    itens.push({ chave, cor: cs.color, fundoCss, o, grande: px >= 24 || (px >= 18.66 && peso >= 700), caixa: [x0, y0, x1, y1].map(Math.round) });
  }
  const st = document.createElement('style'); st.id = 'rolar-oculta';
  st.textContent = '[data-rolar-txt],[data-rolar-txt] *{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;transition:none!important;text-decoration-color:transparent!important}';
  document.head.appendChild(st);
  return itens;
}
function desmarcarTexto() {
  document.getElementById('rolar-oculta')?.remove();
  document.querySelectorAll('[data-rolar-txt]').forEach((e) => e.removeAttribute('data-rolar-txt'));
}

// ---- rodam na página de ANÁLISE (decodifica imagem sem dependência) ----
// Fundo medido EMBAIXO de cada pixel que a letra pinta (quadro com texto × sem texto).
// Assim o que está NA FRENTE do texto (sujeito recortado, folio fixo, borda do palco) não conta como fundo.
async function analisar({ fundo, texto, itens }) {
  const abre = async (b64) => { const i = new Image(); i.src = 'data:image/png;base64,' + b64; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0); return g; };
  const [gf, gt] = [await abre(fundo), await abre(texto)];
  const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const lum = (r, gg, b) => 0.2126 * lin(r) + 0.7152 * lin(gg) + 0.0722 * lin(b);
  return itens.map((it) => {
    const [x0, y0, x1, y1] = it.caixa, w = x1 - x0, h = y1 - y0;
    const f = gf.getImageData(x0, y0, w, h).data, t = gt.getImageData(x0, y0, w, h).data;
    const c = it.cor.match(/[\d.]+/g).map(Number);
    const dist = (d, j) => Math.abs(d[j] - c[0]) + Math.abs(d[j + 1] - c[1]) + Math.abs(d[j + 2] - c[2]);
    const marca = new Uint8Array(w * h); // pixel que ESTA letra pintou: mudou ao esconder e ficou mais longe da cor dela
    for (let k = 0; k < w * h; k++) { const j = k * 4; if (Math.abs(f[j] - t[j]) + Math.abs(f[j + 1] - t[j + 1]) + Math.abs(f[j + 2] - t[j + 2]) > 24 && dist(t, j) < dist(f, j)) marca[k] = 1; }
    let n = 0; for (let k = 0; k < w * h; k++) n += marca[k];
    const lt = lum(c[0], c[1], c[2]);
    const ls = [];
    const usa = n >= w * h * 0.005;
    const passo = Math.max(1, Math.floor(Math.sqrt((usa ? n : w * h) / 4000)));
    for (let y = 0; y < h; y += passo) for (let x = 0; x < w; x += passo) { const k = y * w + x; if (!usa || marca[k]) { const j = k * 4; ls.push(lum(f[j], f[j + 1], f[j + 2])); } }
    const raz = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    if (!usa) { // letra coberta, cortada ou da cor do fundo: decide pela cor de fundo do CSS
      const r = it.fundoCss ? raz(lt, lum(...it.fundoCss)) : 99;
      return r < 1.5 ? { chave: it.chave, razao: Math.round(r * 100) / 100, grande: it.grande, por: 'css' } : null;
    }
    const rs = ls.map((v) => raz(lt, v)).sort((p, q) => p - q); // pior = fundo mais parecido com a tinta, claro ou escuro
    const pior = rs[Math.floor(rs.length * 0.02)];
    return { chave: it.chave, razao: Math.round(pior * 100) / 100, grande: it.grande, por: 'letra', px: n };
  }).filter(Boolean);
}
async function diferenca({ a, b }) {
  const carrega = async (s) => { const i = new Image(); i.src = 'data:image/jpeg;base64,' + s; await i.decode(); const c = document.createElement('canvas'); c.width = 160; c.height = Math.round(160 * i.height / i.width); const g = c.getContext('2d'); g.drawImage(i, 0, 0, c.width, c.height); return g.getImageData(0, 0, c.width, c.height).data; };
  const [p, q] = [await carrega(a), await carrega(b)];
  let s = 0; for (let k = 0; k < p.length; k += 4) s += Math.abs(p[k] - q[k]) + Math.abs(p[k + 1] - q[k + 1]) + Math.abs(p[k + 2] - q[k + 2]);
  return s / (p.length * 0.75 * 255);
}

// ---- principal ----
mkdirSync(saida, { recursive: true });
const { nav, h264 } = await abrir();
const analise = await (await nav.newContext({ viewport: { width: 1600, height: 900 } })).newPage();
const erros = new Set(), avisos = new Set(), relatorio = { base, h264, modos: {} };
const origem = new URL(base).origin;

for (const modo of modos) {
  if (!MODOS[modo]) { console.error('modo desconhecido: ' + modo); process.exit(2); }
  const dir = join(saida, modo); mkdirSync(dir, { recursive: true });
  const erro = (m) => erros.add(`[${modo}] ${m}`), aviso = (m) => avisos.add(`[${modo}] ${m}`);
  const ctx = await nav.newContext({ ...MODOS[modo], deviceScaleFactor: 1 });
  await ctx.addInitScript(() => { Element.prototype.requestPointerLock = () => {}; Element.prototype.setPointerCapture = () => {}; });
  const pag = await ctx.newPage();
  pag.on('console', (m) => { if (m.type() === 'error') erro('console: ' + m.text().slice(0, 140) + (m.location().url ? ' (' + m.location().url.replace(origem, '') + ')' : '')); });
  pag.on('pageerror', (e) => erro('erro de página: ' + String(e.message).slice(0, 160)));
  pag.on('response', (r) => { if (r.status() >= 400 && r.url().startsWith(origem)) erro(`HTTP ${r.status()} em ${r.url().slice(origem.length)}`); });
  await pag.goto(base + '/', { waitUntil: 'load', timeout: 30000 });
  await pag.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
  await pag.evaluate(() => document.fonts && document.fonts.ready);
  await pag.waitForTimeout(300);

  const texto = await pag.evaluate(() => document.body.innerText);
  if (/—/.test(texto)) erro('travessão (—) visível: troque por ponto, vírgula, dois-pontos ou parênteses');
  if (/\b0?\d\s*\/\s*0?\d\b/.test(texto)) aviso('parece contador de seção ("01 / 06"): sequência não é informação aqui');
  if (/\b(role|rolar|deslize|scroll)\b/i.test(texto)) aviso('pista de rolagem no texto ("role", "scroll"): quem está no topo já sabe rolar');
  const tudo = await pag.evaluate(() => [...document.querySelectorAll('body *')].filter((e) => { const s = getComputedStyle(e); return s.transitionProperty.split(',').some((x) => x.trim() === 'all') && s.transitionDuration.split(',').some((d) => parseFloat(d) > 0); }).length);
  if (tudo) aviso(`${tudo} elemento(s) com transition: all (anime só transform e opacity)`);

  const info = await pag.evaluate(lerAtos);
  const pos = [];
  info.atos.forEach((at, ia) => {
    const ini = Math.max(0, at.topo - info.vh), fim = Math.min(info.maxY, at.topo + at.altura);
    const ys = [];
    if (at.tipo === 'fluxo' || at.altura <= info.vh * 1.05) for (let k = 0; k < POR_ATO; k++) ys.push(ini + ((fim - ini) * k) / (POR_ATO - 1));
    else { // entrada, POR_ATO pontos no trecho grudado (p = 0..1), saída
      ys.push(at.topo - info.vh / 2);
      for (let k = 0; k < POR_ATO; k++) ys.push(at.topo + ((at.altura - info.vh) * k) / (POR_ATO - 1));
      ys.push(at.topo + at.altura - info.vh / 2);
    }
    [...new Set(ys.map((y) => Math.round(Math.min(info.maxY, Math.max(0, y)))))].forEach((y, k) => pos.push({ ato: ia, k, y }));
    if (at.trilhoSobra !== null && at.trilhoSobra < info.vh * 0.5 && modo !== 'reduzido') aviso(`trilho "${at.nome}" sobra só ${Math.round(at.trilhoSobra)}px: anda quase nada (mais itens, ou título e fecho dentro do trilho)`);
  });

  const maxO = new Map();
  for (let y = 0; y <= info.maxY + info.vh / 8; y += info.vh / 8) { // varredura sem foto: pico real de cada deixa
    await pag.evaluate((yy) => window.scrollTo(0, yy), Math.min(y, info.maxY));
    await pag.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
    for (const d of (await pag.evaluate(estado)).deixas) if (!maxO.has(d.i) || d.o > maxO.get(d.i).o) maxO.set(d.i, d);
  }
  const quadros = [], pior = new Map(), mortos = [], congelados = [], meios = [], naoPintou = new Set();
  let ant = null;
  for (const [n, p] of pos.entries()) {
    await pag.evaluate((y) => window.scrollTo(0, y), p.y);
    for (const t0 = Date.now(); Date.now() - t0 < 6000;) {
      const e = await pag.evaluate(estado);
      if (modo === 'reduzido' || !e.clipes.some((c) => c.visivel && (!c.pronto || !c.assentou))) break;
      await pag.waitForTimeout(80);
    }
    await pag.waitForTimeout(140);
    const est = await pag.evaluate(estado);
    const jpg = await pag.screenshot({ type: 'jpeg', quality: 72 });
    const arq = `${String(n).padStart(2, '0')}-a${p.ato + 1}-${p.k + 1}.jpg`;
    writeFileSync(join(dir, arq), jpg);
    const comTexto = (await pag.screenshot({ type: 'png' })).toString('base64');
    const res = [];
    for (const grupo of ['conteudo', 'fixo']) {
      const itens = await pag.evaluate(marcarTexto, grupo);
      const fundo = (await pag.screenshot({ type: 'png' })).toString('base64');
      await pag.evaluate(desmarcarTexto);
      const legiveis = itens.filter((i) => i.o >= 0.85);
      if (itens.some((i) => i.o > 0.15 && i.o < 0.85) && !meios.includes(arq)) meios.push(arq);
      if (legiveis.length) res.push(...(await analise.evaluate(analisar, { fundo, texto: comTexto, itens: legiveis })));
    }
    for (const r of res) if (!pior.has(r.chave) || r.razao < pior.get(r.chave).razao) pior.set(r.chave, { ...r, arq });
    if (est.lateral) erro(`rolagem lateral (conteúdo mais largo que a tela) em ${modo}/${arq}`);
    const at = info.atos[p.ato];
    if (ant && ant.ato === p.ato && p.y !== ant.y) {
      const dif = await analise.evaluate(diferenca, { a: ant.jpg.toString('base64'), b: jpg.toString('base64') });
      if (dif < 0.002 && !at.silencio) mortos.push(`${at.nome}: ${ant.arq} → ${arq}`);
      if (modo !== 'reduzido') for (const c of est.clipes) { const c0 = ant.est.clipes[c.i]; if (c.visivel && c0 && c0.visivel && c.pintado && Math.abs(c.alvo - c0.alvo) > 0.01 && Math.abs(c.t - c0.t) < 0.01) congelados.push(`${at.nome}: ${ant.arq} → ${arq} (t=${c.t.toFixed(2)} s)`); }
    }
    for (const c of est.clipes) { if (modo !== 'reduzido' && c.visivel && !c.pintado) naoPintou.add(`${at.nome} (${arq})`); if (modo === 'reduzido' && c.temSrc) aviso('vídeo carregado em menos movimento: o pôster devia bastar'); }
    quadros.push({ ...p, arq, jpg, nome: at.nome });
    ant = { ...p, arq, jpg, est };
  }

  for (const d of maxO.values()) if (d.o < 0.98) erro(`deixa "${d.txt}" nunca chega a 100% (máx. ${d.o.toFixed(2)}): alargue a janela ou encurte as rampas`);
  const contraste = [...pior.values()].sort((p, q) => p.razao - q.razao);
  for (const c of contraste) if (c.razao < (c.grande ? 3 : 4.5)) erro(`contraste ${c.razao}:1 em "${c.chave}" (pior quadro: ${modo}/${c.arq}); scrim só onde está o texto, ou mova o texto`);
  if (mortos.length) (modo === 'reduzido' ? aviso : erro)(`rolagem morta (a mão gira e nada muda; marque data-silencio se for de propósito${modo === 'reduzido' ? '; com menos movimento, encurte com data-vh-reduzido' : ''}): ${mortos.slice(0, 4).join('; ')}`);
  if (congelados.length) erro(`clipe congelado com o palco na tela: ${congelados.slice(0, 4).join('; ')}`);
  if (naoPintou.size) (h264 ? erro : aviso)(`vídeo visível que nunca pintou (ficou no pôster): ${[...naoPintou].slice(0, 3).join('; ')}`);
  if (meios.length) aviso(`texto a meio caminho (opacidade entre 0,15 e 0,85) em ${meios.length} quadro(s), ex.: ${meios.slice(0, 3).join(', ')}; se aparecer fantasma na folha, encurte a rampa de saída`);

  // folha de contato: uma linha por ato, na ordem da rolagem
  const larg = modo === 'celular' ? 130 : 250;
  const linhas = info.atos.map((at, ia) => `<div class="l"><b>${ia + 1} · ${at.nome}${at.silencio ? ' (silêncio)' : ''}</b>` +
    quadros.filter((q) => q.ato === ia).map((q) => `<figure><img src="data:image/jpeg;base64,${q.jpg.toString('base64')}"><figcaption>${q.arq} · y=${q.y}</figcaption></figure>`).join('') + '</div>').join('');
  const folha = await (await nav.newContext({ viewport: { width: 200 + POR_ATO * (larg + 10), height: 600 } })).newPage();
  await folha.setContent(`<style>body{margin:0;padding:12px;background:#111;color:#ddd;font:12px system-ui}.l{display:flex;gap:10px;align-items:flex-start;margin-bottom:12px}
    .l b{width:170px;flex:none;font-size:13px}figure{margin:0;width:${larg}px}img{width:100%;display:block}figcaption{opacity:.7;margin-top:3px}</style>${linhas}`);
  const arqFolha = join(saida, `folha-${modo}.png`);
  await folha.screenshot({ path: arqFolha, fullPage: true });
  await folha.context().close();
  relatorio.modos[modo] = { quadros: quadros.length, atos: info.atos, folha: arqFolha, contraste: contraste.slice(0, 12) };
  console.log(`${modo}: ${info.atos.length} ato(s), ${quadros.length} quadros, folha ${arqFolha}; pior contraste ${contraste[0] ? contraste[0].razao + ':1 em "' + contraste[0].chave + '"' : 'sem texto medido'}`);
  await ctx.close();
}
await nav.close();
if (servidor) servidor.close();

relatorio.erros = [...erros]; relatorio.avisos = [...avisos];
writeFileSync(join(saida, 'relatorio.json'), JSON.stringify(relatorio, null, 2));
for (const m of avisos) console.log('  ! ' + m);
console.log('NÃO coberto: celular de verdade (decodificador de vídeo do iPhone, Modo Pouco Consumo, toque). Abra no aparelho (vite --host) antes de dizer que funciona no celular.');
if (erros.size) { console.log('REPROVADO:'); for (const m of erros) console.log('  ✗ ' + m); process.exit(1); }
console.log('Aprovado nas checagens automáticas. Agora OLHE as folhas de contato (composição, pico, final que resolve).');
