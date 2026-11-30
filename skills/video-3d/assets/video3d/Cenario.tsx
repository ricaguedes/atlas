import React, { useLayoutEffect, useMemo } from 'react';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { Marca, PresetCenario } from './tipos';
import { Paleta, PROPS } from './props';
import { disco, gradiente, mistura, tom } from './util3d';
import { escolherSegmento } from './segmentos';

/** Escolhe o preset pelo campo `cenario` do shotlist (texto livre; sem casar, usa estudio). */
export function escolherPreset(nome?: string): PresetCenario {
  const n = (nome ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  if (escolherSegmento(nome)) return 'interior'; // negócio citado (padaria, escritório...): sala + objetos do segmento
  if (/extern|exterior|parque|rua|jardim|praia|natureza|ar livre|campo|cidade|ambiente/.test(n)) return 'ambiente-externo';
  if (/aconcheg|casa|sala|quarto|cafe|interno|lar\b|escritorio|home|cozinha|loja/.test(n)) return 'aconchegante';
  return 'estudio';
}

type Props = { marca: Marca; preset: PresetCenario; xs: number[]; foco: number; seed: string };

/** Cenário: céu em gradiente, chão com névoa e sombra de contato, props com profundidade por preset, luz de 3 pontos com recorte. Tons só da marca. */
export const Cenario: React.FC<Props> = ({ marca, preset, xs, foco, seed }) => {
  const { gl, scene } = useThree();
  const p: Paleta = useMemo(() => {
    const destaque = marca.destaque ?? tom(marca.luzRecorte, 0, 0.05, -0.08);
    const quente = preset === 'aconchegante' || preset === 'interior', ext = preset === 'ambiente-externo';
    return { // contraste por preset: o mesmo token da marca, mais saturado/escuro onde precisa de profundidade
      zenite: quente ? mistura(marca.fundo, marca.luzChave, 0.1) : tom(marca.fundo, 0, ext ? 0.18 : 0.1, ext ? -0.08 : -0.1),
      horizonte: quente ? mistura(marca.fundo2, marca.luzChave, 0.1) : ext ? mistura(marca.fundo2, marca.luzChave, 0.3) : tom(marca.fundo2, 0, 0, -0.03),
      chao: quente ? tom(mistura(marca.chao, marca.luzChave, 0.1), 0, 0, -0.06) : ext ? tom(marca.chao, 0, 0.12, -0.25) : tom(marca.chao, 0, 0.03, -0.08),
      destaque, luzChave: marca.luzChave, luzRecorte: marca.luzRecorte, fundo: marca.fundo, fundo2: marca.fundo2,
    };
  }, [marca, preset]);
  const branca = useMemo(() => mistura(p.luzChave, '#fff6ea', 0.6), [p]); // key/fill: branco levemente quente, nunca a cor da marca
  const ceu = useMemo(() => gradiente([[0, p.zenite], [0.5, p.horizonte], [1, p.horizonte]]), [p]);
  const sombra = useMemo(() => disco(tom(p.chao, 0, 0.04, -0.6), 0.7), [p]);
  const env = useMemo(() => { const g = new THREE.PMREMGenerator(gl); const t = g.fromScene(new RoomEnvironment(), 0.04).texture; g.dispose(); return t; }, [gl]);
  useLayoutEffect(() => { scene.environmentIntensity = 0.22; }, [scene]);
  const Props = PROPS[preset];
  const raio = Math.max(1.1, ...xs.map((x) => Math.abs(x) + 0.7));
  return (
    <>
      <mesh renderOrder={-10}><sphereGeometry args={[70, 32, 16]} /><meshBasicMaterial map={ceu} side={THREE.BackSide} fog={false} depthWrite={false} toneMapped={false} /></mesh>
      <primitive object={env} attach="environment" />
      <fog attach="fog" args={[p.horizonte, preset === 'aconchegante' || preset === 'interior' ? 8 : 5, preset === 'ambiente-externo' ? 46 : 26]} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow><circleGeometry args={[70, 64]} /><meshStandardMaterial color={p.chao} roughness={0.95} metalness={0} /></mesh>
      {xs.map((x, i) => (
        <mesh key={i} rotation-x={-Math.PI / 2} position={[x, 0.004, 0.02]} renderOrder={-5}>
          <planeGeometry args={[1.5, 1.1]} /><meshBasicMaterial map={sombra} transparent depthWrite={false} opacity={0.55} />
        </mesh>
      ))}
      <Props p={p} foco={foco} raio={raio} seed={seed} />
      <hemisphereLight args={[mistura(p.zenite, '#ffffff', 0.6), mistura(p.chao, '#ffffff', 0.3), 0.5]} />
      {/* chave: branco quente, de cima e da frente-esquerda, sombra suave */}
      <directionalLight color={branca} intensity={preset === 'aconchegante' || preset === 'interior' ? 1.5 : 2.1} position={[foco - 2.4, 3.8, 3.4]} castShadow
        shadow-mapSize={[2048, 2048]} shadow-radius={6} shadow-bias={-0.0004} shadow-normalBias={0.02}
        shadow-camera-left={-3} shadow-camera-right={3} shadow-camera-top={3} shadow-camera-bottom={-3} shadow-camera-near={0.5} shadow-camera-far={14} />
      {/* preenchimento: neutro e fraco, lado oposto */}
      <directionalLight color={branca} intensity={0.65} position={[foco + 3, 1.8, 3]} />
      {/* recortes (rim): por trás, um de cada lado; a marca só aqui, em intensidade baixa */}
      <directionalLight color={p.luzRecorte} intensity={1.0} position={[foco + 2.2, 2.8, -3.2]} />
      <directionalLight color={branca} intensity={1.1} position={[foco - 2.6, 2.4, -2.6]} />
    </>
  );
};
