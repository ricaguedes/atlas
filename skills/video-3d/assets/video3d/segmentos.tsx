// Cenário que conta o negócio: o campo `cenario` do shotlist ("padaria", "escritório", "loja de roupas", "consultório")
// escolhe um segmento; cada segmento é uma lista de OBJETOS (balcão, cesta de pães, arara...) e cada objeto, uma lista de
// primitivos (caixa, cilindro, esfera, cone, toro) pintados só com cores derivadas dos tokens da marca. Segmento novo =
// uma linha em SEGMENTOS; objeto novo = uma função em OBJETOS. Tudo é função pura do cenário (sem frame, sem sorteio solto).
import React from 'react';
import { random } from 'remotion';
import { mistura, tom } from './util3d';
import type { Paleta } from './props';

type Forma = 'caixa' | 'cil' | 'esfera' | 'cone' | 'toro';
/** t: caixa [w,h,d] · cil [raio,h] · cone [raio,h] · esfera [rx,ry,rz] · toro [raio maior, raio do tubo]. p = centro. c = cor (ver `cor`). */
export type Prim = { f: Forma; p: [number, number, number]; t: number[]; c: string; r?: [number, number, number]; v?: 'vidro' | 'brilho'; l?: number };
type Peca = { o: keyof typeof OBJETOS; x: number; z: number; y?: number; w?: number; giro?: number };
type Segmento = { nome: string; re: RegExp; pecas: Peca[] };

const cx = (p: [number, number, number], t: [number, number, number], c: string, o: Partial<Prim> = {}): Prim => ({ f: 'caixa', p, t, c, ...o });
const cil = (p: [number, number, number], t: [number, number], c: string, o: Partial<Prim> = {}): Prim => ({ f: 'cil', p, t, c, ...o });
const esf = (p: [number, number, number], t: [number, number, number], c: string, o: Partial<Prim> = {}): Prim => ({ f: 'esfera', p, t, c, ...o });
const toro = (p: [number, number, number], t: [number, number], c: string, o: Partial<Prim> = {}): Prim => ({ f: 'toro', p, t, c, ...o });

/** Cores NATURAIS fixas (comida, planta, madeira crua, papel...): nunca mudam com a marca. Tokens `nat*` em `cor`. Mobiliário, placas, faixas e
 * embalagens usam tokens da marca (derivados); comida e plantas usam `nat*`. */
export const NATURAL: Record<string, string> = { natPao: '#c98b45', natMadeira: '#8b5a36', natFolha: '#4e7f3a', natDoce: '#ead2a8', natFruta: '#b3362f', natPapel: '#efe4cf' };

/** Cor de um primitivo: token da paleta ('destaque', 'luz', 'recorte', 'fundo', 'fundo2', 'chao', 'madeira', 'escuro', 'claro'; naturais fixos: natPao, natMadeira, natFolha, natDoce, natFruta, natPapel)
 * ou mistura 'a+b:0.4'. `l` clareia/escurece. Nunca hex. */
export function cor(p: Paleta, s: string, l = 0) {
  const t: Record<string, string> = {
    destaque: p.destaque, luz: p.luzChave, recorte: p.luzRecorte, fundo: p.fundo, fundo2: p.fundo2, chao: p.chao,
    madeira: tom(p.chao, 0, 0.03, -0.12), escuro: tom(p.destaque, 0, -0.05, -0.34), claro: mistura(p.fundo2, p.luzChave, 0.6),
    ...NATURAL,
  };
  const [a, resto] = s.split('+'), base = resto ? mistura(t[a], t[resto.split(':')[0]], +resto.split(':')[1]) : t[a];
  return l ? tom(base, 0, 0, l) : base;
}

const pilha = (n: number, seed: string, f: (i: number) => Prim) => Array.from({ length: n }, (_, i) => f(i)).map((p, i) => ({ ...p, l: (p.l ?? 0) + (random(`${seed}-${i}`) - 0.5) * 0.08 }));

/** Objetos: cada um na sua origem (chão, centro em x/z). `w` é a largura quando faz sentido. */
const OBJETOS = {
  balcao: (w = 2.4): Prim[] => [
    cx([0, 0.5, 0], [w, 1.0, 0.55], 'madeira+destaque:0.35'),
    cx([0, 1.025, 0.02], [w + 0.06, 0.05, 0.64], 'claro'),
    cx([0, 0.72, 0.28], [w * 0.92, 0.14, 0.02], 'destaque'),
    cx([0, 0.12, 0.28], [w * 0.92, 0.1, 0.02], 'escuro'),
  ],
  cestaPaes: (): Prim[] => [
    cil([0, 0.08, 0], [0.22, 0.16], 'natMadeira'), toro([0, 0.16, 0], [0.22, 0.016], 'natMadeira', { r: [Math.PI / 2, 0, 0] }),
    ...pilha(6, 'pao', (i) => esf([Math.cos(i * 1.05) * 0.1, 0.2 + (i % 2) * 0.03, Math.sin(i * 1.05) * 0.1], [0.1, 0.065, 0.065], 'natPao', { r: [0, i * 0.9, 0.2] })),
    cil([-0.07, 0.3, -0.05], [0.032, 0.5], 'natPao', { l: 0.07, r: [0.15, 0, 0.3] }), cil([0.08, 0.3, -0.04], [0.032, 0.46], 'natPao', { l: 0.07, r: [0.1, 0, -0.32] }),
  ],
  vitrine: (w = 1.1): Prim[] => [
    cx([0, 0.06, 0], [w, 0.12, 0.5], 'escuro'),
    cx([0, 0.4, 0], [w - 0.06, 0.6, 0.46], 'vidro', { v: 'vidro' }),
    cx([0, 0.33, 0], [w - 0.1, 0.02, 0.4], 'claro'),
    ...[-1, 0, 1].map((k) => cx([k * w * 0.46, 0.4, 0.23], [0.03, 0.62, 0.03], 'escuro')),
    ...pilha(3, 'bolo', (i) => cil([(i - 1) * w * 0.28, 0.4, 0], [0.1, 0.12], i === 1 ? 'natDoce' : 'natPao')),
    ...[-1, 0, 1].map((k) => esf([k * w * 0.28, 0.47, 0], [0.085, 0.04, 0.085], k === 0 ? 'natPapel' : 'natFruta')),
    cx([0, 0.72, 0], [w, 0.03, 0.5], 'escuro'),
  ],
  estantePaes: (w = 1.4): Prim[] => [
    ...[1.45, 1.95].flatMap((y, k) => [
      cx([0, y, 0], [w, 0.04, 0.3], 'madeira'),
      ...pilha(5, `est${k}`, (i) => esf([-w * 0.4 + i * w * 0.2, y + 0.075, 0], [0.11, 0.07, 0.09], 'natPao', { r: [0, 0.1 * i, 0] })),
    ]),
    cx([-w / 2 - 0.02, 1.7, 0], [0.04, 0.8, 0.3], 'madeira'), cx([w / 2 + 0.02, 1.7, 0], [0.04, 0.8, 0.3], 'madeira'),
  ],
  pendente: (): Prim[] => [cil([0, 0.4, 0], [0.006, 0.8], 'escuro'), esf([0, 0, 0], [0.13, 0.1, 0.13], 'luz', { v: 'brilho' })],
  letreiro: (w = 1.2): Prim[] => [
    cx([0, 0, 0], [w, 0.3, 0.05], 'destaque'), cx([0, 0, 0.03], [w * 0.8, 0.07, 0.01], 'claro'),
    cx([-w * 0.2, -0.09, 0.03], [w * 0.3, 0.03, 0.01], 'claro'), cx([w * 0.15, -0.09, 0.03], [w * 0.4, 0.03, 0.01], 'claro'),
  ],
  mesa: (w = 1.6): Prim[] => [
    cx([0, 0.74, 0], [w, 0.05, 0.8], 'madeira+destaque:0.25'),
    ...[-1, 1].flatMap((a) => [-1, 1].map((b) => cx([a * (w / 2 - 0.06), 0.36, b * 0.34], [0.05, 0.72, 0.05], 'escuro'))),
    cx([0, 0.765, 0.05], [0.38, 0.015, 0.26], 'escuro'), cx([0, 0.9, -0.07], [0.38, 0.25, 0.012], 'escuro', { r: [-0.18, 0, 0] }),
    cx([0, 0.9, -0.062], [0.34, 0.21, 0.004], 'luz', { v: 'brilho', r: [-0.18, 0, 0] }),
    cil([w * 0.34, 0.82, 0.1], [0.04, 0.09], 'destaque'), cil([-w * 0.36, 0.8, 0.12], [0.05, 0.05], 'claro'),
    cil([-w * 0.36, 0.86, 0.12], [0.035, 0.07], 'destaque+chao:0.5'), esf([-w * 0.36, 0.93, 0.12], [0.09, 0.07, 0.09], 'natFolha'),
  ],
  cadeira: (): Prim[] => [
    cx([0, 0.46, 0], [0.46, 0.07, 0.46], 'destaque'), cx([0, 0.76, -0.22], [0.44, 0.5, 0.06], 'destaque', { l: -0.06 }),
    cil([0, 0.23, 0], [0.04, 0.46], 'escuro'), toro([0, 0.04, 0], [0.24, 0.02], 'escuro', { r: [Math.PI / 2, 0, 0] }),
  ],
  estantePastas: (w = 1.5): Prim[] => [
    cx([0, 1.0, -0.02], [w, 2.0, 0.04], 'madeira'), cx([-w / 2, 1.0, 0.1], [0.04, 2.0, 0.28], 'madeira'), cx([w / 2, 1.0, 0.1], [0.04, 2.0, 0.28], 'madeira'),
    ...[0.1, 0.65, 1.2, 1.75].flatMap((y, k) => [
      cx([0, y, 0.1], [w, 0.035, 0.28], 'madeira'),
      ...pilha(9, `pasta${k}`, (i) => cx([-w * 0.42 + i * w * 0.105, y + 0.17, 0.1], [0.07, 0.3 - (i % 3) * 0.04, 0.22], ['destaque', 'claro', 'recorte', 'luz'][(i + k) % 4])),
    ]),
  ],
  quadro: (w = 0.9): Prim[] => [
    cx([0, 0, 0], [w, w * 0.65, 0.04], 'escuro'), cx([0, 0, 0.025], [w - 0.07, w * 0.65 - 0.07, 0.01], 'claro'),
    ...[0, 1, 2, 3, 4].map((i) => cx([-w * 0.3 + (i % 3) * w * 0.28, 0.1 - Math.floor(i / 3) * 0.2, 0.035], [0.14, 0.12, 0.01], ['destaque', 'luz', 'recorte'][i % 3])),
  ],
  arara: (w = 1.5): Prim[] => [
    cil([0, 1.5, 0], [0.015, w], 'escuro', { r: [0, 0, Math.PI / 2] }),
    cil([-w / 2, 0.75, 0], [0.018, 1.5], 'escuro'), cil([w / 2, 0.75, 0], [0.018, 1.5], 'escuro'),
    cx([-w / 2, 0.01, 0], [0.04, 0.02, 0.5], 'escuro'), cx([w / 2, 0.01, 0], [0.04, 0.02, 0.5], 'escuro'),
    ...pilha(Math.round(w / 0.14), 'cabide', (i) => cx([-w / 2 + 0.12 + i * 0.14, 1.12, 0], [0.095, 0.66, 0.2], ['destaque', 'claro', 'recorte', 'luz', 'destaque+fundo:0.5'][i % 5], { r: [0, 0.35, 0] })),
  ],
  gondola: (w = 1.4): Prim[] => [
    cx([0, 0.9, 0], [w, 1.8, 0.04], 'madeira'),
    ...[0.35, 0.85, 1.35].flatMap((y, k) => [
      cx([0, y, 0.15], [w, 0.03, 0.34], 'madeira+destaque:0.3'),
      ...pilha(4, `dobra${k}`, (i) => cx([-w * 0.36 + i * w * 0.24, y + 0.1, 0.15], [0.2, 0.17 - (i % 2) * 0.05, 0.28], ['destaque', 'claro', 'recorte', 'luz'][(i + k) % 4])),
    ]),
  ],
  manequim: (): Prim[] => [
    cil([0, 0.02, 0], [0.18, 0.04], 'escuro'), cil([0, 0.6, 0], [0.012, 1.2], 'escuro'),
    cil([0, 1.2, 0], [0.17, 0.5], 'destaque'), cx([0, 1.4, 0], [0.5, 0.05, 0.12], 'destaque'), esf([0, 1.6, 0], [0.075, 0.1, 0.085], 'claro'),
  ],
  espelho: (): Prim[] => [cx([0, 0.9, 0], [0.7, 1.8, 0.04], 'escuro'), cx([0, 0.9, 0.025], [0.62, 1.72, 0.01], 'recorte+fundo2:0.6', { v: 'vidro' })],
  maca: (): Prim[] => [
    cx([0, 0.55, 0], [1.9, 0.12, 0.7], 'claro'), cx([0, 0.46, 0], [1.8, 0.07, 0.62], 'escuro'),
    ...[-1, 1].flatMap((a) => [-1, 1].map((b) => cx([a * 0.85, 0.25, b * 0.28], [0.05, 0.5, 0.05], 'escuro'))),
    cx([-0.78, 0.7, 0], [0.3, 0.18, 0.6], 'destaque+claro:0.5', { r: [0, 0, 0.25] }),
  ],
  armarioVidro: (w = 1.0): Prim[] => [
    cx([0, 0.9, -0.18], [w, 1.8, 0.04], 'claro'), cx([-w / 2, 0.9, 0], [0.04, 1.8, 0.4], 'claro'), cx([w / 2, 0.9, 0], [0.04, 1.8, 0.4], 'claro'),
    cx([0, 0.06, 0], [w, 0.12, 0.4], 'claro'), cx([0, 1.8, 0], [w + 0.04, 0.04, 0.44], 'claro'), cx([0, 1.05, 0.2], [w - 0.1, 1.4, 0.01], 'vidro', { v: 'vidro' }),
    ...[0.55, 0.95, 1.35].flatMap((y, k) => [
      cx([0, y, 0.02], [w - 0.08, 0.02, 0.34], 'escuro'),
      ...pilha(5, `frasco${k}`, (i) => cil([-w * 0.36 + i * w * 0.18, y + 0.1, 0.05], [0.04, 0.18], ['destaque', 'recorte', 'luz', 'destaque+fundo:0.5'][(i + k) % 4])),
    ]),
  ],
  cruz: (): Prim[] => [cx([0, 0, 0], [0.5, 0.14, 0.04], 'destaque'), cx([0, 0, 0], [0.14, 0.5, 0.04], 'destaque')],
  planta: (): Prim[] => [
    cil([0, 0.16, 0], [0.13, 0.32], 'escuro'), cil([0, 0.34, 0], [0.12, 0.04], 'chao', { l: -0.2 }),
    ...[0, 1, 2, 3, 4].map((i) => esf([Math.sin(i * 2.4) * 0.12, 0.52 + (i % 3) * 0.12, Math.cos(i * 2.4) * 0.1], [0.14, 0.2, 0.1], 'natFolha', { l: -0.04 + (i % 2) * 0.06 })),
  ],
};

/** Segmentos (casam por palavra no `cenario`, sem acento; o primeiro da lista que casar vence). Posições: x lateral, z para trás
 * (personagem em z=0, parede em z=-3,2); o balcão fica atrás do personagem, a 1,7 m. */
export const SEGMENTOS: Segmento[] = [
  { nome: 'padaria', re: /padaria|confeitaria|panificadora|doceria|\bpaes?\b|bolo/, pecas: [
    { o: 'letreiro', x: 0, y: 2.55, z: -3.05, w: 1.5 }, { o: 'estantePaes', x: 0.85, z: -3.0, w: 1.5 },
    { o: 'balcao', x: 0, z: -1.7, w: 2.7 }, { o: 'cestaPaes', x: -0.7, y: 1.05, z: -1.7 }, { o: 'vitrine', x: 0.7, y: 1.05, z: -1.7, w: 1.1 },
    { o: 'pendente', x: -0.9, y: 2.3, z: -1.5 }, { o: 'pendente', x: 0, y: 2.45, z: -1.5 }, { o: 'pendente', x: 0.9, y: 2.3, z: -1.5 },
  ] },
  { nome: 'escritorio', re: /escritorio|office|coworking|contabil|advocacia|home office/, pecas: [
    { o: 'estantePastas', x: -0.95, z: -3.0, w: 1.4 }, { o: 'quadro', x: 0.8, y: 1.9, z: -3.1, w: 1.0 },
    { o: 'mesa', x: 0, z: -1.5, w: 1.8 }, { o: 'cadeira', x: 0.3, z: -0.9, giro: Math.PI }, { o: 'planta', x: 1.1, z: -2.5 },
  ] },
  { nome: 'loja-de-roupas', re: /roupa|moda\b|boutique|vestuario|confeccao|loja de (?:camis|vestido|calc)/, pecas: [
    { o: 'gondola', x: -0.95, z: -3.0, w: 1.3 }, { o: 'espelho', x: 0.95, z: -3.05 },
    { o: 'arara', x: -0.35, z: -1.8, w: 1.6 }, { o: 'manequim', x: 1.05, z: -1.9 }, { o: 'planta', x: 1.35, z: -2.6 },
  ] },
  { nome: 'consultorio', re: /consultorio|clinica|medic[oa]|dentista|odonto|psicolog|fisioterap|saude/, pecas: [
    { o: 'cruz', x: 0.2, y: 2.15, z: -3.1 }, { o: 'armarioVidro', x: -1.0, z: -3.0, w: 1.1 },
    { o: 'maca', x: 0.5, z: -2.3, giro: 0 }, { o: 'mesa', x: -0.2, z: -1.3, w: 1.4 }, { o: 'cadeira', x: 0.35, z: -0.8, giro: Math.PI }, { o: 'planta', x: 1.3, z: -2.9 },
  ] },
];

const normaliza = (t?: string) => (t ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
/** Segmento do texto `cenario`, ou undefined. */
export const escolherSegmento = (cenario?: string) => SEGMENTOS.find((s) => s.re.test(normaliza(cenario)));

const Peca3D: React.FC<{ prim: Prim; p: Paleta }> = ({ prim: s, p }) => {
  const c = cor(p, s.c === 'vidro' ? 'recorte+fundo2:0.5' : s.c, s.l ?? 0);
  const geo = s.f === 'caixa' ? <boxGeometry args={s.t as [number, number, number]} /> : s.f === 'cil' ? <cylinderGeometry args={[s.t[0], s.t[0], s.t[1], 20]} />
    : s.f === 'cone' ? <coneGeometry args={[s.t[0], s.t[1], 20]} /> : s.f === 'toro' ? <torusGeometry args={[s.t[0], s.t[1], 10, 28]} /> : <sphereGeometry args={[1, 18, 12]} />;
  const mat = s.v === 'brilho' ? <meshBasicMaterial color={c} toneMapped={false} fog={false} />
    : s.v === 'vidro' ? <meshStandardMaterial color={c} transparent opacity={0.22} roughness={0.08} depthWrite={false} />
    : <meshStandardMaterial color={c} roughness={0.8} metalness={0} />;
  return (
    <mesh position={s.p} rotation={s.r ?? [0, 0, 0]} scale={s.f === 'esfera' ? (s.t as [number, number, number]) : 1} castShadow={s.v !== 'vidro' && s.v !== 'brilho'} receiveShadow={s.v !== 'brilho'}>
      {geo}{mat}
    </mesh>
  );
};

/** Os objetos do segmento, centrados em `foco`. `p` = paleta da cena (tokens da marca). */
export const Segmento3D: React.FC<{ seg: Segmento; p: Paleta; foco: number }> = ({ seg, p, foco }) => (
  <>
    {seg.pecas.map((pc, i) => (
      <group key={i} position={[foco + pc.x, pc.y ?? 0, pc.z]} rotation-y={pc.giro ?? 0}>
        {(OBJETOS[pc.o] as (w?: number) => Prim[])(pc.w).map((prim, j) => <Peca3D key={j} prim={prim} p={p} />)}
      </group>
    ))}
  </>
);
