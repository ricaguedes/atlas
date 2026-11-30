import React, { useMemo } from 'react';
import * as THREE from 'three';
import { random, useCurrentFrame, useVideoConfig } from 'remotion';
import { PresetCenario } from './tipos';
import { disco, mistura as mist, tom } from './util3d';
import { NATURAL, Segmento3D, escolherSegmento } from './segmentos';

/** Cores do cenário, todas derivadas dos tokens da marca (ver Cenario.tsx). */
export type Paleta = { zenite: string; horizonte: string; chao: string; destaque: string; luzChave: string; luzRecorte: string; fundo: string; fundo2: string };
type PP = { p: Paleta; foco: number; raio: number; seed: string };

const r = (seed: string, i: number | string) => random(`${seed}-${i}`);
const std = (c: string, rug = 0.9) => <meshStandardMaterial color={c} roughness={rug} metalness={0} />;
const useT = () => { const f = useCurrentFrame(), { fps } = useVideoConfig(); return f / fps; };

/** Discos de luz desfocados ao fundo (bokeh): flutuam devagar, posição sorteada pela semente. */
const Bokeh: React.FC<{ p: Paleta; foco: number; seed: string; n: number; z: [number, number]; y: [number, number]; larg: number; cores: string[]; aditivo?: boolean; op?: number }> = ({ foco, seed, n, z, y, larg, cores, aditivo, op = 0.4 }) => {
  const t = useT();
  const mats = useMemo(() => cores.map((c) => disco(c)), [cores.join()]);
  return <>{Array.from({ length: n }, (_, i) => {
    const zz = z[0] + (z[1] - z[0]) * r(seed, `bz${i}`), tam = 0.5 + 1.4 * r(seed, `bs${i}`) + Math.abs(zz) * 0.05;
    return (
      <mesh key={i} position={[foco + (r(seed, `bx${i}`) - 0.5) * larg * (1 + Math.abs(zz) * 0.12) + Math.sin(t * 0.3 + i) * 0.08, y[0] + (y[1] - y[0]) * r(seed, `by${i}`) + Math.sin(t * 0.4 + i * 2) * 0.05, zz]}>
        <planeGeometry args={[tam, tam]} />
        <meshBasicMaterial map={mats[i % mats.length]} transparent opacity={op * (0.5 + 0.5 * r(seed, `bo${i}`))} depthWrite={false} fog={false} toneMapped={false} blending={aditivo ? THREE.AdditiveBlending : THREE.NormalBlending} />
      </mesh>);
  })}</>;
};

const Estudio: React.FC<PP> = ({ p, foco, raio, seed }) => {
  const t = useT();
  const halo = useMemo(() => disco(mist(p.luzRecorte, p.fundo2, 0.35), 0.75), [p]);
  // cartões translúcidos em camadas (profundidade sem poluir): tons vizinhos do fundo, levemente girados
  const cartoes: [number, number, number, number, number, number][] = [[-1.7, 3.4, 1.1, -6.0, 0.25, 0.3], [-0.55, 2.4, 0.8, -7.0, -0.15, 0.55], [1.25, 3.0, 1.0, -6.5, -0.2, 0.2], [2.3, 4.0, 1.3, -8.0, 0.1, 0.7]];
  return (
    <>
      <mesh position={[foco, 1.6, -7]}><planeGeometry args={[11, 11]} /><meshBasicMaterial map={halo} transparent depthWrite={false} fog={false} toneMapped={false} /></mesh>
      {cartoes.map(([x, h, w, z, giro, k], i) => (
        <mesh key={i} position={[foco + x, h / 2, z]} rotation-y={giro} castShadow receiveShadow>
          <boxGeometry args={[w, h, 0.06]} /><meshStandardMaterial color={mist(p.zenite, i % 2 ? p.destaque : p.luzRecorte, k * 0.4)} roughness={0.7} transparent opacity={0.8} />
        </mesh>))}
      <mesh position={[0, 0.02, 0]} receiveShadow><cylinderGeometry args={[raio + 0.5, raio + 0.5, 0.04, 64]} />{std(mist(p.chao, p.fundo2, 0.35), 0.8)}</mesh>
      <mesh rotation-x={-Math.PI / 2} position={[0, 0.042, 0]}><ringGeometry args={[raio + 0.45, raio + 0.5, 96]} /><meshBasicMaterial color={mist(p.destaque, p.chao, 0.35)} /></mesh>
      {[[-1.35, 2.3, -3.6, 0.15], [1.45, 1.5, -4.2, 0.22], [0.95, 3.0, -5.2, 0.12], [-1.1, 0.9, -4.8, 0.1]].map(([x, y, z, s], i) => (
        <mesh key={i} position={[foco + x, y + Math.sin(t * 0.7 + i * 2) * 0.06, z]} castShadow><icosahedronGeometry args={[s, 1]} />{std(mist(p.destaque, p.fundo2, i * 0.2), 0.55)}</mesh>))}
      <Bokeh p={p} foco={foco} seed={seed} n={18} z={[-12, -8]} y={[0.4, 4.5]} larg={9} cores={[p.luzRecorte, p.luzChave, p.destaque]} op={0.4} />
    </>);
};

const Externo: React.FC<PP> = ({ p, foco, seed }) => {
  const t = useT();
  const sol = useMemo(() => disco(p.luzChave, 0.5), [p]);
  const morros = useMemo(() => [
    { z: -62, cor: mist(p.horizonte, p.destaque, 0.3), h: 9 }, { z: -42, cor: mist(p.horizonte, p.chao, 0.5), h: 6 }, { z: -26, cor: tom(mist(p.chao, p.destaque, 0.2), 0, 0, 0.02), h: 3.6 },
  ].map(({ z, cor, h }, li) => {
    const s = new THREE.Shape(); s.moveTo(-90, -1);
    for (let i = 0; i <= 60; i++) { const x = -90 + i * 3; s.lineTo(x, h * (0.55 + 0.3 * Math.sin(x * 0.07 + li * 2) + 0.15 * Math.sin(x * 0.17 + li))); }
    s.lineTo(90, -1); return { z, cor, g: new THREE.ShapeGeometry(s) };
  }), [p]);
  return (
    <>
      <mesh position={[foco + 16, 5, -85]}><planeGeometry args={[26, 26]} /><meshBasicMaterial map={sol} transparent depthWrite={false} fog={false} toneMapped={false} /></mesh>
      {morros.map((m, i) => <mesh key={i} position={[foco, 0, m.z]} geometry={m.g}><meshBasicMaterial color={m.cor} toneMapped={false} /></mesh>)}
      {Array.from({ length: 10 }, (_, i) => {
        const x = (i % 2 ? 1 : -1) * (1.6 + 5 * r(seed, `tx${i}`)), z = -6 - 14 * r(seed, `tz${i}`), h = 1.8 + 1.6 * r(seed, `th${i}`);
        return (
          <group key={i} position={[foco + x, 0, z]}>
            <mesh position={[0, h * 0.25, 0]} castShadow><cylinderGeometry args={[0.07, 0.1, h * 0.5, 8]} />{std(NATURAL.natMadeira)}</mesh>
            <mesh position={[0, h * 0.7, 0]} castShadow><icosahedronGeometry args={[h * 0.32, 1]} />{std(tom(NATURAL.natFolha, 0, 0, 0.1 * r(seed, `tc${i}`) - 0.04), 0.8)}</mesh>
          </group>);
      })}
      {Array.from({ length: 6 }, (_, i) => (
        <group key={i} position={[foco + ((i * 17 + t * 0.35) % 60) - 30, 13 + 6 * r(seed, `cy${i}`), -55 - 10 * r(seed, `cz${i}`)]} scale={[1, 0.38, 1]}>
          {[0, 3.2, -3].map((dx, j) => <mesh key={j} position={[dx, 0, j * 0.2]}><sphereGeometry args={[3.4 - j * 0.6, 12, 8]} /><meshBasicMaterial color={p.fundo2} fog={false} toneMapped={false} transparent opacity={0.85} /></mesh>)}
        </group>))}
    </>);
};

/** Sala vazia: parede, rodapé, piso de madeira e tapete sob os personagens (base do `aconchegante` e do `interior`). */
const Sala: React.FC<PP & { leve?: boolean }> = ({ p, foco, raio, leve }) => {
  const parede = tom(mist(p.horizonte, p.destaque, leve ? 0.05 : 0.08), 0, 0.04, leve ? 0 : -0.1), madeira = tom(p.chao, 0, 0.02, -0.04); // leve: loja/escritório claros, os objetos se destacam
  return (
    <>
      <mesh position={[foco, 3.5, -3.2]} receiveShadow><planeGeometry args={[18, 7]} />{std(parede, 1)}</mesh>
      <mesh position={[foco, 0.5, -3.17]} receiveShadow><boxGeometry args={[18, 1.0, 0.06]} />{std(mist(parede, p.destaque, 0.35))}</mesh>
      <mesh rotation-x={-Math.PI / 2} position={[0, 0.003, -1]} receiveShadow><planeGeometry args={[18, 6]} />{std(madeira, 0.85)}</mesh>
      <mesh rotation-x={-Math.PI / 2} position={[0, 0.008, 0]} receiveShadow><circleGeometry args={[raio + 0.7, 64]} />{std(mist(p.chao, p.destaque, 0.4), 1)}</mesh>
    </>);
};

/** Sala + objetos do segmento citado no `cenario` (padaria, escritório, loja de roupas, consultório). */
const Interior: React.FC<PP> = ({ p, foco, raio, seed }) => {
  const seg = escolherSegmento(seed);
  return <><Sala p={p} foco={foco} raio={raio} seed={seed} leve />{seg ? <Segmento3D seg={seg} p={p} foco={foco} /> : null}</>;
};

const Aconchegante: React.FC<PP> = ({ p, foco, raio, seed }) => {
  const brilho = useMemo(() => disco(p.luzChave, 0.9), [p]);
  const madeira = tom(p.chao, 0, 0.03, -0.1);
  const livros = [NATURAL.natFruta, NATURAL.natPao, NATURAL.natFolha, NATURAL.natMadeira, NATURAL.natPapel, NATURAL.natFruta]; // livros: cores naturais fixas
  return (
    <>
      <Sala p={p} foco={foco} raio={raio} seed={seed} />
      {/* janela com luz entrando */}
      <mesh position={[foco - 1.15, 1.95, -3.1]}><planeGeometry args={[7, 7]} /><meshBasicMaterial map={brilho} transparent depthWrite={false} blending={THREE.AdditiveBlending} opacity={0.3} fog={false} toneMapped={false} /></mesh>
      <mesh position={[foco - 1.15, 1.95, -3.12]}><planeGeometry args={[1.0, 1.5]} /><meshBasicMaterial color={mist(p.luzChave, p.fundo2, 0.5)} fog={false} toneMapped={false} /></mesh>
      {[[0, 0.78, 1.1, 0.07], [0, -0.78, 1.1, 0.07], [-0.52, 0, 0.07, 1.6], [0.52, 0, 0.07, 1.6], [0, 0, 0.05, 1.5]].map(([x, y, w, h], i) => (
        <mesh key={i} position={[foco - 1.15 + x, 1.95 + y, -3.08]}><boxGeometry args={[w, h, 0.05]} />{std(mist(p.fundo2, p.destaque, 0.3))}</mesh>))}
      {/* estante com livros e planta */}
      <mesh position={[foco + 1.15, 1.45, -3.0]} castShadow receiveShadow><boxGeometry args={[1.3, 0.05, 0.3]} />{std(madeira)}</mesh>
      {livros.map((c, i) => { const h = 0.22 + 0.12 * r(seed, `lh${i}`); return (
        <mesh key={i} position={[foco + 0.7 + i * 0.075, 1.475 + h / 2, -3.0]} castShadow><boxGeometry args={[0.06, h, 0.2]} />{std(c, 0.7)}</mesh>); })}
      <mesh position={[foco + 1.65, 1.58, -3.0]} castShadow><cylinderGeometry args={[0.07, 0.055, 0.14, 12]} />{std(p.destaque)}</mesh>
      <mesh position={[foco + 1.65, 1.82, -3.0]} castShadow><icosahedronGeometry args={[0.16, 1]} />{std(NATURAL.natFolha, 0.8)}</mesh>
      {/* abajur de chão (luz quente) */}
      <mesh position={[foco + 1.95, 0.7, -2.2]} castShadow><cylinderGeometry args={[0.02, 0.02, 1.4, 8]} />{std(madeira)}</mesh>
      <mesh position={[foco + 1.95, 1.5, -2.2]}><cylinderGeometry args={[0.2, 0.28, 0.3, 24, 1, true]} /><meshBasicMaterial color={p.luzChave} side={THREE.DoubleSide} /></mesh>
      <pointLight position={[foco + 1.8, 1.5, -1.9]} color={p.luzChave} intensity={2.5} distance={7} decay={2} />
      {/* varal de luzinhas */}
      {Array.from({ length: 12 }, (_, i) => { const x = -2.4 + i * 0.44, y = 3.3 - 0.28 * Math.sin((i / 11) * Math.PI); return (
        <mesh key={i} position={[foco + x, y, -3.1]}><sphereGeometry args={[0.035, 8, 8]} /><meshBasicMaterial color={p.luzChave} fog={false} toneMapped={false} /></mesh>); })}
      <Bokeh p={p} foco={foco} seed={seed} n={14} z={[-3.0, -2.9]} y={[2.5, 3.6]} larg={5} cores={[p.luzChave]} aditivo op={0.5} />
    </>);
};

export const PROPS: Record<PresetCenario, React.FC<PP>> = { estudio: Estudio, 'ambiente-externo': Externo, aconchegante: Aconchegante, interior: Interior };
