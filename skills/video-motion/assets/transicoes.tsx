// Transições. Regra do contrato: plano com transição de saída de T frames dura duracao_frames + T e o seguinte começa no seu inicio_frame
// (a transição não adianta a timeline). Quem usa `Cenas`/`WhipScenes`/`PairScenes` passa `duracao_frames` e o T é somado aqui dentro.
import React from 'react';
import {AbsoluteFill, interpolate} from 'remotion';
import type {TransitionPresentation, TransitionPresentationComponentProps} from '@remotion/transitions';
import {TransitionSeries, linearTiming, springTiming, type TransitionTiming} from '@remotion/transitions';
import {slide} from '@remotion/transitions/slide';
import {blurSlide} from '@remotion/transitions/blur-slide';
import {crossZoom} from '@remotion/transitions/cross-zoom';
import {pushCut} from '@remotion/transitions/push-cut';
import {fade} from '@remotion/transitions/fade';
import {CLAMP, DuracaoPlano, SPRING} from './motion';
import {LightLeak} from './efeitos';
import {TEMA} from '../tema';

/** Uma transição pronta: `T` = frames que ela ocupa (e que o plano de saída fica a mais na tela). */
export type Transicao = {T: number; presentation: TransitionPresentation<any>; timing: TransitionTiming; motionBlur?: {shutterAngle: number; samples: number}};
export type TransicaoNome = 'corte' | 'whip' | 'zoom' | 'fade';
export type Cena = {children: React.ReactNode; duracao_frames: number; saida?: TransicaoNome | Transicao};

type ZoomProps = {scale?: number};
const ZoomThroughComp: React.FC<TransitionPresentationComponentProps<ZoomProps>> = ({children, presentationDirection, presentationProgress: p, passedProps}) => {
  const k = passedProps.scale ?? 2.2;
  const out = presentationDirection === 'exiting';
  const s = out ? interpolate(p, [0, 1], [1, k]) : interpolate(p, [0, 1], [1 / k, 1]);
  const o = out ? interpolate(p, [0.4, 0.9], [1, 0], CLAMP) : interpolate(p, [0.2, 0.7], [0, 1], CLAMP);
  return <AbsoluteFill style={{scale: s, opacity: o}}>{children}</AbsoluteFill>;
};
/** Zoom-through em CSS puro (sem WebGL): sai crescendo, entra de longe. Use como presentation={zoomThrough()}. */
export const zoomThrough = (props: ZoomProps = {}): TransitionPresentation<ZoomProps> => ({component: ZoomThroughComp, props});

type Direcao = 'from-right' | 'from-left' | 'from-top' | 'from-bottom';
/** Whip pan: slide com mola seca + motion blur. T = 10. Mesma direção no vídeo todo. */
export const whip = (direction: Direcao = 'from-right'): Transicao => ({
  T: 10,
  presentation: slide({direction}),
  timing: springTiming({config: SPRING.snap, durationInFrames: 10, durationRestThreshold: 0.001}),
  motionBlur: {shutterAngle: 240, samples: 16},
});

/** As transições do contrato por nome (`transicao_saida` do shotlist). `corte` = nenhuma. */
export const TRANSICAO: Record<TransicaoNome, Transicao | null> = {
  corte: null,
  whip: whip(),
  zoom: {T: 10, presentation: zoomThrough(), timing: linearTiming({durationInFrames: 10})},
  fade: {T: 12, presentation: fade(), timing: linearTiming({durationInFrames: 12})},
};

/** Frames extras que o plano de saída fica na tela (0 para corte ou nome desconhecido). */
export const framesDaTransicao = (nome?: string | null) => TRANSICAO[(nome ?? 'corte') as TransicaoNome]?.T ?? 0;

const resolver = (s?: TransicaoNome | Transicao): Transicao | null => (typeof s === 'object' ? s : s ? TRANSICAO[s] ?? null : null);

/** Cenas em série. Cada cena dura `duracao_frames` na linha do tempo; a de saída com transição fica T frames a mais por dentro.
 * T maior que a cena vizinha é encurtado (Remotion não aceita). */
export const Cenas: React.FC<{cenas: Cena[]}> = ({cenas}) => {
  const n = cenas.length;
  const specs = cenas.map((c, i) => {
    const t = i < n - 1 ? resolver(c.saida) : null;
    if (!t) return null;
    const T = Math.min(t.T, c.duracao_frames, cenas[i + 1].duracao_frames);
    if (T < 1) return null;
    return T === t.T ? t : {...t, T, timing: linearTiming({durationInFrames: T})};
  });
  return (
    <TransitionSeries>
      {cenas.flatMap((c, i) => {
        const t = specs[i];
        const dur = c.duracao_frames + (t?.T ?? 0);
        return [
          <TransitionSeries.Sequence key={`s${i}`} durationInFrames={dur}>
            <DuracaoPlano.Provider value={dur}>{c.children}</DuracaoPlano.Provider>
          </TransitionSeries.Sequence>,
          ...(t ? [<TransitionSeries.Transition key={`t${i}`} presentation={t.presentation} timing={t.timing} motionBlur={t.motionBlur} />] : []),
        ];
      })}
    </TransitionSeries>
  );
};

/** Whip entre todas as cenas. `duracao_frames` de cada uma é o do shotlist: o T (10) é somado aqui. */
export const WhipScenes: React.FC<{cenas: Omit<Cena, 'saida'>[]; direction?: Direcao}> = ({cenas, direction = 'from-right'}) => (
  <Cenas cenas={cenas.map((c) => ({...c, saida: whip(direction)}))} />
);

/** Presets prontos (shader; preview exige Chrome 157+, render usa o Chromium embutido). */
export const PRESET = {
  whipBlur: {T: 14, presentation: blurSlide({direction: 'from-right', blur: 0.5}), timing: linearTiming({durationInFrames: 14})},
  zoomThrough: {T: 20, presentation: crossZoom({strength: 0.4}), timing: linearTiming({durationInFrames: 20})},
  pushCut: {
    T: 11,
    presentation: pushCut({cutProgress: 5 / 11, outgoingScale: 1.04, incomingStartScale: 1.04, incomingEndScale: 1.07, flashColor: TEMA.cores.texto, flashOpacity: 0.2, flashFrames: 2}),
    timing: linearTiming({durationInFrames: 11}),
  },
  fade: {T: 12, presentation: fade(), timing: linearTiming({durationInFrames: 12})},
} as const satisfies Record<string, Transicao>;

/** Duas cenas ligadas por um preset (ex.: PRESET.pushCut). A primeira soma o T do preset por dentro. */
export const PairScenes: React.FC<{a: Omit<Cena, 'saida'>; b: Omit<Cena, 'saida'>; preset: Transicao}> = ({a, b, preset}) => <Cenas cenas={[{...a, saida: preset}, b]} />;

/** Corte com light leak por cima (Overlay não encurta a timeline; dura 20 f centrada no corte). */
export const CutWithLeak: React.FC<{a: Omit<Cena, 'saida'>; b: Omit<Cena, 'saida'>; overlayFrames?: number}> = ({a, b, overlayFrames = 20}) => (
  <TransitionSeries>
    <TransitionSeries.Sequence durationInFrames={a.duracao_frames}>{a.children}</TransitionSeries.Sequence>
    <TransitionSeries.Overlay durationInFrames={overlayFrames}>
      <LightLeak />
    </TransitionSeries.Overlay>
    <TransitionSeries.Sequence durationInFrames={b.duracao_frames}>{b.children}</TransitionSeries.Sequence>
  </TransitionSeries>
);
