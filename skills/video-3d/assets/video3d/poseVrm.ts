// Pose procedural de VRM (não traz clipes): função pura do frame, com limites de articulação.
// Braço em parâmetros anatômicos (abdução, frente, rotação, flexão do cotovelo) convertidos em rotação dos ossos
// normalizados (T-pose, braço esquerdo ao longo de +X). O braço direito é o espelho (inverte y e z).
import * as THREE from 'three';
import { VRM } from '@pixiv/three-vrm';

const suave = (x: number) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
const lim = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

/** Limites (rad) de cada articulação. abd = ângulo do braço ABAIXO da horizontal (π/2 = colado ao corpo). */
export const LIMITES = {
  abd: [0.35, 1.52], frente: [-0.15, 0.95], rolagem: [-1.75, 0.35], // ombro: nunca acima da linha do ombro nem para dentro do corpo
  cotovelo: [0.05, 2.5], punho: [-0.5, 0.5], // cotovelo só dobra para o lado certo
} as const;

export type Braco = { abd: number; frente: number; rolagem: number; cotovelo: number; punho: number };
export type PoseBracos = { esq: Braco; dir: Braco; aberta: number }; // aberta: 0..1 mão aberta (aceno) em vez de relaxada
type Gesto = { duracao: number; pose: (t: number, k: number) => Partial<Braco> };

const REPOUSO: Braco = { abd: 1.4, frente: 0.06, rolagem: 0, cotovelo: 0.25, punho: 0 };

/** Gestos de uma vez (acenar, braço direito): destino em k=1, misturado ao repouso por `k` (envelope 0..1). */
const GESTOS: Record<string, Gesto> = {
  acenar: { duracao: 2.0, pose: (t) => ({ abd: 1.3, frente: 1.0, rolagem: -1.5, cotovelo: 1.85 + 0.34 * Math.sin(t * 2 * Math.PI * 2.1), punho: 0.3 * Math.sin(t * 2 * Math.PI * 2.1 - 0.8) }) },
};
const CABECA: Record<string, number> = { concordar: 1.8, negar: 1.8, acenar: 2.0 };
/** Defasagem do braço esquerdo (s): a fala chega ao braço esquerdo depois do direito, nunca os dois em uníssono. */
export const ATRASO_ESQ = 0.12;

/** Envelope do gesto: sobe em 0,3 s, segura, desce nos últimos 0,45 s (ou ao fim do plano). */
export function envelope(t: number, dur: number) {
  return suave(t / 0.3) * (1 - suave((t - (dur - 0.45)) / 0.45));
}

const limitar = (b: Braco): Braco => ({
  abd: lim(b.abd, ...LIMITES.abd), frente: lim(b.frente, ...LIMITES.frente), rolagem: lim(b.rolagem, ...LIMITES.rolagem),
  cotovelo: lim(b.cotovelo, ...LIMITES.cotovelo), punho: lim(b.punho, ...LIMITES.punho),
});

/** Pose dos dois braços neste instante: repouso + (fala: gesticular, esquerdo com atraso) + (ação: acenar, com antecipação).
 * `falaEsq` = envelope da fala ATRASO_ESQ segundos atrás; `gesto` = amplitude da atitude (expressão: triste 0,6 … feliz 1,25).
 * Sempre dentro dos limites. */
export function bracos(acao: string, t: number, durPlano: number, fala: number, seed: number, falaEsq = fala, gesto = 1): PoseBracos {
  const w = 2 * Math.PI * t, dir: Braco = { ...REPOUSO }, esq: Braco = { ...REPOUSO };
  const fd = fala * gesto, fe = falaEsq * gesto;
  // respiração/relaxamento + gesticular com a fala (braços perto do corpo, antebraço sobe, punho acompanha)
  esq.abd += 0.025 * Math.sin(w * 0.23 + seed); dir.abd += 0.025 * Math.sin(w * 0.27 + seed * 2);
  esq.cotovelo += fe * (0.35 + 0.16 * Math.sin(w * 0.9 + seed)); dir.cotovelo += fd * (0.28 + 0.14 * Math.sin(w * 0.8 + 1 + seed));
  esq.abd -= fe * 0.12; dir.abd -= fd * 0.1; esq.frente += fe * (0.22 + 0.1 * Math.sin(w * 0.6 + seed * 3)); dir.frente += fd * (0.18 + 0.1 * Math.sin(w * 0.7 + seed));
  esq.punho += fe * 0.25 * Math.sin(w * 1.1 + seed); dir.punho += fd * 0.25 * Math.sin(w * 1.3 + 1 + seed);
  const g = GESTOS[acao];
  let aberta = 0;
  if (g) {
    const k = envelope(t, Math.min(g.duracao, durPlano)), alvo = g.pose(t, k); aberta = k;
    for (const c of Object.keys(alvo) as (keyof Braco)[]) dir[c] += (alvo[c]! - dir[c]) * k;
    dir.abd += 0.08 * Math.sin(Math.PI * Math.min(1, t / 0.2)); // antecipação: o braço desce um pouco nos primeiros 0,2 s antes de subir
  }
  return { esq: limitar(esq), dir: limitar(dir), aberta };
}

/** Gesto de cabeça (concordar/negar/acenar) em rad: soma ao olhar. Positivo em pitch = olhar para baixo. */
export function gestoCabeca(acao: string, t: number, durPlano: number) {
  const d = CABECA[acao]; if (!d) return { pitch: 0, yaw: 0, roll: 0 };
  if (acao === 'acenar') { const k = envelope(t + 0.1, Math.min(d, durPlano)); return { pitch: -0.03 * k, yaw: 0, roll: 0.05 * k }; } // a cabeça começa 0,1 s antes do braço
  const k = envelope(t, Math.min(d, durPlano)), w = 2 * Math.PI * t;
  if (acao === 'concordar') return { pitch: k * (0.03 + 0.17 * Math.pow(Math.sin(w * 0.8), 2)), yaw: 0, roll: 0 };
  return { pitch: 0, yaw: k * 0.3 * Math.sin(w * 1.25), roll: k * 0.03 * Math.sin(w * 1.25) };
}

const euler = (x: number, y: number, z: number, ordem: 'XYZ' | 'YZX' = 'XYZ') => new THREE.Euler(x, y, z, ordem);
const DEDOS = ['Index', 'Middle', 'Ring', 'Little'], FALANGES = ['Proximal', 'Intermediate', 'Distal'], CURVA = [0.2, 0.32, 0.14];

/** Aplica pose do corpo (respiração, peso, braços, mãos) nos ossos normalizados do VRM. Absoluto: não acumula entre frames. */
export function aplicarPoseVrm(vrm: VRM, p: { t: number; acao: string; durPlano: number; fala: number; seed: number; falaEsq?: number; gesto?: number }) {
  const h = vrm.humanoid, w = 2 * Math.PI * p.t, s = p.seed;
  const osso = (n: string) => h.getNormalizedBoneNode(n as any);
  const set = (n: string, e: THREE.Euler) => { const b = osso(n); if (b) b.quaternion.setFromEuler(e); };
  const resp = Math.sin(w * 0.27 + s); // ~16 respirações/min
  set('hips', euler(0, 0.02 * Math.sin(w * 0.11 + s), 0.012 * Math.sin(w * 0.16 + s * 3)));
  set('spine', euler(0.012 * resp, -0.015 * Math.sin(w * 0.11 + s), -0.008 * Math.sin(w * 0.16 + s * 3)));
  set('chest', euler(0.02 * resp, 0, 0)); set('upperChest', euler(0.012 * resp, 0, 0));
  for (const l of ['left', 'right']) set(`${l}Shoulder`, euler(0, 0, (l === 'left' ? 1 : -1) * 0.02 * resp));
  const b = bracos(p.acao, p.t, p.durPlano, p.fala, s, p.falaEsq, p.gesto);
  for (const [lado, a, sg] of [['left', b.esq, 1], ['right', b.dir, -1]] as const) {
    // esquerdo: z=-abd, y=-frente; direito (espelho): z=+abd, y=+frente. Ordem YZX = rolagem, depois abdução, depois frente.
    set(`${lado}UpperArm`, euler(a.rolagem, -sg * a.frente, -sg * a.abd, 'YZX'));
    set(`${lado}LowerArm`, euler(0, -sg * a.cotovelo, 0));
    set(`${lado}Hand`, euler(0, -sg * a.punho * 0.5, -sg * a.punho));
    const curva = lado === 'right' ? 0.9 * (1 - 0.85 * b.aberta) : 0.9;
    DEDOS.forEach((d, i) => FALANGES.forEach((f, j) => set(`${lado}${d}${f}`, euler(0, 0, -sg * CURVA[j] * curva * (0.8 + 0.12 * i)))));
  }
}
