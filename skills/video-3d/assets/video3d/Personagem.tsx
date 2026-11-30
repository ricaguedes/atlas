import React, { useLayoutEffect } from 'react';
import * as THREE from 'three';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { Rig, aplicar } from './rig';
import { QuadroVisema } from './tipos';

export type PersonagemProps = {
  rig: Rig; // vindo de lerPersonagem() (o Plano3D cuida disso)
  acao: string; // ação do shotlist (chave de elenco.animacoes)
  expressao?: string; // feliz | triste | bravo | surpreso | neutro
  posicao: [number, number, number];
  giroY?: number;
  quadros: QuadroVisema[]; // visemas deste personagem, frames ABSOLUTOS do vídeo
  inicioFrame: number; // frame absoluto onde o plano começa (frame local + inicio = frame absoluto)
  olharPara?: THREE.Vector3; // ponto do mundo (ex.: a câmera)
  seed?: string;
  duracao?: number; // frames do plano (gestos terminam antes do corte)
};

/** Personagem como função pura do frame. Sem useFrame, sem estado entre frames. */
export const Personagem: React.FC<PersonagemProps> = ({ rig, acao, expressao, posicao, giroY = 0, quadros, inicioFrame, olharPara, seed, duracao }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const modelo = rig.modelo;
  useLayoutEffect(() => {
    let olhar;
    if (olharPara) {
      const cab = new THREE.Vector3(posicao[0], posicao[1] + modelo.alturaCabeca, posicao[2]);
      const d = olharPara.clone().sub(cab);
      olhar = { yaw: THREE.MathUtils.clamp(Math.atan2(d.x, d.z) - giroY, -0.8, 0.8), pitch: THREE.MathUtils.clamp(-Math.atan2(d.y, Math.hypot(d.x, d.z)), -0.5, 0.5) };
    }
    aplicar(rig, { frame, fps, frameAbs: inicioFrame + frame, acao, expressao, quadros, seed: seed ?? rig.modelo.raiz.name ?? 'p', olhar, duracao });
  }, [rig, frame, fps, acao, expressao, quadros, inicioFrame, olharPara, seed, posicao, giroY, modelo.alturaCabeca, duracao]);
  return (
    <group position={posicao} rotation-y={giroY}>
      <primitive object={modelo.raiz} />
    </group>
  );
};
