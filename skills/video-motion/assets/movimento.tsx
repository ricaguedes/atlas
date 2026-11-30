// Movimento e câmera: PunchIn (zoom no beat), Shake, useWiggle, AnticipateMove, MotionBlur, Camera25D/Layer25D.
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {noise2D} from '@remotion/noise';
import {HtmlInCanvasMotionBlur} from '@remotion/motion-blur';
import {CLAMP, EASE} from './motion';

/** Pulso 0→1 que cai exponencialmente após cada batida de `batidasMs` (`audio/batidas.json`: `fortes_ms` para o tempo forte). Sem overshoot. */
export const useBeatPulse = (batidasMs: number[], decayMs = 300) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const agora = (frame / fps) * 1000;
  let ultima = -1;
  for (const b of batidasMs) if (b <= agora) ultima = b;
  return ultima < 0 ? 0 : Math.exp(-(agora - ultima) / decayMs);
};

/** Zoom punch-in em cada batida de `batidasMs`. amount 0,04–0,08. */
export const PunchIn: React.FC<{children: React.ReactNode; batidasMs: number[]; amount?: number}> = ({children, batidasMs, amount = 0.06}) => {
  const pulse = useBeatPulse(batidasMs);
  return <AbsoluteFill style={{scale: 1 + amount * pulse, transformOrigin: '50% 45%'}}>{children}</AbsoluteFill>;
};

/** Wiggle do AE: ruído suave em [-amp, amp]. Câmera na mão: 0,5–1,2 Hz, 3–10 px. */
export const useWiggle = (freqHz: number, amp: number, seed: string | number = 'w') => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return noise2D(seed, (frame / fps) * freqHz, 0) * amp;
};

/** Tremor de impacto no `hitFrame`, decai em ~12–15 f (envelope exp(-t/6)); scale 1,04 esconde a borda. */
export const Shake: React.FC<{children: React.ReactNode; hitFrame: number; px?: number; hz?: number}> = ({children, hitFrame, px = 24, hz = 13}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame - hitFrame;
  const env = t < 0 ? 0 : Math.exp(-t / 6);
  const n = (k: string) => noise2D(k, (t / fps) * hz, 0) * env;
  return <AbsoluteFill style={{translate: `${n('sx') * px}px ${n('sy') * px}px`, rotate: `${n('sr') * 1.5}deg`, scale: 1.04}}>{children}</AbsoluteFill>;
};

/** Antecipação (recuo 4 f) + deslocamento com in-out + overshoot, por keyframes com array de easings (n−1). */
export const AnticipateMove: React.FC<{children: React.ReactNode; from?: number; distance?: number}> = ({children, from = 0, distance = 1000}) => {
  const frame = useCurrentFrame();
  const x = interpolate(frame, [from, from + 4, from + 14, from + 22], [0, -distance * 0.04, distance * 1.04, distance], {
    ...CLAMP,
    easing: [Easing.out(Easing.quad), EASE.inOutExpo, EASE.outCubic],
  });
  return <div style={{translate: `${x}px 0px`}}>{children}</div>;
};

/** Motion blur (shutter 180°, 8 amostras) para elemento rápido. Filhos DEVEM chamar useCurrentFrame(). */
export const MotionBlur: React.FC<{children: React.ReactNode; shutterAngle?: number; samples?: number}> = ({children, shutterAngle = 180, samples = 8}) => {
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill>
      <HtmlInCanvasMotionBlur width={width} height={height} samples={samples} shutterAngle={shutterAngle}>
        <div style={{position: 'relative', width, height}}>{children}</div>
      </HtmlInCanvasMotionBlur>
    </AbsoluteFill>
  );
};

const PERSPECTIVE = 1200;
/** Camada do 2.5D em profundidade z (px; negativo = fundo). A escala compensa a perspectiva: em repouso fica no tamanho de design. */
export const Layer25D: React.FC<{z: number; children: React.ReactNode}> = ({z, children}) => (
  <AbsoluteFill style={{transform: `translateZ(${z}px) scale(${(PERSPECTIVE - z) / PERSPECTIVE})`}}>{children}</AbsoluteFill>
);

/** Câmera 2.5D: dolly + pan + leve rotação sobre <Layer25D>. Fundo anda 15–30% do primeiro plano. */
export const Camera25D: React.FC<{children: React.ReactNode; start?: number; dur?: number; dolly?: number; pan?: number; rotY?: number}> = ({
  children,
  start = 0,
  dur = 90,
  dolly = 220,
  pan = 60,
  rotY = 4,
}) => {
  const frame = useCurrentFrame();
  const t = interpolate(frame, [start, start + dur], [0, 1], {...CLAMP, easing: EASE.inOutCubic});
  return (
    <AbsoluteFill style={{perspective: PERSPECTIVE, perspectiveOrigin: '50% 50%', overflow: 'hidden'}}>
      <AbsoluteFill style={{transformStyle: 'preserve-3d', transform: `translate3d(${interpolate(t, [0, 1], [-pan, pan])}px, 0px, ${t * dolly}px) rotateY(${interpolate(t, [0, 1], [-rotY, rotY])}deg)`}}>
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
