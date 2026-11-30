// Shape layers: trimPath (start/end como no AE), LogoReveal (stroke→fill), MorphShape, FollowPath.
import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {evolvePath, getBoundingBox, getLength, getPointAtLength, getTangentAtLength, interpolatePath, translatePath} from '@remotion/paths';
import {makeCircle, makeStar} from '@remotion/shapes';
import {CLAMP, EASE} from './motion';
import {TEMA} from '../tema';

/** Trim Paths do AE: devolve strokeDasharray/Offset para mostrar só o trecho [start,end] (0–1) do path. */
export const trimPath = (path: string, start: number, end: number) => {
  const len = getLength(path);
  const a = Math.max(0, Math.min(1, start)) * len;
  const b = Math.max(0, Math.min(1, end)) * len;
  return {strokeDasharray: `${Math.max(0, b - a)} ${len + 1}`, strokeDashoffset: -a, visible: b - a > 0.5};
};

/** Logo reveal: contorno desenha (36 f) → preenchimento entra → contorno some. path em viewBox 0 0 200 200. */
export const LogoReveal: React.FC<{path?: string; fill?: string; stroke?: string; size?: number; start?: number}> = ({
  path = TEMA.logoPath,
  fill = TEMA.cores.marca,
  stroke = TEMA.cores.texto,
  size = 520,
  start = 0,
}) => {
  const f = useCurrentFrame() - start;
  const draw = interpolate(f, [0, 36], [0, 1], {...CLAMP, easing: EASE.inOutCubic});
  const fillO = interpolate(f, [30, 44], [0, 1], CLAMP);
  const sw = interpolate(f, [36, 50], [5, 0], CLAMP);
  return (
    <svg viewBox="0 0 200 200" width={size} height={size} style={{overflow: 'visible'}}>
      <path d={path} fill={fill} fillOpacity={fillO} />
      <path d={path} fill="none" stroke={stroke} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" {...evolvePath(draw, path)} />
    </svg>
  );
};

/** Estrela vira círculo (interpolatePath). Troque as duas formas por makeX(...) de @remotion/shapes. */
export const MorphShape: React.FC<{start?: number; dur?: number; color?: string}> = ({start = 0, dur = 30, color = TEMA.cores.marca}) => {
  const frame = useCurrentFrame();
  const a = makeStar({innerRadius: 90, outerRadius: 160, points: 5});
  const c = makeCircle({radius: 130});
  const bb = getBoundingBox(a.path);
  const b = {path: translatePath(c.path, bb.x1 + (bb.width - c.width) / 2, bb.y1 + (bb.height - c.height) / 2)}; // centraliza o círculo na estrela
  const p = interpolate(frame, [start, start + dur], [0, 1], {...CLAMP, easing: EASE.inOutExpo});
  return (
    <svg width={a.width} height={a.height} viewBox={`0 0 ${a.width} ${a.height}`}>
      <path d={interpolatePath(p, a.path, b.path)} fill={color} />
    </svg>
  );
};

/** Elemento que anda sobre um path orientado pela tangente (seta, ponto, avião). Coordenadas = px da tela. */
export const FollowPath: React.FC<{path: string; start?: number; dur?: number; children?: React.ReactNode}> = ({path, start = 0, dur = 60, children = '➤'}) => {
  const frame = useCurrentFrame();
  const len = getLength(path);
  const p = interpolate(frame, [start, start + dur], [0, 1], {...CLAMP, easing: EASE.inOutCubic});
  const pt = getPointAtLength(path, p * len);
  const tan = getTangentAtLength(path, p * len);
  if (!pt || !tan) return null;
  const angle = (Math.atan2(tan.y, tan.x) * 180) / Math.PI;
  return <div style={{position: 'absolute', left: pt.x, top: pt.y, translate: '-50% -50%', rotate: `${angle}deg`, fontSize: 64, color: TEMA.cores.destaque}}>{children}</div>;
};
