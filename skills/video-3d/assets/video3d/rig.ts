// Pose de um personagem como FUNÇÃO PURA do frame: nada acumula entre frames (stills em qualquer ordem).
import * as THREE from 'three';
import { random } from 'remotion';
import { Modelo, lerModelo } from './carregar';
import { ALTURA, ElencoPersonagem, Marcas, QuadroVisema } from './tipos';
import { ATRASO_ESQ, aplicarPoseVrm, gestoCabeca } from './poseVrm';
import { ABERTURA, OCULUS15, PARA_VRM, aberturaTotal, pesoPiscar, pesosVisema } from './visemas';

const LOOPS = new Set(['parado', 'falar', 'andar', 'correr', 'dancar', 'dançar']);
// Expressões com peso MODERADO: a maioria fecha ou estreita os olhos (happy = olhos de alegria); 0,3 a 0,6 mantém o olhar aberto.
const EXPR_VRM: Record<string, [string, number][]> = {
  feliz: [['relaxed', 0.6]], triste: [['sad', 0.5]], bravo: [['angry', 0.4]], surpreso: [['surprised', 0.5]],
};
const EXPR_MORPH: Record<string, string[]> = { feliz: ['happy', 'smile', 'mouthsmile', 'joy'], triste: ['sad'], bravo: ['angry'], surpreso: ['surprised', 'surprise'] };
const suave = (x: number) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
/** Atitude da expressão além do rosto: inclinação da cabeça (rad; pitch > 0 = para baixo) e amplitude dos gestos de braço. */
const ATITUDE: Record<string, { pitch: number; roll: number; gesto: number }> = {
  feliz: { pitch: -0.03, roll: 0.05, gesto: 1.25 }, triste: { pitch: 0.14, roll: -0.04, gesto: 0.6 },
  bravo: { pitch: 0.07, roll: 0, gesto: 1.1 }, surpreso: { pitch: -0.08, roll: 0, gesto: 1.0 },
};
/** Desvio de olhar: a cada ~2,4 s (1,6 s a mais em silêncio) a cabeça vira para o lado por ~0,6 s e volta; sorteio por `random(seed-ciclo)`. */
function desvioOlhar(t: number, seed: string, fala: number) {
  const ciclo = 2.4 + 1.6 * (1 - fala), i = Math.floor(t / ciclo), r = (s: string) => random(`${seed}-olhar${i}${s}`);
  const u = t - i * ciclo - ciclo * (0.25 + 0.35 * r('a')), k = r('p') < 0.75 ? suave(u / 0.14) * (1 - suave((u - 0.46) / 0.14)) : 0;
  const lado = r('l') < 0.5 ? -1 : 1;
  return { yaw: k * lado * (0.1 + 0.1 * r('m')) * (0.6 + 0.4 * fala), pitch: k * -0.05 * r('v') };
}

type Alvo = { mesh: THREE.Mesh; idx: number };
export type Rig = {
  modelo: Modelo; mixer: THREE.AnimationMixer; boca: ElencoPersonagem['boca'];
  acoes: Record<string, { a: THREE.AnimationAction; dur: number }>;
  morph: Map<string, Alvo[]>; trilhas: Record<string, Set<THREE.Object3D>>; repouso: Map<THREE.Object3D, THREE.Quaternion>;
  modoVisema: 'oculus' | 'jaw' | 'vogais' | 'alvo' | 'nenhum';
  limpo: Map<THREE.Object3D, THREE.Quaternion>; // rotação ANTES do offset (restaurada no frame seguinte)
  alvo?: string; // boca_alvo (morph) do elenco.json, minúsculo
  largura: number; // largura do corpo na pose parada (para enquadrar)
  marcas: Marcas; // alturas de olhos/ombros/quadril/pés medidas nos ossos (a câmera compõe a partir delas)
};

export function montarRig(modelo: Modelo, el: ElencoPersonagem): Rig {
  const mixer = new THREE.AnimationMixer(modelo.raiz);
  const acoes: Rig['acoes'] = {};
  for (const [acao, nome] of Object.entries(el.animacoes || {})) {
    const clip = modelo.clipes.find((c) => c.name === nome);
    if (!clip || acoes[acao]) continue;
    const a = mixer.clipAction(clip); a.setLoop(THREE.LoopRepeat, Infinity); a.play(); a.setEffectiveWeight(0);
    acoes[acao] = { a, dur: clip.duration };
  }
  const morph = new Map<string, Alvo[]>();
  modelo.raiz.traverse((o: any) => {
    if (!o.isMesh || !o.morphTargetDictionary) return;
    for (const [n, idx] of Object.entries(o.morphTargetDictionary as Record<string, number>)) {
      const k = n.toLowerCase(); if (!morph.has(k)) morph.set(k, []); morph.get(k)!.push({ mesh: o, idx });
    }
  });
  const trilhas: Rig['trilhas'] = {}; // ossos com rotação animada por cada ação
  for (const [k, { a }] of Object.entries(acoes)) {
    trilhas[k] = new Set();
    for (const t of a.getClip().tracks) {
      if (!t.name.endsWith('.quaternion')) continue;
      const n = modelo.raiz.getObjectByName(t.name.split('.')[0]); if (n) trilhas[k].add(n);
    }
  }
  const repouso = new Map<THREE.Object3D, THREE.Quaternion>();
  for (const o of Object.values(modelo.ossos)) if (o) repouso.set(o, o.quaternion.clone());
  const tem = (...ns: string[]) => ns.some((n) => morph.has(n));
  const alvo = el.boca_alvo?.toLowerCase();
  const modoVisema = modelo.vrm ? 'vogais' : alvo && morph.has(alvo) ? 'alvo'
    : tem('viseme_aa', 'viseme_pp') ? 'oculus' : tem('jawopen') ? 'jaw' : tem('aa', 'oh') ? 'vogais' : 'nenhum';
  return { modelo, mixer, boca: el.boca, alvo, acoes, morph, trilhas, repouso, modoVisema, limpo: new Map(), largura: 1, marcas: { topo: ALTURA, olhos: ALTURA * 0.93, queixo: ALTURA * 0.86, pescoco: ALTURA * 0.84, ombros: ALTURA * 0.8, larguraOmbros: ALTURA * 0.25, larguraCabeca: ALTURA * 0.14, larguraCorpo: ALTURA * 0.3, quadril: ALTURA * 0.52, pes: 0 } };
}

const setMorph = (r: Rig, nome: string, v: number) => { for (const { mesh, idx } of r.morph.get(nome) ?? []) mesh.morphTargetInfluences![idx] = v; };
const _q = new THREE.Quaternion(), _p = new THREE.Quaternion(), _g = new THREE.Quaternion();
/** `animado`: algum clipe com peso > 0 escreve neste osso agora. Se não, parte do repouso.
 * Soma uma rotação (em pitch/yaw/roll do PERSONAGEM, não dos eixos do osso) por cima da pose atual do osso. */
function offset(r: Rig, osso: THREE.Object3D | undefined, e: THREE.Euler, animado: boolean) {
  if (!osso) return;
  if (!animado) osso.quaternion.copy(r.repouso.get(osso) ?? osso.quaternion); // osso sem clipe: parte sempre do repouso
  r.limpo.set(osso, osso.quaternion.clone());
  r.modelo.raiz.updateMatrixWorld(true);
  osso.parent?.getWorldQuaternion(_p); r.modelo.raiz.getWorldQuaternion(_g);
  // q' = P⁻¹ · G · R · G⁻¹ · P · q   (R no referencial do personagem G, P = mundo do pai do osso)
  _q.setFromEuler(e);
  osso.quaternion.premultiply(_p).premultiply(_g.clone().invert()).premultiply(_q).premultiply(_g).premultiply(_p.clone().invert());
}

export type Entrada = {
  frame: number; fps: number; frameAbs: number; acao: string; expressao?: string;
  quadros: QuadroVisema[]; seed: string; olhar?: { yaw: number; pitch: number };
  duracao?: number; // duração do plano em frames (o gesto desce antes do corte)
};

/** Envelope de fala 0..1: média de "boca ativa" nos últimos 0,2 s (suave, determinístico). */
function falando(q: QuadroVisema[], f: number, fps: number) {
  const n = Math.max(2, Math.round(fps * 0.2)); let s = 0;
  for (let k = 0; k < n; k++) {
    const p = pesosVisema(q, f - k, fps); s += aberturaTotal(p) > 0.05 ? 1 : 0;
  }
  return s / n;
}

export function aplicar(r: Rig, e: Entrada) {
  // O AnimationMixer só reescreve o osso se o valor da animação mudou entre frames; sem isto o offset do frame
  // anterior ficaria preso no osso. Devolve cada osso ao valor limpo antes de recalcular.
  r.limpo.forEach((q, o) => o.quaternion.copy(q));
  const { frame, fps } = e, t = frame / fps;
  const env = falando(e.quadros, e.frameAbs, fps);
  const envEsq = falando(e.quadros, e.frameAbs - Math.round(ATRASO_ESQ * fps), fps); // braço esquerdo: a fala chega 0,12 s depois
  const dur = (k: string) => r.acoes[k]?.dur ?? 0;
  const ehLoop = LOOPS.has(e.acao);
  // pesos das ações: A (ação do plano, se não for parado/falar) > falar (pelo envelope) > parado
  const X = Math.max(2, Math.round(fps * 0.25));
  let wA = 0, tA = 0;
  const temA = !!r.acoes[e.acao] && e.acao !== 'parado' && e.acao !== 'falar';
  if (temA) {
    if (ehLoop) { wA = 1; tA = t % dur(e.acao); }
    else { const fim = dur(e.acao); wA = 1 - suave((t - (fim - X / fps)) / (X / fps)); tA = Math.min(t, fim - 1e-3); }
  }
  const temF = !!r.acoes.falar && e.acao !== 'falar';
  const wF = temF ? (1 - wA) * env : 0;
  const wB = Math.max(0, 1 - wA - wF);
  const base = r.acoes.parado ? 'parado' : Object.keys(r.acoes)[0];
  const pesos: Record<string, [number, number]> = {};
  if (e.acao === 'falar' && r.acoes.falar) pesos.falar = [1, t];
  else { if (base) pesos[base] = [wB, t]; if (temF) pesos.falar = [wF, t]; if (temA) pesos[e.acao] = [wA, tA]; }
  for (const [k, { a, dur: d }] of Object.entries(r.acoes)) {
    const p = pesos[k] ?? [0, 0];
    a.time = Math.round((d > 0 ? p[1] % d : 0) * 1e4) / 1e4; a.setEffectiveWeight(p[0]);
  }
  const ativos = new Set<THREE.Object3D>();
  for (const [k, [w]] of Object.entries(pesos)) if (w > 0.001) r.trilhas[k]?.forEach((o) => ativos.add(o));
  r.mixer.update(0); // delta 0: só aplica pose, não avança tempo
  // --- rosto ---
  const vis = pesosVisema(e.quadros, e.frameAbs, fps), ab = aberturaTotal(vis);
  const vrm = r.modelo.vrm;
  const blink = pesoPiscar(e.frameAbs, fps, e.seed, random);
  const tf = frame / fps, viva = 1 + 0.1 * Math.sin(tf * 2 * Math.PI * 0.4 + random(`${e.seed}-ex`) * 6);
  const entra = suave(tf / 0.5) * viva; // sobe em 0,5 s e respira de leve
  const at = ATITUDE[e.expressao ?? ''] ?? { pitch: 0, roll: 0, gesto: 1 };
  if (vrm) {
    const em = vrm.expressionManager!;
    for (const n of ['aa', 'ih', 'ou', 'ee', 'oh', 'blink', 'happy', 'relaxed', 'sad', 'angry', 'surprised']) em.setValue(n, 0);
    for (const [v, w] of Object.entries(vis)) for (const [n, k] of PARA_VRM[v] ?? []) em.setValue(n, Math.min(1, em.getValue(n)! + w * k));
    for (const [n, w] of (e.expressao ? EXPR_VRM[e.expressao] ?? [] : [])) {
      // expressão binária (0/1 a partir de 0,5) que fecha os olhos (happy/relaxed): não dá para moderar; sorriso só pela boca
      if (em.getExpression(n)?.isBinary && (n === 'happy' || n === 'relaxed')) em.setValue('ee', Math.max(em.getValue('ee')!, 0.28 * entra));
      else em.setValue(n, em.getExpression(n)?.isBinary ? (entra > 0.6 ? 1 : 0) : Math.min(0.6, w * entra));
    }
    em.setValue('blink', blink); // o gerenciador reduz o piscar quando a expressão já estreita os olhos
    aplicarPoseVrm(vrm, { t, acao: e.acao, durPlano: (e.duracao ?? 1e4) / fps, fala: env, falaEsq: envEsq, gesto: 1 + (at.gesto - 1) * entra, seed: random(`${e.seed}-pose`) * 6.28 });
  } else {
    for (const n of ['blink', 'eyeblinkleft', 'eyeblinkright', 'eyesclosed']) setMorph(r, n, blink);
    for (const n of Object.values(EXPR_MORPH).flat()) setMorph(r, n, 0);
    for (const n of (e.expressao ? EXPR_MORPH[e.expressao] ?? [] : [])) setMorph(r, n, Math.min(0.6, 0.5 * entra));
    boca(r, e, vis, ab, ativos);
  }
  // --- cabeça: olhar + movimento de fala + gesto (concordar/negar sem clipe), somados à animação ---
  const o = e.olhar ?? { yaw: 0, pitch: 0 };
  const bal = Math.sin(t * 2 * Math.PI * 0.35), sw = random(`${e.seed}-cab`) * 6.28;
  const g = temA ? { pitch: 0, yaw: 0, roll: 0 } : gestoCabeca(e.acao, t, (e.duracao ?? 1e4) / fps);
  const dv = desvioOlhar(t, e.seed, env), en = Math.min(1, entra);
  const yaw = o.yaw * 0.6 + 0.03 * bal * (0.4 + env) + g.yaw + dv.yaw + 0.012 * Math.sin(t * 2 * Math.PI * 0.13 + sw);
  const pitch = o.pitch * 0.5 - 0.05 * ab + 0.02 * Math.sin(t * 2 * Math.PI * 0.5) + g.pitch + dv.pitch + at.pitch * en + 0.01 * Math.sin(t * 2 * Math.PI * 0.21 + sw);
  offset(r, r.modelo.ossos.cabeca, new THREE.Euler(pitch, yaw, g.roll + at.roll * en + 0.01 * Math.sin(t * 2 * Math.PI * 0.17 + sw)), ativos.has(r.modelo.ossos.cabeca!));
  vrm?.update(0);
  r.modelo.raiz.updateMatrixWorld(true);
}

function boca(r: Rig, e: Entrada, vis: Record<string, number>, ab: number, ativos: Set<THREE.Object3D>) {
  if (r.boca === 'nenhuma') return;
  if (r.boca === 'morph' && r.modoVisema !== 'nenhum') {
    for (const v of OCULUS15) setMorph(r, `viseme_${v.toLowerCase()}`, 0);
    for (const n of ['jawopen', 'aa', 'ih', 'ou', 'ee', 'oh', 'mouthfunnel', ...(r.alvo ? [r.alvo] : [])]) setMorph(r, n, 0);
    if (r.modoVisema === 'oculus') for (const [v, w] of Object.entries(vis)) setMorph(r, `viseme_${v.toLowerCase()}`, w);
    else if (r.modoVisema === 'alvo') setMorph(r, r.alvo!, ab);
    else if (r.modoVisema === 'jaw') { setMorph(r, 'jawopen', ab); setMorph(r, 'mouthfunnel', ((vis.O ?? 0) + (vis.U ?? 0)) * 0.6); }
    else for (const [v, w] of Object.entries(vis)) for (const [n, k] of PARA_VRM[v] ?? []) setMorph(r, n, w * k);
    return;
  }
  // fallback: mandíbula (osso) ou, sem osso, pulso de escala/inclinação da cabeça
  const m = r.modelo.ossos.mandibula, c = r.modelo.ossos.cabeca;
  if (m) offset(r, m, new THREE.Euler(ab * 0.35, 0, 0), ativos.has(m));
  else if (c) { c.scale.set(1 - 0.04 * ab, 1 + 0.08 * ab, 1 - 0.04 * ab); }
}

const _v = new THREE.Vector3();
/** Largura em x dos vértices (já com pele/morph) dentro de cada faixa de altura [y0, y1]. Uma passada só pela malha. */
function larguras(raiz: THREE.Object3D, faixas: [number, number][]) {
  const mn = faixas.map(() => Infinity), mx = faixas.map(() => -Infinity);
  raiz.traverse((o: any) => {
    if (!o.isMesh || !o.geometry?.attributes?.position) return;
    const n = o.geometry.attributes.position.count;
    for (let i = 0; i < n; i++) {
      if (o.isSkinnedMesh) o.getVertexPosition(i, _v); else _v.fromBufferAttribute(o.geometry.attributes.position, i);
      _v.applyMatrix4(o.matrixWorld);
      for (let k = 0; k < faixas.length; k++) if (_v.y >= faixas[k][0] && _v.y <= faixas[k][1]) { mn[k] = Math.min(mn[k], _v.x); mx[k] = Math.max(mx[k], _v.x); }
    }
  });
  return faixas.map((_, k) => (mx[k] > mn[k] ? mx[k] - mn[k] : 0));
}

/** Alturas do corpo medidas nos ossos (pose parada). O que faltar vira proporção da altura. */
export function medirMarcas(r: Rig): Marcas {
  const m = r.modelo, vrm = m.vrm, d = r.marcas; m.raiz.updateMatrixWorld(true);
  const os = (humano: string, re: RegExp): THREE.Object3D | undefined => {
    if (vrm) return vrm.humanoid.getNormalizedBoneNode(humano as any) ?? undefined;
    let f: THREE.Object3D | undefined; m.raiz.traverse((o: any) => { if (!f && o.isBone && re.test(o.name)) f = o; }); return f;
  };
  const p = (o?: THREE.Object3D) => (o ? o.getWorldPosition(_v.set(0, 0, 0)).clone() : undefined);
  const cab = p(m.ossos.cabeca), pesc = p(os('neck', /neck/i)), quad = p(os('hips', /hips|pelvis/i));
  const oe = p(os('leftEye', /eye[._ ]?l|left_?eye/i)), od = p(os('rightEye', /eye[._ ]?r|right_?eye/i));
  const be = p(os('leftUpperArm', /(upper_?arm|shoulder)[._ -]?l\b|left_?(upper_?arm|shoulder)/i)), bd = p(os('rightUpperArm', /(upper_?arm|shoulder)[._ -]?r\b|right_?(upper_?arm|shoulder)/i));
  const topo = ALTURA, yc = cab?.y ?? d.queixo, yo = be && bd ? (be.y + bd.y) / 2 : d.ombros;
  const [wCab, wOmb, wCorpo] = larguras(m.raiz, [[yc, topo], [yo - 0.14, yo + 0.04], [0.15, topo]]);
  return {
    topo, queixo: yc, pescoco: pesc?.y ?? yc - 0.05,
    olhos: oe && od ? (oe.y + od.y) / 2 : yc + 0.5 * (topo - yc),
    ombros: be && bd ? (be.y + bd.y) / 2 : d.ombros,
    larguraOmbros: wOmb || d.larguraOmbros, larguraCabeca: wCab || d.larguraCabeca, larguraCorpo: Math.min(wCorpo || d.larguraCorpo, ALTURA * 0.7),
    quadril: quad?.y ?? d.quadril, pes: 0,
  };
}

/** Pontos (x, y) das extremidades (mãos, cotovelos) ao longo da ação, para a câmera não cortar o gesto. */
export function extensaoAcao(r: Rig, acao: string, duracao: number, fps: number): { x: number; y: number }[] {
  const vrm = r.modelo.vrm, ossos: THREE.Object3D[] = [];
  if (vrm) for (const n of ['leftHand', 'rightHand', 'leftLowerArm', 'rightLowerArm']) { const b = vrm.humanoid.getNormalizedBoneNode(n as any); if (b) ossos.push(b); }
  else r.modelo.raiz.traverse((o: any) => { if (o.isBone && /hand|palm|lowerarm|forearm|elbow/i.test(o.name)) ossos.push(o); });
  const pts: { x: number; y: number }[] = [], n = 8;
  for (let i = 0; i < n; i++) {
    const f = Math.floor((duracao * i) / n);
    aplicar(r, { frame: f, fps, frameAbs: f, acao, quadros: [], seed: 'x', duracao });
    for (const o of ossos) { r.modelo.raiz.worldToLocal(o.getWorldPosition(_v)); pts.push({ x: _v.x, y: _v.y }); } // no referencial do personagem
  }
  return pts;
}

const rigs = new Map<Modelo, Rig>();
/** Modelo + rig prontos (Suspense). Mede a largura do corpo na pose parada, para o enquadramento. */
export function lerPersonagem(el: ElencoPersonagem, chave: string): Rig {
  const m = lerModelo(el.modelo, el.formato, chave, el.boca_alvo);
  let r = rigs.get(m);
  if (!r) {
    r = montarRig(m, el);
    aplicar(r, { frame: 0, fps: 30, frameAbs: 0, acao: 'parado', quadros: [], seed: el.id });
    m.raiz.traverse((o: any) => o.isSkinnedMesh && o.skeleton.update());
    r.largura = new THREE.Box3().setFromObject(m.raiz, true).getSize(new THREE.Vector3()).x;
    r.largura = Math.min(r.largura, ALTURA * 0.7); // acessório solto (ex.: braço gigante) não pode afastar a câmera demais
    r.marcas = medirMarcas(r);
    rigs.set(m, r);
  }
  return r;
}
