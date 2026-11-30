// Acabamento GPU (@remotion/effects): Finishing, GlitchHit, Graded, ShinySweep, LightLeak, RackFocus, TextBehind.
import React from 'react';
import {AbsoluteFill, HtmlInCanvas, Solid, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Video} from '@remotion/media';
import {glow} from '@remotion/effects/glow';
import {noise} from '@remotion/effects/noise';
import {vignette} from '@remotion/effects/vignette';
import {colorCorrection} from '@remotion/effects/color-correction';
import {lut} from '@remotion/effects/lut';
import {curves} from '@remotion/effects/curves';
import {chromaticAberration} from '@remotion/effects/chromatic-aberration';
import {lightLeak} from '@remotion/effects/light-leak';
import {shine} from '@remotion/effects/shine';
import {CLAMP, EASE} from './motion';
import {TEMA} from '../tema';

/** Base de todo efeito GPU: HtmlInCanvas em tela cheia, com filhos num quadro posicionado (SafeArea/AbsoluteFill funcionam dentro). */
export const Gpu: React.FC<{effects: React.ComponentProps<typeof HtmlInCanvas>['effects']; children: React.ReactNode}> = ({effects, children}) => {
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill>
      <HtmlInCanvas width={width} height={height} effects={effects}>
        <div style={{position: 'relative', width, height}}>{children}</div>
      </HtmlInCanvas>
    </AbsoluteFill>
  );
};

/** Pós-processamento do grupo: glow só nos claros + aberração leve + LUT da marca (`cube`, string .cube) + grão vivo (seed=frame) + vinheta.
 * Os valores padrão são o `look` do tema; envolva a cena inteira (um por cena, não por camada). */
export const Finishing: React.FC<{children: React.ReactNode; glowAmount?: number; grain?: number; vignetteAmount?: number; cube?: string | null}> = ({
  children,
  glowAmount = TEMA.look.brilho,
  grain = TEMA.look.grao,
  vignetteAmount = TEMA.look.vinheta,
  cube,
}) => {
  const frame = useCurrentFrame();
  return (
    <Gpu
      effects={[
        glow({radius: 20, intensity: glowAmount, threshold: 0.8}),
        chromaticAberration({amount: 1.5, angle: 0}),
        ...(cube ? [lut({content: cube})] : []),
        noise({amount: grain, premultiply: true, seed: frame}),
        vignette({amount: vignetteAmount, radius: 0.6, feather: 0.4}),
      ]}
    >
      {children}
    </Gpu>
  );
};

/** Glitch limpo no corte: aberração cromática sobe a `amount` px em 3 f e volta em 5 f (8 f no total) + grão. */
export const GlitchHit: React.FC<{children: React.ReactNode; hitFrame: number; amount?: number}> = ({children, hitFrame, amount = 14}) => {
  const frame = useCurrentFrame();
  const a = interpolate(frame, [hitFrame, hitFrame + 3, hitFrame + 8], [0, amount, 0], {...CLAMP, easing: EASE.outCubic});
  return <Gpu effects={a > 0.01 ? [chromaticAberration({amount: a, angle: 0}), noise({amount: 0.2 * (a / amount), premultiply: true, seed: frame})] : []}>{children}</Gpu>;
};

/** Vídeo com grade unificada: correção → curva S → LUT (.cube como string, opcional) → vinheta → grão (look do tema). Mesma grade em todos os clipes. */
export const Graded: React.FC<{src: string; cube?: string | null; startFrom?: number}> = ({src, cube, startFrom = 0}) => {
  const frame = useCurrentFrame();
  return (
    <Video
      src={staticFile(src)}
      objectFit="cover"
      muted
      trimBefore={startFrom}
      style={{width: '100%', height: '100%'}}
      effects={[
        colorCorrection({exposure: 0.05, contrast: 1.08, highlights: -0.15, shadows: 0.08, temperature: 0.05, vibrance: 0.2}),
        curves({points: [[0, 0], [0.25, 0.22], [0.75, 0.8], [1, 1]]}),
        ...(cube ? [lut({content: cube})] : []),
        vignette({amount: TEMA.look.vinheta}),
        noise({amount: TEMA.look.grao, premultiply: true, seed: frame}),
      ]}
    />
  );
};

/** Brilho que varre o conteúdo (metal polido, selo, logo). Progresso 0→1 entre `start` e `start+dur`. */
export const ShinySweep: React.FC<{children: React.ReactNode; start?: number; dur?: number; angle?: number}> = ({children, start = 20, dur = 30, angle = 30}) => {
  const frame = useCurrentFrame();
  return <Gpu effects={[shine({progress: interpolate(frame, [start, start + dur], [0, 1], {...CLAMP, easing: EASE.inOutCubic}), angle})]}>{children}</Gpu>;
};

/** Camada de light leak (use dentro de TransitionSeries.Overlay ou sobre um corte; screen). */
export const LightLeak: React.FC<{seed?: number; hueShift?: number}> = ({seed = 3, hueShift = 20}) => {
  const frame = useCurrentFrame();
  const {width, height, durationInFrames} = useVideoConfig();
  return <Solid width={width} height={height} effects={[lightLeak({seed, hueShift, progress: interpolate(frame, [0, durationInFrames - 1], [0, 1], CLAMP)})]} />;
};

/** Rack focus: desfoca e esmaece o que está fora de foco (staging). `focus` 0→1 anima o desfoque em `dur` f. */
export const RackFocus: React.FC<{children: React.ReactNode; start?: number; dur?: number; blur?: number; dim?: number}> = ({children, start = 0, dur = 14, blur = 10, dim = 0.5}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [start, start + dur], [0, 1], {...CLAMP, easing: EASE.inOutCubic});
  return <AbsoluteFill style={{filter: `blur(${p * blur}px)`, opacity: 1 - p * (1 - dim)}}>{children}</AbsoluteFill>;
};

/** Texto ATRÁS da pessoa: fundo (vídeo original ou base) → texto → frente (vídeo com alpha do video-vfx/@remotion/video-matting). */
export const TextBehind: React.FC<{fundo: React.ReactNode; frente: React.ReactNode; children: React.ReactNode}> = ({fundo, frente, children}) => (
  <AbsoluteFill style={{isolation: 'isolate'}}>
    <AbsoluteFill>{fundo}</AbsoluteFill>
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', color: TEMA.cores.texto, fontFamily: TEMA.fontes.titulo}}>{children}</AbsoluteFill>
    <AbsoluteFill>{frente}</AbsoluteFill>
  </AbsoluteFill>
);
