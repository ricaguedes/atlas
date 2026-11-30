#!/usr/bin/env node
// Abre as rotas de um site em 390 e 1440 px, claro e escuro; salva screenshots; reprova o que quebra.
const AJUDA = `olhar.mjs: prova de tela por script (Playwright + axe-core).

Uso: node olhar.mjs --url <base> [--rotas / /loja /admin] [--saida docs/telas] [--classe-escuro dark]
  --url           site já no ar (ex.: "npm run build && npx vite preview --port 4173"). Obrigatório.
  --rotas         rotas a abrir (padrão: /). Use as de docs/PLANO.md.
  --saida         pasta dos screenshots (padrão: docs/telas): <rota>-<390|1440>-<claro|escuro>.png
  --classe-escuro classe que o site põe no <html> no tema escuro (padrão: só prefers-color-scheme)
Reprova (sai com 1): erro de console ou de página, rota própria com resposta 4xx/5xx, violação axe serious/critical.
Na 1ª vez instala Playwright e axe-core em ~/.cache/estudio/olhar (fora do projeto) e o Chromium, se faltar.
Depois de rodar, olhe as imagens: o script não julga beleza.`;
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { mkdirSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const a = process.argv.slice(2);
if (a.includes('-h') || a.includes('--help')) { console.log(AJUDA); process.exit(0); }
const opt = (n) => { const i = a.indexOf(n); if (i < 0) return []; const v = []; for (let j = i + 1; j < a.length && !a[j].startsWith('--'); j++) v.push(a[j]); return v; };
const base = (opt('--url')[0] || '').replace(/\/$/, '');
if (!base) { console.error('Falta --url. Veja --help.'); process.exit(2); }
const rotas = opt('--rotas').length ? opt('--rotas') : ['/'];
const saida = opt('--saida')[0] || 'docs/telas';
const classeEscuro = opt('--classe-escuro')[0];

const CACHE = join(homedir(), '.cache', 'estudio', 'olhar');
const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
const npx = process.platform === 'win32' ? 'npx.cmd' : 'npx';
const exec = (c, args, cwd) => execFileSync(c, args, { cwd, stdio: ['ignore', 'ignore', 'inherit'], shell: process.platform === 'win32' });
if (!existsSync(join(CACHE, 'node_modules', 'playwright'))) {
  console.log('Instalando Playwright e axe-core em ' + CACHE + ' (só na 1ª vez)...');
  mkdirSync(CACHE, { recursive: true });
  exec(npm, ['init', '-y', '--silent'], CACHE);
  exec(npm, ['install', '--silent', 'playwright', '@axe-core/playwright'], CACHE);
}
const req = createRequire(join(CACHE, 'x.js'));
const { chromium } = req('playwright');
const { AxeBuilder } = req('@axe-core/playwright');

async function abrirNavegador() {
  try { return await chromium.launch(); } catch { /* sem Chromium baixado */ }
  try { return await chromium.launch({ channel: 'chrome' }); } catch { /* sem Chrome instalado */ }
  console.log('Baixando o Chromium (só na 1ª vez)...');
  exec(npx, ['playwright', 'install', 'chromium'], CACHE);
  return chromium.launch();
}

const slug = (r) => (r.replace(/^\/|\/$/g, '').replace(/[^a-zA-Z0-9]+/g, '-') || 'inicio').toLowerCase();
const origem = new URL(base).origin;
const falhas = new Map(); // mensagem -> combinações (largura+tema) em que ocorreu
mkdirSync(saida, { recursive: true });
const nav = await abrirNavegador();

for (const rota of rotas) {
  for (const [largura, altura] of [[390, 844], [1440, 900]]) {
    for (const tema of ['claro', 'escuro']) {
      const erro = (msg) => { const k = `${rota}: ${msg}`; falhas.set(k, [...(falhas.get(k) || []), `${largura} ${tema}`]); };
      const ctx = await nav.newContext({ viewport: { width: largura, height: altura }, colorScheme: tema === 'escuro' ? 'dark' : 'light' });
      const pag = await ctx.newPage();
      pag.on('console', (m) => { if (m.type() === 'error') erro('console: ' + m.text().slice(0, 200)); });
      pag.on('pageerror', (e) => erro('erro de página: ' + String(e.message).slice(0, 200)));
      pag.on('response', (r) => { if (r.status() >= 400 && r.url().startsWith(origem)) erro(`HTTP ${r.status()} em ${r.url().slice(origem.length)}`); });
      try {
        const resp = await pag.goto(base + rota, { waitUntil: 'load', timeout: 30000 });
        if (!resp) erro('sem resposta');
        await pag.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {});
        if (classeEscuro && tema === 'escuro') await pag.evaluate((c) => document.documentElement.classList.add(c), classeEscuro);
        await pag.screenshot({ path: join(saida, `${slug(rota)}-${largura}-${tema}.png`), fullPage: true });
        if (resp && resp.status() >= 400) { await ctx.close(); continue; }
        const { violations } = await new AxeBuilder({ page: pag }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
        for (const v of violations.filter((x) => ['serious', 'critical'].includes(x.impact))) {
          erro(`a11y ${v.impact} ${v.id} (${v.nodes.length}): ${v.help}; ex.: ${v.nodes[0].target.join(' ')}`);
        }
      } catch (e) { erro('rota quebrada: ' + String(e.message).split('\n')[0]); }
      await ctx.close();
    }
  }
}
await nav.close();

console.log(`${rotas.length} rota(s) × 2 larguras × 2 temas. Imagens em ${saida}/`);
if (falhas.size) { console.log('REPROVADO:'); for (const [k, c] of falhas) console.log(`  ✗ ${k}  [${[...new Set(c)].join(', ')}]`); process.exit(1); }
console.log('Aprovado: sem erro de console, sem rota quebrada, sem violação séria de a11y. Agora olhe as imagens.');
