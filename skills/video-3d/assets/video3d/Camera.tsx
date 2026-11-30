import React, { useLayoutEffect, useMemo } from 'react';
import { useThree } from '@react-three/fiber';
import { Easing, interpolate, random, useCurrentFrame } from 'remotion';
import * as THREE from 'three';
import { Marcas } from './tipos';

/** Um personagem para a composição: x no mundo, alturas dos ossos e pontos das extremidades durante a ação (relativos ao personagem). */
export type Foco = { x: number; acao: string; marcas: Marcas; extensao: { x: number; y: number }[]; posicao?: string };
export type CameraCfg = {
  enquadramento: string; // close | medio | aberto
  movimento: string; // parada | dolly-in | dolly-out | orbita | pan
  personagens: Foco[]; // [0] = foco do plano; com 2+ em close vira sobre-o-ombro, em medio/aberto vira plano conjunto
  aspecto: number; // largura/altura do vídeo
  fps: number;
  handheld: number; // 0 = tripé; 1 = câmera na mão leve (ruído determinístico)
  seed: string;
};

// Lente em mm (equivalente a 36 mm no lado maior do quadro): 50 = retrato sem distorção, 35 = plano aberto.
export const LENTE_MM: Record<string, number> = { close: 50, medio: 40, aberto: 35 };
export const fovVertical = (mm: number, aspecto: number) => {
  const tl = Math.tan(Math.atan(18 / mm)); // meia abertura do lado maior
  return (2 * Math.atan(aspecto < 1 ? tl : tl / aspecto) * 180) / Math.PI;
};
// Regras de composição (frações da altura do quadro)
const TERCO = 1 / 3, HEADROOM = { close: 0.07, medio: 0.1, aberto: 0.1 } as Record<string, number>, CABECA_NO_CLOSE = 0.33, MARGEM_X = 0.17; // margem para a mão (o osso do punho fica antes dos dedos)
const SEM_GESTO = new Set(['parado', 'falar']); // sem gesto de braço: só os ombros contam para a largura

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
/** Um personagem só com `posicao` esquerda/direita: ele sai do centro em até 14% da largura (lente deslocada; nunca corta ombros nem gesto). */
const DESLOC_1P = 0.14, LADO_1P: Record<string, number> = { esquerda: 1, direita: -1 };

/** Composição estática (sem movimento) a partir das alturas dos ossos: altura visível `vis`, linha dos olhos `f` (fração do topo) e x central. */
export function compor(c: CameraCfg) {
  const enq = LENTE_MM[c.enquadramento] ? c.enquadramento : 'medio';
  const fov = fovVertical(LENTE_MM[enq], c.aspecto), P = c.personagens, m = P[0].marcas, n = P.length;
  const ots = n > 1 && enq === 'close';
  const cintura = lerp(m.quadril, m.ombros, 0.25);
  const base = enq === 'close' ? null : enq === 'medio' ? cintura : m.pes - 0.22; // pé do quadro (aberto: folga extra, a ponta do pé vem para a câmera) (close: vem da cabeça)
  const xs = P.map((p) => p.x), grupo = !ots && n > 1;
  const larg2 = (p: Foco) => 0.5 * Math.max(p.marcas.larguraOmbros * 1.15, p.marcas.larguraCabeca * 1.1, enq === 'aberto' ? p.marcas.larguraCorpo * 1.1 : 0);
  const cx0 = grupo ? (Math.min(...P.map((p) => p.x - larg2(p))) + Math.max(...P.map((p) => p.x + larg2(p)))) / 2 : P[0].x;
  // olhos no terço superior; se sobrar espaço acima da cabeça, sobe a linha dos olhos (headroom pequeno, mínimo 20%)
  const fDe = (v: number) => {
    if (enq === 'aberto') return Math.min(0.5, (m.topo + 0.1 + 0.55 * Math.max(0, v - (m.topo + 0.2)) - m.olhos) / v); // sobra de quadro: 55% acima, 45% de chão abaixo
    const folga = (TERCO * v - (m.topo - m.olhos)) / v; return folga > HEADROOM[enq] ? Math.max(0.2, (HEADROOM[enq] * v + (m.topo - m.olhos)) / v) : TERCO;
  };
  let vis = base === null ? (m.topo - m.queixo) / CABECA_NO_CLOSE : (m.olhos - base) / (1 - TERCO);
  if (base !== null) for (let i = 0; i < 4; i++) vis = (m.olhos - base) / (1 - fDe(vis)); // pé do quadro fixo na cintura/chão
  // medio em 9:16: os ombros ocupam no máximo ~62% da largura (senão a cabeça fica sem ar e o braço não cabe)
  if (enq === 'medio') vis = Math.max(vis, Math.max(m.larguraOmbros, m.larguraCabeca) / (0.62 * c.aspecto));
  // largura do corpo (ombros/cabeça/grupo): restrição dura, sem teto; depois o gesto alarga até 1,6x (mãos/cotovelos que caem na faixa vertical)
  const extremos = (gesto: boolean) => {
    const f = fDe(vis), topo = m.olhos + f * vis, baixo = topo - vis;
    let xmin = Infinity, xmax = -Infinity;
    for (const p of ots ? [P[0]] : P) {
      const m2 = p.marcas, meia = 0.5 * (enq === 'close' ? Math.max(m2.larguraOmbros * 0.8, m2.larguraCabeca * 0.85) : Math.max(m2.larguraOmbros * 1.15, m2.larguraCabeca * 1.1, enq === 'aberto' ? m2.larguraCorpo * 1.1 : 0));
      xmin = Math.min(xmin, p.x - meia); xmax = Math.max(xmax, p.x + meia);
      if (gesto) for (const q of SEM_GESTO.has(p.acao) ? [] : p.extensao) if (q.y < topo && q.y > baixo) { xmin = Math.min(xmin, p.x + q.x - MARGEM_X); xmax = Math.max(xmax, p.x + q.x + MARGEM_X); }
    }
    return (2 * Math.max(xmax - cx0, cx0 - xmin)) / c.aspecto;
  };
  for (let i = 0; i < 3; i++) vis = Math.max(vis, extremos(false));
  const vis0 = vis;
  for (let i = 0; i < 3; i++) vis = Math.min(Math.max(vis0, extremos(true)), vis0 * 1.6);
  // posicao com 1 personagem: abre o quadro até 1,25x se preciso e desloca até onde a largura (ombros, gesto) ainda cabe, com 5% de folga
  const lado1 = n === 1 ? LADO_1P[P[0].posicao ?? ''] ?? 0 : 0;
  if (lado1) vis = Math.min(vis * 1.25, Math.max(vis, extremos(true) / (1 - 2 * (DESLOC_1P + 0.05))));
  const f = fDe(vis);
  const desloc = lado1 * Math.max(0, Math.min(DESLOC_1P, 0.5 * (1 - extremos(true) / vis) - 0.05));
  if (ots) vis *= 1.18;
  return { fov, vis, f, cx: cx0, ots, desloc, lado: ots ? Math.sign(P[1].x - P[0].x) || 1 : 0, camY: enq === 'aberto' ? lerp(m.quadril, m.olhos, 0.6) : m.olhos + 0.02, enq };
}

/** Posição, alvo e deslocamento de lente da câmera: função pura do frame local. Easing cúbico nos movimentos. */
export function calcularCamera(c: CameraCfg, frame: number, duracao: number) {
  const k = compor(c), m = c.personagens[0].marcas, tanV = Math.tan((k.fov * Math.PI) / 360);
  const t = interpolate(frame, [0, Math.max(1, duracao - 1)], [0, 1], { easing: Easing.inOut(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  let vis = k.vis, az = k.ots ? k.lado * 0.55 : 0, pan = 0;
  if (c.movimento === 'dolly-in') vis *= 1.1 - 0.2 * t; // câmera se aproxima (mantém os olhos no terço)
  else if (c.movimento === 'dolly-out') vis *= 0.9 + 0.2 * t;
  else if (c.movimento === 'orbita') az += -0.22 + 0.44 * t;
  else if (c.movimento === 'pan') pan = -0.12 + 0.24 * t;
  // o alvo vertical acompanha a linha dos olhos fixa em `f` (o operador mantém o rosto no terço enquanto se aproxima)
  const alvoY = m.olhos + k.f * vis - vis / 2, dist = vis / (2 * tanV);
  const cx = k.cx + pan, camY = k.camY;
  const w = 2 * Math.PI * (frame / c.fps), h = c.handheld, ph = (s: string) => random(`${c.seed}-${s}`) * 6.28;
  const rr = (s: string, f1: number, f2: number) => 0.6 * Math.sin(w * f1 + ph(s)) + 0.4 * Math.sin(w * f2 + ph(s + 'b'));
  const dx = h * 0.006 * rr('x', 0.37, 0.93), dy = h * 0.005 * rr('y', 0.29, 0.71), roll = h * 0.0022 * rr('r', 0.23, 0.61);
  const pos = new THREE.Vector3(cx + Math.sin(az) * dist + dx, camY + dy, Math.cos(az) * dist);
  const alvo = new THREE.Vector3(cx, camY, 0); // olha na horizontal (sem convergência de verticais); o enquadramento vem do deslocamento da lente
  // deslocamento da lente em frações do quadro: vertical leva a linha dos olhos ao terço; horizontal (sobre-o-ombro) tira o foco do centro
  const sy = (alvoY - camY) / vis + 0.0015 * h * rr('p', 0.31, 0.77);
  const sx = (k.ots ? k.lado * 0.15 : k.desloc) + 0.0015 * h * rr('q', 0.27, 0.83);
  return { pos, alvo, fov: k.fov, sx, sy, roll, vis, ots: k.ots, lado: k.lado, cx, desloc: k.desloc };
}

/** Calcula (pelo frame local) e aplica a câmera do canvas. Roda em useLayoutEffect, antes do advance() do ThreeCanvas. */
export function useCamera(c: CameraCfg, duracao: number) {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const size = useThree((s) => s.size);
  const frame = useCurrentFrame();
  const r = useMemo(() => calcularCamera(c, frame, duracao), [c, frame, duracao]);
  useLayoutEffect(() => {
    camera.fov = r.fov; camera.near = 0.05; camera.far = 120; camera.aspect = size.width / size.height;
    camera.position.copy(r.pos); camera.lookAt(r.alvo); camera.rotateZ(r.roll);
    // deslocamento de lente: janela deslocada (px) dentro do quadro cheio; y negativo = quadro sobe
    camera.setViewOffset(size.width, size.height, r.sx * size.width, -r.sy * size.height, size.width, size.height);
    camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
  }, [camera, r, size.width, size.height]);
  return r;
}

export const Camera: React.FC<{ cfg: CameraCfg; duracao: number }> = ({ cfg, duracao }) => { useCamera(cfg, duracao); return null; };
