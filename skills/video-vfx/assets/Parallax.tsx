// Parallax 2.5D de uma FOTO a partir do mapa de profundidade (profundidade.py, perto = claro): malha deslocada em Z e câmera
// que anda poucos centímetros em função do frame. Sem useFrame: tudo é função do frame (determinístico).
// Sem <Suspense> próprio: o ThreeCanvas já segura o render enquanto as texturas carregam (um Suspense interno solta o render antes).
// Limites: movimento pequeno (amplitude <= 0.06) — as bordas de oclusão esticam; mais que isso pede inpainting.
import React, {useMemo} from 'react';
import {AbsoluteFill, interpolate, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useLoader, useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {useVfxObrigatorio, type PlanoVfx} from './vfx';

type Mov = 'drift' | 'dolly' | 'orbita';

const Malha: React.FC<{foto: string; mapa: string; relevo: number; seg: number}> = ({foto, mapa, relevo, seg}) => {
  const [tf, td] = useLoader(THREE.TextureLoader, [staticFile(foto), staticFile(mapa)]);
  const geo = useMemo(() => {
    tf.colorSpace = THREE.SRGBColorSpace;
    const img = td.image as CanvasImageSource & {width: number; height: number};
    const c = document.createElement('canvas');
    c.width = img.width;
    c.height = img.height;
    const ctx = c.getContext('2d')!;
    ctx.filter = `blur(${Math.max(2, Math.round(c.width / 300))}px)`; // suaviza o mapa: menos espetos nas bordas de oclusão
    ctx.drawImage(img, 0, 0);
    const px = ctx.getImageData(0, 0, c.width, c.height).data;
    const aspecto = (tf.image as {width: number; height: number}).width / (tf.image as {width: number; height: number}).height;
    const g = new THREE.PlaneGeometry(aspecto, 1, Math.round(seg * aspecto), seg);
    const uv = g.attributes.uv, pos = g.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const x = Math.min(c.width - 1, Math.round(uv.getX(i) * (c.width - 1)));
      const y = Math.min(c.height - 1, Math.round((1 - uv.getY(i)) * (c.height - 1)));
      pos.setZ(i, (px[(y * c.width + x) * 4] / 255 - 0.5) * relevo); // perto (claro) vem para a câmera
    }
    pos.needsUpdate = true;
    g.computeVertexNormals();
    return g;
  }, [tf, td, relevo, seg]);
  return (
    <mesh geometry={geo} scale={1.18}>
      <meshBasicMaterial map={tf} toneMapped={false} />
    </mesh>
  );
};

/** `parallax`: foto de `plano.midia` + `profundidade` do manifesto. Em vídeo, rode a profundidade por quadro e use outro caminho (ver references). */
export const Parallax: React.FC<{
  plano: PlanoVfx; children?: React.ReactNode; movimento?: Mov; amplitude?: number; relevo?: number; fov?: number; segmentos?: number;
}> = ({plano, children, movimento = 'drift', amplitude = 0.035, relevo = 0.12, fov = 32, segmentos = 200}) => {
  const frame = useCurrentFrame();
  const {width, height, durationInFrames} = useVideoConfig();
  const dep = useVfxObrigatorio(plano.id, 'profundidade', `python3 <skills>/video-vfx/scripts/profundidade.py <foto> --projeto . --plano ${plano.id}`);
  if (!plano.midia || !/\.(png|jpe?g|webp)$/i.test(plano.midia)) return <>{children}</>;
  if (!dep) return null;
  const dur = Math.max(plano.duracao_frames ?? durationInFrames, 2);
  const p = interpolate(frame, [0, dur], [0, 1], {easing: Easing.inOut(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const dist = 0.5 / Math.tan((fov * Math.PI) / 360);
  const a = amplitude;
  const cam: [number, number, number] =
    movimento === 'dolly' ? [0, 0, dist - a * 2 * p]
    : movimento === 'orbita' ? [Math.sin(p * Math.PI * 2) * a, Math.cos(p * Math.PI * 2) * a * 0.5, dist]
    : [interpolate(p, [0, 1], [-a, a]), interpolate(p, [0, 1], [a * 0.3, -a * 0.3]), dist];
  return (
    <AbsoluteFill>
      <ThreeCanvas width={width} height={height} camera={{fov, position: cam, near: 0.01, far: 20, aspect: width / height}} gl={{antialias: true}}
        onCreated={({camera}) => camera.lookAt(0, 0, 0)} style={{width, height}}>
        <CameraOlhaOrigem pos={cam} />
        <Malha foto={plano.midia} mapa={dep.arquivo} relevo={relevo} seg={segmentos} />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};

/** Mantém a câmera no frame atual apontando para a origem (a câmera do r3f não segue props de posição depois de criada). */
const CameraOlhaOrigem: React.FC<{pos: [number, number, number]}> = ({pos}) => {
  const {camera} = useThree();
  camera.position.set(...pos);
  camera.lookAt(0, 0, 0);
  camera.updateMatrixWorld();
  return null;
};
