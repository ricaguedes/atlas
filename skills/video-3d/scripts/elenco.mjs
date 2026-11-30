#!/usr/bin/env node
// elenco.mjs — baixa, inspeciona e registra personagens GLB/VRM no projeto de vídeo.
// Sem dependências (só Node >= 18): lê o JSON do GLB direto. Veja --help.
import fs from 'node:fs';
import path from 'node:path';

const AJUDA = `elenco.mjs — personagens 3D com licença clara para o projeto de vídeo

Uso (rode de qualquer pasta; --projeto aponta a raiz do projeto, padrão: pasta atual):
  node elenco.mjs catalogo                         lista fontes baixáveis (URL estável + licença)
  node elenco.mjs baixar <fonte> [--id ana]        baixa para elenco/modelos/, inspeciona e registra
  node elenco.mjs inspecionar <arquivo.glb|vrm>    mostra clipes, morph targets, ossos, licença VRM
  node elenco.mjs registrar <arquivo> --id ana     grava em elenco/elenco.json e <projeto>/licencas.md (sem --licenca vale a linha do acervo)
Opções:
  --projeto <dir>     raiz do projeto (contém elenco/, plano/, audio/)
  --id <id>           id do personagem (o mesmo do roteiro.json)
  --mapa k=v,k=v      ação do shotlist = clipe do modelo (substitui o automático)
  --licenca "<txt>"   licença (obrigatória em arquivo próprio, exceto se o acervo já gravou a linha; o catálogo traz a sua)
  --fonte <url>       URL de origem (vai em licencas.md)
  --boca-alvo <nome>  morph ou osso da boca (campo boca_alvo do elenco.json; vale antes da busca automática)
  --json              inspecionar: saída em JSON
  --simular           baixar: só mostra o que faria
`;

const CATALOGO = {
  'robot-expressive': {
    url: 'https://threejs.org/examples/models/gltf/RobotExpressive/RobotExpressive.glb',
    formato: 'glb', licenca: 'CC0 — https://threejs.org/examples/models/gltf/RobotExpressive/',
    nota: 'Robô cartoon, 14 clipes, 3 morphs de expressão (sem boca visível: use boca=mandibula/escala).',
  },
  'seed-san': {
    url: 'https://raw.githubusercontent.com/vrm-c/vrm-specification/master/samples/Seed-san/vrm/Seed-san.vrm',
    formato: 'vrm', licenca: 'VRM Public License 1.0 — https://vrm.dev/en/licenses/1.0/ (uso comercial permitido; crédito obrigatório: "Seed-san, VirtualCast, Inc.")',
    nota: 'Humanoide anime com expressões aa/ih/ou/ee/oh. VRM não traz clipes: pose procedural ou .vrma.',
  },
  'vrm-twist': {
    url: 'https://raw.githubusercontent.com/vrm-c/vrm-specification/master/samples/VRM1_Constraint_Twist_Sample/vrm/VRM1_Constraint_Twist_Sample.vrm',
    formato: 'vrm', licenca: 'VRM Public License 1.0 — https://vrm.dev/licenses/1.0/ (pixiv Inc.; uso comercial permitido, crédito não exigido)',
    nota: 'Humanoide VRM1 simples (melhor que seed-san para teste): expressões aa/ih/ou/ee/oh, LookAt, sem acessórios soltos.',
  },
};

// ---------- leitura de GLB ----------
function lerGLB(arq) {
  const b = fs.readFileSync(arq);
  if (b.toString('utf8', 0, 4) !== 'glTF') throw new Error('não é GLB/VRM binário: ' + arq);
  let off = 12, json = null;
  while (off < b.length) {
    const len = b.readUInt32LE(off), tipo = b.readUInt32LE(off + 4);
    if (tipo === 0x4e4f534a) { json = JSON.parse(b.toString('utf8', off + 8, off + 8 + len)); break; }
    off += 8 + len;
  }
  if (!json) throw new Error('GLB sem chunk JSON');
  return { json, bytes: b.length };
}

function inspecionar(arq) {
  const { json: g, bytes } = lerGLB(arq);
  const ext = g.extensions || {};
  const vrm1 = ext.VRMC_vrm, vrm0 = ext.VRM;
  const clipes = (g.animations || []).map((a, i) => {
    let dur = 0;
    for (const s of a.samplers || []) { const mx = g.accessors?.[s.input]?.max?.[0]; if (mx > dur) dur = mx; }
    return { nome: a.name || `anim_${i}`, duracao_s: +dur.toFixed(2), canais: (a.channels || []).length };
  });
  const morphs = [];
  (g.meshes || []).forEach((m) => {
    const nomes = m.extras?.targetNames || m.primitives?.find((p) => p.extras?.targetNames)?.extras?.targetNames;
    const n = m.primitives?.[0]?.targets?.length || 0;
    if (n) morphs.push({ malha: m.name, alvos: nomes || Array.from({ length: n }, (_, i) => `target_${i}`) });
  });
  const nos = (g.nodes || []).map((n) => n.name || '').filter(Boolean);
  const acha = (re) => nos.filter((n) => re.test(n));
  const ossos = {
    mandibula: acha(/jaw|mandib|chin/i), cabeca: acha(/(^|[^a-z])head($|[^a-z])|cabe/i),
    pescoco: acha(/neck|pescoc/i), olhos: acha(/eye(?!brow|lid|lash)|olho/i),
  };
  const out = {
    arquivo: path.basename(arq), tamanho_mb: +(bytes / 1048576).toFixed(2),
    formato: vrm1 ? 'vrm' : vrm0 ? 'vrm' : 'glb', vrm: vrm1 ? '1.0' : vrm0 ? '0.x' : null,
    nos: nos.length, malhas: (g.meshes || []).length, skins: (g.skins || []).length,
    clipes, morphs, ossos,
  };
  if (vrm1) {
    const m = vrm1.meta || {};
    out.vrm_meta = { nome: m.name, autores: m.authors, licenca: m.licenseUrl, usoComercial: m.commercialUsage,
      usoPessoaViolencia: m.allowExcessivelyViolentUsage, redistribuicao: m.allowRedistribution, modificacao: m.modification, credito: m.creditNotation };
    out.vrm_expressoes = Object.keys(vrm1.expressions?.preset || {}).concat(Object.keys(vrm1.expressions?.custom || {}));
  } else if (vrm0) {
    const m = vrm0.meta || {};
    out.vrm_meta = { nome: m.title, autores: m.author, licenca: m.licenseName, usoComercial: m.commercialUssageName, otherLicenseUrl: m.otherLicenseUrl };
    out.vrm_expressoes = (vrm0.blendShapeMaster?.blendShapeGroups || []).map((x) => x.presetName + (x.name ? `:${x.name}` : ''));
  }
  const todos = morphs.flatMap((m) => m.alvos);
  const temVisema = /^(aa|ih|ou|ee|oh|viseme|mouth|jawopen|a$|i$|u$|e$|o$)/i;
  out.boca_sugerida = out.vrm_expressoes?.some((e) => /^(aa|a)\b/i.test(e)) || todos.some((n) => temVisema.test(n))
    ? 'morph' : ossos.mandibula.length ? 'mandibula' : 'nenhuma';
  return out;
}

// ---------- mapa automático ação do shotlist -> clipe ----------
const PADROES = {
  parado: /^(idle|standing|stand|breath|neutral|parado)/i,
  falar: /^(talk|speak|speaking|fala|conversation)/i,
  acenar: /^(wave|hello|greet|acen)/i,
  andar: /^(walk|andar)/i,
  correr: /^(run|correr|sprint)/i,
  dancar: /^(dance|danca|dançar)/i,
  pular: /^(jump|pular)/i,
  concordar: /^(yes|nod|agree|concord)/i,
  negar: /^(no$|shake|negar|disagree)/i,
  apontar: /^(point|apontar)/i,
  joinha: /^(thumbs|joinha|like)/i,
  sentar: /^(sit)/i,
};
function mapaAutomatico(clipes) {
  const m = {};
  for (const [acao, re] of Object.entries(PADROES)) {
    const c = clipes.find((x) => re.test(x.nome.split(/[|/]/).pop().trim()));
    if (c) m[acao] = c.nome;
  }
  if (!m.parado && clipes[0]) m.parado = clipes[0].nome;
  return m;
}

// ---------- registro ----------
function opt(args, nome) { const i = args.indexOf('--' + nome); return i >= 0 ? args[i + 1] : undefined; }
function raiz(args) { return path.resolve(opt(args, 'projeto') || '.'); }
function lerJSON(arq, padrao) { try { return JSON.parse(fs.readFileSync(arq, 'utf8')); } catch { return padrao; } }

function registrar(arq, args, extra = {}) {
  const proj = raiz(args);
  const id = opt(args, 'id') || extra.id || path.basename(arq).replace(/\.[^.]+$/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-');
  const rel = path.relative(proj, path.resolve(arq));
  if (rel.startsWith('..')) throw new Error(`arquivo fora do projeto (${proj}); copie para elenco/modelos/ antes`);
  const info = inspecionar(arq);
  const arqLic = path.join(proj, 'licencas.md');
  const relPosix = rel.split(path.sep).join('/');
  const linhaRe = new RegExp(`^- ${relPosix.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}:.*$`, 'm');
  const licencasMd = fs.existsSync(arqLic) ? fs.readFileSync(arqLic, 'utf8') : '';
  const licenca = opt(args, 'licenca') || extra.licenca;
  // sem --licenca vale a linha que o `acervo` (ou um registro anterior) já gravou; ela nunca é sobrescrita
  if (!licenca && !linhaRe.test(licencasMd)) throw new Error('informe --licenca "<tipo — url>" (sem licença clara o modelo não entra no elenco; arquivo baixado pelo acervo já traz a linha em licencas.md)');
  const fonte = opt(args, 'fonte') || extra.url || '';
  let mapa = mapaAutomatico(info.clipes);
  const mm = opt(args, 'mapa');
  if (mm) for (const kv of mm.split(',')) { const [k, v] = kv.split('='); if (k && v) mapa[k.trim()] = v.trim(); }
  const badClip = Object.values(mapa).filter((v) => !info.clipes.some((c) => c.nome === v));
  if (badClip.length) throw new Error('clipe inexistente no modelo: ' + badClip.join(', '));
  const arqElenco = path.join(proj, 'elenco', 'elenco.json');
  const el = lerJSON(arqElenco, { personagens: [] });
  const alvo = opt(args, 'boca-alvo');
  const refRel = `elenco/referencias/${id}.png`; // só entra se o arquivo existe (a rota código não tem folha; a video-ia grava a sua)
  const reg = { id, formato: info.formato, modelo: relPosix, ...(fs.existsSync(path.join(proj, refRel)) ? { referencia: refRel } : {}),
    animacoes: mapa, boca: info.boca_sugerida, ...(alvo ? { boca_alvo: alvo } : {}) };
  const i = el.personagens.findIndex((p) => p.id === id);
  if (i >= 0) el.personagens[i] = { ...el.personagens[i], ...reg }; else el.personagens.push(reg);
  fs.mkdirSync(path.dirname(arqElenco), { recursive: true });
  fs.writeFileSync(arqElenco, JSON.stringify(el, null, 2) + '\n');
  // contrato: licencas.md na RAIZ do projeto, uma linha por arquivo: "- <caminho>: <licença> — <url>"
  let md = licencasMd || '# Licenças\n\n';
  const vm = info.vrm_meta ? ` (meta VRM: comercial=${info.vrm_meta.usoComercial}, crédito=${info.vrm_meta.credito}, autores=${[].concat(info.vrm_meta.autores || []).join('/')})` : '';
  const linha = `- ${reg.modelo}: ${licenca}${fonte && !licenca.includes(fonte) ? ` — ${fonte}` : ''}${vm}`;
  if (licenca) md = linhaRe.test(md) ? md.replace(linhaRe, linha) : md.trimEnd() + '\n' + linha + '\n';
  fs.writeFileSync(arqLic, md);
  console.log(`registrado: ${id} (${info.formato}, boca=${reg.boca}) em elenco/elenco.json e licencas.md (raiz)`);
  console.log('animacoes:', JSON.stringify(mapa));
  return reg;
}

async function baixar(fonte, args) {
  const c = CATALOGO[fonte];
  if (!c) throw new Error(`fonte desconhecida: ${fonte}. Use: ${Object.keys(CATALOGO).join(', ')}`);
  const proj = raiz(args);
  const id = opt(args, 'id') || fonte;
  const destino = path.join(proj, 'elenco', 'modelos', `${id}.${c.formato}`);
  console.log(`${c.url}\n -> ${destino}\n ${c.nota}`);
  if (args.includes('--simular')) return;
  fs.mkdirSync(path.dirname(destino), { recursive: true });
  if (!fs.existsSync(destino)) {
    const r = await fetch(c.url, { redirect: 'follow' });
    if (!r.ok) throw new Error(`download falhou: HTTP ${r.status}`);
    fs.writeFileSync(destino, Buffer.from(await r.arrayBuffer()));
  } else console.log('já existe, não baixa de novo');
  registrar(destino, args, { id, licenca: c.licenca, url: c.url });
}

function mostrar(info) {
  console.log(`${info.arquivo}  ${info.formato}${info.vrm ? ' ' + info.vrm : ''}  ${info.tamanho_mb} MB  nós=${info.nos} malhas=${info.malhas} skins=${info.skins}`);
  console.log(`clipes (${info.clipes.length}):`, info.clipes.map((c) => `${c.nome} ${c.duracao_s}s`).join(', ') || '—');
  for (const m of info.morphs) console.log(`morphs [${m.malha}]:`, m.alvos.join(', '));
  if (!info.morphs.length) console.log('morphs: —');
  console.log('ossos: mandíbula=%s cabeça=%s pescoço=%s olhos=%s', ...['mandibula', 'cabeca', 'pescoco', 'olhos'].map((k) => info.ossos[k].slice(0, 4).join('|') || '—'));
  if (info.vrm_meta) console.log('VRM meta:', JSON.stringify(info.vrm_meta), '\nVRM expressões:', info.vrm_expressoes.join(', '));
  console.log('boca sugerida:', info.boca_sugerida, '| mapa de ações sugerido:', JSON.stringify(mapaAutomatico(info.clipes)));
}

const [cmd, alvo, ...resto] = process.argv.slice(2);
try {
  if (!cmd || cmd === '--help' || cmd === '-h') console.log(AJUDA);
  else if (cmd === 'catalogo') for (const [k, v] of Object.entries(CATALOGO)) console.log(`${k}\t${v.formato}\t${v.licenca}\n\t${v.url}\n\t${v.nota}`);
  else if (cmd === 'baixar') await baixar(alvo, resto);
  else if (cmd === 'inspecionar') { const i = inspecionar(alvo); resto.includes('--json') ? console.log(JSON.stringify(i, null, 2)) : mostrar(i); }
  else if (cmd === 'registrar') registrar(alvo, resto);
  else { console.error('comando desconhecido: ' + cmd + '\n' + AJUDA); process.exit(2); }
} catch (e) { console.error('erro: ' + e.message); process.exit(1); }
