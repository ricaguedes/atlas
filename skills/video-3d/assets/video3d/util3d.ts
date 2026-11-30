import * as THREE from 'three';
import { Marca } from './tipos';

// Cores derivadas dos tokens da marca e texturas de canvas (determinísticas).
const cor = (c: string) => new THREE.Color(c);
export const mistura = (a: string, b: string, k: number) => '#' + cor(a).lerp(cor(b), k).getHexString();
/** Variação de um token da marca em matiz/saturação/luminosidade (nunca hex solto). */
export const tom = (c: string, dh = 0, ds = 0, dl = 0) => {
  const h = { h: 0, s: 0, l: 0 }; cor(c).getHSL(h);
  return '#' + new THREE.Color().setHSL((h.h + dh + 1) % 1, THREE.MathUtils.clamp(h.s + ds, 0, 1), THREE.MathUtils.clamp(h.l + dl, 0, 1)).getHexString();
};
const rgba = (c: string, a: number) => { const k = cor(c); return `rgba(${Math.round(k.r * 255)},${Math.round(k.g * 255)},${Math.round(k.b * 255)},${a})`; };

const textura = (c: HTMLCanvasElement) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
export const gradiente = (stops: [number, string][]) => {
  const c = document.createElement('canvas'); c.width = 4; c.height = 256;
  const x = c.getContext('2d')!, g = x.createLinearGradient(0, 0, 0, 256); stops.forEach(([p, k]) => g.addColorStop(p, k)); x.fillStyle = g; x.fillRect(0, 0, 4, 256);
  return textura(c);
};
/** Disco suave (centro opaco, borda transparente): sombra de contato, brilho de fundo, bokeh. */
export const disco = (k: string, miolo = 1) => {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d')!, g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  g.addColorStop(0, rgba(k, miolo)); g.addColorStop(0.55, rgba(k, miolo * 0.55)); g.addColorStop(1, rgba(k, 0)); x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  return textura(c);
};


/** Cor com saturação e luminosidade fixas (mantém só o matiz do token). */
export const matiz = (c: string, s: number, l: number) => { const h = { h: 0, s: 0, l: 0 }; cor(c).getHSL(h); return '#' + new THREE.Color().setHSL(h.h, s, l).getHexString(); };
/** Limita a saturação de um token (acento da marca sem queimar a cena). */
const limitaS = (c: string, max: number) => { const h = { h: 0, s: 0, l: 0 }; cor(c).getHSL(h); return '#' + new THREE.Color().setHSL(h.h, Math.min(h.s, max), h.l).getHexString(); };

/** Deriva os tokens da cena 3D do tema da marca (`tema.ts`: fundo, marca, destaque, texto). 60-30-10: fundo/parede NEUTROS (matiz da marca,
 * saturação 10-25%, claros; escuros se o tema é escuro), chão um pouco mais escuro, acento (marca/destaque) só nos objetos e no recorte.
 * A luz chave/preenchimento é branco levemente quente, nunca a cor da marca. */
export function marcaDeTema(c: { fundo: string; marca: string; destaque?: string; texto?: string }): Marca {
  const l = { h: 0, s: 0, l: 0 }; cor(c.fundo).getHSL(l);
  const claro = l.l > 0.5, m = c.marca;
  return {
    fundo: matiz(m, 0.22, claro ? 0.8 : 0.16), fundo2: matiz(m, 0.24, claro ? 0.9 : 0.24), chao: matiz(m, 0.26, claro ? 0.58 : 0.11),
    luzChave: mistura('#fff6ea', m, 0.04), luzRecorte: limitaS(c.destaque ?? m, 0.7), destaque: limitaS(m, 0.62),
  };
}
