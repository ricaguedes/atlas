// Match-move: objeto 3D (GLB) sobre o vídeo com a câmera real do COLMAP (colmap_camera.py -> camera.json no manifesto).
// O vídeo (children) fica atrás; o ThreeCanvas transparente por cima segue a câmera quadro a quadro (posição linear, quaternion slerp).
// Escala e "chão" do COLMAP são arbitrários: o objeto nasce no centro da nuvem de pontos; calibre `escala`, `posicao` e `rotacao` olhando
// um still. `mundo="colmap"` gira o objeto 180° em X para o "em pé" do GLB casar com o "para cima" da câmera. Sem useFrame, sem Suspense
// próprio (o ThreeCanvas segura o render).
import React, {useMemo} from 'react';
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useLoader, useThree} from '@react-three/fiber';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import * as THREE from 'three';
import {useVfx, useVfxJson, type PlanoVfx} from './vfx';

export type CameraJson = {width: number; height: number; fovY: number; cena?: {centro: [number, number, number]; raio: number} | null; frames: {t: number; position: [number, number, number]; quaternion: [number, number, number, number]}[]};

/** Câmera no instante t (s): interpola entre as amostras (3 fps -> fps do vídeo). */
export const cameraEm = (c: CameraJson, t: number) => {
  const f = c.frames;
  if (t <= f[0].t) return {p: new THREE.Vector3(...f[0].position), q: new THREE.Quaternion(...f[0].quaternion)};
  const last = f[f.length - 1];
  if (t >= last.t) return {p: new THREE.Vector3(...last.position), q: new THREE.Quaternion(...last.quaternion)};
  let i = 0;
  while (f[i + 1].t < t) i++;
  const k = (t - f[i].t) / (f[i + 1].t - f[i].t);
  return {
    p: new THREE.Vector3(...f[i].position).lerp(new THREE.Vector3(...f[i + 1].position), k),
    q: new THREE.Quaternion(...f[i].quaternion).slerp(new THREE.Quaternion(...f[i + 1].quaternion), k),
  };
};

const Rig: React.FC<{cam: CameraJson; t: number; aspecto: number}> = ({cam, t, aspecto}) => {
  const {camera} = useThree();
  const c = camera as THREE.PerspectiveCamera;
  const {p, q} = cameraEm(cam, t);
  c.position.copy(p);
  c.quaternion.copy(q);
  c.fov = cam.fovY;
  c.aspect = aspecto;
  c.updateProjectionMatrix();
  c.updateMatrixWorld();
  return null;
};

/** GLB normalizado (centrado, maior lado = 1) e posto no centro da nuvem do COLMAP; `tamanho` em unidades do COLMAP. */
const Modelo: React.FC<{src: string; centro: [number, number, number]; tamanho: number; rotacao: [number, number, number]; flip: boolean}> = ({src, centro, tamanho, rotacao, flip}) => {
  const gltf = useLoader(GLTFLoader, src);
  const {cena, k} = useMemo(() => {
    const c = gltf.scene.clone(true);
    const box = new THREE.Box3().setFromObject(c);
    const sz = box.getSize(new THREE.Vector3());
    c.position.sub(box.getCenter(new THREE.Vector3()));
    return {cena: c, k: 1 / (Math.max(sz.x, sz.y, sz.z) || 1)};
  }, [gltf]);
  return (
    <group position={centro}>
      <group rotation={flip ? [Math.PI, 0, 0] : [0, 0, 0]}>
        <group scale={tamanho * k} rotation={rotacao}>
          <primitive object={cena} />
        </group>
      </group>
    </group>
  );
};

/** `match-move`: `modelo` = GLB em caminho do contrato (ex.: gerado/vfx/p05_objeto_v01.glb). Por padrão o objeto fica no centro da
 * nuvem de pontos com tamanho 0.6 × raio da cena; `escala` multiplica isso, `posicao` soma ao centro (unidades do COLMAP). */
export const MatchMove: React.FC<{
  plano: PlanoVfx; children: React.ReactNode; modelo?: string; posicao?: [number, number, number]; escala?: number;
  rotacao?: [number, number, number]; mundo?: 'colmap' | 'livre'; luz?: number;
}> = ({plano, children, modelo, posicao = [0, 0, 0], escala = 1, rotacao = [0, 0, 0], mundo = 'colmap', luz = 1.4}) => {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const {dado: cam} = useVfxJson<CameraJson>(plano.id, 'camera', `python3 <skills>/video-vfx/scripts/colmap_camera.py video <midia> --projeto . --plano ${plano.id}`);
  const obj = useVfx(plano.id, 'objeto');
  if (obj === undefined || !cam) return <>{children}</>; // manifesto/câmera ainda carregando (o render segue preso)
  const src = modelo ?? (obj?.arquivo?.endsWith('.glb') ? obj.arquivo : undefined);
  if (!src) throw new Error(`MatchMove: plano ${plano.id} sem modelo (prop modelo = GLB do captura3d.py glb ou fal_run image-to-3D)`);
  const ctr = cam.cena?.centro ?? [0, 0, 0];
  return (
    <AbsoluteFill>
      <AbsoluteFill>{children}</AbsoluteFill>
      <AbsoluteFill>
      <ThreeCanvas width={width} height={height} camera={{fov: cam.fovY, near: 0.01, far: 1000}} gl={{alpha: true}} style={{width, height}}>
        <Rig cam={cam} t={frame / fps} aspecto={width / height} />
        <ambientLight intensity={luz} />
        <directionalLight position={[3, 5, 4]} intensity={luz * 1.2} />
        <Modelo src={src.startsWith('http') ? src : staticFile(src)} flip={mundo === 'colmap'} rotacao={rotacao}
          centro={[ctr[0] + posicao[0], ctr[1] + posicao[1], ctr[2] + posicao[2]]} tamanho={escala * 0.6 * (cam.cena?.raio ?? 1)} />
      </ThreeCanvas>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
