import { QuadroVisema } from './tipos';

export const OCULUS15 = ['sil', 'PP', 'FF', 'TH', 'DD', 'kk', 'CH', 'SS', 'nn', 'RR', 'aa', 'E', 'I', 'O', 'U'] as const;

// Quanto a boca abre (0..1) em cada visema: mandíbula, ARKit jawOpen e fallback.
export const ABERTURA: Record<string, number> = {
  sil: 0, PP: 0, FF: 0.08, TH: 0.2, DD: 0.25, kk: 0.3, CH: 0.25, SS: 0.15, nn: 0.2, RR: 0.25,
  aa: 1, E: 0.55, I: 0.35, O: 0.7, U: 0.4,
};
// Oculus 15 -> 5 vogais do VRM (aa ih ou ee oh), com peso.
export const PARA_VRM: Record<string, [string, number][]> = {
  aa: [['aa', 1]], E: [['ee', 0.9]], I: [['ih', 0.9]], O: [['oh', 0.9]], U: [['ou', 0.9]],
  TH: [['ee', 0.25]], SS: [['ih', 0.3]], CH: [['ih', 0.3]], FF: [['ih', 0.15]],
  DD: [['aa', 0.22]], kk: [['aa', 0.28]], nn: [['aa', 0.18]], RR: [['aa', 0.22]], PP: [], sil: [],
};

const suave = (x: number) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };

/** Pesos por visema neste frame (função pura do frame; sem estado). Transição de `rampa` frames. */
export function pesosVisema(quadros: QuadroVisema[], frame: number, fps: number): Record<string, number> {
  const rampa = Math.max(2, Math.round(fps * 0.1));
  let i = -1;
  for (let k = 0; k < quadros.length; k++) { if (quadros[k].frame <= frame) i = k; else break; }
  if (i < 0) return {};
  const atual = quadros[i];
  const prev = i > 0 ? quadros[i - 1] : null;
  const t = suave((frame - atual.frame) / rampa);
  const out: Record<string, number> = {};
  out[atual.visema] = (atual.peso ?? 1) * t;
  if (prev) out[prev.visema] = (out[prev.visema] ?? 0) + (prev.peso ?? 1) * (1 - t);
  return out;
}

export const aberturaTotal = (p: Record<string, number>) =>
  Math.min(1, Object.entries(p).reduce((s, [v, w]) => s + (ABERTURA[v] ?? 0) * w, 0));

/** Piscada determinística: um piscar por janela de ~3,2 s, posição sorteada por semente (passe `rnd`=random do Remotion). */
export function pesoPiscar(frame: number, fps: number, seed: string, rnd: (s: string) => number): number {
  const janela = Math.round(fps * 3.2), dur = Math.round(fps * 0.22);
  const k = Math.floor(frame / janela);
  let w = 0;
  for (const j of [k - 1, k]) {
    if (j < 0) continue;
    const ini = j * janela + Math.floor(rnd(`${seed}-${j}`) * (janela - dur));
    const d = frame - ini;
    if (d >= 0 && d < dur) w = Math.max(w, 1 - Math.abs((d / (dur - 1)) * 2 - 1));
  }
  return w;
}
